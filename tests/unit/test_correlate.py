# SPDX-License-Identifier: Apache-2.0
"""Explicit record linking for the early M3 correlation slice (#67)."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import pytest

from agentic_evidence.correlate import (
    CausalEdge,
    MismatchedReference,
    ParentLink,
    SpanKey,
    UnresolvedReference,
    link_records,
)
from agentic_evidence.model import EvidenceRecord, load_record_json
from agentic_evidence.model.record import ToolInvocationPayload, TrustLevel

REPO_ROOT = Path(__file__).resolve().parents[2]
EXAMPLES_DIR = REPO_ROOT / "schemas" / "evidence" / "v0.1" / "examples"

RawRecord = dict[str, Any]


def _examples() -> list[EvidenceRecord]:
    return [
        EvidenceRecord.model_validate(load_record_json(path.read_bytes()))
        for path in sorted(EXAMPLES_DIR.glob("*.json"))
    ]


def _raw_example() -> RawRecord:
    path = EXAMPLES_DIR / "run.start--agent-runtime--asserted.json"
    return load_record_json(path.read_bytes())


def _invocation_record(
    record_id: str,
    span_id: str,
    invocation_id: str | None,
    collected_at: str,
) -> EvidenceRecord:
    path = EXAMPLES_DIR / "tool.invocation--agent-runtime--asserted.json"
    raw = load_record_json(path.read_bytes())
    raw.update(record_id=record_id, run_id="run_test_0001", collected_at=collected_at)
    raw["trace"].update(trace_id="trace_test", span_id=span_id, parent_span_id=None)
    if invocation_id is None:
        raw["correlation"].pop("invocation_id", None)
    else:
        raw["correlation"]["invocation_id"] = invocation_id
        raw["payload"]["invocation_id"] = invocation_id
    return EvidenceRecord.model_validate(raw)


def _result_record(
    record_id: str,
    span_id: str,
    invocation_id: str,
    collected_at: str,
) -> EvidenceRecord:
    path = EXAMPLES_DIR / "tool.result--tool-files.write--asserted.json"
    raw = load_record_json(path.read_bytes())
    raw.update(record_id=record_id, run_id="run_test_0001", collected_at=collected_at)
    raw["trace"].update(trace_id="trace_test", span_id=span_id, parent_span_id=None)
    raw["correlation"]["invocation_id"] = invocation_id
    raw["payload"]["invocation_id"] = invocation_id
    return EvidenceRecord.model_validate(raw)


def _record(
    record_id: str,
    span_id: str,
    *,
    run_id: str = "run_test_0001",
    parent_span_id: str | None = None,
    caused_by: list[str] | None = None,
    collected_at: str = "2026-01-01T00:00:00Z",
) -> EvidenceRecord:
    raw = copy.deepcopy(_raw_example())
    raw.update(record_id=record_id, run_id=run_id, collected_at=collected_at)
    raw["trace"].update(trace_id="trace_test", span_id=span_id)
    raw["trace"]["parent_span_id"] = parent_span_id
    raw["correlation"]["caused_by"] = caused_by or []
    return EvidenceRecord.model_validate(raw)


def test_examples_have_expected_explicit_links() -> None:
    result = link_records(_examples())

    assert len(result.parent_links) == 18
    assert result.parent_links[0] == ParentLink(
        "rec_ex_0002",
        SpanKey("4bf92f3577b34da6a3ce929d0e0e4736", "0000000000000001"),
    )
    assert list(result.invocation_groups) == ["inv_ex_0001"]
    assert [record.record_id for record in result.invocation_groups["inv_ex_0001"]] == [
        f"rec_ex_{number:04}" for number in range(10, 18)
    ]
    assert result.causal_edges == (
        CausalEdge("rec_ex_0009", "rec_ex_0002", TrustLevel.ASSERTED),
        CausalEdge("rec_ex_0009", "rec_ex_0003", TrustLevel.ASSERTED),
        CausalEdge("rec_ex_0014", "rec_ex_0009", TrustLevel.ASSERTED),
    )
    assert result.unresolved_references == ()
    assert result.mismatched_references == ()
    assert result.missing_invocation_ids == ()


def test_causal_edge_carries_the_asserting_records_trust_in_both_directions() -> None:
    path = EXAMPLES_DIR / "tool.invocation--recorder-tap--observed.json"
    raw = load_record_json(path.read_bytes())
    raw["correlation"]["caused_by"] = ["rec_asserted"]
    observed = EvidenceRecord.model_validate(raw)
    asserted = _record(
        "rec_asserted", "span_a", run_id=observed.run_id, caused_by=[observed.record_id]
    )

    result = link_records([observed, asserted])

    assert result.causal_edges == (
        CausalEdge("rec_asserted", observed.record_id, TrustLevel.ASSERTED),
        CausalEdge(observed.record_id, "rec_asserted", TrustLevel.OBSERVED),
    )


def test_duplicate_cause_is_reported_once_per_asserting_record() -> None:
    record = _record("rec_action", "span_action", caused_by=["rec_missing", "rec_missing"])
    result = link_records([record])

    assert result.causal_edges == (CausalEdge("rec_action", "rec_missing", TrustLevel.ASSERTED),)
    assert result.unresolved_references == (
        UnresolvedReference("rec_action", "correlation.caused_by", "rec_missing"),
    )


def test_agent_decision_compares_distinct_causes() -> None:
    path = EXAMPLES_DIR / "agent.decision--agent-runtime--asserted.json"
    raw = load_record_json(path.read_bytes())
    raw["correlation"]["caused_by"] = ["rec_b", "rec_a", "rec_b"]
    raw["payload"]["caused_by"] = ["rec_a", "rec_b"]
    record = EvidenceRecord.model_validate(raw)

    result = link_records([record])

    assert result.mismatched_references == ()
    assert [edge.caused_by_record_id for edge in result.causal_edges] == ["rec_a", "rec_b"]


def test_agent_decision_reports_disagreement_and_links_only_correlation_targets() -> None:
    path = EXAMPLES_DIR / "agent.decision--agent-runtime--asserted.json"
    raw = load_record_json(path.read_bytes())
    raw["correlation"]["caused_by"] = ["rec_corr"]
    raw["payload"]["caused_by"] = ["rec_payload"]
    record = EvidenceRecord.model_validate(raw)

    result = link_records([record])

    assert result.causal_edges == (CausalEdge(record.record_id, "rec_corr", record.trust),)
    assert result.mismatched_references == (
        MismatchedReference(record.record_id, "caused_by", ("rec_corr",), ("rec_payload",)),
    )


def test_missing_parent_span_is_reported_without_dropping_link() -> None:
    child = _record("rec_child", "span_child", parent_span_id="span_missing")

    result = link_records([child])

    assert result.parent_links == (ParentLink("rec_child", SpanKey("trace_test", "span_missing")),)
    assert result.unresolved_references == (
        UnresolvedReference("rec_child", "trace.parent_span_id", "span_missing"),
    )


def test_missing_caused_by_record_is_reported_without_dropping_edge() -> None:
    record = _record("rec_action", "span_action", caused_by=["rec_missing"])

    result = link_records([record])

    assert result.causal_edges == (CausalEdge("rec_action", "rec_missing", TrustLevel.ASSERTED),)
    assert result.unresolved_references == (
        UnresolvedReference("rec_action", "correlation.caused_by", "rec_missing"),
    )


def test_caused_by_cycle_and_self_reference_are_preserved() -> None:
    first = _record("rec_first", "span_first", caused_by=["rec_second", "rec_first"])
    second = _record("rec_second", "span_second", caused_by=["rec_first"])

    result = link_records([first, second])

    assert result.causal_edges == (
        CausalEdge("rec_first", "rec_first", TrustLevel.ASSERTED),
        CausalEdge("rec_first", "rec_second", TrustLevel.ASSERTED),
        CausalEdge("rec_second", "rec_first", TrustLevel.ASSERTED),
    )
    assert result.unresolved_references == ()


def test_two_records_on_parent_span_do_not_create_pairwise_parent_edges() -> None:
    parent_a = _record("rec_parent_a", "span_parent")
    parent_b = _record("rec_parent_b", "span_parent")
    child = _record("rec_child", "span_child", parent_span_id="span_parent")

    result = link_records([child, parent_b, parent_a])

    parent = SpanKey("trace_test", "span_parent")
    assert [record.record_id for record in result.records_by_span[parent]] == [
        "rec_parent_a",
        "rec_parent_b",
    ]
    assert result.parent_links == (ParentLink("rec_child", parent),)


def test_repeated_record_id_is_rejected() -> None:
    record = _record("rec_same", "span_one")
    repeated = _record("rec_same", "span_two")

    with pytest.raises(ValueError, match="repeated record_id: 'rec_same'"):
        link_records([record, repeated])


def test_mixed_runs_are_rejected() -> None:
    first = _record("rec_first", "span_first", run_id="run_first")
    second = _record("rec_second", "span_second", run_id="run_second")

    with pytest.raises(ValueError, match="records from more than one run: run_first, run_second"):
        link_records([second, first])


def test_nearby_records_without_explicit_link_fields_are_not_linked() -> None:
    first = _record("rec_first", "span_first", collected_at="2026-01-01T00:00:00Z")
    second = _record("rec_second", "span_second", collected_at="2026-01-01T00:00:00.001Z")

    result = link_records([first, second])

    assert result.parent_links == ()
    assert result.invocation_groups == {}
    assert result.causal_edges == ()
    assert result.unresolved_references == ()


def test_non_invocation_kind_does_not_join_invocation_group() -> None:
    raw = copy.deepcopy(_raw_example())
    raw.update(record_id="rec_start", run_id="run_test_0001")
    raw["correlation"]["invocation_id"] = "inv_ignored"
    record = EvidenceRecord.model_validate(raw)

    result = link_records([record])

    assert result.invocation_groups == {}
    assert result.mismatched_references == (
        MismatchedReference("rec_start", "invocation_id", "inv_ignored", None),
    )


def test_invocation_group_reads_correlation_not_payload() -> None:
    path = EXAMPLES_DIR / "authz.decision--pdp--asserted.json"
    raw = load_record_json(path.read_bytes())
    raw["correlation"]["invocation_id"] = "inv_correlation"
    raw["payload"]["invocation_id"] = "inv_payload"
    record = EvidenceRecord.model_validate(raw)

    result = link_records([record])

    assert list(result.invocation_groups) == ["inv_correlation"]
    assert result.mismatched_references == (
        MismatchedReference(record.record_id, "invocation_id", "inv_correlation", "inv_payload"),
    )


def test_missing_invocation_id_is_not_inferred_from_payload_or_arguments() -> None:
    first = _invocation_record(
        "rec_invocation_a",
        "span_invocation_a",
        None,
        "2026-01-01T00:00:00Z",
    )
    second = _invocation_record(
        "rec_invocation_b",
        "span_invocation_b",
        None,
        "2026-01-01T00:00:00.001Z",
    )
    assert isinstance(first.payload, ToolInvocationPayload)
    assert isinstance(second.payload, ToolInvocationPayload)
    assert first.payload.args_digest == second.payload.args_digest

    result = link_records([first, second])

    assert result.invocation_groups == {}
    assert result.missing_invocation_ids == ("rec_invocation_a", "rec_invocation_b")


def test_reused_invocation_id_remains_visible_in_one_group() -> None:
    first = _invocation_record(
        "rec_invocation_a",
        "span_invocation_a",
        "inv_duplicate",
        "2026-01-01T00:00:00Z",
    )
    second = _invocation_record(
        "rec_invocation_b",
        "span_invocation_b",
        "inv_duplicate",
        "2026-01-01T00:00:00.001Z",
    )

    result = link_records([first, second])

    assert [record.record_id for record in result.invocation_groups["inv_duplicate"]] == [
        "rec_invocation_a",
        "rec_invocation_b",
    ]


def test_interleaved_calls_with_identical_arguments_stay_separate_by_id() -> None:
    invocation_a = _invocation_record(
        "rec_01_invocation_a",
        "span_invocation_a",
        "inv_a",
        "2026-01-01T00:00:00Z",
    )
    invocation_b = _invocation_record(
        "rec_02_invocation_b",
        "span_invocation_b",
        "inv_b",
        "2026-01-01T00:00:00.001Z",
    )
    result_a = _result_record(
        "rec_03_result_a",
        "span_result_a",
        "inv_a",
        "2026-01-01T00:00:00.002Z",
    )
    result_b = _result_record(
        "rec_04_result_b",
        "span_result_b",
        "inv_b",
        "2026-01-01T00:00:00.003Z",
    )
    assert isinstance(invocation_a.payload, ToolInvocationPayload)
    assert isinstance(invocation_b.payload, ToolInvocationPayload)
    assert invocation_a.payload.args_digest == invocation_b.payload.args_digest

    result = link_records([result_b, invocation_a, result_a, invocation_b])

    assert {
        invocation_id: [record.record_id for record in group]
        for invocation_id, group in result.invocation_groups.items()
    } == {
        "inv_a": ["rec_01_invocation_a", "rec_03_result_a"],
        "inv_b": ["rec_02_invocation_b", "rec_04_result_b"],
    }


def test_shuffled_input_gives_the_same_result() -> None:
    records = _examples()
    shuffled = records[::2] + records[1::2]

    assert link_records(shuffled) == link_records(records)


def test_result_indexes_are_immutable() -> None:
    result = link_records(_examples())

    with pytest.raises(TypeError):
        result.invocation_groups["inv_other"] = ()  # type: ignore[index]
