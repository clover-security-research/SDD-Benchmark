Created the [feature specification](specs/001-job-bundle-promotion/spec.md) in `specs/001-job-bundle-promotion` and recorded the feature directory in `.specify/feature.json`.

All 16 items in the [requirements checklist](specs/001-job-bundle-promotion/checklists/requirements.md) passed. The spec has no unresolved clarification markers and is ready for `$speckit-plan`. Only the specification step was run.

The spec keeps **Promote** as the label, uses target defaults for new-job build numbering, treats older plugin versions as warnings unless the configuration fails validation, and requires large bundles to work without loading the entire archive into memory.

It also records changes to the PRD’s authorization and approval rules. Secret transfer requires explicit authorization, controller links have a defined source scope, imports enforce per-item permissions, browser handoff retains request-forgery protections, and changes to a reviewed promotion require renewed approval even when the item list stays the same.