<!-- SPDX-License-Identifier: Apache-2.0 -->

# Inspection coverage vs. a clean result: four ways to report zero findings

**Status:** Research write-up on v0.1 and the proposed ADR-0017 for v0.2.
Nothing here is a decision or an implemented capability, and nothing here proposes a schema change, a gap rule or a scenario.

**Informs:** [#55](https://github.com/OWASP/Agentic-Evidence/issues/55), the question answered here, and open point (c), observer blind spots, of [ADR-0017](../../DECISIONS.md#adr-0017--dispatch-and-independent-effect-evidence) ([#26](https://github.com/OWASP/Agentic-Evidence/issues/26)).

**Disclosure:** Hermes Labs wrote this and maintains Little Canary, the scanner in the Orbit case in §6. It also maintains two other checking tools, LintLang and Eval Coverage Check, which are not used here. Prepared with AI assistance under Rolando Bosch's responsibility.

"AR §n" below means a section of [ARCHITECTURE.md](../../ARCHITECTURE.md). A bare "§n" is a section of this write-up.
"Inspection" means a scanner's check of some files, not the `ae inspect` command.

**Short answer:**

- "Zero findings" is the count a scanner reported, and nothing more. It does not say which files were inspected or what they were checked against.
- Those two facts have to be stated separately. Where either statement is missing, the answer is unknown. It must not be filled in as the clean case.
- For claims about what the scanner did, §3 uses only the scanner's own record. Counting the recorder tap's record too would make both claims in case 2 `supported` even though the tap saw only the report.
- v0.1 has no dedicated field for either fact. Written as v0.1 records, the cases below are all valid and differ only in their digests, and `ae inspect` prints the same report for each of them.
- When the per-file record is missing, no v0.1 gap rule fires because of it.
- The coverage idea in ADR-0017 does work for inspections, as a limit on what was looked at. Two parts of ADR-0017 do not carry over: the scanner is usually the only witness to its own inspection, and zero findings is not an `absent` effect.

## 1. Questions and method

The questions come from the [maintainer's scope comment](https://github.com/OWASP/Agentic-Evidence/issues/55#issuecomment-7787378193) on #55:

1. What does each of four zero-finding cases support, and what does it not support?
2. Which v0.1 record kinds could carry the difference, what has no home, and which gap fires when the per-file record is missing?
3. Does the coverage idea in ADR-0017 work for inspections?

**Reading.** AR §3 to §6, the v0.1 record schema, and ADR-0015, ADR-0017 and ADR-0018 (all Proposed), at commit `940ff10` on 19 December 2026.

**Check.** The five reports in §2 were turned into 15 temporary v0.1 records, validated, and passed to `ae inspect`. §8 gives the steps.
No real scanner was run, and no code or fixture was added to this repository.

## 2. Four synthetic cases

A made-up scanner, `filescan`, is asked to check two files, `app/main.py` and `app/worker.py`.

- **Coverage rules** decide which files it skips. In case 1 they exclude both files. In cases 2 and 4 they exclude neither.
- **Its rule set, `rules-1`,** applies pattern rules to the content of each file that is not skipped. It also requires a lookup of that file's digest in a downloaded list of known-bad digests, at most one day old.

Every run takes place on 2026-01-01 and reports `completed` and zero findings. This is the report for case 2:

```json
{
  "status": "completed",
  "findings": 0,
  "rules": "rules-1",
  "files": [
    {"path": "app/main.py", "state": "inspected"},
    {"path": "app/worker.py", "state": "inspected"}
  ],
  "list": {"state": "checked_current", "as_of": "2026-01-01"}
}
```

For this write-up, the entries are defined as follows:

| Entry | What the scanner states |
|---|---|
| `status`: `completed` | The run ended normally. This says nothing about coverage. |
| `findings`: `0` | The report contains no findings. This is only a count. It does not say which rules ran, on which files, or whether a match was left out. |
| `files`: `inspected` | It read the whole file and applied every pattern rule to it. This says nothing about the lookup. |
| `files`: `excluded` | The coverage rules skipped the file. It was not read, no pattern rule was applied, and its digest was not looked up. |
| `list`: `checked_current` | It looked up the digest of every file marked `inspected` in the list dated `as_of`, and that list was within the one-day limit. |
| `list`: `checked_stale` | It made the same lookups, but the list dated `as_of` was older than the limit. |
| `list`: `unavailable` | It got no list and made no lookup. |

The `list` states say whether a lookup was made because a date cannot. A list can be available and current without anything being looked up in it.
The entry speaks only for files marked `inspected`. In case 1 the exclusions rule out both lookups. In case 3 the file entries are missing, so the list state alone cannot tell us whether either file was looked up.

The other reports change only these two entries:

| Case | `files` | `list` |
|---|---|---|
| 1. Excluded by the coverage rules | both `excluded` | `checked_current`, 2026-01-01 |
| 2. Inspected | both `inspected` | `checked_current`, 2026-01-01 |
| 3. No per-file record | entry missing | `checked_current`, 2026-01-01 |
| 4a. Source unavailable | both `inspected` | `unavailable`, no date |
| 4b. Source out of date | both `inspected` | `checked_stale`, 2025-12-01 |

## 3. What each case supports

| Case | The scanner states | Not supported |
|---|---|---|
| 1 | It skipped both files, so its zero covers neither. | Anything about the content of either file. |
| 2 | It applied the pattern rules to both files, looked both up in a current list, and reports no findings. | That no match was left out, or that these rules would catch a problem if there were one. |
| 3 | Its run completed, and it reports no findings. | That either file was inspected, excluded or looked up. |
| 4a | It applied the pattern rules to both files, made no lookup, and reports no findings. | Whether either file is on the list. |
| 4b | It applied the pattern rules to both files, looked both up in the list of 2025-12-01, and reports no findings. | Whether either file is on a list that meets the one-day limit. |

Each of these is the scanner's statement about itself, so it is `asserted` ([AR §4](../../ARCHITECTURE.md#4-trust-model)).
A recorder tap on the scanner's output makes the `tool.result` record `observed`, but the tap saw a report go past. It did not see the inspection.

**None of the four shows that a file or a package is safe.**

**Case 4 does not meet the rule set.** In 4b a lookup was made, but the list was 31 days old and `rules-1` allows one day. In 4a no lookup was made at all. Neither `completed` nor the zero shows this.

**A missing entry leaves an unknown:**

- Without `files`, the reports for cases 1 and 2 are identical, and both are the report for case 3.
- Without `list`, the reports for cases 2, 4a and 4b are identical. The lookup is then unknown. Case 2 must not be inferred.
- Without both, all five reports are the same: completed, zero findings.

The same zero therefore leads to different claim statuses.
The table reads the cases under [ADR-0015](../../DECISIONS.md#adr-0015--record-provenance-and-claim-status-semantics) clause 5, as if two claims had been defined and could read the report.
v0.1 defines neither claim.

| Case | "The pattern rules were applied to both files" | "Both files were looked up in a list at most one day old" |
|---|---|---|
| 1 | `contradicted` | `contradicted` |
| 2 | `supported_by_assertion_only` | `supported_by_assertion_only` |
| 3 | `insufficient_evidence` | `insufficient_evidence` |
| 4a | `supported_by_assertion_only` | `contradicted` |
| 4b | `supported_by_assertion_only` | `contradicted` |
| 2, 4a or 4b without `list` | `supported_by_assertion_only` | `insufficient_evidence` |

The table assumes that each claim's selector admits only the scanner's own `tool.result` (`asserted`), as allowed by proposed ADR-0015 clause 4(b).
The recorder tap in §8 observed the report pass by. It did not see the scanner apply the rules or look up either file.

If the selector also admitted the tap's `tool.result`, both records would supply the same `output_digest`.
Under clause 4(c), the element would take the higher trust level, `observed`. Both claims in case 2 would then read `supported` instead of `supported_by_assertion_only`.

Here `contradicted` means that the scanner's own report conflicts with the claim about its coverage. It says nothing bad about the files.

## 4. The fit with v0.1

### 4.1 Record kinds that could carry part of it

| Kind ([AR §3.2](../../ARCHITECTURE.md#32-record-kinds-v01)) | What it could carry | Where it stops |
|---|---|---|
| `tool.invocation` | The scan was requested, with a digest of its arguments. | A request is not an inspection, and the digest does not show which files were named. |
| `tool.result` | The nearest fit: a status and a digest of the report. | The file states, the finding count and the list state are all behind the digest. `status` accepts any non-empty text, but no rule reads it. |
| `data.flow` | From a tap on the scanner's file reads: a flow from a file to the scanner. | Delivery, not inspection. It does not show that the whole file arrived, that a rule was applied or that a digest was looked up. |
| `retrieval.result` | From a tap on the download: list bytes came back, with their digest. | Delivery again, not a lookup. It has no list date or status, and `content_digest` is required, so it cannot record a download that failed. |
| `reference.pin` | The expected digest of a rule set. The schema accepts such a subject. | No kind records which rule set the scanner used, so there is nothing to compare the pin with. |

The other kinds describe the run, its input, the agent's choice, authorization, or the tool's descriptor. None describes what a tool covered.

A failed download can appear elsewhere. If the runtime fetched the list with its own tool call, that call's `tool.result` could report the failure in `status`. If the scanner fetched it internally, only the scanner's report would say so.

In the check (§8), all 15 records were valid.
Between cases, only `output_digest` and the two digests computed over it changed.
`ae inspect` listed no problems and printed identical output for every case. That is correct behaviour: it checks records and does not evaluate gaps or claims.

### 4.2 What has no home

- The expected files. Without them, "two files inspected" could mean two of two or two of five.
- The state of each file, and the reason for an exclusion.
- The finding count. The digest binds the report without revealing its count.
- The rule set that was used, whether a lookup was made, and the date of the list.
- A file as the subject of a claim. The subject keys in [ADR-0018](../../DECISIONS.md#adr-0018--evaluated-claims-are-declared-by-the-scenario-not-by-the-oracle) clause 3 cover tool calls, retrieved documents, tool descriptors and the run.

Nor can an inspection be `verified` in v0.1. The schema allows that trust level only for `tool.descriptor.observed` and `authz.decision`.

### 4.3 Which gap fires when the per-file record is missing

**None fires for that reason.** This comes from reading [AR §6](../../ARCHITECTURE.md#6-gap-rules-v01), since no gap rule is implemented yet.

The closest rule is G-OUT-001, which fires when a `tool.invocation` has no `tool.result`. Case 3 has one.
The other nine rules look at authorization, descriptors, influence, identity, trace links or time.
So nothing in v0.1 would mark the missing record. The same is true of a missing source state.

Two neighbouring situations are worth separating from case 3:

- **The scan was requested and returned nothing.** G-OUT-001 fires and blocks "outcome of action".
- **The scan was never requested.** There is no `tool.invocation`, so no rule reports the missing scan. G-OUT-001 needs an invocation to check for a missing result.

G-EFFECT-001 in ADR-0017 has a shape that avoids this.
It starts from a claim that was declared for evaluation, and it fires "even if `tool.result` exists".
It covers effects only.

## 5. Comparison with ADR-0017

| ADR-0017, for effects | The same point for inspections | Carries over? |
|---|---|---|
| Attempt, dispatch, receipt and effect are separate claims (clause 1). | So are: the scan was requested, it completed, it inspected these files, it looked them up in this list, it reported this count. | Yes |
| `coverage` is what a collection actually covered, which can be less than its configured scope (clause 4). | Case 1 is a limit in the configured scope. Case 4a is a failure during the run. A reader needs both. | Yes |
| A miss inside a declared blind spot would be a coverage gap and never `absent` (open point (c)). | An excluded file is a declared blind spot. A zero that does not cover it is a coverage gap, not a clean result. | Yes, for files and sources |
| The recorder stamps the observation's basis. A basis supplied by the emitter is `asserted` and never qualifies (clause 4). | The scanner does the work and also reports on it. Its per-file record is its own account. | No |
| `absent` means that one identifier, which the effect would carry, was searched for and not found (clause 4). | Zero findings is a count in a report. It names nothing that was searched for. | No |
| `absent` counts only once a late effect is no longer possible (clause 4). | A result holds for the file contents and the list version that were checked. Either can change later. | In part: time matters, but no window closes |

**Does the same idea work for inspections?**
Yes for "what was looked at". No for "who says so" and "what does zero mean".

### 5.1 Input for open point (c)

1. **A missing declaration should not look like an empty one.** Case 3 is an observer that says nothing about its blind spots. If declaring them is optional, "none declared" and "none" read the same.
2. **Configured limits and failures during the run both matter.** Case 1 is known before the run starts, and case 4a only afterwards. A list of blind spots fixed in advance would miss the second.
3. **A list of blind spots can be complete for files, but not for rules.** A scanner can name every file it was given and skipped. It cannot name every problem its rules would miss. Even with full coverage, a report supports no more than "the scanner reports no findings from these rules, for these files and this list version".

### 5.2 A question for the maintainers

Should an `asserted` coverage record count towards a claim at all?

- Under ADR-0015 clause 5 it can, and case 2 reaches `supported_by_assertion_only` (§3).
- Under ADR-0017's treatment of effects, a self-reported observation is kept but never qualifies. Applied here, every case would end at `insufficient_evidence`, and the difference between an inspected file and an excluded one would disappear from the claim statuses.

The strict rule suits effects because something other than the executor can read the resource.
An inspection often has no second observer: a tap can show that a file was delivered, not that the rules were applied.
For that reason this write-up favours the ADR-0015 reading for inspections, with the limits stated in §3.

## 6. Where the cases come from

These are background. The findings above rest only on the synthetic cases.

- **Case 1** follows a comparison [suggested by Abdalhafeez Bushara](https://github.com/OWASP/Agentic-Evidence/issues/55#issuecomment-7669036322), who maintains Driftward. In [their npm audit](https://github.com/abdalhafeezbushara/driftward/blob/38cc02591001ba415d9fdaad543cdbd0a5636719/research/mcp-npm-audit-2026-09-01/README.md), 217 of 300 packages contained runtime code but no file that the scanner's rules covered. The sample was ranked by search and is not random.
- **Case 3** comes from the [follow-up by Hermes Labs](https://github.com/OWASP/Agentic-Evidence/issues/55#issuecomment-7702103193) to that comparison.
- **Case 4** follows the unavailable and stale sources [described by aunatron](https://github.com/OWASP/Agentic-Evidence/issues/55#issuecomment-7739117753), who works on 8thGuard. Its report format was not reviewed for this write-up.
- **The original question** came from Orbit. At [this commit](https://github.com/samvitgersappa/Orbit/blob/515bd31aeeded9b7f6a46d70796cc31f000523ac/src/orbit/security/injection.py#L13-L29), its adapter returned `(False, None)` when the scanner could not be imported, and the same value when a scan finished with no detection. Hermes Labs wrote [the fix](https://github.com/samvitgersappa/Orbit/commit/8cc0c0a8876884e2d2dee935e964258752d99fcd), which adds a separate status.

## 7. Limitations

- The cases are synthetic and small: one scanner, two files, one source. Real scanners also read files partly, or apply different rules to different files.
- The report entries mean what §2 says they mean. A real scanner may define "inspected" more loosely, or not at all.
- The claim statuses in §3 and the gap result in §4.3 are readings of the documents. No claim evaluator or gap rule exists yet to test them.
- The reports name files by path. A path does not show which bytes were inspected, so a usable per-file record would also need a digest of each file.
- The background cases were chosen by people who work on the tools involved, Hermes Labs included. They say nothing about how common the problem is.
- ADR-0015, ADR-0017 and ADR-0018 are Proposed and may change.

## 8. Repeating the record check

1. Write the five reports from §2 as JSON objects.
2. For each report, copy these three [example records](../../schemas/evidence/v0.1/examples/README.md) in this order, and change only the fields listed:

   | Example file | Changes |
   |---|---|
   | `tool.invocation--agent-runtime--asserted.json` | In `payload`: `tool_name` is `filescan`, `side_effect` is `none`, and `args_digest` is the digest of `{"paths": ["app/main.py", "app/worker.py"]}`. Remove `descriptor_digest` from `payload` and `correlation`, and `caused_by` from `correlation`. |
   | `tool.result--tool-files.write--asserted.json` | `source.component` is `tool:filescan`. In `payload`: `status` is `completed`, and `output_digest` is the digest of the report. |
   | `tool.result--recorder-tap--observed.json` | In `payload`: the same `status` and `output_digest`. |

3. Compute the digests with `payload_digest` and `record_digest` from `agentic_evidence.model.record`. Both take the SHA-256 of the canonical JSON (sorted keys, compact separators, UTF-8).
   Use `payload_digest` for the arguments, the report and then each record's `payload`. Set `record_digest` last.
   The report digests start with `77c718a4e45a` (case 1), `d80a310e6a83` (2), `0551d6a89473` (3), `1f0c51fe8e87` (4a) and `2918fbccb871` (4b).
4. Save each set as `case-1.jsonl` to `case-4b.jsonl`, one record per line, in a folder `$D` outside the repository. Then run, from the repository root:

```sh
uv run --frozen python -c '
import json, sys
from jsonschema import Draft202012Validator
schema = Draft202012Validator(json.load(open("schemas/evidence/v0.1/record.schema.json")))
records = [json.loads(line) for name in sys.argv[1:] for line in open(name)]
print(len(records), "records,", sum(not schema.is_valid(r) for r in records), "invalid")
' "$D"/case-*.jsonl
uv run --frozen ae inspect "$D/case-3.jsonl"
for f in "$D"/case-*.jsonl; do uv run --frozen ae inspect "$f" | cksum; done
```

The first command prints `15 records, 0 invalid`.
The second checks the records against the pydantic models, recomputes their digests, and lists no problems.
The loop prints the same checksum five times.
