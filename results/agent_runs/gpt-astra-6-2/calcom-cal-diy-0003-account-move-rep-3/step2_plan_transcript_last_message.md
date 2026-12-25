Completed the [Account Move implementation plan](specs/001-account-move/plan.md) for Spec Kit feature `001-account-move`. The Git checkout remains at detached HEAD.

The plan records two design decisions that affect movers: transferring protected app connections uses a recovery code delivered separately from the archive, and skipping repeat email verification requires a signed claim from a source the destination trusts.

Supporting artifacts include the [research decisions](specs/001-account-move/research.md), [data model](specs/001-account-move/data-model.md), [archive contract](specs/001-account-move/contracts/archive-v1.md), [web and transfer contract](specs/001-account-move/contracts/web.md), and [validation quickstart](specs/001-account-move/quickstart.md).

Verified the document links and stopped after Phase 1. The quickstart scenarios are acceptance checks for the future implementation.