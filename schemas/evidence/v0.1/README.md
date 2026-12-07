# Evidence schema v0.1

Canonical JSON Schema (draft 2020-12) for `record`, `gap`, `claim`, and `bundle-manifest` (ADR-0003).
This is the published contract; the pydantic models in `src/agentic_evidence/model/` mirror it.

**Status:** `record.schema.json` is present and validates all 19 hand-written examples; `gap`, `claim`, and `bundle-manifest` schemas remain pending M1 (see [HANDOFF.md](../../../HANDOFF.md)).
Hand-written example records for every kind in ARCHITECTURE §3.2 are in [examples/](examples/README.md); the record schema and the pydantic models both have to validate them.

## Known differences from the Proposed ADRs

This schema follows ARCHITECTURE and the v0.1 examples. It does not yet follow the Proposed ADRs, so acceptance by this schema must not be read as following them. A follow-up change will apply ADR-0015 and ADR-0016 to the schema, the models, and the examples together. Known differences today:

- ADR-0015 clause 2 ([DECISIONS.md](../../../DECISIONS.md), ADR-0015): `side_effect` is required on a tap `tool.invocation` here, while ADR-0015 removes it from that interception row. `caused_by` is accepted on `interception` records here. A tap `tool.descriptor.observed` with `observed_via: invocation` is accepted here.
- ADR-0015 clause 3: verifying records still carry their full payload here, with `verified_against` naming what was checked.
- ADR-0016 (#41): `descriptor_digest` is a plain `sha256:` string here.
