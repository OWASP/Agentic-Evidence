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
