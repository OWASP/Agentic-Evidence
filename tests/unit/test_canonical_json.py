# SPDX-License-Identifier: Apache-2.0
"""Canonical JSON hardening for ``canonical_json`` and the digest helpers (issue 62).

The digest helpers annotate their inputs as ``Mapping``, so any mapping must
serialize. Everything canonical JSON emits must be valid JSON: no bare
``NaN``/``Infinity`` tokens, no silently coerced (and possibly colliding)
object keys, and a clear error for an integer too large to serialize.
"""

from __future__ import annotations

import sys
from collections import UserDict
from types import MappingProxyType

import pytest

from agentic_evidence.model.record import canonical_json, payload_digest, record_digest


@pytest.mark.parametrize(
    "value",
    [float("nan"), float("inf"), float("-inf")],
    ids=["nan", "inf", "negative_inf"],
)
def test_canonical_json_rejects_non_finite_floats(value: float) -> None:
    """NaN and infinities are not valid JSON and must not be emitted bare."""
    with pytest.raises(ValueError, match="non-finite"):
        canonical_json({"x": value})
    with pytest.raises(ValueError, match="non-finite"):
        canonical_json([value])
    with pytest.raises(ValueError, match="non-finite"):
        canonical_json(value)


@pytest.mark.parametrize(
    "value",
    [
        {1: "a"},
        {1: "a", "1": "b"},
        {"outer": {2: "a"}},
        {(1, 2): "a"},
        {True: "a"},
    ],
    ids=["int_key", "colliding_int_key", "nested_int_key", "tuple_key", "bool_key"],
)
def test_canonical_json_rejects_non_string_keys(value: object) -> None:
    """Non-string keys are rejected, never coerced with ``str(k)``.

    Coercing ``1`` to ``"1"`` would silently drop one value when a mapping
    already carries a ``"1"`` key.
    """
    with pytest.raises(TypeError, match="keys must be strings"):
        canonical_json(value)


def test_canonical_json_accepts_nested_mapping_proxy() -> None:
    """A nested ``MappingProxyType`` serializes like the equivalent dict."""
    proxied = MappingProxyType({"seed": 1})
    assert canonical_json({"payload": proxied}) == '{"payload":{"seed":1}}'
    assert canonical_json({"payload": proxied}) == canonical_json({"payload": {"seed": 1}})


def test_canonical_json_accepts_any_mapping() -> None:
    """Any ``Mapping`` works at the top level and nested, not only ``dict``."""
    assert canonical_json(UserDict({"seed": 1})) == '{"seed":1}'
    assert canonical_json({"payload": UserDict({"seed": 1})}) == '{"payload":{"seed":1}}'


def test_payload_digest_accepts_nested_mapping() -> None:
    """``payload_digest`` is annotated ``Mapping`` and honors that when nested."""
    payload = {"subject": MappingProxyType({"kind": "tool"})}
    assert payload_digest(payload) == payload_digest({"subject": {"kind": "tool"}})


def test_record_digest_accepts_nested_mapping() -> None:
    """``record_digest`` accepts a nested non-dict ``Mapping`` too."""
    record = {"payload": MappingProxyType({"seed": 1})}
    assert record_digest(record) == record_digest({"payload": {"seed": 1}})


def test_canonical_json_rejects_integer_too_large_to_serialize() -> None:
    """An integer past Python's digit limit raises a clear ``ValueError``."""
    limit = sys.get_int_max_str_digits()
    if limit == 0:
        pytest.skip("integer string conversion limit is disabled in this run")
    too_large = 10**limit  # limit + 1 digits, one past the conversion limit
    with pytest.raises(ValueError, match="integer too large to serialize"):
        canonical_json({"seed": too_large})
    with pytest.raises(ValueError, match="integer too large to serialize"):
        canonical_json({"seed": -too_large})
    # Just under the limit still serializes.
    assert canonical_json({"seed": 10 ** (limit - 1)}) == f'{{"seed":1{"0" * (limit - 1)}}}'
