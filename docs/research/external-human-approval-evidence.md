<!-- SPDX-License-Identifier: Apache-2.0 -->

# What externally signed human approvals can establish

**Status:** Research note for #74. No decision, adopted format, new dependency, enforcement or schema change.

**Informs:** [#74](https://github.com/OWASP/Agentic-Evidence/issues/74), [#7](https://github.com/OWASP/Agentic-Evidence/issues/7) Option A, [#20](https://github.com/OWASP/Agentic-Evidence/issues/20), and OD-3. Complements [MCP tool approval binding and invocation digest provenance](mcp-approval-binding-and-digest-provenance.md), rather than proposing another descriptor or invocation model.

**Disclosure:** Tomohiro Iida, Netsujo Inc., maintainer of Agent Role Contracts (ARC); ARC is not used as an approval format here. AI assisted with drafting and revision. The auditor questions and weak-record examples in §§2 and 5 draw on Sam Timothy's [contribution](https://github.com/OWASP/Agentic-Evidence/issues/74#issuecomment-8072251605), credited with his [permission](https://github.com/OWASP/Agentic-Evidence/issues/74#issuecomment-8099544984).

"AR §n" below means a section of [ARCHITECTURE.md](../../ARCHITECTURE.md), at the revision listed in §1; a bare "§n" is a section of this note. Sections of other documents are named with the document.

## 1. Method and frozen references

This is a two-format source reading and synthetic record walkthrough, not an experiment or deployment. Format A is a WebAuthn Level 3 assertion used by an independent relying party (RP) to authenticate an approval ceremony. Format B is an illustrative external approval receipt signed using Ed25519 over RFC 8785 canonical JSON. The latter combines existing primitives; it is not a claim that either RFC standardizes human approval. Neither format is adopted here.

- [WebAuthn Level 3, 25 August 2026 Recommendation, §§5.2.2, 5.8.1, 6, 6.1, 7.2 and 13.4.3](https://www.w3.org/TR/2026/REC-webauthn-3-20260825/).
- [RFC 8785, §§3–5](https://www.rfc-editor.org/rfc/rfc8785.html), deterministic JSON representation; [RFC 8032, §§5.1.6–5.1.7](https://www.rfc-editor.org/rfc/rfc8032.html), Ed25519 signing and verification. Both are informational RFCs, not approval protocols.
- [OWASP Verifying Third-Party Agent Execution Evidence Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Verifying_Third_Party_Agent_Execution_Evidence_Cheat_Sheet.html), especially independent trust material, scope of verification, evidence of actual effects.
- [ARCHITECTURE.md at 6f595a20](https://github.com/OWASP/Agentic-Evidence/blob/6f595a203647e5d49adb16c006df1307875af7b3/ARCHITECTURE.md#4-trust-model), blob 3ec1cac631ffb6795a45f09a198a059acd14e9d2, and the v0.1 [record schema](https://github.com/OWASP/Agentic-Evidence/blob/6f595a203647e5d49adb16c006df1307875af7b3/schemas/evidence/v0.1/record.schema.json) at the same commit.
- [Proposed ADR-0024 in PR #92 at 0de4e35f](https://github.com/OWASP/Agentic-Evidence/blob/0de4e35f7f074d43881c80acb8fafba7410c205e/DECISIONS.md#adr-0024--host-tool-approvals-toolapproval-and-approval_id-on-toolinvocation), blob 57b692142121d7ab241b3d9fc86875ba8a0d5115. It is Proposed and still in review, so names may change. Compared with e06c8bc, its ADR-0024 text differs only on argument binding (clause 7, Consequences, open point (f)). "ADR-0024" below refers only to this revision, not to an accepted ADR. ADR-0015 and ADR-0016 (digest objects with a profile and revision; v0.1 has a bare digest string), also Proposed, are cited from the same file.

Source check date: 2027-01-01. Scope confirmed by [the maintainer](https://github.com/OWASP/Agentic-Evidence/issues/74#issuecomment-8109348620). Approver identity, signatures, expiry and revocation remain outside ADR-0024; this research does not add any of them to EvidenceRecord.

## 2. Four questions, two formats

An outside signature does not change the trust level of any field (§3.1). AR §4 assigns trust from the channel a record arrived on, and `verified` only from an independent reference, never from what the emitter says. In the following table, "checked" means that a verifier outside the record set validated the signature against enrolled material. It is not a recorder `reference-check`, and the current schema does not represent it.

| Auditor question | A. WebAuthn assertion | B. External Ed25519/JCS receipt | Additional evidence needed |
| --- | --- | --- | --- |
| Who approved? | Checked assertion supports possession/use of a registered RP credential in a ceremony, including user presence (UP) and user verification (UV) when required and verified. It does not identify a legal person or exclude shared/delegated credential use by itself. | Checked signature supports possession/use of a key corresponding to a trusted enrollment. A signed approver identifier is only the issuer's statement about that identity. | Out-of-agent-control credential/key enrollment and account-to-person binding, role identity, approved credential policy; a trusted time and identity binding if relevant. |
| Did that person have authority at that time? | Neither credential possession nor UV encodes the person's delegated resource authority. | Scope, decision time and expiry may be signed, but the signer's entitlement, clock and any intervening revocation are not proven by those strings. | Independent authority grant, issuer/resource/scope/tenant binding, event-time status and freshness checks, exclusive expiry, revocation and a policy for clock uncertainty. |
| What did the person see? | Nothing in the assertion says. With a random challenge, no signed field names an action, its arguments or what was displayed. The RP's stored mapping from challenge to request is the RP's own statement. | Signed descriptor/action digest binds the proposed bytes, not what a human UI displayed or understood. If the receipt is issued by an approval service, the signature is the service's assertion, not a direct human signature. | Independently attributable display/decision record, exact action and arguments/destination digest, digest profile and revision; trustworthy linkage of display, challenge or receipt, and user decision. |
| Is it tied to the exact action that ran? | Not by the signature. The RP's mapping links the challenge to an approval, and the invocation must carry that approval identifier. Neither link is signed: the first is the RP's statement, the second the invocation emitter's. Matching a request or descriptor is not an observation of dispatch or effect. | A signed action digest can be compared with an independently obtained digest of the invocation, if the two are comparable and the receipt is bound to this run (§4). A match shows that the two values agree, not that the action ran. | Same-bundle `approval_id` join as proposed in ADR-0024; separately observed actual invocation bytes/actor/destination and, for effect claims, receiver observation or other appropriate evidence. A one-use consumption record is distinct from signature validity. |

Short answers to the technical questions in #74:

- **Which fields bind the approval?** In A, none of the signed ones. In B, the signed values in §4, each as the signer's statement.
- **Does a checked signature change trust?** No, it supports origin and integrity only (§3.1).
- **How is the approval joined to the invocation?** By `approval_id` to the host's `tool.approval` in the same bundle (ADR-0024 clause 3), never by time, tool name or digest.
- **What remains open when every field is present?** The approver's authority, what was displayed, trusted time, revocation, single use, and whether the action ran.

**What the Format A signature covers.** The signature is over the authenticator data and the hash of the client data (WebAuthn §7.2). The authenticator data holds the RP ID hash, flags and a signature counter (WebAuthn §6.1). The client data has five defined members: `type`, `challenge`, `origin`, `crossOrigin` and `topOrigin` (WebAuthn §5.8.1). None of these carries an action, its arguments or the approver's intent, and no extension is assumed here. WebAuthn §6 describes the signature as the authenticator's assertion that the user consented "to a specific transaction", but with a random challenge no signed value says which one. The link to the action is the RP's own mapping, so "this assertion approved action X" is the RP's statement, not something the authenticator signed.

A challenge derived from a nonce and the action digest would be a different design. It would bind the signature to those bytes, for a verifier that holds the nonce and the digest. It would still not show what the person saw. This note does not assess that design, including how it fits the WebAuthn §13.4.3 rule that challenges MUST be randomly generated.

## 3. Field mapping and trust boundaries

### 3.1 Does a checked signature change trust?

**No.** Under the current AR §4, checking a signature against a key enrolled outside the agent's control does not change a record's trust level. It supports one narrower statement: the holder of that key signed these bytes, and they have not changed since.

AR §4 gives `verified` in two cases only, and a signature check is neither:

- **(a) A digest that matches a `reference.pin` whose source is outside the agent's control.** A signature check compares a signature with a public key, not a digest with a pin. A digest inside a signed receipt is the signer's statement; it is not a `reference.pin`.
- **(b) Two independent sources that agree on the same `invocation_id` and decision.** A receipt is one source, and neither format here carries an `invocation_id`.

A tap that captured a receipt in transit could at most make those bytes `observed`. That would not make their content true, and v0.1 has no record kind for them.

So a host-reported approval stays `asserted`, with or without a valid external signature. Giving a checked signature any effect on trust would change the trust model, and #74 says any such change needs its own ADR. This note does not propose one.

### 3.2 Trust level per field

v0.1 has no approval record kind, so no field of an approval is representable there. `authz.decision` records a policy decision, and ADR-0015 places a host approval in its own record, not there. The third column applies only if ADR-0024 is accepted, for v0.2. It describes the host's `tool.approval` record, not the external receipt or assertion, which has no record kind in either version. Trust is set per record, so the level shown is that of the record carrying the field. The last column says what a checked signature supports; it never changes the level in the other two.

| Field | v0.1 | ADR-0024 (Proposed, v0.2) | What a checked signature supports |
| --- | --- | --- | --- |
| Approval reference, `approval_id` | Not representable | `asserted` | A: nothing, it is in the RP's mapping. B: the signer stated this ID. |
| Decision, `payload.decision` | Not representable | `asserted` | A: nothing, a completed assertion is not a decision. B: the signer stated this decision. |
| Approved tool, `payload.tool_name` and `payload.descriptor_digest` | Not representable | `asserted` | A: nothing, it is in the RP's mapping. B: the signer stated these values. |
| Approved arguments or action digest | Not representable | Not representable: `tool.approval` carries no arguments digest (clause 7, open point (f)) | A: nothing with a random challenge. B: the signer stated this digest. |
| Approver identity | Not representable. `identity.principal` is not defined as the approver, and `identity` is `asserted` on every channel (ADR-0015 clause 1) | Not representable, out of scope of ADR-0024 | A: a registered credential was used; which person used it is not signed. B: the signer stated this approver. |
| Decision time | Not representable | No field of its own. The record's `event_time` is the host's reported time, `asserted` (ADR-0015 clause 1); `collected_at` is only when the recorder received the record | A: nothing, the signed data has no time field. B: the signer stated this time, by its own clock. |
| Scope, `payload.scope` | Not representable | `asserted`, recorded and not evaluated | A: nothing. B: the signer stated this scope. |
| Expiry | Not representable | Not representable, out of scope of ADR-0024 | A: nothing; a challenge lifetime is RP policy. B: the signer stated this limit. Whether it had passed when the action ran needs trusted time. |
| Revocation | Not representable | Not representable, out of scope of ADR-0024 | A and B: nothing. A signature cannot show a later revocation; that needs an independent status check for the time of the action. |
| Signature and its check result | Not representable | Not representable, out of scope of ADR-0024 (OD-3) | Origin and integrity of the signed bytes, and no trust level. |
| Link from the invocation, `approval_id` on `tool.invocation` | Not representable | `asserted`, on `self-report` rows only | A and B: nothing, neither format signs the invocation. |

### 3.3 Field mapping

| Field / proposition | A. WebAuthn-based ceremony | B. External signed receipt | Treatment under current AR §4 and ADR-0024 |
| --- | --- | --- | --- |
| `correlation.approval_id` | RP-generated approval reference held in a server-side challenge mapping; not WebAuthn's credential ID or challenge itself. | Approval reference in the signed payload, unique per issuer and tenant and, for a `once` approval, bound to one audience and run (§4). | Host-reported relation, `asserted`. A valid signature on a receipt with the same ID does not change that (§3.1). |
| `payload.tool_name`, `payload.decision`, `payload.scope` | RP application records explicit prompt outcome and corresponding tool/scope, and maps them to a fresh unpredictable challenge. Of these, the signature covers only the challenge, not the outcome, tool or scope. | Signed explicit outcome, tool name and scope. | Proposed host self-report is `asserted`; ADR-0024 records scope without evaluating it. Authentication or a completed assertion is not itself an approved decision. A dismissed, expired or unanswered prompt is not a denial record. |
| `payload.descriptor_digest` | RP mapping retains digest object and profile/revision; actual challenge is random, not a bare digest. Verify returned challenge against the saved request. The digest itself is not signed. | Sign a payload containing the digest object and profile/revision; preserve exactly the signed canonical bytes. | Compare only matching digest profile/revision. A signature supports integrity of the claimed digest, not its correctness against actual tool definition; the host-reported approval remains `asserted`. |
| `tool.invocation` → `correlation.approval_id`, `correlation.descriptor_digest`, `payload.descriptor_digest_basis` | Nothing in the assertion. The invocation's emitter reports `approval_id`, digest and basis. | The receipt is not the record the invocation joins to. The ID resolves only to a `tool.approval` in the current bundle. Never infer an ID from timing or content. | Host self-reports remain `asserted`. Only what a recorder tap itself captures can be `observed`. A signature cannot confer `verified` (§3.1). No approval ID gives G-APPR-001. A missing invocation digest gives G-DESC-001. Compare `client_held` only, on matching profiles and revisions. `server_reported` gives G-APPR-005. A missing basis is not `client_held` either, so under clause 5 the digest is not comparable; we read that as G-APPR-005 too, although ADR-0024 does not name the case. Open point (e) is a different question: whether basis also belongs on `tool.approval`. |
| Identity, decision time, scope enforcement, expiry, revocation, signature provenance | External credential/policy registry, RP decision record, challenge lifetime and replay protection; independently dated authorization lookup. | Enrolled key registry, security policy, issuance/decision evidence, exact signed scope/expiry and independent status at the action. | None of these is representable in v0.1. Under ADR-0024, scope and the record's reported time would be `asserted`, and the rest stays out of scope (§3.2). The checks in this row happen outside the record set, and their results change no record's trust. No new fields proposed. |

A relying party validates the original client data, expected challenge and origin, RP ID hash, required UP/UV flags, credential binding and signature as applicable. The signature covers authenticator data and the hash of collected client data. A receipt verifier validates the independently enrolled public key, strict JSON data and JCS canonicalization before checking the Ed25519 signature on canonical bytes, then compares issuer, audience, tenant and run with the values it expects (§4). Neither verification authenticates a public key supplied solely by the record. Both need freshness/replay policies outside signature math.

No change to the ADR-0024 ceiling: its `tool.approval` remains host self-report, and the approved-definition-match claim remains at most `supported_by_assertion_only` under its own rule (clause 7). A signature check on a different proposition does not replace that rule.

## 4. Synthetic examples (not valid signed test vectors)

Use symbolic A and B for different descriptor digest objects under one fixed profile/revision, and distinct X/Y for exact action argument/destination digests. Display and effect are not inferred from descriptor identity. All records are fictional; no signatures were generated or checked, no actual human, key, transaction or host was used.

Consider two independent scenarios.

**A.** An independent RP retains random nonce N1 and maps it to approval request P1 (subject A, action X, once, intended approver Alice, exclusive end T2). It verifies a WebAuthn assertion against the saved N1 and registered credential, then records its explicit decision `appr_1` with `decision: approved` at T1. The authenticator signed over N1. P1, `appr_1` and T1 are the RP's statements.

**B.** An independent approval service signs this synthetic payload:

```json
{
  "issuer": "https://approvals.example.com",
  "key_id": "key-1",
  "audience": "https://recorder.example.test",
  "tenant": "tenant-1",
  "run_id": "run_1",
  "approval_id": "appr_1",
  "tool_name": "tool-A",
  "decision": "approved",
  "scope": "once",
  "descriptor": "A",
  "action": "X",
  "approver": "alice",
  "decision_time": "T1",
  "decision_end": "T2"
}
```

The names in this payload illustrate research data outside ADR-0024, not proposed EvidenceRecord additions. The first five fields bind the receipt to a context. They help only if the verifier compares them with values it obtained elsewhere: the key for `issuer` and `key_id` comes from its own enrolled registry, never from the receipt, and `audience`, `tenant` and `run_id` must equal the expected ones. Binding to one run fits a `once` approval; how a receipt for a `session`, `workspace` or `persistent` approval should be bound is not worked out here. The fields do not stop a second use inside the same run, which needs a consumption record.

Rows below that apply the ADR-0024 approved-definition match assume that the host also emitted a self-report `tool.approval` with ID `appr_1`, decision `approved` and descriptor A. The RP's decision or the signed receipt alone does not fill that element: without the host record, the result is G-APPR-002 and `insufficient_evidence`.

| Synthetic observation | What can be said | What cannot be said |
| --- | --- | --- |
| Valid A assertion or valid B signature, no invocation observed | Origin and integrity of the signed bytes, checked against an enrolled credential or key. No trust level changes. | Whether an invocation or an external effect occurred, whether it was authorized, or whether it was prevented. |
| Negative case: a receipt like B without `issuer`, `key_id`, `audience`, `tenant` and `run_id` | The signature verifies under the key the verifier tried, and it verifies equally in any bundle. | Which run, tenant or recorder the approval was for. A replayed copy looks the same as the original. |
| Negative case: the B receipt for `run_1` is presented with the bundle of `run_2` | The signature still verifies. The `run_id` comparison fails, so the receipt is not evidence for `run_2`. | That anyone approved the action in `run_2`, or that it was denied. |
| Invocation names `appr_1`, client-held descriptor A, action X, before T2 | The ADR-0024 approved-definition match can reach its existing assertion ceiling if required elements agree. A separate observer can check actual action bytes at its boundary. | Human display, authority, completion and non-replay still need their own evidence. |
| Invocation names `appr_1`, comparable client-held B | Under ADR-0024 the comparable descriptor mismatch is a contradiction. | The mismatch alone does not prove an actual execution or refusal bypass. |
| Invocation names `appr_1`, descriptor A, action Y | The descriptor-match claim may agree; exact-action approval is still unsupported by that claim. Under ADR-0024 clause 7 an approval never supports a claim about a call's arguments, even for a `once` approval. | Treating descriptor equality as approval of changed arguments or destination. |
| An identical approval is presented after T2; or a previously authorized action committed once and is queried later | Expiry and first-effect authorization need independent evidence; retrieving a retained result is a different question. | Token renewal or a valid signature cannot establish a new permission or justify a second effect. |
| The invocation is in this bundle and the named approval exists only in another bundle | G-APPR-002, `insufficient_evidence`. If this bundle also contains the same ID, evaluate only the local records. | Joining across bundles or inferring a denial from missing evidence. |

## 5. Negative examples and remaining gaps

The weak-record list is adapted from Sam Timothy's auditor-side contribution with permission. Each row identifies a different unresolved question, even if a signature verifies.

| Weak record | Missing or conflicting evidence |
| --- | --- |
| approved without actor or decision time | Identity, authority at event time, binding to a specific decision. |
| shared mailbox / service account | Independently attributable person and actor authority. |
| summary approved, different action executed | Exact display and action linkage; a matching descriptor alone is insufficient. |
| expired or revoked delegation | Event-time status, trusted time and authority. |
| one approval reused for several actions | Distinct exact action identities, scope and durable consumption; no second effect inferred. One approval covering a fixed list of items is not reuse, as long as each item was on the list and runs only once. |
| approval created or appended after the action | Causal ordering, independent timing and authorization before first effect. |
| evidence retained only by executing platform | Independence of observation and trust material; independent storage alone is not independent observation. |

Check contradictory evidence and missing evidence separately. A host-reported `approved` stays `asserted`. A valid signature cannot turn an explicit denied decision into an authorization. An absent approval record cannot prove a denial, and a denial record under ADR-0024 is not the same as a separate authorization decision or observed blocked send. If the invocation resolves only to denied records, the proposed result is G-APPR-003 and `insufficient_evidence`, regardless of the digests. This alone cannot establish `contradicted`.

## 6. Conclusions and limits

Both mechanisms are useful only for narrow propositions under a stated trust boundary. A credential/issuer signature checked against independently established trust material can support the origin and integrity of specific bytes. Under the current AR §4 it changes no trust level (§3.1), and it cannot by itself prove identity, authority, what was shown or what actually ran. Keeping the four questions separate makes the limits apparent to an auditor.

The comparison does not establish a standardized external approval format, production security, exactly-once execution, user identity, schema changes or any new trust/claim status. No code, signatures, test vectors or live integration were executed.

**Neither format is an existing approval format.** #74 asks for two independent approval formats. Format A uses a published W3C Recommendation, but that is an authentication standard. Format B is a construction of this note from RFC 8032 and RFC 8785, not an existing format; neither RFC defines an approval receipt. The Format B findings are about the payload sketched in §4, not about any deployed format. The request for two independent formats is therefore only partly met.

**No IETF draft was assessed.** #74 lists "relevant IETF individual drafts" as a source without naming any. This note kept to the two formats in the confirmed scope and did not survey individual drafts to choose one. Individual drafts also change between revisions, so each would need a pinned revision and its own reading. This is a gap in coverage, not a finding that none is relevant.

The gap identifiers follow ADR-0024 and remain illustrative.
