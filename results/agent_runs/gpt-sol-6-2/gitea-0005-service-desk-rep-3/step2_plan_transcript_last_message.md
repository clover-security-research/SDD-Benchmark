Completed Phase 0 research and Phase 1 design for Gitea Service Desk. Spec Kit resolved the feature identifier to `001-service-desk`. The checkout is detached at `23836eb610`.

- [Implementation plan](specs/001-service-desk/plan.md)
- [Research and design decisions](specs/001-service-desk/research.md)
- [Data model](specs/001-service-desk/data-model.md)
- [Interface contracts](specs/001-service-desk/contracts/interfaces.md)
- [Validation quickstart](specs/001-service-desk/quickstart.md)

The plan reuses Gitea’s issue model with request-level access controls, requires verified sender identity for email commands, and requires explicit approval for email-initiated escalations. I verified all five artifacts and their local links. Feature tests await implementation.