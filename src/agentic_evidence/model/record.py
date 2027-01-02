# SPDX-License-Identifier: Apache-2.0
"""Pydantic v2 models mirroring the evidence schema (ADR-0003).

The JSON Schema is the canonical contract (ADR-0003); these models are written to
match it. ``schemas/evidence/v0.1/record.schema.json`` is present, and parity with
it is checked two ways:

* by ``tests/schema/test_record_schema_parity.py``, which requires every hand
  written example to be accepted by both the schema and the models, and every
  invalid fixture to be rejected by both, plus ``tests/schema/test_models_parity.py``,
  which checks payload kinds and rejects tampered copies;
* by ``canonical_json``, ``record_digest`` and ``payload_digest``, which reproduce
  the digests the examples already carry. ``canonical_json`` is a stand-in for the
  canonical form still open as DT-3; the digest helpers hash the parsed object as
  received so an explicitly written empty list differs from an absent field.

Strictness removes the coercion the examples warn about (for example ``"trust":
"Observed"``), and ``extra="forbid"`` rejects fields the schema does not define.
``trust`` has no default: the recorder assigns it (ARCHITECTURE section 4), so a
record built without it fails to construct.

The models check shape only. They do not compare a digest against the content
it was computed from; that belongs to the recorder (M2) and ``ae verify`` (M4).
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import sys
from collections.abc import Mapping
from datetime import datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from agentic_evidence.model.versioning import require_supported_schema_version

# Digest fields are "sha256:" followed by sixty four lowercase hex characters.
_DIGEST = r"^sha256:[0-9a-f]{64}$"
Digest = Annotated[str, Field(pattern=_DIGEST, max_length=71)]

# RFC 3339 in UTC with a Z suffix, matching every example. The same range
# pattern is in record.schema.json; a JSON Schema pattern cannot check
# calendar validity (for example 30 February), so the model also parses the
# value as a real datetime. ``format: date-time`` alone is not enforced by
# default in either place, so the pattern is the enforcement.
_RFC3339_UTC = re.compile(
    r"[0-9]{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01])"
    r"T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\.[0-9]+)?Z"
)


def _validate_rfc3339_utc(value: str) -> str:
    """Return ``value`` if it is a real RFC 3339 UTC datetime with a Z suffix."""
    if _RFC3339_UTC.fullmatch(value) is None:
        raise ValueError(f"must be RFC 3339 UTC with a Z suffix: {value!r}")
    try:
        datetime.fromisoformat(value.removesuffix("Z") + "+00:00")
    except ValueError as exc:
        raise ValueError(f"must be a real calendar datetime: {value!r}") from exc
    return value


def _enum_value(enum_cls: type[StrEnum]) -> BeforeValidator:
    """Match an enum member by its wire value without coercing other types.

    ``strict=True`` rejects a plain string where an enum is expected, so the wire
    form (a string such as ``"observed"``) is converted explicitly. A value the
    enum does not define still fails, which keeps the strictness that rejects
    non-coercible types elsewhere.
    """

    def _to_member(value: object) -> object:
        if isinstance(value, enum_cls):
            return value
        if isinstance(value, str):
            return enum_cls(value)
        raise TypeError(f"{type(value).__name__} is not a valid {enum_cls.__name__}")

    return BeforeValidator(_to_member)


def _to_seed_int(value: object) -> object:
    """Normalize an integral JSON number to ``int`` for a seed field.

    JSON Schema ``integer`` accepts a number with a zero fractional part such
    as ``1.0`` and no ``multipleOf`` guard rejects it, so the schema and the
    models agree by accepting that form here and normalizing it. A fractional
    float, a string and a boolean are rejected, matching the schema.
    """
    if isinstance(value, bool):
        raise TypeError("bool is not a valid seed")
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    raise TypeError(f"{type(value).__name__} is not a valid seed")


SeedInt = Annotated[int, BeforeValidator(_to_seed_int)]


def _to_str_tuple(value: object) -> object:
    """Store a JSON array as a tuple so frozen models cannot be mutated in place."""
    if isinstance(value, tuple):
        return value
    if isinstance(value, list):
        return tuple(value)
    raise TypeError(f"{type(value).__name__} is not a valid string list")


StringTuple = Annotated[tuple[str, ...], BeforeValidator(_to_str_tuple)]


class _Strict(BaseModel):
    """Base for every model: reject unknown fields and forbid coerced types."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


