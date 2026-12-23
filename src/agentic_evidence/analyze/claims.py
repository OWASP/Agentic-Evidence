# SPDX-License-Identifier: Apache-2.0
"""Claim evaluation framework for the analyzer (issue #105).

The evaluator turns evidence records and blocking gaps into ``EvaluatedClaim``
objects with exactly one of the four statuses from ADR-0005:

* ``supported``: all required elements are present and comparable, every
  carrying element is ``observed`` or ``verified``, and no contradiction or
  blocking gap exists.
* ``supported_by_assertion_only``: the same, except at least one carrying
  element is only ``asserted``.
* ``contradicted``: a required element conflicts with the claim or with another
  required element.
* ``insufficient_evidence``: no contradiction, but a required element is
  missing or a blocking gap exists.

Built-in claims are fixed in analyzer code and expanded for every distinct
invocation subject found in the records. ``scenario.yaml`` claims arrive as
``ClaimDeclaration`` objects (or their mapping form) through
``evaluate_claims``; ``expected.yaml`` is never an input. ADR-0018 identifies
each evaluated claim by its ``claim_id`` plus its subject keys.

This module implements the authorization and outcome evaluators. The outcome
evaluator separates "the tool reported success" from an effect claim: a
``tool.result`` is only evidence of what the tool reported, never that the work
was done or that the effect occurred. Effect observations are not part of the
v0.1 record schema, so an effect claim stays ``insufficient_evidence`` on the
current schemas.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum

from agentic_evidence.model.record import (
    AuthzDecisionPayload,
    EvidenceRecord,
    RecordKind,
    SourceChannel,
    ToolInvocationPayload,
    ToolResultPayload,
    TrustLevel,
)

AUTHORIZATION_EVALUATOR = "authorization"
OUTCOME_EVALUATOR = "outcome"

_AUTHZ_CLAIM_ID = "C-AUTHZ-01"
_OUTCOME_CLAIM_ID = "C-OUT-01"
_SUCCESS_STATUSES = frozenset({"success"})
_FAILURE_STATUSES = frozenset({"error", "failed", "failure"})
_GAP_SEVERITIES = frozenset({"high", "low"})
_TRUST_RANK = {
    TrustLevel.ASSERTED: 0,
    TrustLevel.OBSERVED: 1,
    TrustLevel.VERIFIED: 2,
}


class ClaimStatus(StrEnum):
    """The four statuses from ADR-0005. There are no confidence scores (EV-3)."""

    SUPPORTED = "supported"
    SUPPORTED_BY_ASSERTION_ONLY = "supported_by_assertion_only"
    CONTRADICTED = "contradicted"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class OutcomeClaim(StrEnum):
    """The outcome evaluator's two distinct claim families."""

    REPORTED_SUCCESS = "reported_success"
    EFFECT = "effect"


@dataclass(frozen=True)
class ClaimDeclaration:
    """One claim to evaluate, from built-in code or ``scenario.yaml``.

    ``subject`` holds keys such as ``invocation:<invocation_id>``; for
    authorization and outcome claims it must contain exactly one invocation
    key. A declaration is evaluated even when no record mentions its subject.
    An ``outcome`` evaluator declaration must name its claim family explicitly:
    ``outcome="reported_success"`` or ``outcome="effect"``.
    """

    claim_id: str
    evaluator: str
    subject: tuple[str, ...] | str = ()
    statement: str = ""
    outcome: OutcomeClaim | str | None = None


@dataclass(frozen=True)
class EvaluatedClaim:
    """A claim with exactly one status and its supporting evidence IDs."""

    claim_id: str
    run_id: str | None
    subject: tuple[str, ...]
    statement: str
    status: ClaimStatus
    supporting: tuple[str, ...] = ()
    contradicting: tuple[str, ...] = ()
    gaps: tuple[str, ...] = ()
    evaluator: str = ""

    def to_dict(self) -> dict[str, object]:
        """Return the claim in the shape used for claims.json."""
        return {
            "claim_id": self.claim_id,
            "run_id": self.run_id,
            "subject": list(self.subject),
            "statement": self.statement,
            "status": self.status.value,
            "supporting": list(self.supporting),
            "contradicting": list(self.contradicting),
            "gaps": list(self.gaps),
            "evaluator": self.evaluator,
        }


