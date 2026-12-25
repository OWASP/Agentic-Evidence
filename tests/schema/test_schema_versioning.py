# SPDX-License-Identifier: Apache-2.0
"""``schema_version`` acceptance (ADR-0021, issue #35).

A build accepts exactly its own MAJOR.MINOR with any patch number, and the record is
always validated against the build's own schema. The rule lives in two places, the
``schema_version`` pattern of each schema file and
``agentic_evidence.model.versioning``, so every case here runs against the record
schema, the gap schema, the bundle manifest schema and ``EvidenceRecord``, and all four
must agree.
"""

from __future__ import annotations

import copy
import re
from pathlib import Path
from typing import Any

import jsonschema
import pytest
from pydantic import ValidationError

from agentic_evidence.model.record import EvidenceRecord
from agentic_evidence.model.strict_json import load_record_json
from agentic_evidence.model.versioning import (
    SCHEMA_SERIES,
    SCHEMA_VERSION,
    UnsupportedSchemaVersionError,
    require_supported_schema_version,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_DIR = REPO_ROOT / "schemas" / "evidence" / f"v{SCHEMA_SERIES}"
RECORD_SCHEMA = SCHEMA_DIR / "record.schema.json"
MANIFEST_SCHEMA = SCHEMA_DIR / "bundle-manifest.schema.json"
GAP_SCHEMA = SCHEMA_DIR / "gap.schema.json"
EXAMPLE = SCHEMA_DIR / "examples" / "run.end--agent-runtime--asserted.json"
MANIFEST_DIR = Path(__file__).resolve().parent / "fixtures" / "bundle-manifest" / "valid"
MANIFEST = MANIFEST_DIR / "s2-no-influence-link.json"
GAP = Path(__file__).resolve().parent / "fixtures" / "gap" / "valid" / "high-with-one-subject.json"

ACCEPTED = ["0.1.0", "0.1.1", "0.1.7", "0.1.10", "0.1.123"]
REJECTED = [
    "0.2.0",  # the next minor: no multi-version acceptance in 0.x
    "0.0.9",  # an older minor
    "1.0.0",  # no major before OD-1
    "0.10.0",
    "0.1",  # not full semver
    "0.1.0.0",
    "0.1.01",  # leading zero
    "00.1.0",
    "0.1.-1",
    "0.1.0-rc.1",  # no pre-release or build suffix
    "0.1.0+build.5",
    "v0.1.0",
    " 0.1.0",
    "0.1.0 ",
    "0.1.0\n",  # Python's "$" matches before a final newline; the schema must not
    "0.1.0\r\n",
    "",
    "0.1.1\u0660",  # a non-ASCII digit: the digit class must stay [0-9], not \d
    "0.1.\uff11",  # a fullwidth digit
    "\uff10.1.0",
]


def _load(path: Path) -> dict[str, Any]:
    return load_record_json(path.read_text(encoding="utf-8"))


def _validator(path: Path) -> jsonschema.Draft202012Validator:
    schema = _load(path)
    jsonschema.Draft202012Validator.check_schema(schema)
    return jsonschema.Draft202012Validator(schema)


@pytest.fixture(scope="module")
def record_validator() -> jsonschema.Draft202012Validator:
    return _validator(RECORD_SCHEMA)


@pytest.fixture(scope="module")
def manifest_validator() -> jsonschema.Draft202012Validator:
    return _validator(MANIFEST_SCHEMA)


@pytest.fixture(scope="module")
def gap_validator() -> jsonschema.Draft202012Validator:
    return _validator(GAP_SCHEMA)


def _with_version(path: Path, version: object) -> dict[str, Any]:
    document = copy.deepcopy(_load(path))
    document["schema_version"] = version
    return document


def _record_accepted_by_model(raw: dict[str, Any]) -> bool:
    try:
        EvidenceRecord(**raw)
    except ValidationError:
        return False
    return True


def test_this_build_writes_a_version_it_accepts() -> None:
    assert SCHEMA_VERSION.startswith(SCHEMA_SERIES + ".")
    assert require_supported_schema_version(SCHEMA_VERSION) == SCHEMA_VERSION


@pytest.mark.parametrize("path", [RECORD_SCHEMA, GAP_SCHEMA, MANIFEST_SCHEMA], ids=lambda p: p.name)
def test_id_carries_major_minor_only(path: Path) -> None:
    """A patch release edits the file in place, so ``$id`` must not name the patch."""
    schema_id = _load(path)["$id"]
    assert re.fullmatch(
        rf"urn:owasp:agentic-evidence:schema:evidence:{re.escape(SCHEMA_SERIES)}:[a-z-]+", schema_id
    ), schema_id


@pytest.mark.parametrize("version", ACCEPTED)
def test_any_patch_of_this_series_is_accepted_everywhere(
    version: str,
    record_validator: jsonschema.Draft202012Validator,
    manifest_validator: jsonschema.Draft202012Validator,
    gap_validator: jsonschema.Draft202012Validator,
) -> None:
    record = _with_version(EXAMPLE, version)
    assert not list(record_validator.iter_errors(record))
    assert _record_accepted_by_model(record)
    assert not list(manifest_validator.iter_errors(_with_version(MANIFEST, version)))
    assert not list(gap_validator.iter_errors(_with_version(GAP, version)))


@pytest.mark.parametrize("version", REJECTED, ids=repr)
def test_other_versions_are_rejected_everywhere(
    version: str,
    record_validator: jsonschema.Draft202012Validator,
    manifest_validator: jsonschema.Draft202012Validator,
    gap_validator: jsonschema.Draft202012Validator,
) -> None:
    record = _with_version(EXAMPLE, version)
    assert list(record_validator.iter_errors(record)), "record schema accepted it"
    assert not _record_accepted_by_model(record), "EvidenceRecord accepted it"
    manifest = _with_version(MANIFEST, version)
    assert list(manifest_validator.iter_errors(manifest)), "manifest schema accepted it"
    gap = _with_version(GAP, version)
    assert list(gap_validator.iter_errors(gap)), "gap schema accepted it"


@pytest.mark.parametrize("version", [1, 0.1, None, ["0.1.0"]], ids=repr)
def test_a_non_string_version_is_rejected(
    version: object, record_validator: jsonschema.Draft202012Validator
) -> None:
    record = _with_version(EXAMPLE, version)
    assert list(record_validator.iter_errors(record))
    assert not _record_accepted_by_model(record)


def test_a_missing_version_is_rejected(record_validator: jsonschema.Draft202012Validator) -> None:
    record = _load(EXAMPLE)
    del record["schema_version"]
    assert list(record_validator.iter_errors(record))
    assert not _record_accepted_by_model(record)


def test_the_rejection_names_the_version_and_the_rule() -> None:
    with pytest.raises(ValidationError) as caught:
        EvidenceRecord(**_with_version(EXAMPLE, "0.2.0"))
    message = str(caught.value)
    assert "'0.2.0' is not supported" in message
    assert "0.1.x only (ADR-0021)" in message


def test_require_supported_schema_version_raises_its_own_error() -> None:
    with pytest.raises(UnsupportedSchemaVersionError, match=r"'1\.0\.0' is not supported"):
        require_supported_schema_version("1.0.0")