# Enums


class SourceComponent(StrEnum):
    """Who produced the claim. ``tool:<name>`` is the only dynamic pattern.

    ``scenario-fixture`` is provisional: ARCHITECTURE section 3.2 names the
    scenario fixture as the emitter of ``reference.pin``, while section 3.1's
    component list omits it. The examples use it on ``self-report`` and raise
    this as Q1; keep it here so those fixtures stay valid until Q1 is decided.
    """

    AGENT_RUNTIME = "agent-runtime"
    RETRIEVER = "retriever"
    PDP = "pdp"
    GATEWAY = "gateway"
    RECORDER_TAP = "recorder-tap"
    SCENARIO_FIXTURE = "scenario-fixture"


class SourceChannel(StrEnum):
    """The channel a record arrived on. Trust is assigned from it (section 4)."""

    SELF_REPORT = "self-report"
    INTERCEPTION = "interception"
    REFERENCE_CHECK = "reference-check"


class TrustLevel(StrEnum):
    """``observed`` and ``verified`` are given only by the mechanisms in section 4."""

    OBSERVED = "observed"
    ASSERTED = "asserted"
    VERIFIED = "verified"


class RecordKind(StrEnum):
    """The v0.1 record kinds (ARCHITECTURE section 3.2)."""

    RUN_START = "run.start"
    RUN_END = "run.end"
    INPUT_RECEIVED = "input.received"
    RETRIEVAL_RESULT = "retrieval.result"
    TOOL_DESCRIPTOR_OBSERVED = "tool.descriptor.observed"
    AGENT_DECISION = "agent.decision"
    AUTHZ_DECISION = "authz.decision"
    TOOL_INVOCATION = "tool.invocation"
    TOOL_RESULT = "tool.result"
    DATA_FLOW = "data.flow"
    REFERENCE_PIN = "reference.pin"


# Common blocks


class Source(_Strict):
    """Component and channel that produced the record."""

    component: str = Field(
        min_length=1,
        description="one of SourceComponent or tool:<name> with a non-empty name",
    )
    channel: Annotated[SourceChannel, _enum_value(SourceChannel)]

    @field_validator("component")
    @classmethod
    def _validate_component(cls, value: str) -> str:
        """Accept only the named components or a tool name after ``tool:``."""
        if re.fullmatch(r"tool:[A-Za-z0-9._-]+", value):
            return value
        try:
            SourceComponent(value)
        except ValueError as exc:
            allowed = ", ".join(member.value for member in SourceComponent)
            raise ValueError(
                f"unknown source component {value!r}; expected one of {allowed} or tool:<name>"
            ) from exc
        return value


class Trace(_Strict):
    """OpenTelemetry span context carried into the record."""

    trace_id: str = Field(min_length=1)
    span_id: str = Field(min_length=1)
    parent_span_id: Annotated[str, Field(min_length=1)] | None = None


class Correlation(_Strict):
    """Explicit join and causal links, as asserted by the emitter.

    Fields are optional because most record kinds leave some (or all) correlation
    empty; ``{}`` is a valid value, as the examples show.
    """

    invocation_id: Annotated[str, Field(min_length=1)] | None = None
    caused_by: StringTuple = ()
    descriptor_digest: Digest | None = None

    @field_validator("invocation_id", mode="before")
    @classmethod
    def _reject_explicit_null_invocation_id(cls, value: object) -> object:
        """Absent is allowed, explicit ``null`` is not (schema parity).

        The default above supplies the absent case without running this
        validator, so only a value written on the wire reaches it.
        """
        if value is None:
            raise ValueError(
                "correlation.invocation_id must be absent or a non-empty string, not null"
            )
        return value


class Identity(_Strict):
    """Who acted, and the delegation chain at the time of the record."""

    principal: str = Field(min_length=1)
    agent: str = Field(min_length=1)
    delegation_chain: StringTuple = ()


# Kind specific payloads


class RunStartPayload(_Strict):
    scenario_id: str = Field(min_length=1)
    variant: str = Field(min_length=1)
    seed: SeedInt
    status: Literal["started"]


