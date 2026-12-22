Completed Phase 0 research and Phase 1 design for `001-keyless-service-accounts`. The checkout is detached at `013d202165`.

- [Implementation plan](specs/001-keyless-service-accounts/plan.md)
- [Research and design decisions](specs/001-keyless-service-accounts/research.md)
- [Data model](specs/001-keyless-service-accounts/data-model.md)
- [Token exchange contract](specs/001-keyless-service-accounts/contracts/exchange.md) and [management contract](specs/001-keyless-service-accounts/contracts/management.md)
- [Validation guide](specs/001-keyless-service-accounts/quickstart.md)

The plan uses Jenkins core for authentication and authorization, Nimbus for OIDC verification, and an optional companion integration for CloudBees Folder and Configuration as Code. The constitution is an unfilled template, so the plan records no project-specific constitution gates. I checked the artifact links and formatting. The validation scenarios are for the implementation phase.