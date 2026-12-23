# SPDX-License-Identifier: Apache-2.0
"""Parity test: the pydantic models match the hand written schema v0.1 examples.

EN-2 asks for two kinds of parity with the JSON Schema (ADR-0003). The schema files
land at M1, so until then the fixtures in ``schemas/evidence/v0.1/examples`` are the
contract. This test checks:

* behavioural parity: every example constructs through ``EvidenceRecord``, and the
  ``kind`` discriminator selects the matching payload model;
* digest parity: ``record_digest`` over the parsed record as received reproduces the
  digest each example already carries, which pins the canonical serialization
  (CONSTRAINTS DT-3). Hashing the received object keeps an explicit empty list
  distinct from an absent field;
* rejection: a tampered example (unknown field, wrong trust casing, kind and payload
  disagreement) fails to construct, so the models do not accept what the schema would
  reject.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from agentic_evidence.model.record import (
    _KIND_TO_PAYLOAD,
    EvidenceRecord,
    RecordKind,
    payload_digest,
    record_digest,
)
from agentic_evidence.model.strict_json import load_record_json

REPO_ROOT = Path(__file__).resolve().parents[2]
EXAMPLES_DIR = REPO_ROOT / "schemas" / "evidence" / "v0.1" / "examples"
EXAMPLE_FILES = sorted(EXAMPLES_DIR.glob("*.json"))
# Each file is a combination the examples README lists as deliberately absent.
INVALID_DIR = Path(__file__).resolve().parent / "fixtures" / "invalid"
INVALID_FILES = sorted(INVALID_DIR.glob("*.json"))


def _load(path: Path) -> dict[str, Any]:
    return load_record_json(path.read_text(encoding="utf-8"))


def test_examples_are_present() -> None:
    """Guard against the fixtures moving; a silent empty run would hide drift."""
    assert len(EXAMPLE_FILES) == 19, f"expected 19 example records, found {len(EXAMPLE_FILES)}"


@pytest.mark.parametrize("path", EXAMPLE_FILES, ids=lambda p: p.name)
def test_example_constructs_and_matches_payload_kind(path: Path) -> None:
    """Every example constructs and its payload class matches its kind."""
    record = EvidenceRecord(**_load(path))
    assert isinstance(record.payload, _KIND_TO_PAYLOAD[record.kind])
    assert record.trust.value in {"observed", "asserted", "verified"}


@pytest.mark.parametrize("path", EXAMPLE_FILES, ids=lambda p: p.name)
def test_example_record_digest_is_reproduced(path: Path) -> None:
    """Hashing the parsed record as received reproduces its existing digest."""
    raw = _load(path)
    assert record_digest(raw) == raw["record_digest"]


@pytest.mark.parametrize("path", EXAMPLE_FILES, ids=lambda p: p.name)
def test_example_payload_digest_is_reproduced(path: Path) -> None:
    """Hashing the parsed payload reproduces the digest each example carries."""
    raw = _load(path)
    assert payload_digest(raw["payload"]) == raw["payload_digest"]


def test_list_fields_are_immutable_tuples() -> None:
    """JSON arrays arrive as lists but are stored as tuples under frozen models."""
    by_name = {p.name: p for p in EXAMPLE_FILES}
    record = EvidenceRecord(**_load(by_name["agent.decision--agent-runtime--asserted.json"]))
    assert isinstance(record.correlation.caused_by, tuple)
    with pytest.raises(AttributeError):
        record.correlation.caused_by.append("rec_ex_9999")  # type: ignore[attr-defined]


def test_record_digest_distinguishes_explicit_empty_list_from_absent_field() -> None:
    """A field written as an empty list hashes differently from one left out."""
    base = _load(EXAMPLE_FILES[0])
    absent = {**base, "correlation": {}}
    explicit_empty = {**base, "correlation": {"caused_by": []}}
    assert record_digest(explicit_empty) != record_digest(absent)


def test_record_digest_ignores_the_digest_field_it_computes() -> None:
    """The incoming record_digest value is excluded from the hash."""
    base = _load(EXAMPLE_FILES[0])
    altered = {**base, "record_digest": "sha256:" + "0" * 64}
    assert record_digest(altered) == record_digest(base)


def test_record_digest_hashes_the_parsed_record_not_a_model_dump() -> None:
    """Pin: digests hash the record as received, so a default ``model_dump`` differs.

    Kept as-is on purpose (issue 62 round-1 decision, no ``exclude_unset``
    handling): dumping materializes defaults the wire form left absent, here
    ``correlation.invocation_id: null``, and the dumped form then fails
    revalidation. A default ``model_dump`` is therefore not valid input to
    ``record_digest``.
    """
    by_name = {p.name: p for p in EXAMPLE_FILES}
    raw = _load(by_name["agent.decision--agent-runtime--asserted.json"])
    assert "invocation_id" not in raw["correlation"]

    dumped = EvidenceRecord(**raw).model_dump()
    assert dumped["correlation"]["invocation_id"] is None
    assert record_digest(dumped) != record_digest(raw)
    assert record_digest(dumped) != raw["record_digest"]

    with pytest.raises(ValidationError, match="invocation_id"):
        EvidenceRecord(**dumped)


@pytest.mark.parametrize("path", INVALID_FILES, ids=lambda p: p.name)
def test_deliberately_absent_combinations_are_rejected(path: Path) -> None:
    """Combinations in examples/README.md 'Combinations deliberately absent' fail."""
    with pytest.raises((ValueError, TypeError)):
        EvidenceRecord(**_load(path))


def test_every_record_kind_has_an_example() -> None:
    """Coverage: each v0.1 kind appears at least once across the fixtures."""
    kinds = {_load(p)["kind"] for p in EXAMPLE_FILES}
    assert kinds == {k.value for k in RecordKind}


@pytest.mark.parametrize(
    "mutate",
    [
        lambda r: {**r, "unknown_field": 1},
        lambda r: {**r, "trust": "Observed"},
        lambda r: {**r, "kind": "authz.decision"},
        lambda r: {**r, "schema_version": "0.2.0"},
        # strict mode must reject type coercion, e.g. the seed written as a string.
        lambda r: {**r, "payload": {**r["payload"], "seed": "1"}},
    ],
    ids=[
        "unknown_field",
        "trust_casing",
        "kind_payload_mismatch",
        "schema_version",
        "seed_wrong_type",
    ],
)
def test_tampered_examples_are_rejected(
    mutate: Callable[[dict[str, Any]], dict[str, Any]],
) -> None:
    """Tampering the models would accept is a parity bug; each must fail to construct."""
    base = _load(EXAMPLE_FILES[0])
    with pytest.raises((ValueError, TypeError)):
        EvidenceRecord(**mutate(base))
