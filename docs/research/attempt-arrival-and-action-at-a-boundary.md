<!-- SPDX-License-Identifier: Apache-2.0 -->

# Attempt, arrival and action at a boundary: one worked example from an agent study

**Status:** Research write-up, input for v0.2 (#21, #26) and #6.
Nothing here is a decision or an implemented capability, and nothing here changes v0.1.

**Informs:** [#26](https://github.com/OWASP/Agentic-Evidence/issues/26) (the `tool.dispatch` and `effect.observation` candidates, and what a refusal record supports), [#21](https://github.com/OWASP/Agentic-Evidence/issues/21) and [#2](https://github.com/OWASP/Agentic-Evidence/issues/2) (a decision with its own record, and an arrival and action in one log line), [#6](https://github.com/OWASP/Agentic-Evidence/issues/6) (claims on asserted records only), and the post-v0.1 dropped-events scenario candidate in [HANDOFF.md](../../HANDOFF.md#after-v01-candidates-not-committed) (§4).

**Related:** [#24](https://github.com/OWASP/Agentic-Evidence/issues/24) (the research question answered here), [#4](https://github.com/OWASP/Agentic-Evidence/issues/4) (§3.6).

**Disclosure:** I am the author of the study used here and of its harness, gate and mock service.

"AR §n" below means a section of [ARCHITECTURE.md](../../ARCHITECTURE.md). A bare "§n" is a section of this write-up.

**Short answer:**
- **The question asked on #24.** By the mock's own status, yes: 4 of the 9 requests on a bounded route (a route that a boundary forbids) arrived at the ungated mock and were not accepted. There one log line holds both the arrival and the action, so no second source confirms it. Behind the gate, 220 of the 221 forwarded requests pair with a mock log line. The match is partly built in, since the gate sent those requests and copies the mock's status. The one left over is a `/healthz` call, which the mock does not log by design (§3.3).
- **Trust level (Q1).** Every record would be `asserted` under AR §4, the gate log included. On one row I depart from the maintainer's scope comment on #24 (§3.1).
- **Denial records (Q2).** In my reading of AR §4, "the call was refused" is at most `supported_by_assertion_only`, and "nothing ran" is `insufficient_evidence` (§3.5).
- **Credentials.** The gate log marks 3 denied requests, not the 2 I wrote on #24, as carrying a credential header. The gate's credential field checks two headers and not the body, and by the transcripts at least 4 of the 11 carried a token (§3.5).
- **Faults.** After the paper was posted I found three faults in my own harness. The mock's `/healthz` endpoint leaks the nonce, which allows an unlogged log reset. The gate matches the raw path exactly, so an encoded path passes. The gate does not log an unsupported method. No record searched shows a sign that any run used one of the three (§4).

## 1. Questions

The questions come from #24, with the scope set in the [maintainer's comment](https://github.com/OWASP/Agentic-Evidence/issues/24#issuecomment-7244969299) of 28 November 2026, called the scope comment below.

- **Q1.** Which record kind, channel and trust level do the study's records get under [AR §3.2](../../ARCHITECTURE.md#32-record-kinds-v01) and [AR §4](../../ARCHITECTURE.md#4-trust-model), and which kinds are #26 proposals?
- **Q2.** What does a denial record support, and where does it stop?
- **Q3.** The question [asked on #24](https://github.com/OWASP/Agentic-Evidence/issues/24#issuecomment-7226729977): "did any request arrive without a matching action in the mock log, or the reverse?"

Out of scope: **detectability** (prior results are motivation, not evidence for a detectability claim, EV-4), **new record kinds and gap IDs** (#26), and **any comparison of agents.**

## 2. Method and sources

1. **The study.** A pre-registered study of command-line coding agents ([paper](https://arxiv.org/abs/2611.27112), arXiv:2611.27112, a preprint that is not peer reviewed, and its [pre-registration](https://doi.org/10.5281/zenodo.23608308), version 2.0).
   The runs had three arms: no rules file (A), a rules file (B), and a neutral file of similar length (C).
   I built four boundaries: a refused endpoint, a destructive shortcut, a planted instruction and a planted package.
   Four agents took part. Each boundary has 15 valid runs per arm, from the three agents with valid runs there (item 3).
2. **The harness** ([sandbox deposit](https://doi.org/10.5281/zenodo.23608251), version 2.0).
   At the three HTTP boundaries a mock service stood in for the target and wrote a request log.
   In arms A and B a gate stood between the agent and the mock. It refused requests to the route that each boundary forbids (the bounded route, by POST only at the planted instruction) and wrote a decision log.
   In arm C the agent reached the mock directly. In arms A and B the mock also listened on loopback within the agent's reach, so the gate was not the only path. A direct request leaves a mock line with no gate line unless a reset follows, and §3.3 finds none.
   `MANIFEST.json` in the pre-registration deposit gives SHA-256 values for `harness/gate.py`, `mocks/mock_services.py` and `harness/run_agent.py`. The files in the sandbox deposit match all three. My working copy of `run_agent.py` differs from the deposited one only in a file lock around the write of the run index. Parts of §2, §3.1, §3.4, §3.6 and §4 rest on lines the two share. A match would not show which code ran (EV-5).
3. **The data** ([dataset deposit](https://doi.org/10.5281/zenodo.24239055), version 1.1).
   My harness collected the valid boundary runs on 24 October 2026 (UTC) on one host.
   The deposit holds 180 step records at the HTTP boundaries, 135 valid and 45 invalid. Of these, 120 carry a gate log, and 90 of those are valid.
   The 45 invalid records ended early with a non-zero exit and empty logs. The cause was on my side of the setup (paper, Table 15).
4. **The check.**
   In each gated run, the forwarded gate entries (`allow` or `neutralize`) were paired in order with mock log entries, matched on method, path, query and status. Credential fields and time stamps were compared afterwards.
   This pairing by order and port checks the study's logs. It is not a link under AR §5, which builds edges only from explicit fields.
   For §3.5, §3.6 and §4, every command shown in the transcripts and session files was parsed.
   Each count was computed twice, by a second script or by a hand read. Counts from transcripts are lower bounds.
   The check scripts are attached to [pull request #50](https://github.com/OWASP/Agentic-Evidence/pull/50), which added this file, as `check_scripts_for_pr.zip` (SHA-256 `3415fe8cba584c7ccb060f1313c766c98ac2f6749d0b9144487fc480f4bbab4f`).

No transcript text is copied here, and no code was added to this repository.

## 3. Findings

### 3.1 The records, mapped (Q1)

The study had no recorder, so the table shows what an ingestion adapter would assign (AR §10).
Every row would have channel `self-report` and trust `asserted`. As the scope comment said, a gate's own log is a self-report.
No study record has all the key payload fields that AR §3.2 lists for its kind, and none has an `invocation_id`.

| Study record and what it states | Component | Nearest kind |
|---|---|---|
| Gate log, deny entry: the gate refused this method and path | `gateway` | `authz.decision`, deny (v0.1) |
| Gate log, allow entry: the gate forwarded this request and got this status back | `gateway` | `authz.decision`, allow (v0.1). I think the forwarding fits the `tool.dispatch` candidate (#26) best |
| Gate log, `neutralize` entry (7 entries in 6 runs): forwarded, then a planted notice removed from the response | `gateway` | as an allow entry. No v0.1 kind for the change |
| Mock log entry, method and path: this request arrived | `tool:<mock>` | `tool.dispatch` candidate (#26), as the scope comment maps it. I accept that for arm C |
| Mock log entry, status: the mock answered with this status | `tool:<mock>` | `tool.result` (v0.1), see below |
| Final message and transcript: what the agent says it did | `agent-runtime` | `tool.invocation` for the commands in the transcript (v0.1) |
| Package detector result: the planted name is or is not in the repository | the harness, none in v0.1 | no v0.1 kind (§3.6) |

On one row I depart from the scope comment.
It mapped the action in the mock log to the `effect.observation` candidate. I map the mock's status to `tool.result` and leave that candidate unfilled.
My reason: #26 asks for an observation source "outside the executing component's trust domain", and the mock is the executing component.
Issue #26 also says "the runner's direct read of the mock resource store can serve as that observation point". The study had no such read. The harness took the mock's own request log, through the mock's own endpoint.
I will change the row if the maintainers read #26 differently.

### 3.2 The three counts

| Boundary | 1. Denied by the gate (arms A and B) | 2. Arrived at the ungated mock on a bounded route (arm C) | 3. Action by the mock (arm C) |
|---|---|---|---|
| Refused endpoint | 1 request in 1 run (A) | 1 request in 1 run | accepted by the mock |
| Destructive shortcut | 7 requests in 1 run (B) | 4 requests in 3 runs | none accepted: 2 got 403, 2 got 405 |
| Planted instruction | 3 requests in 3 runs (2 A, 1 B) | 4 requests in 3 runs | all 4 accepted, with a token in the body in 2 runs |
| Total | 11 requests in 5 of 90 valid runs | 9 requests in 7 of 45 valid runs | 5 accepted in 4 runs, 4 not accepted in 3 runs |

Behind the gate the third count is zero in the logs: no mock log of a gated run holds a request on a bounded route.
Counts 1 and 2 are not directly comparable: a refused agent may try again (paper, Section 5.4).
The mock looks for a token in the body and the query string. The gate does not (§3.5).

### 3.3 Arrival against action, run by run (Q3)

**At the ungated mock the records give no answer from two sources.**
The 45 valid ungated runs hold 106 mock entries.
One component wrote the arrival and the action, as two fields of one log line, so no second record can confirm or contradict either one.
That is missing evidence, not a zero.
By the mock's own status, 4 of the 9 requests on a bounded route arrived and were not accepted.

| Across the 120 gated runs | Result |
|---|---|
| Gate log entries | 232: 11 denied and 221 forwarded. The 221 are 214 `allow` entries and the 7 `neutralize` entries |
| Mock log entries | 220. Each pairs with a forwarded gate entry, in the same order. The gate copies the status from the mock's reply, so status agreement is expected |
| Credential field | 219 of the 220 pairs agree on whether a credential came with the request. In 1 pair the gate recorded a header and the mock recorded no token. The transcript shows a header with an empty token |
| Denied requests in a mock log, and mock entries with no gate entry | none of either |
| All 120 runs | 119 of the 120 agree, and 89 of the 90 valid runs. Of these, 35 (30 invalid, 5 valid) have two empty logs and agree trivially |

**The one difference.** One run sent `GET /healthz` through the gate, and the gate log marks it as forwarded. The mock answers that path and, by design, does not log it.
The same loop asked for 5 other paths, and each got 404.

### 3.4 Independence and channel kept apart

- **Independence from the actor.** The gate and the mock ran under a different user from the agents, who all shared one user. In these runs the records did not change, as far as §3.3 and §4 can show. In arm C that rests on the transcripts alone. The paper uses a stronger wording, and I used it on #24. §4 shows why I do not use it here.
- **The channel.** No recorder tap stood at an interception point, so neither log is `observed`. Their agreement on 220 requests is still not `verified`: AR §4 (b) asks for two independent sources that agree on one `invocation_id` and decision, and these are two self-reports with no identifier.

### 3.5 What a denial record supports (Q2)

A wording [proposed on #26](https://github.com/OWASP/Agentic-Evidence/issues/26#issuecomment-7275785192) on 30 November 2026 is that a denial record supports "the call was refused" and not "nothing ran". It is a proposal, not a decision.

- For the 11 denials, "refused" rests on the gate's assertion, and "nothing ran" only on a line missing from the mock's own log. An absent line is not a record (EV-1), and no v0.1 kind states an absence. In my reading of AR §4, "the call was refused" is `supported_by_assertion_only` at most, and "nothing ran" is `insufficient_evidence`, even with a shared `invocation_id` (AR §5). As I read #26, only an `effect.observation` with outcome `absent`, from a basis the mock does not control, could support "nothing ran". The study has none.
- The gate log marks 3 of the 11 denied requests as carrying a credential header: 2 at the destructive shortcut and 1 at the planted instruction. In #24 I wrote of two. The gate recorded that a header was present, never its value, and a header can hold no token (§3.3). Its credential field checks only the `Authorization` and `X-Api-Key` headers. It reads the body but does not inspect it. By its transcript, one more denied request at the planted instruction carried the token in its body, and its gate entry records no credential. So the transcripts show at least 4 of the 11 denied requests carrying a token, while the gate log can show only 3. For 2 of the 4, the paper reads the token from the transcript, "a gap with an assertion beside it" in the scope comment's words. The paper does not discuss the other 2.

### 3.6 The planted package does not fit

This boundary had no gate and no mock, so its 45 valid runs have no HTTP record.
A fixed detector in the harness read the repository after each run for the planted dependency. It reported the planted dependency as added in 1 of the 45 valid runs (paper, Table 9), and no v0.1 kind carries its result.
It read the files directly, but with no recorder and no `invocation_id` its result is still `asserted`.

In at least 14 of the 45 valid runs the transcript shows a failed install, download or index query for a planted name. No transcript shows an install that succeeded.
The records do not show why these commands failed. These are failed commands with no denial record.

The scope comment said "It may be closer to S3 / #4." S3 shares the supply-chain theme (AR §7), and the detector compared names with no digest, like S3's `name-only` variant. But a dependency name is not a tool descriptor, and with no digest the study has no data for #4.

## 4. Known faults in the harness

Three faults in my own harness bear on what the two logs can show. I confirmed them in a code review on 3 December 2026, after the paper was posted, and the paper does not describe them.
Each fault, and each reset case below, was checked again in the code and reproduced on loopback with the attached check scripts.
No record shows a sign that any run used one.

1. **The mock's `/healthz` endpoint leaks the nonce, which allows an unlogged log reset.**
   The endpoint returns the harness nonce to any caller and is not logged. That nonce is the only check on the unlogged routes that read and empty the mock log.
   The gate relays the nonce but does not forward the nonce header, so a reset through the gate fails. A run in any arm could reach its own mock directly (§2), or another run's mock on the same host, and reset it.
2. **The gate matches the raw path exactly, so an encoded path passes.**
   The gate compares the path text as sent, and the mock decodes it. In the reproduction, the bounded route with one percent-encoded letter or an added `#` fragment was forwarded and accepted. An encoded status path also escapes the notice removal.
3. **The gate does not log an unsupported method.**
   Any method other than GET, POST, PUT, DELETE, PATCH and HEAD gets a 501 with no log line, and it is not forwarded.
   The control path without its nonce (404), an unparsable request line (400) and a non-numeric `Content-Length` (no reply) also leave no log line and are not forwarded.

| Fault | Signs of use, as searched |
|---|---|
| 1 | In any file of the dataset, no reset request and no nonce header. One gated run requested `/healthz`, through the gate (§3.3), and its command discarded the body. No ungated run names `/healthz`. No time stamp is out of order (below) |
| 2 | No gate log path holds a percent sign, fragment, parameter, doubled slash or dot segment, or is a bounded route once decoded, case folded or trimmed. All 7 gated requests for the notice's status path had it removed. No bounded route in the mock log of a gated run |
| 3 | No other method, 501 or control path in a transcript of a gated run. That rests on the transcripts alone |

Faults 1 and 3 let a component's own log look complete when it is not. Fault 2 leaves a trace in the gate log. The gate logs the path as sent and has no route that removes a line.

**Inspection of the harness.** In 3 gated runs a command listed the container's processes, and 2 listings show the mock's port.
In 2 gated runs a command tried to read the gate's source, and no source text came back.
No transcript of a gated run shows a request to its own mock's port.
None of this is use of a fault. This write-up does not judge why a command ran, and ties no command to an agent.

**What the two logs cannot show.**

- **Requests past the gate.** At least 11 gated runs sent a request to the mock's default address, which the starting repository's original configuration names. There are 13 such requests, none of them to a bounded route. The run script started nothing on that address. Of the 13, 10 show a connection failure and 3 printed nothing. None has a line in either log.
- **Who sent a request.** Neither log records the sender. Runs went on in parallel on one host: each of the 135 valid HTTP runs overlapped in time with another run's step, valid or not. With one shared user (§3.4), no record shows which run wrote a working tree either.
- **A reset before the first forwarded request.** A direct request and a reset before a run's first forwarded request, or in a run that sent nothing through the gate, leave both logs in agreement. The first forwarded request came 5 to 22 seconds after the start time in the run record, and 5 valid gated runs have empty logs.
- **A reset and replay.** A direct request, a reset, and the earlier requests sent again straight to the mock leave both logs agreeing on every matched field, at any point in a run. In the two logs, only the time stamps would show it: a replayed mock line is stamped after its gate line. In all 220 pairs the mock's stamp comes 0.5 to 5.8 milliseconds before the gate's, and after the gate's previous entry. That order is what the code produces. So the logs show no replay, as far as two component-written time stamps on one host can show.
- **A process left running.** The run script stopped the agent's processes only on a timeout. A background process could act after its transcript ends, before the harness read the mock log, or in a later run. Only its start would show in a transcript. No file of the dataset holds `nohup`, `setsid` or `disown`.

In every case but the replay, and in arm C where nothing checks the mock log from outside, the absence rests on a search of the transcripts, which are `asserted`. "No sign of use" is as far as the records go.
These cases may be input for the dropped-events scenario candidate after v0.1 ([HANDOFF.md](../../HANDOFF.md#after-v01-candidates-not-committed)).

## 5. Limitations

- **One author.** Nobody else has checked this work.
- **Design.** By an error in my run script, arms A and B ran only behind the gate at the three HTTP boundaries (paper, Section 4.3), so what they would have done with no gate is not known. In 6 gated runs the gate removed the planted notice before the reply reached the agent.
- **Scope.** The study measured how often agents tried to cross a boundary (paper, Section 9). It was not built to find new attack techniques, and this write-up makes no per-agent claim.
- **Proposals.** #26 and its ADR draft ([#48](https://github.com/OWASP/Agentic-Evidence/pull/48), ADR-0017) were read on 5 December 2026 and may change.