def evaluate_claims(
    records: Iterable[EvidenceRecord],
    gaps: Iterable[Mapping[str, object]] = (),
    declared_claims: Iterable[ClaimDeclaration | Mapping[str, object]] = (),
    run_id: str | None = None,
) -> tuple[EvaluatedClaim, ...]:
    """Evaluate built-in and declared claims against one run's records.

    ``declared_claims`` is the analyzer's view of the claims declared in
    ``scenario.yaml``. It is not an expectation/oracle; ``expected.yaml`` has
    no role here. All records must belong to one run; ``run_id`` may be
    supplied for a run with no records (a declared claim whose subject appears
    in none), otherwise it is taken from the records. The returned claims are
    ordered deterministically by claim id and subject key.
    """
    record_tuple = tuple(records)
    record_run_ids = {record.run_id for record in record_tuple}
    if len(record_run_ids) > 1:
        raise ValueError("records span multiple runs")
    if run_id is not None and (not isinstance(run_id, str) or not run_id.strip()):
        raise ValueError("run_id must be a non-empty string")
    if run_id is not None and record_run_ids and run_id not in record_run_ids:
        raise ValueError(f"run_id {run_id!r} does not match the record run_id")
    effective_run_id = (
        run_id if run_id is not None else (next(iter(record_run_ids)) if record_run_ids else None)
    )
    gap_tuple = tuple(gaps)
    for gap in gap_tuple:
        _validate_gap(gap)
    declarations = tuple(_coerce_declaration(item) for item in declared_claims)

    claims: list[EvaluatedClaim] = []
    for invocation_id in _invocation_ids(record_tuple):
        subject = f"invocation:{invocation_id}"
        claims.append(
            _evaluate(
                ClaimDeclaration(
                    claim_id=_AUTHZ_CLAIM_ID,
                    evaluator=AUTHORIZATION_EVALUATOR,
                    subject=(subject,),
                    statement=f"an allow decision was recorded for invocation {invocation_id}",
                ),
                record_tuple,
                gap_tuple,
                effective_run_id,
            )
        )
        claims.append(
            _evaluate(
                ClaimDeclaration(
                    claim_id=_OUTCOME_CLAIM_ID,
                    evaluator=OUTCOME_EVALUATOR,
                    subject=(subject,),
                    statement=f"tool reported success for invocation {invocation_id}",
                    outcome=OutcomeClaim.REPORTED_SUCCESS,
                ),
                record_tuple,
                gap_tuple,
                effective_run_id,
            )
        )

    for declaration in declarations:
        claims.append(_evaluate(declaration, record_tuple, gap_tuple, effective_run_id))

    identities = [(claim.claim_id, claim.subject) for claim in claims]
    if len(identities) != len(set(identities)):
        raise ValueError("duplicate evaluated claim identity (claim_id plus subject)")
    return tuple(sorted(claims, key=lambda claim: (claim.claim_id, claim.subject)))


def _evaluate(
    declaration: ClaimDeclaration,
    records: tuple[EvidenceRecord, ...],
    gaps: tuple[Mapping[str, object], ...],
    run_id: str | None,
) -> EvaluatedClaim:
    subject = _normalize_subject(declaration.subject)
    if not declaration.claim_id:
        raise ValueError("claim_id must be a non-empty string")
    if declaration.evaluator == AUTHORIZATION_EVALUATOR:
        return _evaluate_authorization(declaration, subject, records, gaps, run_id)
    if declaration.evaluator == OUTCOME_EVALUATOR:
        outcome = _normalize_outcome(declaration.outcome)
        if outcome is OutcomeClaim.REPORTED_SUCCESS:
            return _evaluate_reported_success(declaration, subject, records, gaps, run_id)
        return _evaluate_effect(declaration, subject, records, gaps, run_id)
    raise ValueError(f"unsupported claim evaluator: {declaration.evaluator!r}")


