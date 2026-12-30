# SPDX-License-Identifier: Apache-2.0
"""Pydantic v2 models mirroring schemas/evidence/ (the JSON Schema is canonical, ADR-0003)."""

from agentic_evidence.model.bundle_manifest import BundleManifest
from agentic_evidence.model.record import (
    EvidenceRecord,
    RecordKind,
    canonical_json,
    payload_digest,
    record_digest,
)
from agentic_evidence.model.strict_json import load_record_json

__all__ = [
    "BundleManifest",
    "EvidenceRecord",
    "RecordKind",
    "canonical_json",
    "load_record_json",
    "payload_digest",
    "record_digest",
]
