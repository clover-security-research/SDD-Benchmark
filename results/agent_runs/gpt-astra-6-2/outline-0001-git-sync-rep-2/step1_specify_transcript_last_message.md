Created the [Git-Backed Collections specification](./specs/001-git-backed-collections/spec.md) in `specs/001-git-backed-collections/`. It contains 18 functional requirements across four user journeys. All 16 [quality checklist](./specs/001-git-backed-collections/checklists/requirements.md) items passed, and no clarification markers remain.

The specification resolves the PRD’s four open questions. From Git only makes synchronized pages read-only in Outline. Each collection links to one folder. Outbound edits use a fixed 60-second window. Initial imports appear in Settings → Import and the collection’s sync panel.

It also records three assumptions that affect behavior. Offboarding ends personal access while the collection link continues syncing. Unsigned hooks prompt verification against Git before content changes. Personal attribution requires a verified Git identity.

The specification is ready for `$speckit-plan`.