Completed the Spec Kit planning step for **Agent Pools & Self-Enrollment**. The feature identifier is `001-agent-self-enrollment`, and the checkout remains at detached HEAD.

| Artifact | Contents |
|---|---|
| [Implementation plan](specs/001-agent-self-enrollment/plan.md) | Jenkins core integration points, implementation sequence and validation targets |
| [Research decisions](specs/001-agent-self-enrollment/research.md) | Design choices and alternatives for machine identity, scheduling, persistence and inventory hooks |
| [Data model](specs/001-agent-self-enrollment/data-model.md) | Pool membership, token lifecycle, concurrent admission and restart recovery |
| [Interface contracts](specs/001-agent-self-enrollment/contracts/interfaces.md) | Enrollment API, inventory protocol, UI, CLI and authorization |
| [Quickstart](specs/001-agent-self-enrollment/quickstart.md) | End-to-end validation scenarios and performance acceptance criteria |

The plan records two consequential design choices: a returning machine must prove continuity independently of its pool token, and node registration, token usage and audit history share a durable commit boundary.

I verified the document links. The repository has no registered planning hooks. Runtime and performance validation remain for the implementation phase.