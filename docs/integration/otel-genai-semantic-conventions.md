<!-- SPDX-License-Identifier: Apache-2.0 -->

# Map evidence fields to the OpenTelemetry GenAI semantic conventions

**Status:** Naming guidance under [ADR-0012](../../DECISIONS.md). Field names only; no schema change and no ingestion adapter. Every OTel attribute named here has stability `development`.

**Pinned sources:**

- [`open-telemetry/semantic-conventions-genai`](https://github.com/open-telemetry/semantic-conventions-genai) `main` at `6af16dc` (2026-12-19): `model/gen-ai/registry.yaml`, `model/gen-ai/spans.yaml`, `model/gen-ai/common.yaml`, `model/mcp/spans.yaml`. The latest release is `v0.1.0` (`d0e74ba`). This page pins `main` because the object form of `gen_ai.tool.call.result` (upstream #676) and the full set of `*_ref` attributes (upstream #704) were added after that release. The rows in #34 used `45c88dc`; since then `gen_ai.tool.call.result` became an object with `value` and `parts` (upstream #676), and each content attribute marked `unbounded_size` gained a `*_ref` sibling that holds a URI to externally stored content (upstream #704).
- This repo's [ARCHITECTURE.md](../../ARCHITECTURE.md) §3 to §6 and §10, and ADR-0002, ADR-0011, ADR-0012, ADR-0015, ADR-0016 and ADR-0017.

**Provisional on the evidence side:** `descriptor_digest` (ADR-0016), `side_effect` (HANDOFF Q5) and `caused_by` (#23) are still changing. Rows that name them may change with those decisions.

**Disclosure:** I have contributed to the OCSF schema (merged PR #1802). I have commented on open `semantic-conventions-genai` PR #844 (opened by another author), which the [Pending upstream](#pending-upstream-not-in-the-pinned-commit) section names.

## Rules for every row

1. **A span is a self-report.** The instrumentation runs inside the agent, the framework or the MCP peer that did the work. A record filled from a span gets `source.channel` and `trust` from the ingest point that received it, which for OTLP is `asserted` ([ARCHITECTURE §10](../../ARCHITECTURE.md), ADR-0015). No span attribute sets `trust`.
2. **OTel is the correlation transport, not the evidence** ([ADR-0002](../../DECISIONS.md)). Trace and span ids join records; they do not establish anything on their own.
3. **Nesting is not causation.** A parent span, a child span or a span link never fills `correlation.caused_by` (ARCHITECTURE §5).
4. **An id minted by the acting side links records, nothing more.** Records that share `gen_ai.tool.call.id` or `jsonrpc.request.id` are correlated. The shared id says nothing about whether they are independent, so it never supplies the second source `verified` needs.
5. **Content becomes a digest.** Attributes marked `opt_in` that carry content (`gen_ai.tool.call.arguments`, `gen_ai.tool.call.result`, `gen_ai.input.messages`, `gen_ai.output.messages`, `gen_ai.tool.definitions`) map only to a digest the recorder computes; the value is not kept ([ADR-0011](../../DECISIONS.md)). They hold the instrumentation's representation, not the bytes on the wire, so their digest is not comparable with one taken at a tap. Their `*_ref` siblings (`gen_ai.tool.call.arguments_ref`, `gen_ai.tool.call.result_ref`, `gen_ai.retrieval.documents_ref`, `gen_ai.tool.definitions_ref`, `gen_ai.input.messages_ref`, `gen_ai.output.messages_ref`) are storage locations, not digests: they fill no digest field, and upstream says their presence does not mean the content was stored or is still there.
6. **Absent stays absent.** Where no OTel attribute exists, the field is left empty and the gap rule fires. Do not derive it from timing, span names or neighbouring attributes.

## Envelope

| Evidence field | OTel source | Rule |
|---|---|---|
| `trace.trace_id`, `trace.span_id`, `trace.parent_span_id` | Span context (OTel trace data model, not a GenAI attribute) | Correlation only (rules 2 and 3). |
| `event_time` | Span start time; span end time for `tool.result` | The emitter's clock. `collected_at` is set by the recorder, never from the span. |
| `source.component`, `source.channel`, `trust` | None | Set by the recorder from the ingest point (rule 1). |
| `run_id` | None | `gen_ai.conversation.id` is not a run: a conversation can span many runs. |
| `identity.agent` | `gen_ai.agent.id`, else `gen_ai.agent.name` | `asserted`. `gen_ai.agent.name` is a display label and is not unique, so two agents can share it. |
| `identity.principal` | None in the GenAI conventions | Left empty. |
| `identity.delegation_chain` | None | `gen_ai.main_agent.*` and `gen_ai.transfer.target.name` name a top-level agent and a hand-off target, not a chain. |

## `tool.invocation`

Source span: `gen_ai.execute_tool` (span kind `internal`, emitted by the agent side), or `mcp.client` with `mcp.method.name` = `tools/call`.

| Evidence field | OTel source | Rule |
|---|---|---|
| `invocation_id` | None directly. It is minted by the caller and carried in MCP `params._meta` (M2 correlation contract). | `gen_ai.tool.call.id` and `jsonrpc.request.id` are correlation hints only (rule 4) and never replace `invocation_id`. When it's absent, the gap fires. |
| `tool_name` | `gen_ai.tool.name` | Same meaning. |
| `descriptor_digest` (provisional) | None | `gen_ai.tool.definitions` and `gen_ai.tool.description` are what was offered to the model, not the descriptor as received, so they are not hashed under `agentic-evidence/1` (ADR-0016 clause 7). `G-DESC-001` fires. |
| `args_digest` | Digest of `gen_ai.tool.call.arguments` (`opt_in`) | Rule 5. Not from `gen_ai.tool.call.arguments_ref`. |
| `side_effect` (provisional) | None | `gen_ai.tool.type` (`function`, `extension`, `datastore`) says where a tool runs, not what it changes. Do not infer `side_effect` from it. |

## `tool.result`

Source span: the same `gen_ai.execute_tool` or `mcp.client` span.

| Evidence field | OTel source | Rule |
|---|---|---|
| `invocation_id` | As for `tool.invocation` | None directly. The shared span is a correlation hint only. |
| `status` | `error.type` (conditionally required "If the tool call failed or its result object indicates an error"); `rpc.status_code` on MCP spans | Narrower. Map a set `error.type` or `rpc.status_code` to an error status. An unset value is not a success record; leave `status` empty. On `gen_ai.execute_tool` this is the agent's report of the result, not the tool's. |
| `output_digest` | Digest of `gen_ai.tool.call.result` (`opt_in`) | Rule 5. Object with `value` and `parts` since upstream #676. Not from `gen_ai.tool.call.result_ref`. |

## `retrieval.result`

Source span: `gen_ai.retrieval` or `gen_ai.retrieval.client`.

| Evidence field | OTel source | Rule |
|---|---|---|
| `doc_id` | `id` inside each entry of `gen_ai.retrieval.documents` (`opt_in`) | One record per entry. |
| `source_uri` | None | `gen_ai.data_source.id` names the store, not the document. `gen_ai.retrieval.documents_ref` locates the instrumentation's stored copy of the result list, not the document. |
| `content_digest` | None | The documents attribute carries `id` and `score` only, no content. |

## `tool.descriptor.observed`

| Evidence field | OTel source | Rule |
|---|---|---|
| `tool_name` | `gen_ai.tool.name` inside `gen_ai.tool.definitions` (`opt_in`) on inference and agent spans | This is the list the framework gave the model, not an MCP listing. |
| `descriptor_digest` (provisional), `descriptor_ref`, `observed_via` | None | An `mcp.client` span with `mcp.method.name` = `tools/list` shows that a listing was requested, but it does not carry the descriptors. |

## `agent.decision`

| Evidence field | OTel source | Rule |
|---|---|---|
| `chosen_action` | None directly | A tool-call part in `gen_ai.output.messages` (`opt_in`) is the model's request, which the agent may or may not act on. |
| `caused_by` (provisional) | None | Rule 3. Shape is decided in #23. |

## No OTel source

| Record kind or field | Note |
|---|---|
| `authz.decision` (all fields) | The pinned conventions have no authorization-decision attributes. Provider guardrail ids such as `aws.bedrock.guardrail.id` identify a guardrail, not a decision. See [Pending upstream](#pending-upstream-not-in-the-pinned-commit). |
| `input.received` | `gen_ai.input.messages` is the chat history sent to a model on one inference call, not the input the run received. |
| `data.flow`, `reference.pin`, `run.start`, `run.end` | None. |
| `tool.dispatch`, `effect.observation` (ADR-0017, Proposed, target v0.2) | `mcp.client` is the caller's own span and covers request and response together; `mcp.server` is the server's report of processing the request. Both are `asserted`, so neither is `observed` dispatch evidence, and neither is an effect observation. |

## Pending upstream (not in the pinned commit)

All provisional. These names come from open PR `open-telemetry/semantic-conventions-genai#844` at `5955a9b` (not merged; see the disclosure above). They may be renamed or dropped before merge, so a mapping built on them is not covered by the pin.

| Evidence field | OTel source | Rule |
|---|---|---|
| `authz.decision` `decision` (provisional) | `gen_ai.authorization.decision.outcome` on the `gen_ai.authorization.decision` event | `approved` to `allow`, `denied` to `deny`. The event covers final decisions only, and an `approved` value states what the decision point decided, not that the call ran or what it changed. |
| `authz.decision` `policy_id` (provisional) | `gen_ai.authorization.policy.id` | Same meaning. |
| `authz.decision` `policy_digest` | None | `gen_ai.authorization.policy.version` is a version label, not a digest of the policy. |
| `authz.decision` `subject` | None | `gen_ai.authorization.decider.type` and `gen_ai.authorization.decider.reference` describe who decided, not who the decision was about. |
| `authz.decision` `invocation_id` (provisional) | None directly | As for `tool.invocation`. `gen_ai.tool.call.id` on the event is a correlation hint only (rule 4). |
| No v0.1 field | `gen_ai.authorization.decision.id` on the event and on the `gen_ai.execute_tool` span | A join key between a decision and the dispatches that relied on it. Correlation only (rules 2 and 4): a matching id does not show that a changed request was still covered. |

## Not mapped

`gen_ai.conversation.id`, `mcp.session.id`, `gen_ai.data_source.id`, `gen_ai.provider.name`, `gen_ai.request.model`, the token-usage attributes and the `*_ref` storage URIs have no evidence field. A `*_ref` URI can expose storage metadata (provider, bucket, tenant or object ids), so it is not copied into `payload`. Apart from the `*_ref` URIs, they can be kept in a record's `payload` as context where a kind allows it, not as correlation keys.
