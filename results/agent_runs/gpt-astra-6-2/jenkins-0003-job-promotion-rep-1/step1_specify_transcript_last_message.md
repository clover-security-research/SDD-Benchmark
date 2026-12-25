Created the [feature specification](./specs/001-job-bundle-promotion/spec.md) in `specs/001-job-bundle-promotion/`. It covers all six user journeys. All 16 [quality checklist](./specs/001-job-bundle-promotion/checklists/requirements.md) items passed, and no clarification markers remain.

The specification records four product decisions: new jobs use the target’s initial build number, older plugins trigger a warning, the action is named **Promote**, and large bundles stream.

Where the PRD’s mechanics conflict with its permission and review goals, the specification requires explicit authority to export recoverable secrets, per-item permission to update existing jobs, folder-scoped controller trust, and fresh approval when reviewed content changes. Browser handoff opens a preview and preserves target-side protections for Apply.

The specification is ready for `$speckit-plan`.