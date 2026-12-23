# SPDX-License-Identifier: Apache-2.0
"""The hand written bundle manifest schema (issue #37, ARCHITECTURE section 8).

``schemas/evidence/v0.1/bundle-manifest.schema.json`` is the contract for
``manifest.json``. No bundle writer or pydantic model exists yet (M4), so these
tests check the schema alone: the valid fixtures pass, and each property the
issue asks for is enforced by a mutation that has to fail.
"""

from __future__ import annotations

import copy
import re
from pathlib import Path
from typing import Any

import jsonschema
import pytest

from agentic_evidence.model.strict_json import load_record_json

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = REPO_ROOT / "schemas" / "evidence" / "v0.1" / "bundle-manifest.schema.json"
VALID_DIR = Path(__file__).resolve().parent / "fixtures" / "bundle-manifest" / "valid"
VALID_FILES = sorted(VALID_DIR.glob("*.json"))
BUNDLE_FILES = ["claims.json", "expected.json", "gaps.json", "records.jsonl"]


def _load(path: Path) -> dict[str, Any]:
    return load_record_json(path.read_text(encoding="utf-8"))


def _accepted(validator: jsonschema.Draft202012Validator, raw: object) -> bool:
    return not list(validator.iter_errors(raw))


@pytest.fixture(scope="module")
def validator() -> jsonschema.Draft202012Validator:
    schema = _load(SCHEMA_PATH)
    jsonschema.Draft202012Validator.check_schema(schema)
    return jsonschema.Draft202012Validator(schema)


@pytest.fixture
def manifest() -> dict[str, Any]:
    return _load(VALID_DIR / "s2-no-influence-link.json")


def test_schema_is_a_valid_draft_2020_12_schema() -> None:
    schema = _load(SCHEMA_PATH)
    jsonschema.Draft202012Validator.check_schema(schema)
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"


def test_schema_has_a_urn_id_and_no_remote_refs() -> None:
    raw = SCHEMA_PATH.read_text(encoding="utf-8")
    schema = _load(SCHEMA_PATH)
    assert schema["$id"] == "urn:owasp:agentic-evidence:schema:evidence:0.1.0:bundle-manifest"
    refs = re.findall(r'"\$ref":\s*"([^"]+)"', raw)
    assert refs, "expected local definitions to be referenced"
    assert all(ref.startswith("#/$defs/") for ref in refs)


def test_schema_states_the_integrity_limit_plainly() -> None:
    """The issue asks the description to say what a SHA-256 manifest can't do."""
    description = _load(SCHEMA_PATH)["description"]
    assert "accidental change" in description
    assert "not signed" in description
    assert "not tamper-proof" in description


def test_valid_fixtures_exist() -> None:
    assert VALID_FILES, "expected at least one valid manifest fixture"


