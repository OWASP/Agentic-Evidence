# SPDX-License-Identifier: Apache-2.0
"""``ae inspect``: report content, exit codes, and handling of untrusted records (#68)."""

from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Callable
from importlib.metadata import entry_points
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from agentic_evidence import cli, inspection
from agentic_evidence.inspection import MAX_RECORD_BYTES, escape
from agentic_evidence.model import payload_digest, record_digest

REPO_ROOT = Path(__file__).resolve().parents[2]
EXAMPLES_DIR = REPO_ROOT / "schemas" / "evidence" / "v0.1" / "examples"
GOLDEN = REPO_ROOT / "tests" / "golden" / "inspect-v0.1-examples.txt"

Record = dict[str, Any]


def _examples() -> list[Record]:
    paths = sorted(EXAMPLES_DIR.glob("*.json"))
    return [json.loads(path.read_text(encoding="utf-8")) for path in paths]


def _example(record_id: str) -> Record:
    return next(record for record in _examples() if record["record_id"] == record_id)


def _stamp(record: Record) -> Record:
    """Recompute both digests, so that a test's edit is its only problem."""
    record["payload_digest"] = payload_digest(record["payload"])
    record["record_digest"] = record_digest(record)
    return record


def _write_lines(path: Path, records: list[Record]) -> Path:
    path.write_bytes(b"".join(json.dumps(record).encode() + b"\n" for record in records))
    return path


def _write_folder(path: Path, records: list[Record]) -> Path:
    path.mkdir()
    for index, record in enumerate(records):
        (path / f"{index:03}.json").write_bytes(json.dumps(record).encode())
    return path


def _run(path: Path) -> tuple[int, str, str]:
    result = CliRunner().invoke(cli.app, ["inspect", str(path)])
    return result.exit_code, result.stdout_bytes.decode("utf-8"), result.stderr


def _section(report: str, title: str) -> list[str]:
    """The lines under the section whose heading starts with ``title``."""
    for block in report.split("\n\n"):
        heading, *lines = block.splitlines()
        if heading.startswith(title):
            return [line.strip() for line in lines]
    raise AssertionError(f"no section {title!r} in:\n{report}")


def _problems(report: str) -> list[str]:
    lines = _section(report, "Problems")
    return lines[: next(i for i, line in enumerate(lines) if line.startswith("Note:"))]


# The example run


def test_examples_end_to_end() -> None:
    """The real process writes exactly the golden bytes, on every platform."""
    command = [sys.executable, "-c", "from agentic_evidence.cli import app; app()"]
    result = subprocess.run([*command, "inspect", str(EXAMPLES_DIR)], capture_output=True)
    assert result.stdout == GOLDEN.read_bytes()
    assert b"README.md" in result.stderr
    assert result.returncode == 0


def test_examples_expected_result() -> None:
    """The result stated in #68, independent of layout."""
    code, report, _ = _run(EXAMPLES_DIR)
    assert code == 0
    assert [line.split() for line in _section(report, "Run")] == [
        ["run_id:", "run_ex_0001"],
        ["records", "read:", "19"],
        ["records", "rejected:", "0"],
    ]
    timeline_ids = [line.split()[1] for line in _section(report, "Timeline")]
    assert timeline_ids == [f"rec_ex_{number:04}" for number in range(1, 20)]
    assert [line.split() for line in _section(report, "Trust")] == [
        ["asserted:", "11"],
        ["observed:", "6"],
        ["verified:", "2"],
    ]
    assert "inv_ex_0001 (8 records)" in _section(report, "Invocations")
    assert _problems(report) == ["none"]
    assert _section(report, "Not evaluated") == [
        "Gaps and claims are not evaluated by this version."
    ]


def test_report_says_who_set_trust_is_unchecked() -> None:
    assert "this tool can't check who set it" in _run(EXAMPLES_DIR)[1]


def test_help_gives_usage_and_exit_codes() -> None:
    """ADR-0019 clause 6: the usage line, what is not evaluated, and all three codes."""
    result = CliRunner().invoke(cli.app, ["inspect", "--help"], terminal_width=200)
    assert result.exit_code == 0
    text = " ".join(result.stdout.split())
    # Typer brackets the argument in the usage line ({PATH}); only its name is checked.
    assert "inspect [OPTIONS]" in text
    assert "PATH" in text
    assert "does not evaluate gaps or claims" in text
    assert "0 if the report lists no problems, 1 if it lists problems, 2 if" in text


def test_ae_entry_point_is_installed() -> None:
    (script,) = entry_points(group="console_scripts", name="ae")
    assert script.load() is cli.app


def test_both_input_forms_and_any_order_give_the_same_report(tmp_path: Path) -> None:
    records = _examples()
    records[0]["payload_digest"] = "sha256:" + "0" * 64
    folder = _run(_write_folder(tmp_path / "folder", records))
    lines = _run(_write_lines(tmp_path / "records.jsonl", records[::-1]))
    assert folder == lines
    assert folder[0] == 1


# Ordering


