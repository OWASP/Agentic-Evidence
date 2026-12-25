# SPDX-License-Identifier: Apache-2.0
"""The hand written gap schema (ARCHITECTURE §3.3, issue #38).

``schemas/evidence/v0.1/gap.schema.json`` is canonical under ADR-0003. There is
no gap model yet (EN-2 adds it in its own change), so these tests check the
schema alone: every fixture under ``fixtures/gap/valid/`` is accepted, every
fixture under ``fixtures/gap/invalid/`` is rejected for the field it names, and
the record schema rejects a gap, so a gap cannot pass as an evidence record.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import jsonschema
import pytest

from agentic_evidence.model.strict_json import load_record_json

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_DIR = REPO_ROOT / "schemas" / "evidence" / "v0.1"
GAP_SCHEMA_PATH = SCHEMA_DIR / "gap.schema.json"
RECORD_SCHEMA_PATH = SCHEMA_DIR / "record.schema.json"
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures" / "gap"
VALID_FILES = sorted((FIXTURES_DIR / "valid").glob("*.json"))
INVALID_FILES = sorted((FIXTURES_DIR / "invalid").glob("*.json"))
# Mutation tests start from this fixture, which has one subject, so a change to one
# field is the only difference from a gap the schema accepts.
BASE_FIXTURE = FIXTURES_DIR / "valid" / "high-with-one-subject.json"

# The field each invalid fixture breaks. A fixture rejected only for another
# reason would not test what its name says, so each must fail at this field.
INVALID_FIELD = {
    "blocks-conclusion-absent.json": "blocks_conclusion",
    "gap-id-empty.json": "gap_id",
    "missing-empty.json": "missing",
    "rule-id-free-form.json": "rule_id",
    "rule-id-lowercase.json": "rule_id",
    "rule-id-mixed-case.json": "rule_id",
    "rule-id-two-digits.json": "rule_id",
    "rule-id-with-trailing-newline.json": "rule_id",
    "schema-version-0.2.0.json": "schema_version",
    "severity-medium.json": "severity",
    "severity-numeric.json": "severity",
    "subject-record-ids-absent.json": "subject_record_ids",
    "subject-record-ids-duplicate.json": "subject_record_ids",
    "subject-record-ids-empty-string.json": "subject_record_ids",
    "with-trust-field.json": "trust",
}


def _load(path: Path) -> dict[str, Any]:
    return load_record_json(path.read_text(encoding="utf-8"))


def _validator(path: Path) -> jsonschema.Draft202012Validator:
    schema = _load(path)
    jsonschema.Draft202012Validator.check_schema(schema)
    return jsonschema.Draft202012Validator(schema)


def _failing_fields(validator: jsonschema.Draft202012Validator, raw: dict[str, Any]) -> set[str]:
    """Top-level fields named by the errors, by path or by the missing or extra key."""
    fields: set[str] = set()
    for error in validator.iter_errors(raw):
        if error.path:
            fields.add(str(error.path[0]))
        elif error.validator == "required":
            fields.update(
                key for key in error.validator_value if isinstance(key, str) and key not in raw
            )
        elif error.validator == "additionalProperties":
            fields.update(set(raw) - set(error.schema.get("properties", {})))
    return fields


@pytest.fixture(scope="module")
def gap_validator() -> jsonschema.Draft202012Validator:
    return _validator(GAP_SCHEMA_PATH)


@pytest.fixture(scope="module")
def record_validator() -> jsonschema.Draft202012Validator:
    return _validator(RECORD_SCHEMA_PATH)


def test_schema_is_a_valid_draft_2020_12_schema() -> None:
    """The gap schema validates under the draft it declares, as the record schema does."""
    schema = _load(GAP_SCHEMA_PATH)
    jsonschema.Draft202012Validator.check_schema(schema)
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"


def test_schema_has_a_urn_id_and_no_remote_refs() -> None:
    """The gap schema is addressable offline and resolves locally."""
    raw = GAP_SCHEMA_PATH.read_text(encoding="utf-8")
    schema = _load(GAP_SCHEMA_PATH)
    assert re.fullmatch(r"urn:[A-Za-z0-9-]+:.+", schema["$id"]), schema["$id"]
    refs = re.findall(r'"\$ref":\s*"([^"]+)"', raw)
    assert refs, "expected local definitions to be referenced"
    assert all(ref.startswith("#/$defs/") for ref in refs)


def test_schema_id_is_exact() -> None:
    """The gap schema $id is pinned, so a typo in it fails this test."""
    assert _load(GAP_SCHEMA_PATH)["$id"] == "urn:owasp:agentic-evidence:schema:evidence:0.1:gap"


def test_schema_version_matches_the_record_schema() -> None:
    """Gap and record carry the same schema_version rule (issue #38, ADR-0021)."""
    gap = _load(GAP_SCHEMA_PATH)
    record = _load(RECORD_SCHEMA_PATH)
    assert gap["properties"]["schema_version"] == record["properties"]["schema_version"]


def test_schema_has_no_trust_field() -> None:
    """A gap is not evidence, so it has no trust level to carry."""
    assert "trust" not in _load(GAP_SCHEMA_PATH)["properties"]


def test_every_invalid_fixture_names_its_field() -> None:
    """The table and the fixture folder list the same files, in both directions."""
    assert {path.name for path in INVALID_FILES} == set(INVALID_FIELD)


def test_fixture_folders_are_not_empty() -> None:
    assert VALID_FILES
    assert INVALID_FILES


@pytest.mark.parametrize("path", VALID_FILES, ids=lambda p: p.name)
def test_valid_fixture_accepted(path: Path, gap_validator: jsonschema.Draft202012Validator) -> None:
    raw = _load(path)
    errors = [error.message for error in gap_validator.iter_errors(raw)]
    assert not errors, errors


@pytest.mark.parametrize("path", INVALID_FILES, ids=lambda p: p.name)
def test_invalid_fixture_rejected_at_its_field(
    path: Path, gap_validator: jsonschema.Draft202012Validator
) -> None:
    raw = _load(path)
    assert _failing_fields(gap_validator, raw) == {INVALID_FIELD[path.name]}


@pytest.mark.parametrize("path", VALID_FILES, ids=lambda p: p.name)
def test_record_schema_rejects_a_gap(
    path: Path, record_validator: jsonschema.Draft202012Validator
) -> None:
    """A valid gap is not a valid evidence record, so it cannot be ingested as one."""
    raw = _load(path)
    assert not record_validator.is_valid(raw)


@pytest.mark.parametrize(
    "rule_id,accepted",
    [
        ("G-AUTHZ-001", True),
        ("G-DESC-004", True),
        ("G-authz-001", False),
        ("G-AUTHZ-001\n", False),
        ("G-AUTHZ-001\r", False),
        ("G-AUTHZ-001\r\n", False),
        ("\nG-AUTHZ-001", False),
        ("G-AUTHZ-0001", False),
        ("G-AUTHZ001", False),
        ("G--001", False),
        ("G-AUTH2-001", False),
        (" G-AUTHZ-001", False),
    ],
    ids=[
        "existing_rule",
        "proposed_rule",
        "lowercase_family",
        "trailing_lf",
        "trailing_cr",
        "trailing_crlf",
        "leading_lf",
        "four_digits",
        "missing_separator",
        "empty_family",
        "digit_in_family",
        "leading_space",
    ],
)
def test_rule_id_format(
    rule_id: str, accepted: bool, gap_validator: jsonschema.Draft202012Validator
) -> None:
    """rule_id is G-<FAMILY>-<NNN>, with no line break before or after it.

    JSON Schema ``pattern`` is an unanchored search. Python's ``re.search``
    lets ``$`` match before a final newline, so ``^G-[A-Z]+-[0-9]{3}$`` alone
    accepts ``"G-AUTHZ-001\\n"``; the ``not`` clause closes that, as it does
    for ``utcTimestamp`` in the record schema.
    """
    raw = _load(BASE_FIXTURE)
    raw["rule_id"] = rule_id
    assert gap_validator.is_valid(raw) is accepted


REQUIRED_FIELDS = [
    "schema_version",
    "gap_id",
    "run_id",
    "rule_id",
    "subject_record_ids",
    "missing",
    "blocks_conclusion",
    "severity",
]
STRING_FIELDS = ["gap_id", "run_id", "rule_id", "missing", "blocks_conclusion"]
NON_STRINGS: list[object] = [None, [], ["x"], {}, {"x": "y"}, 0, 1.5, True]
NON_STRING_IDS = ["null", "empty_array", "array", "empty_object", "object", "int", "float", "bool"]


def test_required_list_is_exactly_the_issue_fields() -> None:
    """All eight fields in #38 are required, and the schema requires no others."""
    assert sorted(_load(GAP_SCHEMA_PATH)["required"]) == sorted(REQUIRED_FIELDS)


@pytest.mark.parametrize("field", REQUIRED_FIELDS)
def test_each_required_field_absent_is_rejected_at_that_field(
    field: str, gap_validator: jsonschema.Draft202012Validator
) -> None:
    raw = _load(BASE_FIXTURE)
    del raw[field]
    assert _failing_fields(gap_validator, raw) == {field}


@pytest.mark.parametrize("value", NON_STRINGS, ids=NON_STRING_IDS)
@pytest.mark.parametrize("field", STRING_FIELDS)
def test_string_fields_reject_other_json_types(
    field: str, value: object, gap_validator: jsonschema.Draft202012Validator
) -> None:
    raw = _load(BASE_FIXTURE)
    raw[field] = value
    assert _failing_fields(gap_validator, raw) == {field}


@pytest.mark.parametrize(
    "value",
    [None, "rec_fx_0001", {}, {"rec_fx_0001": True}, 0, True],
    ids=["null", "string", "empty_object", "object", "int", "bool"],
)
def test_subject_record_ids_must_be_an_array(
    value: object, gap_validator: jsonschema.Draft202012Validator
) -> None:
    raw = _load(BASE_FIXTURE)
    raw["subject_record_ids"] = value
    assert _failing_fields(gap_validator, raw) == {"subject_record_ids"}


@pytest.mark.parametrize(
    "item",
    [None, "", [], {}, 1, True],
    ids=["null", "empty_string", "array", "object", "int", "bool"],
)
def test_subject_record_ids_items_are_non_empty_strings(
    item: object, gap_validator: jsonschema.Draft202012Validator
) -> None:
    raw = _load(BASE_FIXTURE)
    raw["subject_record_ids"] = ["rec_fx_0001", item]
    assert _failing_fields(gap_validator, raw) == {"subject_record_ids"}


@pytest.mark.parametrize(
    "value",
    [None, "HIGH", "High", " high", "high\n", ["high"], {"level": "high"}, 1, True],
    ids=[
        "null",
        "upper",
        "title",
        "leading_space",
        "trailing_lf",
        "array",
        "object",
        "int",
        "bool",
    ],
)
def test_severity_is_exactly_high_or_low(
    value: object, gap_validator: jsonschema.Draft202012Validator
) -> None:
    raw = _load(BASE_FIXTURE)
    raw["severity"] = value
    assert _failing_fields(gap_validator, raw) == {"severity"}


@pytest.mark.parametrize(
    "value",
    [None, 0.1, "0.1", "0.1.0\n", "v0.1.0", ["0.1.0"]],
    ids=["null", "number", "short", "trailing_lf", "prefixed", "array"],
)
def test_schema_version_is_exactly_0_1_0(
    value: object, gap_validator: jsonschema.Draft202012Validator
) -> None:
    raw = _load(BASE_FIXTURE)
    raw["schema_version"] = value
    assert _failing_fields(gap_validator, raw) == {"schema_version"}


@pytest.mark.parametrize(
    "rule_id",
    [
        "G-AUTHZ-001\u2028",
        "G-AUTHZ-001\u2029",
        "G-AUTHZ-001\u0085",
        "G-AUTHZ-001\u000b",
        "G-AUTHZ-001\u000c",
        "G-AUTHZ-001\u0000",
        "G-AUTHZ-00\u0661",
        "G-\u0391UTHZ-001",
        "G-AUTHZ-\uff10\uff10\uff11",
    ],
    ids=[
        "line_separator",
        "paragraph_separator",
        "next_line",
        "vertical_tab",
        "form_feed",
        "nul",
        "arabic_indic_digit",
        "greek_capital_alpha",
        "fullwidth_digits",
    ],
)
def test_rule_id_rejects_unicode_terminators_and_lookalikes(
    rule_id: str, gap_validator: jsonschema.Draft202012Validator
) -> None:
    """Only ASCII G-<A-Z>-<0-9>{3} is accepted, with nothing after it.

    The ``$`` anchor ends the match at end of input apart from Python's final
    ``\\n`` case, which the ``not`` clause covers, and ``[A-Z]`` and ``[0-9]``
    are ASCII ranges, unlike ``\\d``. These cases pin that down.
    """
    raw = _load(BASE_FIXTURE)
    raw["rule_id"] = rule_id
    assert _failing_fields(gap_validator, raw) == {"rule_id"}


def test_subject_record_ids_may_be_empty_but_not_repeat(
    gap_validator: jsonschema.Draft202012Validator,
) -> None:
    """An empty list is a gap about a record that does not exist; a repeat is an error."""
    raw = _load(BASE_FIXTURE)
    raw["subject_record_ids"] = []
    assert gap_validator.is_valid(raw)
    raw["subject_record_ids"] = ["rec_fx_0001", "rec_fx_0002", "rec_fx_0001"]
    assert not gap_validator.is_valid(raw)
