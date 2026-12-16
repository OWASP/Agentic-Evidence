# SPDX-License-Identifier: Apache-2.0
"""Strict JSON loading for evidence records.

Python's ``json`` decoder keeps only the last value when an object repeats a
key (https://docs.python.org/3/library/json.html#repeated-names-within-an-object).
EvidenceRecord.model_validate_json still accepts duplicates for the same
reason, so callers that handle raw record text and need duplicates rejected
must load through here first and validate the returned object. The model's
own validation behaviour is unchanged.
"""

from __future__ import annotations

import json
from typing import Any


def _object_without_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Build a plain ``dict`` from decoded pairs, rejecting a repeated key."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def load_record_json(raw: str | bytes) -> dict[str, Any]:
    """Load a record from raw JSON text, rejecting duplicate keys at every level.

    EvidenceRecord.model_validate_json still accepts duplicates, so callers
    need this loader on the raw text before validation; feeding it an object
    already parsed by ``json.loads`` is too late, because the duplicate has
    been discarded by then. The returned value contains only plain ``dict``
    and ``list`` instances, so the existing parity and digest helpers work on
    it unchanged.

    Raises ``ValueError`` naming the duplicate key when any object, at any
    nesting level, repeats a key, and when the top-level value is not a JSON
    object.
    """
    loaded: Any = json.loads(raw, object_pairs_hook=_object_without_duplicates)
    if not isinstance(loaded, dict):
        raise ValueError(f"top-level JSON value must be an object, got {type(loaded).__name__}")
    return loaded


__all__ = ["load_record_json"]
