Completed the [technical implementation plan](./specs/001-history-import/plan.md) for `001-history-import` in the detached checkout.

The plan proposes a dedicated writer for merging history into a live organization. It preserves existing message IDs and permalinks, binds owner approval to the reviewed archive and scope, and uses durable checkpoints to prevent duplicate writes after interruption.

Supporting artifacts include the [research decisions](./specs/001-history-import/research.md), [data model](./specs/001-history-import/data-model.md), [API and settings contract](./specs/001-history-import/contracts/history-import.md), and [validation quickstart](./specs/001-history-import/quickstart.md).

I verified that all five artifacts exist and their local Markdown links resolve. Work stopped after Phase 1. The quickstart describes acceptance tests for the implementation phase.