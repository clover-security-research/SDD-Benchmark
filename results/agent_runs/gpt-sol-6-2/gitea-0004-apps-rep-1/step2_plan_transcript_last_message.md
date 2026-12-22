Completed the Gitea Apps technical plan through Spec Kit Phase 1. Spec Kit identified the feature as `001-gitea-apps`. The checkout remains detached at `23836eb610`.

- [Implementation plan](specs/001-gitea-apps/plan.md)
- [Research and design decisions](specs/001-gitea-apps/research.md)
- [Data model](specs/001-gitea-apps/data-model.md)
- [API, browser and webhook contracts](specs/001-gitea-apps/contracts/apps.md)
- [Validation quickstart](specs/001-gitea-apps/quickstart.md)

The plan uses permission snapshots for installation tokens, live access checks for delegated requests, and delivery-time checks for queued webhooks. The repository constitution is still a template, so I evaluated the design against the repository guides and supplied `AGENTS.md` instructions.

Production code and `tasks.md` were left for their separate Spec Kit steps.