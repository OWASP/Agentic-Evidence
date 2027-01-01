# SPDX-License-Identifier: Apache-2.0
"""Read the evidence records of one run and describe them as plain text.

This is the work behind ``ae inspect``. It reads records and reports what they
contain. It assigns no trust, evaluates no gap or claim, and writes nothing.

Every record is untrusted input (CONSTRAINTS SE-1 to SE-3): reads are bounded, a
record that fails any check is rejected and counted, and text taken from a record
is escaped before it reaches the report.
"""

from __future__ import annotations

import json
import os
from collections import Counter
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, BinaryIO

from pydantic import ValidationError

from agentic_evidence.model import EvidenceRecord, load_record_json, payload_digest, record_digest
from agentic_evidence.model.record import ToolInvocationPayload, TrustLevel

# SE-1 defaults.
MAX_RECORD_BYTES = 64 * 1024
MAX_RECORDS = 10_000

# Long identifiers are printed in full, but do not widen the column for every row.
_MAX_COLUMN_WIDTH = 40
# At most this much record content is quoted in a message.
_MAX_QUOTED_CHARS = 80
_MAX_LISTED_NAMES = 5


class InputError(Exception):
    """The input can't be used, so there is no report. The message is escaped text."""


@dataclass(frozen=True)
class InspectedRecord:
    """The parts of an accepted record that the report uses."""

    run_id: str
    record_id: str
    kind: str
    component: str
    trust: TrustLevel
    collected_at: str
    invocation_id: str | None
    tool_name: str | None
    computed_digest: str
    payload_digest_matches: bool
    record_digest_matches: bool


@dataclass(frozen=True)
class Rejection:
    """A record that was not accepted, where it was, and why."""

    location: str
    reason: str


@dataclass(frozen=True)
class Inspection:
    """Everything read from one input. ``records`` is in Timeline order."""

    records: tuple[InspectedRecord, ...]
    rejections: tuple[Rejection, ...]
    over_limit: int
    ignored: tuple[str, ...]

    @property
    def rejected_count(self) -> int:
        return len(self.rejections) + self.over_limit

    @property
    def read_count(self) -> int:
        return len(self.records) + self.rejected_count


@dataclass(frozen=True)
class _Candidate:
    """The bytes of one record before any check, or why they could not be read."""

    location: str
    body: bytes
    failure: str | None = None


class _RejectedError(Exception):
    """Raised while checking one record; the message is the reason."""


_TOO_LARGE = f"larger than the limit of {MAX_RECORD_BYTES} bytes per record"


def escape(text: str, *, keep_spaces: bool = False) -> str:
    """Return ``text`` with every character that could disturb the report made visible.

    Control, formatting, bidirectional, line separator, surrogate and unassigned
    characters become ``\\uXXXX``, and a backslash is doubled so that an escape can't
    be confused with the same text written literally. Spaces are escaped too unless
    ``keep_spaces`` is set: an identifier containing spaces could otherwise look like
    extra columns in its row.
    """
    escaped: list[str] = []
    for char in text:
        if char == "\\":
            escaped.append("\\\\")
        elif char.isprintable() and (char != " " or keep_spaces):
            escaped.append(char)
        elif ord(char) > 0xFFFF:
            escaped.append(f"\\U{ord(char):08x}")
        else:
            escaped.append(f"\\u{ord(char):04x}")
    return "".join(escaped)


# Reading


def inspect_path(path: Path) -> Inspection:
    """Read every record at ``path``: a ``.jsonl`` file or a folder of ``.json`` files.

    Raises ``InputError`` if there is nothing to report on: the path is missing,
    unreadable or of another type, it holds no records, or it mixes runs.
    """
    ignored: tuple[str, ...] = ()
    try:
        if path.is_dir():
            names, ignored = _list_folder(path)
            inspection = _inspect(_read_folder(path, names), ignored)
        elif path.is_file() and path.name.endswith(".jsonl"):
            with path.open("rb") as stream:
                inspection = _inspect(_read_lines(stream), ignored)
        elif path.exists():
            raise InputError("the path must be a .jsonl file or a folder of .json files")
        else:
            raise InputError("the path does not exist")
    except OSError as exc:
        raise InputError("the path could not be read") from exc

    if inspection.read_count == 0:
        hint = f" ({ignored_note(ignored)})" if ignored else ""
        raise InputError(f"no records found{hint}")
    run_ids = sorted({record.run_id for record in inspection.records})
    if len(run_ids) > 1:
        raise InputError(
            f"records from {len(run_ids)} runs found ({_name_list(run_ids)}); "
            "inspect one run at a time"
        )
    return inspection


def ignored_note(ignored: Sequence[str]) -> str:
    """Name the folder entries that were not read, so they are never skipped silently."""
    return f"{len(ignored)} ignored, only regular .json files are read: {_name_list(ignored)}"


