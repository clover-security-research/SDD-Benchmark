Completed the Spec Kit technical plan for `001-service-accounts-keyless`. The Git checkout is detached at `013d202165`.

- [Implementation plan](specs/001-service-accounts-keyless/plan.md)
- [Research and design decisions](specs/001-service-accounts-keyless/research.md)
- [Data model](specs/001-service-accounts-keyless/data-model.md)
- [Service account interface contract](specs/001-service-accounts-keyless/contracts/service-accounts.md)
- [Validation quickstart](specs/001-service-accounts-keyless/quickstart.md)

The plan reuses Jenkins’ HTTP and WebSocket CLI transports and records the restart behavior for exchanged credentials. Previously issued credentials remain valid until expiration or revocation. The first successful exchange after restart issues a new reuse candidate because its reusable secret lives only in memory.

Verified the artifact links and whitespace. The quickstart scenarios are for validation after implementation.