Created the [Vault feature specification](specs/001-workspace-vault/spec.md) in `specs/001-workspace-vault/`. It covers export and download, scheduled backup, workspace cloning, and cross-instance migration.

All 16 [specification quality checks](specs/001-workspace-vault/checklists/requirements.md) passed. No clarification markers remain.

The specification records assumptions for the PRD’s open questions, including 30-day managed retention, storage costs attributed to the source workspace, capability-limited custom helpers, five URL restore starts per target per rolling hour, and deferred customer-managed keys.

The specification is ready for `$speckit-plan`.