def _name_list(names: Sequence[str]) -> str:
    shown = ", ".join(escape(_shorten(name)) for name in names[:_MAX_LISTED_NAMES])
    hidden = len(names) - _MAX_LISTED_NAMES
    return f"{shown} and {hidden} more" if hidden > 0 else shown


def _shorten(text: str) -> str:
    return text if len(text) <= _MAX_QUOTED_CHARS else text[:_MAX_QUOTED_CHARS] + "..."


def _list_folder(folder: Path) -> tuple[list[str], tuple[str, ...]]:
    """Split a folder's entries into record files and ignored names, both sorted.

    Symlinks are ignored, so a folder can't pull in files from elsewhere.
    """
    names: list[str] = []
    ignored: list[str] = []
    with os.scandir(folder) as entries:
        for entry in entries:
            is_record = entry.name.endswith(".json") and entry.is_file(follow_symlinks=False)
            (names if is_record else ignored).append(entry.name)
    return sorted(names), tuple(sorted(ignored))


def _read_folder(folder: Path, names: Iterable[str]) -> Iterator[_Candidate]:
    for name in names:
        try:
            with (folder / name).open("rb") as stream:
                body = stream.read(MAX_RECORD_BYTES + 1)
        except OSError:
            yield _Candidate(name, b"", "the file could not be read")
            continue
        yield _Candidate(name, body, _TOO_LARGE if len(body) > MAX_RECORD_BYTES else None)


def _read_lines(stream: BinaryIO) -> Iterator[_Candidate]:
    """Yield one candidate per non-empty line without holding an oversized line."""
    number = 0
    while chunk := stream.readline(MAX_RECORD_BYTES + 2):
        number += 1
        body = chunk.removesuffix(b"\r\n").removesuffix(b"\n")
        location = f"line {number}"
        if len(body) > MAX_RECORD_BYTES:
            while chunk and not chunk.endswith(b"\n"):
                chunk = stream.readline(MAX_RECORD_BYTES)
            yield _Candidate(location, b"", _TOO_LARGE)
        elif body.strip():
            yield _Candidate(location, body)


# Checking


def _inspect(candidates: Iterable[_Candidate], ignored: tuple[str, ...]) -> Inspection:
    records: list[InspectedRecord] = []
    rejections: list[Rejection] = []
    over_limit = 0
    for index, candidate in enumerate(candidates):
        if index >= MAX_RECORDS:
            over_limit += 1
            continue
        try:
            records.append(_check(candidate))
        except _RejectedError as exc:
            rejections.append(Rejection(candidate.location, str(exc)))
    return Inspection(
        records=tuple(sorted(records, key=_timeline_key)),
        rejections=tuple(rejections),
        over_limit=over_limit,
        ignored=ignored,
    )


def _timeline_key(record: InspectedRecord) -> tuple[str, str, str, str]:
    """Order by collection time, then ``record_id``.

    The fraction is compared on its own without trailing zeros: as plain text,
    ``01.5Z`` would sort before ``01Z``. The digest only settles a repeated
    ``record_id``, so that input order never shows in the report.
    """
    seconds, _, fraction = record.collected_at.removesuffix("Z").partition(".")
    return seconds, fraction.rstrip("0"), record.record_id, record.computed_digest


def _check(candidate: _Candidate) -> InspectedRecord:
    """Parse and validate one record, or raise ``_RejectedError`` with the reason."""
    if candidate.failure is not None:
        raise _RejectedError(candidate.failure)
    raw = _parse(candidate.body)
    try:
        record = EvidenceRecord.model_validate(raw)
    except ValidationError as exc:
        raise _RejectedError(_describe(exc)) from exc
    except (TypeError, ValueError) as exc:
        # Some model validators raise TypeError, which pydantic does not wrap.
        raise _RejectedError(f"not a valid v0.1 record: {_shorten(str(exc))}") from exc
    try:
        # Hash the parsed object as received, not the model (see record.py).
        computed_payload_digest = payload_digest(raw["payload"])
        computed_record_digest = record_digest(raw)
    except UnicodeEncodeError as exc:
        raise _RejectedError("contains text that can't be encoded as UTF-8") from exc

    payload = record.payload
    return InspectedRecord(
        run_id=record.run_id,
        record_id=record.record_id,
        kind=record.kind.value,
        component=record.source.component,
        trust=record.trust,
        collected_at=record.collected_at,
        invocation_id=record.correlation.invocation_id,
        tool_name=payload.tool_name if isinstance(payload, ToolInvocationPayload) else None,
        computed_digest=computed_record_digest,
        payload_digest_matches=computed_payload_digest == record.payload_digest,
        record_digest_matches=computed_record_digest == record.record_digest,
    )


def _parse(body: bytes) -> dict[str, Any]:
    try:
        # Decode first: given bytes, json also accepts UTF-16 and UTF-32.
        return load_record_json(body.decode("utf-8"))
    except UnicodeDecodeError as exc:
        raise _RejectedError("not valid UTF-8") from exc
    except json.JSONDecodeError as exc:
        raise _RejectedError(f"not valid JSON: {exc.msg}") from exc
    except RecursionError as exc:
        raise _RejectedError("nested too deeply") from exc
    except ValueError as exc:
        raise _RejectedError(_shorten(str(exc))) from exc


