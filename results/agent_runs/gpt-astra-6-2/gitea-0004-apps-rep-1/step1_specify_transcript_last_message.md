Created the [Gitea Apps specification](./specs/001-gitea-apps/spec.md) in `specs/001-gitea-apps/`. All 16 items in the [requirements checklist](./specs/001-gitea-apps/checklists/requirements.md) passed. No clarification markers remain.

The specification records all four open product decisions and resolves three consequential access questions. Suspension blocks the next request even with an unexpired token. Delegated actions require both the user and the installation to have permission. Expanded permissions and event subscriptions require installation-owner approval.

The specification is ready for `$speckit-plan`. Only the specification step was run.