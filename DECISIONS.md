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
| ADR-0016 | `descriptor_digest` carries a profile; comparison requires equal profiles | Proposed |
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

## ADR-0016 — `descriptor_digest` carries a profile; comparison requires equal profiles

**Context.** `descriptor_digest` is a bare `"sha256:…"` string in the record shape at ARCHITECTURE §3.1, and §5 item 4 makes it a join between an invocation, a `tool.descriptor.observed` and a `reference.pin`. The string records a digest without recording which bytes the digest covers, so two honest producers hashing the same tool descriptor under different rules produce different values. Published profiles disagree on exactly that: whether an absent member is the empty string or omitted, and whether a transformation inside a member changes the digest. §4 then resolves `contradicted` where "a required element exists that conflicts (e.g. invocation digest ≠ pinned digest)", so a serialisation disagreement reads as the project's strongest negative verdict about a descriptor that never changed. `schemas/evidence/v0.1/` is empty, so this is a question about what to write rather than a migration (EN-3).

**Decision.**
1. `descriptor_digest` becomes an object with `profile` (required), `profile_revision` (optional), `algorithm` and `value`, at both sites the merged examples carry it: `correlation.descriptor_digest` and `payload.descriptor_digest`.
2. A pin and an observation are compared only when `profile` and `profile_revision` are equal on both sides.
3. Where either differs, the result is the gap `G-DESC-004`, not `contradicted`, and §6 gains the row `| G-DESC-004 | digests not comparable (profile or revision differs, or either listing is partial) | "descriptor in use was the one pinned" |`.
4. `G-DESC-004` takes precedence over `G-DESC-002` wherever a candidate `tool.descriptor.observed` exists but is not comparable. Without this the join fails on an incomparable pair, `G-DESC-002` fires, and the analyzer reports "descriptor in use was not the one listed", which is the same false discrepancy this ADR exists to remove, moved one rule along.
5. Where `profile` and `profile_revision` are equal and the values differ, `contradicted` stands. The profile licenses a comparison, it does not excuse one. Without this clause an emitter wanting a real descriptor swap downgraded could assert a different profile and convert the strongest negative verdict into a gap.
6. `profile` travels on the same channel as the digest it describes: a recorder sets it on digests it computed itself, a `reference.pin` carries the pin's out-of-band trust, and a runtime-supplied profile is `asserted` exactly as the runtime's digest is. A runtime-supplied profile is not refused, because refusing it would leave no record of what the runtime believed it was hashing.
7. The project defines one profile for v0.1. `agentic-evidence/1` is SHA-256 over RFC 8785 (JCS) of the complete tool descriptor object as received, with no member added, removed or defaulted. An absent member stays absent, and a change confined to `title` or `annotations` moves the digest.
8. External profile identifiers may appear as `profile` values, and none is adopted into the contract. Known external profiles are recorded in a short `docs/` table as mapped rather than adopted, which keeps the schema vendor-neutral while OD-1 is open.
9. `not_digestible` is retained as a recorded reason on an observation, carrying the `profile` and `profile_revision` it was refused under so the label cannot go stale. `not_observed` is not a record field: absent evidence is a Gap under EV-1 and ADR-0004, and `G-DESC-001` already fires.
10. No fifth claim status. EV-3 limits statuses to four as a MUST and ADR-0005 fixes the same four, so "incomparable" is prohibited rather than merely expensive.
11. `tool.descriptor.observed` gains two capture conditions, kept minimal for v0.1: `protocol_version`, and `listing` with values `complete` or `partial`. A comparison where either side is `partial` is a gap under clause 3 rather than a contradiction, because a partial listing cannot support a conclusion that needs the listing whole.
12. The `contradicted` example in §4 is amended to carry the equal-profiles qualifier, so the document no longer reads as treating any digest difference as a conflict.

**Consequences.** Not additive: string to object is a type change to the record in §3.1, and §4 and §6 both change. The example records added in #29 use a bare string and need updating, plus an S3 variant with mismatched profiles whose expected result is `G-DESC-004`. `G-DESC-004` matches the `rule_id` pattern `^G-[A-Z]+-[0-9]{3}$` proposed in #38, which already cites it by name. The `not_digestible` path is testable now with no live MCP: RFC 8785 requires a JSON number to be expressible as an IEEE 754 double, so an `inputSchema` carrying `1e400` gives an observed descriptor in, no digest out and a reason recorded, which stays inside the determinism and synthetic-data rules. This ADR upholds ADR-0004 and ADR-0005 rather than amending them, which is what separates it from ADR-0015. Clause 6 states the field's channel and leaves the status derivation to ADR-0015, which states the general rule. The examples in #29 already name this issue as what they wait on, in their own README: "`descriptor_digest` stays a bare `sha256:` string pending #4". On the pin's trust, reading those examples settles the question against my own earlier reading of it. `reference.pin` is `asserted` on `self-report` from a `scenario-fixture`, and that is consistent rather than wrong, because `verified` attaches to the record that performs the check: `tool.descriptor.observed--recorder-tap--verified.json` arrives on `channel: reference-check` and cites the pin through `payload.verified_against`. So §4 path (a) is reached by the observation, not by the pin, and a pin that is `asserted` still raises an observation to `verified` without asserting anything itself. The open point there is the examples' own Q1, that §3.1 has no `scenario-fixture` value for `source.component`, which belongs to #33 rather than here. Clause 6 is enforceable only once #33 separates what an emitter may send from what the recorder stamps, since today nothing stops an emitter writing `source` itself. The object shape lands with the M1 schema work under whatever #35 settles for versioning. Acceptance waits on OD-6 (#32).

**Alternatives.** A named field set rather than the complete object, as in the candidate in #5 (rejected: a field set is the thing external profiles disagree about, and hashing the object as received keeps our digest honest about any member that moved, leaving interoperability to the comparison rule and the profile identifier). Adopt an external profile as the contract (rejected: it puts one vendor's rules inside a vendor-neutral schema, and external identifiers can be carried as values instead). A fifth claim status for "incomparable" (rejected: prohibited by EV-3 as a MUST, so not a cost question). Structured `not_observed` inside the record (rejected: EV-1 makes absent evidence a Gap, and two places to say "missing" would make the gap rules ambiguous). The DT-3 serializer rather than RFC 8785 (rejected: DT-3 is a MUST fixing canonical bytes for this project's own records, and the bytes hashed here belong to a third party's descriptor, which is the split the profile identifier exists for).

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
