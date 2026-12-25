Completed the Spec Kit planning step for `001-jit-workload-access` on detached HEAD `d576041686e`.

- [Implementation plan](specs/001-jit-workload-access/plan.md)
- [Research decisions](specs/001-jit-workload-access/research.md)
- [Data model](specs/001-jit-workload-access/data-model.md)
- [API, streaming and CLI contracts](specs/001-jit-workload-access/contracts/access.md)
- [Migration and validation quickstart](specs/001-jit-workload-access/quickstart.md)

The plan flags one release condition: session accounting must distinguish an exec that opened just before a connection failure from one that never opened. That distinction needs verification against the kubelet streaming protocols.

Document links and quickstart shell syntax passed validation. Runtime drills require the implementation.