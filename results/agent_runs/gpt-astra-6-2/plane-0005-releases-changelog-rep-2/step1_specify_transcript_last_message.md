Created and validated the [Releases & Public Changelog specification](./specs/001-releases-changelog/spec.md) in `specs/001-releases-changelog/`. All 16 [quality checklist items](./specs/001-releases-changelog/checklists/requirements.md) passed. No clarification markers remain.

The specification records three decisions that resolve conflicting PRD requirements: scheduled releases enter RSS only when they go live, widget identity uses a private credential separate from the public embed key, and failed image copies are omitted with an editor-visible diagnostic.

Ready for `$speckit-plan`. Only the specification step was run.