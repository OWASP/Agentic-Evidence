# HANDOFF.md

The live state of the project. Whoever picks this up next — human or agent — starts here. **Update this file in every PR that changes project state.**

_Last updated: 2026-12-17_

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

Work strictly in order. Don't start a milestone until the previous one's acceptance criteria pass.

### M0 — Repo hygiene and governance
- [ ] Maintainer review of `DECISIONS.md`; mark accepted ADRs.
- [x] `SECURITY.md` (private vulnerability reporting via GitHub), `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` (OWASP), `CODEOWNERS`.
- [x] Issue templates: bug, scenario proposal, gap-rule proposal, schema change (plus research).
- [x] README/FAQ links resolve (old `GETTING_STARTED.md` folded into `CONTRIBUTING.md`; recreated in M5).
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

### M2 — Deterministic core + S1
- [ ] `clock.py`, `ids.py`, lint ban on nondeterministic calls.
- [ ] `sim/` stub agent, mock tools, retriever, PDP; scenario loader.
- [ ] `telemetry/` with deterministic OTel IdGenerator; in-memory exporter in tests.
- [ ] `recorder/` (validation, limits, trust assignment), `store/` (SQLite insert-only).
- [ ] `s1-benign` with variants `full`, `runtime-only`.
- [ ] `ae run`.

**Accept when:** running S1 twice with the same seed yields byte-identical `records.jsonl`; a record with an invalid schema is rejected and counted; `runtime-only` records are all `asserted`.

### M3 — Correlation, gap rules, claims, S2, S3
- [ ] `correlate/` graph from explicit fields only.
- [ ] All v0.1 gap rules (ARCHITECTURE §6) with positive/negative tests.
- [ ] Claim evaluators: authorization, influence, descriptor-identity, outcome.
- [ ] `s2-retrieval-poisoning` (3 variants), `s3-descriptor-modification` (3 variants), each with `expected.yaml`.
- [ ] `ae analyze`.

**Accept when:** every variant's gaps and claim statuses match `expected.yaml` exactly; no code path emits "detected".

### M4 — Bundle, API, UI
- [ ] Deterministic bundle export + `ae verify` (recompute, revalidate, re-analyze).
- [ ] Import hardening (SE-5) with zip-slip/zip-bomb tests.
- [ ] FastAPI read-only API on 127.0.0.1.
- [ ] Streamlit UI: run list, timeline (collected_at / event_time toggle), event detail (escaped), correlation graph, gaps, claims with supporting/contradicting records.
- [ ] Decide OD-2.

**Accept when:** golden bundles for all 8 variants committed and verified in CI; UI renders a payload containing `<script>` and Markdown as literal text (test).

### M5 — Packaging and v0.1.0 release
- [ ] `deploy/docker-compose.yaml` (app, UI, optional local OTel Collector).
- [ ] `GETTING_STARTED.md` with a 5-minute walkthrough of S2 `no-influence-link`.
- [ ] Mapping doc: evidence fields ↔ OTel GenAI semantic conventions (ADR-0012).
- [ ] CycloneDX SBOM attached to release; tag `v0.1.0`.

**Accept when:** a new contributor can go from clone to viewing S2 gaps in the UI in under 10 minutes using only `GETTING_STARTED.md`.

### After v0.1 (candidates, not committed)

Each needs its own issue or ADR:

- OTLP and log ingestion adapters, where lossy mappings become gaps and ingested records default to `asserted` (OD-5).
- Signing and attestation of records or bundles (OD-3).
- Scenarios that test the project's own claims: evidence tampering, dropped events, out-of-order events.
- Further scenarios: identity/delegation misuse, memory poisoning, MCP tool rug-pull, authorization bypass.
- A published findings report on which evidence was and wasn't sufficient, per scenario.

## 3. Next action (start here)

**M0, remaining:** open a PR from `m0/repo-hygiene` and get CI green on GitHub; a maintainer reviews `DECISIONS.md`, responds to issue #1, and applies the repo settings listed in the M0 checklist.
M1 schema work can start in parallel, because schema 0.x is explicitly unstable, but don't publish anything as "v1" until OD-1 is resolved.

## 4. Open questions

