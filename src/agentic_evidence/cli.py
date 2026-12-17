# SPDX-License-Identifier: Apache-2.0
"""The ``ae`` command line (ADR-0014)."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from agentic_evidence.inspection import InputError, has_problems, ignored_note, inspect_path, render

EXIT_PROBLEMS = 1
EXIT_UNUSABLE = 2

# Tracebacks stay plain: a decorated one could print record content.
app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    pretty_exceptions_enable=False,
    rich_markup_mode=None,
)


@app.callback()
def main() -> None:
    """Inspect security evidence recorded from agentic AI executions."""
    # A callback keeps `inspect` a subcommand while it is the only command.


@app.command()
def inspect(
    path: Annotated[
        Path,
        typer.Argument(
            metavar="PATH",
            help="A .jsonl file (one record per line) or a folder of .json files.",
        ),
    ],
) -> None:
    """Show what the evidence records of one run contain.

    Checks each record against the v0.1 record model and recomputes its digests.
    It does not evaluate gaps or claims, and it can't check who set a record's trust.

    Exit codes: 0 if the report lists no problems, 1 if it lists problems, 2 if the
    input can't be used (for example, records from more than one run) and there is
    no report.
    """
    try:
        inspection = inspect_path(path)
        report = render(inspection).encode("utf-8")
        exit_code = EXIT_PROBLEMS if has_problems(inspection) else 0
        if inspection.ignored:
            typer.echo(f"note: {ignored_note(inspection.ignored)}", err=True)
        # Bytes, so that every platform writes UTF-8 with "\n" line endings.
        typer.echo(report, nl=False)
    except InputError as exc:
        typer.echo(f"error: {exc}", err=True)
        exit_code = EXIT_UNUSABLE
    except Exception as exc:
        # Python would exit 1 here, which must always mean a complete report.
        typer.echo(f"error: unexpected {type(exc).__name__}; no complete report", err=True)
        exit_code = EXIT_UNUSABLE
    raise typer.Exit(exit_code)
