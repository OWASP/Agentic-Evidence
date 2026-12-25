# SPDX-License-Identifier: Apache-2.0
"""Gap model mirroring the canonical v0.1 JSON Schema.

Gaps are analyzer outputs, not evidence records.
Validation establishes schema conformance, not trust.
"""

from __future__ import annotations

import re
from typing import Annotated, Literal

from pydantic import BeforeValidator, Field, field_validator

from agentic_evidence.model.record import _Strict

NonEmptyString = Annotated[str, Field(min_length=1)]


def _to_subject_tuple(value: object) -> object:
    """Preserve array order and prevent in-place mutation."""
    if isinstance(value, list):
        return tuple(value)
    return value


SubjectRecordIds = Annotated[
    tuple[NonEmptyString, ...],
    BeforeValidator(_to_subject_tuple),
]


class Gap(_Strict):
    """Analyzer statement describing missing evidence.

    Direct model_validate_json() does not reject duplicate JSON keys.
    When duplicate-key rejection is required, use load_record_json()
    on the raw input before calling model_validate().
    """

    schema_version: Literal["0.1.0"]
    gap_id: NonEmptyString
    run_id: NonEmptyString
    rule_id: str
    subject_record_ids: SubjectRecordIds
    missing: NonEmptyString
    blocks_conclusion: NonEmptyString
    severity: Literal["high", "low"]

    @field_validator("rule_id")
    @classmethod
    def _validate_rule_id(cls, value: str) -> str:
        if re.fullmatch(r"G-[A-Z]+-[0-9]{3}", value) is None:
            raise ValueError("invalid gap rule_id")
        return value

    @field_validator("subject_record_ids")
    @classmethod
    def _validate_unique_subjects(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if len(value) != len(set(value)):
            raise ValueError("subject_record_ids must be unique")
        return value
