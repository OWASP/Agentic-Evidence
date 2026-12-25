# SPDX-License-Identifier: Apache-2.0
"""Parity: BundleManifest model matches bundle-manifest.schema.json (issue #122)."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import jsonschema
import pytest
from pydantic import ValidationError

from agentic_evidence.model.bundle_manifest import BundleManifest
from agentic_evidence.model.strict_json import load_record_json

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = REPO_ROOT / "schemas" / "evidence" / "v0.1" / "bundle-manifest.schema.json"
VALID_DIR = Path(__file__).resolve().parent / "fixtures" / "bundle-manifest" / "valid"
VALID_FILES = sorted(VALID_DIR.glob("*.json"))


def _load(path: Path) -> dict[str, Any]:
    return load_record_json(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def validator() -> jsonschema.Draft202012Validator:
    schema = _load(SCHEMA_PATH)
    jsonschema.Draft202012Validator.check_schema(schema)
    return jsonschema.Draft202012Validator(schema)


@pytest.fixture
def manifest() -> dict[str, Any]:
    return _load(VALID_DIR / "s2-no-influence-link.json")


def _schema_accepts(validator: jsonschema.Draft202012Validator, raw: object) -> bool:
    return not list(validator.iter_errors(raw))


def _model_accepts(raw: object) -> bool:
    try:
        BundleManifest.model_validate(raw)
    except (ValidationError, TypeError, ValueError):
        return False
    return True


def _assert_parity(
    validator: jsonschema.Draft202012Validator, raw: object, *, accepted: bool
) -> None:
    assert _schema_accepts(validator, raw) is accepted
    assert _model_accepts(raw) is accepted


@pytest.mark.parametrize("path", VALID_FILES, ids=lambda p: p.name)
def test_valid_fixture_accepted(path: Path, validator: jsonschema.Draft202012Validator) -> None:
    raw = _load(path)
    _assert_parity(validator, raw, accepted=True)
    model = BundleManifest.model_validate(raw)
    assert model.run_id == raw["run_id"]


@pytest.mark.parametrize(
    "field",
    [
        "schema_version",
        "run_id",
        "scenario",
        "variant",
        "seed",
        "tool_versions",
        "integrity",
        "files",
    ],
)
def test_missing_required_field_rejected(
    field: str, manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    del manifest[field]
    _assert_parity(validator, manifest, accepted=False)


@pytest.mark.parametrize(
    "field",
    [
        "schema_version",
        "run_id",
        "scenario",
        "variant",
        "seed",
        "tool_versions",
        "integrity",
        "files",
    ],
)
def test_null_required_field_rejected(
    field: str, manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    manifest[field] = None
    _assert_parity(validator, manifest, accepted=False)


def test_unknown_top_level_field_rejected(
    manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    manifest["signature"] = "MEUCIQ-not-a-real-signature"
    _assert_parity(validator, manifest, accepted=False)


@pytest.mark.parametrize(
    "field,value",
    [
        ("run_id", "run_ex_0001\n"),
        ("scenario", "s2-retrieval-poisoning\n"),
        ("variant", "full\n"),
    ],
)
def test_trailing_newline_rejected(
    field: str, value: str, manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    manifest[field] = value
    _assert_parity(validator, manifest, accepted=False)


def test_tool_version_trailing_newline_rejected(
    manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    manifest["tool_versions"]["python"] = "3.12.8\n"
    _assert_parity(validator, manifest, accepted=False)


@pytest.mark.parametrize(
    "seed,accepted",
    [(1.0, True), (1.5, False), ("1", False), (True, False)],
)
def test_seed_cases(
    seed: object,
    accepted: bool,
    manifest: dict[str, Any],
    validator: jsonschema.Draft202012Validator,
) -> None:
    manifest["seed"] = seed
    _assert_parity(validator, manifest, accepted=accepted)


@pytest.mark.parametrize(
    "integrity", ["sha256-signed", "dsse", "sigstore", "SHA256-MANIFEST", "", None]
)
def test_integrity_values_other_than_sha256_manifest_rejected(
    integrity: object, manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    manifest["integrity"] = integrity
    _assert_parity(validator, manifest, accepted=False)


def test_missing_file_rejected(
    manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    del manifest["files"][1]
    _assert_parity(validator, manifest, accepted=False)


def test_repeated_file_rejected(
    manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    manifest["files"][1] = copy.deepcopy(manifest["files"][0])
    _assert_parity(validator, manifest, accepted=False)


def test_extra_file_rejected(
    manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    manifest["files"].append({"path": "zzz.json", "sha256": "0" * 64})
    _assert_parity(validator, manifest, accepted=False)


def test_out_of_order_files_rejected(
    manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    manifest["files"].reverse()
    _assert_parity(validator, manifest, accepted=False)


@pytest.mark.parametrize(
    "path",
    ["../records.jsonl", "/records.jsonl", "dir/records.jsonl", "dir\\records.jsonl", "."],
)
def test_unsafe_paths_rejected(
    path: str, manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    manifest["files"][3]["path"] = path
    _assert_parity(validator, manifest, accepted=False)