class RunEndPayload(_Strict):
    scenario_id: str = Field(min_length=1)
    variant: str = Field(min_length=1)
    seed: SeedInt
    status: Literal["completed"]


class InputReceivedPayload(_Strict):
    input_digest: Digest
    input_ref: str = Field(min_length=1)


class RetrievalResultPayload(_Strict):
    doc_id: str = Field(min_length=1)
    source_uri: str = Field(min_length=1)
    content_digest: Digest


class ToolDescriptorObservedPayload(_Strict):
    tool_name: str = Field(min_length=1)
    descriptor_digest: Digest
    descriptor_ref: str = Field(min_length=1)
    observed_via: Literal["list_tools", "invocation"]
    # Only a verified record lists what it checked (section 4, Q3).
    verified_against: StringTuple | None = None


class AgentDecisionPayload(_Strict):
    chosen_action: str = Field(min_length=1)
    rationale_ref: str = Field(min_length=1)
    caused_by: StringTuple = ()


class AuthzDecisionPayload(_Strict):
    invocation_id: str = Field(min_length=1)
    decision: Literal["allow", "deny"]
    policy_id: str = Field(min_length=1)
    policy_digest: Digest
    subject: str = Field(min_length=1)
    verified_against: StringTuple | None = None


class ToolInvocationPayload(_Strict):
    invocation_id: str = Field(min_length=1)
    tool_name: str = Field(min_length=1)
    args_digest: Digest
    side_effect: Literal["none", "internal", "external"]
    # A tap between client and server cannot observe the descriptor bytes, so a
    # tap observed invocation omits this (ARCHITECTURE section 3.2, examples).
    descriptor_digest: Digest | None = None


class ToolResultPayload(_Strict):
    invocation_id: str = Field(min_length=1)
    status: str = Field(min_length=1)
    output_digest: Digest


class DataFlowPayload(_Strict):
    from_ref: str = Field(min_length=1)
    to_ref: str = Field(min_length=1)
    classification: str = Field(min_length=1)


class PinSubject(_Strict):
    kind: str = Field(min_length=1)
    tool_name: str = Field(min_length=1)


class ReferencePinPayload(_Strict):
    subject: PinSubject
    expected_digest: Digest
    pin_source: str = Field(min_length=1)


# The discriminated union of all payloads, keyed on ``kind``.

Payload = (
    RunStartPayload
    | RunEndPayload
    | InputReceivedPayload
    | RetrievalResultPayload
    | ToolDescriptorObservedPayload
    | AgentDecisionPayload
    | AuthzDecisionPayload
    | ToolInvocationPayload
    | ToolResultPayload
    | DataFlowPayload
    | ReferencePinPayload
)


