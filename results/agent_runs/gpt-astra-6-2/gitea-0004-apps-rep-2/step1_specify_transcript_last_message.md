Created the [Gitea Apps feature specification](./specs/001-gitea-apps/spec.md) in `specs/001-gitea-apps/`. It covers six user journeys and 22 functional requirements. All 16 items in the [quality checklist](./specs/001-gitea-apps/checklists/requirements.md) passed. No clarification markers remain.

The specification records three consequential decisions. Suspension cuts off the next protected operation, even for an existing token. An app acting for a user can exercise only permissions both the user and the installation hold. Expanded permissions or event subscriptions require each installation owner’s approval.

The specification is ready for `$speckit-plan`. Only the specification step was run.