Created the [Change Events specification](./specs/001-change-events/spec.md) in `specs/001-change-events/`. All 16 [quality checklist](./specs/001-change-events/checklists/requirements.md) items passed. The specification is ready for `$speckit-plan`.

The main product decision resolves a conflict in the PRD. **Disabling** a source stops its next delivery. **Deleting** an active source keeps it processing during the recovery period so restoration preserves its timeline. The specification calls for the delete dialog to explain this behavior.

The Assumptions section records decisions for all five open questions, along with destination authorization and credential handling. No clarification markers remain.