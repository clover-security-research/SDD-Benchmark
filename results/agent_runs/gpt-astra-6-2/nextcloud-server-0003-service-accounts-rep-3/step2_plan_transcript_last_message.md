Completed the [Service Accounts implementation plan](specs/001-service-accounts/plan.md) for `001-service-accounts`. The checkout remains on detached HEAD.

The plan identifies one prerequisite for read-only credentials: the current Files scope validator rejects read access without write access. The design calls for enforcing read-only permissions at the storage layer before enabling that scope combination.

Generated the [research decisions](specs/001-service-accounts/research.md), [data model](specs/001-service-accounts/data-model.md), [interface contracts](specs/001-service-accounts/contracts/interfaces.md), and [live validation guide](specs/001-service-accounts/quickstart.md). Verified the document links. The workflow ended after Phase 1, with no extension hooks configured.