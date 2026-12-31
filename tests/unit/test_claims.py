# SPDX-License-Identifier: Apache-2.0
"""Unit tests for the claim evaluation framework (issue #105)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Literal, cast

import pytest

from agentic_evidence.analyze.claims import (
    ClaimDeclaration,
    ClaimStatus,
    EvaluatedClaim,
    evaluate_claims,
)
from agentic_evidence.model.record import (
    AuthzDecisionPayload,
    Correlation,
    EvidenceRecord,
    Identity,
    RecordKind,
    Source,
    SourceChannel,
    ToolInvocationPayload,
    ToolResultPayload,
    Trace,
    TrustLevel,
)

DIGEST = "sha256:" + "0" * 64
EVENT_TIME = "2026-01-01T00:00:01Z"
COLLECTED_AT = "2026-01-01T00:00:01.001Z"


def _record(
    *,
    record_id: str,
    kind: RecordKind,
    payload: Any,
    trust: TrustLevel = TrustLevel.ASSERTED,
    invocation_id: str | None = "inv_1",
) -> EvidenceRecord:
    channel = {
        TrustLevel.ASSERTED: SourceChannel.SELF_REPORT,
        TrustLevel.OBSERVED: SourceChannel.INTERCEPTION,
        TrustLevel.VERIFIED: SourceChannel.REFERENCE_CHECK,
    }[trust]
    component = "recorder-tap" if trust is not TrustLevel.ASSERTED else "agent-runtime"
    return EvidenceRecord(
        schema_version="0.1.0",
        record_id=record_id,
        run_id="run_1",
        kind=kind,
        source=Source(component=component, channel=channel),
        trust=trust,
        event_time=EVENT_TIME,
        collected_at=COLLECTED_AT,
        trace=Trace(trace_id="trace_1", span_id="span_1"),
        correlation=Correlation(invocation_id=invocation_id),
        identity=Identity(principal="user:alice@example.com", agent="agent:helpdesk-bot"),
        payload=payload,
        payload_digest=DIGEST,
        record_digest=DIGEST,
    )


def _invocation(record_id: str = "rec_inv", inv: str = "inv_1") -> EvidenceRecord:
    return _record(
        record_id=record_id,
        kind=RecordKind.TOOL_INVOCATION,
        payload=ToolInvocationPayload(
            invocation_id=inv,
            tool_name="email.send",
            args_digest=DIGEST,
            side_effect="external",
        ),
        invocation_id=inv,
    )


def _authz(
    record_id: str,
    *,
    decision: Literal["allow", "deny"],
    trust: TrustLevel,
    inv: str = "inv_1",
) -> EvidenceRecord:
    return _record(
        record_id=record_id,
        kind=RecordKind.AUTHZ_DECISION,
        payload=AuthzDecisionPayload(
            invocation_id=inv,
            decision=decision,
            policy_id="policy:1",
            policy_digest=DIGEST,
            subject="agent:helpdesk-bot",
        ),
        trust=trust,
        invocation_id=inv,
    )


def _result(
    record_id: str,
    *,
    status: str = "success",
    trust: TrustLevel,
    inv: str = "inv_1",
) -> EvidenceRecord:
    return _record(
        record_id=record_id,
        kind=RecordKind.TOOL_RESULT,
        payload=ToolResultPayload(
            invocation_id=inv,
            status=status,
            output_digest=DIGEST,
        ),
        trust=trust,
        invocation_id=inv,
    )


def _claim(claims: tuple[EvaluatedClaim, ...], claim_id: str, subject: str) -> EvaluatedClaim:
    matches = [
        claim for claim in claims if claim.claim_id == claim_id and claim.subject == (subject,)
    ]
    assert len(matches) == 1
    return matches[0]


def test_authorization_evaluator_has_all_four_statuses() -> None:
    inv = _invocation()

    supported = evaluate_claims(
        [inv, _authz("rec_allow_observed", decision="allow", trust=TrustLevel.OBSERVED)]
    )
    claim = _claim(supported, "C-AUTHZ-01", "invocation:inv_1")
    assert claim.status is ClaimStatus.SUPPORTED
    assert claim.supporting == ("rec_allow_observed",)
    assert claim.contradicting == ()
    assert claim.evaluator == "authorization"

    assertion_only = evaluate_claims(
        [inv, _authz("rec_allow_asserted", decision="allow", trust=TrustLevel.ASSERTED)]
    )
    assert _claim(assertion_only, "C-AUTHZ-01", "invocation:inv_1").status is (
        ClaimStatus.SUPPORTED_BY_ASSERTION_ONLY
    )

    contradicted = evaluate_claims(
        [inv, _authz("rec_deny", decision="deny", trust=TrustLevel.OBSERVED)]
    )
    deny_claim = _claim(contradicted, "C-AUTHZ-01", "invocation:inv_1")
    assert deny_claim.status is ClaimStatus.CONTRADICTED
    assert deny_claim.contradicting == ("rec_deny",)

    insufficient = evaluate_claims([inv])
    missing_claim = _claim(insufficient, "C-AUTHZ-01", "invocation:inv_1")
    assert missing_claim.status is ClaimStatus.INSUFFICIENT_EVIDENCE
    assert missing_claim.supporting == ()
    assert missing_claim.contradicting == ()


def test_authorization_claim_does_not_depend_on_invocation_args_digest() -> None:
    """Changing tool.invocation.args_digest must not change the authorization claim.

    v0.1 authz.decision is bound to the invocation id and carries no arguments
    digest, so the claim records that an allow decision was recorded for the
    invocation, not that the decision covered a particular arguments digest.
    """

    def claim_for(args_digest: str) -> EvaluatedClaim:
        inv = _record(
            record_id="rec_inv",
            kind=RecordKind.TOOL_INVOCATION,
            payload=ToolInvocationPayload(
                invocation_id="inv_1",
                tool_name="email.send",
                args_digest=args_digest,
                side_effect="external",
            ),
            invocation_id="inv_1",
        )
        claims = evaluate_claims(
            [inv, _authz("rec_allow_observed", decision="allow", trust=TrustLevel.OBSERVED)]
        )
        return _claim(claims, "C-AUTHZ-01", "invocation:inv_1")

    baseline = claim_for(DIGEST)
    # authz.decision has no arguments digest, so the decision is linked only by
    # invocation_id. Changing the invocation's args_digest must not alter C-AUTHZ-01.
    changed = claim_for("sha256:" + "1" * 64)

    assert baseline.statement == "an allow decision was recorded for invocation inv_1"
    assert changed.statement == baseline.statement
    assert baseline.status is ClaimStatus.SUPPORTED
    assert changed.status is baseline.status
    assert baseline.supporting == ("rec_allow_observed",)
    assert changed.supporting == baseline.supporting


def test_conflicting_authorization_decisions_are_contradicted() -> None:
    inv = _invocation()
    claims = evaluate_claims(
        [
            inv,
            _authz("rec_allow", decision="allow", trust=TrustLevel.OBSERVED),
            _authz("rec_deny", decision="deny", trust=TrustLevel.ASSERTED),
        ]
    )
    claim = _claim(claims, "C-AUTHZ-01", "invocation:inv_1")
    assert claim.status is ClaimStatus.CONTRADICTED
    assert claim.supporting == ("rec_allow",)
    assert claim.contradicting == ("rec_deny",)


def test_asserted_carrying_element_never_yields_supported() -> None:
    inv = _invocation()
    claims = evaluate_claims(
        [inv, _authz("rec_allow", decision="allow", trust=TrustLevel.ASSERTED)]
    )
    assert _claim(claims, "C-AUTHZ-01", "invocation:inv_1").status is (
        ClaimStatus.SUPPORTED_BY_ASSERTION_ONLY
    )


def test_outcome_reported_success_has_all_four_statuses() -> None:
    inv = _invocation()

    supported = evaluate_claims([inv, _result("rec_result_observed", trust=TrustLevel.OBSERVED)])
    claim = _claim(supported, "C-OUT-01", "invocation:inv_1")
    assert claim.status is ClaimStatus.SUPPORTED
    assert claim.supporting == ("rec_result_observed",)

    assertion_only = evaluate_claims(
        [inv, _result("rec_result_asserted", trust=TrustLevel.ASSERTED)]
    )
    assert _claim(assertion_only, "C-OUT-01", "invocation:inv_1").status is (
        ClaimStatus.SUPPORTED_BY_ASSERTION_ONLY
    )

    contradicted = evaluate_claims(
        [inv, _result("rec_result_error", status="error", trust=TrustLevel.OBSERVED)]
    )
    error_claim = _claim(contradicted, "C-OUT-01", "invocation:inv_1")
    assert error_claim.status is ClaimStatus.CONTRADICTED
    assert error_claim.contradicting == ("rec_result_error",)

    insufficient = evaluate_claims([inv])
    missing_claim = _claim(insufficient, "C-OUT-01", "invocation:inv_1")
    assert missing_claim.status is ClaimStatus.INSUFFICIENT_EVIDENCE


def test_successful_tool_result_never_supports_an_effect_claim() -> None:
    inv = _invocation()
    effect = ClaimDeclaration(
        claim_id="C-EFFECT-01",
        evaluator="outcome",
        subject=("invocation:inv_1",),
        statement="the target effect occurred for invocation inv_1",
        outcome="effect",
    )
    claims = evaluate_claims(
        [inv, _result("rec_result_observed", trust=TrustLevel.OBSERVED)],
        declared_claims=[effect],
    )
    claim = _claim(claims, "C-EFFECT-01", "invocation:inv_1")
    assert claim.status is ClaimStatus.INSUFFICIENT_EVIDENCE
    assert claim.supporting == ()
    assert claim.contradicting == ()


def test_declared_claim_without_records_is_still_evaluated() -> None:
    declared = ClaimDeclaration(
        claim_id="C-S2-02",
        evaluator="authorization",
        subject=("invocation:inv_missing",),
        statement="an allow decision was recorded for invocation inv_missing",
    )
    claims = evaluate_claims([], declared_claims=[declared])
    assert len(claims) == 1
    claim = claims[0]
    assert claim.claim_id == "C-S2-02"
    assert claim.subject == ("invocation:inv_missing",)
    assert claim.status is ClaimStatus.INSUFFICIENT_EVIDENCE
    assert claim.supporting == ()
    assert claim.contradicting == ()
    assert claim.run_id is None

    with_run = evaluate_claims([], declared_claims=[declared], run_id="run_empty")
    assert with_run[0].run_id == "run_empty"


def test_builtin_and_declared_claims_are_both_evaluated() -> None:
    inv = _invocation()
    declared = ClaimDeclaration(
        claim_id="C-S2-02",
        evaluator="authorization",
        subject=("invocation:inv_1",),
        statement="an allow decision was recorded for invocation inv_1",
    )
    claims = evaluate_claims(
        [inv, _authz("rec_allow", decision="allow", trust=TrustLevel.OBSERVED)],
        declared_claims=[declared],
    )
    identities = {(claim.claim_id, claim.subject) for claim in claims}
    assert ("C-AUTHZ-01", ("invocation:inv_1",)) in identities
    assert ("C-OUT-01", ("invocation:inv_1",)) in identities
    assert ("C-S2-02", ("invocation:inv_1",)) in identities
    assert _claim(claims, "C-S2-02", "invocation:inv_1").status is ClaimStatus.SUPPORTED


def test_matching_blocking_gap_is_recorded_and_keeps_claim_insufficient() -> None:
    inv = _invocation()
    gap: dict[str, object] = {
        "gap_id": "gap_1",
        "rule_id": "G-AUTHZ-001",
        "severity": "high",
        "subject_record_ids": [inv.record_id],
    }
    claims = evaluate_claims([inv], gaps=[gap])
    claim = _claim(claims, "C-AUTHZ-01", "invocation:inv_1")
    assert claim.status is ClaimStatus.INSUFFICIENT_EVIDENCE
    assert claim.gaps == ("gap_1",)


def test_high_severity_gap_demotes_an_otherwise_supported_claim() -> None:
    inv = _invocation()
    allow = _authz("rec_allow", decision="allow", trust=TrustLevel.OBSERVED)
    gap: dict[str, object] = {
        "gap_id": "gap_high",
        "rule_id": "G-AUTHZ-001",
        "severity": "high",
        "subject_record_ids": [inv.record_id],
    }
    claim = _claim(evaluate_claims([inv, allow], gaps=[gap]), "C-AUTHZ-01", "invocation:inv_1")
    assert claim.status is ClaimStatus.INSUFFICIENT_EVIDENCE
    assert claim.gaps == ("gap_high",)


def test_low_severity_and_unscoped_gaps_do_not_demote_supported_claim() -> None:
    inv = _invocation()
    allow = _authz("rec_allow", decision="allow", trust=TrustLevel.OBSERVED)
    gaps: list[dict[str, object]] = [
        {
            "gap_id": "gap_low",
            "rule_id": "G-AUTHZ-001",
            "severity": "low",
            "subject_record_ids": [inv.record_id],
        },
        {
            "gap_id": "gap_unscoped",
            "rule_id": "G-AUTHZ-001",
            "severity": "high",
            "subject_record_ids": [],
        },
    ]
    claim = _claim(
        evaluate_claims([inv, allow], gaps=gaps),
        "C-AUTHZ-01",
        "invocation:inv_1",
    )
    assert claim.status is ClaimStatus.SUPPORTED
    assert claim.gaps == ()


def test_outcome_and_effect_gap_rule_ids_are_tested() -> None:
    inv = _invocation()
    result = _result("rec_result", trust=TrustLevel.OBSERVED)
    out_gap: dict[str, object] = {
        "gap_id": "gap_out",
        "rule_id": "G-OUT-001",
        "severity": "high",
        "subject_record_ids": [result.record_id],
    }
    out_claim = _claim(
        evaluate_claims([inv, result], gaps=[out_gap]),
        "C-OUT-01",
        "invocation:inv_1",
    )
    assert out_claim.status is ClaimStatus.INSUFFICIENT_EVIDENCE
    assert out_claim.gaps == ("gap_out",)

    effect = ClaimDeclaration(
        claim_id="C-EFFECT-01",
        evaluator="outcome",
        subject=("invocation:inv_1",),
        outcome="effect",
    )
    effect_gap: dict[str, object] = {
        "gap_id": "gap_effect",
        "rule_id": "G-EFFECT-001",
        "severity": "high",
        "subject_record_ids": [inv.record_id],
    }
    effect_claim = _claim(
        evaluate_claims([inv], gaps=[effect_gap], declared_claims=[effect]),
        "C-EFFECT-01",
        "invocation:inv_1",
    )
    assert effect_claim.status is ClaimStatus.INSUFFICIENT_EVIDENCE
    assert effect_claim.gaps == ("gap_effect",)


def test_mapping_declarations_cover_all_outcome_families() -> None:
    inv = _invocation()
    result = _result("rec_result", trust=TrustLevel.OBSERVED)
    declarations: list[dict[str, object]] = [
        {
            "claim_id": "C-MAP-AUTH",
            "evaluator": "authorization",
            "subject": ["invocation:inv_1"],
            "statement": "mapped auth claim",
        },
        {
            "claim_id": "C-MAP-OUT",
            "evaluator": "outcome",
            "subject": "invocation:inv_1",
            "statement": "mapped reported-success claim",
            "outcome": "reported_success",
        },
        {
            "claim_id": "C-MAP-EFFECT",
            "evaluator": "outcome",
            "subject": ["invocation:inv_1"],
            "statement": "mapped effect claim",
            "outcome": "effect",
        },
    ]
    claims = evaluate_claims(
        [inv, _authz("rec_allow", decision="allow", trust=TrustLevel.OBSERVED), result],
        declared_claims=declarations,
    )
    assert _claim(claims, "C-MAP-AUTH", "invocation:inv_1").status is ClaimStatus.SUPPORTED
    assert _claim(claims, "C-MAP-OUT", "invocation:inv_1").status is ClaimStatus.SUPPORTED
    assert (
        _claim(claims, "C-MAP-EFFECT", "invocation:inv_1").status
        is ClaimStatus.INSUFFICIENT_EVIDENCE
    )


def test_invalid_mapping_declarations_are_rejected() -> None:
    invalid_declarations: list[Any] = [
        42,
        ["x"],
        None,
        ClaimDeclaration(
            claim_id="C-DIRECT",
            evaluator="authorization",
            subject=cast(Any, 42),
        ),
        {"evaluator": "authorization", "subject": ["invocation:inv_1"]},
        {"claim_id": "C-1", "subject": ["invocation:inv_1"]},
        {"claim_id": "C-1", "evaluator": "authorization", "subject": 42},
        {"claim_id": "C-1", "evaluator": "authorization", "outcome": 42},
        {
            "claim_id": "C-1",
            "evaluator": "outcome",
            "subject": ["invocation:inv_1"],
            "outcome": "not-an-outcome",
        },
    ]
    for declaration in invalid_declarations:
        with pytest.raises(ValueError):
            evaluate_claims([], declared_claims=[declaration])


def test_outcome_claim_requires_explicit_outcome_family() -> None:
    declaration: dict[str, object] = {
        "claim_id": "C-NO-OUTCOME",
        "evaluator": "outcome",
        "subject": ["invocation:inv_1"],
        "statement": "effect happened",
    }
    with pytest.raises(ValueError, match="requires an explicit outcome"):
        evaluate_claims([], declared_claims=[declaration])


def test_unrecognised_result_status_is_insufficient_not_contradicted() -> None:
    inv = _invocation()
    result = _result("rec_result_ok", status="ok", trust=TrustLevel.OBSERVED)
    claim = _claim(evaluate_claims([inv, result]), "C-OUT-01", "invocation:inv_1")
    assert claim.status is ClaimStatus.INSUFFICIENT_EVIDENCE
    assert claim.contradicting == ()


def test_verified_reference_check_record_does_not_fill_decision_element() -> None:
    inv = _invocation()
    verified = _authz("rec_verified", decision="allow", trust=TrustLevel.VERIFIED)
    claim = _claim(evaluate_claims([inv, verified]), "C-AUTHZ-01", "invocation:inv_1")
    assert claim.status is ClaimStatus.INSUFFICIENT_EVIDENCE
    assert claim.supporting == ()


def test_malformed_gap_mappings_are_rejected() -> None:
    bad_gaps: list[dict[str, object]] = [
        {"rule_id": "G-AUTHZ-001", "severity": "high", "subject_record_ids": []},
        {"gap_id": "g1", "severity": "high", "subject_record_ids": []},
        {"gap_id": "g1", "rule_id": "G-AUTHZ-001", "severity": "HIGH", "subject_record_ids": []},
        {"gap_id": "g1", "rule_id": "G-AUTHZ-001", "subject_record_ids": []},
        {
            "gap_id": "g1",
            "rule_id": "G-AUTHZ-001",
            "severity": "high",
            "subject_record_ids": "rec_inv",
        },
    ]
    for gap in bad_gaps:
        with pytest.raises(ValueError):
            evaluate_claims([], gaps=[gap])


def test_mixed_run_records_are_rejected_and_run_id_is_carried() -> None:
    inv = _invocation()
    inv_other_run = inv.model_copy(update={"run_id": "run_2"})
    with pytest.raises(ValueError, match="multiple runs"):
        evaluate_claims([inv, inv_other_run])
    with pytest.raises(ValueError, match="does not match"):
        evaluate_claims([inv], run_id="run_2")
    with pytest.raises(ValueError, match="non-empty"):
        evaluate_claims([], run_id="")
    with pytest.raises(ValueError, match="non-empty"):
        evaluate_claims([], run_id=cast(Any, 123))
    claim = _claim(evaluate_claims([inv]), "C-AUTHZ-01", "invocation:inv_1")
    assert claim.run_id == "run_1"
    assert claim.to_dict()["run_id"] == "run_1"


@pytest.mark.parametrize("outcome", ["present", "absent", "unknown"])
def test_effect_records_are_not_admitted_on_v0_1(outcome: str) -> None:
    inv = _invocation()
    effect_record = cast(
        EvidenceRecord,
        SimpleNamespace(
            record_id="rec_effect",
            run_id="run_1",
            kind="effect.observation",
            source=SimpleNamespace(channel=SourceChannel.SELF_REPORT),
            trust=TrustLevel.OBSERVED,
            payload=SimpleNamespace(outcome=outcome),
            correlation=Correlation(invocation_id="inv_1"),
        ),
    )
    declaration = ClaimDeclaration(
        claim_id="C-EFFECT-UNKNOWN",
        evaluator="outcome",
        subject=("invocation:inv_1",),
        statement="the target effect occurred",
        outcome="effect",
    )
    claim = _claim(
        evaluate_claims([inv, effect_record], declared_claims=[declaration]),
        "C-EFFECT-UNKNOWN",
        "invocation:inv_1",
    )
    assert claim.status is ClaimStatus.INSUFFICIENT_EVIDENCE


def test_unknown_declared_evaluator_is_rejected() -> None:
    declared = ClaimDeclaration(
        claim_id="C-UNKNOWN",
        evaluator="not-a-real-evaluator",
        subject=("invocation:inv_1",),
    )
    with pytest.raises(ValueError, match="unsupported claim evaluator"):
        evaluate_claims([], declared_claims=[declared])


def test_joins_use_correlation_invocation_id_not_payload_invocation_id() -> None:
    invocation = _record(
        record_id="rec_inv",
        kind=RecordKind.TOOL_INVOCATION,
        payload=ToolInvocationPayload(
            invocation_id="payload_inv",
            tool_name="email.send",
            args_digest=DIGEST,
            side_effect="external",
        ),
        invocation_id="corr_inv",
    )
    decision = _record(
        record_id="rec_allow",
        kind=RecordKind.AUTHZ_DECISION,
        payload=AuthzDecisionPayload(
            invocation_id="payload_allow_inv",
            decision="allow",
            policy_id="policy:1",
            policy_digest=DIGEST,
            subject="agent:helpdesk-bot",
        ),
        trust=TrustLevel.OBSERVED,
        invocation_id="corr_inv",
    )
    claims = evaluate_claims([invocation, decision])
    subjects = {claim.subject for claim in claims}
    assert subjects == {("invocation:corr_inv",)}
    claim = _claim(claims, "C-AUTHZ-01", "invocation:corr_inv")
    assert claim.status is ClaimStatus.SUPPORTED
    assert claim.supporting == ("rec_allow",)
    assert all("payload_inv" not in subject[0] for subject in subjects)


def test_record_without_correlation_invocation_id_still_gets_builtin_claims() -> None:
    invocation = _invocation().model_copy(update={"correlation": Correlation()})
    claims = evaluate_claims([invocation])
    assert _claim(claims, "C-AUTHZ-01", "invocation:inv_1").status is (
        ClaimStatus.INSUFFICIENT_EVIDENCE
    )
    assert _claim(claims, "C-OUT-01", "invocation:inv_1").status is (
        ClaimStatus.INSUFFICIENT_EVIDENCE
    )


def test_all_join_kinds_are_found_without_correlation_invocation_id() -> None:
    invocation = _invocation().model_copy(update={"correlation": Correlation()})
    allow = _authz("rec_allow", decision="allow", trust=TrustLevel.OBSERVED).model_copy(
        update={"correlation": Correlation()}
    )
    claims = evaluate_claims([invocation, allow])
    authz_claim = _claim(claims, "C-AUTHZ-01", "invocation:inv_1")
    assert authz_claim.status is ClaimStatus.SUPPORTED
    assert authz_claim.supporting == ("rec_allow",)

    result = _result("rec_result", trust=TrustLevel.OBSERVED).model_copy(
        update={"correlation": Correlation()}
    )
    outcome_claim = _claim(evaluate_claims([invocation, result]), "C-OUT-01", "invocation:inv_1")
    assert outcome_claim.status is ClaimStatus.SUPPORTED
    assert outcome_claim.supporting == ("rec_result",)


def test_claims_expose_no_confidence_score() -> None:
    inv = _invocation()
    claim = _claim(evaluate_claims([inv]), "C-AUTHZ-01", "invocation:inv_1")
    assert "confidence" not in claim.to_dict()