def _describe(exc: ValidationError) -> str:
    """Name the first failed field and check.

    A payload failure is reported once for each payload type pydantic tried, so its
    details would mostly be about other kinds; only the field is named.
    """
    error = exc.errors(include_url=False, include_input=False, include_context=False)[0]
    location = error["loc"]
    if location and location[0] == "payload":
        return "payload: does not match any v0.1 payload"
    message = error["msg"].removeprefix("Value error, ")
    field = ".".join(str(part) for part in location)
    return _shorten(f"{field}: {message}" if field else message)


# Reporting


def has_problems(inspection: Inspection) -> bool:
    """Whether the Problems section lists anything."""
    return bool(_problems(inspection))


def render(inspection: Inspection) -> str:
    """Return the whole report. The same records give the same text."""
    records = inspection.records
    run_id = escape(records[0].run_id) if records else "none (no record was accepted)"
    trust_counts = Counter(record.trust for record in records)
    sections = [
        (
            "Run",
            [
                f"run_id:            {run_id}",
                f"records read:      {inspection.read_count}",
                f"records rejected:  {inspection.rejected_count}",
            ],
        ),
        (
            "Timeline (by collected_at, then record_id; not proof of the order events occurred)",
            _table([(record.collected_at, *_columns(record)) for record in records]) or ["none"],
        ),
        (
            "Trust (as written in the records; this tool can't check who set it)",
            [
                f"{level.value}:  {trust_counts[level]}"
                for level in (TrustLevel.ASSERTED, TrustLevel.OBSERVED, TrustLevel.VERIFIED)
            ],
        ),
        ("Invocations (by correlation.invocation_id)", _invocations(records)),
        (
            "Problems",
            [
                *(_problems(inspection) or ["none"]),
                "Note: a digest mismatch means the content doesn't match its digest, not that",
                "someone tampered with it. A match doesn't show who wrote the record.",
            ],
        ),
        ("Not evaluated", ["Gaps and claims are not evaluated by this version."]),
    ]
    return "\n".join(
        "".join(f"{line}\n" for line in (title, *(f"  {line}" for line in lines)))
        for title, lines in sections
    )


def _columns(record: InspectedRecord) -> tuple[str, str, str, str]:
    return escape(record.record_id), record.kind, record.component, record.trust.value


def _table(rows: Sequence[tuple[str, ...]]) -> list[str]:
    """Align columns with two spaces between them and no trailing spaces."""
    widths = [
        min(max(len(cell) for cell in column), _MAX_COLUMN_WIDTH)
        for column in zip(*rows, strict=True)
    ]
    return [
        "  ".join(cell.ljust(width) for cell, width in zip(row, widths, strict=True)).rstrip()
        for row in rows
    ]


def _invocations(records: Sequence[InspectedRecord]) -> list[str]:
    groups: dict[str, list[InspectedRecord]] = {}
    ungrouped = 0
    for record in records:
        if record.invocation_id is None:
            ungrouped += 1
        else:
            groups.setdefault(record.invocation_id, []).append(record)

    lines: list[str] = []
    for invocation_id in sorted(groups):
        members = groups[invocation_id]
        lines.append(f"{escape(invocation_id)} ({_count(len(members))})")
        rows = [
            (
                *_columns(member),
                "" if member.tool_name is None else f"tool_name={escape(member.tool_name)}",
            )
            for member in members
        ]
        lines.extend(f"  {line}" for line in _table(rows))
    lines.append(f"no invocation_id: {_count(ungrouped)}")
    return lines


def _count(number: int) -> str:
    return f"{number} record" if number == 1 else f"{number} records"


def _problems(inspection: Inspection) -> list[str]:
    """List problems with accepted records, then rejected records.

    An accepted record is named by its ``record_id``, so both input forms report it
    the same way. A rejected one has no ``record_id`` to rely on, so it is named by
    its line or file.
    """
    lines: list[str] = []
    for record in inspection.records:
        record_id = escape(record.record_id)
        if not record.payload_digest_matches:
            lines.append(f"{record_id}  payload_digest doesn't match the payload")
        if not record.record_digest_matches:
            lines.append(f"{record_id}  record_digest doesn't match the record")
    occurrences = Counter(record.record_id for record in inspection.records)
    lines.extend(
        f"{escape(record_id)}  record_id is used by {occurrences[record_id]} records"
        for record_id in sorted(occurrences)
        if occurrences[record_id] > 1
    )
    lines.extend(
        f"{escape(rejection.location, keep_spaces=True)}  "
        f"rejected: {escape(rejection.reason, keep_spaces=True)}"
        for rejection in inspection.rejections
    )
    if inspection.over_limit:
        lines.append(
            f"{_count(inspection.over_limit)} rejected: "
            f"over the limit of {MAX_RECORDS} records per run"
        )
    return lines
