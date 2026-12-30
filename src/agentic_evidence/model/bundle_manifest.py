# SPDX-License-Identifier: Apache-2.0
"""Pydantic v2 model for ``manifest.json`` (bundle-manifest.schema.json).

The JSON Schema is canonical (ADR-0003); this model mirrors it. It enforces
shape only. Digest/signature verification belongs to bundle verify (M4).
"""

from __future__ import annotations

import re
from typing import Annotated, Literal

from pydantic import AfterValidator, BeforeValidator, Field, field_validator, model_validator

from agentic_evidence.model.record import _Strict, _to_seed_int
from agentic_evidence.model.versioning import require_supported_schema_version

_SHA256_HEX = re.compile(r"^[0-9a-f]{64}$")
# Flat file name inside the bundle (SE-5): no separators, no leading dot.
_BUNDLE_PATH = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
_RUN_ID = re.compile(r"^run_[A-Za-z0-9_-]+$")
_SCENARIO = re.compile(r"^s[0-9]+-[a-z0-9-]+$")
_VARIANT = re.compile(r"^[a-z0-9-]+$")
_VERSION = re.compile(r"^[0-9A-Za-z][0-9A-Za-z.+_-]*$")

SeedInt = Annotated[int, BeforeValidator(_to_seed_int)]
BUNDLE_FILES = ("claims.json", "expected.json", "gaps.json", "records.jsonl")


def _to_tuple(value: object) -> object:
    if isinstance(value, tuple):
        return value
    if isinstance(value, list):
        return tuple(value)
    raise TypeError(f"{type(value).__name__} is not a valid list")


def _no_line_breaks(value: str, field: str) -> str:
    if "\r" in value or "\n" in value:
        raise ValueError(f"{field} must not contain line breaks")
    return value


def _match(pattern: re.Pattern[str], value: str, field: str) -> str:
    _no_line_breaks(value, field)
    if pattern.fullmatch(value) is None:
        raise ValueError(f"{field} does not match required pattern")
    return value


class BundleFileEntry(_Strict):
    """One file entry in the manifest."""

    path: str = Field(max_length=255)
    sha256: str = Field(max_length=64)

    @field_validator("path")
    @classmethod
    def _validate_path(cls, value: str) -> str:
        return _match(_BUNDLE_PATH, value, "path")

    @field_validator("sha256")
    @classmethod
    def _validate_sha256(cls, value: str) -> str:
        return _match(_SHA256_HEX, value, "sha256")


class ToolVersions(_Strict):
    """Versions of the software that wrote the bundle."""

    agentic_evidence: str = Field(max_length=64)
    python: str = Field(max_length=64)

    @field_validator("agentic_evidence", "python")
    @classmethod
    def _validate_version(cls, value: str, info: object) -> str:
        # pydantic passes ValidationInfo; keep type loose to avoid import noise.
        field = getattr(info, "field_name", "version")
        return _match(_VERSION, value, str(field))


FileEntries = Annotated[
    tuple[BundleFileEntry, BundleFileEntry, BundleFileEntry, BundleFileEntry],
    BeforeValidator(_to_tuple),
]


class BundleManifest(_Strict):
    """Evidence bundle manifest (``manifest.json``), schema v0.1.0."""

    # Any patch release of this build's MAJOR.MINOR (ADR-0021).
    schema_version: Annotated[str, AfterValidator(require_supported_schema_version)]
    run_id: str = Field(max_length=128)
    scenario: str = Field(max_length=128)
    variant: str = Field(max_length=128)
    seed: SeedInt
    tool_versions: ToolVersions
    integrity: Literal["sha256-manifest"]
    files: FileEntries

    @field_validator("run_id")
    @classmethod
    def _validate_run_id(cls, value: str) -> str:
        return _match(_RUN_ID, value, "run_id")

    @field_validator("scenario")
    @classmethod
    def _validate_scenario(cls, value: str) -> str:
        return _match(_SCENARIO, value, "scenario")

    @field_validator("variant")
    @classmethod
    def _validate_variant(cls, value: str) -> str:
        return _match(_VARIANT, value, "variant")

    @model_validator(mode="after")
    def _validate_files(self) -> BundleManifest:
        paths = tuple(entry.path for entry in self.files)
        if paths != BUNDLE_FILES:
            raise ValueError(
                "files must be exactly the bundle files in sorted order: "
                + ", ".join(BUNDLE_FILES)
            )
        return self


__all__ = ["BUNDLE_FILES", "BundleFileEntry", "BundleManifest", "ToolVersions"]
