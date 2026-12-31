# HANDOFF.md

The live state of the project. Whoever picks this up next — human or agent — starts here. **Update this file in every PR that changes project state.**

_Last updated: 2026-12-21_

---

## 1. Current state

- Project status: OWASP incubation; MVP is planned, not built. The v0.1 record schema, its pydantic models, 19 example records, the v0.1 gap schema (#38, no model yet), the v0.1 bundle manifest schema (#37, no model or bundle writer yet) and one read-only command, `ae inspect`, exist. There is no recorder, scenario, gap rule or claim evaluator yet.
- `ae inspect` (#68, ADR-0019 Proposed in #69), added ahead of M2 because it only reads records: reads a `.jsonl` file or a folder of `.json` files holding the records of one run and prints Run, Timeline, Trust, Invocations, Problems and a fixed Not evaluated line. Exit 0 with no problems, 1 when Problems lists any, 2 with no report. Code in `src/agentic_evidence/cli.py` and `src/agentic_evidence/inspection.py`, which reads records through the strict JSON loader `src/agentic_evidence/model/strict_json.py` (#65); Typer is a runtime dependency (ADR-0014, EN-6); tests in `tests/unit/test_inspect.py` with the golden report `tests/golden/inspect-v0.1-examples.txt`.
- Docs: `README.md`, `FAQ.md`, `RESOURCES.md`, `AGENTS.md`, plus the handoff set (`CONSTRAINTS.md`, `ARCHITECTURE.md`, `DECISIONS.md`, `HANDOFF.md`).
- `CLAUDE.md` (Claude Code agent instructions) is kept local only and is git-ignored; public docs must not link to it. Public agent guidance lives in `AGENTS.md`.
- M0 (in progress, branch `m0/repo-hygiene`) added:
  - Governance: `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md` (links the OWASP policy), `docs/glossary.md`, `.github/CODEOWNERS`.
  - Issue forms (bug, scenario proposal, gap-rule proposal, schema change, research) and a PR template under `.github/`.
  - Empty Python 3.12 package `src/agentic_evidence/` (version only), `pyproject.toml`, `uv.lock`, `Makefile` (`setup`, `lint`, `test`, `check`), `.gitattributes` (LF everywhere, for DT-3), `.gitignore`.
  - Directory layout from the target in CLAUDE.md: empty `src/agentic_evidence/` subpackages, `schemas/evidence/v0.1/`, `scenarios/`, `ui/`, `deploy/`, `docs/research/`, `tests/scenario/`, `tests/golden/`. Each placeholder names the milestone that fills it; none contains functionality.
  - Tests: package smoke test and `tests/unit/test_doc_links.py`, which fails if a relative Markdown link or heading anchor in the repo is broken. It checks inline links (including titled and `<angle>` destinations) and reference definitions, and fails on link syntax it can't parse or on a reference to an undefined label. It does not check links in raw HTML or undefined shortcut references (`[label]` alone); see the module docstring.
  - CI: `.github/workflows/ci.yml` (ruff, ruff format, mypy --strict, pytest on ubuntu + macos), `secret-scan.yml` (TruffleHog), `dependabot.yml` (uv + GitHub Actions). Actions are pinned to commit SHAs.
- All ADRs are still **Proposed**.

### Known problems in the repo right now
| Problem | Fix |
|---------|-----|
| Issue #1 (JFrog agentic-process-evidence integration) has no maintainer response | Respond in M0; track as OD-1 |
| Labels used by the issue forms and CONTRIBUTING.md don't exist on GitHub yet; GitHub silently skips labels that don't exist | Maintainer creates them (list in CONTRIBUTING.md "Labels") |
| Private vulnerability reporting must be switched on in repo settings for the SECURITY.md link to work | Maintainer: Settings → Code security → Private vulnerability reporting |
| Secret-scan and CI workflows have not run on GitHub yet | First PR from `m0/repo-hygiene` |

Resolved in M0: `SECURITY.md` and `CONTRIBUTING.md` exist and README/FAQ link to them.
Removed as redundant: the old `GETTING_STARTED.md` (a contribution guide duplicated by `CONTRIBUTING.md`; its unique sections moved there) and a short-lived `ROADMAP.md` (duplicated this file's milestones). README/FAQ now link to the milestones below. `GETTING_STARTED.md` returns in M5 as a runnable walkthrough.

## 2. Milestones

| Release | Milestones |
|---|---|
| v0.1.0: evidence core, synthetic only | M0 to M4 |
| v0.2.0: identity across a handoff, local MCP | M5, M6 |
| v0.3.0: other tool types, API and UI | M7, M8 |

Work strictly in order. Don't start a milestone until the previous one's acceptance criteria pass. Exceptions: read-only work on existing records (`ae inspect`, #68), record linking (#67), and research or ADRs for a later milestone.

### M0 — Repo hygiene and governance
- [ ] Maintainer review of `DECISIONS.md`; mark accepted ADRs.
- [x] `SECURITY.md` (private vulnerability reporting via GitHub), `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` (OWASP), `CODEOWNERS`.
- [x] Issue templates: bug, scenario proposal, gap-rule proposal, schema change (plus research).
- [x] README/FAQ links resolve (old `GETTING_STARTED.md` folded into `CONTRIBUTING.md`; recreated in M4).
- [ ] Reply on issue #1; schedule a schema-alignment discussion (OD-1).
- [x] CI skeleton: GitHub Actions running ruff, mypy, pytest on an empty package; secret scanning; Dependabot. (Not yet run on GitHub.)
- [ ] Repo settings: create labels, enable private vulnerability reporting, enable GitHub secret scanning + push protection, require CI on `main`.
- [ ] Open the first labelled issues (draft list from the M0 planning session: schema versioning policy, provenance block fields, gap record structure, influence evidence ladder, S1 fixtures, S2/S3 specs, fixture validation in CI).

**Accept when:** CI is green on `main`, all README/FAQ links resolve, ADRs have a status set by a maintainer.

### M1 — Schema v0.1 and models
- [ ] `schemas/evidence/v0.1/`: `record`, `gap`, `claim`, `bundle-manifest` schemas (draft 2020-12) (`record`, `gap` and `bundle-manifest` done; `claim` still open).
- [ ] Pydantic models in `src/agentic_evidence/model/` (record models in `model/record.py`, with parity and digest tests under `tests/schema/`; `gap`, `claim`, and `bundle-manifest` models still open).
- [ ] Canonical serializer (sorted keys, fixed float format) + `record_digest` (in `model/record.py`; reproduces the digests the examples already carry).
- [ ] Parity test, fixture validation, hypothesis test for canonical round-trip (parity and digest tests done; hypothesis round-trip still open).

**Accept when:** `make schema-check` validates hand-written example records for every kind in ARCHITECTURE §3.2; parity test passes; digests stable across runs and OSes in CI matrix (ubuntu, macos).

### M2 — Deterministic core, correlation contract, S1

**Blocked by:** the channel rules in #33. The recorder can't assign trust until they are settled.

- [ ] `clock.py`, `ids.py`, lint ban on nondeterministic calls.
- [ ] `sim/` stub agent, mock tools, retriever, PDP; scenario loader.
- [ ] `telemetry/` with deterministic OTel IdGenerator; in-memory exporter in tests.
- [ ] `recorder/` (validation, limits, trust assignment), `store/` (SQLite insert-only).
- [ ] ADR for the correlation contract: the caller creates one `invocation_id` per logical call and it is passed across every tool boundary; a missing or duplicate ID is a gap, never a guess from timing, matching arguments or a shared credential.
- [ ] Tool boundary interface (call, tap, result), with the mock tools as its only implementation.
- [ ] Tests for a missing ID, a duplicate ID, a retry, and two interleaved calls with identical arguments.
- [ ] `s1-benign` with variants `full`, `runtime-only`.
- [ ] `ae run`.

**Accept when:** running S1 twice with the same seed yields byte-identical `records.jsonl`; a record with an invalid schema is rejected and counted; `runtime-only` records are all `asserted`; the two interleaved calls stay distinct by `invocation_id` alone.

### M3 — Correlation, gap rules, claims, S2, S3
- [ ] `correlate/` graph from explicit fields only. Record linking (#67) is an early slice and can start now.
- [ ] All v0.1 gap rules (ARCHITECTURE §6) with positive/negative tests.
- [ ] Claim evaluators: authorization, influence, descriptor-identity, outcome.
- [ ] Outcome test: a `tool.result` that reports success supports only "the tool reported success", not that the work was done or had an effect.
- [ ] `s2-retrieval-poisoning` (3 variants), `s3-descriptor-modification` (3 variants), each with `expected.yaml`.
- [ ] `ae analyze`.

**Accept when:** every variant's gaps and claim statuses match `expected.yaml` exactly; no code path emits "detected".

### M4 — Reconstruct, bundle and v0.1.0 release
- [ ] `ae reconstruct`: text report of the execution path, evidence, gaps and claims, with supporting and contradicting records. Record content is printed as escaped text, the same rule SE-2 sets for the UI.
- [ ] Deterministic bundle export + `ae verify` (recompute, revalidate, re-analyze).
- [ ] Import hardening (SE-5) with zip-slip/zip-bomb tests.
- [ ] Tamper tests that show the limit of an unsigned manifest: `ae verify` fails when a record is edited or removed, and passes when the attacker also rebuilds the manifest. The second result is documented, not hidden (EV-7, ADR-0009).
- [ ] `GETTING_STARTED.md` with a 5-minute walkthrough of S2 `no-influence-link`.
- [x] Mapping doc: evidence fields ↔ OTel GenAI semantic conventions (ADR-0012). `docs/integration/otel-genai-semantic-conventions.md`, pinned to `semantic-conventions-genai@6af16dc`.
- [ ] CycloneDX SBOM attached to release; tag `v0.1.0`.

**Accept when:** golden bundles for all 8 variants committed and verified in CI; `ae reconstruct` prints a payload containing `<script>`, Markdown and terminal escape sequences as inert text (test); a new contributor can go from clone to viewing S2 gaps on the command line in under 10 minutes using only `GETTING_STARTED.md`; someone who didn't build the scenario can state, from the S2 bundle alone, which conclusions it supports and which it doesn't.

### M5 — Identity across a handoff (v0.2.0)
- [ ] Settle OD-4 far enough to separate an agent's display name, its running instance and the credential's subject.
- [ ] Record shapes for a handoff and for a presented credential. Raw tokens are never recorded.
- [ ] Dispatch and effect evidence (ADR-0017), once accepted.
- [ ] Synthetic scenario S4: two agents share one tool credential across a handoff, and the tool calls a downstream API. Variants and expected statuses are set in its scenario-proposal issue.

**Accept when:** every S4 variant matches its `expected.yaml`; no shared-credential variant gives `supported` for "the specialist agent made this call".

### M6 — Session import and local MCP adapter (v0.2.0)
- [ ] Decide OD-5: whether real ingestion is added, and what trust it gets.
- [ ] One offline importer for recorded agent sessions, chosen after OD-1. Candidates: JFrog APE session logs and agent-strace trace schema v1. Imported records are `asserted`, including ones another tool's proxy captured.
- [ ] Each source declares what it can't capture. A gap says whether the source could never have recorded the evidence, or should have and didn't.
- [ ] Local MCP server, downstream API and recorder tap, driven by a scripted client. No live LLM.
- [ ] Local issuer for synthetic test tokens.
- [ ] Tests for a tap that is down, lost trace context, and sampled-out or dropped records. Each gives a gap; the adapter never falls back to self-reports without saying so.

**Accept when:** the S4 variants give the same gaps and claim statuses over local MCP as in the simulator; no imported record is `observed` or `verified`; with the tap down, no claim that needs it is `supported`.

### M7 — Other tool types (v0.3.0)
- [ ] Adapters for in-process function tools, skills, direct HTTP APIs and provider-hosted tools.
- [ ] Skill evidence: digest of the skill files at load. Loading a skill doesn't show that the agent followed it.
- [ ] Synthetic scenario S5: a coding agent's test command exits 0 but runs zero tests. "The tests passed" must not be `supported`.
- [ ] Coverage table: what each adapter can and can't observe, generated from the declarations added in M6.

**Accept when:** each adapter has a test showing that its main blind spot is reported as a gap; every S5 variant matches its `expected.yaml`.

### M8 — API, UI and Docker Compose (v0.3.0)
- [ ] Decide OD-2. One option to weigh is a single offline HTML file per bundle, with no server.
- [ ] Shareable export that leaves out retained content by default and previews what it would disclose.
- [ ] FastAPI read-only API on 127.0.0.1.
- [ ] Investigation UI: run list, timeline (collected_at / event_time toggle), event detail (escaped), correlation graph, gaps, claims with supporting/contradicting records.
- [ ] `deploy/docker-compose.yaml` (app, UI, optional local OTel Collector).

**Accept when:** the UI renders a payload containing `<script>` and Markdown as literal text (test); `docker compose up` shows the S2 gaps in the UI.

### After v0.1 (candidates, not committed)

Each needs its own issue or ADR:

- OTLP and general log ingestion adapters beyond M6, where lossy mappings become gaps and ingested records default to `asserted` (OD-5).
- Signing and attestation of records or bundles (OD-3).
- Hardware attestation (TEE) as evidence about where a model or tool ran. It can support "this software stack was attested", not that its output is correct.
- Research: check whether the evidence cited by an LLM trace evaluator exists and supports its verdict. Runs outside the analyzer, on synthetic data; an evaluator's verdict never sets a claim status (SE-3).
- Scenarios that test the project's own claims: evidence tampering, dropped events, out-of-order events.
- Further scenarios: delegation misuse beyond S4, memory poisoning, MCP tool rug-pull, authorization bypass.
- A published findings report on which evidence was and wasn't sufficient, per scenario.

## 3. Next action (start here)

1. **M0:** decide who can accept ADRs (OD-6, #32), then set a status on each ADR. Finish the repo settings in the M0 checklist and record OD-1 on issue #1.
2. **M1:** finish the `gap` schema (#38, in review in #81), the `claim` schema, the `gap`, `claim` and `bundle-manifest` models, and the round-trip test.
3. **Before M2:** settle the channel rules (#33) and open the correlation contract ADR.

Schema 0.x is explicitly unstable (EN-3). Don't publish anything as "v1" until OD-1 is resolved.

## 4. Open questions

| # | Question | Owner | Blocking |
|---|----------|-------|----------|
| Q1 | Adopt, map, or co-design with JFrog agentic-process-evidence? (OD-1) | Maintainers | Schema v1.0 |
| Q2 | Who has authority to mark ADRs Accepted? (OD-6) | Maintainers | M0 |
| Q3 | Streamlit or static bundle viewer? (OD-2) | Contributors | M8 |
| Q4 | Default G-TIME-001 skew tolerance — 5s reasonable? This compares one record's own two timestamps (`event_time` and `collected_at`). Ordering two sources' event times is a separate question, ADR-0020 (#79, proposed). | Contributors | M3 |
| Q5 | Should `side_effect` classification be in the descriptor, the invocation, or both? | Contributors | M3 |
| Q6 | Define an "influence evidence ladder": levels between "B followed A" and "A caused B" (temporal only, same trace, asserted `caused_by`, observed data flow, verified), so S2 can't be read as a causal claim. Fits inside the four claim statuses or needs an ADR? Research input: [Influence evidence classes](docs/research/influence-evidence-ladder.md) (#39, #23) proposes that it fits the four statuses, that `caused_by` stays a plain list of record IDs for asserted attribution, and that `data.flow` carries observed lineage. Not yet a decision; final statuses depend on ADR-0015 (#42). | Maintainers | M1 schema for `caused_by`, M3 S2 |
| Q7 | Move ADRs to `docs/adr/NNNN-*.md` now (one file per ADR, easier review) or at ~20 ADRs as OD-6 suggests? | Maintainers | No |

## 5. Session log

Append one entry per working session. Newest first.

| Date | Who | What changed | Next |
|------|-----|-------------|------|
| 2026-12-31 | flying-coyote | Rebased `docs/integration/otel-genai-semantic-conventions.md` (#82, #83) onto `main` with verified commit signature; no schema change | Re-pin when conventions stabilize (ADR-0012); update Pending upstream rows when #844 merges or closes |
| 2026-12-22 | flying-coyote | `docs/integration/otel-genai-semantic-conventions.md` (#82): `invocation_id` rows for `tool.invocation`, `tool.result` and `authz.decision` follow the M2 correlation contract (minted by the caller; `gen_ai.tool.call.id` and `jsonrpc.request.id` are correlation hints only, and the gap fires when `invocation_id` is absent); one sentence on why the page pins `main` at `6af16dc` rather than release `v0.1.0`; README M4 status line; no schema change | Re-pin when the conventions stabilize (ADR-0012) |
| 2026-12-19 | flying-coyote | `docs/integration/otel-genai-semantic-conventions.md` (#82): re-pinned to `semantic-conventions-genai@6af16dc`; `*_ref` storage URIs (upstream #704) fill no digest field and are not kept; provisional "Pending upstream" section for the authorization-decision event in open upstream PR #844, with disclosure; no schema change | Drop or confirm the Pending upstream rows when #844 merges or closes |
| 2026-12-18 | flying-coyote | `docs/integration/otel-genai-semantic-conventions.md` (#82, scoped in #34): OTel GenAI and MCP attributes mapped to v0.1 record fields, field names only, pinned to `semantic-conventions-genai@be91a29`; `descriptor_digest`, `side_effect` and `caused_by` marked provisional; spans map to `asserted` records; index line in `README.md`; M5 mapping-doc item ticked; no schema change | Re-pin when the conventions stabilize (ADR-0012); revisit the provisional rows after ADR-0016, Q5 and #23 settle |
| 2026-12-23 | jonodalen | Research write-up `docs/research/trust-vocabulary-crosswalk.md` (#34) and index line in `docs/research/README.md`: our trust levels and claim statuses set against the vocabularies of AAT, Brömme, APE, ACS, AMEP, SLSA, in-toto, PROV-DM and the contributor inputs on #34, with the governing principle that an external result is related to a claim status only after the proposition, its evidence requirements and the scope of the check are named; contributor classifications kept in their own column; proposed glossary "Not to be confused with" lines (§5) and proposed handling of unmapped outcome words (§6, input for #6); worked examples in §7, including @ntekno-labs's healthcare AI example; research draft, no schema or milestone change | Maintainer review; §5 lines into `docs/glossary.md` if adopted; corrections from row owners as follow-up PRs (§9) |
| 2026-12-22 | AngeYobo | ADR-0017 open point (i) in `DECISIONS.md`, proposed: subject kinds `decision:<decision_id>` for refusal claims and `interval:<label>` after the invocation key for the interval claim, next to ADR-0018's `invocation:`, `doc:`, `tool:` and `run`; `decision_id` added to the `authz.decision` allowlist row as proposed; acceptance vector with two refusals on one call. No schema files changed and no milestone state change | Settle (i), or the rank alternative, before ADR-0017 is accepted; the schema PR adds `decision_id` and the declared interval with the evaluators that need them (ADR-0018 clause 3) |
| 2026-12-22 | AngeYobo | HANDOFF Q4 row: states that Q4 compares one record's own two timestamps and points cross-source ordering to ADR-0020 (#79), so answering Q4 does not read as settling it (#21). No milestone state change | Q4 at M3; ADR-0020 review |
| 2026-12-21 | syedDS | Milestones refined after reviewing agent-strace, raven-1, TEE inference and trace-evidence articles (§2): reported success is not outcome (M3); tamper tests and outside-reader check (M4); session import, declared capture limits and no silent fallback (M6); S5 clean exit with zero tests (M7); shareable export (M8). TEE and LLM evaluators added as candidates only. No implementation change | Settle OD-6 (#32), #33 and OD-1; open the S5 scenario proposal |
| 2026-12-21 | syedDS | Milestones replanned (§2): correlation contract and tool boundary added to M2; M4 is now the v0.1.0 release, with a command-line report; new M5 (handoff identity) and M6 (local MCP) for v0.2.0, M7 (other tool types) for v0.3.0; API, UI and Docker Compose moved to M8. §3 rewritten. No implementation change | Settle OD-6 (#32) and #33; open the correlation contract ADR and the S4 scenario proposal |
| 2026-12-19 | syedDS | `schemas/evidence/v0.1/bundle-manifest.schema.json` (#37): `integrity` is the constant `sha256-manifest` (EV-7, ADR-0009); `scenario`, `variant` and `seed` are required (DT-1); `files` is exactly `claims.json`, `expected.json`, `gaps.json`, `records.jsonl` in path order (DT-3) with flat, traversal-safe names (SE-5) and bare lowercase SHA-256 hex; line breaks rejected in every pattern-checked string. Tests in `tests/schema/test_bundle_manifest_schema.py` with a valid fixture. `gap` and `claim` schemas still open, so M1 is not complete | Pydantic mirror of the manifest with parity tests (ADR-0003); bundle writer and `ae verify` checking the manifest against `SHA256SUMS` in M4 |
| 2026-12-17 | kylordstudios | `schemas/evidence/v0.1/gap.schema.json` (#38): the ARCHITECTURE §3.3 Gap with `schema_version` const `0.1.0`, `rule_id` pattern `^G-[A-Z]+-[0-9]{3}$` with line breaks rejected as in `utcTimestamp`, `subject_record_ids` unique and allowed to be empty, `severity` `high` or `low`, no `trust`, and a description stating that gaps are analyzer output only and are never ingested from emitters, with enforcement of the ingestion rejection deferred to recorder ingestion (#33). `high` blocks a security conclusion and `low` degrades it (ARCHITECTURE §3.3). Under ADR-0015 clause 5 (Proposed), `high` is the blocking Gap. Fixtures in `tests/schema/fixtures/gap/valid/` and `invalid/` with `tests/schema/test_gap_schema.py`, including a test that the record schema rejects a gap. ARCHITECTURE §3.3 and the schema README updated. No pydantic model and no milestone state change | Gap pydantic model under EN-2; subject keys for gaps about something with no record remain an open architectural question (ADR-0018 clause 3; not the same as ADR-0017 open point (i) in open PR #75, which covers refusal and interval claim subject keys; decide before M3); extra fields for proposed rules (#53) |
| 2026-12-17 | syedDS, WadekarPrashant | `ae inspect` (#68): command, strict record loading and tests from #70 (syedDS) and #65 (YuvrajVerma09arch); this entry, the current-state lines above, the README status line, the CONTRIBUTING note on runnable commands, and the `--help` exit-code text. ADR-0019 (#69) states its input, output sections and exit codes. Not a milestone item: added ahead of M2, no milestone state change | Maintainer review of ADR-0019 (#69); `ae run` in M2; #67 invocation groups in `inspect` once they land |
| 2026-12-16 | stafordtituss | Research write-up `docs/research/g-time-002-cases-from-an-external-verifier.md` (#53, #21) and index line in `docs/research/README.md`: seven scenario D1 cases (`declared` bounds, `default` bound within and beyond reach, `assumed`, three status-freshness cases), each with the C-D-02 status #53 expects next to one external verifier's result (AMEP suite v0.3.20, pinned at `stafordtituss/amep@065dbe6`); six match, and `assumed` differs by design (§3.2); names follow #53's body (`basis`, G-TIME-002 reasons, `subject`/`reference`, `subject_after_reference`); a consistency check, not independent; no schema or milestone change | The ADR for #53 (status Proposed, v0.2, with #21); move the cases into D1 fixtures once D's schema request lands |
| 2026-12-07 | AngeYobo | ADR-0018 in `DECISIONS.md`, status Proposed, target M3: defines evaluator, claim and built-in claim; evaluated claims come from `scenario.yaml` plus built-in claims, each identified by `claim_id` plus its subject key (`invocation:`, `doc:`, `tool:` or `run`), stable across variants; `expected.yaml` stays the oracle with a two-way check; amends ADR-0005; split out of #48 at the maintainer's request. No schema files changed and no milestone state change. | Built-in claim list fixed in M3 with a test each; ARCHITECTURE §2 `analyze/` row once accepted; S1–S3 `scenario.yaml` declare C-S2-01, C-S2-02 and C-S3-01 when their fixtures are written; #48 cites ADR-0018. |
| 2026-12-06 | sandeep-dhuri | Research write-up `docs/research/attempt-arrival-and-action-at-a-boundary.md` (#24), index line in `docs/research/README.md` and research line in `README.md`. No milestone state change | #26 and ADR-0017 (#48) for the `tool.dispatch` and `effect.observation` candidates, #6 for claims on asserted records, and the dropped-events scenario candidate after v0.1 (section 4 of the write-up) |
| 2026-12-06 | KainanYuval, carmithersh, AngeYobo | `docs/integration/agentic-process-evidence.md` (#14) and index line in `README.md`: APE statements, timelines and session logs mapped to v0.1 records, with sections on attempted vs dispatched `preToolUse` and agent outcome statements; records carry digests and references, not session content (AGENTS.md §2.8, ADR-0011); APE specs linked at `jfrog/agentic-process-evidence@134783d`, not vendored; example marked provisional; OD-1 (Q1) still open; no schema or milestone change | OD-1 decision (Q1); link ADR-0017 (#48) in place of #47 for dispatch; re-check the example against the record schema in #43 (`args_digest`, `side_effect`, `session_id`) |
| 2026-12-06 | Mayur021 | ADR-0016 in `DECISIONS.md` (#4), status Proposed: `descriptor_digest` becomes an object carrying a profile, a pin and an observation compare only under equal profile and revision, comparison uses every comparable candidate where several exist, a mismatch with no comparable candidate is the new gap `G-DESC-004` which takes precedence over `G-DESC-002`, equal profiles and complete listings with differing values keep `contradicted`, `agentic-evidence/1` is defined over the complete descriptor as received, `not_digestible` is kept with its revision and `not_observed` dropped, plus minimal capture conditions; no schema files touched and no milestone state change | The M1 schema change, the #29 examples moved to the object shape, an S3 variant with mismatched profiles expecting `G-DESC-004`, and one with a comparable and an incomparable candidate together expecting `contradicted` |
| 2026-12-05 | syedDS | HANDOFF Q6 and glossary "Influence" entry point to `docs/research/influence-evidence-ladder.md` (#39, #23); Q6 stays open for a maintainer decision; no milestone state change | Decide Q6 alongside ADR-0015 (#42); `caused_by` shape in the M1 schema (#43) |
| 2026-12-04 | AngeYobo | ADR-0017 in `DECISIONS.md` (#26), status Proposed, target v0.2: separates attempt, dispatch, receipt and effect. Adds `replay_rejected` with `original_invocation_id`, `tool.dispatch` with optional `decision_ref` and `cause`, and `effect.observation` with recorder-stamped `observation_basis` (`observes: state \| occurrences`), invocation-bound `binding`, `checked`, and a closed-window condition for `absent`. Amends ADR-0004 and defines four per-claim gap rules, evidence selectors and allowlist rows under ADR-0015, and twelve acceptance cases. Which claims are evaluated follows ADR-0018. No schema files changed and no milestone state change. | Resolve the effect-read channel (a) and the refusal shape (h). Acceptance depends on the decision-link binding in #33 and OD-6 (#32). After v0.1.0: schema and example records for both kinds, and the #21 schema change request for scenario D. |
| 2026-12-03 | YuvrajVerma09arch | Review follow ups on #43: `record_digest` hashes the parsed record as received, so an explicit empty list differs from an absent field; channel now determines trust, interception is restricted to recorder-tap, source components are validated, and negative fixtures cover the combinations listed as absent in examples/README.md; hand written `record.schema.json` (draft 2020-12, URN id, local refs only) replaces the generated-schema test with two-way parity; ADR-0003 status note removed | `gap`/`claim`/`bundle-manifest` schemas, DT-3 canonical form, ADR-0015 verifying payload shape, GitHub signing key registration |
| 2026-12-02 | YuvrajVerma09arch | Pydantic v2 record models in `src/agentic_evidence/model/record.py` mirroring §3.1 and §3.2 (strict, `extra="forbid"`), a canonical serializer and `record_digest` that reproduces the digests the examples carry, and `tests/schema/` parity tests: all 19 examples construct, digest match, kind and payload agree, and tampered copies are rejected; `jsonschema` added as a dev dependency and `pydantic` as the first runtime dependency (EN-6). JSON Schema files are still pending, so M1 is not complete | `record` JSON Schema, then `gap`/`claim`/`bundle-manifest` schemas and models; hypothesis round-trip |
| 2026-11-30 | paolocostanzo | ADR-0015 in `DECISIONS.md` (#6), status Proposed: declared provenance for envelope fields, payload fields may not differ from the record's trust (per-kind, per-channel allowlist in M1), verifying records name the fields they checked and do not count as records of their kind, carrying elements with the fail-closed default and the comparison check, redefined claim-status semantics; no schema files touched and no milestone state change | ARCHITECTURE §3–§7 and glossary once ADR-0015 and ADR-0016 (#41) are both merged; allowlist entries and verifying-record fields in the M1 schema; expected statuses in #21 and #2 re-checked against clause 5 |

| 2026-11-29 | jacob-git | Research write-up `docs/research/influence-evidence-ladder.md` (#23, HANDOFF Q6) and index line in `docs/research/README.md`; no milestone state change | Maintainer updates HANDOFF Q6 and `docs/glossary.md`; M1 schema PR for `caused_by`; S2 spec issue |
| 2026-11-28 | rahulsjha | Research write-up `docs/research/acs-mapping.md` (#15): ACS v0.1.0 outputs mapped to v0.1 record kinds, trust per record, gaps, questions for the ACS maintainers; index line in `docs/research/README.md`; no milestone state change | Schema-change issue for `modify`/`ask`/decision-failure representation; ADR naming ACS as a source when OD-5 is taken up |
| 2026-11-28 | AngeYobo | Example records for every §3.2 kind in `schemas/evidence/v0.1/examples/` (#27): 19 files from one synthetic run, coverage table kind × channel × trust, five open questions on §3; no schema yet, so M1 is not complete | M1 schemas validate the examples; answers to the open questions in #27 |
| 2026-11-16 | lokeshramchand-ctrl | Doc-link test now checks titled, `<angle>`, and reference-style links, and fails on link syntax it can't parse instead of skipping it (issue #12); regression tests added | Maintainer review of the PR; separate issue for heading-anchor edge cases (`_emphasis_`, blockquoted headings) once GitHub's ids are confirmed |
| 2026-11-14 | paolocostanzo | Research write-up `docs/research/mcp-approval-binding-and-digest-provenance.md` (#5 points 2 and 3) and index line in `docs/research/README.md`; no milestone state change | #6 ADR; S2/S3 specs issue; #4 for digest bytes |
| 2026-11-08 | Claude Code (with SyedDS) | M0 governance docs, issue forms, PR template, CODEOWNERS, empty package, CI + secret scan + Dependabot, doc-link test; target directory layout with milestone placeholders; CLAUDE.md made local-only (git-ignored); removed redundant GETTING_STARTED.md and ROADMAP.md | PR + maintainer settings, issue #1 reply |
| 2026-11-06 | - | Added CLAUDE.md, CONSTRAINTS.md, ARCHITECTURE.md, DECISIONS.md, HANDOFF.md; revised README.md | M0 review |