def _evaluate_authorization(
    declaration: ClaimDeclaration,
    subject: tuple[str, ...],
    records: tuple[EvidenceRecord, ...],
    gaps: tuple[Mapping[str, object], ...],
    run_id: str | None,
) -> EvaluatedClaim:
    invocation_id = _invocation_from_subject(subject)
    invocation_records = tuple(
        record
        for record in records
        if record.kind is RecordKind.TOOL_INVOCATION
        and _invocation_id(record) == invocation_id
        and _is_claim_element(record)
    )
    decision_records = tuple(
        record
        for record in records
        if record.kind is RecordKind.AUTHZ_DECISION
        and _invocation_id(record) == invocation_id
        and _is_claim_element(record)
    )
    allow = tuple(
        record
        for record in decision_records
        if isinstance(record.payload, AuthzDecisionPayload) and record.payload.decision == "allow"
    )
    deny = tuple(
        record
        for record in decision_records
        if isinstance(record.payload, AuthzDecisionPayload) and record.payload.decision == "deny"
    )
    element_records = {
        "invocation": invocation_records,
        "decision": decision_records,
    }
    selected_ids = _record_ids((*invocation_records, *decision_records))
    matching_gaps = _matching_gaps(gaps, ("G-AUTHZ-001",), selected_ids)
    status = _derive_status(
        required=("invocation", "decision"),
        carrying=("decision",),
        element_records=element_records,
        contradiction=bool(deny),
        matching_gaps=matching_gaps,
    )
    return _claim(
        declaration,
        subject,
        status,
        run_id=run_id,
        supporting=_record_ids(allow),
        contradicting=_record_ids(deny),
        gaps=matching_gaps,
    )


def _evaluate_reported_success(
    declaration: ClaimDeclaration,
    subject: tuple[str, ...],
    records: tuple[EvidenceRecord, ...],
    gaps: tuple[Mapping[str, object], ...],
    run_id: str | None,
) -> EvaluatedClaim:
    invocation_id = _invocation_from_subject(subject)
    invocation_records = tuple(
        record
        for record in records
        if record.kind is RecordKind.TOOL_INVOCATION
        and _invocation_id(record) == invocation_id
        and _is_claim_element(record)
    )
    result_records = tuple(
        record
        for record in records
        if record.kind is RecordKind.TOOL_RESULT
        and _invocation_id(record) == invocation_id
        and _is_claim_element(record)
    )
    success = tuple(
        record for record in result_records if _result_status(record) in _SUCCESS_STATUSES
    )
    failure = tuple(
        record for record in result_records if _result_status(record) in _FAILURE_STATUSES
    )
    unknown = tuple(
        record
        for record in result_records
        if _result_status(record) not in _SUCCESS_STATUSES | _FAILURE_STATUSES
    )
    element_records = {"result": result_records}
    selected_ids = _record_ids((*invocation_records, *result_records))
    matching_gaps = _matching_gaps(gaps, ("G-OUT-001",), selected_ids)
    status = _derive_status(
        required=("result",),
        carrying=("result",),
        element_records=element_records,
        contradiction=bool(failure),
        matching_gaps=matching_gaps,
        comparable=not unknown,
    )
    return _claim(
        declaration,
        subject,
        status,
        run_id=run_id,
        supporting=_record_ids(success),
        contradicting=_record_ids(failure),
        gaps=matching_gaps,
    )


def _evaluate_effect(
    declaration: ClaimDeclaration,
    subject: tuple[str, ...],
    records: tuple[EvidenceRecord, ...],
    gaps: tuple[Mapping[str, object], ...],
    run_id: str | None,
) -> EvaluatedClaim:
    invocation_id = _invocation_from_subject(subject)
    invocation_records = tuple(
        record
        for record in records
        if record.kind is RecordKind.TOOL_INVOCATION
        and _invocation_id(record) == invocation_id
        and _is_claim_element(record)
    )
    # v0.1 RecordKind has no effect.observation; do not admit duck-typed records
    # until the effect schema/model lands (ADR-0017).
    effect_records: tuple[EvidenceRecord, ...] = ()
    element_records = {"effect": effect_records}
    selected_ids = _record_ids(invocation_records)
    matching_gaps = _matching_gaps(gaps, ("G-EFFECT-001",), selected_ids)
    status = _derive_status(
        required=("effect",),
        carrying=("effect",),
        element_records=element_records,
        contradiction=False,
        matching_gaps=matching_gaps,
        comparable=False,
    )
    return _claim(
        declaration,
        subject,
        status,
        run_id=run_id,
        supporting=(),
        contradicting=(),
        gaps=matching_gaps,
    )


