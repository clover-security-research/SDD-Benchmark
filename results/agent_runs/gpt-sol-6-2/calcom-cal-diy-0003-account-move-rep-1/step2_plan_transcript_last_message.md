Completed the Account Move planning step for Spec Kit feature `001-account-move` in a detached Git checkout.

- [Implementation plan](specs/001-account-move/plan.md)
- [Research and decisions](specs/001-account-move/research.md)
- [Data model](specs/001-account-move/data-model.md)
- [Archive and web contracts](specs/001-account-move/contracts/account-move.md)
- [Validation quickstart](specs/001-account-move/quickstart.md)

The plan reuses Cal.diy’s Tasker, proposes encrypted PostgreSQL storage for move bundles, and uses a separate owner-only code to protect portable app credentials. It records the implementation approvals required for schema, dependency, and cross-package changes.

Verified all five artifacts and their relative document links. Application code and feature validation are outside this planning step.