Created the [History Import specification](./specs/001-history-import/spec.md) in `specs/001-history-import`. All 16 [quality checklist](./specs/001-history-import/checklists/requirements.md) items passed, and no clarification markers remain.

The specification resolves the PRD’s account-status conflict in favor of offboarding: a person already deactivated in Zulip stays deactivated. It also records the v1 decisions to defer full dry runs and Rocket.Chat imports, preserve existing emoji on name collisions, and make organization-wide announcements opt-in.

The specification is ready for `$speckit-plan`.