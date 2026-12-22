Completed the Support Center technical plan through Spec Kit Phase 1. Spec Kit identifies the feature as `001-support-center`. The checkout is detached at `688b14290a6`.

- [Implementation plan](specs/001-support-center/plan.md)
- [Research and design decisions](specs/001-support-center/research.md)
- [Data model](specs/001-support-center/data-model.md)
- [HTTP and UI contract](specs/001-support-center/contracts/http-and-ui.md) and [signed recipe contract](specs/001-support-center/contracts/recipe.md)
- [Validation quickstart](specs/001-support-center/quickstart.md)

The plan uses Grafana’s existing SQL database for cross-replica coordination, preserves authorized legacy downloads, and defines one-time pickup for recipe-generated share links. It uses `AGENTS.md` as the design gate because the constitution is still a template. Implementation will need the authentic Grafana Labs Support publisher key.

Verified the artifact links and checked for unresolved planning placeholders. This step produced planning artifacts only.