def test_timeline_compares_fractional_seconds_by_value(tmp_path: Path) -> None:
    """As plain text, ``01.5Z`` sorts before ``01Z``."""
    records = []
    for record_id, collected_at in [
        ("rec_c", "2026-01-01T00:00:01.5Z"),
        ("rec_b", "2026-01-01T00:00:01.0Z"),
        ("rec_a", "2026-01-01T00:00:01Z"),
    ]:
        record = _example("rec_ex_0001")
        record.update(record_id=record_id, collected_at=collected_at)
        records.append(_stamp(record))
    code, report, _ = _run(_write_lines(tmp_path / "r.jsonl", records))
    assert code == 0
    ids = [line.split()[1] for line in _section(report, "Timeline")]
    assert ids == ["rec_a", "rec_b", "rec_c"]


# Problems


def test_edited_payload_is_reported_as_a_mismatch_not_tampering(tmp_path: Path) -> None:
    records = _examples()
    edited = next(record for record in records if record["record_id"] == "rec_ex_0016")
    edited["payload"]["status"] = "failed"
    code, report, _ = _run(_write_folder(tmp_path / "run", records))
    assert code == 1
    assert _problems(report) == [
        "rec_ex_0016  payload_digest doesn't match the payload",
        "rec_ex_0016  record_digest doesn't match the record",
    ]
    assert len(_section(report, "Timeline")) == 19


def test_edit_outside_the_payload_only_breaks_the_record_digest(tmp_path: Path) -> None:
    record = _example("rec_ex_0001")
    record["identity"]["principal"] = "user:bob@example.com"
    code, report, _ = _run(_write_lines(tmp_path / "r.jsonl", [record]))
    assert code == 1
    assert _problems(report) == ["rec_ex_0001  record_digest doesn't match the record"]


def test_repeated_record_id_is_a_problem(tmp_path: Path) -> None:
    record = _example("rec_ex_0001")
    code, report, _ = _run(_write_lines(tmp_path / "r.jsonl", [record, record]))
    assert code == 1
    assert _problems(report) == ["rec_ex_0001  record_id is used by 2 records"]


def _edited(edit: Callable[[Record], object]) -> bytes:
    record = _example("rec_ex_0014")
    edit(record)
    return json.dumps(record).encode()


@pytest.mark.parametrize(
    ("body", "reason"),
    [
        pytest.param(b"not json", "not valid JSON", id="not-json"),
        pytest.param(b"[]", "must be an object", id="not-an-object"),
        pytest.param(b"\xff", "not valid UTF-8", id="not-utf8"),
        pytest.param("{}".encode("utf-16"), "not valid UTF-8", id="utf16"),
        pytest.param(b"[" * 30_000, "nested too deeply", id="deep-nesting"),
        pytest.param(b'{"a":' + b"9" * 5_000 + b"}", "Exceeds the limit", id="huge-integer"),
        pytest.param(
            _edited(lambda r: None).replace(b"{", b'{"run_id": "run_other", ', 1),
            "duplicate JSON key: 'run_id'",
            id="duplicate-key",
        ),
        pytest.param(
            _edited(lambda r: None).replace(b'"payload": {', b'"payload": {"tool_name": "x", '),
            "duplicate JSON key: 'tool_name'",
            id="nested-duplicate-key",
        ),
        pytest.param(_edited(lambda r: r.pop("trust")), "trust: Field required", id="missing"),
        pytest.param(_edited(lambda r: r.update(trust=5)), "not a valid v0.1 record", id="type"),
        pytest.param(
            _edited(lambda r: r.update(trust="verified")), "requires trust asserted", id="trust"
        ),
        pytest.param(
            _edited(lambda r: r["payload"].update(extra=1)), "payload: does not match", id="payload"
        ),
        pytest.param(
            _edited(lambda r: r["correlation"].update(caused_by=["\ud800"])),
            "can't be encoded as UTF-8",
            id="lone-surrogate",
        ),
        pytest.param(
            _edited(lambda r: r.update(pad="x" * MAX_RECORD_BYTES)), "larger than", id="oversized"
        ),
    ],
)
@pytest.mark.parametrize("form", ["folder", "lines"])
def test_bad_record_is_rejected_and_reading_continues(
    tmp_path: Path, form: str, body: bytes, reason: str
) -> None:
    good = json.dumps(_example("rec_ex_0001")).encode()
    if form == "folder":
        path = tmp_path
        (path / "a.json").write_bytes(body)
        (path / "b.json").write_bytes(good)
    else:
        path = tmp_path / "records.jsonl"
        path.write_bytes(body + b"\n" + good + b"\n")
    code, report, _ = _run(path)
    assert code == 1
    (problem,) = _problems(report)
    assert problem.startswith("a.json  rejected: " if form == "folder" else "line 1  rejected: ")
    assert reason in problem
    assert len(_section(report, "Timeline")) == 1
    assert _section(report, "Run")[1:] == ["records read:      2", "records rejected:  1"]


