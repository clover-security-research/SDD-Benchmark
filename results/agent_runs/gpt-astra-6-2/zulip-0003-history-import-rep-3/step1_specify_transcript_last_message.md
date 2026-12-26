Created the [History Import specification](./specs/001-history-import/spec.md) in `specs/001-history-import/` and recorded the directory in [Spec Kit’s feature pointer](./.specify/feature.json).

All 16 [quality checklist items](./specs/001-history-import/checklists/requirements.md) passed. No clarification markers remain.

The specification resolves the PRD’s account-status conflict in favor of offboarding: a deactivated Zulip account stays deactivated even when its source account is active. It also records that link renewal preserves approval only for the same archive, existing Zulip emoji win name collisions, and welcome announcements are opt-in. Full dry runs and Rocket.Chat merges are deferred.

The specification is ready for `$speckit-plan`.