# Agentic Evidence

## Security Evidence and Observability for Agentic AI

**Agentic Evidence** is an OWASP open-source reference project exploring how to collect, correlate, and evaluate security evidence for agentic AI execution.

Agent observability can show that an event was logged. A security investigation needs to establish what happened, which identities and permissions were involved, what inputs influenced the action, which policy decisions were made, and what conclusions the available evidence actually supports.

Agentic Evidence focuses on **evidence sufficiency, execution reconstruction, and security investigation**. It complements agent security taxonomies and testing projects rather than duplicating them.

> **Project status:** Incubation. The v0.1 record schema, the v0.1 gap schema, the v0.1 bundle manifest schema, and a first read-only command, `ae inspect`, exist today. There is no recorder, scenario runner, gap rule, or claim evaluator yet, so the project can show what a set of records contains, but not yet which conclusions they support. Everything else described here is the intended MVP, documented as **Proposed** decisions that may change. See [Current status](#current-status).

## Goals

- Reconstruct agent executions from correlated execution and security events.
- Connect actions to identities, inputs, retrieved content, tool calls, authorization decisions, and outcomes.
- Make evidence provenance and evidence gaps visible to investigators.
- Demonstrate what can and cannot be concluded from collected evidence.
- Provide deterministic, repeatable scenarios that contributors can run locally.
- Publish an extensible evidence taxonomy and practical guidance for security practitioners.

## Try it

`ae inspect` reads the evidence records of one run and reports what they contain. You need Git and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/OWASP/Agentic-Evidence
cd Agentic-Evidence
make setup    # without make: uv sync --frozen
uv run ae inspect schemas/evidence/v0.1/examples/
```

The input is a `.jsonl` file (one record per line) or a folder of `.json` files. The report has a timeline, trust counts, records grouped by invocation, and any problems found. Part of the output for the 19 synthetic example records:

```text
Run
  run_id:            run_ex_0001
  records read:      19
  records rejected:  0

Trust (as written in the records; this tool can't check who set it)
  asserted:  11
  observed:  6
  verified:  2

Not evaluated
  Gaps and claims are not evaluated by this version.
```

| Exit code | Meaning |
|---|---|
| 0 | Every record was accepted and the report lists no problems |
| 1 | The report lists problems, such as a rejected record or a digest mismatch |
| 2 | The input can't be used (for example, the path is missing, holds no records, or mixes records from more than one run), so there is no report |

**What it can't tell you:**

- It shows the trust level written in each record. It can't check who set it.
- A digest mismatch means the content doesn't match its digest, not that someone tampered with it. A match doesn't show who wrote the record.

## Current status

_Last reviewed: 2026-12-30._ [HANDOFF.md](HANDOFF.md) is the authoritative, per-PR record of project state.

| Milestone | Scope | Status |
|---|---|---|
| **M0** Repo hygiene and governance | Governance docs, issue forms, CI, secret scanning, Dependabot, doc-link test | Mostly done. The maintainer still has to set ADR statuses and repo settings |
| **M1** Schema v0.1 and models | `record`, `gap`, `claim`, `bundle-manifest` schemas; pydantic models; canonical serializer | In progress. Done: `record` schema, its pydantic models, 19 example records, parity and digest tests, `gap` schema, `bundle-manifest` schema, CI on Linux and macOS |
| **M2** Deterministic core, correlation contract, S1 | Clock, IDs, stub agent, recorder, store, S1; a tool boundary interface with a mock tool, and explicit invocation linking across it | Nothing merged yet. The channel rules the recorder needs are in ADR-0022 (Proposed); [#33](https://github.com/OWASP/Agentic-Evidence/issues/33) stays open until it is accepted |
| **M3** Correlation, gap rules, claims, S2/S3 | Gap rules, claim evaluators, S2 and S3 | Nothing merged yet |
| **M4** Reconstruct, bundle, v0.1.0 release | `ae reconstruct` report, evidence bundle, `verify`, getting-started walkthrough, OTel GenAI mapping, SBOM | Not started. The bundle manifest schema exists (M1); nothing writes or verifies a bundle yet |

**Pull requests needed to close each milestone** (v0.1.0 is M0 to M4). A number in brackets is the issue a PR addresses. "No issue yet" means none was found: open one before starting work. Merging these is necessary but may not be sufficient; the acceptance criteria are in [HANDOFF.md](HANDOFF.md).

| Milestone | Open now | Still to be opened |
|---|---|---|
| **M0** | None | ADR statuses and the ADR acceptance rule (OD-6) in `DECISIONS.md` (no issue yet). Repo settings are changed outside pull requests |
| **M1** | [#93](https://github.com/OWASP/Agentic-Evidence/pull/93) schema versioning ([#35](https://github.com/OWASP/Agentic-Evidence/issues/35)); [#128](https://github.com/OWASP/Agentic-Evidence/pull/128) `gap` model ([#89](https://github.com/OWASP/Agentic-Evidence/issues/89)); [#127](https://github.com/OWASP/Agentic-Evidence/pull/127) `bundle-manifest` model | `claim` schema and model (no issue yet); ADR-0015 and ADR-0016 applied to the record schema (no issue yet); final canonical number format (no issue yet); round-trip test ([#123](https://github.com/OWASP/Agentic-Evidence/issues/123)); `make schema-check` (no issue yet) |
| **M2** | [#110](https://github.com/OWASP/Agentic-Evidence/pull/110) clock and IDs ([#101](https://github.com/OWASP/Agentic-Evidence/issues/101)); [#116](https://github.com/OWASP/Agentic-Evidence/pull/116) `scenario.yaml` format ([#103](https://github.com/OWASP/Agentic-Evidence/issues/103)) | Correlation contract ADR ([#102](https://github.com/OWASP/Agentic-Evidence/issues/102)); scenario loader, then scripted agent, mocks and tool boundary ([#103](https://github.com/OWASP/Agentic-Evidence/issues/103)); ADR-0022 marked Accepted ([#33](https://github.com/OWASP/Agentic-Evidence/issues/33)); telemetry IDs, recorder, store (no issue yet); S1 and `ae run` (no issue yet; determinism check in [#124](https://github.com/OWASP/Agentic-Evidence/issues/124)) |
| **M3** | [#114](https://github.com/OWASP/Agentic-Evidence/pull/114) record linking ([#67](https://github.com/OWASP/Agentic-Evidence/issues/67)); [#112](https://github.com/OWASP/Agentic-Evidence/pull/112) draft claim evaluator ([#105](https://github.com/OWASP/Agentic-Evidence/issues/105)), needs the M1 `claim` schema | Execution graph ([#104](https://github.com/OWASP/Agentic-Evidence/issues/104)); v0.1 gap rules (no issue yet); influence and descriptor-identity evaluators (no issue yet); S2 and S3 with expected results (no issue yet); `ae analyze` ([#106](https://github.com/OWASP/Agentic-Evidence/issues/106)) |
| **M4** | [#83](https://github.com/OWASP/Agentic-Evidence/pull/83) OTel GenAI mapping ([#82](https://github.com/OWASP/Agentic-Evidence/issues/82)) | `ae reconstruct` ([#107](https://github.com/OWASP/Agentic-Evidence/issues/107)); deterministic bundles ([#108](https://github.com/OWASP/Agentic-Evidence/issues/108)); `ae verify` and tamper tests ([#109](https://github.com/OWASP/Agentic-Evidence/issues/109)); import hardening (no issue yet); `GETTING_STARTED.md` (no issue yet); SBOM and `v0.1.0` release (no issue yet) |

**Planned after v0.1.0 (not started; each needs its own issue or ADR):**

| Milestone | Release | Scope |
|---|---|---|
| **M5** Identity across a handoff | v0.2.0 | Synthetic scenario S4: two agents share one tool credential across a handoff. Handoff and credential evidence, agent identity model (OD-4), dispatch and effect evidence (ADR-0017) |
| **M6** Session import and local MCP adapter | v0.2.0 | One offline importer for recorded agent sessions; the S4 variants over a real local MCP server and downstream API, with a scripted client and no live LLM (OD-5) |
| **M7** Other tool types | v0.3.0 | Skills, in-process function tools, direct HTTP APIs, provider-hosted tools; synthetic scenario S5, a test command that exits cleanly but runs zero tests; a table of what each adapter can and can't observe |
| **M8** API, UI, Docker Compose | v0.3.0 | Read-only API, investigation UI (OD-2), shareable export, local deployment |

`ae inspect` was added ahead of M2 because it only reads records. Its input, output, and exit codes are set out in ADR-0019, which is Proposed like every other ADR, so they may still change.

All architecture decisions in [DECISIONS.md](DECISIONS.md) (ADR-0001 to ADR-0020, ADR-0022 and ADR-0027) are currently **Proposed**; none is accepted yet. Merging an ADR as Proposed does not mean it is accepted. The record schema doesn't yet apply ADR-0015 and ADR-0016; the [schema README](schemas/evidence/v0.1/README.md#known-differences-from-the-proposed-adrs) lists the differences.

**Research published so far** ([docs/research/](docs/research/README.md)):

- MCP tool approval binding and invocation digest provenance.
- Authorization-to-outcome scenarios checked through an external verifier.
- Influence evidence classes for `caused_by`, `data.flow`, and S2.
- Mapping of OWASP Agent Control Standard (ACS) decisions to evidence records.
- Attempt, arrival and action at a boundary, one worked example from an agent study.
- Identity and request linkage in agent handoffs: who actually replied.
- Bound provenance, reach, and status freshness for event ordering: G-TIME-002 cases from an external verifier.
- Crosswalk of our trust levels and claim statuses against other agent-evidence vocabularies.

Research write-ups inform schema and scenario decisions. They are not decisions or implemented capabilities. More are in review as pull requests ([#86](https://github.com/OWASP/Agentic-Evidence/pull/86), [#91](https://github.com/OWASP/Agentic-Evidence/pull/91), [#130](https://github.com/OWASP/Agentic-Evidence/pull/130), [#131](https://github.com/OWASP/Agentic-Evidence/pull/131), [#133](https://github.com/OWASP/Agentic-Evidence/pull/133)) and are not part of the project until merged.

## Initial Scenarios (v0.1)

1. **Benign execution:** Establish a baseline for a normal agent workflow.
2. **Retrieval poisoning:** Demonstrate how retrieved content can influence an agent action and whether the evidence captures that relationship.
3. **Tool descriptor modification:** Evaluate whether the evidence can establish which tool descriptor was observed or used and whether modifications are detectable.

Each scenario has **variants that change which evidence is emitted, not what the agent does**: the same execution, recorded differently, supports different conclusions. Scenarios are deterministic and use synthetic data. The project must not claim that an attack is detectable unless the implementation and tests support that claim.

**After v0.1 (candidates, not committed):** identity and shared credentials across an agent handoff (M5), authorization-to-outcome, decision vs. dispatch vs. effect ([#2](https://github.com/OWASP/Agentic-Evidence/issues/2), [#26](https://github.com/OWASP/Agentic-Evidence/issues/26)), authority withdrawn before an effect ([#21](https://github.com/OWASP/Agentic-Evidence/issues/21)), MCP tool definition changed after approval ([#20](https://github.com/OWASP/Agentic-Evidence/issues/20)), authorization outcomes beyond allow and deny ([#30](https://github.com/OWASP/Agentic-Evidence/issues/30)), and what an externally signed human approval can establish ([#74](https://github.com/OWASP/Agentic-Evidence/issues/74)). Each needs schema changes that are still under discussion.

## How the project reasons about evidence

These are the core concepts of the proposed model. See [ARCHITECTURE.md §4](ARCHITECTURE.md#4-trust-model) and the [Glossary](docs/glossary.md).

- **Trust is assigned by the recorder, from the channel a record arrived on, never by the emitter.**
  - `asserted`: a component's statement about itself (logs, self-reports).
  - `observed`: the recorder saw the bytes at an interception point it controls.
  - `verified`: checked against an independent reference.
- **Missing evidence is a Gap, not a record.** A gap names the conclusion it blocks.
- **Every claim gets exactly one status:** `supported`, `supported_by_assertion_only`, `contradicted`, or `insufficient_evidence`. There are no confidence scores.
- **Correlation comes only from explicit fields,** never from timing or proximity. Correlation is not causation.

## Intended MVP

The first release is planned as a local reference application featuring:

- A deterministic scenario runner with a scripted stub agent (no live LLM).
- A versioned JSON evidence schema.
- OpenTelemetry for execution telemetry and correlation.
- An evidence recorder and a local, append-only evidence store.
- A command-line investigation report with execution timelines, event details, evidence gaps, and claims.
- Exportable evidence bundles with a SHA-256 manifest. These bundles are tamper-evident against accidental change only; they are not signed.
- Automated tests and contributor documentation.

A read-only API, an investigation UI, and Docker Compose are planned after v0.1.0 (M8).

### Proposed Technology Stack

| Component | Proposed choice | Decision |
|---|---|---|
| Language | Python 3.12 | ADR-0001 |
| Evidence format | Versioned JSON; JSON Schema (draft 2020-12) is the canonical contract, pydantic mirrors it | ADR-0003 |
| Telemetry | OpenTelemetry as the correlation transport, not the evidence store | ADR-0002, ADR-0012 |
| Command line | Typer, as `ae` | ADR-0014 |
| Local storage | SQLite (append-only) plus deterministic zip bundles | ADR-0008 |
| API | FastAPI, read-only, bound to loopback | ADR-0010; M8 |
| Investigation UI | Streamlit or a static bundle viewer | Open (OD-2); M8 |
| Local deployment | Docker Compose | M8 |
| Testing | pytest, schema validation, golden-bundle tests | — |
| Continuous integration | GitHub Actions (ruff, mypy, pytest, secret scanning) | In place |

All ADRs are **Proposed**. A change to the schema, trust model, determinism, storage format, or a public CLI/API needs an ADR in [DECISIONS.md](DECISIONS.md) before code.

## What This Project Is Not

The initial release is not intended to be:

- A production SIEM or general-purpose observability platform.
- An agent runtime, model provider, or autonomous response engine.
- A guarantee that an agent is safe or that recorded evidence is truthful.
- A replacement for authorization enforcement, runtime security controls, or incident response.
- Dependent on a live LLM, Kubernetes, or cloud infrastructure.
- A signing or attestation system. Signed evidence is deferred (OD-3).

**Telemetry is not proof by itself.** Events may be missing, incorrectly correlated, or generated by a compromised component. The application must distinguish observed records, component assertions, independently verified evidence, and unknowns.

## Conceptual Workflow

This is the intended end-to-end workflow. Today, only part of step 5 works: `ae inspect` shows the timeline of records that already exist.

1. Run a deterministic scenario.
2. Generate execution and security events.
3. Correlate events with an agent run and trace context.
4. Validate event structures, assign trust from the arrival channel, and record provenance.
5. Inspect execution timelines, authorization decisions, outcomes, evidence gaps, and claim statuses.
6. Export the evidence bundle and compare it with the expected scenario findings.

## Repository Documentation

- [Contributing](CONTRIBUTING.md): Contribution tracks, checks, and the definition of done.
- [Handoff](HANDOFF.md): Current state, milestones with acceptance criteria, and open questions.
- [Architecture](ARCHITECTURE.md): Components, record model, trust model, correlation, gap rules, and scenarios.
- [Evidence schema v0.1](schemas/evidence/v0.1/README.md): The record, gap, and bundle manifest schemas, and the [example records](schemas/evidence/v0.1/examples/README.md).
- [Constraints](CONSTRAINTS.md): The MUST/SHOULD rules for scope, determinism, evidence, and security.
- [Decisions](DECISIONS.md): Architecture decision records and their status.
- [Research](docs/research/README.md): Research write-ups and the issues they inform.
- [Glossary](docs/glossary.md): Trust levels, gaps, claims, and other shared terms.
- [Agentic Process Evidence integration](docs/integration/agentic-process-evidence.md): How to project APE session logs and process evidence into evidence records.
- [OpenTelemetry GenAI semantic conventions mapping](docs/integration/otel-genai-semantic-conventions.md): Which OTel GenAI and MCP attributes fill which evidence fields, and which fields OTel has no source for (ADR-0012).
- [Security Policy](SECURITY.md): How to report a vulnerability privately.
- [Resources](RESOURCES.md): Standards, specifications, and related security projects.
- [FAQ](FAQ.md): Project scope, evidence trust, telemetry limitations, and contribution questions.

## Project Principles

- **Evidence before claims:** Findings must be supported by explicit evidence.
- **Make uncertainty visible:** Missing evidence is a result, not a reason to invent a conclusion.
- **Repeatability:** Scenarios must have deterministic inputs and testable expected outcomes.
- **Least data:** Use synthetic inputs by default and avoid collecting secrets or unnecessary personal data.
- **Interoperability:** Prefer documented schemas and established telemetry conventions where appropriate.
- **Security by design:** Treat evidence ingestion, storage, exports, and the investigation interface as security-sensitive components.

## Contributing

Contributions are welcome in the following areas:

- Evidence schema design and validation.
- Agent security scenarios and reproducible test cases.
- Telemetry collection and event correlation.
- Evidence provenance, integrity, and analysis.
- Research write-ups that map external standards, tools, or studies onto the evidence model.
- Investigation interface improvements.
- Automated testing and documentation.

**If you find this problem space important, please consider giving the repository a ⭐ GitHub star.**

Before starting substantial work:

1. Review the open issues and the [milestones](HANDOFF.md#2-milestones). Issues labelled [help wanted](https://github.com/OWASP/Agentic-Evidence/issues?q=is%3Aissue%20state%3Aopen%20label%3A%22help%20wanted%22) are looking for contributors.
2. Open an issue using the matching form (bug, scenario proposal, gap-rule proposal, schema change, or research), or comment on an existing one.
3. Keep pull requests focused, include tests or reproducible evidence where applicable, and update HANDOFF.md if your change moves project state.
4. If you maintain or are affiliated with a tool, standard, or study your contribution relies on, say so in the issue or PR.
5. Never submit secrets, real customer data, or sensitive production traces.

Follow the [contribution guidelines](CONTRIBUTING.md) for current requirements.

## License

Licensed under the [Apache License 2.0](LICENSE).

## Acknowledgements

Agentic Evidence is an OWASP project. For anything not covered in the documentation, contact the Project Leader, Aamiruddin Syed (SyedDS).

Refer to the official OWASP project listing and repository metadata for current leadership, contact details, and project status. References to third-party tools and services do not imply OWASP endorsement.