@pytest.mark.parametrize("ending", [b"\n", b"\r\n", b""], ids=["lf", "crlf", "no-newline"])
def test_size_limit_is_inclusive(tmp_path: Path, ending: bytes) -> None:
    body = json.dumps(_example("rec_ex_0001")).encode()
    path = tmp_path / "r.jsonl"
    path.write_bytes(body.ljust(MAX_RECORD_BYTES) + ending)
    assert _run(path)[0] == 0
    path.write_bytes(body.ljust(MAX_RECORD_BYTES + 1) + ending)
    assert _run(path)[0] == 1


def test_records_over_the_run_limit_are_rejected_and_counted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(inspection, "MAX_RECORDS", 17)
    code, report, _ = _run(_write_lines(tmp_path / "r.jsonl", _examples()))
    assert code == 1
    assert _problems(report) == ["2 records rejected: over the limit of 17 records per run"]
    assert _section(report, "Run")[1:] == ["records read:      19", "records rejected:  2"]


def test_report_when_every_record_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "bad.json").write_bytes(b"")
    code, report, _ = _run(tmp_path)
    assert code == 1
    assert "none (no record was accepted)" in _section(report, "Run")[0]


# Input that can't be used


def test_unusable_input_exits_2_without_a_report(tmp_path: Path) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    blank = tmp_path / "blank.jsonl"
    blank.write_bytes(b"\n  \n")
    other = tmp_path / "records.txt"
    other.write_bytes(b"{}")
    cases = {
        tmp_path / "missing": "does not exist",
        empty: "no records found",
        blank: "no records found",
        other: "must be a .jsonl file or a folder",
    }
    for path, message in cases.items():
        code, report, error = _run(path)
        assert (code, report) == (2, "")
        assert message in error


@pytest.mark.parametrize("write", [_write_folder, _write_lines])
def test_mixed_runs_exit_2(tmp_path: Path, write: Callable[[Path, list[Record]], Path]) -> None:
    other = _example("rec_ex_0002")
    other["run_id"] = "run_\x1b[2J"
    path = write(tmp_path / "input.jsonl", [_example("rec_ex_0001"), _stamp(other)])
    code, report, error = _run(path)
    assert (code, report) == (2, "")
    assert "records from 2 runs" in error
    assert "\x1b" not in error


def test_unexpected_failure_exits_2_not_1(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(_: Path) -> None:
        raise KeyError("record content")

    monkeypatch.setattr(cli, "inspect_path", fail)
    code, report, error = _run(EXAMPLES_DIR)
    assert (code, report) == (2, "")
    assert "KeyError" in error
    assert "record content" not in error


def test_symlinked_record_is_not_followed(tmp_path: Path) -> None:
    target = _write_lines(tmp_path / "outside.txt", [_example("rec_ex_0001")])
    folder = tmp_path / "run"
    folder.mkdir()
    try:
        (folder / "link.json").symlink_to(target)
    except OSError:
        pytest.skip("creating symlinks is not permitted here")
    code, _, error = _run(folder)
    assert code == 2
    assert "link.json" in error


# Untrusted text


def test_control_characters_in_tool_name_are_printed_as_text(tmp_path: Path) -> None:
    record = _example("rec_ex_0014")
    record["payload"]["tool_name"] = "x\x1b[2J\nrec_fake  verified"
    code, report, _ = _run(_write_lines(tmp_path / "r.jsonl", [_stamp(record)]))
    assert code == 0
    assert "\x1b" not in report
    row = _section(report, "Invocations")[1]
    assert row.endswith(r"tool_name=x\u001b[2J\u000arec_fake\u0020\u0020verified")


def test_identifiers_cannot_add_rows_or_columns(tmp_path: Path) -> None:
    record = _example("rec_ex_0014")
    record["record_id"] = "rec_1\nrec_2  verified"
    record["run_id"] = "run\r\x9b"
    record["correlation"]["invocation_id"] = "inv\u202e\u2028"
    _, report, _ = _run(_write_lines(tmp_path / "r.jsonl", [_stamp(record)]))
    (row,) = _section(report, "Timeline")
    assert len(row.split()) == 5
    assert row.split()[1] == r"rec_1\u000arec_2\u0020\u0020verified"
    assert r"run\u000d\u009b" in report
    assert r"inv\u202e\u2028 (1 record)" in report


def test_rejection_reason_escapes_and_shortens_record_text(tmp_path: Path) -> None:
    key = "k\x1b\n" + "x" * 5_000
    path = _write_lines(tmp_path / "r.jsonl", [{key: 1}])
    path.write_bytes(_edited(lambda r: r.update({key: 1})) + b"\n")
    _, report, _ = _run(path)
    (problem,) = _problems(report)
    assert r"\u001b\u000a" in problem
    assert 0 < problem.count("x") <= 80
    assert problem.endswith("...")


def test_escape_is_unambiguous() -> None:
    assert escape("a\\u001b") == r"a\\u001b"
    assert escape("a\x1b") == r"a\u001b"
    assert escape("\U000e0001") == r"\U000e0001"
    assert escape("héllo-日本") == "héllo-日本"
    assert escape("a b") == r"a\u0020b"
    assert escape("a b", keep_spaces=True) == "a b"
