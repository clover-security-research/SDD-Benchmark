Created the [Git-Backed Collections specification](specs/001-git-backed-collections/spec.md) in `specs/001-git-backed-collections` and registered it in `.specify/feature.json`. All 16 items in the [quality checklist](specs/001-git-backed-collections/checklists/requirements.md) passed. The draft has no unresolved clarification markers and is ready for `$speckit-plan`.

The draft resolves the four open PRD questions: From Git only makes synced documents read-only for content and placement, each collection links to one folder, outbound edits use a 60-second batching window, and first-import progress appears in the collection’s sync panel. The outbound delivery target is measured after the batch closes.

The draft also records changes to the PRD’s access rules: generic webhooks require authentication, private Git destinations require workspace-admin approval, public diagnostics are sanitized, member attribution requires identity verification, and sync pauses when the owner loses authority until a manager takes over.

Only the specification step was run.