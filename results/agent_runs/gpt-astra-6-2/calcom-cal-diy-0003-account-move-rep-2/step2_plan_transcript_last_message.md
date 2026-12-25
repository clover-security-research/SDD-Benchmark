Completed the [Account Move implementation plan](specs/001-account-move/plan.md) for Spec Kit feature `001-account-move`. The Git checkout is at detached HEAD.

The plan covers all four import entry points, preserves same-domain booking links, and defines how interrupted imports resume without duplicating records. It uses the existing Tasker queue, a private shared volume for staged files, and a separate owner-held transfer code for protected app connections.

Generated and checked the links across all five planning artifacts:

- [Implementation plan](specs/001-account-move/plan.md)
- [Research decisions and alternatives](specs/001-account-move/research.md)
- [Data model and retry rules](specs/001-account-move/data-model.md)
- [Archive and interface contracts](specs/001-account-move/contracts/account-move.md)
- [Validation quickstart](specs/001-account-move/quickstart.md)

Only planning documents changed. The quickstart scenarios are for the implementation phase.