# SPDX-License-Identifier: Apache-2.0
"""Gap model parity against the canonical v0.1 JSON Schema."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest
from pydantic import ValidationError

from agentic_evidence.model import EvidenceRecord, Gap
from agentic_evidence.model.strict_json import load_record_json

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_DIR = ROOT / "schemas" / "evidence" / "v0.1"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "gap"

VALID_FILES = sorted((FIXTURES / "valid").glob("*.json"))
INVALID_FILES = sorted((FIXTURES / "invalid").glob("*.json"))


@pytest.fixture(scope="module")
def gap_validator() -> jsonschema.Draft202012Validator:
    schema = load_record_json((SCHEMA_DIR / "gap.schema.json").read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    return jsonschema.Draft202012Validator(schema)


def test_fixture_sets_are_not_empty() -> None:
    assert VALID_FILES
    assert INVALID_FILES


@pytest.mark.parametrize("path", VALID_FILES, ids=lambda p: p.name)
def test_valid_fixture_parity(
    path: Path,
    gap_validator: jsonschema.Draft202012Validator,
) -> None:
    raw = path.read_text(encoding="utf-8")
    data = load_record_json(raw)

    gap_validator.validate(data)
    model = Gap.model_validate_json(raw, strict=True)

    serialized = model.model_dump_json()
    dumped = load_record_json(serialized)

    gap_validator.validate(dumped)
    assert dumped == data
    assert Gap.model_validate_json(serialized, strict=True) == model


@pytest.mark.parametrize("path", INVALID_FILES, ids=lambda p: p.name)
def test_invalid_fixture_parity(
    path: Path,
    gap_validator: jsonschema.Draft202012Validator,
) -> None:
    raw = path.read_text(encoding="utf-8")
    data = load_record_json(raw)

    assert not gap_validator.is_valid(data)
    with pytest.raises((ValidationError, TypeError)):
        Gap.model_validate_json(raw, strict=True)


@pytest.mark.parametrize("path", VALID_FILES, ids=lambda p: p.name)
def test_gap_cannot_validate_as_evidence(path: Path) -> None:
    raw = path.read_text(encoding="utf-8")
    Gap.model_validate_json(raw, strict=True)

    schema = load_record_json((SCHEMA_DIR / "record.schema.json").read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)

    assert not validator.is_valid(json.loads(raw))
    with pytest.raises((ValidationError, TypeError)):
        EvidenceRecord.model_validate_json(raw, strict=True)


REQUIRED_FIELDS = (
    "schema_version",
    "gap_id",
    "run_id",
    "rule_id",
    "subject_record_ids",
    "missing",
    "blocks_conclusion",
    "severity",
)


def _base_gap() -> dict[str, object]:
    return load_record_json(
        (FIXTURES / "valid" / "high-with-one-subject.json").read_text(encoding="utf-8")
    )


def _assert_rejected(
    data: dict[str, object],
    field: str,
    validator: jsonschema.Draft202012Validator,
) -> None:
    assert not validator.is_valid(data)

    with pytest.raises(ValidationError) as exc:
        Gap.model_validate_json(json.dumps(data), strict=True)

    assert any(error["loc"] and error["loc"][0] == field for error in exc.value.errors())


@pytest.mark.parametrize("field", REQUIRED_FIELDS)
def test_required_field_missing(
    field: str,
    gap_validator: jsonschema.Draft202012Validator,
) -> None:
    data = _base_gap()
    del data[field]
    _assert_rejected(data, field, gap_validator)


@pytest.mark.parametrize("field", REQUIRED_FIELDS)
def test_required_field_null(
    field: str,
    gap_validator: jsonschema.Draft202012Validator,
) -> None:
    data = _base_gap()
    data[field] = None
    _assert_rejected(data, field, gap_validator)


@pytest.mark.parametrize("field", REQUIRED_FIELDS)
@pytest.mark.parametrize("value", [0, 1, 1.5, True, False, {}])
def test_wrong_field_types(
    field: str,
    value: object,
    gap_validator: jsonschema.Draft202012Validator,
) -> None:
    data = _base_gap()
    data[field] = value
    _assert_rejected(data, field, gap_validator)


@pytest.mark.parametrize("field", ["trust", "unknown_field"])
def test_forbidden_extra_fields(
    field: str,
    gap_validator: jsonschema.Draft202012Validator,
) -> None:
    data = _base_gap()
    data[field] = "observed"
    _assert_rejected(data, field, gap_validator)


@pytest.mark.parametrize(
    "value",
    [
        "G-TEST-001\n",
        "G-TEST-001\r",
        "G-TEST-001\u2028",
        "G-TEST-\u0660\u0660\u0661",
        "G-test-001",
        "G-TEST-01",
        "G-TEST-0001",
    ],
)
def test_invalid_rule_ids(
    value: str,
    gap_validator: jsonschema.Draft202012Validator,
) -> None:
    data = _base_gap()
    data["rule_id"] = value
    _assert_rejected(data, "rule_id", gap_validator)


@pytest.mark.parametrize(
    "value",
    [
        ["a", "a"],
        [""],
        [None],
        [True],
        [1],
        [{}],
        [["a"]],
        "a",
    ],
)
def test_invalid_subject_record_ids(
    value: object,
    gap_validator: jsonschema.Draft202012Validator,
) -> None:
    data = _base_gap()
    data["subject_record_ids"] = value
    _assert_rejected(data, "subject_record_ids", gap_validator)


@pytest.mark.parametrize("subjects", [[], ["a"], ["b", "a"]])
def test_valid_subject_record_ids(
    subjects: list[str],
    gap_validator: jsonschema.Draft202012Validator,
) -> None:
    data = _base_gap()
    data["subject_record_ids"] = subjects

    gap_validator.validate(data)
    model = Gap.model_validate_json(json.dumps(data), strict=True)

    assert model.subject_record_ids == tuple(subjects)

    dumped = load_record_json(model.model_dump_json())
    gap_validator.validate(dumped)
    assert dumped == data


def test_model_structural_contract() -> None:
    schema = load_record_json((SCHEMA_DIR / "gap.schema.json").read_text(encoding="utf-8"))

    fields = Gap.model_fields

    assert set(fields) == set(schema["properties"])
    assert set(fields) == set(REQUIRED_FIELDS)
    assert {name for name, field in fields.items() if field.is_required()} == set(
        schema["required"]
    )

    assert schema["additionalProperties"] is False
    assert Gap.model_config["extra"] == "forbid"
    assert Gap.model_config["strict"] is True
    assert Gap.model_config["frozen"] is True
    assert "trust" not in fields


def test_gap_model_is_frozen() -> None:
    model = Gap.model_validate_json(json.dumps(_base_gap()), strict=True)

    assert isinstance(model.subject_record_ids, tuple)

    with pytest.raises(ValidationError, match="frozen_instance"):
        model.severity = "low"


@pytest.mark.parametrize("path", VALID_FILES, ids=lambda p: p.name)
def test_gap_strict_ingestion(path: Path) -> None:
    raw = path.read_text(encoding="utf-8")
    data = load_record_json(raw)
    model = Gap.model_validate(data, strict=True)
    assert model.model_dump(mode="json") == data


@pytest.mark.parametrize("severity", ["high", "medium"])
def test_gap_strict_ingestion_rejects_duplicate_keys(
    severity: str,
) -> None:
    raw = json.dumps(_base_gap())
    duplicate = '{"severity":' + json.dumps(severity) + "," + raw[1:]

    with pytest.raises(ValueError, match="duplicate JSON key"):
        Gap.model_validate(load_record_json(duplicate), strict=True)
