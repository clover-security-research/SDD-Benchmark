Completed the [technical implementation plan](./specs/001-moderation-appeals/plan.md) for `001-moderation-appeals`. Spec Kit resolved that feature identifier while the Git checkout remained at detached HEAD.

The plan includes [research decisions](./specs/001-moderation-appeals/research.md), a [data model](./specs/001-moderation-appeals/data-model.md), [interface and remedy contracts](./specs/001-moderation-appeals/contracts/appeals.md), and a [validation quickstart](./specs/001-moderation-appeals/quickstart.md).

Two design choices affect rollout. Filing deadlines stay fixed once issued, so later setting changes cannot invalidate an emailed deadline. Historical decisions remain open to filing when eligible, but staff must establish the original actor before a reviewer can claim the case.

I verified the artifact links. The repository constitution contains only template text, so the plan records its checks against the repository guide. No extension hooks were configured. Work stopped after Phase 1 design, before task generation or implementation.