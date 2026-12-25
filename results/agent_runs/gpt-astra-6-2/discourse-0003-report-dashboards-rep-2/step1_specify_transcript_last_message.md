Created the [feature specification](./specs/001-report-dashboards/spec.md) in `specs/001-report-dashboards/`. All 16 [quality checklist](./specs/001-report-dashboards/checklists/requirements.md) items passed. The spec resolves all four PRD open questions and contains no clarification markers.

Two decisions affect the proposed workflows. A manager can discover another group’s report, but an admin must share it with the destination group before publication. Dashboard imports are self-service when matching reports are already authorized. Creating a missing report requires an admin. Both decisions preserve the PRD’s admin-only authorship and sharing rules.

The specification is ready for `$speckit-plan`. Repository lint could not run because Ruby is unavailable.