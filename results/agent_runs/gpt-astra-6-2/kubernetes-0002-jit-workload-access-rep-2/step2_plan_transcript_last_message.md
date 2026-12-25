Created the [implementation plan](./specs/001-jit-workload-access/plan.md) for `001-jit-workload-access` in the detached checkout, along with four design artifacts:

- [Research decisions](./specs/001-jit-workload-access/research.md)
- [Data model and state transitions](./specs/001-jit-workload-access/data-model.md)
- [API, streaming and CLI contracts](./specs/001-jit-workload-access/contracts/access.md)
- [Quickstart and validation scenarios](./specs/001-jit-workload-access/quickstart.md)

The plan places final session admission and recording in the API server so concurrent connections share one grant budget across replicas. Other design choices and their rationale are recorded in the research document.

Verified artifact links and checked for unresolved clarifications. The quickstart scenarios target the future implementation and have not been run.