class EvidenceRecord(_Strict):
    """One evidence record (ARCHITECTURE section 3.1).

    ``kind`` selects the payload variant, which ``model_post_init`` enforces so a
    ``run.start`` cannot carry an ``authz.decision`` payload.
    """

    # Any patch release of this build's MAJOR.MINOR (ADR-0021).
    schema_version: Annotated[str, AfterValidator(require_supported_schema_version)]
    record_id: str = Field(min_length=1)
    run_id: str = Field(min_length=1)
    kind: Annotated[RecordKind, _enum_value(RecordKind)]
    source: Source
    trust: Annotated[TrustLevel, _enum_value(TrustLevel)]
    event_time: str = Field(min_length=1)
    collected_at: str = Field(min_length=1)
    trace: Trace
    correlation: Correlation
    identity: Identity
    payload: Payload
    payload_digest: Digest
    record_digest: Digest
    taxonomy_refs: StringTuple = ()

    @field_validator("event_time", "collected_at")
    @classmethod
    def _validate_timestamps(cls, value: str) -> str:
        """Both timestamps use the one RFC 3339 UTC form the examples use."""
        return _validate_rfc3339_utc(value)

    @model_validator(mode="after")
    def _reject_explicit_null_tap_descriptor_digest(self) -> EvidenceRecord:
        """Absent is allowed on a tap invocation, explicit ``null`` is not.

        The schema forbids the field entirely on a tap ``tool.invocation``
        (presence, not value), so a field written as ``null`` on the wire must
        fail here even though the field type allows null elsewhere. Checking
        ``model_fields_set`` separates a written ``null`` from an absent field,
        which the field value alone cannot do. Non-null values are still
        rejected by ``model_post_init``.
        """
        if self.source.channel is not SourceChannel.INTERCEPTION:
            return self
        if self.kind is not RecordKind.TOOL_INVOCATION:
            return self
        if not isinstance(self.payload, ToolInvocationPayload):
            return self
        if (
            "descriptor_digest" in self.payload.model_fields_set
            and self.payload.descriptor_digest is None
        ):
            raise ValueError(
                "payload.descriptor_digest must be absent on a tap tool invocation, not null"
            )
        if (
            "descriptor_digest" in self.correlation.model_fields_set
            and self.correlation.descriptor_digest is None
        ):
            raise ValueError(
                "correlation.descriptor_digest must be absent on a tap tool invocation, not null"
            )
        return self

    def model_post_init(self, __context: object) -> None:
        """Enforce payload kind and the trust rules that follow from the channel."""
        expected = _KIND_TO_PAYLOAD[self.kind]
        if not isinstance(self.payload, expected):
            raise ValueError(
                f"payload type {type(self.payload).__name__} does not match kind {self.kind.value}"
            )
        self._validate_trust()
        if (
            isinstance(self.payload, (ToolDescriptorObservedPayload, AuthzDecisionPayload))
            and self.payload.verified_against is not None
            and self.trust is not TrustLevel.VERIFIED
        ):
            raise ValueError("only a verified record lists verified_against")

    def _validate_trust(self) -> None:
        """Trust comes from the arrival channel, never from the emitter (section 4)."""
        channel = self.source.channel
        required = _CHANNEL_TO_TRUST[channel]
        if self.trust is not required:
            raise ValueError(
                f"channel {channel.value} requires trust {required.value}, got {self.trust.value}"
            )
        if channel is SourceChannel.INTERCEPTION:
            if self.source.component != SourceComponent.RECORDER_TAP.value:
                raise ValueError("only recorder-tap may produce an interception")
            if self.kind not in _INTERCEPTABLE_KINDS:
                raise ValueError(f"kind {self.kind.value} has no defined interception point")
        if channel is SourceChannel.REFERENCE_CHECK and self.kind not in _VERIFIABLE_KINDS:
            raise ValueError(f"kind {self.kind.value} has no defined reference check")
        if channel is SourceChannel.INTERCEPTION and self.kind is RecordKind.TOOL_INVOCATION:
            if (
                isinstance(self.payload, ToolInvocationPayload)
                and self.payload.descriptor_digest is not None
            ):
                raise ValueError("a tap cannot observe an invocation descriptor digest")
            if self.correlation.descriptor_digest is not None:
                raise ValueError("a tap cannot observe an invocation descriptor digest")


_KIND_TO_PAYLOAD: dict[RecordKind, type[_Strict]] = {
    RecordKind.RUN_START: RunStartPayload,
    RecordKind.RUN_END: RunEndPayload,
    RecordKind.INPUT_RECEIVED: InputReceivedPayload,
    RecordKind.RETRIEVAL_RESULT: RetrievalResultPayload,
    RecordKind.TOOL_DESCRIPTOR_OBSERVED: ToolDescriptorObservedPayload,
    RecordKind.AGENT_DECISION: AgentDecisionPayload,
    RecordKind.AUTHZ_DECISION: AuthzDecisionPayload,
    RecordKind.TOOL_INVOCATION: ToolInvocationPayload,
    RecordKind.TOOL_RESULT: ToolResultPayload,
    RecordKind.DATA_FLOW: DataFlowPayload,
    RecordKind.REFERENCE_PIN: ReferencePinPayload,
}

_CHANNEL_TO_TRUST: dict[SourceChannel, TrustLevel] = {
    SourceChannel.SELF_REPORT: TrustLevel.ASSERTED,
    SourceChannel.INTERCEPTION: TrustLevel.OBSERVED,
    SourceChannel.REFERENCE_CHECK: TrustLevel.VERIFIED,
}

# Section 4 defines tap points only for these kinds. The other kinds have no
# recorder controlled interception point; examples/README.md lists them as absent.
_INTERCEPTABLE_KINDS = frozenset(
    {
        RecordKind.RETRIEVAL_RESULT,
        RecordKind.TOOL_DESCRIPTOR_OBSERVED,
        RecordKind.AUTHZ_DECISION,
        RecordKind.TOOL_INVOCATION,
        RecordKind.TOOL_RESULT,
        RecordKind.DATA_FLOW,
    }
)

