# SPDX-License-Identifier: Apache-2.0
"""Link evidence records using explicit correlation fields only.

The links in this module repeat what emitters reported. In particular, a causal
edge means that a component said one record led to another. It does not show
that this happened.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal

from agentic_evidence.model import EvidenceRecord
from agentic_evidence.model.record import (
    AgentDecisionPayload,
    AuthzDecisionPayload,
    ToolInvocationPayload,
    ToolResultPayload,
    TrustLevel,
)

ReferenceField = Literal["trace.parent_span_id", "correlation.caused_by"]

type ReferenceValue = str | tuple[str, ...]


@dataclass(frozen=True, order=True)
class SpanKey:
    """A span identity, scoped by its trace."""

    trace_id: str
    span_id: str


@dataclass(frozen=True)
class ParentLink:
    """A record's declared parent span."""

    record_id: str
    parent: SpanKey


@dataclass(frozen=True)
class CausalEdge:
    """An emitter's assertion that another record led to this record.

    This preserves the assertion and its trust. It does not establish that the
    asserted causal relationship happened.
    """

    asserting_record_id: str
    caused_by_record_id: str
    trust: TrustLevel


@dataclass(frozen=True)
class UnresolvedReference:
    """An explicit reference whose target is not present in the run."""

    record_id: str
    field: ReferenceField
    missing_value: str


@dataclass(frozen=True)
class MismatchedReference:
    """Conflicting copies of a field, or an invocation ID on an unrelated kind.

    A payload value of None means this kind has no invocation ID field.
    """

    record_id: str
    field: Literal["invocation_id", "caused_by"]
    correlation_value: ReferenceValue
    payload_value: ReferenceValue | None


@dataclass(frozen=True)
class CorrelationResult:
    """Immutable explicit links and indexes for the records of one run."""

    parent_links: tuple[ParentLink, ...]
    records_by_span: Mapping[SpanKey, tuple[EvidenceRecord, ...]]
    invocation_groups: Mapping[str, tuple[EvidenceRecord, ...]]
    causal_edges: tuple[CausalEdge, ...]
    unresolved_references: tuple[UnresolvedReference, ...]
    mismatched_references: tuple[MismatchedReference, ...]
    missing_invocation_ids: tuple[str, ...]


def link_records(records: Sequence[EvidenceRecord]) -> CorrelationResult:
    """Return links declared by records from one run.

    Links come from trace and correlation. Payload copies serve only to report
    disagreements. Each distinct cause per record yields one edge. Missing targets
    are reported alongside the declared links. Input order and time are immaterial.
    A missing invocation ID is never inferred, and a reused ID is not split into
    guessed calls. Gap rules classify those conditions later.

    Raises:
        ValueError: If the input contains more than one run or repeats a record ID.
    """
    ordered = sorted(records, key=lambda record: record.record_id)
    _validate_input(ordered)

    records_by_id = {record.record_id: record for record in ordered}
    mutable_spans: dict[SpanKey, list[EvidenceRecord]] = defaultdict(list)
    mutable_invocations: dict[str, list[EvidenceRecord]] = defaultdict(list)
    mismatches: list[MismatchedReference] = []
    missing_ids: list[str] = []

    for record in ordered:
        span = SpanKey(record.trace.trace_id, record.trace.span_id)
        mutable_spans[span].append(record)
        invocation_id = record.correlation.invocation_id
        payload = record.payload
        if isinstance(payload, (AuthzDecisionPayload, ToolInvocationPayload, ToolResultPayload)):
            if invocation_id is None:
                missing_ids.append(record.record_id)
                continue
            mutable_invocations[invocation_id].append(record)
            if invocation_id != payload.invocation_id:
                mismatches.append(
                    MismatchedReference(
                        record.record_id, "invocation_id", invocation_id, payload.invocation_id
                    )
                )
        elif invocation_id is not None:
            mismatches.append(
                MismatchedReference(record.record_id, "invocation_id", invocation_id, None)
            )

    parent_links: list[ParentLink] = []
    causal_edges: list[CausalEdge] = []
    unresolved: list[UnresolvedReference] = []

    for record in ordered:
        parent_span_id = record.trace.parent_span_id
        if parent_span_id is not None:
            parent = SpanKey(record.trace.trace_id, parent_span_id)
            parent_links.append(ParentLink(record.record_id, parent))
            if parent not in mutable_spans:
                unresolved.append(
                    UnresolvedReference(
                        record.record_id,
                        "trace.parent_span_id",
                        parent_span_id,
                    )
                )

        causes = set(record.correlation.caused_by)
        payload = record.payload
        if isinstance(payload, AgentDecisionPayload) and causes != set(payload.caused_by):
            mismatches.append(
                MismatchedReference(
                    record.record_id, "caused_by", record.correlation.caused_by, payload.caused_by
                )
            )
        for caused_by_record_id in sorted(causes):
            causal_edges.append(CausalEdge(record.record_id, caused_by_record_id, record.trust))
            if caused_by_record_id not in records_by_id:
                unresolved.append(
                    UnresolvedReference(
                        record.record_id,
                        "correlation.caused_by",
                        caused_by_record_id,
                    )
                )

    return CorrelationResult(
        parent_links=tuple(parent_links),
        records_by_span=_freeze_index(mutable_spans),
        invocation_groups=_freeze_index(mutable_invocations),
        causal_edges=tuple(causal_edges),
        unresolved_references=tuple(unresolved),
        mismatched_references=tuple(mismatches),
        missing_invocation_ids=tuple(missing_ids),
    )


def _validate_input(records: Sequence[EvidenceRecord]) -> None:
    seen_record_ids: set[str] = set()
    for record in records:
        if record.record_id in seen_record_ids:
            raise ValueError(f"repeated record_id: {record.record_id!r}")
        seen_record_ids.add(record.record_id)

    run_ids = sorted({record.run_id for record in records})
    if len(run_ids) > 1:
        raise ValueError(f"records from more than one run: {', '.join(run_ids)}")


def _freeze_index[Key](
    mutable: Mapping[Key, list[EvidenceRecord]],
) -> Mapping[Key, tuple[EvidenceRecord, ...]]:
    # Both indexes were populated in record ID order.
    frozen = {key: tuple(group) for key, group in mutable.items()}
    return MappingProxyType(frozen)


__all__ = [
    "CausalEdge",
    "CorrelationResult",
    "MismatchedReference",
    "ParentLink",
    "SpanKey",
    "UnresolvedReference",
    "link_records",
]
