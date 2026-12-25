Created the [feature specification](./specs/001-audit-compliance-streaming/spec.md) in `specs/001-audit-compliance-streaming/`. All 16 [quality checklist](./specs/001-audit-compliance-streaming/checklists/requirements.md) items passed. No clarification markers remain.

The specification assumes **180-day retention**, **integrity verification enabled by default** when compliance auditing is active, and **independent site and organization streams**. It also resolves two PRD conflicts: privileged service-account actions remain auditable, and sensitive values are masked even when investigators request before-and-after context.

The specification is ready for `$speckit-plan`.