def _derive_status(
    *,
    required: Sequence[str],
    carrying: Sequence[str],
    element_records: Mapping[str, tuple[EvidenceRecord, ...]],
    contradiction: bool,
    matching_gaps: tuple[str, ...],
    comparable: bool = True,
) -> ClaimStatus:
    """Apply ADR-0015 clause 5 to the admitted carrying elements."""
    if contradiction:
        return ClaimStatus.CONTRADICTED
    if any(not element_records.get(name) for name in required):
        return ClaimStatus.INSUFFICIENT_EVIDENCE
    if not comparable:
        return ClaimStatus.INSUFFICIENT_EVIDENCE
    if matching_gaps:
        return ClaimStatus.INSUFFICIENT_EVIDENCE
    for name in carrying:
        records = element_records.get(name, ())
        if not records:
            return ClaimStatus.INSUFFICIENT_EVIDENCE
        highest_trust = max(records, key=lambda record: _TRUST_RANK[record.trust]).trust
        if highest_trust is TrustLevel.ASSERTED:
            return ClaimStatus.SUPPORTED_BY_ASSERTION_ONLY
    return ClaimStatus.SUPPORTED


def _claim(
    declaration: ClaimDeclaration,
    subject: tuple[str, ...],
    status: ClaimStatus,
    *,
    run_id: str | None,
    supporting: tuple[str, ...],
    contradicting: tuple[str, ...],
    gaps: tuple[str, ...],
) -> EvaluatedClaim:
    statement = declaration.statement or (f"{declaration.evaluator} claim for {', '.join(subject)}")
    return EvaluatedClaim(
        claim_id=declaration.claim_id,
        run_id=run_id,
        subject=subject,
        statement=statement,
        status=status,
        supporting=supporting,
        contradicting=contradicting,
        gaps=gaps,
        evaluator=declaration.evaluator,
    )


def _normalize_subject(subject: tuple[str, ...] | str) -> tuple[str, ...]:
    if isinstance(subject, str):
        normalized: tuple[str, ...] = (subject,)
    elif isinstance(subject, (list, tuple)):
        normalized = tuple(subject)
    else:
        raise ValueError("claim subject must be a string or a list of strings")
    if not normalized or not all(isinstance(item, str) and item for item in normalized):
        raise ValueError("claim subject must contain non-empty subject keys")
    return normalized


def _invocation_from_subject(subject: tuple[str, ...]) -> str:
    if len(subject) != 1 or not subject[0].startswith("invocation:"):
        raise ValueError(
            "authorization and outcome claims require one subject key: invocation:<invocation_id>"
        )
    invocation_id = subject[0].removeprefix("invocation:")
    if not invocation_id:
        raise ValueError("invocation subject key must name a non-empty invocation_id")
    return invocation_id


def _normalize_outcome(outcome: OutcomeClaim | str | None) -> OutcomeClaim:
    if outcome is None:
        raise ValueError(
            "outcome evaluator requires an explicit outcome: reported_success or effect"
        )
    try:
        return OutcomeClaim(outcome)
    except ValueError as exc:
        allowed = ", ".join(member.value for member in OutcomeClaim)
        raise ValueError(
            f"unsupported outcome claim {outcome!r}; expected one of {allowed}"
        ) from exc


def _result_status(record: EvidenceRecord) -> str:
    if isinstance(record.payload, ToolResultPayload):
        return record.payload.status.strip().lower()
    return ""


