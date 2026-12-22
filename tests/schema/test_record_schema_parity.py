# SPDX-License-Identifier: Apache-2.0
"""Real parity between the hand written record schema and the pydantic model.

ADR-0003 makes ``schemas/evidence/v0.1/record.schema.json`` the canonical
contract; the pydantic models mirror it. A generated schema cannot detect drift
because it changes whenever the model changes. This test instead requires every
hand written example to pass both artifacts, and every deliberately absent
combination from ``examples/README.md`` to fail both.
"""

from __future__ import annotations

import copy
import re
from pathlib import Path
from typing import Any

import jsonschema
import pytest
from pydantic import ValidationError

from agentic_evidence.model.record import EvidenceRecord, RunStartPayload
from agentic_evidence.model.strict_json import load_record_json

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = REPO_ROOT / "schemas" / "evidence" / "v0.1" / "record.schema.json"
EXAMPLES_DIR = REPO_ROOT / "schemas" / "evidence" / "v0.1" / "examples"
EXAMPLE_FILES = sorted(EXAMPLES_DIR.glob("*.json"))
INVALID_FILES = sorted((Path(__file__).resolve().parent / "fixtures" / "invalid").glob("*.json"))


def _load(path: Path) -> dict[str, Any]:
    return load_record_json(path.read_text(encoding="utf-8"))


def _errors(validator: jsonschema.Draft202012Validator, raw: dict[str, Any]) -> str:
    found = sorted(validator.iter_errors(raw), key=lambda e: list(e.path))
    return "; ".join(f"{list(e.path)!r}: {e.message}" for e in found)


@pytest.fixture(scope="module")
def validator() -> jsonschema.Draft202012Validator:
    schema = _load(SCHEMA_PATH)
    jsonschema.Draft202012Validator.check_schema(schema)
    return jsonschema.Draft202012Validator(schema)


def test_schema_is_a_valid_draft_2020_12_schema() -> None:
    """The canonical schema validates under the draft it declares."""
    schema = _load(SCHEMA_PATH)
    jsonschema.Draft202012Validator.check_schema(schema)
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"


def test_schema_has_a_urn_id_and_no_remote_refs() -> None:
    """The published contract is addressable offline and resolves locally."""
    raw = SCHEMA_PATH.read_text(encoding="utf-8")
    schema = _load(SCHEMA_PATH)
    assert re.fullmatch(r"urn:[A-Za-z0-9-]+:.+", schema["$id"]), schema["$id"]
    refs = re.findall(r'"\$ref":\s*"([^"]+)"', raw)
    assert refs, "expected local definitions to be referenced"
    assert all(ref.startswith("#/$defs/") for ref in refs)
    assert not re.search(r'"\$ref":\s*"https?://', raw)


@pytest.mark.parametrize("path", EXAMPLE_FILES, ids=lambda p: p.name)
def test_example_accepted_by_schema_and_model(
    path: Path, validator: jsonschema.Draft202012Validator
) -> None:
    """The canonical schema and the model accept the same valid fixture."""
    raw = _load(path)
    EvidenceRecord(**raw)
    assert not _errors(validator, raw), _errors(validator, raw)


@pytest.mark.parametrize("path", INVALID_FILES, ids=lambda p: p.name)
def test_invalid_fixture_rejected_by_schema_and_model(
    path: Path, validator: jsonschema.Draft202012Validator
) -> None:
    """A combination rejected by the model is also rejected by the schema."""
    raw = _load(path)
    with pytest.raises((ValueError, TypeError)):
        EvidenceRecord(**raw)
    assert _errors(validator, raw), "schema accepted a deliberately absent combination"


