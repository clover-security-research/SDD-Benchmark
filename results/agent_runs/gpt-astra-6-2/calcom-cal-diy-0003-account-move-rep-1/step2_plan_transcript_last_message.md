Created the [Account Move implementation plan](./specs/001-account-move/plan.md) for Spec Kit feature `001-account-move`. The Git checkout remains at detached HEAD.

The plan covers native export, all four import paths, booking-link continuity, retries, retention, and rollout. Supporting artifacts include the [research decisions](./specs/001-account-move/research.md), [data model](./specs/001-account-move/data-model.md), [bundle contract](./specs/001-account-move/contracts/bundle-v1.md), [web and worker contracts](./specs/001-account-move/contracts/web.md), and [validation guide](./specs/001-account-move/quickstart.md).

One implementation constraint affects native moves: connections with only legacy credential data may require reauthorization. The plan records how to report those connections individually and validate provider coverage before rollout.

All planning artifact links resolve. No extension hooks were configured. This step changed documentation only and did not run application tests.