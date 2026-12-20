# Evidence schema v0.1

Canonical JSON Schema (draft 2020-12) for `record`, `gap`, `claim`, and `bundle-manifest` (ADR-0003).
This is the published contract; the pydantic models in `src/agentic_evidence/model/` mirror it.

**Status:** `record.schema.json` is present and validates all 19 hand-written examples.
`bundle-manifest.schema.json` is present (#37), with its tests in `tests/schema/test_bundle_manifest_schema.py`; no pydantic model mirrors it yet.
`gap` and `claim` schemas remain pending M1 (see [HANDOFF.md](../../../HANDOFF.md)).

**Versioning** ([ADR-0020](../../../DECISIONS.md)): every schema here shares one `schema_version`. This directory and each `$id` name the MAJOR.MINOR (`0.1`), and a patch release edits the files in place. Any `0.1.x` is accepted, and a record is always validated against these files, never against the version it declares. Any other version is rejected.

`bundle-manifest.schema.json` pins `integrity` to `sha256-manifest` (EV-7, ADR-0009), requires `scenario`, `variant` and `seed` (DT-1), and lists exactly `claims.json`, `expected.json`, `gaps.json` and `records.jsonl`, sorted by path (DT-3), each with a flat file name that cannot traverse out of the bundle (SE-5).
A SHA-256 manifest detects accidental change only: anyone who can edit a bundle can rewrite its digests too.
Hand-written example records for every kind in ARCHITECTURE §3.2 are in [examples/](examples/README.md); the record schema and the pydantic models both have to validate them.

## Known differences from the Proposed ADRs

This schema follows ARCHITECTURE and the v0.1 examples. It does not yet follow the Proposed ADRs, so acceptance by this schema must not be read as following them. A follow-up change will apply ADR-0015 and ADR-0016 to the schema, the models, and the examples together. Known differences today:

- ADR-0015 clause 2 ([DECISIONS.md](../../../DECISIONS.md), ADR-0015): `side_effect` is required on a tap `tool.invocation` here, while ADR-0015 removes it from that interception row. `caused_by` is accepted on `interception` records here. A tap `tool.descriptor.observed` with `observed_via: invocation` is accepted here.
- ADR-0015 clause 3: verifying records still carry their full payload here, with `verified_against` naming what was checked.
- ADR-0016 (#41): `descriptor_digest` is a plain `sha256:` string here.
