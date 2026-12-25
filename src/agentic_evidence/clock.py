# SPDX-License-Identifier: Apache-2.0
"""Deterministic clock protocol and fixed-step implementation (ADR-0006)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Protocol


def format_rfc3339_utc(value: datetime) -> str:
    """Format a timezone-aware datetime as RFC 3339 UTC with a ``Z`` suffix."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"datetime must be timezone-aware: {value!r}")
    utc_value = value.astimezone(UTC)
    if utc_value.microsecond == 0:
        return utc_value.strftime("%Y-%m-%dT%H:%M:%SZ")
    fraction = f"{utc_value.microsecond:06d}".rstrip("0")
    return f"{utc_value.strftime('%Y-%m-%dT%H:%M:%S')}.{fraction}Z"


def _parse_start(start: datetime | str) -> datetime:
    if isinstance(start, str):
        if not start.endswith("Z"):
            raise ValueError(f"start timestamp must be RFC 3339 UTC with Z suffix: {start!r}")
        parsed = datetime.fromisoformat(start.removesuffix("Z") + "+00:00")
        return parsed.astimezone(UTC)
    if start.tzinfo is None or start.utcoffset() is None:
        raise ValueError(f"start datetime must be timezone-aware: {start!r}")
    return start.astimezone(UTC)


class Clock(Protocol):
    """Source of UTC timestamps injected into deterministic components."""

    def now(self) -> datetime:
        """Return the current timezone-aware UTC timestamp."""
        ...

    def now_iso(self) -> str:
        """Return the current timestamp formatted as RFC 3339 UTC with ``Z``."""
        ...


class FixedStepClock:
    """Clock that returns ``start`` on the first call and advances by ``step`` thereafter."""

    def __init__(self, start: datetime | str, step: timedelta = timedelta(seconds=1)) -> None:
        if step < timedelta(0):
            raise ValueError(f"step must be non-negative: {step!r}")
        self._current: datetime = _parse_start(start)
        self._step: timedelta = step

    def now(self) -> datetime:
        """Return the current UTC timestamp and advance the clock by ``step``."""
        current = self._current
        self._current = current + self._step
        return current

    def now_iso(self) -> str:
        """Return the current timestamp as RFC 3339 UTC and advance by ``step``."""
        return format_rfc3339_utc(self.now())
