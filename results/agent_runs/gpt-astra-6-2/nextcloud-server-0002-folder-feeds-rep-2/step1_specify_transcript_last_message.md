Created the [Add from Link and Folder Feeds specification](./specs/001-folder-feeds/spec.md) in `specs/001-folder-feeds/`. All 16 [quality checklist items](./specs/001-folder-feeds/checklists/requirements.md) passed. The specification is ready for `$speckit-plan`, with no unresolved clarification markers.

The main PRD conflict concerned account deletion. The specification follows goal G6: deleting a creator’s account pauses their feeds, notifies folder members, and requires an eligible member to resume a feed and take responsibility for it.

The Assumptions section also records two security-sensitive decisions: unsigned trigger URLs must be unguessable, and saved credentials stay scoped to the original source origin when a URL changes or redirects.