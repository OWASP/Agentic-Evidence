<!-- SPDX-License-Identifier: Apache-2.0 -->
# Scope of an MCP descriptor comparison

**Status:** Research draft for maintainer review; not a merged or accepted implementation. Affiliation: Paraphern, maintainer of [RugSnare](https://github.com/Paraphern/rugsnare). AI assisted with the draft. The structural observations below are attributed to the earlier Paraphern report; this draft does not claim an independent run.

## Question

Does a change in a complete catalog establish that the descriptor of a particular tool changed? This distinction can help interpret C-S3-01 and the proposed ADR-0016 clause 7 without changing the evidence schema or the approval record design.

## Method and sources

This note summarizes the already reported structural observations in [issue #117](https://github.com/OWASP/Agentic-Evidence/issues/117) and the [maintainer's scope decision](https://github.com/OWASP/Agentic-Evidence/issues/117#issuecomment-8109397346). They use synthetic material from Paraphern's [RugSnare](https://github.com/Paraphern/rugsnare) at revision `9b64e14857ceb304ed308bb25530c5111bfc9db4`. The comparison is of parsed definitions, not an execution trace. All complete-listing observations are interpreted under the same comparison profile and revision. The source report does not establish a deployed verifier's profile conformance.

Relevant design baseline: [ADR-0016](https://github.com/OWASP/Agentic-Evidence/blob/e6b9a63fa0fbee48a2939e7ec7864f66dfd1b851/DECISIONS.md), [#20](https://github.com/OWASP/Agentic-Evidence/issues/20), and the separate approval-record design [PR #92](https://github.com/OWASP/Agentic-Evidence/pull/92). The comparison complements the existing [approval binding research](https://github.com/OWASP/Agentic-Evidence/blob/e6b9a63fa0fbee48a2939e7ec7864f66dfd1b851/docs/research/mcp-approval-binding-and-digest-provenance.md).

## Findings and interpretation

| Condition in the recorded synthetic controls | Catalog comparison | Selected descriptor comparison | Interpretation |
| --- | --- | --- | --- |
| Equivalent definitions | Equal | Equal | Structural equality only; no claim about execution. |
| Other definition changed, selected one unchanged | Different | Equal | A catalog-level difference alone does not establish a difference in the selected definition. |
| Selected definition changed | Different | Different | A structural change is present in the selected definition. |
| Listing completeness is not established (separate limitation) | Not established | Not established on that basis alone | Record the missing evidence rather than treating an incomplete collection as a clean comparison. |

## Limitations

- This is a distinction between the scope of observations, not an authorization decision, an attack finding, or a proposed enforcement mechanism. Equality is not a safety verdict; inequality does not establish harmful intent.
- Records of an approval, its scope, the actual invocation, and any observed effect remain separate evidence requirements. This note does not modify C-S3-01 expectations, ADR-0016, #20, PR #92, schemas, or implementation.
- The complete-listing rows summarize previously reported local structural comparisons. The incomplete-listing row is an evidence-quality limitation, not a measured test result. No live server was accessed, no agent was invoked, and no new check was run for this draft.
- The source revision and the comparison profile must be carried with results; the earlier report is not evidence that an external implementation used an equivalent profile.
