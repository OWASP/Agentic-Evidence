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
- Two refusals on one call, under the subject keys settled in open point (i): `deny` d1 and `deny` d2 on one `invocation_id`, and an `observed` dispatch linked to d1 only, both refusals `observed`: bypass `supported` for d1 and `insufficient_evidence` for d2, as two claim instances.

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
- (i) **Subject keys for refusal and interval claims (ADR-0018 clause 3):** ADR-0018 identifies a claim by its `claim_id` and subject key, and gives a tool call the key `invocation:<invocation_id>`. Two kinds of claim in clause 8 need more than that key.
  - Refusal claims. "The refusal was bypassed", "the refusal blocked the send" and "the refusal was a replay" are about one refusal, and several `authz.decision` records may share an `invocation_id` (clause 2). Under `invocation:<invocation_id>` alone, two refusals of one call would give one claim instance, and the analyzer would have to pick which refusal it reads. Proposed: a subject kind `decision:<decision_id>`, listed after the invocation key, where `decision_id` is assigned by the scenario script, as `invocation_id` is (ADR-0018 clause 3), and carried by every record of that decision, so the PDP's own record and a tap record of the same decision share one key. The key is not the `record_id` that `decision_ref` resolves to: under ADR-0006, leaving a record out of a variant shifts later IDs. Alternative: the rank of the refusal among the refusals of the call, also taken from the script. A rank counted from the records in the bundle is rejected, since a variant that leaves out the first refusal would move the second refusal's claim to the first one's key. Either way, the field the key is taken from is a payload field of `authz.decision`, added by the schema PR under ADR-0018 clause 3 ("a new kind of subject is added with the evaluator that needs it, together with the field its key is taken from"); this point fixes only the key.
  - The interval claim. "No target effect during the interval" depends on the interval as much as on the call: two declared intervals on one call are two claims. Proposed: the interval is declared in `scenario.yaml` with its bounds on the clock of clause 4, under a label unique in the scenario, and the claim's subject is `invocation:<invocation_id>` then `interval:<label>`. With a single declared interval the key is the same rule, not a special case.
  - Acceptance vector. One call, two `deny` records d1 and d2, and an `observed` dispatch linked to d1 only (d1 `observed`): the bypass claim has two instances, `supported` under `decision:<d1>` and `insufficient_evidence` under `decision:<d2>`, and `expected.yaml` lists both. A variant that leaves out d1's records keeps d2's instance under the same key. With `invocation:<invocation_id>` as the only key, the vector cannot be written, which is the failure this point closes.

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
