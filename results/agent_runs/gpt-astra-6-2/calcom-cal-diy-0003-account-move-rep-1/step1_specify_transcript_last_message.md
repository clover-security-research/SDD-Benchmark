Created the [Account Move specification](./specs/001-account-move/spec.md) in `specs/001-account-move`. It covers export, all four import paths, attendee link continuity, app connections, and recovery after interrupted imports.

The specification records three decisions that affect behavior: skipping email confirmation requires independently verifiable evidence, a booking identifier collision across hosts is reported and skipped, and a protected bundle copy supports reruns after the original link expires.

All 16 [quality checklist](./specs/001-account-move/checklists/requirements.md) items passed. No clarification markers remain. Only the specification step was run. The feature is ready for `$speckit-plan`.