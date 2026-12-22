Completed Phase 1 of the Spec Kit plan for Job Bundles and Controller-to-Controller Promotion. Spec Kit reported `001-job-bundle-promotion` as the feature branch. The checkout is detached.

- [Implementation plan](specs/001-job-bundle-promotion/plan.md)
- [Research decisions](specs/001-job-bundle-promotion/research.md)
- [Data model](specs/001-job-bundle-promotion/data-model.md)
- [Interface contracts](specs/001-job-bundle-promotion/contracts/interfaces.md)
- [Validation quickstart](specs/001-job-bundle-promotion/quickstart.md)

The design proposes a seven-day bundle age limit, ten-minute single-use handoffs, and one reviewer authorized on every applicable protected folder. It uses a durable journal to restore item state after an interrupted or failed apply.

Verified all five artifacts and their relative links. Task generation and implementation remain separate steps.