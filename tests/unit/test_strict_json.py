# SPDX-License-Identifier: Apache-2.0
"""Strict JSON loading for evidence records (issue #61).

Duplicate keys must be rejected on the raw text: once a fixture has been read
with plain ``json.loads`` the duplicate is already gone, so these tests feed
raw strings (and bytes) straight to the loader.
"""

from __future__ import annotations

import json

import pytest

from agentic_evidence.model.strict_json import load_record_json


def test_top_level_duplicate_key_is_rejected() -> None:
    """A repeated top-level key raises, naming the duplicate."""
    raw = '{"record_id": "rec_1", "record_id": "rec_2"}'
    with pytest.raises(ValueError, match="record_id"):
        load_record_json(raw)


def test_nested_duplicate_key_is_rejected() -> None:
    """A repeated key inside a nested object raises, naming the duplicate."""
    raw = (
        '{"record_id": "rec_1", "source": {"component": "pdp", "component": "gateway"},'
        ' "payload": {"status": "started", "status": "completed"}}'
    )
    with pytest.raises(ValueError, match="component"):
        load_record_json(raw)


def test_duplicate_in_payload_object_is_rejected() -> None:
    """A repeated key inside the payload object raises, naming the duplicate."""
    raw = '{"payload": {"seed": 1, "seed": 2}}'
    with pytest.raises(ValueError, match="seed"):
        load_record_json(raw)


def test_valid_raw_text_loads_identically_to_json_loads() -> None:
    """Valid JSON without duplicates loads exactly as plain ``json.loads`` does."""
    raw = '{"a": 1, "nested": {"b": [1, 2, {"c": null}]}, "d": "x"}'
    loaded = load_record_json(raw)
    assert loaded == json.loads(raw)
    assert type(loaded) is dict
    assert type(loaded["nested"]) is dict


def test_bytes_input_loads() -> None:
    """Bytes input works, as ``json.loads`` accepts bytes."""
    raw = b'{"record_id": "rec_1", "payload": {"seed": 1}}'
    assert load_record_json(raw) == {"record_id": "rec_1", "payload": {"seed": 1}}


def test_non_object_top_level_is_rejected() -> None:
    """A record is a JSON object; a top-level array is not a record."""
    with pytest.raises(ValueError, match="object"):
        load_record_json('[{"record_id": "rec_1"}]')
