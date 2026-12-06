<!-- SPDX-License-Identifier: Apache-2.0 -->

# Verifier verdicts and the claim statuses proposed in #6

**Status:** Research write-up. Not a decision, schema change, or implemented capability.
**Disclosure:** I maintain [agent-evidence-vectors](https://github.com/probityai/agent-evidence-vectors), the verifier and the tool-descriptor-digest corpus compared here. I am not an OWASP maintainer of this project.
**Informs:** [#6](https://github.com/OWASP/Agentic-Evidence/issues/6) (ADR-0015, [#42](https://github.com/OWASP/Agentic-Evidence/pull/42)), [#4](https://github.com/OWASP/Agentic-Evidence/issues/4) (ADR-0016, [#41](https://github.com/OWASP/Agentic-Evidence/pull/41)).

This write-up maps against ADR-0015 (merged as Proposed) and ADR-0016 (open in #41, Proposed). It does not decide either.

## Question

The offline verifier in [agent-evidence-vectors](https://github.com/probityai/agent-evidence-vectors) judges signed run records and gives a decision per record. How do its outputs line up with the four statuses in ADR-0015 clause 5 (`supported`, `supported_by_assertion_only`, `contradicted`, `insufficient_evidence`), and where do they not?

## Method

Read the verifier's own documentation: the [decision and verdict codes](https://github.com/probityai/agent-evidence-vectors/blob/7fd5f3d90be7fb1ebb1d4bdeb990f00579f580bf/docs/guides/offline-verify.md) and the [verifier contract](https://github.com/probityai/agent-evidence-vectors/blob/7fd5f3d90be7fb1ebb1d4bdeb990f00579f580bf/docs/reference/verifier-contract.md#receipt-verdict-codes). Compare each output with clauses 4 and 5 of ADR-0015 and with the comparability rule in ADR-0016.

## Findings

1. The verifier's `decision` has two values, `supported` when the record verifies and `contradicted` when it does not. A valid record also carries a verdict code: none when every substrate row is attested under the consumer's keys, `NOT_PUBLICLY_VERIFIABLE` when a row is unattested, `NOT_RECONSTRUCTIBLE` when the rows rest on no sealed observation record. A valid report takes the code of its worst row tier.
2. The two limit codes sit on the assertion axis of ADR-0015. Under clause 5, any `asserted` carrying element gives `supported_by_assertion_only`, so both limit codes map there. ADR-0015 keeps weakest link only as the default when a claim names no carrying elements (see its Alternatives), which is the only place the verifier's worst-row rule corresponds to it directly. The first row of the table is the exception: a verifier `supported` with no code is not ADR-0015's `supported` unless the carrying elements also arrived on an observing channel.

   | Verifier output | ADR-0015 status | Where they differ |
   |-----------------|-----------------|-------------------|
   | `supported`, no code | `supported` only if each carrying element is `observed` or `verified` | The verifier checks signatures and hashes, not the channel the event was seen on. |
   | `NOT_PUBLICLY_VERIFIABLE` | `supported_by_assertion_only` | The verifier reports the worst row tier. ADR-0015 reports it per carrying element, so a row outside the carrying list does not lower the status. |
   | `NOT_RECONSTRUCTIBLE` | `supported_by_assertion_only` | The same difference. The verifier's code also says that no sealed observation record exists, which ADR-0015 would show as the absence of an `observed` element. |

   An `attested` row is not `observed` or `verified`. In this project trust comes from the channel a record arrived on. A signature shows who signed a row, not that an independent point observed the event, so an attested row maps at most to the trust of whoever signed it.
3. `contradicted` is wider than ADR-0015's. The contract lists five failure codes. Three are conflicts between comparable elements: `LEAF_HASH_MISMATCH`, `PROOF_BROKEN`, and `SUMMARY_MISMATCH`, a summary that disagrees with its own rows. Two are not: `MALFORMED` (an unreadable record) and `CLAIM_NOT_BOUND` (a claim that cites no sealed record that can carry it). Under ADR-0015 clause 5 those two are a missing or not comparable required element, so they would read as `insufficient_evidence`. A mapping between the two projects should keep that difference visible.
4. Comparability is outside the verifier's decision today. Whether two digests were computed over the same bytes is the question in #4, and the verifier does not ask it. The [tool-descriptor-digest cases](https://github.com/probityai/agent-evidence-vectors/tree/7fd5f3d90be7fb1ebb1d4bdeb990f00579f580bf/corpora/vectors-tool-descriptor-digest) implement the comparability rule of ADR-0016 in three parts:
   - Unequal or missing profiles are a gap and never a contradiction. Six cases cover this, for example `gap-profiles-differ-digests-coincide`.
   - Equal profiles with different digests stay `contradicted`, which is ADR-0016 clause 5. Five cases cover this, for example `contradicted-description-rewritten`. Without this half a different profile would turn a real change into a gap.
   - A `partial` listing on either side (ADR-0016 clause 11) is not covered. The corpus records no listing completeness, so it has no case where a partial listing makes the comparison a gap.

   ADR-0016 clause 7 defines `agentic-evidence/1` over the complete descriptor as received, so a change confined to `annotations` moves its digest. The corpus has the same split: `contradicted-annotation-change-whole-descriptor` under the whole-descriptor profile, and `match-annotation-change-outside-the-profile` under a profile that does not cover annotations. Under the comparability rule the two never compare, which is the design.

## Limitations

The verifier judges a signed record after the fact; this project derives statuses from records an investigator holds, with trust assigned by channel. The mapping above compares definitions, not behaviour on the same inputs, and no scenario here exercises either side. A comparison on shared fixtures, run by someone other than the verifier's author, is a follow-up once the M1 fixtures exist.

The verifier's limit codes are not statuses. The contract says "A limit is not a pass": a limit says what the document cannot show, and a consumer that needs more refuses it. `supported_by_assertion_only` is a statement an investigator keeps and reports, not a refusal. Finding 2 lines the two up on the assertion axis, but one gates a consumer and the other records what the evidence supports.
