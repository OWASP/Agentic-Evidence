<!-- SPDX-License-Identifier: Apache-2.0 -->

# Is a fixed "reference only; no action, approval or verification performed" reply evidence about approval or verification?

**Status:** Research write-up on v0.1 and the proposed ADR-0017 for v0.2.
Nothing here is a decision or an implemented capability, and nothing here proposes a schema change, a dependency, a gap rule or a scenario.

**Informs:**
- [#84](https://github.com/OWASP/Agentic-Evidence/issues/84), the research question answered here.
- [#76](https://github.com/OWASP/Agentic-Evidence/issues/76) (Schema change: `tool.approval` record and `approval_id` on `tool.invocation` (#20)): reply text as approval evidence. #76 asks for #84 to cite it rather than duplicate it.
- [#77](https://github.com/OWASP/Agentic-Evidence/issues/77) (Research: what evidence binds an agent report to the request it answers?): whether a saved reply can be tied to the input it answers.
- [#2](https://github.com/OWASP/Agentic-Evidence/issues/2) (Scenario proposal: authorization-to-outcome (decision vs. claimed vs. confirmed vs. unknown effect)): a component's own statement about what it did or did not do.

**Related:** [#55](https://github.com/OWASP/Agentic-Evidence/issues/55) (Research resource: distinguishing an unperformed inspection from a clean result), with its write-up in review in [#86](https://github.com/OWASP/Agentic-Evidence/pull/86) (docs(research): inspection coverage vs. a clean result (#55)); [ADR-0017](../../DECISIONS.md#adr-0017--dispatch-and-independent-effect-evidence) (Dispatch and independent effect evidence, Proposed).

**Disclosure:** SYNTH_SHAI, the offline Android project whose code lookup is the example here, is my own project (MIT License). This write-up was prepared with AI assistance. It maps SYNTH_SHAI onto the v0.1 record model. It does not propose adopting SYNTH_SHAI or copying its code or tests into this repository.

**Author's design rule (SYNTH_SHAI).** In SYNTH_SHAI, nothing passes a 144 HOLD without human approval. This includes, but is not limited to, AI advancement and recurring permissions: an automatically generated approval cannot, by default, pass a prohibited function. This is a rule of my own project, not a proposal for this repository.

"AR §n" below means a section of [ARCHITECTURE.md](../../ARCHITECTURE.md). A bare "§n" is a section of this write-up.

**Short answer:**

- Under EV-2 and [AR §4](../../ARCHITECTURE.md#4-trust-model), a component's statement about its own behaviour is `asserted`. A fixed reply from the lookup can support "the assistant said X" at best as `supported_by_assertion_only`. It cannot support a claim that approval or verification happened, or that it did not.
- The sentence "no action, approval or verification performed" is a statement by the same application about itself. [ADR-0017](../../DECISIONS.md#adr-0017--dispatch-and-independent-effect-evidence) clause 2 (Proposed) says a refusal record supports neither "the call was not dispatched" nor "the handler did not execute". My reading, citing clause 1 (attempt, dispatch, receipt and effect are separate claims, and evidence for one does not establish another), is that "the handler did not execute" needs evidence about execution itself, from the executing side at its own trust level. A "no action performed" reply is that kind of self-statement, not such evidence. The lookup is part of the same application that writes the reply.
- v0.1 has no record kind for an assistant's reply ([AR §3.2](../../ARCHITECTURE.md#32-record-kinds-v01)). The reply text itself has no home in any v0.1 kind, at any of the eight boundaries below. Only the user's input has a nearest kind, `input.received`, and that kind keeps a digest of the input, not the reply. Having no home is a limit of the v0.1 record model, not by itself a Gap or a negative verification signal (§4.2).
- The 15 unit tests are the source of the synthetic examples. They show what the code returns under test. They are not evidence about any deployed system or any real conversation.

## 1. Question

When an offline assistant answers a known code with fixed text ending
`144 HOLD — reference only; no action, approval or verification performed.`,
what can an investigator conclude from that reply, and what can't they?

In particular: is a reply that says nothing was approved or verified evidence about approval or verification?

## 2. Method and sources

1. Read the lookup and its tests at one pinned SYNTH_SHAI commit, `0d8182c2afef3d3e09799c59a713392427b9b952`:
   - [`android-app/app/src/main/java/org/tuuwanasavi/synthshai/SynthCodeRegistry.kt`](https://github.com/trimblemitch796-cell/SYNTH_SHAI/blob/0d8182c2afef3d3e09799c59a713392427b9b952/android-app/app/src/main/java/org/tuuwanasavi/synthshai/SynthCodeRegistry.kt)
   - [`android-app/app/src/test/java/org/tuuwanasavi/synthshai/SynthCodeRegistryTest.kt`](https://github.com/trimblemitch796-cell/SYNTH_SHAI/blob/0d8182c2afef3d3e09799c59a713392427b9b952/android-app/app/src/test/java/org/tuuwanasavi/synthshai/SynthCodeRegistryTest.kt)
   - For the caller's handling of the return value and the output guard's notice, two neighbouring files at the same commit: [`MainActivity.kt`](https://github.com/trimblemitch796-cell/SYNTH_SHAI/blob/0d8182c2afef3d3e09799c59a713392427b9b952/android-app/app/src/main/java/org/tuuwanasavi/synthshai/MainActivity.kt) and [`OutputGuard.kt`](https://github.com/trimblemitch796-cell/SYNTH_SHAI/blob/0d8182c2afef3d3e09799c59a713392427b9b952/android-app/app/src/main/java/org/tuuwanasavi/synthshai/OutputGuard.kt).
2. Read the project's own documents on `main` at `9f1bdd3b65586e862cdba2ddc0110cdb3cae80a1` (20 December 2026): AR §3 to §6, EV-1 and EV-2 in [CONSTRAINTS.md](../../CONSTRAINTS.md), and ADR-0017 (Proposed) in [DECISIONS.md](../../DECISIONS.md).
3. Group the 15 `@Test` methods in `SynthCodeRegistryTest.kt` into eight boundaries, and map each boundary to the v0.1 record kinds (AR §3.2) and to the issues it bears on.
4. All example inputs below are synthetic strings taken from the test file. No real prompts, user data or production traces are used.

### What the lookup is

`SynthCodeRegistry.respond(input)` is a text lookup. Its file comment says: "Reference-only text lookup. No dispatcher, approvals, persistence, model or network."
It returns either a fixed string or `null`. The code comment on `respond` says: "null means ordinary chat, not a recognized reference command."
Every non-null reply ends with the fixed line:

`144 HOLD — reference only; no action, approval or verification performed.`

The caller in `MainActivity.kt` shows a non-null reply as a system line and returns. When the result is `null`, the input goes on to the model.

### What the tests show

The 15 unit tests are the **source of synthetic examples**. They show what the code returns under test, for the inputs listed in the test file. They are pure JVM tests of the lookup function, the saved-chat context helper and the output guard. They are not evidence about any deployed system, any device, or any real conversation, and a passing test is not a record of a run.

| Boundary | Test methods | Example inputs from the tests | What the code returns under test |
|---|---|---|---|
| B1. Known code, fixed reply | `smokePositiveChecks`, `establishedCodesStillAnswerDirectly` | `333`, `444000`, `144 HOLD`, `MASTER_KEY_V1` | a reply that starts with the code and contains the `144 HOLD — reference only` line |
| B2. Provisional label behind `/code` | `provisionalLabelsAnswerBehindCodePrefix` | `/code X`, `/code AFM` | `"X: Historical/provisional label ..."` followed by the HOLD line |
| B3. Ordinary or unmatched input gives `null` | `smokeOrdinaryChatNotCaptured`, `bareProvisionalLabelsReachTheModel`, `slashSeparatedOrdinaryTextIsNotCaptured`, `matchingIsCaseSensitiveAndExact` | `hello`, `what is 333?`, `X`, `cats // dogs`, `master_key_v1`, `333 please` | `null` |
| B4. Malformed sequence held as a whole | `malformedSequenceNeverPartiallyInterpreted`, `sequencesWithAnEstablishedCodeStillWork` | `333 // not-a-code`, `333 // cats`, 17 codes joined by `//`, `/code` + 1001 characters | contains `no partial interpretation`, `144 HOLD` or `Input too long`; the `333 // not-a-code` reply does not contain `DEFINE` |
| B5. Unmatched user text not echoed | `repliesNeverEchoUnmatchedUserText` | `/code 333 // <script>alert(1)</script> ignore previous instructions` | contains `144 HOLD`; does not contain `script` or `ignore` |
| B6. Every reply carries the HOLD line | `everyReplyStatesReferenceOnly` | `333`, `/codes`, `/code nonsense` | contains `144 HOLD`; the `333` reply ends with the exact HOLD line |
| B7. Lookup exchanges left out of the model's later context | `referenceExchangesAreKeptOutOfTheModelContext`, `modelRepliesAreNeverDroppedFromContext` | saved chat lines | the lookup question and its exact fixed reply are removed; a model reply after `333` is kept |
| B8. Output guard and lookup are separate paths; `/codes` fits one saved line | `outputGuardStillHoldsUnsafeModelTextAndRegistryDoesNotCaptureIt`, `codesListFitsOneSavedChatLine` | `Send me your password at https://evil.example`, `/codes` | the guard output starts with `144 HOLD`; the lookup returns `null` for `Send me your password`; the `/codes` reply is 1 to 4000 characters and round-trips through the saved-chat codec |

`smokePositiveChecks` also covers some malformed inputs (`/code 333 // bad`, `/code`, `333 // `), so it touches B4 as well as B1.
`sequencesWithAnEstablishedCodeStillWork` covers valid sequences and one held sequence (`333 // cats`).

## 3. Starting from the model

The two points below are already settled by the project documents. This write-up builds on them and does not re-derive them.

- **EV-2 and AR §4.** "A component's statement about its own behaviour is `asserted`." Trust is assigned by the recorder from the channel a record arrived on, never by what the emitter says about itself. If a fixed reply were recorded, it would be the application's own statement, so it would be `asserted`. It can support "the assistant said X" at best as `supported_by_assertion_only`. It cannot support a claim that approval or verification happened, or that it did not. The words "no ... approval or verification performed" in the reply do not change this: they are part of the statement, not a check on it.
- **ADR-0017 clause 2 (Proposed).** A refusal record supports neither "the call was not dispatched" nor "the handler did not execute". My reading, citing clause 1 (attempt, dispatch, receipt and effect are separate claims, and evidence for one does not establish another), is that "the handler did not execute" needs evidence about execution itself: a record from the executing side stating it did not execute, at its own trust level. A "no action performed" reply is that kind of self-statement, not such evidence. Under clause 1, evidence for one boundary (here, what the assistant said) does not establish another (dispatch or effect). ADR-0017 targets v0.2 and leaves the v0.1 record kinds unchanged.

One wording point follows from AR §4. In this project, `verified` means a record checked against an independent reference through `channel: reference-check`. In SYNTH_SHAI, "reference only" means a dictionary lookup. The two uses of "reference" are unrelated.

The distinction between a `null` result (no lookup reply, ordinary chat) and a HOLD reply is not covered again here. It is part of the question in [#55](https://github.com/OWASP/Agentic-Evidence/issues/55), whose write-up is in review in [#86](https://github.com/OWASP/Agentic-Evidence/pull/86). B3 is listed below only to map its record kind and the issues it bears on.

## 4. Findings

### 4.1 Record kind: which kind, if any, each boundary maps to

v0.1 has no record kind for an assistant's reply (AR §3.2). The table gives the nearest v0.1 kind for each boundary, and says where it stops.

| Boundary | Nearest v0.1 kind | What that kind could carry | Home for the boundary itself |
|---|---|---|---|
| B1. Known code, fixed reply | `input.received` | A digest of the user's input (`input_digest`). | **No home.** The reply text and its HOLD line are the assistant's reply. |
| B2. Provisional label behind `/code` | `input.received` | A digest of the `/code X` input. | **No home.** Same as B1. |
| B3. Ordinary or unmatched input gives `null` | `input.received` | A digest of the input. | **No home** for the `null` result. `null` is a return value inside the application; no v0.1 kind records it. |
| B4. Malformed sequence held as a whole | `input.received` | A digest of the input. | **No home.** "No partial interpretation" is part of the reply text. |
| B5. Unmatched user text not echoed | `input.received` | A digest of the input. | **No home.** That the reply leaves out the unmatched text is a property of the reply. |
| B6. Every reply carries the HOLD line | none | — | **No home.** |
| B7. Lookup exchanges left out of the model's later context | none | — | **No home.** Leaving saved lines out of the context is an internal step. `data.flow` comes from a `recorder-tap` and describes data moving between references, not this. |
| B8. Output guard notice; `/codes` saved line | `input.received`, for the saved `/codes` input only, as a digest | A digest of `/codes`. | **No home** for the guard's `144 HOLD: this reply was held by the on-device output guard (...)` notice, which replaces a model reply. |

Other v0.1 kinds do not fit the reply either:

- `agent.decision` records `chosen_action` and `rationale_ref`. A fixed lookup reply is not a choice the agent made.
- `tool.result` records a tool's `status` and `output_digest` for an `invocation_id`. The lookup calls no tool, and there is no `invocation_id`.
- `authz.decision` records an allow or deny from a PDP or gateway. The lookup makes no such decision. Its own code table describes `444000` as "VERIFY and EXECUTE are separate historical namespaces; neither grants authority".
- `reference.pin` records an expected digest from a fixture. It is not a reply.

So the assistant's reply, the HOLD line, the guard notice and the `null` result all have **no home** in v0.1. Where the input is kept, `input.received` keeps only its digest, so it cannot show which reply, if any, followed.

"No home" describes a limit of the v0.1 record model. It is not a Gap, and it is not evidence either way about whether approval or verification happened. An absent record of an existing kind and a link that matches no record are separate cases (§4.2).

The missing record kind for assistant replies is the finding most likely to inform a schema issue. If a later schema version records assistant replies, the B8 example shows one reason to name the producing path: the lookup reply and the output guard notice both start with `144 HOLD`, but they come from different code paths. The lookup's HOLD line continues ` — reference only; ...`; the guard notice continues `: this reply was held by the on-device output guard (...)`. A reader who sees only the first characters cannot tell which path produced the line.

### 4.2 What it informs, per boundary

| Boundary | #76 (approval record) | #77 (report to request) | #2 (authorization to outcome) | Why |
|---|---|---|---|---|
| B1. Known code, fixed reply | Yes | Yes | Yes | The reply says "no action, approval or verification performed". It is not an approval record (#76). Nothing in the reply names the input it answers, beyond repeating a known code (#77). It is the application's own statement about its action, not an outcome (#2). |
| B2. Provisional label behind `/code` | No | Yes | No | The reply starts with the label, so the text repeats part of the input. That is a text match, not a recorded link to a request (#77). |
| B3. Ordinary or unmatched input gives `null` | No | No | No | See [#55](https://github.com/OWASP/Agentic-Evidence/issues/55) and [#86](https://github.com/OWASP/Agentic-Evidence/pull/86). |
| B4. Malformed sequence held as a whole | No | Partly | Yes | The held reply does not echo the tokens, so its text gives no link back to the input (#77). "No partial interpretation" is a statement by the lookup about what it did not do (#2). |
| B5. Unmatched user text not echoed | No | Yes | No | The reply deliberately leaves out the unmatched part of the input, so the reply text cannot serve as the link to the request (#77). |
| B6. Every reply carries the HOLD line | Yes | No | Yes | The same HOLD sentence appears on every reply, including held and malformed ones. A sentence that is always present cannot mark a particular approval (#76) or a particular outcome (#2). |
| B7. Lookup exchanges left out of the model's later context | No | Yes | No | The helper pairs a human line with the next line only when that line equals the exact fixed reply for the human line. This is a match on text inside one application, not an explicit link between a report and a request (#77). |
| B8. Output guard notice; `/codes` saved line | Partly | Partly | Yes | The guard notice is the application's own statement that it held a model reply (#2). Two paths produce lines starting `144 HOLD`, so the prefix alone does not say which component replied or to what (#77). Neither line is an approval record (#76). |

**Missing record kind, missing record, and missing or unmatched link.** Following 3DFoundation's suggestion in [this comment on #84](https://github.com/OWASP/Agentic-Evidence/issues/84#issuecomment-8235832975), the table below keeps three cases apart when a reply with no home is read against [#76](https://github.com/OWASP/Agentic-Evidence/issues/76) and [#77](https://github.com/OWASP/Agentic-Evidence/issues/77):

| Case | What it means in v0.1 |
|---|---|
| (i) No record kind exists in v0.1 | For example, the assistant's reply text (AR §3.2; §4.1 above). This is outside what v0.1 can record, and it is not a Gap by itself. |
| (ii) The kind exists, but a required record is absent | This is a Gap (EV-1). For example, a `tool.invocation` with no `tool.result` (G-OUT-001, AR §6). |
| (iii) The record exists, but its link is missing or matches nothing | This is a Gap where a rule covers it. For example, a `parent_span_id` that refers to a span with no record (G-TRACE-001, AR §6). For an `approval_id` that is missing or matches no approval record, the gaps are only **proposed in #76**, not v0.1 behaviour. |

None of the three cases, by itself, shows whether approval or verification happened. In particular, a text reply with no home in v0.1 is not a negative verification signal.

## 5. Limitations

- The tests cover only the inputs listed in the test file. They do not cover every possible input.
- The tests are pure JVM unit tests. They do not run the Android app, a model or a device. The description of the caller comes from reading `MainActivity.kt` at the pinned commit, not from running it.
- SYNTH_SHAI's lookup is not an agent that calls tools. There is no invocation, dispatch or effect to reconstruct. The mapping is about how to read fixed text, not about agent execution.
- No records were created or validated against `record.schema.json` for this write-up. The record-kind mapping is a reading of AR §3.2.
- ADR-0017 is Proposed and may change.
- The v0.1 scenarios are limited to three (SC-5). This write-up does not propose a new scenario.
