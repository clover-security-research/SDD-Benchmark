Created the [Git Sync feature specification](specs/001-git-sync/spec.md) in `specs/001-git-sync/`. It covers six user journeys, 21 functional requirements, and seven measurable outcomes.

The specification records decisions on all five PRD open questions. Closure without merge leaves the item unchanged by default. Draft PRs are hidden by default but can be shown. Branch naming is fixed in v1. Referenced commit history is preserved, while unreferenced commits can expire 90 days after the last repository link is removed. Summaries collapse when they exceed ten items.

All 16 [specification quality checks](specs/001-git-sync/checklists/requirements.md) passed. No clarification markers remain. The specification is ready for `$speckit-plan`.