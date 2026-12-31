# SPDX-License-Identifier: Apache-2.0
"""Guard against nondeterministic clock, UUID, and random calls in src/ (ADR-0006, DT-2)."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

SRC_ROOT = Path(__file__).resolve().parents[2] / "src"

_BANNED_RANDOM_MODULE_CALLS = frozenset(
    {
        "random",
        "randint",
        "randrange",
        "uniform",
        "choice",
        "choices",
        "sample",
        "shuffle",
        "gauss",
        "normalvariate",
        "randbytes",
        "getrandbits",
    }
)


def _resolve_call_target(node: ast.expr, imported_names: dict[str, str]) -> str | None:
    if isinstance(node, ast.Name):
        return imported_names.get(node.id, node.id)
    if isinstance(node, ast.Attribute):
        parent = _resolve_call_target(node.value, imported_names)
        if parent is None:
            return None
        return f"{parent}.{node.attr}"
    return None


def find_nondeterminism(source: str, filename: str = "<string>") -> list[str]:
    """Return human-readable violations for banned nondeterministic calls in ``source``."""
    tree = ast.parse(source, filename=filename)
    violations: list[str] = []

    imported_names: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                local = alias.asname or alias.name
                imported_names[local] = alias.name
        elif isinstance(node, ast.ImportFrom) and node.module:
            for alias in node.names:
                local = alias.asname or alias.name
                imported_names[local] = f"{node.module}.{alias.name}"

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        resolved = _resolve_call_target(node.func, imported_names)
        if resolved is None:
            continue
        lineno = getattr(node.func, "lineno", 0)

        if resolved in {
            "datetime.datetime.now",
            "datetime.datetime.utcnow",
            "time.time",
            "time.time_ns",
        }:
            violations.append(f"{filename}:{lineno}: banned call {resolved}()")
        elif resolved == "uuid.uuid4":
            violations.append(f"{filename}:{lineno}: banned call uuid.uuid4()")
        elif resolved.startswith("random."):
            attr = resolved.split(".", 1)[1]
            if attr in _BANNED_RANDOM_MODULE_CALLS:
                violations.append(f"{filename}:{lineno}: banned unseeded random.{attr}()")
            elif attr == "Random" and not node.args and not node.keywords:
                violations.append(f"{filename}:{lineno}: banned unseeded random.Random()")

    return violations


def test_src_contains_no_nondeterministic_calls() -> None:
    violations: list[str] = []
    for path in sorted(SRC_ROOT.rglob("*.py")):
        source = path.read_text(encoding="utf-8")
        violations.extend(find_nondeterminism(source, str(path.relative_to(SRC_ROOT.parent))))
    assert violations == [], "Nondeterministic calls found in src/:\n" + "\n".join(violations)


@pytest.mark.parametrize(
    ("snippet", "expected"),
    [
        ("from datetime import datetime\ndatetime.now()\n", "datetime.now()"),
        ("import datetime\ndatetime.datetime.now()\n", "datetime.datetime.now()"),
        ("import time\ntime.time()\n", "time.time()"),
        ("from time import time\ntime()\n", "time.time()"),
        ("import uuid\nuuid.uuid4()\n", "uuid.uuid4()"),
        ("from uuid import uuid4\nuuid4()\n", "uuid.uuid4()"),
        ("import random\nrandom.random()\n", "random.random()"),
        ("from random import randint\nrandint(1, 10)\n", "random.randint()"),
        ("import random\nrandom.Random()\n", "random.Random()"),
    ],
)
def test_linter_catches_each_banned_call(snippet: str, expected: str) -> None:
    found = find_nondeterminism(snippet)
    assert len(found) == 1
    assert expected in found[0]


def test_linter_allows_seeded_random_and_uuid5() -> None:
    allowed = (
        "import random, uuid\n"
        "rng = random.Random(42)\n"
        "x = rng.randint(1, 10)\n"
        "y = uuid.uuid5(uuid.NAMESPACE_URL, 'seed:0')\n"
    )
    assert find_nondeterminism(allowed) == []
