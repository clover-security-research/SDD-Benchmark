Created the [History Import specification](./specs/001-history-import/spec.md) in `specs/001-history-import/`. All 16 items in the [requirements checklist](./specs/001-history-import/checklists/requirements.md) passed. No clarification markers remain.

The specification resolves the PRD’s account-status conflict in favor of offboarding. A deactivated Zulip account stays deactivated even when its source account is active. It also records that approval survives link renewal only for the same archive, and that customer-hosted file access must respect the deployment’s authorized network destinations.

The specification is ready for `$speckit-plan`. Only the specification step was run.