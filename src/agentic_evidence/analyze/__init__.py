# SPDX-License-Identifier: Apache-2.0
"""Pure functions: gap rules (G-*) and claim evaluation (C-*).

Claim evaluation lives in ``agentic_evidence.analyze.claims`` (issue #105).
Gap rules remain the milestone M3 work named in HANDOFF.md.
"""

from agentic_evidence.analyze.claims import (
    AUTHORIZATION_EVALUATOR,
    OUTCOME_EVALUATOR,
    ClaimDeclaration,
    ClaimStatus,
    EvaluatedClaim,
    OutcomeClaim,
    evaluate_claims,
)

__all__ = [
    "AUTHORIZATION_EVALUATOR",
    "OUTCOME_EVALUATOR",
    "ClaimDeclaration",
    "ClaimStatus",
    "EvaluatedClaim",
    "OutcomeClaim",
    "evaluate_claims",
]
