Completed the Spec Kit plan for **Private Plugin Hub** through Phase 1. Spec Kit resolved the feature as `001-private-plugin-hub` from the detached checkout at `688b14290a6`.

- [Implementation plan](specs/001-private-plugin-hub/plan.md)
- [Research and design decisions](specs/001-private-plugin-hub/research.md)
- [Data model](specs/001-private-plugin-hub/data-model.md)
- [API and UI contracts](specs/001-private-plugin-hub/contracts/hub.md)
- [Validation quickstart](specs/001-private-plugin-hub/quickstart.md)

The plan uses Grafana’s existing plugin runtime, with staged activation to preserve working installations on failure and a durable queue to enforce fleet concurrency limits. Enterprise and Cloud eligibility depend on product-provided adapters that deny Hub access when unavailable.

Verified the artifact links. Runtime validation is documented for the implementation phase.