@pytest.mark.parametrize("path", VALID_FILES, ids=lambda p: p.name)
def test_valid_fixture_accepted(path: Path, validator: jsonschema.Draft202012Validator) -> None:
    raw = _load(path)
    found = "; ".join(e.message for e in validator.iter_errors(raw))
    assert not found, found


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
def test_every_top_level_field_is_required(
    field: str, manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    """Without scenario, variant and seed a bundle can't be reproduced (DT-1)."""
    del manifest[field]
    assert not _accepted(validator, manifest)


def test_unknown_top_level_field_rejected(
    manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    manifest["signature"] = "MEUCIQ-not-a-real-signature"
    assert not _accepted(validator, manifest)


@pytest.mark.parametrize("version", ["0.2.0", "0.1", "1.0.0", 1])
def test_other_schema_versions_rejected(
    version: object, manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    manifest["schema_version"] = version
    assert not _accepted(validator, manifest)


@pytest.mark.parametrize(
    "integrity", ["sha256-signed", "dsse", "sigstore", "SHA256-MANIFEST", "", None]
)
def test_integrity_is_constant(
    integrity: object, manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    """No manifest can claim more than a SHA-256 manifest provides (EV-7, ADR-0009)."""
    manifest["integrity"] = integrity
    assert not _accepted(validator, manifest)


@pytest.mark.parametrize(
    "seed,accepted",
    [(0, True), (42, True), (1.0, True), (1.5, False), ("42", False), (True, False), (None, False)],
    ids=["zero", "int", "integral_float", "fractional_float", "string", "bool", "null"],
)
def test_seed_matches_record_schema_behaviour(
    seed: object,
    accepted: bool,
    manifest: dict[str, Any],
    validator: jsonschema.Draft202012Validator,
) -> None:
    """Same seed rule as run.start in record.schema.json."""
    manifest["seed"] = seed
    assert _accepted(validator, manifest) is accepted


@pytest.mark.parametrize(
    "field,value,accepted",
    [
        ("scenario", "s1-benign", True),
        ("scenario", "s3-descriptor-modification", True),
        ("scenario", "S2-retrieval-poisoning", False),
        ("scenario", "retrieval-poisoning", False),
        ("scenario", "s2", False),
        ("scenario", "s2-retrieval-poisoning\n", False),
        ("scenario", "s2-../../etc", False),
        ("variant", "full", True),
        ("variant", "with-influence-link", True),
        ("variant", "No-Influence-Link", False),
        ("variant", "no_influence_link", False),
        ("variant", "", False),
        ("variant", "full\n", False),
        ("run_id", "run_ex_0001", True),
        ("run_id", "run_", False),
        ("run_id", "ex_0001", False),
        ("run_id", "run_../x", False),
        ("run_id", "run_ex_0001\n", False),
    ],
)
def test_identifier_patterns(
    field: str,
    value: str,
    accepted: bool,
    manifest: dict[str, Any],
    validator: jsonschema.Draft202012Validator,
) -> None:
    manifest[field] = value
    assert _accepted(validator, manifest) is accepted


@pytest.mark.parametrize(
    "tool_versions",
    [
        {"agentic_evidence": "0.1.0"},
        {"python": "3.12.8"},
        {"agentic_evidence": "0.1.0", "python": "3.12.8", "node": "22.0.0"},
        {"agentic_evidence": "", "python": "3.12.8"},
        {"agentic_evidence": "0.1.0", "python": "3.12.8\n"},
        {"agentic_evidence": 1, "python": "3.12.8"},
    ],
    ids=["no_python", "no_agentic_evidence", "unknown_tool", "empty", "newline", "number"],
)
def test_tool_versions_rejected(
    tool_versions: object,
    manifest: dict[str, Any],
    validator: jsonschema.Draft202012Validator,
) -> None:
    manifest["tool_versions"] = tool_versions
    assert not _accepted(validator, manifest)


@pytest.mark.parametrize(
    "path",
    [
        "../records.jsonl",
        "..",
        ".",
        "/records.jsonl",
        "dir/records.jsonl",
        "dir\\records.jsonl",
        "C:records.jsonl",
        ".hidden",
        "Records.jsonl",
        "records.jsonl\n",
        "records.jsonl\x00",
        "",
    ],
    ids=[
        "parent_traversal",
        "dot_dot",
        "dot",
        "absolute",
        "nested",
        "backslash",
        "drive",
        "hidden",
        "uppercase",
        "trailing_newline",
        "nul",
        "empty",
    ],
)
def test_unsafe_paths_rejected_before_extraction(
    path: str, manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    """Path traversal and absolute paths are rejected by the schema itself (SE-5)."""
    manifest["files"][3]["path"] = path
    assert not _accepted(validator, manifest)


def test_bundle_path_pattern_rejects_traversal_on_its_own() -> None:
    """The SE-5 pattern holds even if the fixed file list is relaxed later."""
    schema = _load(SCHEMA_PATH)
    path_schema = {"$defs": schema["$defs"], "$ref": "#/$defs/bundlePath"}
    path_validator = jsonschema.Draft202012Validator(path_schema)
    for path in ["..", ".", "../x", "/x", "a/b", "a\\b", "x\n", ".x"]:
        assert not _accepted(path_validator, path), path
    for path in BUNDLE_FILES:
        assert _accepted(path_validator, path), path


def test_files_are_exactly_the_bundle_files_sorted(manifest: dict[str, Any]) -> None:
    assert [f["path"] for f in manifest["files"]] == BUNDLE_FILES == sorted(BUNDLE_FILES)


def test_unsorted_files_rejected(
    manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    """Files are sorted by path (DT-3)."""
    manifest["files"].reverse()
    assert not _accepted(validator, manifest)


@pytest.mark.parametrize("index", range(len(BUNDLE_FILES)))
def test_missing_file_rejected(
    index: int, manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    del manifest["files"][index]
    assert not _accepted(validator, manifest)


@pytest.mark.parametrize("extra", ["SHA256SUMS", "manifest.json", "zzz.json"])
def test_extra_file_rejected(
    extra: str, manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    """SHA256SUMS and the manifest itself are not listed; nor is anything outside §8."""
    manifest["files"].append({"path": extra, "sha256": "0" * 64})
    assert not _accepted(validator, manifest)


def test_duplicate_file_rejected(
    manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    manifest["files"][1] = copy.deepcopy(manifest["files"][0])
    assert not _accepted(validator, manifest)


@pytest.mark.parametrize(
    "digest",
    [
        "sha256:" + "a" * 64,
        "A" * 64,
        "a" * 63,
        "a" * 65,
        "g" * 64,
        "a" * 64 + "\n",
        "",
    ],
    ids=["prefixed", "uppercase", "short", "long", "not_hex", "trailing_newline", "empty"],
)
def test_bad_digest_rejected(
    digest: str, manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    manifest["files"][0]["sha256"] = digest
    assert not _accepted(validator, manifest)


@pytest.mark.parametrize(
    "entry",
    [
        {"path": "claims.json"},
        {"sha256": "0" * 64},
        {"path": "claims.json", "sha256": "0" * 64, "size": 10},
        "claims.json",
    ],
    ids=["no_digest", "no_path", "unknown_field", "not_an_object"],
)
def test_malformed_file_entry_rejected(
    entry: object, manifest: dict[str, Any], validator: jsonschema.Draft202012Validator
) -> None:
    manifest["files"][0] = entry
    assert not _accepted(validator, manifest)
