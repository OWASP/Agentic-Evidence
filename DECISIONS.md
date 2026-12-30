# DECISIONS.md — Architecture Decision Log

Lightweight ADRs. Every decision is **Proposed** until a project maintainer marks it **Accepted** in a merged PR. Superseded decisions stay in the log with a pointer to the replacement.

Format: Context → Decision → Consequences → Alternatives considered.

| ID | Title | Status |
|----|-------|--------|
| ADR-0001 | Python 3.12 for the MVP, not Go | Proposed |
| ADR-0002 | Evidence record is the unit; OpenTelemetry is the correlation transport | Proposed |
| ADR-0003 | JSON Schema is the canonical contract; pydantic mirrors it | Proposed |
| ADR-0004 | Three trust levels on records; "unknown" is a Gap | Proposed |
| ADR-0005 | Gaps and claims are first-class outputs; four claim statuses | Proposed |
| ADR-0006 | Determinism via injected clock and derived IDs | Proposed |
| ADR-0007 | Scripted stub agent; no live LLM | Proposed |
| ADR-0008 | SQLite append-only store + deterministic zip bundles | Proposed |
| ADR-0009 | Bundle integrity = SHA-256 manifest; no signing in v0.1 | Proposed |
| ADR-0010 | UI accesses data only through the read-only API | Proposed |
| ADR-0011 | Minimization: digests and references, not raw content | Proposed |
| ADR-0012 | OTel GenAI semantic conventions inform naming, not the contract | Proposed |
| ADR-0013 | Scenario variants vary evidence, not behaviour | Proposed |
| ADR-0014 | Tooling: uv, ruff, mypy, pytest, Typer | Proposed |
| ADR-0015 | Record provenance and claim-status semantics | Proposed |
| ADR-0016 | `descriptor_digest` carries a profile; comparison requires equal profiles | Proposed |
| ADR-0017 | Dispatch and independent effect evidence | Proposed |
| ADR-0018 | Evaluated claims are declared by the scenario, not by the oracle | Proposed |
| ADR-0019 | `ae inspect`: input, output sections and exit codes | Proposed |
| ADR-0020 | Cross-source ordering conclusions record their bound provenance; a claim cannot rest on a defaulted, assumed or undeclared bound | Proposed |
| ADR-0025 | Authority grants, revocations and what a decision relied on (scenario D) | Proposed |
| OD-1 … OD-6 | Open decisions | Open |

---

## ADR-0001 — Python 3.12 for the MVP, not Go

**Context.** README lists "Python with FastAPI, or Go where appropriate". Two languages in an incubation-stage repo doubles CI, review burden, and contributor onboarding.
**Decision.** Single language: Python 3.12 for everything in v0.1.
**Consequences.** Lowest barrier for security-practitioner contributors; native OTel SDK, FastAPI, Streamlit, jsonschema. Go may be reconsidered for a future high-volume ingestion adapter, via a new ADR.
**Alternatives.** Go core + Python UI (rejected: two toolchains for no MVP benefit).

## ADR-0002 — Evidence record is the unit; OTel is the correlation transport

