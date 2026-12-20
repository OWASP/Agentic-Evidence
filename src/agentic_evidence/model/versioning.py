# SPDX-License-Identifier: Apache-2.0
"""Which ``schema_version`` values this build accepts (ADR-0020).

The record, gap, claim and bundle-manifest schemas share one version. While it is
``0.x``, a build accepts exactly its own MAJOR.MINOR with any patch number, and a
record is always validated against the build's own schema: ``schema_version`` is set
by the emitter, so it never chooses which schema checks the record. The same rule is
the ``schema_version`` pattern in ``schemas/evidence/v0.1/*.schema.json``;
``tests/schema/test_schema_versioning.py`` checks that the two agree.
"""

from __future__ import annotations

import re

#: The version this build writes, for example into a bundle manifest.
SCHEMA_VERSION = "0.1.0"

#: The MAJOR.MINOR this build accepts, and the name of its schema directory (``v0.1``).
SCHEMA_SERIES = "0.1"

_ACCEPTED = re.compile(re.escape(SCHEMA_SERIES) + r"\.(0|[1-9][0-9]*)")


class UnsupportedSchemaVersionError(ValueError):
    """A record declares a ``schema_version`` outside this build's series."""


def require_supported_schema_version(value: str) -> str:
    """Return ``value`` if this build accepts it, or raise.

    Accepted: ``0.1.0``, ``0.1.7``. Rejected: another MAJOR.MINOR (``0.2.0``,
    ``1.0.0``), a short or padded form (``0.1``, ``0.1.01``), or a suffix
    (``0.1.0-rc.1``, ``0.1.0\\n``). A rejected record is not validated against
    any other schema.
    """
    if not _ACCEPTED.fullmatch(value):
        raise UnsupportedSchemaVersionError(
            f"schema_version {value!r} is not supported: this build accepts "
            f"{SCHEMA_SERIES}.x only (ADR-0020)"
        )
    return value
