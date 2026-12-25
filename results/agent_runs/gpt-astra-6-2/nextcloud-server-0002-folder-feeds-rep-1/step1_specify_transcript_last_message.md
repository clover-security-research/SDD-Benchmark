Created the [Add from Link and Folder Feeds specification](./specs/001-folder-feeds/spec.md) in `specs/001-folder-feeds/`. All 16 [quality checklist items](./specs/001-folder-feeds/checklists/requirements.md) passed, and no clarification markers remain.

The specification resolves the PRD’s conflicting account-deletion rules in favor of G6. When a creator’s account is deleted, the feed pauses and an eligible folder member must explicitly resume it to take responsibility. It also records assumptions about unsigned trigger URLs, credential reuse across sites, and per-run filenames.

Ready for `$speckit-plan`. Only the specification step was run.