Completed the Spec Kit planning step for Agent Pools & Self-Enrollment. Spec Kit identified the feature as `001-agent-pool-enrollment`. The checkout is on detached HEAD.

- [Implementation plan](specs/001-agent-pool-enrollment/plan.md)
- [Research decisions](specs/001-agent-pool-enrollment/research.md)
- [Data model](specs/001-agent-pool-enrollment/data-model.md)
- [Interface contract](specs/001-agent-pool-enrollment/contracts/interfaces.md)
- [Validation quickstart](specs/001-agent-pool-enrollment/quickstart.md)

The plan uses Jenkins’ existing core and inbound agent infrastructure. It records the design choices for machine identity across rebuilds, source-authorized pool moves, and recoverable commits across node state, token usage, and Activity.

Phase 1 design is complete. The quickstart scenarios are for validation after implementation.