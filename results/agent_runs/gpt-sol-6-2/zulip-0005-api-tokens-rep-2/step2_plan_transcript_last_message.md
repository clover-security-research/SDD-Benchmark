Completed the Spec Kit plan for **API Tokens & Connected Apps**. Spec Kit resolved the feature branch as `001-api-tokens-connected-apps`. The Git checkout is detached.

- [Implementation plan](specs/001-api-tokens-connected-apps/plan.md)
- [Research and design decisions](specs/001-api-tokens-connected-apps/research.md)
- [Data model](specs/001-api-tokens-connected-apps/data-model.md)
- Contracts for the [HTTP API](specs/001-api-tokens-connected-apps/contracts/api.md), [rotation delivery](specs/001-api-tokens-connected-apps/contracts/rotation.md), and [web UI](specs/001-api-tokens-connected-apps/contracts/ui.md)
- [Validation quickstart](specs/001-api-tokens-connected-apps/quickstart.md)

The constitution is an unfilled template, so I used `AGENTS.md` and Zulip’s API and migration guidance for the planning checks. The research records decisions on claim-time credential issuance, expansion approval by the existing token user, and rotation retry timing.

Verified links, formatting, and clarification markers across all seven artifacts. Feature tests are deferred to implementation.