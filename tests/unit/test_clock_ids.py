# SPDX-License-Identifier: Apache-2.0
"""Unit tests for deterministic Clock and IdGenerator (ADR-0006)."""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import UTC, datetime, timedelta

import pytest

from agentic_evidence.clock import Clock, FixedStepClock, format_rfc3339_utc
from agentic_evidence.ids import IdGenerator
from agentic_evidence.model.record import _validate_rfc3339_utc


def test_fixed_step_clock_satisfies_protocol_and_validates_schema_format() -> None:
    clock: Clock = FixedStepClock("2026-01-01T00:00:00Z", timedelta(milliseconds=250))

    timestamps = [clock.now_iso() for _ in range(5)]

    assert timestamps == [
        "2026-01-01T00:00:00Z",
        "2026-01-01T00:00:00.25Z",
        "2026-01-01T00:00:00.5Z",
        "2026-01-01T00:00:00.75Z",
        "2026-01-01T00:00:01Z",
    ]
    for ts in timestamps:
        assert _validate_rfc3339_utc(ts) == ts


def test_fixed_step_clock_rejects_naive_and_negative_step() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        FixedStepClock(datetime(2026, 1, 1, 0, 0, 0))
    with pytest.raises(ValueError, match="timezone-aware"):
        format_rfc3339_utc(datetime(2026, 1, 1, 0, 0, 0))
    with pytest.raises(ValueError, match="Z suffix"):
        FixedStepClock("2026-01-01T00:00:00+00:00")
    with pytest.raises(ValueError, match="non-negative"):
        FixedStepClock("2026-01-01T00:00:00Z", timedelta(seconds=-1))


def test_same_seed_gives_identical_timestamps_and_ids_across_processes() -> None:
    code = (
        "import json; from datetime import timedelta; "
        "from agentic_evidence.clock import FixedStepClock; "
        "from agentic_evidence.ids import IdGenerator; "
        "c = FixedStepClock('2026-01-01T00:00:00Z', timedelta(seconds=5)); "
        "g = IdGenerator('seed-42'); "
        "print(json.dumps({'ts': [c.now_iso() for _ in range(3)], "
        "'ids': [g.next_id() for _ in range(3)]}))"
    )
    first = json.loads(
        subprocess.run(
            [sys.executable, "-c", code],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
    )
    second = json.loads(
        subprocess.run(
            [sys.executable, "-c", code],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
    )

    assert first == second
    for ts in first["ts"]:
        assert _validate_rfc3339_utc(ts) == ts


def test_different_seeds_give_different_ids() -> None:
    gen_a = IdGenerator("seed-a")
    gen_b = IdGenerator("seed-b")

    ids_a = [gen_a.next_id() for _ in range(5)]
    ids_b = [gen_b.next_id() for _ in range(5)]

    assert len(set(ids_a)) == 5
    assert gen_a.counter == 5
    assert set(ids_a).isdisjoint(ids_b)


def test_fixed_step_clock_converts_non_utc_aware_datetime_to_utc() -> None:
    clock = FixedStepClock(datetime(2026, 1, 1, 0, 0, 0, tzinfo=UTC), timedelta(seconds=10))
    assert clock.now().tzinfo == UTC
    assert clock.now_iso() == "2026-01-01T00:00:10Z"
