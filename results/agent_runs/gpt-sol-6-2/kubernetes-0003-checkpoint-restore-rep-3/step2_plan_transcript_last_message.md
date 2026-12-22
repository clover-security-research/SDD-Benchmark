Completed Phase 0 research and Phase 1 design for `001-container-checkpoint-restore`. The checkout is detached at `d576041686e`.

- [Implementation plan](specs/001-container-checkpoint-restore/plan.md)
- [Research and design decisions](specs/001-container-checkpoint-restore/research.md)
- [Data model](specs/001-container-checkpoint-restore/data-model.md)
- [API, CLI, and runtime contracts](specs/001-container-checkpoint-restore/contracts/checkpoint.md)
- [Validation quickstart](specs/001-container-checkpoint-restore/quickstart.md)

The plan selects a capability-negotiated CRI restore extension, source-scoped restore grants, durable archive cleanup coordination, and Linux graceful shutdown as the initial Job migration notice path. Verified that all five artifacts exist and their relative links resolve. The quickstart scenarios require implementation and a qualified checkpoint-capable cluster.