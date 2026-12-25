Completed the [technical implementation plan](specs/001-agent-self-enrollment/plan.md) for `001-agent-self-enrollment` in the detached checkout.

The plan uses ordinary Jenkins inbound WebSocket agents and requires a separate host credential, retained across rebuilds, to reclaim an existing node identity. It also defines how membership, token use and audit records recover together after a controller restart.

Generated the [research decisions](specs/001-agent-self-enrollment/research.md), [data model](specs/001-agent-self-enrollment/data-model.md), [enrollment and inventory contract](specs/001-agent-self-enrollment/contracts/enrollment.md), [management and CLI contract](specs/001-agent-self-enrollment/contracts/management.md), and [validation quickstart](specs/001-agent-self-enrollment/quickstart.md).

Verified that all six artifacts exist and their document links resolve. Runtime and performance validation remain for the implementation step.