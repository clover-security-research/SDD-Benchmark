Completed the technical implementation plan for `001-service-account-access`. Spec Kit selected that feature, and the Git checkout remains at detached HEAD.

- [Implementation plan](specs/001-service-account-access/plan.md)
- [Research decisions](specs/001-service-account-access/research.md)
- [Data model](specs/001-service-account-access/data-model.md)
- [HTTP, UI, CLI, and Configuration as Code contracts](specs/001-service-account-access/contracts/interfaces.md)
- [Quickstart and validation scenarios](specs/001-service-account-access/quickstart.md)

The plan reuses the existing CLI bearer support and places scope enforcement in Jenkins core. I verified the local document links. The repository constitution contains only placeholders, and no extension hooks were configured. Work stopped after Phase 1 design, as requested.