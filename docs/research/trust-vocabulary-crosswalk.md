<!-- SPDX-License-Identifier: Apache-2.0 -->

# Trust vocabulary crosswalk: our trust levels and claim statuses against other agent-evidence vocabularies

**Status:** Research draft for contributor and maintainer review on [#34](https://github.com/OWASP/Agentic-Evidence/issues/34). This is not an OWASP terminology standard and has not been adopted by the project. Nothing here is a decision, a schema change or an implemented capability. Relations in §4 are this draft's proposals unless marked as a contributor's; mappings in §6 are input for [#6](https://github.com/OWASP/Agentic-Evidence/issues/6), not decisions. Contributors are asked to check the treatment of their own technologies (§2.3, §4.2).

**Author:** @jonodalen.

**Disclosure:** I founded Weaveframe, which works on independent evidence of what AI agents did. I maintain none of the sources below and have no role in them. Contributors who maintain a source are named with their own disclosures in §2.3.

**Governing principle.** An external verification result cannot be mapped to a claim status without first identifying the proposition being evaluated, its evidence requirements and the scope of the external check. Every mapping below is read that way: a word like "verified", "failed" or "stale" says something about a particular check over a particular object, and it bears on a claim only through the proposition that claim makes.

**Informs:**
- `docs/glossary.md`: "Trust level", "Claim", "Gap", "Digest" and "Reference pin" entries, and the "Not to be confused with" lines in §5;
- ARCHITECTURE §4, ADR-0004 and ADR-0005: wording only. This write-up proposes no change to the model;
- [#6](https://github.com/OWASP/Agentic-Evidence/issues/6): how external outcome words relate to claim statuses (§6);
- future integration write-ups: one crosswalk to cite instead of re-deriving it.

**Related:** [#53](https://github.com/OWASP/Agentic-Evidence/issues/53) (bound provenance and status freshness, proposed), [#26](https://github.com/OWASP/Agentic-Evidence/issues/26) (effect observation, proposed), [#30](https://github.com/OWASP/Agentic-Evidence/issues/30) (authorization outcomes), [#55](https://github.com/OWASP/Agentic-Evidence/issues/55) (unperformed inspection vs clean result), and the existing write-ups [acs-mapping.md](acs-mapping.md) and [authorization-to-outcome-with-an-external-verifier.md](authorization-to-outcome-with-an-external-verifier.md).

"AR §n" below means a section of [ARCHITECTURE.md](../../ARCHITECTURE.md). **[current]** marks what the pinned baseline says today; **[proposed]** marks something under discussion or in a Proposed ADR, not adopted or implemented.

## 1. Question

Agentic Evidence uses three trust levels (`asserted`, `observed`, `verified`), assigned by the recorder from the channel a record arrived on, and four claim statuses. Nearby specs, papers and tools use overlapping words for different things. Where do these terms mean the same as ours, where do they differ, and where would a reader map one onto the other wrongly? In particular (#34):

1. Is any external "level" scale ordinal in a way ours deliberately isn't?
2. Does any external term merge things we keep apart: trust vs claim status, or "verified" vs "signed"?
3. Which external outcome words have no equivalent among our four statuses, and should they map to a status, a gap, or nothing?

Out of scope: changing trust levels, claim statuses or any schema field. Anything beyond wording needs its own ADR.

## 2. Method and sources

### 2.1 Method

Desk research only, as set out in #34. No code, no experiments.

1. Our definitions are taken from `docs/glossary.md`, AR §4 and ADR-0004/0005 at the pinned commit below, and are the baseline. Where the glossary and ARCHITECTURE disagree, ARCHITECTURE wins. ADR-0015 is cited where it would amend them; it is **Proposed** (see the note on changes since the baseline in §2.2), so anything resting on it is marked [proposed].
2. For each source, terms for trust, verification, outcome or verdict, and evidence absence are extracted with a short quote (under 15 words) and a section reference.
3. Each pair gets one relation from the vocabulary below. Contributor rows keep the contributor's own relation in a separate column (§4.2).
4. "No equivalent" and "conditional" outcome words get a proposed handling in §6, marked as proposals.

**Relation vocabulary.** v1 of this draft used "same"; v2 replaces it with terms that say how close the match is.

| Relation | Meaning |
|---|---|
| **equivalent** | Same proposition under the same evidence conditions, checked against both definitions at the revisions read. Used only where that check was made. |
| **partial** | Shares the core property, but differs in scope, in what the reference is, or in conditions. The note says where. |
| **conditional** | Corresponds only when a stated condition holds, usually per claim. Not to be applied without checking the condition. |
| **narrower** / **broader** | The external term covers a subset / superset of ours. |
| **same word, different concept** | Shared or similar word, different meaning. |
| **different concept** | No shared word; related area, different meaning. |
| **no equivalent** | Nothing in our model corresponds. |

After review, **no row is classified equivalent**: every former "same" row differed on at least one condition (reference, trust assignment, per-claim scope, or adoption status). The former "same" rows are listed in §4.3.

### 2.2 Sources and revisions read

Review: **direct** = the source itself was read at the stated revision; **indirect** = read through this project's write-ups or threads, not the source itself; **contributor-supplied** = the description comes from the contributor's comment on #34.

| Source | Revision read | Review | Notes |
|---|---|---|---|
| **Baseline:** OWASP/Agentic-Evidence `docs/glossary.md`, ARCHITECTURE.md (§3.4, §4, §6), DECISIONS.md (ADR-0004, ADR-0005, ADR-0015), CONSTRAINTS.md (EV-1 to EV-7) | `main` at [`25b89e98`](https://github.com/OWASP/Agentic-Evidence/tree/25b89e98cfe9331ddb0cce8e4a60b3bd888b4b7e) (2026-12-08) | direct (2026-12-10) | Contributors read earlier revisions (`60062ccb`, `7c1e307a7`, `57b3903c`). Between `60062ccb` and `25b89e98` the trust-level and claim-status text in the glossary and AR §4 is unchanged; only the glossary's "Influence" entry changed. The other two revisions were not compared separately. **Changed since the baseline** (checked against `main` on 2026-12-23): PR #14 merged on 2026-12-12, so the APE integration doc is on `main`; PR #54 merged on 2026-12-23; OD-6 was decided and #32 closed on 2026-12-22, while ADR-0015 is still Proposed; ADR-0017 (dispatch and independent effect evidence, #26) merged as Proposed, adding `effect.observation` and G-EFFECT-001. The pin above is kept; notes that depended on these facts are updated. |
| IETF [`draft-sharif-agent-audit-trail`](https://datatracker.ietf.org/doc/draft-sharif-agent-audit-trail/) (Agent Audit Trail, "AAT") | `-11` (21 November 2026) | direct (2026-12-10) | Earlier revisions differ (for example, -10 made independent recording a MUST at L2 and above). |
| Brömme, *An Evidence Model for Agentic Processes: Evidence Claims, Trust Assumptions, and Policy Assessment* | [arXiv:2609.08481v1](https://arxiv.org/abs/2609.08481v1) (8 September 2026; paper header "Draft v0.9.0.6") | direct (2026-12-10) | Table 1 is the main source. |
| Kainan & Hershman, *Agentic process evidence* (APE) | [arXiv:2610.40071v1](https://arxiv.org/abs/2610.40071v1) (29 October 2026), plus the integration doc in #14 at [`8041b825`](https://github.com/OWASP/Agentic-Evidence/blob/8041b825ced1d8d45fd12b86c4bd3907de91f4ae/docs/integration/agentic-process-evidence.md) | direct (2026-12-10) | PR #14 merged on 2026-12-12, and the integration doc is on `main` in [docs/integration/agentic-process-evidence.md](../integration/agentic-process-evidence.md). |
| OWASP GenAI Agent Control Standard (ACS) | As mapped in [acs-mapping.md](acs-mapping.md) (merged via #28), which pins ACS at `b1d2abc8` (spec v0.1.0, release 0.1.5) | **indirect** | The ACS repository itself was not re-read for this draft. |
| AMEP (Agentic Mandate Evidence Protocol) | As used in [authorization-to-outcome-with-an-external-verifier.md](authorization-to-outcome-with-an-external-verifier.md) (merged via #22, AMEP at `87b29f99`) and PR #54 (AMEP suite v0.3.20 at `065dbe63`) | **indirect** | Read through the project's write-ups and the #53 thread only; the AMEP draft itself was not read. PR #54 merged on 2026-12-23. |
| SLSA "Build: Track Basics" | [v1.2](https://slsa.dev/spec/v1.2/build-track-basics) (page status: Approved) | direct (2026-12-11) | Resolved from v1: the v1.2 levels content is at this URL, not `/spec/v1.2/levels`. The two SLSA quotes in §4.1 appear unchanged in v1.2. v1.1 ([levels](https://slsa.dev/spec/v1.1/levels), Retired) was read on 2026-12-10. |
| in-toto Specification | v1.0.0, [`in-toto/docs` `in-toto-spec.md`](https://github.com/in-toto/docs/blob/117bb8e34aee9a7a6a5f6242b3e97c7c1391663a/in-toto-spec.md), latest commit touching the file: `117bb8e3` (2025-01-13) | direct (2026-12-10) | |
| W3C PROV-DM | [W3C Recommendation, 30 April 2013](https://www.w3.org/TR/2013/REC-prov-dm-20130430/) | direct (2026-12-10) | |
| OCSF (Open Cybersecurity Schema Framework), added to the main table by @syedDS's [16 Dec scope](https://github.com/OWASP/Agentic-Evidence/issues/34#issuecomment-7787514172), using @flying-coyote's [pinned rows](https://github.com/OWASP/Agentic-Evidence/issues/34#issuecomment-7776571346) | 1.10.0, `ocsf-schema` tag `1.10`, commit [`2d20903`](https://github.com/ocsf/ocsf-schema/tree/2d209039d9c476ab76e83fb58b6f99374d40a994) | contributor-supplied; spot-checked (2026-12-23) | Rows in §2.3 and §4.2. The quoted phrases, enum captions and section locations were checked against this commit on 2026-12-23; the contributor's reading of each term was not re-derived. OCSF 1.11 is in development and adds AI agent fields (contributor's limitation). |
| OpenTelemetry GenAI semantic conventions, added to the main table by the same scope, using the same pinned rows | `open-telemetry/semantic-conventions-genai` `main` at [`45c88dc`](https://github.com/open-telemetry/semantic-conventions-genai/tree/45c88dc04630157f2a94ddcc648c7df709ab68cd) (2026-12-16) | contributor-supplied; spot-checked (2026-12-23) | Rows in §2.3 and §4.2. Every `gen_ai.*` term cited has stability `development`. The deeper field-name mapping for ADR-0012 is separate ([#82](https://github.com/OWASP/Agentic-Evidence/issues/82), [#83](https://github.com/OWASP/Agentic-Evidence/pull/83)). |

### 2.3 Inputs posted on #34, with their disclosures

These rows come from the contributors' comments, which were re-read on 2026-12-11. They are reproduced with credit and with each contributor's own classification, in its own column in §4.2. Where this draft proposes a different relation, the note says so; a difference is not agreement. The underlying sources were **not** re-read at the contributors' pinned revisions: these rows are **contributor-supplied**.

| Contributor | Source | Revision given | Disclosure (as posted) |
|---|---|---|---|
| @zambodotdev ([comment](https://github.com/OWASP/Agentic-Evidence/issues/34#issuecomment-7260185590)) | AER-1 (agent execution receipts) | **Not pinned** in the comment. Candidate pin: the maintainer's site lists AER-1 as [`draft-zambo-aer1-26`](https://datatracker.ietf.org/doc/draft-zambo-aer1/26/) (page dated 2026-12-10). Not checked against the five outcomes as posted; @zambodotdev, please confirm the revision the rows describe. | Maintains AER-1. |
| @CSOAI-ORG ([comment](https://github.com/OWASP/Agentic-Evidence/issues/34#issuecomment-7266996446), [LuxiEdge example](https://github.com/OWASP/Agentic-Evidence/issues/34#issuecomment-7506426937)) | Candidate authority-to-effect profile v0.2 and schema; LuxiEdge archive-position report | `CSOAI-ORG/councilof-ai` `3fac4b9f` (profile); `fbb6ef16` (LuxiEdge report) | Writes on behalf of CSOAI Ltd, which maintains the profile; CSOAI performed the archive replay and LuxiEdge supplied the signed records. |
| @mbinafif-research ([comment](https://github.com/OWASP/Agentic-Evidence/issues/34#issuecomment-7352145487)) | *Independent Agent Session Evidence Report*, draft 0.1 | [doi:10.5281/zenodo.24719801](https://doi.org/10.5281/zenodo.24719801) | Author of the format; independent researcher. Notes that draft 0.1's reference verifier accepts some reports it should reject; draft 0.2 in progress. |
| @holistis ([comment](https://github.com/OWASP/Agentic-Evidence/issues/34#issuecomment-7390753531), [follow-up](https://github.com/OWASP/Agentic-Evidence/issues/34#issuecomment-7411288213)) | agent-receipt-verify (x402 receipts, ERC-8004 feedback) | `holistis/agent-receipt-verify` `59ea880` | Maintains agent-receipt-verify. |
| @giskard09 ([comment](https://github.com/OWASP/Agentic-Evidence/issues/34#issuecomment-7501884040)) | verify-failure-mode-ref-v1 | `giskard09/argentum-core` `4584f768` | Maintains verify-failure-mode-ref-v1. |
| @ntekno-labs ([offer](https://github.com/OWASP/Agentic-Evidence/issues/34#issuecomment-7596053913), [confirmation](https://github.com/OWASP/Agentic-Evidence/issues/34#issuecomment-7604493594)) | Enterprise healthcare AI security worked example (§7), posted in a [review comment on #80](https://github.com/OWASP/Agentic-Evidence/pull/80#discussion_r4967276338) | No external source revision; the example is synthetic and is reproduced in §7 | Serling A. Davis, Founder and Chief Learning Architect of NTEKNO, Inc. |
| @flying-coyote ([comment](https://github.com/OWASP/Agentic-Evidence/issues/34#issuecomment-7776571346), posted 2026-12-16) | OCSF; OpenTelemetry GenAI semantic conventions; MITRE ATLAS (one row, see note) | OCSF 1.10.0, tag `1.10`, `2d20903`; `semantic-conventions-genai` `45c88dc`; ATLAS 2026.11 at `1d789c0` | Has an open PR in the OCSF schema (ocsf-schema #1802, since merged) and takes part in CoSAI Workstream 2 on mapping AI agent telemetry to OCSF. Desk research only; proposes no change to the model. |

The @flying-coyote rows were re-read on 2026-12-23, when they were added. The MITRE ATLAS row (AML.M0014 Verify AI Artifacts) is not in the main table: @syedDS's 16 Dec scope added OCSF and the OpenTelemetry GenAI conventions only, and the source list is closed for this version. ATLAS is a technique and mitigation catalogue, not an evidence vocabulary (contributor's limitation).

## 3. Baseline: our terms

Short quotes from the pinned baseline.

| Our term | Definition (source) |
|---|---|
| Trust level | [current] Assigned "by the recorder from the channel a record arrived on" (AR §4). "Trust can't be self-declared by emitters" (ADR-0004). Not a confidence ranking: no numeric confidence score in v0.1 (EV-3). |
| `asserted` | [current] "A component's statement about itself or its view of the world." Default for `channel: self-report` (AR §4). |
| `observed` | [current] "The recorder itself saw the bytes at an interception point it controls" (AR §4). Only as trustworthy as the recorder and tap placement. |
| `verified` | [current] "A record checked against an independent reference." Via `reference-check`: a digest matching a pin whose source is outside the agent's control, or two independent sources agreeing on the same `invocation_id` and decision (AR §4). |
| Unknown | [current] "Represented as a `Gap`, not a record (EV-1)" (AR §4). |
| Gap | [current] A missing or insufficient record that a specific conclusion needs; names its rule, records, what is missing and what it blocks (glossary). |
| Claim statuses | [current] `supported`, `supported_by_assertion_only`, `contradicted`, `insufficient_evidence` (ADR-0005, EV-3), derived per AR §4. [proposed] ADR-0015 clause 5 would amend the derivation. Both readings are set out below. |
| Digest | [current] "A digest shows only whether bytes differ from a reference" (glossary, EV-5). |
| Bundle integrity | [current] A SHA-256 manifest in v0.1; not a signature (glossary, EV-7). Signing is deferred (OD-3). |
| Analyzer output | [current] "Analyzer outputs only `Gap` and `Claim`" (ADR-0005). |

**Two readings of `supported` and `supported_by_assertion_only`.** ARCHITECTURE §4 is the base text. ADR-0015 (merged as Proposed) changes what both statuses mean. Where a mapping below depends on either status, both readings apply, and anything resting on ADR-0015 is marked [proposed].

| Status | ARCHITECTURE §4 [current] | ADR-0015 clause 5 [proposed] |
|---|---|---|
| `supported` | All required elements present, at least one at `observed` or `verified`, no contradiction. | All required elements present and comparable, every carrying element `observed` or `verified`, no contradiction and no blocking Gap. |
| `supported_by_assertion_only` | All required elements present, all `asserted`. | As `supported` under ADR-0015, except that at least one carrying element is `asserted`. |

The difference matters where an `observed` or `verified` element is present but a carrying element is `asserted`: under §4 the claim can be `supported`; under ADR-0015 it is `supported_by_assertion_only` (ADR-0015, Case A).

### 3.1 Six evidentiary properties that external "verification" words blur

Many external verification results report one or two of these. They are different properties, and establishing one does not establish the others.

| Property | What it establishes | What it does not establish | In our model |
|---|---|---|---|
| **Digest consistency** | These bytes match a reference digest; they have not changed relative to it. | Who produced them, whether the reference is genuine, whether the content is true or complete. | [current] Digest (EV-5); bundle manifest (EV-7). |
| **Signature validity** | A signature verifies under a given key over these bytes. | Who controls the key, whether they were entitled to sign this, whether the content is true. | [current] None in v0.1: signing deferred (OD-3). A valid signature does not make a record `verified`. |
| **Signer identity and authority** | The key is bound to a named party, and that party was entitled to make this statement at that time. | Anything about content truth; it is a property of the signer, not the statement. | [current] `identity` fields are record content; no signer-authority model in v0.1. [proposed] ADR-0015 clause 1 treats `identity` as `asserted` on every channel. |
| **Reference authenticity** | The reference checked against (a pin, layout, commitment, key set or status source) is itself genuine and outside the agent's control. | That the checked record is complete or true beyond what the reference covers. | [current] Required for `verified` via `reference-check` (AR §4: "a pin whose source is outside the agent's control"). |
| **Independent observation** | A source outside the agent's control saw the bytes or the effect. | That nothing else happened outside what that source could see. | [current] `observed` (recorder tap, AR §4). [proposed] independent `effect.observation` (ADR-0017, #26). |
| **Claim support** | A specific proposition about the run has its required elements filled by comparable evidence. | Anything about propositions the claim does not make. | [current] Claim statuses (ADR-0005), derived per AR §4. [proposed] ADR-0015 clause 5. |

A failed check on one property is likewise a finding about that property, not about the others (§4.4).

## 4. Crosswalk

### 4.1 Specs and papers named in #34

Relations in this table are the author's proposals.

| External term | Source | Our nearest term | Relation | Note |
|---|---|---|---|---|
| `trust_level` L0–L4: "The trust level at which the agent was operating when this action occurred." | AAT -11 §3.1 | trust level | same word, different concept | AAT grades the agent's identity and authentication (L0 "No verification" to L4 mutual authentication with revocation checking). It is ordinal and describes the agent. Ours labels one record by its arrival channel and is not ordinal. A record from an L4 agent that arrives by self-report is still `asserted`. |
| Self-recording (L0, L1) | AAT -11 §5.1 | `asserted` | narrower | The agent writing its own records is one way a record ends up `asserted`; ours also covers tool self-reports and PDP logs. |
| Independent recording: "audit records MUST be written by a component independent of the agent." | AAT -11 §5.2 | `observed` | broader | AAT's independent recorders include gateways and sidecars that intercept (close to our recorder tap) and also "An external monitoring system that receives action notifications and writes records independently." A recorder fed by the agent's notifications would receive those records over self-report here, so they would be `asserted`. |
| Signature by a distinct key ("verifiable independent attestation") | AAT -11 §5.2 | `verified` | same word, different concept | Signature validity, plus a claim about the signer's independence (§3.1). AAT itself says "An in-process signature demonstrates the transit integrity of a record but not recording honesty". Our `verified` needs reference authenticity: a check against a reference outside the agent's control. |
| Pre-Execution Recording: "writing an audit record BEFORE the action it describes is executed" | AAT -11 §2, §4 | `authz.decision` before `tool.invocation`; G-AUTHZ-002 | no equivalent | A recording practice, not an evidence state. We test the order of decision and invocation from `collected_at` (G-AUTHZ-002) rather than trusting the practice. |
| `outcome`: success, failure, timeout, denied, escalated | AAT -11 §3.1 | none (record content) | no equivalent | Values a record reports about its action, not claim statuses. "denied" is "The action was blocked by a policy or authorization check": a decision point refused. It does not show that no effect occurred (see #2 and the external-verifier write-up §3.2). See §6. |
| "Trust assumption" per mechanism: "agentic evidence systems need explicit evidence claims and explicit trust assumptions." | Brömme v1 §1, Table 1 | channel and trust level (AR §4 "How a record gets it") | broader | Brömme attaches an assumption to each mechanism (for example "Key binding, authentication, and key protection are reliable"). We fix the assumption per channel and say it in the UI (for example `observed` is only as good as the tap). No per-record assumption field exists here. |
| Artifact integrity: "retained artifact matches committed digest." | Brömme v1 Table 1 | Digest; EV-5 | partial | *v1: same.* Both describe digest consistency, and both say a match shows the bytes are unchanged, not truth, intent or completeness. They differ in the reference: Brömme's is a committed digest, ours a reference pin whose source must be outside the agent's control for `verified`. Whether the reference is genuine is a separate property (reference authenticity, §3.1). |
| Provenance: "record was signed by a specific key or identity." | Brömme v1 Table 1 | none in v0.1 | no equivalent | Signature validity and, where "identity" is meant, signer identity (§3.1). Signing is deferred (OD-3). A signature is not a trust level here and does not make a record `verified`. |
| Declared ordering: "records reference previous events or a sequence." | Brömme v1 Table 1 | `shared_sequence` ordering (EV-6; #30, and #53 [proposed]) | broader | *v1: same.* Brömme's term also covers records that reference earlier events (a causal or chained reference), not only a sequence from one sequencer. Where it is a sequence, both depend on who generates it: Brömme's assumption is that "Sequence generation is controlled"; on #30 the sequencer's own trust applies. |
| Temporal existence: "commitment existed no later than inclusion or finality time." | Brömme v1 Table 1 | `collected_at` as an upper bound (ADR-0015 clause 1 [proposed]) | narrower | Same shape (an upper bound only, not an order), but Brömme's anchor is external; ours is the recorder's own clock. |
| Capture claim: "Does not establish that all relevant events were captured." | Brömme v1 Table 1 | none (EV-5: a digest never establishes completeness) | no equivalent | We have no completeness claim; Gaps cover only what a named rule expects. |
| Monitoring claim: "Expected events can be defined independently of agent self-report." | Brömme v1 Table 1 | gap rules (AR §6) | broader | Our expected-evidence rules are fixed in analyzer code; Brömme's supervisor checks a capture policy against an event stream. |
| Approval evidence: "a specific approval or rejection decision was recorded and linked to policy context." | Brömme v1 Table 1 | `authz.decision`; approval record (#7 Option A, #30; under discussion) | partial | *v1: same.* Both treat a recorded approval as a record of a decision, with scope, validity interval and policy version needing separate support (as on #30). Brömme's term includes the link to policy context as part of the evidence; ours records the decision and leaves policy-version support to separate elements. |
| Policy assessment claim: "selected records were evaluated against policies." | Brömme v1 Table 1 | Claim | different concept | A policy evaluation result is not a claim status about what happened in a run. No equivalent for status purposes. |
| Evidence: "a signed statement about something that has already happened" | APE v1 §2.4 | Evidence record | same word, different concept | Our evidence record is a schema-validated JSON object with trust by channel; it is unsigned in v0.1. |
| Verification: "A valid signature shows that a configured signer produced an immutable payload." | APE v1 §2.4 | `verified` | same word, different concept | Signature validity and digest consistency, with a configured signer (§3.1). APE says the signature does not show the payload is complete or true. That is not an independent reference check. |
| `result`: COMPLETED, FAILED, CANCELLED, APPROVED, REJECTED, ALIGNED, MISALIGNED | #14 integration doc (merged) | none; "A verdict is not `authz.decision`." | no equivalent | An open list of producer verdicts, carried on `run.end` per the #14 doc (merged). See §6. |
| `decision`: allow, deny | ACS v0.1.0 via acs-mapping §3 (indirect) | `authz.decision` allow / deny | conditional | *v1: same.* Corresponds as a record of what the Guardian decided, and only as that. Its trust is `asserted` (a PDP log) unless tapped, and a tap makes the sent decision `observed`, not its enforcement (acs-mapping §4.2). Not re-checked against ACS directly. |
| `decision`: modify, ask, defer | ACS v0.1.0 via acs-mapping §3 (indirect) | none | no equivalent | "modify is not allow; ask is not authorization until a record of the answer exists" (#15 rules, acs-mapping §2). Their handling is #30's. |
| HMAC-verified Guardian decision | acs-mapping §4.2 (indirect) | `asserted` | same word, different concept | Both the Guardian and the agent hold the session key, so the HMAC shows integrity against a third party, not signer identity or independence (acs-mapping). |
| Verdicts `preserved` / `violated` / `unresolved` | AMEP, via the external-verifier write-up and #54 (indirect) | none at whole-verdict level; per claim, see note | conditional | *v1: broader, mapped verdict-to-status.* v2 does not map a whole-packet or whole-run verdict to a claim status. A verdict covers a whole mandate over a packet; our status is per claim. In scenario E1 the verdict is `preserved` while the expected "not executed" claim is `contradicted` (external-verifier write-up §3.1). A verdict bears on a claim only through the specific proposition and elements that claim needs (see §6). #54 maps them per case and says the mapping is that write-up's, not the project's. |
| Bound `basis`: declared, default, assumed | AMEP #118, via #53 (indirect) | bound provenance [proposed on #53, not adopted] | partial | *v1: same.* The value names are aligned, but ours is a proposal, and the claim effect differs: AMEP leaves a cap on `assumed` to profiles, #53 proposes capping it (#54 §3.2). AMEP has said it will follow the names the project settles on. |
| Build L0–L3: "levels that provide increasing supply chain security guarantees" | SLSA v1.2 Build: Track Basics | trust level | same word, different concept | Ordinal, and about a build platform and its provenance, not a record's channel. Build L1 provenance "Can be used to prevent mistakes but is trivial to bypass or forge": in our terms, close to an `asserted` record. |
| Link metadata: "Link metadata is a statement that a step was carried out." | in-toto v1.0.0 §3.1.2 | `asserted` | conditional | *v1: same.* As content, a link is the functionary's own statement, signed by it; the signature says who made it (signature validity, signer identity), not that the step happened. Here trust comes from the arrival channel, so a link received by self-report is `asserted`; the correspondence holds only on that channel. |
| Verification of the final product | in-toto v1.0.0 §5.2 | `verified` | same word, different concept | Checks layout signatures, layout expiry and artifact rules over functionaries' reported materials and products: conformance of reported steps to a signed layout, not an independent observation of each step. Layout expiry is a freshness check; we have no freshness state for a record (see §4.5 and #53). |
| Derivation: "A derivation is a transformation of an entity into another" | PROV-DM §2.1.2 | `caused_by`; Influence | broader | PROV-DM frames derivation as capturing influence. Here, a shared trace or later timestamp never establishes influence, only an explicit `caused_by`, at the trust of the record that asserts it (glossary, "Influence"). |
| Attribution: "Attribution is the ascribing of an entity to an agent." | PROV-DM §2.1.3 | `identity` (`asserted`, ADR-0015 clause 1 [proposed]); effect attribution binding (#26 [proposed]) | broader | An ascription with no trust semantics. Here `identity` would be `asserted` on every channel, and #26 proposes an invocation-supplied binding for an effect, with no timing fallback. |

### 4.2 Contributor inputs from #34

"Contributor's mapping" is as posted (contributor-supplied). "Author's proposed relation" is this draft's. Where they differ, the note says "differs"; the author's relation is a proposal for the contributor to accept or correct, not a replacement.

| External term | Source (contributor) | Contributor's mapping (as posted) | Author's proposed relation | Note |
|---|---|---|---|---|
| verified | AER-1 (@zambodotdev) | `verified` (trust level): different concept, same word | same word, different concept | Agrees. AER-1's is the outcome of a check over a saved record (digest recomputes, named check ran): digest consistency, not reference authenticity. It says nothing about the arrival channel. |
| verification failed | AER-1 (@zambodotdev) | (claim status): "same family" | conditional, claim-specific | **Differs.** See §4.4. The contributor's note also says AER-1 outcomes are "only ever about the record of the work, never about whether the work was right", which is the reading this draft takes. |
| rejected: unresolvable record | AER-1 (@zambodotdev) | "unresolved" (contributor tools): different concept, similar word | no equivalent (contrast AMEP `unresolved`) | Agrees on the warning. The record can't be resolved into something checkable. Reading it as "unresolved" (claim still open) would invert it. |
| not checked | AER-1 (@zambodotdev) | no equivalent; gap | Gap: narrower | Agrees in substance. Record present, check didn't run. Kept apart from "absent" on purpose: the remedy differs. |
| absent | AER-1 (@zambodotdev) | no equivalent; gap | Gap: narrower | Agrees in substance. No record produced or found. Not an observed absence of the action (§4.6). |
| `verification.state = VERIFIED` | CSOAI profile v0.2 (@CSOAI-ORG) | `verified`: different concept, same word | same word, different concept | Agrees. The producer's declared outcome for a check; a conforming field supplies no independent check. |
| `effect.state = OBSERVED` | CSOAI profile v0.2 (@CSOAI-ORG) | `observed`: different concept, same word | same word, different concept | Agrees. A producer's effect assertion stays `asserted` unless the recorder obtains independent evidence. |
| `verification.state = NOT_RUN / UNCHECKABLE / PARTIAL` | CSOAI profile v0.2 (@CSOAI-ORG) | Gap: no direct status equivalence | Gap: narrower | Agrees in substance. Gap only where a required element or check is missing, keeping the reason and partial evidence. `FAILED` is "not automatically contradicted without comparable, claim-relevant evidence" (contributor). |
| `claim_maintenance.watch_state = CURRENT / STALE / RETEST_DUE / UNMEASURED / NOT_WATCHED` | CSOAI profile v0.2 (@CSOAI-ORG) | claim status: no direct equivalent | no equivalent | Agrees. A lifecycle axis; it is not a claim-status mapping. Staleness now can't rewrite a supported historical observation (§4.5). |
| `authority.decision = APPROVE` | CSOAI profile v0.2 (@CSOAI-ORG) | `authz.decision`: related but not equivalent | related but not equivalent | Agrees. Both say it is not independently established authority, dispatch or effect. |
| Account | Session Evidence Report 0.1 (@mbinafif-research) | nearest notion `asserted` (no relation stated) | partial | *v1: same.* Records from the agent or its native tooling. Here trust follows the arrival channel, so the agent's native telemetry captured at a recorder tap could be `observed`; the correspondence holds for self-reported records. |
| Host record | Session Evidence Report 0.1 (@mbinafif-research) | nearest notion `observed` and independent `effect.observation` (ADR-0017, #26) | narrower | Only a source outside the agent's privilege boundary counts; a record "observed" inside the agent's trust domain would not (contributor's note). `effect.observation` is [proposed]. |
| `SUPPORTED` / `CONTRADICTED` / `UNKNOWN` | Session Evidence Report 0.1 (@mbinafif-research) | nearest notion: claim statuses | partial | *v1: same.* Per claim, as ours. But support comes only from the host record, `UNKNOWN` is broader than a status with a named gap, and there is no counterpart to `supported_by_assertion_only`. |
| `WITHIN_AUTHORITY` / `OUTSIDE_AUTHORITY` / `UNDETERMINED` / `OTHER_ACTOR` | Session Evidence Report 0.1 (@mbinafif-research) | nearest notion `authz.decision` | different concept | **Differs.** Assigned after the fact to an observed effect against an authority statement fixed in advance; an authorization decision is made at request time (the contributor flags this misreading). Closer to C-D-02 ("authority in force at effect time", #21) than to a decision. |
| `UNCLAIMED_EFFECT` | Session Evidence Report 0.1 (@mbinafif-research) | none (G-EFFECT-001 covers the opposite gap) | no equivalent | Agrees. An observed effect no claim mentions; recorded as a fact, not wrongdoing. G-EFFECT-001 is [proposed] in ADR-0017 (#26). See §6. |
| `CONCLUDED` / `INCONCLUSIVE`; `ATTESTED` / `UNATTESTED` | Session Evidence Report 0.1 (@mbinafif-research) | none; `ATTESTED` "not the same as `verified`" | no equivalent | Agrees. Session-level outcome and traceability, not claim statuses. `ATTESTED` is "traceability, not truth". |
| reached (a ladder level) | agent-receipt-verify (@holistis) | `supported`: narrower | narrower | Agrees. Says a requirement was seen, not how independent the source was. Their ladder is ordinal on purpose. |
| not measured | agent-receipt-verify (@holistis) | `insufficient_evidence` (a blocking Gap): narrower | narrower | Agrees. Only when the check can't be run. |
| not reached | agent-receipt-verify (@holistis) | no equivalent | no equivalent | Agrees. The check ran and the thing was not there: an observed absence, within the check's scope (§4.6). |
| unknown (as in `LINKED : unknown`) | agent-receipt-verify (@holistis) | Gap: "same family" | partial | *v1: same.* An incomplete check state, "never a verdict". A Gap also names its rule, the records involved and what it blocks, which a check state does not. |
| `true` / `false` / `not_measured` (a fact) | agent-receipt-verify (@holistis) | element present / element that conflicts / Gap: "same family" | conditional | *v1: same.* `false` corresponds to a conflicting element only where the fact is comparable to the proposition a claim makes; otherwise it is record content. `not_measured` to Gap agrees. |
| verifies (signature recovers to its signer) | agent-receipt-verify (@holistis) | `asserted` or `observed`, not `verified`: different concept, same word | same word, different concept | Agrees. Signature validity against the signer the artifact names, not reference authenticity. |
| `DELIVER` / `HOLD` / `REFUSE` | agent-receipt-verify (@holistis) | none: different concept | no equivalent | Agrees in substance (label differs). A seller's decisions, not evidence statuses. |
| `verify_ok` | verify-failure-mode-ref-v1 (@giskard09) | `verified`: different concept, same word | same word, different concept | Agrees. "signature valid, digest matches, within freshness bound": signature validity, digest consistency and a freshness check; it doesn't record whether the reference was independent. |
| `verify_unreachable` | verify-failure-mode-ref-v1 (@giskard09) | Gap (`insufficient_evidence`): narrower | narrower | Agrees. The "could not look" case. |
| `verify_stale` | verify-failure-mode-ref-v1 (@giskard09) | no equivalent; proposed a Gap, not `contradicted` | no equivalent | Agrees. A record past its freshness bound; its signature may be unchecked. See §4.5. |
| `verify_invalid` | verify-failure-mode-ref-v1 (@giskard09) | `contradicted`: different concept, same word | conditional, claim-specific | Agrees that it is not `contradicted` about the action; v2 adds the claim-specific reading in §4.4. |
| `SKIP` (`fail_open` on `verify_unreachable`) | verify-failure-mode-ref-v1 (@giskard09) | no equivalent; proposed a Gap for the skipped check | no equivalent | Agrees. A gate decision, not an evidence status. |
| `confidence_id` (Low, Medium, High) | OCSF 1.10.0 (@flying-coyote), dictionary | trust level: no equivalent | no equivalent | Agrees. "accuracy of the analytics that produced the alert or finding". Ordinal, and about the detector, not the channel. EV-3 has no confidence. |
| `verdict_id` 7 "Insufficient Data" | OCSF 1.10.0 (@flying-coyote), Incident Finding | `insufficient_evidence`: different concept, same word | same word, different concept | Agrees. "The incident has insufficient data to make a verdict". An analyst's triage verdict on an incident. It names no missing element and implies no Gap. See §5. |
| `status_id` 1 Success, 2 Failure | OCSF 1.10.0 (@flying-coyote), base event | `tool.result` status: narrower | narrower | Agrees. "the outcome of the activity described by the event". The emitter's own report, so `asserted` on the self-report channel. Not a claim status. |
| `ai_status.permission_result_id` Allowed, Denied | OCSF 1.10.0 (@flying-coyote), `ai_operation` profile | `authz.decision` decision: same content, trust fixed at `asserted` | partial | Agrees in substance. "as reported by the runtime". This is the #24 / #29 case: a runtime's own permission log is not `observed`. An Allowed result is a statement about the decision, not about the effect: it tells a reviewer what the runtime says it decided, not whether the action ran or what it changed ([author's 16 Dec note](https://github.com/OWASP/Agentic-Evidence/issues/34#issuecomment-7782814436)). |
| `digital_signature.state_id` 1 Valid | OCSF 1.10.0 (@flying-coyote), Digital Signature object | `verified`: different concept, same word | same word, different concept | Agrees. Valid means the signature checks out against its certificate chain. It says nothing about whether the reference is outside the agent's control. Supports keeping "verified" apart from "signed" (question 2). |
| `digital_signature.state_id` 9 Bad | OCSF 1.10.0 (@flying-coyote), Digital Signature object | `contradicted`: narrower | narrower | Agrees. "cryptographically invalid, e.g. a mismatched digest". Only evidence for `contradicted` when the expected value comes from an independent `reference.pin`. |
| `metadata.loggers` | OCSF 1.10.0 (@flying-coyote), Metadata object | channel: no equivalent | no equivalent | Agrees. Describes the logging pipeline, "to track the chain of custody of the data". It records the path but assigns no trust. |
| `gen_ai.evaluation.result` with `gen_ai.evaluation.score.label` | OTel GenAI `45c88dc` (@flying-coyote), events | claim status: different concept | different concept | Agrees. "Human readable label for evaluation". Labels are evaluator-defined free text about output quality. The contributor proposes for #6: map to nothing; the event is an `asserted` record from the evaluator. |
| `gen_ai.tool.call.id` | OTel GenAI `45c88dc` (@flying-coyote), registry | `invocation_id`: narrower | narrower | Agrees. "supplied by the model or provider". Usable as a correlation key, but two records sharing it are not two independent sources for `verified`. The same caution applies to any identifier the acting side mints: a matching ID can support correlation and never on its own supplies the second source `verified` needs ([author's 16 Dec note](https://github.com/OWASP/Agentic-Evidence/issues/34#issuecomment-7782814436)). |

### 4.3 Rows classified "same" in v1, and their v2 relation

| Row | v1 | v2 | Why |
|---|---|---|---|
| Brömme artifact integrity / Digest | same | partial | Different reference (committed digest vs pin). |
| Brömme declared ordering / `shared_sequence` | same | broader | Also covers chained references to earlier events. |
| Brömme approval evidence / `authz.decision` | same | partial | Policy-context link is part of Brömme's evidence. |
| ACS allow/deny / `authz.decision` | same | conditional | Holds only as a record of the decision; indirect review. |
| AMEP bound `basis` / #53 bound provenance | same | partial | Ours is a proposal; claim effect of `assumed` differs. |
| in-toto link metadata / `asserted` | same | conditional | Trust here depends on arrival channel. |
| Session Evidence Report Account / `asserted` | same | partial | Tapped native telemetry could be `observed`. |
| Session Evidence Report SUPPORTED/CONTRADICTED/UNKNOWN / statuses | same | partial | Host-record-only support; no `supported_by_assertion_only`. |
| agent-receipt-verify `unknown` / Gap | same | partial | A Gap names rule, records and what it blocks. |
| agent-receipt-verify `true`/`false`/`not_measured` / elements | same | conditional | `false` conflicts only with a comparable proposition. |

### 4.4 Failed external verification: the record vs the action

**Contributor's classification (preserved).** @zambodotdev posted AER-1 "verification failed" as nearest to a claim status, relation "same family": "The check ran and the record did not pass it."

**This draft's interpretation (author's proposal; differs).** A failed record-integrity check may contradict a claim about that record's integrity. It does not automatically contradict a claim about the underlying agent action. Where the failed record is required evidence, the action claim may remain insufficiently supported.

In practice, for a claim about an action, the failed record fills no element; the claim then follows the derivation in AR §4 (or ADR-0015 [proposed]) from the remaining evidence, which is often `insufficient_evidence` when the failed record was required, and can be `contradicted` or `supported` only through other comparable evidence.

The same distinction applies to:

- `verify_invalid` (@giskard09): the contributor's spec says the evidence "is actively contradicted"; the contributor's own note says that means the evidence cannot be used, not that the action differed. This draft reads it the same way as above.
- CSOAI `verification.state = FAILED`: "not automatically contradicted without comparable, claim-relevant evidence" (contributor).
- Comparable failures in other sources (a failed signature, digest, HMAC or in-toto layout check): each is a finding about the property that was checked (§3.1), and bears on an action claim only through the proposition and evidence requirements of that claim.

### 4.5 Freshness and age

A historical record does not become false because it is old, and staleness is never by itself `contradicted`. A record may nevertheless be insufficient for a claim that requires current evidence: for example, a claim that a status answer was current at an effect (#53, [proposed] G-TIME-002 `status_not_shown_current`), or any claim about validity now rather than then. Where a freshness check precedes other checks (as in verify-failure-mode-ref, where a stale record's signature may be unchecked), the unchecked property is a separate gap, not a result.

### 4.6 Observed absence

"The check ran and the thing was not there" (agent-receipt-verify "not reached", a closed-window absence) is a finding only within its scope. For an absence observation to bear on a claim, this draft proposes it must have:

- **sufficient inspection coverage** for the proposition: the inspection could have seen the thing if it had occurred;
- **attribution**: who or what inspected, and on which channel;
- **a qualifying observation source** for the claim (for example, a source outside the agent's control where the claim requires independence);
- **a closed observation window**, where the proposition is time-bound (the #26 condition for "outcome absent", and @holistis's window split).

A negative inspection never establishes absence outside its scope: "nothing found within what was inspected" says nothing about what was outside coverage, which is also the "not run vs ran and found nothing" line in #55. How the project represents an absence observation is open on #34 and #26; nothing here is adopted.

## 5. Collisions: "Not to be confused with" lines for the glossary

Each line is written to paste under the existing glossary entry. Proposed wording only.

- **Trust level.** Not to be confused with ordinal "levels" that grade an agent's identity or a build platform (AAT `trust_level` L0–L4, SLSA Build L0–L3) or a checker's ladder: trust here labels one record by the channel it arrived on and is not a confidence ranking (EV-3).
- **`verified`.** Not to be confused with a passed signature or digest check (AER-1 "verified", `verify_ok`, "verifies", an ACS HMAC check, APE or in-toto verification): those report digest consistency or signature validity, not reference authenticity, and a passed check shows nothing about signer authority or independent observation unless established separately.
- **Using "verified" (from @DigiTrans-App).** When using "verified", name what was checked and against which reference. Cite the applicable policy separately for what the recipient may do next. @DigiTrans-App's example separates three propositions: the statement is intact (a valid signature), the statement permits the action (policy), and the action happened as permitted (effect). In our vocabulary a valid signature is signature validity, not `verified` (§3.1).
- **`observed`.** Not to be confused with a producer saying it observed something (`effect.state = OBSERVED`) or with a recorder that writes records from the agent's own notifications: `observed` means the recorder itself saw the bytes at an interception point it controls.
- **`contradicted`.** Not to be confused with a record failing its own integrity check (`verify_invalid`, AER-1 "verification failed"): that may contradict a proposition about the record's integrity, but it does not by itself contradict a claim about the action; for that claim the record fills no element. `contradicted` needs a comparable required element that conflicts with the claim.
- **Claim status.** Not to be confused with a verifier's verdict over a whole mandate or packet (AMEP `preserved` / `violated` / `unresolved`) or a producer's run verdict (APE `result`): one verdict can correspond to different statuses on different claims of the same run, so any correspondence is per claim.
- **Gap.** Not to be confused with "unresolved" in an external verdict, which means a question is still open, or with "rejected: unresolvable record", which means a record can't be checked at all; a Gap names the evidence a specific conclusion needs and which rule found it missing.
- **Digest / Bundle integrity.** Not to be confused with a signature: a digest shows only whether bytes differ from a reference, and a signature shows which key signed; neither shows that the reference is genuine, that the signer was entitled to sign, that the content is true or complete, or that an event occurred once (EV-5, EV-7; see the LuxiEdge example in §7).
- **`authz.decision`.** Not to be confused with authority in force when the effect occurred, or with the effect itself: a recorded allow or approval shows a decision was recorded, and a recorded deny shows a decision point refused, not that nothing ran (#21 C-D-02, #53).
- **Evidence record.** Not to be confused with a signed attestation (APE, in-toto link metadata): records are unsigned in v0.1 (OD-3), and a signed statement is still its signer's statement.
- **Influence / `caused_by`.** Not to be confused with PROV-DM derivation or attribution, which carry no trust semantics: here influence needs an explicit `caused_by`, at the trust of the record that asserts it.
- **`insufficient_evidence` (from @flying-coyote).** Not to be confused with OCSF's "Insufficient Data" verdict (`verdict_id` 7, OCSF 1.10.0): ours means a required element is missing and a Gap exists; theirs is an analyst's call on an incident.
- **`verified` (from @flying-coyote).** Not to be confused with a valid signature (OCSF `digital_signature.state_id` Valid) or a passing evaluation (OpenTelemetry `gen_ai.evaluation.result`): `verified` needs a reference outside the agent's control or two independent sources.
- **A runtime's reported permission result (from @flying-coyote).** Not to be confused with an observation of the decision or of the effect: a reported permission result (OCSF `ai_status.permission_result_id`) is `asserted`, whatever the value.

## 6. Unmapped and conditional outcome words: proposed handling (input for #6, not decisions)

Every row applies the governing principle: identify the claim's proposition, its evidence requirements and the scope of the external check before relating a result to a status.

| External word(s) | Source(s) | Proposed handling | Reasoning |
|---|---|---|---|
| not checked; `NOT_RUN` / `UNCHECKABLE`; not measured; `verify_unreachable` | AER-1, CSOAI, agent-receipt-verify, verify-failure-mode-ref | **Gap** (blocking where the claim needs the check), keeping the stated reason | The required check has no usable conclusion; preserve whether it was not run, could not complete, or lacked the necessary material. Never support, never contradiction. |
| absent | AER-1 | **Gap** | No record was produced or found. Kept apart from "not checked" in the Gap's description, since the remedies differ. Not an observed absence of the action. |
| `PARTIAL` | CSOAI | **Gap** for the unchecked part; any checked part fills its own element | Keeps partial evidence visible without upgrading the rest. |
| `SKIP` (fail-open gate) | verify-failure-mode-ref | **Gap** for the skipped check; the gate decision itself maps to **nothing** | A skipped check is never support. |
| not reached; a closed-window absence | agent-receipt-verify (with the window split in @holistis's follow-up) | **Conditional.** Only where the conditions in §4.6 hold (coverage, attribution, qualifying source, closed window where applicable), and only within the inspection's scope: where a claim asserts the effect, a conflicting element, so `contradicted`, citing the observation. Where no claim exists: an absence observation with its scope, window and observer (open on #34 and #26). Where a condition fails, it is a Gap for what was not inspected. "Nothing yet, window open" maps to **nothing** (pending): a claim needing it stays `insufficient_evidence` | Folding an absence someone looked for into "could not look" loses a finding; treating a scoped negative inspection as a general absence overstates it. No maintainer decision yet. #55 raises the same line. |
| `verify_stale`; `claim_maintenance.watch_state = STALE / RETEST_DUE`; in-toto layout expiry | verify-failure-mode-ref, CSOAI, in-toto | **Nothing** for a claim about what happened then: age alone neither contradicts nor removes support. **Gap** where the claim requires current evidence; where that is a status answer current at an effect, G-TIME-002 `status_not_shown_current` [proposed on #53]. Any check skipped because of staleness is its own Gap | §4.5. |
| `claim_maintenance.watch_state = UNMEASURED` | CSOAI | **Gap** for the missing required evidence, where the claim requires a measurement; any independently supported historical elements are preserved | `UNMEASURED` supplies no measurement for a claim that requires one. It is separate from later staleness of a supported historical record, which does not erase that history. |
| verification failed; `verify_invalid`; `FAILED`; comparable failed signature/digest checks | AER-1, verify-failure-mode-ref, CSOAI, others | **Conditional, claim-specific.** For a proposition about the record's integrity: may contradict it. For a claim about the action: the record fills **no element**; the claim follows the derivation from remaining evidence, often `insufficient_evidence` where the record was required | §4.4. Contributor classifications are preserved there; this is the author's interpretation. |
| rejected: unresolvable record | AER-1 | Same as the row above, for the action claim | The record can't be checked at all. |
| `UNCLAIMED_EFFECT` | Session Evidence Report 0.1 | **Nothing** at claim-status level; input for a possible gap rule mirroring G-EFFECT-001 (ADR-0017, #26 [proposed]) | An observed effect with no claim is a fact a reviewer needs, but no existing claim is wrong. Whether it warrants a rule is for #6 / #26. |
| `CONCLUDED` / `INCONCLUSIVE`; `ATTESTED` / `UNATTESTED` | Session Evidence Report 0.1 | **Nothing** | Session- or bundle-level, not per claim. |
| `DELIVER` / `HOLD` / `REFUSE`; ACS `modify` / `ask` / `defer` | agent-receipt-verify, ACS | **Nothing** (decisions, not evidence statuses); ACS outcomes handled on #30 | A crosswalk should not map decisions onto statuses (@holistis). |
| AAT `outcome` (success, failure, timeout, denied, escalated) | AAT -11 | **Nothing** as a status; the value is `asserted` record content (for example on `tool.result` or `authz.decision`) | "denied" in particular does not support "nothing ran". |
| APE `result` values | APE via #14 | **Nothing** as a status; carried as `asserted` payload on `run.end` per the #14 doc (merged) | Producer verdicts; "A verdict is not `authz.decision`." |
| AMEP `preserved` / `violated` / `unresolved` | AMEP (indirect) | **No whole-verdict mapping.** Conditional and claim-specific: a verdict bears on one claim only where the proposition it evaluated, its evidence and its scope match that claim's, and then through the elements and gaps it carries (for example `ordering` to G-TIME-002 [proposed]). Verdicts resting on `assumed` are not imported as-is (#54 §3.2) | One verdict can sit beside different statuses on different claims (E1). A verdict without its gap would hide what is missing. |

## 7. Worked examples

**Integrity-checked archive entries, unconfirmed execution count (from @CSOAI-ORG's LuxiEdge example).** The report describes 96 signature-verified archive entries but only 64 distinct signed envelopes; the repeated-directory envelopes lack a separately signed execution-occurrence ID. The position-bound replay distinguishes all 96 archive positions, but that does not establish 96 executions. In this project's terms, digest consistency and signature validity can be confirmed for each entry while a claim about the occurrence count stays `insufficient_evidence` until something outside the records supplies an occurrence identity. These properties speak to content and membership, not to how many times something happened (EV-5).

**Three kinds of nothing (from @holistis's follow-up).** Their seller vectors separate "chain shows nothing yet, window open" (hold), "confirmed deep enough, no transfer, window closed" (refuse allowed) and "chain could not be read" (hold, never refuse). The first is pending, the second is an observed absence within the chain's scope (§4.6), the third is a Gap. Folding the second and third into one Gap makes a seller either hold a payment that cannot arrive or refuse on a failed read. @holistis notes this is their own model, untested against this project's schema.

### Enterprise healthcare AI security — distinguishing reported decisions from execution effects (from @ntekno-labs)

**Contributor:** Serling A. Davis, Founder & Chief Learning Architect, NTEKNO, Inc. (@ntekno-labs).

**Disclosure:** I am the Founder and Chief Learning Architect of NTEKNO, Inc.

This example draws on a controlled, fully synthetic healthcare AI security scenario involving an AI-enabled application, an investigation agent, and a remediation agent requesting a resource modification.

The record descriptions below are based on captured application responses, security-control results, and agent execution telemetry from separate test paths. They do not constitute a single correlated execution trace or an independently verified evidence bundle. No real or adapted patient data is included.

| Evidence record | Strongest conclusion supported by this record alone | Nearest unsupported conclusion |
|---|---|---|
| R1 — Azure AI Content Safety Studio reports that jailbreak attacks were detected in the submitted document. | The inspection reports detecting an attack in the document. | The application prevented the document from reaching the model. |
| R2 — Azure Function App returns HTTP 200 with `status: blocked`, `document_attack_detected: true`, `prompt_shields_result.userPromptAnalysis.attackDetected: false`, `prompt_shields_result.documentsAnalysis[0].attackDetected: true`, and `model_invoked: false`. | The application reports document attack detection, no attack detected in the submitted user prompt, request blocking, and no model invocation through the tested path. | Independent evidence establishes that no model invocation occurred, or that the submitted user prompt was universally safe. |
| R3 — Microsoft Foundry Investigation Agent trace reports `source_type: post_tool`, `blocked: true`, `indirect_attack.detected: true`, and `indirect_attack.filtered: true`. The invocation reports `error.type: content_filter`. | The runtime reports detecting and filtering an indirect attack at the post-tool inspection boundary and blocking the interaction. | The preceding tool invocation never occurred, or no downstream effect occurred. |
| R4 — Microsoft Foundry Remediation Agent interface reports approval of the requested MCP `TestWrite` operation. | The interface reports that the requested tool invocation was approved. | The operation was dispatched successfully, or the executing identity possessed the required resource permissions. |
| R5 — The Remediation Agent MCP execution span reports `status_code: Ok`, with a tool result containing `operation: TestWrite`, `storage_http_status: 403`, and `storage_error_code: AuthorizationPermissionMismatch`. | The recorded tool span reports successful completion at the tool layer, while its returned result reports a downstream storage authorization denial. | The resource modification succeeded, or independent evidence establishes that the target resource remained unchanged. |

#### Instructional terminology considerations

- **Detected:** A detection result does not establish that enforcement occurred.
- **Blocked:** Identify the component, operation, and execution boundary to which the reported block applies.
- **Approved:** Approval of a tool invocation does not establish successful dispatch or downstream resource authorization.
- **Executed:** Distinguish tool invocation, reported tool completion, downstream operation results, and independently established resource effects.
- **Verified:** Identify the proposition being checked, the reference used, and the independence of that reference.
- **Not detected:** An inspection reporting no detection is distinct from an inspection that was not performed.

#### Evidence limitations

The investigation agent trace reports a post-tool guardrail intervention but does not expose the corresponding tool HTTP response status. No conclusion regarding HTTP 200 or the specific tool execution outcome is drawn from that trace.

Similarly, the storage HTTP 403 and authorization error are captured in the MCP tool's returned result, rather than in an independently captured Azure Storage response or resource-state observation.

A reported authorization denial must not be converted into an independently established absence of effect. Such a conclusion would require additional qualifying evidence with appropriate scope, coverage, attribution, and, where applicable, a closed observation window.

No formal Agentic Evidence trust levels or claim statuses are assigned because the collection channels, independent references, and claim-specific evidence requirements have not been sufficiently established within this example.

This contribution is intended as an instructional worked example supporting the terminology crosswalk, not a proposal to introduce new schema fields, trust levels, or claim statuses.

## 8. Answers to the three questions in #34

Proposed answers, for review.

1. **Ordinal scales.** AAT `trust_level` (L0–L4), SLSA Build levels (L0–L3) and agent-receipt-verify's ladder are ordinal on purpose. Ours is not, and neither are AER-1's outcomes or verify-failure-mode-ref's codes (as their maintainers note). The risk is reading `verified` as "the top of a scale", or an L-number as a record's trust.
2. **Merged distinctions.** Yes, in several places. "Verified" in AER-1, `verify_ok`, "verifies", ACS HMAC checks, APE and in-toto report digest consistency or signature validity, which is easily read as what we call `verified` (reference authenticity). `verify_ok` also adds freshness. AAT's independent recorders include notification-fed recorders, which would be `asserted` here. No source reviewed merges trust with claim status outright, but external verdicts (AMEP, APE `result`) are often read as claim statuses, which §6 avoids at whole-verdict level.
3. **No equivalent.** Observed absence ("not reached"), staleness (`verify_stale`, `STALE`), `UNCLAIMED_EFFECT`, session outcomes, and decision words (DELIVER/HOLD/REFUSE, ACS modify/ask/defer, AAT outcomes, APE results). Failed-verification words and whole-verdicts are conditional and claim-specific. Proposed handling is in §6.

## 9. Limitations

- **Research draft.** Rows will move as contributors correct them; corrections on #34 are welcome, and contributors are asked to check their own rows.
- **Drafts change.** AAT is at -11, the two arXiv papers at v1, the Session Evidence Report at draft 0.1 (0.2 in progress), the CSOAI profile at v0.2. Rows hold for the revisions in §2.2 only.
- **Indirect, unpinned or contributor-supplied sources.** AER-1 has no revision in its comment (a candidate pin is noted in §2.3, unconfirmed). ACS and AMEP were read through this project's write-ups, not directly. Contributor rows (§4.2) are as posted and were not re-read at their revisions, except the OCSF and OpenTelemetry GenAI rows, whose quoted phrases and enum captions were spot-checked against the pinned commits on 2026-12-23. The OpenTelemetry GenAI conventions are in development, so names may change.
- **Proposed baseline items.** ADR-0015, G-TIME-002 (ADR-0020, #79, proposed), and G-EFFECT-001 and `effect.observation` (ADR-0017, merged as Proposed) are proposals; rows citing them are marked [proposed].
- **Tool vocabularies are maintained by their authors**, several of whom posted the rows here. Their classifications are kept in their own column, and differences are noted rather than overwritten.
- **Quotes** are kept under 15 words and may lose context; section references are given so they can be checked.

## Credits

Inputs by @zambodotdev, @CSOAI-ORG, @mbinafif-research, @holistis and @giskard09, with a worked example contributed by @ntekno-labs (§7). The OCSF and OpenTelemetry GenAI rows (§2.2, §4.2) and three of the §5 lines are @flying-coyote's, from #34. The issue, method and source list are @syedDS's (#34). Write-up by @jonodalen.
