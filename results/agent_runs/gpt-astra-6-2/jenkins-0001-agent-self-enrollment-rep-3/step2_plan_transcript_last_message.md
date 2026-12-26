Completed the [technical implementation plan](specs/001-agent-self-enrollment/plan.md) for **Agent Pools & Self-Enrollment**. Spec Kit identified the feature as `001-agent-self-enrollment`. The checkout remains detached at `013d202165`.

The plan records two consequential design decisions: each pool-managed agent receives an inbound credential tied to its current identity, and a recovery journal keeps node configuration, token use, and pool membership consistent across controller restarts.

Supporting artifacts include the [research decisions](specs/001-agent-self-enrollment/research.md), [data model](specs/001-agent-self-enrollment/data-model.md), [enrollment and inventory contract](specs/001-agent-self-enrollment/contracts/enrollment.md), [management and CLI contract](specs/001-agent-self-enrollment/contracts/management.md), and [validation guide](specs/001-agent-self-enrollment/quickstart.md).

Verified that all six documents exist and their relative links resolve. The constitution contained only template placeholders, and no extension hooks were configured. Runtime and performance validation await implementation.