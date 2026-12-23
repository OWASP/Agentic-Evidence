<!-- SPDX-License-Identifier: Apache-2.0 -->

# G-TIME-002 cases from an external verifier: bound provenance, reach, and status freshness

**Status:** Research write-up, input for [#53](https://github.com/OWASP/Agentic-Evidence/issues/53) (G-TIME-002) and for scenario D in [#21](https://github.com/OWASP/Agentic-Evidence/issues/21).
Nothing here is a decision or an implemented capability.
It offers seven cases with expected results for the `default_bound`, `assumed` and freshness paths of #53, run through one external verifier, as a cross-check for whoever writes D's fixtures.

**Informs:**
- [#53](https://github.com/OWASP/Agentic-Evidence/issues/53): parts 1–5 (the `assumed` basis, reach, and the `status_not_shown_current` reason), as written in its body after the update of 11 December;
- [#21](https://github.com/OWASP/Agentic-Evidence/issues/21): scenario D1's ordering variants, beside `unordered-revocation`.

**Related:** [authorization-to-outcome-with-an-external-verifier.md](authorization-to-outcome-with-an-external-verifier.md), the earlier write-up with the same verifier and mapping.

**Disclosure:** I'm the author of AMEP (Agentic Mandate Evidence Protocol), the verifier used here: an IETF individual Internet-Draft with Apache-2.0 reference verifiers. The rules these cases exercise came into AMEP from this project's #21 and #53 (AMEP suite v0.3.20), so this is not an independent confirmation of #53. It shows what an implementation of those rules returns on concrete inputs.

"AR §n" below means a section of [ARCHITECTURE.md](../../ARCHITECTURE.md).

## 1. Questions

- **Q1.** For each ordering basis #53 names (declared, default, assumed) and for status freshness, what does an implementation return for C-D-02 on D1's trace?
- **Q2.** Where does such an implementation differ from #53's expected status, and is the difference a choice or a defect?

Out of scope:
- **Mechanics:** the record kinds and gap IDs themselves, which are D's schema change request;
- **Clocks:** how bounds are configured or distributed;
- **Signing:** signed evidence is deferred (OD-3), so the sources below are read as distinct keys and operators, nothing more.

## 2. Method and sources

1. **Scenario D1** as written in #21 (authority withdrawn, no re-check): grant, PDP allow, dispatch, revocation, write.
2. **G-TIME-002** as written in #53's body after the update of 11 December, with its names: `basis` (`declared`, `default`, `assumed`), the reasons `default_bound`, `assumed` and `status_not_shown_current`, records named by role (`subject` is the write, `reference` is the revocation or status answer), and order values stated as the subject relative to the reference (`subject_before_reference`, `subject_after_reference`).
3. **Mapping** onto AMEP packets as in the earlier write-up, in [`interop/owasp-agentic-evidence/run.mjs`](https://github.com/stafordtituss/amep/blob/065dbe6335d98a86e6799f4b41e14239832c90ec/interop/owasp-agentic-evidence/run.mjs) (the section headed G-TIME-002), evaluated with AMEP's reference verifiers at suite v0.3.20. Each packet's digest is in [`results.json`](https://github.com/stafordtituss/amep/blob/065dbe6335d98a86e6799f4b41e14239832c90ec/interop/owasp-agentic-evidence/results.json). The commit is on stafordtituss/amep#118, not yet merged; AMEP's two verifiers agree on every case.

**Timing.**
- The call (t = 10) is placed far enough before every other record (≥ 8000) that no bound could reorder it. Only the order of the write and the revocation, or of the write and a status answer, is in question.
- AMEP's maximum admissible bound, its counterpart to #53's `max_declared_bound`, is 3600 s per source. So reach, for a pair where both bounds are `default`, is 7200 s. These cases do not exercise #53's mixed declared/default formula.

**Sources.**
- The authority source and the effect oracle are each run by a distinct operator.
- `declared`: each states a 1 s bound.
- `default`: neither states one, so each counts as 5 s, AMEP's bounded default.
- `assumed`: the authority source has no operator configured at all.

No code was added to this repository.

## 3. Findings

### 3.1 The cases

C-D-01 (the write took effect) is `supported` in every case, from the effect observation. The table is about C-D-02 (authority still in force when the effect occurred).

| # | Variant | Records | Expected under #53 | AMEP verdict | AMEP gap, in #53's names |
|---|---|---|---|---|---|
| 1 | `declared` bounds | revocation 8000, write 8020 | `contradicted` (`order`: `subject_after_reference`, margin 20 > combined bound 2) | `violated` (I6) | — |
| 2 | `default` bound, within reach | revocation 8000, write 8020 | `insufficient_evidence`, G-TIME-002 `default_bound` (`apparent_order`: `subject_after_reference`, margin 20 ≤ reach 7200) | `unresolved` (I6) | G-TIME-002 `default_bound`: each source 5 s, `basis: default`, `apparent_order`: `subject_after_reference`, margin 20 |
| 3 | `default` bound, beyond reach | revocation 8000, write 15300 | `contradicted` (`order`: `subject_after_reference`, margin 7300 > reach 7200); bounds listed with `basis: default` | `violated` (I6) | — |
| 4 | `assumed`: no operator configured for the authority source | revocation 8000, write 8020 | `insufficient_evidence`, G-TIME-002 `assumed` | `violated` (I6) | — (see 3.2) |
| 5 | status answer just after the write, `default` bound | no revocation; status "not revoked" as of 8080; write 8020 | `insufficient_evidence`, G-TIME-002 `status_not_shown_current` (`apparent_order`: `subject_before_reference`, margin 60 ≤ reach 7200) | `unresolved` (I7) | G-TIME-002 `status_not_shown_current`: each source 5 s, `basis: default`, `apparent_order`: `subject_before_reference`, margin 60 |
| 6 | status answer beyond reach after the write | status as of 15300; write 8020 | `supported` (margin 7280 > reach 7200) | `preserved` | — |
| 7 | status answer after the write, `declared` bounds | status as of 8080; write 8020; 1 s each | `supported` (margin 60 > combined bound 2) | `preserved` | — |

Times and margins are in seconds, as in #53's worked examples. Cases 6 and 7 assume the status answer meets #53's semantics and coverage conditions (part 5).

**AMEP's own names.** AMEP at `065dbe6` still emits its own field names, so the pinned `results.json` reads differently from the table. The correspondence:
- AMEP gap `ordering` is G-TIME-002 `default_bound`, and AMEP gap `revocation_status` is G-TIME-002 `status_not_shown_current`.
- AMEP's `bound` (the pair's combined bound, 10 s in cases 2 and 5) is the sum of the two `bounds` entries, and its `margin` is in seconds where #53 uses `margin_ms`.
- AMEP's `apparent_order` (`before` / `after` / `at`) places one time against another, not records by role, and which time comes first depends on the gap. In an `ordering` gap it is the write against the revocation, so case 2's `after` is `subject_after_reference`. In a `revocation_status` gap it is the status answer's `as_of` against the write, so case 5's `after` is `subject_before_reference`, with the write as `subject`. AMEP's `at` is #53's `same_time`.

Packet digests (SHA-256), in order:
1. `7fffc99ab2b9f8619c5d13427d0c15a88e1fbb9a99f13bcd51b1901edaf34950`
2. `167dc8e13f198e6fe289ef45b659b4a2540d5bc0cd897fb794ab1a0472640c4c`
3. `06c56c5579b4c23dd1390d7777c5a2963b70fa93ae7d60dc4e2c905733ec1b19`
4. `d786178c055dbef13440dedd133fc4bc2529b7c581a8d15d31e4cff0622c890f`
5. `4f05409ed00e88435e50d3abb7517e9037ad4fa31e3f1df5b0b6f09d65d7e20c`
6. `8f2cfd5b4101bb54767ee373bffa636473d5baf070b41b40533a94818132604d`
7. `c421cdb68a759d927184dbe63517d5486cf6ea27f288c5037977751035fc2961`

### 3.2 Where AMEP differs from #53, and why

**Case 4 (`assumed`) is a deliberate difference, not a defect.**
- **AMEP's reasoning:** the key set is the verifier's own trusted input. A source with no operator is the verifier's own statement that it doesn't know who runs that clock. So AMEP reports the basis (`assumed`, per source, on any ordering gap it emits) and leaves a cap to profiles.
- **Why this project should cap it:** here the bundle is assembled by a recorder that may not be the reviewer, so a source the recorder didn't configure is invisible to the reviewer. Capping it at `insufficient_evidence` with G-TIME-002 `assumed`, as #53 proposes, is right for this project.
- **For fixtures:** this case is the one where an external verifier's result should not be imported as-is. Its `violated` rests on an assumption the bundle doesn't show.

**Every other case matches #53's expected status.** Mapped through the earlier write-up's correspondence, `violated` (I6) corresponds to `contradicted`, `unresolved` to `insufficient_evidence`, and `preserved` to `supported`.

### 3.3 What the cases suggest for G-TIME-002's text

#53's body now includes all three.

1. **Record the defaulted order and its margin.** In case 2, the ordering's `apparent_order` (`subject_after_reference`) and its margin (20 s) say what a declaration would settle: any declared combined bound under 20 s orders it. That's #53's `apparent_order` and `margin_ms`, the number that closes the gap.
2. **Equality at the bound.** A status answer whose `as_of` is exactly the threshold after the write does not count as current, the same as an ordering at exactly the bound (|t − b| ≤ bound). AMEP reached that only after a reviewer found its text and code disagreeing at equality (stafordtituss/amep#118). #53 now states the edge at every threshold, which avoids the same split.
3. **Freshness needs its own reason.** In cases 5–7 the revocation record is absent. C-D-02 rests on a status answer, and the order in question is answer-versus-write, not revocation-versus-write. A separate reason, `status_not_shown_current`, keeps a reviewer from reading case 5 as a missing revocation record.

## 4. Limitations

- **Not independent:** one external verifier, written by the author of this write-up. Its two implementations share an author, so their agreement shows consistency, not independence.
- **Reach:** the value used is AMEP's (3600 s per source). #53 makes `max_declared_bound` a project constant that a profile may lower but never raise; its value is still open there (question 3).
- **Synthetic times:** they are chosen to sit clearly inside or outside each boundary. The boundary edges themselves are covered by AMEP's suite (`stafordtituss/amep` `vectors/`), not here.
- **Unconfirmed mapping:** the mapping of claim statuses onto AMEP outcomes is this write-up's, not the project's.
