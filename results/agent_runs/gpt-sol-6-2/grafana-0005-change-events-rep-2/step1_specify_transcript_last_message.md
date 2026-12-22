Created the [Change Events specification](specs/001-change-events/spec.md) in `specs/001-change-events` and registered it as the active Spec Kit feature. All 16 items in the [requirements checklist](specs/001-change-events/checklists/requirements.md) passed, and no clarification markers remain.

The spec resolves the deletion conflict by keeping deliveries active during recoverable deletion and using disablement as the immediate cutoff. It also records assumptions for Argo CD URL credentials, raw delivery and replay access, cross-org authorization, enrichment safeguards, and the PRD’s five open questions.

The specification is ready for `$speckit-plan`. Only the specification step was run.