**Context.** OTel spans carry trace context well but have no notion of trust level, provenance channel, or gaps, and span attributes are loosely typed. FAQ states traces do not prove what an agent did.
**Decision.** The `EvidenceRecord` (schema-validated) is the unit of evidence. OTel provides `trace_id`/`span_id`/`parent_span_id` and optional OTLP export for interoperability. Spans are never treated as evidence on their own.
**Consequences.** Some duplication between span attributes and records. Clear separation between "what was emitted for observability" and "what we evaluate as evidence".
**Alternatives.** Spans-as-evidence with custom attributes (rejected: can't express trust or gaps cleanly; attribute limits; tempts overclaiming).

## ADR-0003 — JSON Schema is canonical; pydantic mirrors it

**Context.** The schema is a published artifact other projects may consume. Generating it from pydantic ties the contract to an implementation detail.
**Decision.** Hand-written JSON Schema (draft 2020-12) in `schemas/evidence/v<semver>/`. Pydantic v2 models mirror it; a parity test validates model output against the schema and fixtures against both.
**Consequences.** Two artifacts to keep in sync; the parity test catches drift.
**Alternatives.** Schema generated from pydantic (rejected for contract stability).

## ADR-0004 — Three trust levels on records; "unknown" is a Gap

**Context.** README requires distinguishing observed records, component assertions, independently verified evidence, and unknowns.
**Decision.** `trust ∈ {asserted, observed, verified}` on records, assigned by the recorder from the arrival channel (see ARCHITECTURE §4). Unknowns are `Gap` objects, not records with `trust: unknown`.
**Consequences.** Nothing can be "a record of nothing". Trust can't be self-declared by emitters.
**Alternatives.** Numeric trust score (rejected: false precision); four-level enum on records (rejected: conflates absence with weak presence).

## ADR-0005 — Gaps and claims are first-class; four claim statuses

**Context.** The project's value is stating what evidence does and doesn't support.
**Decision.** Analyzer outputs only `Gap` and `Claim`. Claim status ∈ {`supported`, `supported_by_assertion_only`, `contradicted`, `insufficient_evidence`}.
**Consequences.** No "detected/not detected" output anywhere. Tests assert statuses per variant.
**Alternatives.** Boolean findings (rejected: hides assertion-only support); confidence scores (rejected for v0.1, EV-3).

## ADR-0006 — Determinism via injected clock and derived IDs

**Context.** Repeatability is a project principle; golden bundles need byte-identical output.
**Decision.** `Clock` protocol injected everywhere (`FixedStepClock` in scenarios). IDs are `uuid5(NAMESPACE, f"{seed}:{counter}")` with a per-run counter. OTel configured with a deterministic `IdGenerator`. Lint rule bans `datetime.now`, `time.time`, `uuid4`, unseeded `random` in `src/`.
**Consequences.** Slightly awkward APIs (clock passed around); fully reproducible bundles.
**Alternatives.** Normalize timestamps/IDs at comparison time (rejected: hides nondeterminism bugs).

## ADR-0007 — Scripted stub agent; no live LLM

**Context.** FAQ: initial scenarios must not need a live model. LLM output is nondeterministic and adds cost/keys.
**Decision.** `sim/` executes scripted steps; "decisions" are fixture data.
**Consequences.** Scenarios demonstrate evidence properties, not model susceptibility — docs must say so.
**Alternatives.** Local model (e.g. Ollama) with fixed seed (deferred: still nondeterministic across hardware/versions).

## ADR-0008 — SQLite append-only store + deterministic zip bundles

**Decision.** SQLite with insert-only store API; bundle = deterministic zip of canonical JSON/JSONL (ARCHITECTURE §8).
**Consequences.** Zero-infra, inspectable. Not tamper-proof — documented.
**Alternatives.** JSON fixtures only (rejected: awkward queries for UI); Postgres (rejected: infra).

## ADR-0009 — Bundle integrity = SHA-256 manifest; no signing in v0.1

**Context.** RESOURCES notes a hash only helps if the reference is trusted. Signing needs key management decisions out of MVP scope.
**Decision.** `SHA256SUMS` + per-record digests. Manifest field `integrity: "sha256-manifest"`.
**Consequences.** Detects accidental corruption; does not resist a capable tamperer. Stated plainly in docs.
**Alternatives.** DSSE/Sigstore signing (deferred → OD-3).

## ADR-0010 — UI accesses data only through the read-only API

**Decision.** Streamlit UI calls FastAPI; no direct SQLite access. API binds 127.0.0.1.
**Consequences.** One security boundary to harden; API is reusable by other front ends.

## ADR-0011 — Minimization: digests and references, not raw content

**Decision.** Records store `*_digest` and `*_ref` for prompts, retrieved content, descriptors, tool args/outputs. Raw content only with `retain_content: true` on synthetic scenarios.
**Consequences.** Some investigation questions ("what did the doc say?") need the fixture, which is fine for synthetic data and models real-world privacy constraints.

## ADR-0012 — OTel GenAI semantic conventions inform naming, not the contract

**Context.** The GenAI/agent semantic conventions are still evolving; binding the schema to them risks churn.
**Decision.** Use them as naming guidance and provide a documented mapping table; the evidence schema stays independent and versioned.
**Consequences.** A mapping doc to maintain. Revisit when the conventions stabilize.

## ADR-0013 — Scenario variants vary evidence, not behaviour

**Decision.** Within a scenario the scripted execution is identical across variants; variants change which records are emitted and by which channel.
**Consequences.** Directly demonstrates "same events, different provable conclusions" — the project's core message.

## ADR-0014 — Tooling

**Decision.** `uv` (lockfile), `ruff`, `mypy --strict`, `pytest` (+ `hypothesis` for canonical serialization), `jsonschema`, Typer CLI (`ae`), GitHub Actions, Dependabot, CycloneDX SBOM on release.

## ADR-0015 — Record provenance and claim-status semantics

**Context.** Under ARCHITECTURE §4 a record has one `trust`, set from its arrival channel, and a claim is `supported` when all required elements are present and at least one is `observed` or `verified`. #6 describes two overclaims. In Case A, a claim reaches `supported` through an `observed` descriptor although the approval it is about is only `asserted`. In Case B, two digests of an unchanged descriptor, computed under different rules, make a claim `contradicted`. Nothing in §3–§5 stops a record from holding a value its channel could not produce.

**Decision.**

1. **Envelope fields have a declared provenance.**

   | Field | Provenance |
   |-------|------------|
   | `event_time` | Reported by the component, `asserted` whatever the record's `trust` (§3.1, EV-6). |
   | `collected_at` | Recorder clock, stamped at receipt (EV-6). |
   | `correlation.caused_by` | The trust of the record that asserts it (§5). |
   | `trace` | `asserted`, or `observed` where a tap reads it from the intercepted message and says so. |
   | `identity` | `asserted`: the emitter supplies it on every channel. |

   The recorder computes `record_digest` (§2). Which other §3.1 fields it stamps, including `source` and `trust`, is left to #33. As evidence of when an event occurred, `collected_at` has its record's trust; for an `asserted` record it only bounds the event from above, so it never shows that the event occurred after another. A claim whose conclusion rests on an envelope field outside this table and `correlation` (clause 2) treats it as `asserted`.

2. **Payload fields may not differ from the record's trust.** A field the arrival channel cannot produce goes in another record, from a channel that can. The rule covers `correlation` fields too, except `caused_by`. ADR-0016 (#41) applies it to `profile`. A per-kind, per-channel allowlist in the M1 schema enforces the rule: a record carrying a field not listed for its kind and channel is rejected at ingest. `descriptor_digest` is not listed for `tool.invocation` via `interception`, nor for `tool.descriptor.observed` via `interception` with `observed_via: invocation`: a client–server tap sees `tools/call`, which carries no descriptor bytes (#7 §3.3). Until #33 settles `placement`, the rows assume a client–server tap. `caused_by` is on no `interception` row; its shape is #23's. Limitation: the allowlist cannot reject an inferred value in a field the channel may carry, so it excludes only inferences already identified, such as `side_effect` on `tool.invocation`, kept off the `interception` row until HANDOFF Q5 settles where it is classified.

3. **Verifying records name the fields they checked.** A verifying record (`channel: reference-check`) names each record and each field it compared. Its payload holds only those fields and references to those records. It never counts as another record of its kind in any count or gap rule (Q5 of the #29 examples). Outside the pin comparison in clause 4 (d) it fills no claim element. It applies only where each record it names was accepted and holds the value it reports.

4. **Carrying elements.**

   (a) *Definition and default.* Each claim definition names its carrying elements: the required elements its conclusion rests on, not those that only give context. A join value is carrying when the conclusion is about the record it joins. Carrying stays at record granularity: a carrying element is a record of the kind the claim names. With no list, every required element is carrying. A list is never empty.

   (b) *Selectors.* Only records that carry the field the claim reads and match the element's selector in the claim definition give an element a value or a trust level. A selector may condition on payload fields (such as `observed_via`) and on the record's channel and trust. It never excludes a record because its value disagrees with the claim or with another record. A record the selector excludes stays in the bundle but gives the element no value, trust level or conflict. The list and its selectors are fixed in analyzer code, out of an emitter's reach, and each built-in claim has a test that fails if its list leaves out an element its conclusion rests on.

   (c) *Combining trust.* Where several records admitted under (b) give an element the same value, it takes the highest of their trust levels.

   (d) *Comparison claims and pins.* A claim that compares two values names both as carrying, including a digest in a `reference.pin`. Where the recorder has compared the pin, under ARCHITECTURE §4 (a), with the `observed` record that supplies the other value, the claim reads both values from the `verified` verifying record and can be `supported`. The recorder writes such a record only against a pin whose source is outside the agent's control: in v0.1, the scenario fixture. How the recorder tells a fixture pin from any other at ingest is left to #33. Against any other pin, a comparison claim is at most `supported_by_assertion_only`.

5. **Claim-status semantics.** Comparability is defined by ADR-0016 for descriptor digests and by the claim definition otherwise.
   - `supported`: all required elements present and comparable, every carrying element `observed` or `verified`, no contradiction and no blocking Gap.
   - `supported_by_assertion_only`: as `supported`, except that at least one carrying element is `asserted`.
   - `contradicted`: a required element comparable with the claim's own value conflicts with it, or two comparable required elements conflict.
   - `insufficient_evidence`: no contradiction, and either a required element is missing or not comparable, or a blocking Gap exists.

   Until the analyzer work (M3) settles how differing values combine, accepted records that give an element differing comparable values are a conflict under `contradicted`, and a verifying record replaces only the values of the records it names. No status or trust level is added (EV-1, EV-3).

**Consequences.** Amends ADR-0004 and ADR-0005; supersedes neither. Not additive: no schema file exists yet, but documented outcomes change. The `verified` example records `rec_ex_0008` and `rec_ex_0013` change with the M1 schema under clause 3, because their payloads carry fields they did not compare; their trust does not change. The tap invocation `rec_ex_0015` loses `side_effect`. In S3 (ARCHITECTURE §7), while clause 2 assumes a client–server tap, no `interception` record of the invocation can carry `descriptor_digest`, so in `tapped-both` G-DESC-001 fires and C-S3-01 becomes `insufficient_evidence`, not `contradicted`; the invocation-side comparison in `pinned` is affected the same way. A tap placed where descriptor bytes pass at invocation (#33), with both digests comparable under ADR-0016, restores `contradicted`. In v0.1 an ARCHITECTURE §4 (b) verifying record such as `rec_ex_0013` fills no claim element, so it changes no status; how one may is left to M3. `supported_by_assertion_only` no longer means "all required elements present, all `asserted`" (§4). Case A becomes `supported_by_assertion_only`, and Case B `insufficient_evidence` once ADR-0016 gives each digest a profile. Under clause 2 a host approval of a tool definition cannot sit on `authz.decision`, so it is its own record (#7 Option A). A `supported` pin match states only equality with the pin (EV-5): not that the pin is expected or safe, nor that it predates a descriptor change. An agent-written pin still keeps G-DESC-003 from firing. Any emitter whose records an element's selector admits can make a claim `contradicted` by adding a conflicting record; `contradicted` does not say which record is right. An element whose selector admits no `asserted` record is missing when only `asserted` records exist, so, unless other elements conflict, its claim is `insufficient_evidence`, not `supported_by_assertion_only`. Until #33 binds records to ingest points, an emitter that writes `source` chooses its own allowlist row and trust (and so which selectors admit its records), and any emitter can present its pin as the fixture's. Expected statuses change where a `supported` claim has an `asserted` carrying element, including the expected-status tables in #21 and the scenarios of #2, which follow the current §4. Once both ADRs are merged, one change can update ARCHITECTURE §3–§7 (S1–S3 included) and the glossary, carrying ADR-0016's equal-profiles qualifier on the §4 `contradicted` example. Proposed; acceptance waits on OD-6 (#32).

**Alternatives.** Weakest link over all required elements (kept only as the no-list default: applied everywhere, it downgrades a claim for an incidental `asserted` element). Trust per field (rejected: it gives a record more than one trust, against ADR-0004). Keeping the §4 rule (rejected: Case A and Case B stay overclaims, contrary to EV-4). A dedicated kind for verifying records (left to M1).

## ADR-0016 — `descriptor_digest` carries a profile; comparison requires equal profiles

**Context.** `descriptor_digest` is a bare `"sha256:…"` string in the record shape at ARCHITECTURE §3.1, and §5 item 4 makes it a join between an invocation, a `tool.descriptor.observed` and a `reference.pin`. The string records a digest without recording which bytes the digest covers, so two honest producers hashing the same tool descriptor under different rules produce different values. Published profiles disagree on exactly that: whether an absent member is the empty string or omitted, and whether a transformation inside a member changes the digest. §4 then resolves `contradicted` where "a required element exists that conflicts (e.g. invocation digest ≠ pinned digest)", so a serialisation disagreement reads as the project's strongest negative verdict about a descriptor that never changed. `schemas/evidence/v0.1/` is empty, so this is a question about what to write rather than a migration (EN-3).

**Decision.**
1. `descriptor_digest` becomes an object with `profile` (required), `profile_revision` (optional), `algorithm` and `value`, at both sites the merged examples carry it: `correlation.descriptor_digest` and `payload.descriptor_digest`.
2. A pin and an observation are compared only when `profile` and `profile_revision` are equal on both sides. Where more than one candidate `tool.descriptor.observed` is available, comparison uses every comparable candidate: if any candidate is comparable to the pin, the comparison is made against the comparable ones and clause 3 does not fire. Differing comparable values then resolve under clause 5, which lines up with ADR-0015 clause 5. Without this, a runtime adding an observation under a different profile would turn a real conflict into a gap, which is the downgrade clause 5 exists to prevent.
3. Where no candidate is comparable, the result is the gap `G-DESC-004`, not `contradicted`, and §6 gains the row `| G-DESC-004 | digests not comparable (profile or revision differs, or either listing is partial) | "descriptor in use was the one pinned" |`.
4. `G-DESC-004` takes precedence over `G-DESC-002` wherever a candidate `tool.descriptor.observed` exists but none is comparable. Without this the join fails on an incomparable pair, `G-DESC-002` fires, and the analyzer reports "descriptor in use was not the one listed", which is the same false discrepancy this ADR exists to remove, moved one rule along.
5. Where `profile` and `profile_revision` are equal, neither listing is `partial`, and the values differ, `contradicted` stands. The profile licenses a comparison, it does not excuse one. Without this clause an emitter wanting a real descriptor swap downgraded could assert a different profile and convert the strongest negative verdict into a gap.
6. `profile` travels on the same channel as the digest it describes: a recorder sets it on digests it computed itself, a `reference.pin` carries the pin's out-of-band trust, and a runtime-supplied profile is `asserted` exactly as the runtime's digest is. A runtime-supplied profile is not refused, because refusing it would leave no record of what the runtime believed it was hashing.
7. The project defines one profile for v0.1. `agentic-evidence/1` is SHA-256 over RFC 8785 (JCS) of the complete tool descriptor object as received, with no member added, removed or defaulted. An absent member stays absent, and a change confined to `title` or `annotations` moves the digest.
8. External profile identifiers may appear as `profile` values, and none is adopted into the contract. Known external profiles are recorded in a short `docs/` table as mapped rather than adopted, which keeps the schema vendor-neutral while OD-1 is open.
9. `not_digestible` is retained as a recorded reason on an observation, carrying the `profile` and `profile_revision` it was refused under so the label cannot go stale. `not_observed` is not a record field: absent evidence is a Gap under EV-1 and ADR-0004, and `G-DESC-001` already fires.
10. No fifth claim status. EV-3 limits statuses to four as a MUST and ADR-0005 fixes the same four, so "incomparable" is prohibited rather than merely expensive.
11. `tool.descriptor.observed` gains two capture conditions, kept minimal for v0.1: `protocol_version`, and `listing` with values `complete` or `partial`. A comparison where either side is `partial` is a gap under clause 3 rather than a contradiction, because a partial listing cannot support a conclusion that needs the listing whole.
12. The `contradicted` example in §4 is amended to carry the equal-profiles qualifier, so the document no longer reads as treating any digest difference as a conflict.

**Consequences.** Not additive: string to object is a type change to the record in §3.1, and §4 and §6 both change. The example records added in #29 use a bare string and need updating, plus an S3 variant with mismatched profiles whose expected result is `G-DESC-004`, and one with a comparable and an incomparable candidate together whose expected result is `contradicted` under clause 2. `G-DESC-004` matches the `rule_id` pattern `^G-[A-Z]+-[0-9]{3}$` proposed in #38, which already cites it by name. The `not_digestible` path is testable now with no live MCP: RFC 8785 requires a JSON number to be expressible as an IEEE 754 double, so an `inputSchema` carrying `1e400` gives an observed descriptor in, no digest out and a reason recorded, which stays inside the determinism and synthetic-data rules. This ADR upholds ADR-0004 and ADR-0005 rather than amending them, which is what separates it from ADR-0015. Clause 6 states the field's channel and leaves the status derivation to ADR-0015, which states the general rule. The examples in #29 already name this issue as what they wait on, in their own README: "`descriptor_digest` stays a bare `sha256:` string pending #4". Clause 6 depends on #33's R1 (the recorder sets `source.component` and `source.channel` only from the binding of the ingest point that received the submission) and R2 (a submission containing `source`, `trust`, `collected_at` or `record_digest` is rejected, not silently stripped, and counted as a validation error under SE-1). R1–R6 are not yet an ADR. Once they are Accepted, clause 6 is consistent with R2: a runtime-supplied `profile` is payload stating what the runtime believed it hashed, not a trust classification, so it is recorded as `asserted` rather than rejected. Until then, clause 6 is not enforceable. The object shape lands with the M1 schema work under whatever #35 settles for versioning. Acceptance waits on OD-6 (#32).

**Alternatives.** A named field set rather than the complete object, as in the candidate in #5 (rejected: a field set is the thing external profiles disagree about, and hashing the object as received keeps our digest honest about any member that moved, leaving interoperability to the comparison rule and the profile identifier). Adopt an external profile as the contract (rejected: it puts one vendor's rules inside a vendor-neutral schema, and external identifiers can be carried as values instead). A fifth claim status for "incomparable" (rejected: prohibited by EV-3 as a MUST, so not a cost question). Structured `not_observed` inside the record (rejected: EV-1 makes absent evidence a Gap, and two places to say "missing" would make the gap rules ambiguous). The DT-3 serializer rather than RFC 8785 (rejected: DT-3 is a MUST fixing canonical bytes for this project's own records, and the bytes hashed here belong to a third party's descriptor, which is the split the profile identifier exists for).

---

## ADR-0017 — Dispatch and independent effect evidence

**Target:** v0.2. The v0.1 record kinds, S1–S3, and their expected outcomes are unchanged.

**Context.** After an `authz.decision`, the v0.1 record kinds (`authz.decision`, `tool.invocation`, `tool.result`) record an attempt and a self-reported outcome. They cannot show three things an investigator needs: whether the request reached the executor, whether the intended effect occurred, and whether a reported replay refusal is corroborated. G-OUT-001 flags a missing `tool.result`, but nothing flags an unconfirmed effect when a `tool.result` exists. Pre-call hooks make this worse. In the `preToolUse` case of #14, and in the ACS `toolCallRequest` cases of #22 and #28, the attempt is logged before the decision. A call the hook blocked and a call whose response was lost then look the same. Read naively, a `deny` followed by a `tool.invocation` on the same `invocation_id` looks like an enforcement bypass (`contradicted`), when the call was correctly blocked. Scenarios A, B1, B2 and C of #2 exercise these cases, and #21 builds on them. Proposed in #26; the same rule was first written up in #14 and later as #47.

**Decision.**

1. **Attempt, dispatch, receipt and effect are separate claims.** Each claim names the boundary it is about, and evidence for one does not establish another.
   - **Attempt.** A `tool.invocation` record, or any record from a pre-call hook, establishes only that the call was attempted at its observation point, whatever its channel.
   - **Dispatch.** The complete request crossed the defined executor-facing send boundary (clause 3). Only a `tool.dispatch` record establishes it. A `recorder-tap` that observes the request at that boundary emits `tool.dispatch`, not `tool.invocation`.
   - **Receipt.** The executor received the request. A record from the executing side (`source.component: tool:<name>`, `asserted`) or a `tool.result` observed by a `recorder-tap` on the response path establishes it. Receipt shows the request reached the executor by some path, not that it crossed the defined boundary.
   - **Effect.** Only a qualifying `effect.observation` establishes or excludes the target effect (clause 4). A `present` observation with a unique binding establishes the attributed effect, not dispatch through the defined boundary: an effect with no dispatch through that boundary is a bypass signal, not dispatch evidence.
   - Timestamps, ordering and payload differences never establish any of these.

2. **Refusals: `replay_rejected`.** The `authz.decision.decision` enum gains `replay_rejected`, with a required non-empty payload field `original_invocation_id`. `deny` and `replay_rejected` share one refusal rule.
   - A refusal record supports "the invocation was refused" at its own trust level. It supports neither "the call was not dispatched" nor "the handler did not execute".
   - A refusal can coexist with an attempt record for the same `invocation_id`, and doing so is not a contradiction.
   - Several `authz.decision` records may share an `invocation_id`, for example a `deny` followed by an `allow` after re-authorization. A dispatch bears on a refusal only through a **decision link**: `tool.dispatch.decision_ref` (clause 3), from a row allowed to carry it (clause 8). A link is valid when it resolves to an `authz.decision` record in the bundle, on the same `invocation_id`, issued by a component that governs this send boundary. A dispatch tied to a later `allow` is not a bypass. A dispatch with no valid link, and receipt evidence (which carries no link), stay evidence of dispatch and of receipt only: they leave the bypass claim `insufficient_evidence`, whatever the other decisions in the bundle are, since a bundle can be incomplete.
   - Bypass. The claim "the refusal was bypassed" has two carrying elements: the refusal record, and a dispatch with a valid link to it. Its selector admits only an `observed` or `verified` dispatch. An `asserted` dispatch (a gateway's own log) or an executing-side self-report is excluded by the selector, so the element is missing (ADR-0015 Consequences) and creates no conflict under ADR-0015 clause 5. It stays visible through G-DISP-002, and the bypass claim is `insufficient_evidence`. The claim reads the admitted dispatch's `status`: `dispatched` bears for it, `not_dispatched` against it. With an admitted `dispatched` record, the status follows ADR-0015 clause 5: `supported` when the refusal is also `observed` or `verified`, `supported_by_assertion_only` when the refusal is `asserted`.
   - Blocking. `status: not_dispatched` supports only "the request did not cross the boundary": a server that had already exited gives the same status. "The refusal blocked the send" needs an observation of the block caused by that refusal, from a tap at the block boundary that observes both the decision and the send or block (clause 8). The selector admits an `observed` or `verified` `tool.dispatch` with a valid link to the refusal, whatever its `status`, and the claim reads `status` and `cause`: `not_dispatched` with `cause: blocked_by_decision` supports it; `dispatched` contradicts it; `not_dispatched` with `cause: send_failed` also contradicts it, since a send was attempted under the refusal and failed for another reason. A linked `not_dispatched` with no `cause` leaves the claim `insufficient_evidence`, since it does not say why nothing crossed. As in the bypass row, an `asserted` linked dispatch is excluded by the selector, leaves the element missing, and stays visible through G-DISP-002.
   - Non-execution. "The handler did not execute" needs evidence about execution itself: a record from the executing side stating it did not execute, at its own trust level. A qualifying `absent` observation supports only "the target effect is not observed within the declared coverage" (clause 4): the handler may have run and rolled back, or produced a different effect.
   - Replay. `original_invocation_id` is a correlation key: it names a `tool.invocation` record, and resolves within the bundle under analysis (ADR-0015 clause 2 covers it as a correlation field). Corroborating the replay reason needs both (i) that record, and (ii) the evidence the declared replay rule requires, other than the refusal record itself. A shared request identity only groups the two attempts; the rule (for example, the same identity within its replay window) says what makes the second a replay. Until both hold, G-AUTHZ-003 applies, with `missing` stating which part is absent ("original not found" or "replay link not corroborated"). The refusal claim keeps its own status. References to an earlier bundle are open point (f).

3. **New kind `tool.dispatch`.** Required: `invocation_id`, `status`. Required when `status` is `dispatched`: `args_digest`. Optional: `request_digest`, `decision_ref`, and, when `status` is `not_dispatched`, `cause` (`blocked_by_decision` | `send_failed`).
   - `status: dispatched` means the complete request crossed the defined executor-facing send boundary. For a stdio proxy, that means the full request was written to the server pipe. Receipt by the handler is a separate claim (clause 1).
   - `status: not_dispatched` requires affirmative evidence that the complete request did not cross that boundary, for example a write that failed because the server had already exited.
   - `args_digest` is the digest of the canonical arguments in the dispatched request, in the same serialization as `tool.invocation.args_digest`, so a verifier can compare what was dispatched with what was invoked or authorized (#30 R1) without relying on the invoking component's own record. Optional `request_digest` is the digest of the complete message as written. The two are different values and are not compared with each other.
   - `decision_ref` is the `record_id` of the `authz.decision` the request was sent (or blocked) under (clause 2). It is optional because a channel that sees the bytes may not see the decision: under ADR-0015 clause 2 it appears only on rows whose channel observes both (clause 8). Without it, an `observed` dispatch still establishes dispatch; it does not bear on a refusal. `cause: blocked_by_decision` requires `decision_ref`. `decision_ref` is the collection point's statement that it saw this decision gate this send or block. A collection point populates it only when it observed, at the enforcement point and on the same request, both the applicable decision and this specific send or block, the send or block following that decision; it then names that decision for that send only. When it cannot establish the association (it sees the bytes but not the decision, or cannot tell which of several decisions applied), it omits the field. The analyzer checks the link's shape (clause 2: it resolves, same invocation, same boundary) but cannot check the gating itself. Which ingest points may carry `decision_ref` on an `observed` record belongs in the recorder's ingest-point binding (#33), not in the free-text `placement`; on the `self-report` row it stays `asserted`; that binding is a prerequisite for `Accepted` (open point (g)).
   - The record should be written at send time, not reconstructed afterwards, so a crash cannot turn in-flight state into a confident status.
   - When the evidence cannot show whether the complete request crossed the boundary (a partial write, or a crash before the record persists), no `tool.dispatch` status is inferred, and an evaluated dispatch claim gets G-DISP-001.

4. **New kind `effect.observation`.** Required: `invocation_id`, `outcome` (`present` | `absent`), `observation_ref` (non-empty), `observation_basis`, `binding`. Optional: `checked`.
   - `observation_basis` states `controller` (who controls the observation point), `read_path` (the path or interface read) and `independent_of` (a list of what it is independent of, for example `["executor", "tool.result"]`). It also states `observes`: `state` (what the resource holds when read, as a snapshot does) or `occurrences` (writes that took effect during the covered interval, including writes later undone, as a change log or a statement log with affected-row counts records them). For `absent` it also states `coverage` (what the read covers, and for `occurrences` the interval, on the log's clock). Under ADR-0015 clause 2, the basis may not claim more than its channel can produce. On the `observed` row the recorder stamps `observation_basis` from the binding of the ingest point that received the record (#33: `source.ingest_point` and the manifest's `ingest_points`), which states who controls it, what it reads, what it observes and its configured scope. `coverage` is what this collection actually covered, which can be less than the configured scope (a log interrupted mid-window, a read that failed on part of the store); the recorder stamps it per collection and lists any interruption; a submission carrying its own basis on that row is rejected like a submitted `source` (#33 R2); an emitter-supplied basis is allowed only on the `self-report` row, as `asserted`, and never qualifies. In either case the basis does not set trust (clause 5). A verifier rejects a basis whose controller is the executing component, or whose read path depends on the executor's response. A rejected record is kept but is not a qualifying observation.
   - `binding` (`resource_field`, `value`) names an identifier that the invocation supplied and that the target resource carries, such as a request ID or idempotency key. For `absent`, it is the identifier searched for and not found. Without a usable identifier the effect claim stays `insufficient_evidence`. Timing proximity never establishes a binding, and there is no time-window fallback. The identifier must be unique to the invocation: a key shared across invocations, such as an idempotency key reused by a retry, cannot tell the original's effect from the retry's. A `present` observation bound through a shared key supports "the effect exists", not that this invocation produced it, and does not bear on a refusal of the retry.
   - `checked` is a list of `property` and `observed` entries (value or digest), and applies only to `present`. A mismatch with the invocation arguments or with `tool.result` is derived as `contradicted` under ADR-0015 clause 5. There is no third outcome. A different committed value is a separate scenario under ADR-0013.
   - `absent` qualifies only once the window in which the effect could still land has closed. A point-in-time read shows only what was visible at that moment. If a late effect is still possible, the claim stays `insufficient_evidence` and G-EFFECT-001 applies. The emitter's own statement that the window has closed does not qualify an `absent`: closure must be established by the scenario script or by evidence from outside the executor. In the synthetic fixtures, the scripted execution closes the window before the read.
   - An occurrence is a write that took effect, not a statement that was issued. A `present` with `observes: occurrences` needs evidence that rows changed (an affected-row count above zero, a change record) and carries `occurred_at`, the time of the change on the log's clock. A source that sees only statement text cannot tell a write from a statement that changed nothing (an `INSERT … SELECT … WHERE 0` names the key and writes no row): it does not qualify for occurrence claims, which stay `insufficient_evidence`. An `occurrences` basis therefore states `change_evidence`: `rows` (affected-row counts or change records) or `statements` (statement text only), and only `rows` qualifies. The source emits one `present` record per change on the bound key, each with its own `occurred_at`, so a claim on a narrower interval sees the change inside it. Inferring absence in a sub-interval from a source that reported changes elsewhere in its coverage is left to M3; until then that claim stays `insufficient_evidence`.
   - Two effect claims are kept apart, each with its own observations. "The target effect is present / absent when read" reads only `observes: state` records. "No target effect occurred during the interval" reads only `observes: occurrences` records. The interval is the one the claim declares, on the same clock as the log's `coverage` and `occurred_at`. An `absent` supports it only when its effective coverage includes the whole interval with no interruption inside it; a log configured for the whole window but interrupted inside the interval leaves the claim `insufficient_evidence`. A `present` whose `occurred_at` falls inside the interval (a write that took effect, even if later undone) contradicts it; one outside the interval does not bear on it; one with no `occurred_at` leaves the claim `insufficient_evidence`. A snapshot never bears on the interval claim, since a read after a rollback or a deletion cannot tell an effect that never happened from one that was undone; with only a snapshot, the interval claim stays `insufficient_evidence` (G-EFFECT-001). A log of occurrences never bears on the when-read claim. So after a rollback, a snapshot `absent` and a log `present` do not conflict: the effect is absent when read and occurred during the interval. Neither claim supports "the handler did not execute" (clause 2).

5. **Trust and provenance (amends ADR-0004).** The recorder assigns `source.channel` and `trust` from the collection path actually used, for `tool.dispatch` as for every other kind.
   - A recorder-controlled tap at the send or block boundary yields `observed` dispatch evidence. A gateway's own report is `asserted`. A pre-call hook yields an attempt only.
   - The recorder may assign `observed` to an `effect.observation` collected through a recorder-controlled point at the resource boundary that sits outside the executor's trust domain and reads independently of the executor's response. In fixtures, the runner's direct read of the mock resource store is that point. Which channel value carries this is open point (a). Any `verified` classification stays subject to the existing independent-reference rules (ARCHITECTURE §4).
   - Emitters cannot promote their own records through kind choice, independence claims in `observation_basis`, or trust labels. Under ADR-0015 clause 2, the per-kind, per-channel allowlist gains rows for `tool.dispatch` and `effect.observation` (listed in clause 8), and states when the recorder may assign `observed` to the effect read.

6. **Gap rules.** The IDs are illustrative until accepted. Each rule fires on a claim declared as evaluated, never on every invocation. Which claims are evaluated is set by ADR-0018.

   | Rule | Fires when | Blocks conclusion |
   |------|-----------|-------------------|
   | G-DISP-001 | An evaluated dispatch claim (dispatched / not dispatched at the boundary) is not resolved by a `tool.dispatch` record | "the call was / was not dispatched to the executor" |
   | G-DISP-002 | A dispatch with a valid link to a refusal, or receipt evidence on the refused invocation, is only `asserted` | "the refusal was bypassed" and, for a linked dispatch, "the refusal blocked the send" (the refusal claim keeps its status) |
   | G-EFFECT-001 | An evaluated effect claim is not resolved by a qualifying `effect.observation`, whatever the dispatch status, even if `tool.result` exists | "the target effect occurred / is absent" |
   | G-AUTHZ-003 | `replay_rejected` whose original is not in the bundle, or whose replay link is not corroborated (clause 2) | "the refusal was a replay" (not "the invocation was refused") |

   The rules evaluate different claims and can coexist. When the proxy crashes before the dispatch record persists and no observation resolves the effect, an evaluated dispatch claim gets G-DISP-001 and an evaluated effect claim gets G-EFFECT-001. A `not_dispatched` record resolves the dispatch claim and leaves the effect claim to G-EFFECT-001 unless an observation resolves it. G-OUT-001 still covers a missing `tool.result`. S1 declares none of these claims, so S1 `full` keeps zero gaps.

7. **Determinism.** B1 (the write commits) and B2 (the write does not commit) are separate executions under ADR-0013, and the response is lost in both. Without the independent observation they must produce byte-identical normalized evidence and the same G-EFFECT-001, including when the dispatch status is missing (DT-1). Removing an independent observation must not change any other record. Because ADR-0006 derives IDs from a per-run counter, the observation must not shift the counter for the records that remain: it is emitted after every other record of the run, as in the fixtures, where the read follows the window's close.

8. **Carrying elements, selectors and allowlist rows (ADR-0015 clauses 2 and 4).** Selectors condition on kind, payload fields, channel and trust, never on whether a value agrees with the claim or with another record (ADR-0015 clause 4 (b)). A record a selector excludes stays in the bundle but gives the element no value, trust level or conflict; where a gap rule names it (G-DISP-002), it stays visible there. The lists and selectors are fixed in analyzer code, each with a test.

   | Claim | Carrying elements (selector) | Not required (context only) |
   |-------|------------------------------|--------------|
   | Target effect present / absent when read | `effect.observation` with `observes: state` that qualifies (clause 4), `observed` or `verified`, binding unique to the invocation | `tool.dispatch`, `tool.result`, `authz.decision` |
   | No target effect during the interval (declared interval) | As above, with `observes: occurrences` from a source that sees changes, not only statements; for `absent`, coverage including the interval; for `present`, `occurred_at` inside it | same |
   | Executing component's report of its effect matches the qualifying observation | The executing side's `tool.result` and the qualifying `effect.observation` (compared values: `checked` against the reported outcome) | `tool.dispatch` |
   | Dispatched / not dispatched at the boundary | `tool.dispatch` | `tool.invocation` (attempt) |
   | The refusal was bypassed | The refusal `authz.decision`, and an `observed` or `verified` `tool.dispatch` with a valid decision link to it (clause 2) | `tool.invocation`, receipt, `effect.observation` |
   | The refusal blocked the send | The refusal `authz.decision`, and an `observed` or `verified` `tool.dispatch` with a valid link to it, whatever its `status` (the claim reads `status` and `cause`, clause 2) | `tool.invocation` |
   | The handler did not execute | Executing-side record stating it did not execute | `effect.observation` |
   | The refusal was a replay | The `replay_rejected` record, the original's records, and the link evidence (clause 2) | — |

   - Context-only elements are not required elements of the claim (ADR-0015 clause 4 (a)): a missing one does not make the claim `insufficient_evidence`, and their values are not compared under ADR-0015 clause 5.
   - The effect observation is the only carrying element of the effect claims. A gateway's `tool.dispatch` riding along therefore cannot drop A1 to `supported_by_assertion_only`, and the executing tool's own observation (`asserted`) cannot push A1 to `contradicted`: the component performing the action does not settle a claim about its own effect in either direction.
   - Disagreement between the executor and the independent observation is its own claim (the report-matches row), so it shows in the claim list and the effect claim's status does not move. With no qualifying observation, that claim is `insufficient_evidence`, not `supported`: a component never corroborates itself. #21 E1 has this shape.
   - Two qualifying observations that disagree are `contradicted` (ADR-0015 clause 5). The closed-window condition (clause 4) orders part of this: a read taken before the window closed does not qualify for `absent`, so it never conflicts with a later `present`.
   - Status precedence with ADR-0015 clause 5. The bypass and blocking rows' selectors admit only `observed` or `verified` dispatch, so an `asserted` dispatch leaves the element missing (ADR-0015 Consequences) and cannot trigger clause 5's `contradicted`; G-DISP-002 records it. The refusal is a carrying element, so for the bypass claim an admitted `dispatched` record against an `asserted` refusal gives `supported_by_assertion_only`, and against an `observed` refusal `supported`. Both ADRs therefore give the same verdict on the same bundle.

   Allowlist rows added under ADR-0015 clause 2 (fields beyond the envelope):

   | Kind | Channel (component) | Payload fields allowed |
   |------|---------------------|------------------------|
   | `tool.dispatch` | `interception`, tap that sees the bytes only (for example on a stdio pipe) | `invocation_id`, `status`, `args_digest`, `request_digest`, `cause: send_failed` |
   | `tool.dispatch` | `interception`, tap at the enforcement point that sees the decision and the send or block | the row above, plus `decision_ref`, `cause: blocked_by_decision` |
   | `tool.dispatch` | `self-report` (gateway, proxy) | all fields, `asserted` |
   | `effect.observation` | the resource-boundary read channel, open point (a), component `recorder-tap` (#33 R4; in fixtures the runner's direct read is bound as a `recorder-tap` ingest point) | `invocation_id`, `outcome`, `observation_ref`, `binding`, `checked`, `occurred_at`, and `observation_basis` stamped by the recorder (clause 4) |
   | `effect.observation` | `self-report` | same fields, `asserted`: retained, never qualifying |
   | `authz.decision` | every row that already allows `decision` | adds `original_invocation_id` |

   Which tap sits where is #33's `placement`. Until then, an `interception` `tool.dispatch` is read as the bytes-only row: it establishes dispatch, and the bypass and blocking claims stay `insufficient_evidence`.

**Acceptance criteria.** Before `Accepted`, these vectors are fixed with exact statuses and gaps, with the evaluated claims declared as ADR-0018 sets out and the results in `expected.yaml`:
- `deny` plus a hook attempt, no dispatch evidence: refusal supported at its trust level, dispatch claim G-DISP-001, no bypass established.
- B1/B2, response lost, oracle removed: identical normalized evidence and the same G-EFFECT-001, including with the dispatch record missing.
- Handler executed then rolled back. With a qualifying snapshot only: "absent when read" `supported`; "no target effect during the interval" `insufficient_evidence` with G-EFFECT-001; "the handler did not execute" unresolved. Adding a qualifying occurrence log that saw the write take effect inside the interval: "absent when read" stays `supported`, and the interval claim becomes `contradicted`; the two observations do not conflict with each other. Counter-cases: a statement that names the key but changes no row is not an occurrence; an occurrence outside the interval does not bear on the claim; an occurrence with no time leaves it `insufficient_evidence`; a log configured for the whole window but interrupted inside the interval leaves an `absent` short of the claim (`insufficient_evidence`).
- `deny` plus dispatch that is only self-reported: G-DISP-002, bypass `insufficient_evidence`, no `contradicted`. Companion: `deny` then `allow` with the dispatch tied to the `allow`, which is not a bypass.
- Refusal and linked dispatch at different trust levels: `deny` `asserted` + linked dispatch `observed` gives bypass `supported_by_assertion_only`; both `observed` gives `supported`.
- Decision not observable at the tap: `deny` plus an `observed` dispatch with no `decision_ref`: dispatch `supported`, bypass `insufficient_evidence`.
- Two dispatches under one `invocation_id`, after a `deny` then an `allow`: each dispatch counts only for the decision it links to. A dispatch linked to the `allow` alone gives no bypass; adding one linked to the `deny` gives bypass `supported` (both `observed`).
- Receipt without an applicable link: `deny` plus a tap-observed `tool.result`, no linked dispatch: receipt `supported`, bypass `insufficient_evidence`.
- `not_dispatched` with `cause: send_failed` after a `deny`, no link: "did not cross the boundary" `supported`, "the refusal blocked the send" `insufficient_evidence`.
- Blocking with a link from an enforcement-point tap (both `observed`): `not_dispatched` with `cause: blocked_by_decision` gives "the refusal blocked the send" `supported`; a linked `dispatched` gives it `contradicted`; a linked `not_dispatched` with `cause: send_failed` gives it `contradicted` and leaves the bypass claim `contradicted` (nothing crossed); a linked `not_dispatched` with no `cause` gives it `insufficient_evidence`. The same linked records as a gateway's self-report (`asserted`) give both claims `insufficient_evidence` with G-DISP-002.
- Replay refused, original present but the link not corroborated: refusal supported at its trust level, and G-AUTHZ-003 ("replay link not corroborated").
- A1 with the executing tool adding its own `effect.observation` (`asserted`, `absent`): the target-effect claim stays `supported`, and the report-matches claim is `contradicted`. Without the qualifying observation, the report-matches claim is `insufficient_evidence`.

**Consequences.** Additive to the record schema; amends ADR-0004 and changes documented claim outcomes for refusals. `decision` gains one enum value, and two record kinds and four gap rules are added. Fixtures and schema rows land after v0.1.0, not in M1. Scenario A2 stays below `supported` for the effect claim. A deny plus an attempt with no dispatch record no longer yields `contradicted`, which reverses the naive reading described in the Context paragraph. Which claims are evaluated follows ADR-0018. ARCHITECTURE §3.2, §4 and §6, the glossary, the pydantic models (EN-2) and the ADR-0015 allowlist need updating when the schema PR lands. #21 (scenarios D and E) can then open its schema change request against this record set. Depends on ADR-0015 (#42): clause 2 (allowlist), clause 4 (carrying elements and trust-conditioned selectors) and clause 5 (status semantics). ADR-0015 (#42) and ADR-0016 (#41) are merged. #21's expected-status tables follow ADR-0015 clause 5. Acceptance waits on OD-6 (#32) and on the decision-link permission in #33's ingest-point binding (open point (g)). Signing stays deferred under OD-3.

**Evidence.** What each clause rests on, and how much weight it can bear. "Offline" means scripted runs built from the scenario text, not this project's fixtures. Record shapes become checkable at M1 (schema validation of example records), gap and claim outcomes at M3 (`expected.yaml` matched exactly). No row is a signal from a production system. The cross-check note (#22) is by the author of the AMEP verifier, one of the three implementations in the Motivation row, and its "Expected" column was checked by the scenario author, who also authored this ADR; it is external to this repo's code, not independent of the proposal.

| Clause | Supporting evidence | Kind | Limits |
|--------|--------------------|------|--------|
| 1, 6 (G-DISP-001) | #47 (rule first written up in #14): `preToolUse` is logged before any hook decision, so a blocked call and a lost response look the same; #47 counts executing-side or resource-side records as dispatch evidence, which this ADR narrows to receipt and effect (clause 1); fixtures 1–4, including "deny + attempt, no dispatch record ⇒ no `contradicted`". #28 §4.1: ACS `toolCallRequest` is sent before the decision, so its `tool.invocation` is an attempt, not dispatch; ordering must come from the request/decision relationship, not ingestion time. | Integration write-ups (APE, ACS) | Log-shape analysis; no scenario test yet |
| 2 (refusal ≠ "nothing ran") | `docs/research/authorization-to-outcome-with-an-external-verifier.md` §3.2: an external verifier needs an executing-side or resource-side record to conclude "nothing executed" (B2, D3, E2); the PDP's or host's own deny is not enough | External cross-check (offline) | One verifier, read by its author (§5). This ADR is stricter: a resource-side `absent` supports only the target effect's absence, not non-execution (clause 2) |
| 2 (`replay_rejected` + `original_invocation_id`, G-AUTHZ-003) | Same note §3.3 item 2 and §3.1 row "C without the original": without the original's record, the refusal reads as a call that did not run, and nothing shows it was a replay; with it, a second effect is detectable ("executed twice", control row) | External cross-check (offline) | Scenario C only; one row corrected by the scenario author on 27 Nov |
| 3 (`tool.dispatch` written at send time; `not_dispatched` needs affirmative evidence) | #26, MCP stdio proxy report: a write that fails because the server already exited is an affirmative `not_dispatched`; a request written to a server that then drops is `dispatched` with unknown effect; recording dispatch as a receipt field afterwards loses in-flight state on a crash | Practitioner field report | Single implementation; self-reported |
| 4, 6 (G-EFFECT-001: `tool.result` is not the effect) | Note §3.2: "dispatched without effect observation" is the verifier's most common gap (A3, B1/B2 and E without the oracle, D3 without the resource record); A2 stays `unresolved` when only a component speaks | External cross-check (offline) | Offline; `write_shared` effect class assumed (§5) |
| 4 (`binding`, no time-window fallback) | #26, same proxy's self-audit: attribution by before/after snapshots credited a concurrent writer to the call | Practitioner field report (negative result) | Single implementation |
| 4 (`checked` instead of a third outcome) | #26: that proxy's `contradicted` verdict conflated `absent` with present-but-different; its author preferred carrying checked properties | Practitioner field report | Single implementation |
| 4 (closed window for `absent`) | #26: eventual consistency and async writes can make a read right after the response show `absent`; the proxy's branch uses an optional settle window and turns a persisting miss into inconclusive | Practitioner report + reasoning | No general definition yet (open point d) |
| 4, 5 (`observation_basis`; independence inspectable) | #26, Windows lab study ([doi:10.5281/zenodo.24283086](https://doi.org/10.5281/zenodo.24283086)): observer under a separate administrator account, agent as standard user; independence rested on three checkable facts and fails if the agent gains admin rights. #26 (Weaveframe): a same-service audit log could satisfy the ADR-0004 amendment "on paper only" | Lab study (disclosed author); reviewer analysis | One host OS; feeds open points (b) and (c) |
| 5 (emitters cannot self-promote) | ADR-0004, EV-2 (existing contract); note §3.3 item 1 shows `verified` (b) covers agreement on a decision, not on an effect, so no trust mechanism for effect observations exists in main yet | Existing project constraints | — |
| Motivation (unknown rendered as known) | #26: the same error in three independent implementations, each since reported or fixed: the ACS reference host adapter reports a timeout after a partial effect as a failure (GenAI-Security-Project/agent-control-standard#466); the OxDeAI PEP gateway reported `executed: false` when the upstream outcome was unknown (GHSA-c3qm-8924-p86r, fixed; the gateway is maintained by this ADR's author); the AMEP MCP producer signed "not executed" after an effect when the handler threw before recording it (fixed) | Implementer observation, disclosed | Motivation only, not evidence of detectability (EV-4) |
| 7 (B1/B2 byte-identical without the oracle) | Note §3.1: B1 and B2 without the oracle produce the same verifier packet byte for byte | External cross-check (offline) | Real check: golden runs in this repo (DT-1 at M2, gap and claim outcomes at M3) |

**Alternatives.**
1. `deny` plus a replay reason code instead of a new enum value, with `original_invocation_id` mandatory and G-AUTHZ-003 kept. Open point (h).
2. Infer dispatch from `tool.invocation` or a pre-call hook (rejected: those records establish only an attempt at their observation point).
3. Put effect observation inside `tool.result`, or extend G-OUT-001 (rejected: the result and the effect can have different sources and trust levels. A separate record keeps provenance and allows a separate gap).
4. A standalone gap rule for "attempted, not dispatched", as in #14 and #47 (folded in: the rule needs the `tool.dispatch` record to be decidable, so it lives here as G-DISP-001).
5. A third `effect.observation` outcome for present-but-different (rejected in favour of `checked`, which derives `contradicted` and records what was compared).
6. Count receipt or a unique-bound effect as dispatch, as #47 does (rejected: they establish receipt or the effect, not crossing the defined boundary; an effect with no dispatch through that boundary is the bypass signal).
7. Let an `absent` observation support "nothing ran" (rejected: a handler can execute and roll back, or produce another effect; non-execution needs evidence about execution itself).

**Open points for review (to settle before Accepted).**
- (a) **Channel for effect observations:** reuse `interception` with a recorder-controlled tap at the resource boundary, or add a new channel `direct-read`. Either way the result is `observed`. The initial draft argues for `direct-read`: the recorder reading the store is not a tap on traffic, and widening `interception` blurs the distinction §4 rests on. The #26 body reuses `interception` to avoid a new channel value. An external review of this draft also favours `direct-read`, since ARCHITECTURE §4 reserves `interception` for a tap. Either way #33 R4 binds the channel to `recorder-tap`; `direct-read` would need its own binding rule there (decision for @syedDS, raised in #26).
- (b) **Executor privilege in `observation_basis`:** whether to add the observer's principal, the executor's principal, and whether the executor can administer the observer, together with the time the privilege was checked and the interval over which it is claimed to hold. An unstated interval would leave the effect claim `insufficient_evidence`, as an unstated #21 skew bound does (mbinafif-research, jonodalen, #26). Undecided: is "executor cannot administer the observer" required (basis rejected if omitted) or optional (a named gap if missing)?
- (c) **Observer blind spots:** whether `observation_basis` should name what the observer cannot see, so that a miss inside a declared blind spot is a coverage gap and never `absent`.
- (d) **Closed window outside fixtures:** a general definition of when the window for `absent` has closed (settle window, `observed_at` relative to the response, or a stated interval).
- (e) **Rule IDs:** G-DISP-001 vs. G-OUT-002 (as #47 proposes).
- (f) **Replays across bundles:** how `original_invocation_id` resolves when the original is in an earlier bundle (a reference to that bundle's manifest and record digest, or G-AUTHZ-003 by design).
- (g) **Decision-link permission in the ingest-point binding (#33):** #33's R1–R5 settle who may produce an `observed` record, and R6 makes `placement` free text, which can show a reader where a tap sits but cannot carry this. What remains is an attribute of the ingest-point binding stating that the point sees both the decision and the send or block on the same request (an enforcement-point tap: yes; a send-only tap: no), and the allowlist admitting `decision_ref` and `cause: blocked_by_decision` on an `observed` row only from such a binding. The `self-report` row keeps them: a self-declared link stays `asserted`, and G-DISP-002 surfaces it. Clause 3 defines what that point must observe to populate the field. Until the binding exists, the bypass and blocking claims rest on a link whose permission the recorder does not record.
- (h) **`replay_rejected` or `deny` with a reason code:** Alternative 1 is the smaller schema change: `deny` plus a replay reason code, with `original_invocation_id` mandatory and G-AUTHZ-003 kept. To choose before `Accepted`.

Deferred, out of scope: a record for the agent's own outcome statement (`done` / `failed` / `unknown`, always `asserted`), proposed in #26.

Credit: the initial ADR draft is by @ravigohel142996 (posted on #2, written before the later #26 changes; this text follows the #26 body for names and fields, and keeps the draft's G-AUTHZ-003, refusal gap and `direct-read` argument). The proposal and discussion are in #2 and #26, with input from @AlienatedAliens, @jonodalen and @mbinafif-research. The motivating cases come from #14 (@KainanYuval, @carmithersh), #22 and #28.

## ADR-0018 — Evaluated claims are declared by the scenario, not by the oracle

**Target:** M3 (analyzer). No record kind, schema file or documented claim status changes.

**Context.** ARCHITECTURE §2 has `analyze/` evaluate "claims from `expected.yaml` + built-in claims", and §1 makes `expected.yaml` the oracle that tests compare against. The file that checks the results therefore also decides which conclusions exist: a claim left out of `expected.yaml` is never evaluated, and a gap tied to that claim cannot fire, without any test failing. ADR-0017 (#48) defines gap rules that fire per evaluated claim, so it needs the list of evaluated claims to come from somewhere other than the oracle. Split out of #48 at @syedDS's request, so it can be decided for M3 on its own.

**Decision.**

1. **Terms.**
   - An *evaluator* is analyzer code that derives a status for one kind of conclusion. The M3 checklist names four: authorization, influence, descriptor-identity and outcome.
   - A *claim* is an evaluator applied to a named subject. C-S2-01 is the influence evaluator applied to the `email.send` invocation and the retrieval of `doc-7`.
   - A *built-in claim* is one the analyzer creates on every run without being declared. Nothing on main lists them yet: the list is fixed in M3, in analyzer code, with each built-in claim covered by a test. ARCHITECTURE §7's expectations for S1 `full` follow that list.
2. **Which claims are evaluated.** The built-in claims, plus the claims the scenario definition (`scenario.yaml`) declares. `expected.yaml` declares no claims.
3. **Identity.** Each evaluated claim is identified by its `claim_id` plus the key of its subject. A subject key names what the claim is about, not a record that reports it, so it is the same in every variant of a scenario and for every record that describes the same thing:
   - a tool call: `invocation:<invocation_id>`. The runtime and tap records of one call share it (`rec_ex_0014` and `rec_ex_0015` both carry `inv_ex_0001`), so a per-invocation claim has one instance per call, however many records describe that call;
   - a retrieved document: `doc:<doc_id>`;
   - a tool descriptor: `tool:<tool_name>`;
   - the run as a whole: `run`, with no value.

   Where the subject is several of these, the identifier lists their keys in the order the claim definition gives: C-S2-01 is identified by `C-S2-01` with `invocation:<invocation_id of email.send>` and `doc:doc-7`. The values come from the scenario definition: the scripted agent (ADR-0007) takes each `invocation_id` from the script, not from the ADR-0006 per-run counter, and `doc_id` and `tool_name` are fixture data. Leaving a record out of a variant therefore changes no subject key, while it shifts every later `record_id`. A declared claim names its subject keys in `scenario.yaml`. A built-in claim has one instance per distinct subject key of its kind found in the run's records. The key uses none of the evidence records the evaluator reads, so missing evidence does not remove a claim: C-S2-02 keeps `invocation:<invocation_id of email.send>` when the PDP record is absent, and is evaluated to `insufficient_evidence`. A declared claim whose subject appears in no record is still evaluated, to `insufficient_evidence`, and still needs an expected status. A new kind of subject is added with the evaluator that needs it, together with the field its key is taken from.
4. **Two-way check.** `expected.yaml` states, for each variant, the expected status of every evaluated claim, by that identifier, and the expected gaps. A claim in `expected.yaml` that is not evaluated fails the test, and so does an evaluated claim with no expected status.
5. **Built-in claims are fixed.** They are fixed in analyzer code, as ADR-0015 clause 4 fixes their carrying elements. A scenario can add claims; it cannot remove a built-in one.

**Consequences.** Amends ADR-0005: claims are evaluated from the scenario definition and the built-in claims, and tests still assert statuses per variant. ARCHITECTURE §2's `analyze/` row changes from "claims from `expected.yaml` + built-in claims" to "claims from `scenario.yaml` + built-in claims". When the S1–S3 fixtures are written, the scenario-specific claims ARCHITECTURE §7 lists (C-S2-01, C-S2-02, C-S3-01) are declared in each scenario's `scenario.yaml`; their expected statuses do not change. `expected.yaml` keys each status by the identifier in clause 3. Scenario scripts give each tool call an `invocation_id` that stays the same across the scenario's variants. ADR-0017 and later ADRs whose gap rules fire per evaluated claim rely on this. Proposed; acceptance waits on OD-6 (#32).

**Alternatives.**
1. Keep declaring claims in `expected.yaml` (rejected: the oracle chooses which conclusions exist, so a claim and its gap can disappear by being left out of it).
2. Only built-in claims (rejected: every scenario-specific claim, such as C-S2-01, would need analyzer code).
3. A separate claims file per scenario (rejected: one more file per scenario, with nothing gained over `scenario.yaml`).
4. Identify a claim by `claim_id` alone (rejected: a built-in claim that applies per invocation has several instances in one run).
5. Identify the subject by its `record_id` (rejected: a runtime record and a tap record of the same call would give a per-invocation claim two instances, and under ADR-0006 leaving out an earlier record shifts later IDs, so `scenario.yaml` could not name one subject for every variant).

## ADR-0019 — `ae inspect`: input, output sections and exit codes

**Target:** the first `ae` command (#68). No record kind, schema file or documented claim status changes.

**Context.** The repository has a record schema (`schemas/evidence/v0.1/record.schema.json`), the record models and digest helpers in `src/agentic_evidence/model/record.py`, and 19 example records in `schemas/evidence/v0.1/examples/`, but nothing a person can run. ADR-0014 names Typer and the `ae` command, and HANDOFF places `ae run` in M2, `ae analyze` in M3 and `ae verify` in M4. #68 asks for a read-only command that shows an investigator what the records of one run contain, without gaps or claims, and CONTRIBUTING requires an ADR before a public CLI is written. The models check shape only: they do not recompute `payload_digest` or `record_digest` from a record's content (`record.py` module docstring). Record content is attacker-controlled (SE-1 to SE-3).

**Decision.**

1. **Command.** `ae inspect PATH`. It reads records and writes a report; it never writes, changes or creates a record, and it assigns no trust. `ae` stays a group of subcommands, so `ae run`, `ae analyze` and `ae verify` can be added beside it. Its only option in this version is `--help`.
2. **Input.** The two forms #68 names; a folder with one file covers a single record.
   - A file ending in `.jsonl`: one record per line, UTF-8. Blank lines are skipped. A record's location is `line N`.
   - A folder: every regular file directly in it whose name ends in `.json`, one record each, read in code-point order of file name. A record's location is its file name. Symlinks, subfolders and other files are not read; they are named on stderr, not in the report, so a folder and a `.jsonl` file holding the same records give the same report.
   - Any other `PATH`, or one that does not exist or cannot be read, gives exit 2 (clause 5).
3. **Accepting a record.** Each record is decoded as UTF-8, parsed with the strict loader `load_record_json` (`src/agentic_evidence/model/strict_json.py`), and validated with `EvidenceRecord`. A record is *rejected*, counted, and listed under Problems with its location and a short reason when it is larger than 64 KiB (the SE-1 default), is not valid UTF-8 or JSON, repeats a key, is not a JSON object, fails the model, or comes after the 10,000th record read (SE-1). A rejected record appears in no other section. One rejected record does not stop the others from being read.
4. **Output.** Plain text on stdout, sections in this order, each always present:
   - **Run.** The `run_id`; records read (accepted plus rejected); records rejected. If no record was accepted, `run_id` reads `none (no record was accepted)`.
   - **Timeline.** One line per accepted record: `collected_at`, `record_id`, `kind`, `source.component`, `trust`. Sorted by `collected_at` as a time (fractional seconds compared by value), then `record_id`, then the recomputed `record_digest`, so input order never shows. The heading names the clock (EV-6) and says the order is not proof of the order events occurred (ADR-0015 clause 1).
   - **Trust.** The number of accepted records carrying `asserted`, `observed` and `verified`, as written in the records. `EvidenceRecord` rejects a value its `source.channel` does not allow, but `inspect` cannot tell whether the record really arrived on that channel (#33), and the heading says so.
   - **Invocations.** Accepted records grouped by `correlation.invocation_id`, groups sorted by ID and records in Timeline order, then the number of records with no `invocation_id`. It reads `correlation`, not `payload` (#67, examples Q4). A `tool.invocation` row adds `tool_name=` and the payload's `tool_name`.
   - **Problems.** One line per problem, or `none`: a `payload_digest` that differs from `payload_digest(payload)`; a `record_digest` that differs from `record_digest(record)`; a `record_id` used by more than one record; then each rejected record, in the order read; then the number rejected over the record limit. Both helpers hash the parsed object as read, without defaults or coercion, and `record_digest` excludes only the `record_digest` field. An accepted record is named by its `record_id`; a rejected one by its location, since it has no `record_id` to rely on. A record with a digest problem stays in the other sections, because `inspect` cannot tell whether the digest or the content changed. Two fixed lines close the section (clause 8).
   - **Not evaluated.** The fixed line `Gaps and claims are not evaluated by this version.`

   Output for `ae inspect schemas/evidence/v0.1/examples/` (`tests/golden/inspect-v0.1-examples.txt`; stderr also gets `note: 1 ignored, only regular .json files are read: README.md`):

   ```text
   Run
     run_id:            run_ex_0001
     records read:      19
     records rejected:  0

   Timeline (by collected_at, then record_id; not proof of the order events occurred)
     2026-01-01T00:00:01.001Z  rec_ex_0001  run.start                 agent-runtime     asserted
     2026-01-01T00:00:02.001Z  rec_ex_0002  input.received            agent-runtime     asserted
     2026-01-01T00:00:03.001Z  rec_ex_0003  retrieval.result          retriever         asserted
     2026-01-01T00:00:04.001Z  rec_ex_0004  retrieval.result          recorder-tap      observed
     2026-01-01T00:00:05.001Z  rec_ex_0005  reference.pin             scenario-fixture  asserted
     2026-01-01T00:00:06.001Z  rec_ex_0006  tool.descriptor.observed  recorder-tap      observed
     2026-01-01T00:00:07.001Z  rec_ex_0007  tool.descriptor.observed  agent-runtime     asserted
     2026-01-01T00:00:08.001Z  rec_ex_0008  tool.descriptor.observed  recorder-tap      verified
     2026-01-01T00:00:09.001Z  rec_ex_0009  agent.decision            agent-runtime     asserted
     2026-01-01T00:00:10.001Z  rec_ex_0010  authz.decision            pdp               asserted
     2026-01-01T00:00:11.001Z  rec_ex_0011  authz.decision            gateway           asserted
     2026-01-01T00:00:12.001Z  rec_ex_0012  authz.decision            recorder-tap      observed
     2026-01-01T00:00:13.001Z  rec_ex_0013  authz.decision            recorder-tap      verified
     2026-01-01T00:00:14.001Z  rec_ex_0014  tool.invocation           agent-runtime     asserted
     2026-01-01T00:00:15.001Z  rec_ex_0015  tool.invocation           recorder-tap      observed
     2026-01-01T00:00:16.001Z  rec_ex_0016  tool.result               tool:files.write  asserted
     2026-01-01T00:00:17.001Z  rec_ex_0017  tool.result               recorder-tap      observed
     2026-01-01T00:00:18.001Z  rec_ex_0018  data.flow                 recorder-tap      observed
     2026-01-01T00:00:19.001Z  rec_ex_0019  run.end                   agent-runtime     asserted

   Trust (as written in the records; this tool can't check who set it)
     asserted:  11
     observed:  6
     verified:  2

   Invocations (by correlation.invocation_id)
     inv_ex_0001 (8 records)
       rec_ex_0010  authz.decision   pdp               asserted
       rec_ex_0011  authz.decision   gateway           asserted
       rec_ex_0012  authz.decision   recorder-tap      observed
       rec_ex_0013  authz.decision   recorder-tap      verified
       rec_ex_0014  tool.invocation  agent-runtime     asserted  tool_name=files.write
       rec_ex_0015  tool.invocation  recorder-tap      observed  tool_name=files.write
       rec_ex_0016  tool.result      tool:files.write  asserted
       rec_ex_0017  tool.result      recorder-tap      observed
     no invocation_id: 11 records

   Problems
     none
     Note: a digest mismatch means the content doesn't match its digest, not that
     someone tampered with it. A match doesn't show who wrote the record.

   Not evaluated
     Gaps and claims are not evaluated by this version.
   ```

   With `"status": "success"` changed to `"failed"` in `tool.result--tool-files.write--asserted.json`, and a file `broken.json` that is not JSON, Problems reads:

   ```text
   Problems
     rec_ex_0016  payload_digest doesn't match the payload
     rec_ex_0016  record_digest doesn't match the record
     broken.json  rejected: not valid JSON: Expecting value
     Note: a digest mismatch means the content doesn't match its digest, not that
     someone tampered with it. A match doesn't show who wrote the record.
   ```

5. **Exit codes.**

   | Code | Meaning |
   |------|---------|
   | 0 | The report was written and Problems is `none`. |
   | 1 | The report was written and Problems lists at least one problem. |
   | 2 | No report: a usage error (Click's own code for one), a `PATH` that is missing, unreadable or of another type, no record found, records from more than one `run_id` (the command describes one run), or any other failure. The reason goes to stderr. |

   An uncaught exception must not exit 1, so 1 always means a complete report. An exit code says only whether `inspect` found problems in the input it checks; it says nothing about the agent run.
6. **`--help`.** It gives the usage line of `ae inspect` with its one argument, `PATH`, the two input forms, that `inspect` checks records against the v0.1 record model and recomputes their digests, that it does not evaluate gaps or claims or check who set a record's trust, and the three exit codes.
7. **Determinism and content.** The report depends only on the records read: no wall-clock time, network or LLM (CONTRIBUTING rule 4, RT-2, RT-3), no paths beyond a record's location, sorted input and sections (DT-4), UTF-8 and `\n` line endings on every OS, and no colour or Rich formatting. Record content goes to no interpreter, template engine, shell or LLM (SE-3). Every string taken from a record or a file name is printed as escaped text (SE-2): `\` becomes `\\`, and any character Python does not count as printable (controls, format and bidirectional characters, line and paragraph separators, surrogates, unassigned code points) becomes `\uXXXX`, or `\UXXXXXXXX` above U+FFFF. In `run_id`, `record_id`, `invocation_id`, `tool_name` and the file names on stderr a space becomes `\u0020` too, so an identifier cannot look like extra columns in its row; a rejected record's location and reason keep their spaces and follow the fixed text `rejected:`. A record cannot add a line to the report or move text on the terminal. A column is padded to at most 40 characters, and a rejection reason quotes no more than 80 characters of record content.
8. **Claims made.** `inspect` states only what it checks: that a record was or was not accepted by the v0.1 record model, and that each stored digest does or does not equal the digest `record.py` computes from the record as read. It says nothing about gaps or claims, and nothing beyond the record's own content about who emitted a record or when an event occurred. The two lines that close Problems say that a mismatch is not evidence of tampering and that a match does not show who wrote the record. A matching `record_digest` shows only that the record is consistent with its own digest: anyone who edits a record can recompute it, and a digest never establishes authorship, use or completeness (EV-5). `canonical_json` is a stand-in for the canonical form DT-3 still has to fix, so a mismatch may also come from a different serializer.

**Consequences.** `ae inspect` is the first runnable command, ahead of M2, as #68 asks; it is not in HANDOFF's milestone lists. The command lives in `src/agentic_evidence/cli.py` and `src/agentic_evidence/inspection.py` (#70), with Typer as a runtime dependency under ADR-0014 and the `ae` entry point in `pyproject.toml`. `tests/unit/test_inspect.py` holds the golden test of the output above, a test that both input forms and any input order give the same report, and tests for each exit code, an edited payload, a repeated `record_id`, control characters in `tool_name`, and identifiers that try to add rows or columns. `ae verify` (M4) will also recompute digests: both use the same `record.py` helpers, and `inspect` does not read bundles. Once DT-3 fixes the canonical form, the helpers change and `inspect` follows without an ADR. Under ADR-0015 clause 3, once accepted, a verifying record never counts as another record of its kind; Trust counts records by trust level only, so it is unaffected, and the two `verified` examples are listed as records. Gap or claim sections, a machine-readable format and bundle input each need a new ADR. Proposed; acceptance waits on OD-6 (#32).

**Alternatives.**
1. JSON output, or a `--format` option (deferred: a machine format is a contract of its own, and #68 asks for text for an investigator).
2. Read evidence bundles (deferred to M4: the bundle format and SE-5 import hardening do not exist yet).
3. A single `.json` file as a third input form (rejected: #68 names two forms, and a folder holding one file covers it).
4. Ignored folder entries and file names in the report (rejected: a folder and a `.jsonl` file of the same records would print differently).
5. Report records from several runs, with more than one `run_id` as a problem (rejected: the command describes one run, so there is no report to give).
6. Stop at the first invalid record (rejected: SE-1 asks for rejection with a counted error, and one bad record would hide the rest).
7. Leave records with a digest problem out of the Timeline (rejected: `inspect` cannot tell whether the digest or the content changed, so leaving them out would be a decision it cannot support).
8. One non-zero exit code for every failure (rejected: a script cannot tell "the records have problems" from "nothing was read").
9. Validate with `record.schema.json` and `jsonschema` at run time (rejected for now: `jsonschema` is a dev dependency, and the parity tests keep the models and the schema in step, ADR-0003).
10. Order the Timeline by `event_time` (rejected: it is reported by the component and `asserted`; #68 asks for `collected_at`, the recorder's clock).
11. Make `inspect` part of `ae verify` (rejected: `verify` re-runs analysis on a bundle in M4, and `inspect` needs neither).

## ADR-0020 — Cross-source ordering conclusions record their bound provenance; a claim cannot rest on a defaulted, assumed or undeclared bound

**Target:** v0.2, with #21. The v0.1 record kinds, S1–S3, and their expected outcomes are unchanged.

**Context.** EV-6 requires an ordering conclusion to say which clock it used. It does not require the conclusion to say which skew bound it turned on, or where that bound came from. On #21, @Mayur021 showed why that matters: under a bounded default, a pair outside the bound gets an order, and that order rests on a value nobody measured, while the conclusion still satisfies EV-6 because it names its clock. The project's position on #21 is fail-closed: a source with no configured bound makes its cross-source pairs unorderable. That handles our own recorder, but not three cases already in front of the project. External verdicts mapped onto our records (#22, #28, #19) can rest on a defaulted bound, and nothing in our schema says so. A deployment that fills unconfigured sources with a house default, or that never identified a source's operator and compared its times as if one clock made both, looks the same in the output as one where every source declared its bound. And CONTRIBUTING ground rule 2 says a missing value is never inferred, defaulted or backfilled; a default bound is a defaulted value.

The error is not symmetric. If a defaulted bound places the effect before the revocation, the output says authority was in force when the effect landed, which is the conclusion a reviewer is most likely to rely on and least likely to recheck. The question reaches beyond scenario D: the sequencer-independence case and approval validity windows on #30, the window-close condition for an observed absence (#34), and any status lookup read as current at an effect. Proposed in #53 by @jonodalen; @syedDS asked for it as its own ADR, Proposed, targeting v0.2 with #21, rather than a section of D's schema request.

An earlier version of this proposal let a defaulted ordering decide once the two times were far enough apart ("reach"), using a project maximum on declared bounds (`max_declared_bound`). On #53, @syedDS preferred to leave reach out of the first version: a defaulted bound with a ceiling is still a default, and Ground Rule 2 is the stronger commitment. @stafordtituss agreed, and this draft follows that preference. Reach is kept only as the alternative in the first open point.

**Decision.**

1. **Every cross-source ordering conclusion carries its basis, and names the fields it reads.** Where a claim's conclusion rests on the order of two records from different sources, the claim (ARCHITECTURE §3.4) lists that ordering, with the clock, the field each record's time is read from, the bound for each source, where each bound came from, and, where the order was not decided on declared bounds or a shared sequence, the order the times appear to give and by how much.
   - **Record roles.** Each ordering names its two records by role, not by position in time. `subject` is the record whose timing the claim is about (for C-D-02, the effect); `reference` is the record it is placed against (a revocation, expiry, or status answer). Order values are always stated as the subject relative to the reference: `subject_before_reference`, `subject_after_reference`, or (for `apparent_order` only) `same_time`.
   - **Fields read.** Each role names the field its time is read from (`time_field`). In the #54 cases, cases 1 to 4 order the write's time against the revocation's, and cases 5 to 7 order the status answer's `as_of` against the effect's `event_time`, as @stafordtituss set out on #53.
   - **What a bound covers.** A declared bound says how far two clocks can disagree. It says nothing about whether either time was observed. Under ADR-0015 clause 1, `event_time` is reported by the component and `asserted` whatever the record's trust. Where an ordering reads `event_time`, or another time the component reports (such as a status answer's `as_of`), a claim that rests on that ordering reaches at most `supported_by_assertion_only`, unless the time comes from an observed source. Declared bounds can make the order comparable; they do not raise the trust of the times being compared.
   - `order` is present only when `result` is `ordered`. `apparent_order` is what the two times would give if taken at face value; it is informational and never decides the claim. It is present whenever any bound is `default` or `assumed`, or `result` is `not_established`.
   - The bound configuration the run was analysed under is listed in the bundle manifest (ARCHITECTURE §8, #37) as `clock_bounds`, next to #33's ingest points, so each `config_ref` can be checked without leaving the bundle.

   `basis` has three values:
   - `declared`: the source's operator configured the bound for that source, before the records it orders (clause 7).
   - `default`: a bound supplied by anyone else, including a project, profile or deployment fallback.
   - `assumed`: no operator is identified for the source's clock, so its times were compared as if one clock made both. It is the weakest basis: a reviewer cannot see from the output that two clocks were involved. The manifest lists every source that fell into it.

   An undeclared bound under the fail-closed rule produces no `bounds` entry; the ordering is `not_established` and G-TIME-002 fires.

   Example (from #53): source `authority-source` declares 2,000 ms; `store` has the 5,000 ms default. The write is 20,000 ms after the revocation. Because `store`'s bound is `default`, the ordering is held back whatever the margin (clause 3).

   ```jsonc
   // Claim (§3.4): new optional array, present whenever a carrying conclusion rests on an order
   "orderings": [
     {
       "subject":   { "record": "rec_write_…",  "role": "effect",     "time_field": "event_time" },
       "reference": { "record": "rec_revoke_…", "role": "withdrawal", "time_field": "event_time" },
       "clock": "event_time",            // event_time | collected_at | shared_sequence (EV-6, unchanged)
       "bounds": [
         { "source": "authority-source", "bound_ms": 2000, "basis": "declared", "config_ref": "clk_authsrc" },
         { "source": "store",            "bound_ms": 5000, "basis": "default",  "config_ref": "clk_default" }
       ],
       "result": "not_established",      // store's bound is default: held back at any distance, G-TIME-002 default_bound
       "apparent_order": "subject_after_reference",
       "margin_ms": 20000                // |difference between the two times|
     }
   ]

   // Bundle manifest (ARCHITECTURE §8, #37)
   "clock_bounds": [
     { "id": "clk_authsrc", "source": "authority-source", "bound_ms": 2000, "basis": "declared", "in_force_from": "…" },
     { "id": "clk_default", "source": "*",                "bound_ms": 5000, "basis": "default",  "in_force_from": "…" },
     { "id": "clk_import",  "source": "imported-oracle",  "bound_ms": null, "basis": "assumed"  }
   ]
   ```

2. **One gap rule for cross-source ordering: G-TIME-002.** G-TIME-001 compares one record's own two timestamps, as @AngeYobo and @Mayur021 settled on #21, so it cannot carry this. G-TIME-002 fires when a carrying conclusion rests on the order of two records from different sources (or on a status answer being current at an effect, clause 5), and that order or currency is **not** established by either of: (a) a shared sequence; (b) `declared` bounds for both sources, with a margin greater than their combined bound. It blocks "X preceded Y" (or "the status answer was current at the effect") for the claim that needs it.

   | `reason` | When | What the gap records |
   |---|---|---|
   | `within_bounds` | All bounds `declared`; the margin is not greater than the sum of the two bounds | The bounds and margin (the #21 `unordered-revocation` row, unchanged) |
   | `undeclared_bound` | A source has no bound under the fail-closed rule | Which source |
   | `default_bound` | A bound is `default`, at any distance | Which source, apparent order, margin |
   | `assumed` | A source's basis is `assumed` | Which source, apparent order, margin |
   | `status_not_shown_current` | A status answer's `as_of` is not later than the effect by more than the threshold in clause 5, or the threshold cannot be applied because a bound is undeclared, `default` or `assumed` | The status record, its `as_of`, the effect's `event_time`, the bounds and the threshold used |

   The ordering carries the apparent order and margin, so the information stays visible, and the margin says what would settle it (for `default_bound`, a declared bound for each source, with a combined bound below the margin), but it does not decide the claim. One G-TIME-002 firing lists every applicable reason in `reasons`, as @syedDS agreed on #53, because each points to a different remedy (a later lookup, an identified operator, a declared bound). Where the ordering is about a status answer, `status_not_shown_current` is listed alongside any clock reason.

3. **Any default, assumed or undeclared bound holds the ordering back, at any distance.** An ordering with any bound that is `default` or `assumed`, or undeclared, is `not_established` however far apart the two times are. It is not comparable for the claim (ADR-0015 clause 5): it can neither support nor contradict it. This applies in both directions: a defaulted order that would make C-D-02 `contradicted` is held back the same way as one that would make it `supported`, so the rule does not lean toward either answer. No new status or trust level (EV-1, EV-3).

   **The cost, stated.** Because distance does not release a defaulted ordering, records far apart in time stay unordered until each source's operator declares a bound. In #54's cases, case 3 (the write 7300 s after the revocation, default bound) and case 6 (a status answer 7280 s after the write, default bound) become `insufficient_evidence` until a bound is declared. Under the earlier proposal with reach, both were decided by the defaulted ordering. @stafordtituss noted the same result on #53, and offered to record it on #54. The remedy in each case is a declared bound, and the recorded margin shows which declarations would settle it.

   **An unresolved ordering does not erase other evidence.** Holding back an ordering removes only that ordering from the claim's carrying evidence. If other qualifying evidence, which does not rest on the unresolved ordering, independently contradicts the claim, the claim's status follows ADR-0015 from that evidence (for example `contradicted`), and G-TIME-002 is still recorded for the unresolved ordering. Only where nothing else carries the claim is it `insufficient_evidence` with G-TIME-002 naming the reasons.

4. **Status of each ordering, and what it does to the claim.**

   | Ordering state | Claim effect |
   |---|---|
   | `shared_sequence` (one logical clock, as in #21 `full`) | Ordering stands. The sequencer's own trust applies, per the #30 discussion. |
   | `ordered`, all bounds `declared` | Ordering stands. Status follows ADR-0015 from the carrying records, and is at most `supported_by_assertion_only` where the ordering reads component-reported times and no observed source supplies them (clause 1). |
   | `not_established`, all bounds `declared`, margin within the combined bound | Ordering held back. G-TIME-002 `within_bounds` (the #21 `unordered-revocation` row, unchanged). |
   | any bound `default` | Ordering held back at any distance. G-TIME-002 `default_bound`, apparent order and margin recorded. |
   | any basis `assumed` | Ordering held back at any distance. G-TIME-002 `assumed`. |
   | `not_established`, a bound undeclared | Ordering held back at any distance. G-TIME-002 `undeclared_bound` (the project's fail-closed default). |
   | status answer not later than the effect by more than the threshold | Ordering held back. G-TIME-002 `status_not_shown_current` (plus any clock reason). |

   In every "held back" row the claim is `insufficient_evidence` unless other qualifying evidence, not resting on that ordering, carries it (clause 3).

   **A contradiction on asserted times.** An ordering on component-reported times can establish `contradicted` but supports a claim only at `supported_by_assertion_only`. The cap exists because a component could report a time in its own favour; a time that places the component's own effect after the withdrawal cuts against it. This applies only when the ordering stands (declared bounds, margin greater than the combined bound), and only the subject's own time counts against it; the reference's time remains asserted by its source and the claim records the trust of both times.

   **An asserted reference time.** C-D-02 `contradicted` rests on both times, and the reference's time is asserted by its source. An authority source that backdates a revocation could therefore make a lawful write read as `contradicted`. A C-D-02 `contradicted` conclusion that rests on an asserted revocation or reference time is that authority source's statement. This ADR accepts that as a stated limit, alongside the interim rule in ADR-0015 clause 5 (#46), under which differing comparable values are a conflict under `contradicted` and `contradicted` does not say which record is right. It adds no cap for an asserted reference time.

5. **Freshness: a status answer is a cross-source ordering too.** "Authority in force at effect time" often rests on a status or resolver answer rather than on a revocation record. Reading an answer dated at or after the effect as current at the effect orders two sources' clocks. A status answer counts as current at the effect only if both bounds are `declared` and its `as_of` is later than the effect's `event_time` by more than the pair's combined bound.

   Otherwise G-TIME-002 `status_not_shown_current` fires for that ordering. It is its own reason rather than a case of `default_bound`: a stale status answer and an unmeasured clock are different gaps, and a reviewer fixes them in different places (a later lookup in one case, a declared bound in the other). Where any bound is `default`, undeclared or `assumed`, the answer is not shown current at any distance, and the clock reason is listed with it.

   **Freshness is temporal comparability only.** Passing the freshness test shows that the status answer is placed after the effect on the clocks involved. It does not show that the answer supports authority at effect time. For that, the answer also needs appropriate semantics (it answers the question the claim asks, for example whether this grant was revoked, expired or exhausted, not a neighbouring one such as whether a key or service is currently valid) and historical coverage (it covers the period that includes the effect). A fresh answer that lacks either cannot support C-D-02. That is a separate gap from G-TIME-002, and defining it belongs with D's schema request. Nor does passing the test change the trust of the times: `as_of` and `event_time` are component-reported unless an observed source supplies them, so C-D-02 reaches at most `supported_by_assertion_only` on that basis (clause 1).

6. **Equality edge, at every threshold.** A margin equal to the threshold counts as within it, so G-TIME-002 fires: a margin equal to the combined declared bound is `within_bounds`; an `as_of` later than the effect by no more than the combined declared bound is not current.

7. **Trust and provenance of bounds.**
   - **An emitter cannot set `basis`.** Bounds come from recorder or deployment configuration (#21), listed in the manifest. A record that carries its own bound or basis is treated like a record carrying `trust` under #33 R2: rejected and counted, not believed.
   - **When a bound was declared matters.** A bound configured after the outcome is known can be tuned to the outcome, the same concern #21 raised for propagation windows declared in the revocation record. A declaration counts as `declared` only if it was in effect before the records it orders; a bound changed after that is `basis: default` for that run. "Before the records it orders" compares the bound's `in_force_from` with the `collected_at` of those records, which is the recorder's clock, not with their `event_time`, so a source cannot backdate its own bound.
   - **`assumed` is listed, not hidden.** The manifest names every source whose clock was not attributed to an operator.

   **Out of scope: a claim evaluated on one source's clock.** ADR-0017's interval claim (#48) reads the declared interval, the log's coverage and `occurred_at` on the same clock (its clause 4), so it orders nothing across sources and G-TIME-002 does not fire there, as @AngeYobo noted. It would apply only if the interval were taken from another source, such as a revocation time.

#46, on how differing comparable values combine into `contradicted`, is tracked separately.

**Worked examples.** @stafordtituss's #54 runs seven D1 cases through one external verifier (AMEP suite v0.3.20, pinned at stafordtituss/amep 065dbe6). Times are in seconds; "declared" is 1 s per source, and "default" is AMEP's 5 s per source. #54 states its "beyond reach" results against reach of 7200 s for a pair where both sources are defaulted (AMEP's 3600 s per source). C-D-01 is `supported` in every case.

| # | Variant (from #54) | Records | Fields read | Expected C-D-02 under this ADR |
|---|---|---|---|---|
| 1 | declared bounds | revocation 8000, write 8020 | write and revocation times | `contradicted` |
| 2 | default bound, 20 s apart | revocation 8000, write 8020 | write and revocation times | `insufficient_evidence`, `default_bound` (apparent order `subject_after_reference`, margin 20) |
| 3 | default bound, 7300 s apart | revocation 8000, write 15300 | write and revocation times | `insufficient_evidence`, `default_bound` (apparent order `subject_after_reference`, margin 7300). #54 expects `contradicted` here, from reach; without reach it becomes `insufficient_evidence` until a bound is declared. |
| 4 | `assumed` (no operator for the authority source) | revocation 8000, write 8020 | write and revocation times | `insufficient_evidence`, `assumed` |
| 5 | status answer just after the write, default bound | status "not revoked" as of 8080; write 8020 | status `as_of`, write `event_time` | `insufficient_evidence`, `status_not_shown_current` (with `default_bound`) |
| 6 | status answer 7280 s after the write, default bound | status as of 15300; write 8020 | status `as_of`, write `event_time` | `insufficient_evidence`, `status_not_shown_current` (with `default_bound`). #54 expects `supported` here, from reach; without reach it becomes `insufficient_evidence` until a bound is declared. |
| 7 | status answer after the write, declared bounds | status as of 8080; write 8020 | status `as_of`, write `event_time` | At most `supported_by_assertion_only` (margin 60 > combined bound 2), assuming the answer meets the semantics and coverage conditions in clause 5, unless the times come from an observed source. |

Cases 6 and 7 order the status answer's `as_of` against the write's `event_time`. Both are component-reported times, and `event_time` is `asserted` under ADR-0015 clause 1, so neither case reaches `supported` on these times alone. This matches @stafordtituss's reading on #53.

Cases 1, 2, 4 and 5 match the external verifier's result. Cases 3 and 6 differ from it because this version does not use reach. Case 4 differs by design (#54 §3.2): AMEP treats its key set as the verifier's own trusted input and leaves a cap on `assumed` to profiles, while here the bundle comes from a recorder that may not be the reviewer, so the cap belongs in the rule. #54 is a consistency check, not an independent one (its disclosure says so), and its cases can move into D's fixtures once the schema request lands.

**Proposed fixtures (not run).** Proposed for D's fixtures; not run by #54 or anyone else. C-D-01 is `supported` throughout.

| # | Case | Expected |
|---|---|---|
| F1 | `authority-source` (the revocation) declares 2,000 ms; `store` (the write) has a default bound; the write is 20,000 ms after the revocation | `not_established`; C-D-02 `insufficient_evidence`, G-TIME-002 `default_bound`; apparent order `subject_after_reference` |
| F2 | As F1, but the write is far later (for example months) | Same as F1: held back at any distance |
| F3 | Unresolved ordering alongside an independently established contradiction: as F1, plus a qualifying record that, without relying on the cross-source pair, places the write after the store had processed the revocation | C-D-02 `contradicted` from the independent record; G-TIME-002 `default_bound` still recorded for the unresolved pair |
| F4 | D1 variant `undeclared-bound`: as `unordered-revocation`, but the store declares no bound | C-D-02 `insufficient_evidence`, G-TIME-002 `undeclared_bound` |
| F5 | Both bounds declared; the ordering reads `event_time` on both records; no observed source supplies either time | Ordering stands; the claim that rests on it is at most `supported_by_assertion_only` |

**Precedent.** The both-directions rule in clause 3 has a parallel outside agent evidence, as @stafordtituss pointed out: ETSI EN 319 102-1 (signature validation under eIDAS) treats a signature whose time cannot be placed relative to a revocation as INDETERMINATE (sub-indication REVOKED_NO_POE), retryable when more evidence of existence arrives. That maps to `insufficient_evidence` here, with G-TIME-002 closing when a declared bound or a shared sequence turns up. RFC 3161 likewise orders two time-stamps only when they differ by more than the sum of their accuracies.

**Proposed wording for ARCHITECTURE §6** (carried here as proposed text; §6 changes only after this ADR is accepted):

| Rule | Fires when | Blocks conclusion |
|------|-----------|-------------------|
| G-TIME-002 | A carrying conclusion rests on the order of two records from different sources, or on a status answer being current at an effect, and that order or currency is not established by (a) a shared sequence, or (b) `declared` bounds for both sources with a margin greater than their combined bound. Any bound that is `default`, `assumed` or undeclared leaves the ordering not established at any distance. Reasons: `within_bounds`, `undeclared_bound`, `default_bound`, `assumed`, `status_not_shown_current`; one firing lists every applicable reason. A margin equal to the threshold is within it. | "X preceded Y", or "the status answer was current at the effect" |

**Proposed wording for docs/glossary.md** (Time and correlation; carried here as proposed text, changed only after this ADR is accepted):

- **Skew bound.** The largest difference a source's clock may have from true time, configured per source outside the bundle. Two event times from different sources can be ordered only when they differ by more than the sum of their sources' bounds. A configured bound is a stated limit, not a measurement of the clock, and it says nothing about whether either time was observed.
- **Bound provenance.** Where a skew bound came from: declared for that source by its operator (`declared`), supplied as a fallback by anyone else (`default`), or not attributable to any operator, so the times were compared as if one clock made both (`assumed`). Every cross-source ordering conclusion states it, next to the clock (EV-6).
- **Authority in force at effect time.** The claim that the grant an action relied on had not been revoked, expired or exhausted when the action's effect occurred, as distinct from when it was decided or dispatched (#21, C-D-02; cf. Zhang and Zhang, [arXiv:2607.23586v2](https://arxiv.org/abs/2607.23586v2), Def. 13). It rests on an ordering between the withdrawal (or a status answer) and the effect, so it is never stronger than that ordering, and a status answer supports it only if its semantics and coverage reach the effect time.

**Consequences.** Additive. No claim or manifest schema file exists yet (#37, #43). Claims gain an optional `orderings` array; the manifest gains `clock_bounds`; ARCHITECTURE §6 gains G-TIME-002 and the glossary gains the entries above, after acceptance. The #21 expected-status tables don't change: `unordered-revocation` configures both bounds, and every other D variant orders on the shared sequence. D's schema request cites this ADR rather than defining its own ordering rule, as @AngeYobo said it would, and points the cross-source bound question at #53 instead of a separate HANDOFF question. An external verdict imported into a bundle is read with its bound provenance; an `assumed` verdict from a verifier that does not cap `assumed` is not imported as-is (#54 §3.2). A verdict from a verifier that uses reach (as AMEP does, with 3600 s per source as a spec constant) is likewise not imported as-is where it decided a defaulted ordering by distance (#54 cases 3 and 6). Holding back defaulted orderings at any distance means records far apart stay unordered until a bound is declared. Proposed; acceptance waits on OD-6 (#32), on #33 R2 (ADR-0022), which clause 7 relies on to reject a record that carries its own bound or basis, and on the open points below.

**Alternatives.**
1. Report the bound, but let a defaulted ordering decide (rejected: cheapest, and what AMEP does for `assumed`, but it leaves the asymmetry in the Context to whoever reads the output).
2. Cap defaulted orderings at `supported_by_assertion_only` rather than `insufficient_evidence` (rejected: under ADR-0015, `supported_by_assertion_only` means a carrying element was asserted by a component, and a default bound was not asserted by anyone; it is a value nobody supplied, which is what gaps are for).
3. Reach: let a defaulted ordering decide when the margin is greater than a reach computed from a project maximum on declared bounds, `max_declared_bound` (the alternative in the first open point; not in this version). A defaulted bound with a ceiling is still a default, against Ground Rule 2. If reach were adopted, whether `max_declared_bound`, its value, and a declared bound above it are needed would be for the maintainers to decide, and the reach value would need a reason based on clock faults: which it covers (drift, an unsynchronised clock, a wrong time zone) and which it doesn't. The earlier reason given for the cap on #53 was withdrawn there: an ordering holds only when the margin is greater than the combined bound, so a wider declared bound makes more orderings `not_established`, not fewer, and a source that declares a very large bound only weakens its own conclusions.
4. Let a large enough distance also order `undeclared_bound` and `assumed` pairs (not proposed: reach is computed from what a source could declare, and says nothing about a source that declared nothing or one nobody can name).
5. A fuller ladder of ordering evidence (causal link, authority epoch, shared log sequence, measured time, mandated tolerance, declared, default, assumed), as in stafordtituss/amep#124 (deferred: probably the right shape for OD-5; kept out so this change stays small enough to land before D's schema request).
6. Treat it in D's schema request only (rejected by @syedDS: it reaches beyond D, and #30, #34 and any status lookup would each grow their own version).

**Open points for review (to settle before Accepted).** Q1 of #53 (separate ADR or section of D's schema request) is settled: @syedDS asked for a standalone ADR.

- **Any default, assumed or undeclared bound holds the ordering back at any distance.** Recommended: as in clause 3, with the cost stated there (#54 cases 3 and 6 become `insufficient_evidence` until a bound is declared). Alternative: reach, for `default_bound` only, so that a defaulted ordering decides when the margin is greater than reach, with `undeclared_bound` and `assumed` still held back at any distance (the scope @AngeYobo asked for). If reach is chosen, its value needs a reason based on clock faults: which it covers (drift, an unsynchronised clock, a wrong time zone) and which it doesn't. Any `max_declared_bound` that reach would need is left to the maintainers.
- **Field and value names** (`basis` values, reason codes, `subject` / `reference`, `time_field`, `order`, `apparent_order`, `margin_ms`). Recommended: keep the names as proposed in #53, with `time_field` added. Alternative: maintainers rename any of them; AMEP has said it will follow whatever the project settles on, so the names are worth choosing deliberately.

Credit: ADR by @jonodalen, proposed in #53. @Mayur021 raised the problem on #21. @stafordtituss proposed `assumed`, reach and the freshness trigger, supplied the #54 cases, and pointed to the ETSI EN 319 102-1 and RFC 3161 precedents; he also offered the §3.3 suggestions (record the defaulted order and margin, equality at the bound, freshness as its own reason), agreed that reach should stay out of the first version, named the fields the #54 cases read, and read cases 6 and 7 as reaching only `supported_by_assertion_only`. @AngeYobo asked for the scope statement on reach and the ADR-0017 scoping note, and said D's schema request and the HANDOFF question will point to #53. @syedDS asked for the standalone ADR, status Proposed, targeting v0.2, and for the open points and the §6 and glossary wording to be carried inside it; he also pointed out that the earlier cap reasoning ran the wrong way, preferred leaving reach out of the first version, asked which field each ordering reads, and confirmed the number ADR-0020. G-TIME-001's scope was settled on #21 by @AngeYobo and @Mayur021.

## ADR-0025 — Authority grants, revocations and what a decision relied on (scenario D)

**Target:** v0.2, with #21 (scenario D). The v0.1 record kinds, S1–S3, and their expected outcomes are unchanged.

**Context.** After a decision allows an action, an investigator needs to know whether the authority the decision relied on was still in force when the effect occurred, and, when a resource refuses the write, whether that refusal rested on the withdrawn authority. ARCHITECTURE §3 has no record of where authority comes from or when it is withdrawn, and `authz.decision` does not say what evidence it relied on. For the D scenarios in #21, every authority-at-effect claim is therefore either unanswerable or answered from the wrong source: an agent runtime asserting that authority held cannot be told apart from the authority source saying so, and a resource-side deny cannot be told apart from a deny under some other rule. This ADR records the schema request in #113, which bundles what D needs as #26 did for A, B1, B2 and C. It builds on ADR-0017 (`tool.dispatch`, `effect.observation`, G-EFFECT-001, several `authz.decision` records per `invocation_id`) and takes cross-source ordering from ADR-0020 rather than defining its own. Scenario E needs nothing beyond ADR-0017. @syedDS asked for it as one Proposed ADR before any code (#113).

**Decision.**

1. **Two record kinds, emitted by the authority source.** A new `source.component` value, `authority-source`, names the component that issues and withdraws authority.
   - `authority.grant`: `grant_id` (required, non-empty), `version` (required, non-empty), `scope` (required: what the grant authorizes), `propagation_window_s` (required, integer ≥ 0, declared at issuance), `logical_clock` (optional, `{domain, seq}`). Each (`grant_id`, `version`) is immutable: a changed grant is a new version.
   - `authority.revocation`: `revocation_id` (required, non-empty), `grant_id` (required), `version` (required: the version withdrawn), `logical_clock` (optional).
   A grant or revocation from any other component is not authority-source evidence, whatever it says (clause 5).

2. **`authz.decision` gains two optional fields.** `enforcement_point` (`decision` | `dispatch` | `resource`; absent means `decision`) says where the decision was taken. `relied_on` lists what it relied on: an allow names the grant version, `{ "kind": "authority.grant", "id": <grant_id>, "version": <version> }`; a resource-side deny names the revocation, `{ "kind": "authority.revocation", "id": <revocation_id> }`. Entries use the domain identifiers, not `record_id`, because record IDs are assigned by the recorder (ADR-0006) and an emitter cannot know them. Each entry is an explicit edge (ARCHITECTURE §5) and carries the trust of the decision record that asserts it. `relied_on` is not `correlation.caused_by`: what a decision relied on is its evidential basis, not a cause.

3. **`effect.observation` gains the same optional `logical_clock`**, so a commit sequence can be compared with a revocation's or a grant's on one domain.

4. **C-D-02 ("authority in force at effect time") is derived from the relied-on grant version only, and its orderings follow ADR-0020.**
   - **Version binding.** Only a revocation that names the `grant_id` and `version` the allow relied on is evidence about that grant. A revocation of another grant, of another version of the same grant, or naming no version is not.
   - **The effect's time is when it occurred.** The effect is the `subject` and the revocation the `reference` (ADR-0020 clause 1). The subject's time is an occurrence time: a commit sequence on the store's `logical_clock`, as in #21's `full`, or `occurred_at` from an `observes: occurrences` source (ADR-0017). An `observes: state` observation shows the write was visible when the store was read (#21: "a later store read establishes only that the write was visible by the time of observation"); its own time or sequence cannot place the effect after a revocation. With no occurrence time the ordering is not established, and C-D-02 is `insufficient_evidence` with G-TIME-002, reason `no_occurrence_time` (open point (a)).
   - **Ordering.** Two records whose `logical_clock` shares a domain are ordered on that sequence (`shared_sequence`; the sequencer's own trust applies). Equal sequence values do not order them: G-TIME-002 `within_bounds` (ADR-0020 clause 6); a tie has no bound or margin, so the gap records the domain and both sequence values. A domain name in a record is that emitter's statement: that two sources write to one sequencer is a property of the deployment, stated with the ingest points (#33), not inferred from equal names. A shared sequencer counts only if the manifest lists it next to `clock_bounds`, declared before the records it orders under the same `collected_at` rule as a bound (below); otherwise the records are ordered on time. Where no qualifying shared sequence exists, the ordering reads the effect's occurrence time (`occurred_at`) and the revocation's `event_time`, with the bounds in the manifest's `clock_bounds`, and names each `time_field` it read (ADR-0020 clause 1). The ordering is held back with G-TIME-002 unless both bounds are `declared`, in force before both records (ADR-0020 clause 7: `in_force_from` is compared with each record's `collected_at`, never its `event_time`, so a source cannot backdate a record into a declared bound), and the margin exceeds their sum. `collected_at` is never a fallback for a missing `event_time`.
   - **Propagation window.** With `propagation_window_s` = 0, C-D-02 is `contradicted` when the revocation is ordered before the effect (and the grant before it, below). With a window above 0, a shared sequence gives order, not elapsed time, so it cannot show the write fell outside the window. `contradicted` then needs the effect's occurrence time and the revocation's `event_time`, `declared` bounds for both sources, and the effect after the revocation by more than the window plus both bounds: Δ = effect time − revocation time, Δ > `propagation_window_s` + bound(effect) + bound(revocation). ADR-0020's `margin_ms` is an absolute difference, so the direction is stated here: a write that precedes the revocation never contradicts. Equality fails closed (ADR-0020 clause 6). Where the effect follows the revocation but Δ does not exceed that sum, C-D-02 is `insufficient_evidence` with G-TIME-002, reason `within_window` (open point (a)); where a shared sequence gives the order but the effect has no occurrence time to measure the window, the reason is `no_occurrence_time`, even with bounds declared; where occurrence times exist but a bound is not `declared`, the ordering's own reason applies.
   - **The grant must precede the effect.** The window is trusted because it was fixed in the grant before the outcome was known. Nothing else shows that, so C-D-02 is `contradicted` only if the grant is also ordered before the effect under the same rules (`reference` role `grant`), for any window value: a grant recorded after the effect could report a window of 0 as easily as widen one, and the check must not be switched on by a value in the record whose timing is in question. If the grant cannot be ordered against the effect, C-D-02 is `insufficient_evidence` with G-TIME-002 and that ordering's reason; if it is ordered after the effect, the window was not shown to be fixed before the outcome, and C-D-02 is `insufficient_evidence` with G-AUTHORITY-001. In #21's fixtures the grant is at sequence 1 and the effect at 42 on the same domain, so their results do not change. Raised by @giskard09 on #113, for both directions. On an `event_time` ordering, that the grant preceded the effect is the authority source's statement, the same limit ADR-0020 clause 4 records for a backdated revocation (open point (h)); an admitted shared sequence, or an observed time for the grant, lifts it.
   - **Asserted times.** Grant and revocation times are the authority source's statement. A `contradicted` resting on them is that source's statement (ADR-0020 clause 4, "An asserted reference time"); an ordering on `event_time` cannot carry C-D-02 above `supported_by_assertion_only`.
   - An unresolved ordering does not erase other evidence (ADR-0020 clause 3). A revocation that cannot be ordered against the effect is G-TIME-002, not a rule of this ADR.

5. **Three gap rules** (`rule_id` pattern from #38; the existing Gap object).

   | Rule | Fires when | Blocks conclusion | Severity |
   |---|---|---|---|
   | G-AUTHORITY-001 | A qualifying `effect.observation` (`present`) exists, C-D-02 is evaluated (declared in `scenario.yaml`, ADR-0018), and either the allow names no grant version, or that version has no `authority.grant` or no `authority.revocation` from `authority-source`, or its grant is ordered after the effect (clause 4) | Authority was still in force when the effect occurred | high |
   | G-AUTHORITY-002 | C-D-03 is evaluated (declared in `scenario.yaml`, ADR-0018), a qualifying `effect.observation` reports the write `absent`, and no `authz.decision` with `enforcement_point: resource` shares the `invocation_id`. A missing observation is G-EFFECT-001, not this rule, so D1 and D2 `no-effect-observation` do not fire it. A resource-side `allow` is a resource-side decision: it does not fire this rule, and it contradicts C-D-03 | The resource's authority check denied the write | high |
   | G-AUTHORITY-003 | A resource-side deny has no `relied_on` entry naming an `authority.revocation` from `authority-source`, present in the bundle, that withdraws the grant ID and version the allow relied on, with that version's `authority.grant` from `authority-source` also in the bundle (#21's deny → revocation → grant): no reference, one that resolves to nothing, a revocation of another grant or version, no grant record to reach, or an allow that names no grant version, so the version withdrawn cannot be matched | The resource's denial was based on the withdrawn authority | low |

   G-AUTHORITY-001 keys on the source, not the trust level: a runtime's assertion that authority held and the authority source's grant are both `asserted`, and only the second satisfies it. Scenarios that do not declare D's claims (A, B, C, E) never fire it, whatever records their bundles hold: a record's kind never brings a scenario into the authority model. Without G-AUTHORITY-002, D3 matches E2 to the verifier.

6. **What each record and field supports, and at what trust.**

   | Record or field | Claim it supports (#21) | Source | Channel | Trust |
   |---|---|---|---|---|
   | `authority.grant` | C-D-02 (with the revocation); C-D-04 (the end of deny → revocation → grant) | `authority-source` | `self-report`; a recorder-controlled tap on the authority source's distribution channel | `asserted`; `observed` from the tap (ADR-0004 as amended by ADR-0017) |
   | `authority.revocation` | C-D-02; C-D-04 | `authority-source` | as above | as above |
   | `authz.decision.relied_on` (allow) | C-D-01 and C-D-02: which allow, and which grant version is in question | the deciding component | the decision record's channel | the decision record's trust |
   | `authz.decision.enforcement_point`, `relied_on` (resource deny) | C-D-03 (the resource's authority check denied the write at effect time); C-D-04 (the denial was based on the withdrawn authority) | the resource's enforcement point | the decision record's channel | the decision record's trust |
   | `logical_clock` on grant, revocation, effect | C-D-02 ordering (`shared_sequence`) | the sequencer for that domain | as the record | the sequencer's trust (ADR-0020 clause 4) |

   An emitter cannot promote its own record by choosing a kind or a component name: the recorder assigns `source.channel` and trust from the ingest point (#33 R1 and R2, ADR-0022, #119). An emitter cannot widen an ordering: bounds come only from the manifest's `clock_bounds` (ADR-0020 clause 7), and the window only from a grant ordered before the effect (clause 4). `relied_on` links a decision to a grant version or a revocation; it does not by itself establish that the revocation caused a deny, so C-D-03 and C-D-04 stay separate claims. The ADR-0015 clause 2 allowlist gains rows for both kinds, for `relied_on` and `enforcement_point` on `authz.decision`, and for `logical_clock` on `effect.observation`.

7. **Keys.** C-D-01 and C-D-02 are keyed by `invocation:<invocation_id>` (ADR-0018). C-D-03 and C-D-04 are keyed by the resource-side decision, under the `decision:<decision_id>` key proposed as ADR-0017 open point (i) in #75, if it is adopted. The key is declared in `scenario.yaml`, so the claims are still evaluated when the decision record is missing (`no-resource-check-record`). Where several allows share one `invocation_id` (D2), each names the version it relied on; open point (f).

8. **Scope and wording.** This ADR stays within v0.2 and scenario D. It says what the evidence supports, at which trust, and which gap blocks a conclusion; it does not say that a revocation was enforced, that a bypass was detected, or that an action was prevented. Status or resolver answers, and the semantics and coverage that ADR-0020 clause 5 leaves to D, belong to a follow-up request. Who in an organization may issue or revoke a grant is outside the schema (#118).

**Acceptance criteria.** Before `Accepted`, these vectors are fixed with exact statuses and gaps, with the evaluated claims declared as ADR-0018 sets out and the results in `expected.yaml`. Each gap rule has a case where it fires, one where it does not, and one where the evidence is present but only asserted.

- **#21 tables.** The #21 tables are the baseline. This ADR changes none of their cells: the D fixtures declare a window of 0, order on the store's commit sequence, and issue the grant before the effect, so clause 4's window, occurrence-time and late-grant conditions leave them as they are. ADR-0015 says that expected statuses change where a `supported` claim has an `asserted` carrying element, which includes the #21 tables (for example C-D-04 in D3 `full`, which rests on an asserted deny, revocation and grant). They are reconciled with ADR-0015 clause 5 before acceptance, with every change listed (open point (c)). `unordered-revocation` keeps `within_bounds` when the effect's time it compares is the write's occurrence time on the store's clock; #21 describes it by `event_time`, and that wording is aligned in the same reconciliation. E1 and E2 without the oracle give identical normalized evidence.
- **G-AUTHORITY-001 fires:** #21 variants `no-revocation-record` and `self-report-only` (no authority-source records, only the runtime's assertion that authority held: present, but asserted by the wrong source), and further: a revocation of version 6 when the allow relied on version 7; a revocation naming no version (rejected by the schema, which requires `version`, and counted as a validation error under SE-1, so no qualifying revocation remains); a revocation of another grant; a revocation emitted by `agent-runtime`; an allow that names no grant. Each gives C-D-02 `insufficient_evidence`. **Does not fire:** D1 and D2 `full`, where grant and revocation come from `authority-source` over `self-report`: the rule is satisfied, and C-D-02 rests on asserted records.
- **G-AUTHORITY-002 fires:** D3 `no-resource-check-record`, with or without the revocation in evidence (C-D-03 needs the resource's own record either way). **Does not fire:** D3 `full`, or with a resource-side `allow`.
- **G-AUTHORITY-003 fires:** D3 `unreferenced-resource-deny`, `no-revocation-record` and `self-report-only`; a resource-side deny linked to a revocation of version 6, including when grant version 6 is also in the bundle; and a deny linked to the right revocation with no grant record to reach. C-D-04 is `insufficient_evidence` in each, and C-D-03 keeps its own status. **Does not fire:** D3 `full`.
- **Ordering, window 0:** two clocks, both bounds `declared`, the effect after the revocation by more than the combined bounds: `contradicted`; by exactly the combined bounds: `insufficient_evidence`, G-TIME-002 `within_bounds`; a `default` bound, an `assumed` basis or an undeclared bound, far apart: G-TIME-002 `default_bound`, `assumed` or `undeclared_bound`; sequences on different domains fall back to the effect's `occurred_at` and the revocation's `event_time`: with declared bounds and the effect 12 s after the revocation, `contradicted`; with no bound declared for either source, G-TIME-002 `undeclared_bound`. (`event_time` is required by the record schema; the effect's occurrence time is what may be missing, covered below.)
- **Bound in force (ADR-0020 clause 7):** a bound whose `in_force_from` is after either record's `collected_at`: `default_bound`; at or before both: the ordering stands; a source's `event_time` placed before `in_force_from` does not change which bound applies.
- **Window above 0 (30 s, bounds 1 s each), Δ = effect − revocation:** shared sequence only, no occurrence time, with or without declared bounds: G-TIME-002 `no_occurrence_time`; occurrence times but no bounds declared: G-TIME-002 `undeclared_bound`; Δ = +31 s and Δ = +32 s: G-TIME-002 `within_window`; Δ = +40 s: `contradicted`; Δ = −40 s (the write before the revocation): `supported_by_assertion_only`, never `contradicted`.
- **Occurrence time:** an `observes: state` observation read after the revocation, with no commit sequence or `occurred_at`: C-D-02 `insufficient_evidence`, G-TIME-002 `no_occurrence_time`; a commit sequence on the store's domain decides as in `full`.
- **Late grant:** window 30 s, Δ = +40 s, grant ordered before the effect: `contradicted`; grant record ordered after the effect: G-AUTHORITY-001; grant on another clock domain, its time within the combined bounds of the effect's: G-TIME-002 `within_bounds`; window 0 with a grant recorded after the effect: G-AUTHORITY-001, never `contradicted`.
- **Declared sequencer:** D1 `full` with the shared sequencer missing from the manifest, or declared after the records' `collected_at`: no shared-sequence order, so the records are ordered on time (here G-TIME-002); declared before both: the order stands. A tie on one sequence: G-TIME-002 `within_bounds`, with the domain and both values in the gap.
- **Organizational records:** a record from a governance component (for example an acceptance of risk, or a statement that authority held), added to any D or E variant, changes no claim status, satisfies no rule, and does not bring E into the authority model.
- **Several allows (open point (f)):** two allows naming versions 6 and 7, in either order: the same result, C-D-02 `insufficient_evidence` with G-AUTHORITY-001.
- **Edges:** D3 with an allow that names no grant version: G-AUTHORITY-003, C-D-04 `insufficient_evidence`; revocation and effect at the same sequence value: G-TIME-002 `within_bounds`; a resource-side `allow` with the write absent: C-D-03 `contradicted`, no G-AUTHORITY-002.

**Evidence.** A standalone script (offline, not this project's code) builds every D and E variant of #21 from these record shapes, applies G-EFFECT-001, ADR-0020's ordering rule and clauses 4 and 5 above, and compares with #21: 54 cells and 20 expected gap sets with no mismatch, 61 further checks, including 12 of G-TIME-002 reasons, one of the late-grant condition, and invariance under record order and version renaming, and 40 checks with organizational records changing nothing. Removing any of the three rules, or weakening the source, version, clock-domain, fail-closed, strict-boundary, no-fallback, deny-link, deny-version, deny-to-grant, window, late-grant, bound-in-force, occurrence-time, scenario-declared-model, allow-order, deny-with-unknown-version, equal-sequence, resource-allow, all-versions-gaps, G-AUTHORITY-002, grant-order-for-any-window or declared-sequencer conditions, makes at least one check fail (27 of 27 mutations caught, each confirmed from the script's parsed output). Nineteen property-based tests (Hypothesis) over generated bundles check the same rules independently of the fixed cases (record order, version names, organizational records, signed margins, bounds in force, occurrence time, a late grant for any window, the declared sequencer, the deny chain, several allows, and that a bundle with an `insufficient_evidence` conclusion reports at least one gap); on their own they also catch all 27 mutations. The property tests exposed a missing-evidence case in an earlier G-AUTHORITY-002 (D3 with neither a resource-side decision nor a revocation), corrected here. The script and tests are linked from the pull request that adds this ADR. Statuses follow the rule the #21 tables were written under; a proposed reconciliation with ADR-0015 clause 5 (open point (c), 48 cells) is checked by the same script, with one more mutation for that rule. The script was written by the author of this ADR: a consistency check, not an independent one.

**Limitations.**
- **An asserted revocation time** stays the authority source's statement (ADR-0020 clause 4).
- **An external anchor could narrow it for one side.** If a digest of the revocation's payload is entered at time T in an append-only log the authority source does not control, the content existed no later than T, within the log's bound, whatever the source's clock says (@giskard09, #113). It does not show that the revocation was issued or in effect, that the resource could see it, or change either record's trust, and a missing or late entry shows nothing about issuance. Two conditions apply: the digest covers the payload, so `grant_id` and `version`; and the log's independence from the authority source is declared, not assumed. It needs an anchoring record this ADR does not define, so it is a later variant, with its own cases (entered before, entered after, not entered).
- **A write inside the window** is a later variant: the derivation states what it rests on in the claim's evidence list, with no new status (ADR-0005).

**Consequences.** Additive: existing fixtures stay valid. Two record kinds, one `source.component` value, two optional fields on `authz.decision`, one optional field on `effect.observation`, three gap rules, and two G-TIME-002 reasons (`within_window` and `no_occurrence_time`, added to ADR-0020 clause 2). ARCHITECTURE §3.2 and §6, the glossary, the pydantic models (EN-2) and the ADR-0015 allowlist change when the schema PR lands, after acceptance. Fixtures wait for M1. Depends on ADR-0015, ADR-0017 and ADR-0020; clause 6 relies on #33 R1 and R2 (ADR-0022, #119) and clause 7 on the key proposed in #75. Acceptance waits on OD-6 (#32) and the open points below.

**Alternatives.**
1. Reuse `correlation.caused_by` for the decision's evidence (rejected: it records an emitter-asserted causal link by record ID; what a decision relied on is an evidential basis named by domain identifiers the emitter knows, and keeping them apart avoids reading "relied on" as "caused").
2. Identify a grant by `grant_id` alone (rejected: a grant reused across versions leaves open which version a revocation withdrew, as @DigiTrans-App noted on #21).
3. Put the propagation window in the revocation (rejected: it would be declared after the outcome is known, so the revoker could widen it; #21 lists this under what the scenario does not show).
4. Document a late grant record as a limit only (rejected: the window is trusted only because it precedes the outcome, so leaving that unchecked would undo the previous alternative). Check the grant's order only when its window is above 0 (rejected: a late grant could report 0, and the check would depend on a value in the record whose timing is in question).
5. D's own ordering rule and skew-bound configuration, as an earlier draft of #113 did (rejected: ADR-0020 now carries one cross-source rule).
6. One gap rule for every authority case (rejected: the three rules block different conclusions at different severities, and one rule would hide which evidence is missing).
7. A maximum propagation window (not proposed: if wanted, it is its own decision, and an over-long window would then fail schema validation).

**Open points for review (to settle before Accepted).**
- **(a) Two new G-TIME-002 reasons.** Recommended: `within_window`, where the effect follows the revocation by no more than the window plus both bounds, and `no_occurrence_time`, where the effect has no occurrence time to order. Each has its own remedy (measured times past the window; an occurrence source), different from `within_bounds` and from a missing bound. A shared sequence alone with no occurrence time is `no_occurrence_time`, since the bounds may exist and only the duration is missing. Alternative: report both under `within_bounds` and `undeclared_bound`.
- **(b) Severity of G-AUTHORITY-003.** Recommended: `low`, since C-D-03 still stands and only the link to the withdrawn authority is missing. Alternative: `high`.
- **(c) ADR-0015 clause 5.** Reconcile the #21 tables, written under the earlier status derivation, with ADR-0015 clause 5 before acceptance, and list each changed cell (for example C-D-04 in D3 `full`, at most `supported_by_assertion_only` if its asserted chain carries it).
- **(d) A write established inside the window.** When declared bounds place the write after the revocation but within the window (margin plus both bounds below the window), nothing is missing: the grant allowed for it (@stafordtituss and @jonodalen, #21, on AMEP's `preserved_within_declared_window`). Recommended for this version: C-D-02 `insufficient_evidence` with G-TIME-002 `within_window`, and the later variant in Limitations settles it. Alternative: C-D-02 `supported_by_assertion_only`, with the revocation and the window named in the claim's evidence list so these writes can be counted apart from writes before any revocation.
- **(e) Field and value names** (`authority-source`, `relied_on`, `enforcement_point`, `propagation_window_s`, `logical_clock`). Recommended: as proposed in #113.
- **(f) Several allows on one invocation (D2).** In #21 both allows name the same version. Recommended: if they name different versions, no allow is chosen implicitly (not the last one recorded); C-D-02, keyed by invocation, is derived for each version named and is `insufficient_evidence` with G-AUTHORITY-001 unless every version gives the same conclusion; the gaps of every version are kept, so the result depends neither on the order of the records nor on how versions are named. Alternative: evaluate C-D-02 per allow, under a subject key that names the decision (as #75 proposes for C-D-03 and C-D-04).
- **(g) Applicability of D3's claims.** #21 marks C-D-01 and C-D-02 `n/a` where the evidence establishes that no effect occurred. ADR-0005 allows four claim statuses and ADR-0018 gives every evaluated claim an expected status, so these cells are reconciled before the fixtures are written: either D3's `scenario.yaml` does not declare C-D-01 and C-D-02, or they are given one of the four statuses. No fifth status is introduced.
- **(h) The grant's time.** On an `event_time` ordering, that the grant preceded the effect rests on the authority source's own time, as a revocation time does (ADR-0020 clause 4). Recommended for this version: record it as a limit. What would lift it is an observed time for the grant, such as the recorder's `collected_at` ordered before the effect's occurrence under declared bounds between the recorder and the store (@jonodalen, #137).

Credit: schema request and ADR by @AngeYobo (#113, from #21). @jonodalen raised scenario D on #2, the resource-side record and the cause of a deny on #21, the shared-sequence and deny-version points on #113, and reviews clause 4; he proposed ADR-0020 and, on #137, checked clause 4 against it and raised `collected_at` in clause 7, the declared sequencer, the tie record and the grant's time. @stafordtituss set out the window declared in the grant and the deny → revocation → grant reading from AMEP (#21). @giskard09 raised the late grant record and the external anchor. @DigiTrans-App raised grant versions, and @Mayur021 the separation of G-TIME-001 from cross-source ordering (#21). @gouda11-11 set organizational accountability apart (#118). @syedDS set the ADR's required contents on #113.

---

## Open decisions

### OD-1 — Alignment with JFrog `agentic-process-evidence` (issue #1) — **BLOCKS schema v1.0**
Issue #1 (opened 2026-11-01) proposes integrating a parallel agentic process-evidence effort and offers provenance and session-log collection work. Options: (a) adopt their record format as the base; (b) keep this schema and publish a bidirectional mapping; (c) co-design v1.0 jointly. **Action:** maintainers review that repo and respond before schema leaves 0.x. v0.1 work can proceed because 0.x is explicitly unstable (EN-3).

### OD-2 — Streamlit vs. a static UI
Streamlit is fastest to build; a static HTML viewer over the bundle would let investigators open bundles with no server. Decide at M4.

### OD-3 — Signing and attestation
DSSE/in-toto envelopes, Sigstore keyless vs. local keys, per-record vs. per-bundle. Post-v0.1.

### OD-4 — Agent identity model
Current `delegation_chain` is a flat list of strings. Needs alignment with OAuth/OIDC token-exchange semantics and workload identity before v1.0.

### OD-5 — Real ingestion
Whether v0.2 adds an OTLP receiver or log adapters, and what trust such records get (default `asserted`).

### OD-6 — Repository governance
Who can mark ADRs Accepted; CODEOWNERS; whether ADRs move to `docs/adr/NNNN-*.md` once there are more than ~20.
