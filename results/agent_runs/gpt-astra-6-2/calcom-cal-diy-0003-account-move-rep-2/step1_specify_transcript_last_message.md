Created the [Account Move specification](./specs/001-account-move/spec.md) in `specs/001-account-move/`. It covers export, all four import paths, attendee link continuity, and recovery from interrupted or repeated imports.

All 16 items in the [quality checklist](./specs/001-account-move/checklists/requirements.md) passed. No clarification markers remain.

The specification records three decisions that affect account access: skipping email confirmation requires trustworthy evidence beyond the editable profile, destination admins confirm imported privileges and lock states, and a booking identifier collision with another host is skipped and reported.

The specification is ready for `$speckit-plan`.