# SPDX-License-Identifier: Apache-2.0
"""Deterministic UUIDv5 identifier generator for run records (ADR-0006).

Note: ``invocation_id`` values are out of scope here; ADR-0018 assigns those
from the scenario script rather than the per-run counter.
"""

from __future__ import annotations

import uuid

DEFAULT_NAMESPACE: uuid.UUID = uuid.uuid5(uuid.NAMESPACE_URL, "https://owasp.org/agentic-evidence")


class IdGenerator:
    """Generate repeatable UUIDv5 strings from ``(run_seed, counter)``."""

    def __init__(
        self,
        run_seed: str | int,
        namespace: uuid.UUID = DEFAULT_NAMESPACE,
    ) -> None:
        self._run_seed: str = str(run_seed)
        self._namespace: uuid.UUID = namespace
        self._counter: int = 0

    @property
    def counter(self) -> int:
        """Return the next counter value that will be consumed."""
        return self._counter

    def next_id(self) -> str:
        """Return the next deterministic UUIDv5 string and increment the counter."""
        value = uuid.uuid5(self._namespace, f"{self._run_seed}:{self._counter}")
        self._counter += 1
        return str(value)
