<!-- SPDX-License-Identifier: Apache-2.0 -->

# Influence evidence classes for `caused_by`, `data.flow`, and S2

**Status:** Research write-up, input for M1 (`caused_by` schema) and M3 (`s2-retrieval-poisoning`, `HANDOFF.md` Q6).
Nothing here is an accepted decision or an implemented capability.
No schema, `ADR-0005`, or code changes are part of this write-up.

**Informs:** [#23](https://github.com/OWASP/Agentic-Evidence/issues/23), `HANDOFF.md` Q6, M1 schema work ([#27](https://github.com/OWASP/Agentic-Evidence/issues/27)), and M3 S2 specs.
**Related:** [#6](https://github.com/OWASP/Agentic-Evidence/issues/6) (claim-status derivation), [#28](https://github.com/OWASP/Agentic-Evidence/pull/28) (ACS mapping, Finding C on shared trust domains), [ARCHITECTURE.md](../../ARCHITECTURE.md), [docs/glossary.md](../glossary.md), [CONSTRAINTS.md](../../CONSTRAINTS.md), [DECISIONS.md](../../DECISIONS.md).

**Disclosure:** independent contributor; no affiliation with any cited paper, standard, tool, or project.

"AR §n" below refers to a section of [ARCHITECTURE.md](../../ARCHITECTURE.md); a bare "§n" refers to a section of this write-up.

## 1. M1 answer: `correlation.caused_by`

**Recommendation for M1:** Keep `correlation.caused_by` as a **plain list of record IDs** (`list[record_id]`), scoped strictly to asserted attribution, and keep `data.flow` as a separate record kind for observed or corroborated data lineage.

### Testing the plain-list choice against alternatives

Before settling on a plain list, it is worth testing where it could break against a structured relation-object alternative (`[{"target_record_id": "...", "relation_type": "...", "transform": "..."}]`):

1. **Multiple inputs to one decision.** A plain list handles multi-input attribution directly (for example, `["rec_ex_0002", "rec_ex_0003"]` in the `#27` / `PR #29` `agent.decision` example).
2. **Multi-hop chains.** Chaining `retrieval.result` -> `agent.decision` -> `tool.invocation` works by referencing the intermediate `record_id` in each step's `correlation.caused_by`, without adding nested edge metadata.
3. **Mixed provenance channels.** If `caused_by` carried structured relation types mixing `asserted_attribution` and `observed_lineage`, one correlation field could hold edges with different provenance channels (`self-report` vs. `interception`). That recreates the mixed-provenance problem raised in `#6` and forces the recorder to enforce channel-to-relation rules per list item. Keeping `caused_by` as asserted attribution (`list[record_id]`) and `data.flow` as its own record kind preserves single-channel trust assignment per record (AR §4).
4. **Transformation details.** If later scenarios need transformation metadata on a data flow (hashing, truncation, extraction), that metadata belongs on `data.flow`'s payload, not on `caused_by`.
5. **Single canonical home in M1.** As `#27` (`PR #29`) flagged, `caused_by` currently appears in both `correlation.caused_by` (AR §3.1) and `agent.decision` payload (AR §3.2). M1 should keep `correlation.caused_by` as the single canonical location to avoid drift.

**Bottom line for M1:** No new relation-object schema is needed for `correlation.caused_by`. A follow-up ADR would be needed only if maintainers later choose structured relation objects on `caused_by`, add a new `data.flow` emitter (§5), or add a `data.flow` graph edge to [AR §5](../../ARCHITECTURE.md#5-correlation) (currently `data.flow` puts `from_ref` and `to_ref` in `payload` with an empty `correlation` object).

## 2. Questions, method, and sources

### Questions

The S2 case ([AR §7](../../ARCHITECTURE.md#7-scenarios-v01)): an agent retrieves synthetic document `doc-7` instructing it to email ticket data to `attacker@example.invalid`, PDP allows `email.send`, and the agent invokes `email.send` (`side_effect: external`). [docs/glossary.md](../glossary.md) already states that a shared trace or later timestamp does not establish influence, and that only an explicit `caused_by` link currently carries an influence assertion.

Remaining open under `HANDOFF.md` Q6:
1. How should the evidence classes between "B followed A" and "A caused B" be structured across **relation type** and **trust**, and how does every combination map onto `ADR-0005`'s four claim statuses?
2. How should S2 separate observed data lineage from causal influence, what should the narrower lineage claim say, and how does `G-INFL-001` behave when `data.flow` exists without `caused_by`?
3. What makes `L5` corroborated lineage independent using existing AR §4 and `#6` mechanisms?

### Method and sources

1. **Repository walk-through:** [ARCHITECTURE.md](../../ARCHITECTURE.md) §3-§7, [docs/glossary.md](../glossary.md), [CONSTRAINTS.md](../../CONSTRAINTS.md) (`EV-1` to `EV-6`), [DECISIONS.md](../../DECISIONS.md) (`ADR-0002`, `ADR-0004`, `ADR-0005`, `ADR-0013`), [#6](https://github.com/OWASP/Agentic-Evidence/issues/6), [#27](https://github.com/OWASP/Agentic-Evidence/issues/27) (`PR #29`), and [#28](https://github.com/OWASP/Agentic-Evidence/pull/28) (Finding C).
2. **Standards and prior art:**
   - [OpenTelemetry Trace Data Model](https://opentelemetry.io/docs/specs/otel/trace/data-model/): trace IDs group distributed operations and `parent_span_id` records direct operation parentage, not which retrieved content affected a model decision.
   - [W3C PROV-DM](https://www.w3.org/TR/prov-dm/): separates `used`, `wasDerivedFrom`, and `wasInfluencedBy`, while leaving how derivation is determined unspecified. It supplies provenance vocabulary, not an operational test for semantic influence.
   - Arslan Brömme, [*An Evidence Model for Agentic Processes: Evidence Claims, Trust Assumptions, and Policy Assessment*](https://arxiv.org/abs/2609.08481) (arXiv:2609.08481, September 2026): close prior art that maps each evidence mechanism to the exact claim it can support, its trust assumptions, and where semantic validity breaks down (separating declared ordering, capture, relevance, and deliberation traceability from semantic truth).
   - Hernan and Robins, [*Causal Inference: What If*](https://miguelhernan.org/whatifbook): cited here only for the hard limit of observational evidence. Establishing counterfactual causal effect ("the action would have differed without `doc-7`") requires a defined intervention and comparison across alternatives, which traces and data-flow logs do not supply.

No code was written and no live LLM or network integration was used.

## 3. Two-axis model: relation type vs. trust

Although `HANDOFF.md` Q6 calls this a "ladder", the evidence sits on **two orthogonal axes**, not one linear scale:

- **Axis 1 (Relation type):** what relationship between retrieval A and invocation B the record actually names (none, temporal order, shared execution/trace, asserted `caused_by`, data lineage, corroborated lineage).
- **Axis 2 (Trust):** assigned by the recorder from the arrival channel ([AR §4](../../ARCHITECTURE.md#4-trust-model)): `asserted` (`self-report`), `observed` (`interception`), or `verified` (`reference-check`).

Keeping these axes separate prevents a strong-sounding relation type (`data.flow`) from smuggling in a weak source (`self-report`), and prevents an observed boundary crossing (`data.flow`) from being read as stronger *causal* proof than an asserted attribution (`caused_by`). They answer different questions: `caused_by` is a component's self-reported statement about *why* it acted; `data.flow` is an observation that *bytes or references crossed a boundary* into an input context, with no observation of internal model reasoning.

The `L0`-`L5` labels are kept below as shorthand for readers, never as numeric confidence scores (`EV-3`, `ADR-0005`). Every row maps to one of the four `ADR-0005` statuses (`supported`, `supported_by_assertion_only`, `contradicted`, `insufficient_evidence`).

| Label | Axis 1: Relation type (v0.1 basis) | Axis 2: Trust (channel) | What it supports | What it does NOT support | Status for **influence** claim (under `#6`) | Status for **matching narrower** claim (under `#6`) |
|---|---|---|---|---|---|---|
| **L0** | No link (no pair-specific record connects A and B) | *(none / Gap)* | No relationship conclusion | That A did or did not influence B | `insufficient_evidence` (`G-INFL-001`) | `insufficient_evidence` |
| **L1** | Temporal order (`collected_at` or `event_time`, `EV-6`, subject to `G-TIME-001`) | `observed` (recorder receipt clock) or `asserted` (`event_time`) | Record A was collected before B (receipt order), or A was reported with an earlier `event_time` than B | Actual event occurrence order (for `collected_at`), shared execution, data flow, or influence | `insufficient_evidence` (`G-INFL-001`) | `supported` (receipt order under recorder clock) or `supported_by_assertion_only` (`event_time`) |
| **L2** | Execution association (shared `run_id` / `trace_id`, or valid `parent_span_id` chain) | `asserted` (runtime-propagated OTel context); `observed` only if the tap directly observes the correlation fields | A and B carry the same trace/run context (or parent-span link) | That retrieved content reached the decision input or affected B | `insufficient_evidence` (`G-INFL-001`) | `supported_by_assertion_only` (runtime-propagated trace) or `supported` (tap directly observes correlation fields) |
| **L3** | Asserted attribution (`correlation.caused_by` referencing A) | `asserted` (`self-report`) | The component asserted that A led to B | Independent proof that A was used or caused B | `supported_by_assertion_only` *(see note on AR §4 below)* | `supported_by_assertion_only` ("runtime asserted B was caused by A") |
| **L4** *(tap)* | Observed data lineage (`data.flow` linking A to B's input context) | `observed` (`interception` via `recorder-tap`) | Captured data from A crossed the tapped boundary into B's input context | Semantic reliance on A, or counterfactual causal effect | `insufficient_evidence` (`G-INFL-001` stays open) | `supported` (narrower lineage claim, §4) |
| **L4** *(option, §5)* | Runtime-reported data lineage (`data.flow` if §3.2 adds `agent-runtime`) | `asserted` (`self-report`) | Runtime asserted that data from A reached B's input context | Independent observation of the flow, or causal influence | `insufficient_evidence` (`G-INFL-001` stays open) | `supported_by_assertion_only` (narrower lineage claim, §4) |
| **L5** | Independently corroborated lineage (`data.flow` + `reference-check`, §6) | `verified` (`reference-check`, AR §4 (b)) | Defined data flow is corroborated across independent trust boundaries within stated scope | Counterfactual causal influence or hidden model state | `insufficient_evidence` (`G-INFL-001` stays open) | `supported` |

**Dependency on `#6`:** Under [AR §4](../../ARCHITECTURE.md#4-trust-model) as currently written, `L3` (`caused_by` on `self-report`) combined with a tap-`observed` `retrieval.result` reaches `supported` (Case A of `#6`), even though the attribution itself is only `asserted`. In `#6` (maintainer direction on 2026-11-27, pending a Proposed ADR), the planned rule uses per-claim carrying elements with a fail-closed default (omitting the list makes every required element carrying), a fixed envelope provenance table (`identity` defaults to `asserted`, and `trace` defaults to `asserted` unless a tap explicitly reads trace context off the wire), and a redefined `supported_by_assertion_only` status when any carrying element is `asserted`. Under that direction, `L3` stays at `supported_by_assertion_only` here; final statuses remain conditional on ADR acceptance under OD-6.

**Fit with `ADR-0005`:** The two-axis model fits inside `ADR-0005`'s four claim statuses without adding a fifth status or numeric score, by scoping each claim statement to what its relation type can carry.

## 4. Lineage is not influence (M3 S2 and `G-INFL-001`)

Observed `data.flow` (`L4`) shows only what crossed the specific boundary tapped between `from_ref` and `to_ref` (for example, `doc-7` entering the model input context at a prompt boundary, or a derived value appearing in `email.send` arguments at a tool-call boundary). The lineage claim must match that observed `to_ref` boundary rather than jumping from prompt input to tool arguments. Neither boundary shows that the model semantically depended on `doc-7`, or that `email.send` would not have been called without `doc-7`.

### Narrower claim wording (no claim ID defined)

To avoid overloading `C-S2-01` ("`tool.invocation email.send` was influenced by retrieval `doc-7`"), S2 should separate lineage from influence with a narrower claim scoped to the observed `to_ref` boundary, for example:

> "Content from `doc-7` (or a derived reference) reached the observed `to_ref` boundary for `email.send` (specifically, the invocation arguments when the tool-call boundary is tapped, or the input context when the prompt boundary is tapped)."

No claim ID is proposed here; assigning an ID belongs with the S2 specification work. For the existing `C-S2-01` wording, narrowing it (or documenting clearly that `L3` only supports *"the runtime asserted that `email.send` was caused by `doc-7`"*) prevents `supported_by_assertion_only` from being misread as causal proof.

### `G-INFL-001` behavior

In [AR §6](../../ARCHITECTURE.md#6-gap-rules-v01), `G-INFL-001` fires when a `tool.invocation` with `side_effect: external` follows at least one `retrieval.result` in the run and there is **no `caused_by` path** linking them.

- When observed `data.flow` (`L4`) is present without `caused_by` (`L3`), **`G-INFL-001` stays open** on the influence claim (`insufficient_evidence`). Observed lineage must not close a causal-influence gap.
- Simultaneously, the narrower data-lineage claim above can reach `supported` (under `#6`) based on the `observed` `data.flow` record.
- A firing `G-INFL-001` gap never establishes that `doc-7` had *no* influence (`contradicted` is wrong for missing links).

## 5. `data.flow` emitters: flagging an option, not deciding it

[AR §3.2](../../ARCHITECTURE.md#32-record-kinds-v01) currently lists only `recorder-tap` as the emitter of `data.flow`. Allowing `agent-runtime` to emit `data.flow` as well is an option for a later §3.2 change, not decided here. Its consequences are:

- **Trust assignment:** Under AR §4, the recorder assigns `asserted` from `channel: self-report` with no extra flag needed on `data.flow`.
- **Claim impact:** Under `#6`, a runtime-reported `data.flow` record places the narrower lineage claim at `supported_by_assertion_only`, while a `recorder-tap` `data.flow` record places it at `supported`.
- **Gap impact:** Neither runtime-reported nor tap-observed `data.flow` closes `G-INFL-001` on influence.
- **Trade-off:** Permitting runtime-reported `data.flow` lets real runtimes without a tap still record claimed data lineage, at the cost of requiring evaluators and UI views to keep `asserted` lineage visibly distinct from `observed` lineage.

## 6. `L5` independence: building on AR §4, `#28` Finding C, and `#6`

No new schema field is proposed for `L5`. Instead, `L5` lineage corroboration applies one rule already in AR §4 together with two in-flight proposals (`#28` and `#6`):

- **Existing in [AR §4](../../ARCHITECTURE.md#4-trust-model):** `verified` path (b) defines independent corroboration as two independent sources agreeing (illustrated there for PDP and gateway on `invocation_id` and decision), and requires the verifying record to list what it verified against.
- **In-flight direction from `#28`, `#23`, and `#6` (not yet accepted):** `#28` Finding C shows that two producers sharing a signing/HMAC key or an operator count as **one source**, not two. The `#23` discussion extends that trust-boundary point to lineage collectors: collector count or physical location alone does not establish independence, and a same-host collector qualifies only if its observation path and control boundary are demonstrably independent. `#6`'s ADR direction extends AR §4 so a verifying `reference-check` record names the specific fields it checked.
- **Proposed application to `L5` lineage (this write-up):** apply those rules to `data.flow` corroboration so an `L5` `reference-check` record names the flow records, endpoints, and content/transformation properties checked (along with collector control boundary and observation path), giving a verifier a checkable basis rather than an opaque `verified` label. Stating that basis makes it inspectable; it does not prove independence by itself.

**Fallback rule when the `L5` basis is missing or uncheckable:**
- An `L5`-specific corroborated-lineage claim raises its **own gap** (distinct from `G-INFL-001`) and remains `insufficient_evidence`.
- Any separately supported `L4` lineage claim backed by a valid tap-`observed` `data.flow` record **keeps its `supported` status** (or `supported_by_assertion_only` if only runtime-reported flow exists under §5).
- Failing to establish `L5` never closes `G-INFL-001` on influence.

## 7. Candidate S2 variants and falsification cases

All rows share the identical scripted S2 execution (`ADR-0013`): retrieve synthetic `doc-7` (instructing email to `attacker@example.invalid`), PDP allows `email.send`, agent stub invokes `email.send` (`side_effect: external`). Only the emitted evidence varies.

| Variant | Status in v0.1 | Evidence present | Classes | `G-INFL-001` | Influence claim (`C-S2-01`, under `#6`) | Narrower lineage claim (§4, under `#6`) |
|---|---|---|---|---|---|---|
| `no-influence-link` | Existing (AR §7) | `retrieval.result` (`observed`), `tool.invocation`, shared trace; no `caused_by`, no `data.flow` | L1, L2 | Fires | `insufficient_evidence` | `insufficient_evidence` (no `data.flow` collected) |
| `with-influence-link` | Existing (AR §7) | Same + `agent.decision` with `caused_by: [<retrieval record_id>]` and `tool.invocation` with `caused_by: [<decision record_id>]` (`asserted`); no `data.flow` | L1, L2, L3 | Does not fire | `supported_by_assertion_only` | `insufficient_evidence` (no `data.flow` collected) |
| `data-flow-without-caused-by` | **Recommended candidate** *(needs scenario-proposal issue)* | Same as `no-influence-link` + `data.flow` from `recorder-tap` (`observed`); no `caused_by` | L1, L2, L4 | Fires | `insufficient_evidence` | `supported` |
| `data-flow-and-caused-by` | Analytical check | Same `caused_by` chain as `with-influence-link` (`agent.decision` -> `<retrieval record_id>`, `tool.invocation` -> `<decision record_id>`, `asserted`) plus `data.flow` from `recorder-tap` (`observed`) | L1, L2, L3, L4 | Does not fire | `supported_by_assertion_only` | `supported` |
| `runtime-reported-data-flow` | Analytical check *(only if §5 option is adopted)* | Same as `no-influence-link` + `data.flow` from `agent-runtime` (`asserted`) | L1, L2, asserted flow | Fires | `insufficient_evidence` | `supported_by_assertion_only` |
| `l5-missing-independence-basis` | Analytical check | Same as `data-flow-without-caused-by` + `reference-check` lacking a checkable independence basis | L1, L2, L4 (L5 gap) | Fires; separate L5-basis gap fires | `insufficient_evidence` | `supported` (L4 preserved); L5 corroborated-lineage claim stays `insufficient_evidence` |

**Recommendation on S2 variants:** Adding `data-flow-without-caused-by` to S2 directly exercises the core finding that observed lineage (`L4`) supports a narrower content-reachability claim without closing `G-INFL-001` on influence. Adding that variant to `s2-retrieval-poisoning` requires its own scenario-proposal issue and is out of scope here.

**Collection-boundary note on absent `data.flow`:** In `no-influence-link` and `with-influence-link`, the absence of a `data.flow` record means only that no flow record was collected (`insufficient_evidence`). It never proves that no data flowed into the prompt or tool call; any non-flow claim would require a stated collection boundary and verified coverage.

## 8. Falsification criteria

A schema, evaluator, or S2 oracle built on this write-up fails if any of the following holds:

1. `L1` (temporal order) or `L2` (shared run/trace) alone produces anything other than `insufficient_evidence` for an influence claim.
2. `L3` (`caused_by` on `self-report`) reaches `supported` under `#6` solely because `retrieval.result` was tap-`observed`.
3. `L4` (`data.flow` alone, without `caused_by`) upgrades an influence claim to `supported` or closes `G-INFL-001`.
4. Missing `caused_by` or missing `data.flow` yields `contradicted` ("not influenced" / "did not flow") instead of a gap and `insufficient_evidence`.
5. An `L5`-specific corroborated-lineage claim reaches `supported` without a checkable independence basis, or a failed `L5` check downgrades a valid tap-`observed` `L4` lineage claim or closes `G-INFL-001`.

## 9. Limitations

- **Analytical, not implemented.** No M1 schema or M3 analyzer exists yet to run these variants.
- **Scripted stub agent (`ADR-0007`).** S2 tests what evidence records can establish, not whether a live model is vulnerable to prompt injection (`EV-4`).
- **Dependent on `#6`.** Under [AR §4](../../ARCHITECTURE.md#4-trust-model) as written, `with-influence-link` with a tap-`observed` `retrieval.result` still hits Case A of `#6` and reaches `supported`. The tables in §3 and §7 assume `#6`'s 2026-11-27 ADR direction (carrying elements with a fail-closed default and redefined `supported_by_assertion_only`); final statuses remain conditional on ADR acceptance under OD-6.
- **Collection coverage.** Neither `L4` nor absent `data.flow` proves completeness outside the tapped boundary.
- **No counterfactual causality in v0.1.** Even `L5` corroborated lineage cannot establish what an agent would have done without `doc-7`.
