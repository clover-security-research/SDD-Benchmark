Created [spec.md](specs/001-inbound-webhook-triggers/spec.md) in `specs/001-inbound-webhook-triggers/`. All 16 items in the [quality checklist](specs/001-inbound-webhook-triggers/checklists/requirements.md) passed. No clarification markers remain. The specification is ready for `$speckit-plan`.

The spec records two decisions where the PRD’s requirements conflict. Manual redelivery requires both the developer and the hook owner to have Build permission on each target. Delivery diagnostics mask credentials while preserving the remaining request details for comparison.

For the first release, the spec includes a Generic `curl` example, documents Bitbucket Data Center through the Generic preset, and defers the sample-delivery button and NDJSON export.