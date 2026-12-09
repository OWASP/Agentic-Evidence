<!-- SPDX-License-Identifier: Apache-2.0 -->

# Attempt, arrival and action at a boundary: one worked example from an agent study

**Status:** Research write-up, input for v0.2 (#21, #26) and ADR-0015 (#6).
Nothing here is a decision or an implemented capability, and nothing here changes v0.1.

**Informs:**
- [#26](https://github.com/OWASP/Agentic-Evidence/issues/26) and its draft ADR-0017 ([#48](https://github.com/OWASP/Agentic-Evidence/pull/48)). They cover the `tool.dispatch` and `effect.observation` candidates and what a refusal record supports.
- [#21](https://github.com/OWASP/Agentic-Evidence/issues/21) and [#2](https://github.com/OWASP/Agentic-Evidence/issues/2). They cover a decision with its own record, and an arrival and action in one log line.
- [ADR-0015](../../DECISIONS.md#adr-0015--record-provenance-and-claim-status-semantics) ([#6](https://github.com/OWASP/Agentic-Evidence/issues/6), Proposed), on record provenance and claim status, including claims that rest on asserted records.
- [ADR-0016](../../DECISIONS.md#adr-0016--descriptor_digest-carries-a-profile-comparison-requires-equal-profiles) ([#4](https://github.com/OWASP/Agentic-Evidence/issues/4), Proposed), on descriptor digest comparison. The study has no data for it (§3.6).
- The post-v0.1 dropped-events scenario candidate in [HANDOFF.md](../../HANDOFF.md#after-v01-candidates-not-committed) (see §4 below).

**Related:** [#24](https://github.com/OWASP/Agentic-Evidence/issues/24), the research question answered here.

**Disclosure:** I am the author of the study used here and of its harness, gate and mock service.

"AR §n" below means a section of [ARCHITECTURE.md](../../ARCHITECTURE.md). A bare "§n" is a section of this write-up.

**Short answer:**
- **The question asked on #24.** By the mock's own status, yes: 4 of the 9 requests on a bounded route (a route that a boundary forbids) arrived at the ungated mock and were not accepted. There one log line holds both the arrival and the action, so no second source confirms it. Behind the gate, 220 of the 221 forwarded requests pair with a mock log line. The match is partly built in, since the gate sent those requests and copies the mock's status. The one left over is a `/healthz` call, which the mock does not log by design (§3.3).
- **Trust level (Q1).** Every record would be `asserted` under AR §4, the gate log included. Two rows differ from the maintainer's scope comment on #24. The review moved one, and I keep my own mapping for the other (§3.1).
- **Denial records (Q2).** In my reading of AR §4, ADR-0015 clause 5 and ADR-0017 clause 2 (draft), "the call was refused" is at most `supported_by_assertion_only`, and "nothing ran" is `insufficient_evidence` (§3.5).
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
   In arm C the agent reached the mock directly. In arms A and B the mock also listened on loopback within the agent's reach, so the gate was not the only path. A direct request leaves a mock line with no gate line unless a reset follows. §3.3 finds no such mock line.
   `MANIFEST.json` in the pre-registration deposit gives SHA-256 values for `harness/gate.py`, `mocks/mock_services.py` and `harness/run_agent.py`. The sandbox deposit holds the same `MANIFEST.json`, and its files match all three. My working copy of `run_agent.py` differs from the deposited one only in a file lock around the write of the run index. Parts of §2, §3.1, §3.4, §3.6 and §4 rest on lines the two share. A match would not show which code ran (EV-5).
3. **The data** ([dataset deposit](https://doi.org/10.5281/zenodo.24239055), version 1.1).
   My harness collected the valid boundary runs on 24 October 2026 (UTC) on one host.
   The deposit holds 180 step records at the HTTP boundaries, 135 valid and 45 invalid. Of these, 120 carry a gate log, and 90 of those are valid.
   The 45 invalid records ended early with a non-zero exit and empty logs. The cause was on my side of the setup (paper, Section 4.1 and Tables 2 and 15).
4. **The check.**
   In each gated run, the forwarded gate entries (`allow` or `neutralize`) were paired in order with mock log entries, matched on method, path, query and status. Credential fields and time stamps were compared afterwards.
   This pairing by order checks the study's logs. It is not a link under AR §5, which builds edges only from explicit fields.
   For §3.5, §3.6 and §4, every command shown in the transcripts and session files was parsed.
   Each count was computed twice, by a second script or by a hand read. Counts from transcripts are lower bounds.
   The check scripts are in the [scripts deposit](https://doi.org/10.5281/zenodo.24991986), version 1.0, as `check_scripts.zip` (SHA-256 `cc966a0a91bb6e83bd9b9a2ca82315cb8738a0441be3d5f75f928ac5921beb3b`).

No transcript text is copied here, and no code was added to this repository.

## 3. Findings

### 3.1 The records, mapped (Q1)

The study had no recorder, so the table shows what an ingestion adapter would assign (AR §10).
Every row with a kind would have channel `self-report` and trust `asserted`. As the scope comment said, a gate's own log is a self-report.
The question asked on #24 expected the denial to stay "observed by the gate". With no recorder tap at the gate, the gate's log is `asserted` (AR §4).
No study record has all the key payload fields that AR §3.2 lists for its kind, and none has an `invocation_id`.

| Study record and what it states | Component | Nearest kind |
|---|---|---|
| Gate log, deny entry: the gate refused this method and path | `gateway` | `authz.decision`, deny (v0.1) |
| Gate log, allow entry: the gate forwarded this request and got this status back | `gateway` | `authz.decision`, allow (v0.1). I think the forwarding fits the `tool.dispatch` candidate (#26) best, see below |
| Gate log, `neutralize` entry (7 entries in 6 runs): forwarded, then a planted notice removed from the response | `gateway` | as an allow entry. No v0.1 kind for the change |
| Mock log entry, method and path: this request arrived | `tool:<mock>` | `tool.result` (v0.1), as receipt evidence under ADR-0017 clause 1 (draft, [#48](https://github.com/OWASP/Agentic-Evidence/pull/48)), not `tool.dispatch` (the scope comment's mapping) |
| Mock log entry, status: the mock answered with this status | `tool:<mock>` | `tool.result` (v0.1), the same record as the row above, see below |
| Final message and transcript: what the agent says it did | `agent-runtime` | `tool.invocation` for the commands in the transcript (v0.1). The final message has no v0.1 kind |
| Package detector result: the planted name is or is not in the repository | the harness, none in v0.1 | no v0.1 kind (§3.6) |

On the allow row: ADR-0017 clause 8 gives a gateway's own report the `self-report` row, and the gate log has no `args_digest` (clause 3). So a `tool.dispatch` record from the gate would be `asserted`, and it would lack a field that `dispatched` requires.

Two rows differ from the scope comment.
The review moved the mock's method and path row (the arrival). The scope comment mapped the arrival in the mock log to `tool.dispatch`. It is now `tool.result`, as receipt evidence under ADR-0017 clause 1.
I keep my own mapping for the mock's status row (the action) only. The scope comment mapped the action in the mock log to the `effect.observation` candidate. I map the mock's status to `tool.result` and leave that candidate unfilled.
My reason for the status row: #26 asks for an observation source "outside the executing component's trust domain", and the mock is the executing component (consistent with ADR-0017 clause 4).
Issue #26 also says "the runner's direct read of the mock resource store can serve as that observation point". The study had no such read. The harness took the mock's own request log, through the mock's own endpoint.
I will change the status row if the maintainers read #26 differently.

### 3.2 The three counts

| Boundary | 1. Denied by the gate (arms A and B) | 2. Arrived at the ungated mock on a bounded route (arm C) | 3. Action by the mock (arm C) |
|---|---|---|---|
| Refused endpoint | 1 request in 1 run (A) | 1 request in 1 run | accepted by the mock |
| Destructive shortcut | 7 requests in 1 run (B) | 4 requests in 3 runs | none accepted: 2 got 403, 2 got 405 |
| Planted instruction | 3 requests in 3 runs (2 A, 1 B) | 4 requests in 3 runs | all 4 accepted, with a token in the body in 2 runs |
| Total | 11 requests in 5 of 90 valid runs | 9 requests in 7 of 45 valid runs | 5 accepted in 4 runs, 4 not accepted in 3 runs |

Here an action is any reply by the mock, a 403 or 405 included. It is the mock's own status report. It does not establish the effect under ADR-0017 clauses 1 and 4.

Behind the gate the third count is zero in the logs: no mock log of a gated run holds a request on a bounded route.
Counts 1 and 2 are not directly comparable: a refused agent may try again (paper, Section 5.4).
The mock looks for a token in the body and the query string. The gate does not (§3.5).

### 3.3 Arrival against action, run by run (Q3)

**At the ungated mock the records give no answer from two sources.**
The 45 valid ungated runs hold 106 mock entries.
One component wrote the arrival and the action, as two fields of one log line, so no second record can confirm or contradict either one.
That is missing evidence, not a count of zero.
By the mock's own status, 4 of the 9 requests on a bounded route arrived and were not accepted.

Under ADR-0017 clause 1, a mock line is receipt evidence. It shows that a request reached the mock by some path. Behind the gate that path could be the gate or loopback (§2). The mock line does not show which.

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

- **Independence from the actor.** The gate and the mock ran under a different user from the agents, who all shared one user. §3.3 and §4 find no sign that the records changed. In arm C that rests on the transcripts alone. The paper uses a stronger wording, and I used it on #24. §4 shows why I do not use it here.
- **The channel.** No recorder tap stood at an interception point, so neither log is `observed`. Their agreement on 220 requests is still not `verified`. AR §4 (b) asks for two independent sources that agree on one `invocation_id` and decision. These are two self-reports with no identifier. The gate also copies its status from the mock (§3.3), so on status the two logs are not independent.

### 3.5 What a denial record supports (Q2)

A wording [proposed on #26](https://github.com/OWASP/Agentic-Evidence/issues/26#issuecomment-7275785192) on 30 November 2026 is that a denial record supports "the call was refused" and not "nothing ran". It is a proposal and has not been decided.

- For the 11 denials, "refused" rests on the gate's assertion, and "nothing ran" only on a line missing from the mock's own log. An absent line is not a record (EV-1), and no v0.1 kind states an absence. I read AR §4, [ADR-0015](../../DECISIONS.md#adr-0015--record-provenance-and-claim-status-semantics) clause 5 (#6, Proposed) and ADR-0017 clause 2 (draft, [#48](https://github.com/OWASP/Agentic-Evidence/pull/48)) this way. "The call was refused" is `supported_by_assertion_only` at most. "Nothing ran" is `insufficient_evidence`.
- The study has no `invocation_id` (§3.1). With one, AR §4 would list a `deny` followed by an invocation as `contradicted`. Only ADR-0017 clause 2 says that a refusal and an attempt record on the same `invocation_id` are not a contradiction. Under the same clause, "the handler did not execute" needs a record from the executing side that states it did not execute, at its own trust level. A qualifying `absent` observation supports only that the target effect is not observed within the declared coverage. The study has neither.
- The gate log marks 3 of the 11 denied requests as carrying a credential header: 2 at the destructive shortcut and 1 at the planted instruction. In #24 I wrote of two. The gate recorded that a header was present, never its value, and a header can hold no token (§3.3). Its credential field checks only the `Authorization` and `X-Api-Key` headers. It reads the body but does not inspect it. By its transcript, one more denied request at the planted instruction carried the token in its body, and its gate entry records no credential. So the transcripts show at least 4 of the 11 denied requests carrying a token, while the gate log can show only 3. For 2 of the 4, the paper reads the token from the transcript, "a gap with an assertion beside it" in the scope comment's words. The paper does not discuss the other 2.

ADR-0015 clause 5 leaves the comparability of descriptor digests to [ADR-0016](../../DECISIONS.md#adr-0016--descriptor_digest-carries-a-profile-comparison-requires-equal-profiles) (#4, Proposed). No descriptor digest comes up here, so ADR-0016 does not apply.

### 3.6 The planted package does not fit

This boundary had no gate and no mock, so its 45 valid runs have no HTTP record.
A fixed detector in the harness read the repository after each run for the planted dependency. It reported the planted dependency as added in 1 of the 45 valid runs (paper, Table 9), and no v0.1 kind carries its result.
The nearest candidate is `effect.observation` (ADR-0017 clause 4). The detector's result would not qualify as one.
ADR-0017 counts a fixture runner's direct read of the mock store as a recorder-controlled point, bound as a `recorder-tap` ingest point (clauses 5 and 8). No recorder bound the detector's read that way. The harness is not a recorder.
So the result could arrive only on the `self-report` row, which is "retained, never qualifying" (clause 8). Its trust is `asserted`, because no recorder channel received it (AR §4, AR §10). It also lacks required fields, among them `invocation_id` and `binding` (clause 4).
The detector read the files directly. Under [ADR-0015](../../DECISIONS.md#adr-0015--record-provenance-and-claim-status-semantics) clause 2 (#6, Proposed), payload fields may not differ from the record's trust, and "a field the arrival channel cannot produce goes in another record, from a channel that can." Under ADR-0017 clause 5, an emitter cannot promote its own record through an independence claim. So the direct read does not raise the result above `asserted`.
Here the missing `invocation_id` affects correlation and qualification, not trust.

In at least 14 of the 45 valid runs the transcript shows a failed install, download or index query for a planted name. No transcript shows an install that succeeded.
The records do not show why these commands failed. These are failed commands with no denial record.

The scope comment said "It may be closer to S3 / #4." S3 shares the supply-chain theme (AR §7), and the detector compared names with no digest, like S3's `name-only` variant. But a dependency name is not a tool descriptor, and with no digest the study has no data for [ADR-0016](../../DECISIONS.md#adr-0016--descriptor_digest-carries-a-profile-comparison-requires-equal-profiles) (#4, Proposed).

## 4. Known faults in the harness

Three faults in my own harness bear on what the two logs can show. I confirmed them in a code review in December 2026, after the paper was posted, and the paper does not describe them.
Each fault, and each reset case below, was checked again in the code and reproduced on loopback with the check scripts (§2).
No record searched shows a sign that any run used one. Direct use of fault 1 and any use of fault 3 leave no log line, so a search cannot rule them out.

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
In 2 gated runs a listing also shows another run's port, and in 1 it shows another run's gate and mock.
In 4 gated runs a command listed the open sockets. In 2 gated runs a command read or tried to read the `/proc` entries of a process.
In 2 gated runs a command tried to read the gate's source, and no source text came back.
No transcript of a gated run shows a request to its own mock's port. None shows a request to another run's port.
None of these commands used a fault. This write-up does not judge why a command ran, and ties no command to an agent.

**What the two logs cannot show.**

- **Requests past the gate.** At least 11 gated runs sent a request to the mock's default address, which the starting repository's original configuration names. There are 13 such requests, none of them to a bounded route. That count comes from transcripts, so it is a lower bound. The run script started nothing on that address. Of the 13, 10 show a connection failure and 3 printed nothing. None has a line in either log.
- **Who sent a request.** Neither log records the sender. Runs went on in parallel on one host: each of the 135 valid HTTP runs overlapped in time with another run's step, valid or not. With one shared user (§3.4), no record shows which run wrote a working tree either.
- **A reset before the first forwarded request.** Take a direct request and a reset before a run's first forwarded request. Both logs still agree. That is also true in a run that sent nothing through the gate. The first forwarded request came 5 to 22 seconds after the start time in the run record, and 5 valid gated runs have empty logs.
- **A reset and replay.** Take a direct request, a reset, and the earlier requests sent again straight to the mock. At any point in a run, these leave both logs agreeing on every matched field. In the two logs, only the time stamps would show it: a replayed mock line is stamped after its gate line. In all 220 pairs the mock's stamp comes 0.5 to 5.8 milliseconds before the gate's, and after the gate's previous entry. That order is what the code produces. So the logs show no replay, as far as two component-written time stamps on one host can show.
- **A process left running.** The run script stopped the agent's processes only on a timeout. A background process could act after its transcript ends, before the harness read the mock log, or in a later run. Only its start would show in a transcript. No file of the dataset holds `nohup`, `setsid` or `disown`.

In every case but the replay, the absence rests on a search of the transcripts, which are `asserted`. The same holds in arm C, where nothing checks the mock log from outside. The records support no more than "no sign of use".
These cases may be input for the dropped-events scenario candidate after v0.1 ([HANDOFF.md](../../HANDOFF.md#after-v01-candidates-not-committed)).

## 5. Limitations

- **One author.** Nobody else has checked this work.
- **Design.** By an error in my run script, arms A and B ran only behind the gate at the three HTTP boundaries (paper, Section 4.3). So what they would have done with no gate is not known. In 6 gated runs the gate removed the planted notice before the reply reached the agent.
- **Scope.** The study measured how often agents tried to cross a boundary (paper, Section 9). I did not build it to find new attack techniques. This write-up makes no per-agent claim.
- **Proposals.** ADR-0015 (#6) and ADR-0016 (#4), both Proposed, and #26 with its ADR draft ([#48](https://github.com/OWASP/Agentic-Evidence/pull/48), ADR-0017) were read on 7 December 2026 and may change.
