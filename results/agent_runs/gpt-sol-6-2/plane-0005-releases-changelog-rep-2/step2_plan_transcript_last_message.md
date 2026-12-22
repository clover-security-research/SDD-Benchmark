Created the technical plan for **Releases & Public Changelog** and completed the Spec Kit planning step. Spec Kit resolved `001-releases-public-changelog` as the feature branch. The checkout remains at detached HEAD `18bdefae3`.

- [Implementation plan](specs/001-releases-public-changelog/plan.md)
- [Research and design decisions](specs/001-releases-public-changelog/research.md)
- [Data model and lifecycle](specs/001-releases-public-changelog/data-model.md)
- [Interface contracts](specs/001-releases-public-changelog/contracts/interfaces.md)
- [Validation quickstart](specs/001-releases-public-changelog/quickstart.md)

The plan records a delivery dependency for duplicate-free announcements. The email transport must support idempotent submission or reconciliation when acceptance is uncertain. Runtime validation is documented for the implementation step.