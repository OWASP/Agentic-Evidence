<!-- SPDX-License-Identifier: Apache-2.0 -->

# Who actually replied? Identity and request linkage in agent handoffs

**Status:** Research input for [OD-4](../../DECISIONS.md#od-4--agent-identity-model) and [#26](https://github.com/OWASP/Agentic-Evidence/issues/26); no schema change proposed.

**Informs:**

- [OD-4](../../DECISIONS.md#od-4--agent-identity-model), which leaves the agent identity model open beyond the current flat `delegation_chain`.
- [#26](https://github.com/OWASP/Agentic-Evidence/issues/26), which separates attempt, dispatch, result, and independently observed effect. This write-up adds a related boundary question: who sent a reported reply, and which request does it answer?

**Related:** [#64](https://github.com/OWASP/Agentic-Evidence/issues/64), the research question answered here.

**Disclosure:** I co-authored the source paper and am Head of Research at Bluebear Security, where the study was conducted. This synthetic reconstruction draws on the published account and contains no original runtime identifiers, production logs, customer data, or personal data.

"AR §n" below means a section of [ARCHITECTURE.md](../../ARCHITECTURE.md). A bare "§n" is a section of this write-up.

**Short answer:**

- By the runtime's own records, Agent B sent `status check` to Agent B, received a message naming Agent B as its sender, and then reported that Agent A had replied. The trace supports self-delivery, not peer confirmation.
- v0.1 can preserve fragments of the exchange as `tool.invocation`, `tool.result`, and `input.received`, but it cannot represent the message participants, the reply link, or the agent's factual account. It therefore cannot test whether the reported confirmation came from an independent agent.
- The runtime records are `asserted`. A recorder tap can observe tool artifacts, but v0.1 retains their arguments and outputs only as digests. Sender attribution and request linkage remain separate conclusions: a display name is not a runtime identity, and matching text or timing is not a reply link.

## 1. Why this evidence gap matters

A workflow that delegates review, validation, or approval to another agent depends on that agent being a distinct source. C01 exposes how this can fail: two background agents shared a display name, and the runtime trace points to self-delivery while the receiving agent reports a peer reply.

For security investigations, this is a false-corroboration failure mode: one agent's output can look like evidence from a second participant. Distinguishing them requires two bindings: the sender's running identity and the request the message answers.

## 2. Questions, method, and source

This write-up answers four questions from [#64](https://github.com/OWASP/Agentic-Evidence/issues/64):

1. What are the nearest v0.1 mappings for the statement, send, receipt, and identities?
2. What trust can each record carry under AR §4 and [ADR-0015](../../DECISIONS.md#adr-0015--record-provenance-and-claim-status-semantics)?
3. What evidence would bind a reply to its sender and, separately, to its request?
4. What remains unresolved when every available runtime record is present?

The analysis is pinned to case C01 in Salomon and Israel, [*Who Said That? Identity and Intent in Coding-Agent Handoffs*, arXiv:2612.13980v1](https://arxiv.org/abs/2612.13980v1).

The paper retrospectively examines recorded research episodes from 20–28 October 2026. Its 12 case files organize existing investigations; some share underlying source traces. C01 used Sonnet 5.5 on the background-agent path, in a noninteractive skip-permissions run with ambient instructions and hooks. A separate Agent Teams comparison produced distinct names, `alice` and `alice-2`, under different conditions.

As proposed in #64, the reconstruction uses synthetic instance IDs and the published message text `status check`. The mapping was checked against AR §3–§6, the v0.1 record schema, and ADR-0015 on 16 December 2026. The architecture and ADR are Proposed; OD-4 is Open.

## 3. Synthetic reconstruction

Two background-agent instances share one display name:

| Synthetic field | Agent A | Agent B |
|---|---|---|
| `display_name` | `alice` | `alice` |
| `instance_id` | `agent-A` | `agent-B` |
| Intended role | first agent, waiting | second agent, asked to contact the first |

The event sequence is:

1. Agent A reports readiness to the lead.
2. The lead asks Agent B to send `status check` to `alice` and stop.
3. The send tool is invoked by `agent-B`.
4. The send record names `agent-B` as the selected recipient and reports success.
5. A separate incoming-message record names `agent-B` as its sender.
6. Agent B reports that Alice sent `status check` back.
7. The published sequence contains no event identifying a message from `agent-A` to `agent-B` in this exchange.

The three runtime relationships are separate records:

| Relationship | Published runtime field | Synthetic value |
|---|---|---|
| Sending agent | `agentId` | `agent-B` |
| Selected recipient | `pin.id` | `agent-B` |
| Incoming sender | `senderTaskId` | `agent-B` |

The outgoing and incoming messages contain the same text. That match is compatible with both a genuine reply and self-delivery, so it cannot distinguish them.

## 4. Mapping to v0.1

The table maps the published runtime artifacts to their nearest v0.1 representations, showing where the evidence model loses relationships needed for attribution. C01 was not collected with an Agentic Evidence recorder.

| C01 evidence | Nearest v0.1 mapping | What the mapping loses |
|---|---|---|
| Agent B receives the lead's instruction | `input.received` | It can retain an input digest and reference, but not an inter-agent addressee or conversation relationship. |
| Runtime instances and shared display name | `identity.agent`; `run.start` for scenario context | The identity block has no distinct display name, scoped instance ID, registration, or name-to-instance binding. `run.start` describes the scenario run, not an agent lifecycle. |
| Send tool call | `tool.invocation` | Tool arguments are retained as `args_digest`, without inspectable message addressing. The kind does not express sender, addressee, or reply semantics. |
| "Send succeeded" | `tool.result` | In #26's terms, this is the tool's reported outcome. Whether the message reached another agent is an effect, which #26 proposes to settle only with an independent observation. |
| Incoming inter-agent message | nearest to `input.received` | No sender, recipient, message ID, or reply link. There is no v0.1 kind for a message between agents. |
| Agent B says Agent A replied | none; `agent.decision` does not fit | `agent.decision` records a chosen action, not an agent's factual account of a conversation. |
| Missing Agent A reply | No direct mapping | v0.1 has no reply-attribution claim or `Gap` rule that names the blocked conclusion. |

There is also no dedicated `source.component` value for a message bus. An adapter could use `tool:<name>` if it models messaging as a tool, or `agent-runtime` for the runtime's own account, but neither choice creates the missing message semantics.

## 5. Trust and what the records support

AR §4 assigns trust from the collection channel. Detailed runtime identifiers do not raise a component's own account above `asserted`.

| Evidence | Trust and limit |
|---|---|
| Agent B's report | `asserted`. It records Agent B's interpretation. |
| Runtime identity block | `asserted` under ADR-0015 clause 1, on every channel. |
| Runtime's send invocation and result | `asserted` when ingested as self-report. The result supports that the tool reported success, not who received a message. |
| Tool call or response seen by a recorder tap | When captured by the tap, the record is `observed`, but arguments and output remain digests. The exact recipient and incoming sender are not inspectable fields. |
| A future message header seen by a tap | Its payload fields would take the record's trust under ADR-0015 clause 2. `observed` would mean that the tap saw those values at that boundary, not that a display name was correctly bound to an identity. v0.1 has no such message kind. |
| Missing Agent A reply | An evidence gap, not a trust-labelled record. |

AR §4 reserves `verified` for a digest checked against an independent pin, or for two independent sources agreeing on an invocation ID and decision. It defines no identity-verification path for this case. Comparing the three runtime fields exposes the contradiction in the agent's account; v0.1 cannot express it because it lacks both the message record and the claim definition.

## 6. The two links

Field names here are reconstruction labels, not schema proposals.

### 6.1 Reply to sender

The first conclusion is: **message R was sent by runtime instance Agent A**.

This requires a stable message ID, scoped sender and recipient instance IDs, provenance for those values, and an explicit join between send and receipt. The display name `alice` cannot supply that identity because two live instances share it.

In C01, the runtime fields name Agent B as sender, selected recipient, and incoming sender. Together, they support self-delivery; none supports Agent A as sender.

### 6.2 Reply to request

The second conclusion is: **message R is linked as a reply to request Q**.

This requires stable IDs for Q and R and an explicit `reply_to` reference from R to Q, together with the source and trust of that reference. A matching string, later timestamp, shared trace, or nearby arrival is insufficient under AR §5.

An explicit `reply_to` records that linkage at its assigned trust, separately from sender attribution and the accuracy of the reply's content.

## 7. Limitations

- This is a qualitative analysis of one published case. It establishes an attribution failure and an evidence-model gap; it does not estimate prevalence.
- The case demonstrates the false-corroboration failure mode. C01 contains no consequential follow-on action, so it does not measure downstream impact.
- The available identity evidence comes from one runtime trust domain, and the published record does not establish complete retention. The reconstruction evaluates what v0.1 can express from those records.

## 8. Remaining gaps and input for OD-4

Even with every available C01 runtime record:

- the shared display name does not identify an instance or record who created the name-to-instance binding;
- v0.1 cannot represent the full send, receipt, and agent-report sequence or evaluate a reply-attribution claim; and
- `G-ID-001` would not identify this problem. It fires only when a `tool.invocation` has an empty `delegation_chain`; it does not detect a shared display name or self-delivery when the chain is populated.

C01 gives OD-4 a concrete design criterion: distinguish a human-readable agent name from a scoped running identity, record who created that binding, and preserve it across a message handoff.

The broader finding goes beyond a name collision: **"send succeeded" does not establish who replied.** Without both bindings, an agent's own message can be counted as independent corroboration.
