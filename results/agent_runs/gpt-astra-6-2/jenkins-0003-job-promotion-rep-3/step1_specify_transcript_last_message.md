Created the [feature specification](./specs/001-promote-job-bundles/spec.md) in `specs/001-promote-job-bundles/`. It covers all six promotion journeys. All 16 [quality checklist](./specs/001-promote-job-bundles/checklists/requirements.md) items passed, and no clarification markers remain.

The specification resolves the PRD’s four open questions: new jobs use destination build numbering, older plugins trigger a warning, the UI uses **Promote**, and large exports support incremental transfer with bounded memory.

Where the PRD’s permission table conflicts with its manual-permission goal, the specification gives that goal precedence. Recoverable secret export requires access to unredacted configuration, updating an existing item requires configuration permission, and browser handoff opens a preview that requires a deliberate target-side action to apply. These decisions are recorded under **Assumptions**.

Ready for `$speckit-plan`.