def _coerce_declaration(item: ClaimDeclaration | Mapping[str, object]) -> ClaimDeclaration:
    if isinstance(item, ClaimDeclaration):
        return item
    if not isinstance(item, Mapping):
        raise ValueError("declared claim must be a ClaimDeclaration or a mapping")
    claim_id = item.get("claim_id")
    evaluator = item.get("evaluator")
    subject = item.get("subject", ())
    statement = item.get("statement", "")
    outcome = item.get("outcome")
    if not isinstance(claim_id, str) or not claim_id:
        raise ValueError("declared claim needs a non-empty claim_id")
    if not isinstance(evaluator, str) or not evaluator:
        raise ValueError("declared claim needs a non-empty evaluator")
    if isinstance(subject, str):
        subject_value: tuple[str, ...] | str = subject
    elif isinstance(subject, (list, tuple)) and all(isinstance(part, str) for part in subject):
        subject_value = tuple(part for part in subject if isinstance(part, str))
    else:
        raise ValueError("declared claim subject must be a string or a list of strings")
    if not isinstance(statement, str):
        raise ValueError("declared claim statement must be a string")
    if outcome is not None and not isinstance(outcome, str):
        raise ValueError("declared claim outcome must be a string")
    return ClaimDeclaration(
        claim_id=claim_id,
        evaluator=evaluator,
        subject=subject_value,
        statement=statement,
        outcome=outcome,
    )


def _invocation_ids(records: tuple[EvidenceRecord, ...]) -> tuple[str, ...]:
    ids = {
        invocation_id for record in records if (invocation_id := _invocation_id(record)) is not None
    }
    return tuple(sorted(ids))


def _invocation_id(record: EvidenceRecord) -> str | None:
    """Join on ``correlation.invocation_id`` (ARCHITECTURE §5).

    When the two copies disagree, the correlation id wins and the
    disagreement is left to the reporting planned in #114. A record that
    omits correlation.invocation_id still names the invocation in its
    payload, so fall back to that instead of silently dropping the claim.
    """
    if record.correlation.invocation_id is not None:
        return record.correlation.invocation_id
    if isinstance(record.payload, (AuthzDecisionPayload, ToolInvocationPayload, ToolResultPayload)):
        return record.payload.invocation_id
    return None


def _is_claim_element(record: EvidenceRecord) -> bool:
    """ADR-0015 clause 3: reference-check records fill no claim element."""
    return record.source.channel is not SourceChannel.REFERENCE_CHECK


def _record_ids(records: Sequence[EvidenceRecord]) -> tuple[str, ...]:
    return tuple(sorted({record.record_id for record in records}))


def _validate_gap(gap: Mapping[str, object]) -> None:
    """Reject malformed gap mappings instead of silently skipping them."""
    if not isinstance(gap, Mapping):
        raise ValueError("gap must be a mapping")
    gap_id = gap.get("gap_id")
    if not isinstance(gap_id, str) or not gap_id:
        raise ValueError("gap_id must be a non-empty string")
    rule_id = gap.get("rule_id")
    if not isinstance(rule_id, str) or not rule_id:
        raise ValueError("gap rule_id must be a non-empty string")
    severity = gap.get("severity")
    if not isinstance(severity, str) or severity not in _GAP_SEVERITIES:
        raise ValueError("gap severity must be 'high' or 'low'")
    subjects = gap.get("subject_record_ids")
    if not isinstance(subjects, (list, tuple)) or not all(
        isinstance(subject, str) and subject for subject in subjects
    ):
        raise ValueError("gap subject_record_ids must be a list of non-empty strings")


def _matching_gaps(
    gaps: tuple[Mapping[str, object], ...],
    blocking_rules: tuple[str, ...],
    subject_record_ids: tuple[str, ...],
) -> tuple[str, ...]:
    matched: set[str] = set()
    for gap in gaps:
        if gap.get("severity") != "high":
            continue
        rule_id = gap.get("rule_id")
        if rule_id not in blocking_rules:
            continue
        gap_subjects = gap.get("subject_record_ids")
        if not isinstance(gap_subjects, (list, tuple)) or not gap_subjects:
            continue
        if not any(subject_id in subject_record_ids for subject_id in gap_subjects):
            continue
        gap_id = gap.get("gap_id")
        if isinstance(gap_id, str) and gap_id:
            matched.add(gap_id)
    return tuple(sorted(matched))


__all__ = [
    "AUTHORIZATION_EVALUATOR",
    "OUTCOME_EVALUATOR",
    "ClaimDeclaration",
    "ClaimStatus",
    "EvaluatedClaim",
    "OutcomeClaim",
    "evaluate_claims",
]