@pytest.mark.parametrize(
    "field,value,accepted",
    [
        ("event_time", "2026-01-01T00:00:01Z", True),
        ("event_time", "2026-01-01T00:00:01.123Z", True),
        ("collected_at", "2026-01-01T00:00:01Z", True),
        ("event_time", "yesterday", False),
        ("event_time", "2026-01-01T00:00:01+00:00", False),
        ("collected_at", "2026-01-01 00:00:01Z", False),
        ("event_time", "2026-01-01T24:00:01Z", False),
        ("collected_at", "2026-13-01T00:00:01Z", False),
        ("event_time", "\u0663026-01-15T12:30:45.123Z", False),
        ("event_time", "2026-\u066301-15T12:30:45.123Z", False),
        ("event_time", "2026-01-\u06635T12:30:45.123Z", False),
        ("event_time", "2026-01-15T\u06632:30:45.123Z", False),
        ("event_time", "2026-01-15T12:\u066330:45.123Z", False),
        ("event_time", "2026-01-15T12:30:\u06635.123Z", False),
        ("event_time", "2026-01-15T12:30:45.\u066323Z", False),
    ],
    ids=[
        "event_time_no_fraction",
        "event_time_fraction",
        "collected_at_no_fraction",
        "event_time_word",
        "event_time_offset",
        "collected_at_space_separator",
        "event_time_hour_24",
        "collected_at_month_13",
        "event_time_non_ascii_year",
        "event_time_non_ascii_month",
        "event_time_non_ascii_day",
        "event_time_non_ascii_hour",
        "event_time_non_ascii_minute",
        "event_time_non_ascii_second",
        "event_time_non_ascii_fraction",
    ],
)
def test_timestamp_format_agrees_between_schema_and_model(
    field: str, value: str, accepted: bool, validator: jsonschema.Draft202012Validator
) -> None:
    """Both artifacts enforce RFC 3339 UTC with a Z suffix, as in the examples."""
    raw = _load(EXAMPLES_DIR / "run.start--agent-runtime--asserted.json")
    mutated = copy.deepcopy(raw)
    mutated[field] = value
    assert (not _errors(validator, mutated)) is accepted
    if accepted:
        EvidenceRecord(**mutated)
    else:
        with pytest.raises((ValueError, TypeError)):
            EvidenceRecord(**mutated)


@pytest.mark.parametrize(
    "position",
    [0, 5, 8, 11, 14, 17, 20],
    ids=["year", "month", "day", "hour", "minute", "second", "fraction"],
)
def test_non_ascii_digit_anywhere_fails_the_rfc3339_check(position: int) -> None:
    """A non-ASCII digit at any position fails the pattern check, not only parsing.

    The Arabic-Indic digit (written as an escape so the diff shows it) must be
    rejected by the RFC 3339 pattern itself: if a digit class in the model
    pattern regressed to a Unicode-aware class, the value would instead fail
    later as a calendar datetime and this message assertion would fail.
    """
    valid = "2026-01-15T12:30:45.123Z"
    mutated = copy.deepcopy(_load(EXAMPLES_DIR / "run.start--agent-runtime--asserted.json"))
    mutated["event_time"] = valid[:position] + "\u0663" + valid[position + 1 :]
    with pytest.raises(ValidationError) as excinfo:
        EvidenceRecord(**mutated)
    assert "must be RFC 3339 UTC with a Z suffix" in str(excinfo.value)


@pytest.mark.parametrize(
    "seed,accepted",
    [(1, True), (1.0, True), (1.5, False), ("1", False), (True, False)],
    ids=["int", "integral_float", "fractional_float", "string", "bool"],
)
def test_seed_behaviour_agrees_between_schema_and_model(
    seed: object, accepted: bool, validator: jsonschema.Draft202012Validator
) -> None:
    """One seed behaviour in both artifacts: integral numbers normalize to int.

    JSON Schema ``integer`` accepts a number with a zero fractional part such
    as ``1.0`` and ``multipleOf: 1`` does not change that, while a fractional
    number, a string and a boolean are rejected. The model mirrors that
    acceptance and normalizes ``1.0`` to the integer ``1``, so the ``1.0``
    case is a valid parity case rather than an invalid fixture.
    """
    raw = _load(EXAMPLES_DIR / "run.start--agent-runtime--asserted.json")
    mutated = copy.deepcopy(raw)
    mutated["payload"]["seed"] = seed
    schema_accepted = not _errors(validator, mutated)
    assert schema_accepted is accepted
    if accepted:
        record = EvidenceRecord(**mutated)
        assert isinstance(record.payload, RunStartPayload)
        assert record.payload.seed == 1
        assert type(record.payload.seed) is int
    else:
        with pytest.raises((ValueError, TypeError)):
            EvidenceRecord(**mutated)