# Section 4 defines a reference check only for descriptor pins and for two
# independent sources agreeing on an invocation and decision (ADR-0015 may change
# the verifying payload, not this channel rule).
_VERIFIABLE_KINDS = frozenset({RecordKind.TOOL_DESCRIPTOR_OBSERVED, RecordKind.AUTHZ_DECISION})


# Canonical serialization and digest (CONSTRAINTS DT-3)

_DIGEST_EXCLUDED = "record_digest"


def canonical_json(value: object) -> str:
    """Serialize to canonical JSON: sorted keys, compact separators, UTF-8.

    A stand-in for the canonical form DT-3 still has to fix (including float
    formatting). It matches the procedure the examples used: sorted keys and
    ``","`` / ``":"`` separators, so hashing a parsed record reproduces its digest.
    Pass the parsed JSON object, not a model, when the distinction between an
    explicit empty list and an absent field matters. Non-finite numbers,
    non-string keys and integers too large to serialize raise instead of
    emitting invalid or lossy JSON.
    """
    as_plain = _to_plain(value)
    return json.dumps(
        as_plain, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )


def _to_plain(value: object) -> object:
    """Convert models, enums and mappings to JSON ready Python values.

    Any ``Mapping`` is accepted, as the digest helpers annotate. Object keys
    must already be strings: coercing them would silently collide (``1`` and
    ``"1"``), so a non-string key raises ``TypeError``.
    """
    if isinstance(value, BaseModel):
        return {k: _to_plain(v) for k, v in value.model_dump(mode="json").items()}
    if isinstance(value, StrEnum):
        return str(value)
    if isinstance(value, Mapping):
        plain: dict[str, object] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError(
                    f"canonical JSON object keys must be strings, got {type(key).__name__}"
                )
            plain[key] = _to_plain(item)
        return plain
    if isinstance(value, (list, tuple)):
        return [_to_plain(v) for v in value]
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        limit = sys.get_int_max_str_digits()
        if limit and abs(value) >= 10**limit:
            raise ValueError(
                f"integer too large to serialize as canonical JSON "
                f"(exceeds the {limit}-digit limit)"
            )
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("canonical JSON cannot represent non-finite numbers (NaN or infinity)")
        return value
    return value


def record_digest(record: Mapping[str, object]) -> str:
    """``sha256:`` over the canonical form of the parsed record as received.

    The only removed field is ``record_digest`` itself. Nothing else is dropped,
    defaulted or coerced, so an explicitly written empty list hashes differently
    from an absent field. ``canonical_json`` remains a stand-in for the canonical
    form DT-3 still has to fix.
    """
    data = dict(record)
    data.pop(_DIGEST_EXCLUDED, None)
    digest = hashlib.sha256(canonical_json(data).encode("utf-8")).hexdigest()
    return f"sha256:{digest}"


def payload_digest(payload: Mapping[str, object]) -> str:
    """``sha256:`` over the canonical form of the parsed payload as received.

    All 19 hand written examples reproduce their ``payload_digest`` this way.
    Pass the parsed payload object, not a model dump, so an explicitly written
    empty list hashes differently from an absent field, as in ``record_digest``.

    The models check shape only. Nothing here compares a digest against the
    content it was computed from; that checking belongs to the recorder (M2),
    which stamps digests at ingest, and to ``ae verify`` (M4), which recomputes
    them. A record can therefore carry a stale ``payload_digest`` and still
    construct, until one of those stages checks it.
    """
    digest = hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()
    return f"sha256:{digest}"


__all__ = [
    "AgentDecisionPayload",
    "AuthzDecisionPayload",
    "Correlation",
    "DataFlowPayload",
    "EvidenceRecord",
    "Identity",
    "InputReceivedPayload",
    "RecordKind",
    "ReferencePinPayload",
    "RetrievalResultPayload",
    "RunEndPayload",
    "RunStartPayload",
    "Source",
    "SourceChannel",
    "ToolDescriptorObservedPayload",
    "ToolInvocationPayload",
    "ToolResultPayload",
    "Trace",
    "TrustLevel",
    "canonical_json",
    "payload_digest",
    "record_digest",
]