| # | Question | Owner | Blocking |
|---|----------|-------|----------|
| Q1 | Adopt, map, or co-design with JFrog agentic-process-evidence? (OD-1) | Maintainers | Schema v1.0 |
| Q2 | Who has authority to mark ADRs Accepted? (OD-6) | Maintainers | M0 |
| Q3 | Streamlit or static bundle viewer? (OD-2) | Contributors | M4 |
| Q4 | Default G-TIME-001 skew tolerance — 5s reasonable? | Contributors | M3 |
| Q5 | Should `side_effect` classification be in the descriptor, the invocation, or both? | Contributors | M3 |
| Q6 | Define an "influence evidence ladder": levels between "B followed A" and "A caused B" (temporal only, same trace, asserted `caused_by`, observed data flow, verified), so S2 can't be read as a causal claim. Fits inside the four claim statuses or needs an ADR? Research input: [Influence evidence classes](docs/research/influence-evidence-ladder.md) (#39, #23) proposes that it fits the four statuses, that `caused_by` stays a plain list of record IDs for asserted attribution, and that `data.flow` carries observed lineage. Not yet a decision; final statuses depend on ADR-0015 (#42). | Maintainers | M1 schema for `caused_by`, M3 S2 |
| Q7 | Move ADRs to `docs/adr/NNNN-*.md` now (one file per ADR, easier review) or at ~20 ADRs as OD-6 suggests? | Maintainers | No |

## 5. Session log

Append one entry per working session. Newest first.

| Date | Who | What changed | Next |
|------|-----|-------------|------|
| 2026-12-17 | kylordstudios | `schemas/evidence/v0.1/gap.schema.json` (#38): the ARCHITECTURE §3.3 Gap with `schema_version` const `0.1.0`, `rule_id` pattern `^G-[A-Z]+-[0-9]{3}$` with line breaks rejected as in `utcTimestamp`, `subject_record_ids` unique and allowed to be empty, `severity` `high` or `low`, no `trust`, and a description stating that gaps are analyzer output only and are never ingested from emitters, with enforcement of the ingestion rejection deferred to recorder ingestion (#33). `high` blocks a security conclusion and `low` degrades it (ARCHITECTURE §3.3). Under ADR-0015 clause 5 (Proposed), `high` is the blocking Gap. Fixtures in `tests/schema/fixtures/gap/valid/` and `invalid/` with `tests/schema/test_gap_schema.py`, including a test that the record schema rejects a gap. ARCHITECTURE §3.3 and the schema README updated. No pydantic model and no milestone state change | Gap pydantic model under EN-2; subject keys for gaps about something with no record remain an open architectural question (ADR-0018 clause 3; not the same as ADR-0017 open point (i) in open PR #75, which covers refusal and interval claim subject keys; decide before M3); extra fields for proposed rules (#53) |
| 2026-12-19 | syedDS | `schemas/evidence/v0.1/bundle-manifest.schema.json` (#37): `integrity` is the constant `sha256-manifest` (EV-7, ADR-0009); `scenario`, `variant` and `seed` are required (DT-1); `files` is exactly `claims.json`, `expected.json`, `gaps.json`, `records.jsonl` in path order (DT-3) with flat, traversal-safe names (SE-5) and bare lowercase SHA-256 hex; line breaks rejected in every pattern-checked string. Tests in `tests/schema/test_bundle_manifest_schema.py` with a valid fixture. `gap` and `claim` schemas still open, so M1 is not complete | Pydantic mirror of the manifest with parity tests (ADR-0003); bundle writer and `ae verify` checking the manifest against `SHA256SUMS` in M4 |
| 2026-12-17 | syedDS, WadekarPrashant | `ae inspect` (#68): command, strict record loading and tests from #70 (syedDS) and #65 (YuvrajVerma09arch); this entry, the current-state lines above, the README status line, the CONTRIBUTING note on runnable commands, and the `--help` exit-code text. ADR-0019 (#69) states its input, output sections and exit codes. Not a milestone item: added ahead of M2, no milestone state change | Maintainer review of ADR-0019 (#69); `ae run` in M2; #67 invocation groups in `inspect` once they land |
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
