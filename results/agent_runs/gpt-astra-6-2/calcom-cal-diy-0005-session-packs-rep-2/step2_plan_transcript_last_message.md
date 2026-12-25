Created the [Session Packs implementation plan](./specs/001-session-packs/plan.md) for Spec Kit feature `001-session-packs`. The checkout is on detached HEAD.

The plan gives pack purchases a separate payment record because the existing payment interface requires a booking ID. It places session claims in the transaction that accepts each booking or seat, so delayed bookkeeping cannot make the last session available twice.

The supporting artifacts are [research decisions](./specs/001-session-packs/research.md), the [data model](./specs/001-session-packs/data-model.md), [interface contracts](./specs/001-session-packs/contracts/session-packs.md), and the [validation quickstart](./specs/001-session-packs/quickstart.md).

Verified all artifact links and completed the Phase 1 design checks. No extension hooks were configured. Runtime validation is documented for the implementation phase.