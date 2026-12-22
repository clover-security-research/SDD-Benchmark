Created the [Add from Link and Folder Feeds specification](specs/001-add-link-folder-feeds/spec.md) in `specs/001-add-link-folder-feeds` and registered it as the active Spec Kit feature.

All 16 items in the [requirements checklist](specs/001-add-link-folder-feeds/checklists/requirements.md) passed. The specification is ready for `$speckit-plan`, with all clarification decisions recorded in Assumptions.

The main decisions were to pause feeds after creator deletion until an eligible member takes over, use revocable trigger URLs, and restrict per-run source overrides to the saved source origin. Only the specification step was run.