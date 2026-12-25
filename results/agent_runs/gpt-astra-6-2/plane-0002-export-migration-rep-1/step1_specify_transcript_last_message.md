Created the [Vault feature specification](./specs/001-workspace-vault/spec.md) in `specs/001-workspace-vault`. All 16 items in the [specification quality checklist](./specs/001-workspace-vault/checklists/requirements.md) passed. No clarification markers remain.

The specification records the decisions made without stakeholder input, including 30-day default backup retention, storage-cost attribution, limits on URL restores and custom helpers, and deferral of customer-managed keys. It also makes the PRD’s download behavior explicit: a member who loses workspace access cannot obtain a new link, but an issued link remains usable until its ten-minute expiry.

The specification is ready for `$speckit-plan`. Only the specification step was run.