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
| ADR-0019 | `ae inspect`: input, output sections and exit codes | Proposed |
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


## ADR-0019 — `ae inspect`: input, output sections and exit codes

**Target:** the first `ae` command (#68). No record kind, schema file or documented claim status changes.

**Context.** The repository has a record schema (`schemas/evidence/v0.1/record.schema.json`), the record models and digest helpers in `src/agentic_evidence/model/record.py`, and 19 example records in `schemas/evidence/v0.1/examples/`, but nothing a person can run. ADR-0014 names Typer and the `ae` command, and HANDOFF places `ae run` in M2, `ae analyze` in M3 and `ae verify` in M4. #68 asks for a read-only command that shows an investigator what the records of one run contain, without gaps or claims, and CONTRIBUTING requires an ADR before a public CLI is written. The models check shape only: nothing yet recomputes `payload_digest` or `record_digest` from a record's content (`record.py` module docstring). Record content is attacker-controlled (SE-1 to SE-3).

**Decision.**

1. **Command.** `ae inspect PATH`. It reads records and writes a report; it never writes, changes or creates a record, and it assigns no trust. `ae` stays a group of subcommands, so `ae run`, `ae analyze` and `ae verify` can be added beside it. Its only option in this version is `--help`.
2. **Input.**
   - A file ending in `.jsonl`: one record per line, UTF-8. Empty lines are skipped. A record's location is `line N`.
   - A file ending in `.json`: one record. Its location is the file name.
   - A directory: every regular file directly in it whose name ends in `.json`, one record each, read in code-point order of file name. Subdirectories, symlinks and other files are not read; the Run section counts and names them. Its locations are file names.
   - Any other `PATH`, or one that does not exist or cannot be opened, is a usage or input error (clause 5).
3. **Accepting a record.** Each record is parsed from JSON on its own and validated by constructing `EvidenceRecord` from the parsed object, as `tests/schema/` does. A record is *rejected*, counted, and listed under Problems with its location and a short reason when it is larger than 64 KiB (the SE-1 default), is not valid UTF-8 or JSON, is not a JSON object, repeats a key (the strict loader in #65, once merged), fails the model, or comes after the 10,000th record read (SE-1). A rejected record appears in no other section. One rejected record does not stop the others from being read.
4. **Output.** Plain text on stdout, sections in this order, each always present:
   - **Run.** Each distinct `run_id` among accepted records, sorted; records read (accepted plus rejected); records rejected; files ignored (clause 2).
   - **Timeline.** One line per accepted record: `collected_at`, `record_id`, `kind`, `source.component`, `trust`, sorted by `collected_at` then `record_id`. The heading names the clock (EV-6). The order states when the recorder collected each record, not that one event occurred after another (ADR-0015 clause 1).
   - **Trust.** The number of accepted records carrying `asserted`, `observed` and `verified`. This is the `trust` value each record carries. `EvidenceRecord` rejects a value its `source.channel` does not allow, but `inspect` cannot tell whether the record really arrived on that channel (#33).
   - **Invocations.** Accepted records grouped by `correlation.invocation_id`, groups sorted by ID and records in Timeline order, then the number of records with no `invocation_id`. It reads `correlation`, not `payload` (#67, examples Q4), and uses #67's invocation groups if that has landed.
   - **Problems.** One line per problem, or `none`: accepted records in Timeline order, then rejected records in location order, then problems of the run as a whole. A problem is: a rejected record (clause 3); a `payload_digest` that differs from `payload_digest(payload)`; a `record_digest` that differs from `record_digest(record)`; more than one `run_id`; a `record_id` that appears more than once (the inputs #67 rejects). Both helpers in `record.py` hash the parsed object as read, without defaults or coercion; `record_digest` excludes only the `record_digest` field. A record with a digest problem stays in the other sections, because `inspect` cannot tell whether the digest or the content is the one that changed.
   - **Not evaluated.** The fixed line `Gaps and claims are not evaluated by this version.`

   Output for `ae inspect schemas/evidence/v0.1/examples/` (all 19 digests reproduce today):

   ```text
   Run
     run_id:            run_ex_0001
     records read:      19
     records rejected:  0
     files ignored:     1 (README.md)

   Timeline (collection time: collected_at, then record_id)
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

   Trust (the trust value each accepted record carries)
     asserted:  11
     observed:  6
     verified:  2

   Invocations (correlation.invocation_id)
     inv_ex_0001 (8 records)
       rec_ex_0010  authz.decision   pdp               asserted
       rec_ex_0011  authz.decision   gateway           asserted
       rec_ex_0012  authz.decision   recorder-tap      observed
       rec_ex_0013  authz.decision   recorder-tap      verified
       rec_ex_0014  tool.invocation  agent-runtime     asserted
       rec_ex_0015  tool.invocation  recorder-tap      observed
       rec_ex_0016  tool.result      tool:files.write  asserted
       rec_ex_0017  tool.result      recorder-tap      observed
     no invocation_id: 11 records

   Problems
     none

   Not evaluated
     Gaps and claims are not evaluated by this version.
   ```

   With `"status": "success"` changed to `"failed"` in `tool.result--tool-files.write--asserted.json`, and a file `broken.json` that is not JSON, Problems reads:

   ```text
   Problems
     tool.result--tool-files.write--asserted.json  rec_ex_0016  payload_digest does not match the payload as read
     tool.result--tool-files.write--asserted.json  rec_ex_0016  record_digest does not match the record as read
     broken.json  rejected: not valid JSON
   ```

5. **Exit codes.**

   | Code | Meaning |
   |------|---------|
   | 0 | The full report was written, at least one record was read, and Problems is `none`. |
   | 1 | The full report was written and Problems lists at least one problem. |
   | 2 | No report: a usage error (Click's own code for one), a `PATH` that is missing, unreadable or of another type, no record found, or any other failure. The reason goes to stderr. |

   An uncaught exception must not exit 1, so 1 always means a complete report. An exit code says only whether `inspect` found problems in the input it checks; it says nothing about the agent run.
6. **`--help`.** It states the usage line `ae inspect [OPTIONS] PATH`, the three input forms, the sections, that `inspect` checks records against the v0.1 record model and recomputes `payload_digest` and `record_digest`, that it does not evaluate gaps or claims, and the three exit codes.
7. **Determinism and content.** The report depends only on the bytes read: no wall-clock time, network or LLM (CONTRIBUTING rule 4, RT-2, RT-3), no absolute paths, sorted input and sorted sections (DT-4), UTF-8 and `\n` line endings on every OS, and no colour. Record content goes to no interpreter, template engine, shell or LLM (SE-3). Every string taken from a record or a file name is printed as escaped text (SE-2): control characters, DEL, U+2028, U+2029 and Unicode bidirectional controls as `\uXXXX`, and `\` as `\\`, so a record cannot add a line to the report or move text on the terminal. A rejection reason names the field and the failed check and quotes no more than 80 characters of record content.
8. **Claims made.** `inspect` states only what it checks: that a record was or was not accepted by the v0.1 record model, and that each stored digest does or does not equal the digest `record.py` computes from the record as read. It says nothing about gaps or claims, and nothing beyond the record's own content about who emitted a record or when an event occurred. A matching `record_digest` shows only that the record is consistent with its own digest: anyone who edits a record can recompute it, and a digest never establishes authorship, use or completeness (EV-5). A mismatch shows that the bytes differ from what the digest was computed over; it does not say who changed them, or when. `canonical_json` is a stand-in for the canonical form DT-3 still has to fix, so a mismatch may also come from a different serializer.

**Consequences.** `ae inspect` becomes the first runnable command, ahead of M2, as #68 asks; it is not in HANDOFF's milestone lists, and the code PR adds it. Typer becomes a runtime dependency under ADR-0014 and needs its EN-6 justification in that PR, with the `ae` entry point in `pyproject.toml`. Where the command's module lives is left to the code PR. The code PR carries a golden test of the output above, a tampered copy that exits 1, a test that shuffled file creation order gives the same output, a record whose `record_id` holds a newline and an ANSI escape, and one test per row of clause 5. `ae verify` (M4) will also recompute digests: both use the same `record.py` helpers, and `inspect` does not read bundles. Once DT-3 fixes the canonical form, the helpers change and `inspect` follows without an ADR. Under ADR-0015 clause 3, once accepted, a verifying record never counts as another record of its kind; Trust counts records by trust level only, so it is unaffected, and the two `verified` examples are listed as records. Gap or claim sections, a machine-readable format and bundle input each need a new ADR. Proposed; acceptance waits on OD-6 (#32).

**Alternatives.**
1. JSON output, or a `--format` option (deferred: a machine format is a contract of its own, and #68 asks for text for an investigator).
2. Read evidence bundles (deferred to M4: the bundle format and SE-5 import hardening do not exist yet).
3. Stop at the first invalid record (rejected: SE-1 asks for rejection with a counted error, and one bad record would hide the rest).
4. Leave records with a digest problem out of the Timeline (rejected: `inspect` cannot tell whether the digest or the content changed, so leaving them out would be a decision it cannot support).
5. One non-zero exit code for every failure (rejected: a script cannot tell "the records have problems" from "nothing was read").
6. Validate with `record.schema.json` and `jsonschema` at run time (rejected for now: `jsonschema` is a dev dependency, and the parity tests keep the models and the schema in step, ADR-0003).
7. Order the Timeline by `event_time` (rejected: it is reported by the component and `asserted`; #68 asks for `collected_at`, the recorder's clock).
8. Make `inspect` part of `ae verify` (rejected: `verify` re-runs analysis on a bundle in M4, and `inspect` needs neither).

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
