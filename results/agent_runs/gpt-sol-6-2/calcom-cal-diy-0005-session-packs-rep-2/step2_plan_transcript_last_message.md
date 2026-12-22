Completed the Spec Kit planning step for Session Packs. Spec Kit reports `001-sell-session-packs` as the feature branch identifier. The Git checkout is detached at `ae027bb70e`.

- [Implementation plan](specs/001-sell-session-packs/plan.md)
- [Research and decisions](specs/001-sell-session-packs/research.md)
- [Data model](specs/001-sell-session-packs/data-model.md)
- [Interface contracts](specs/001-sell-session-packs/contracts/interfaces.md)
- [Quickstart validation guide](specs/001-sell-session-packs/quickstart.md)

The plan uses Stripe Connect for the first implementation slice and requires qualification of the remaining installed payment adapters before checkout acceptance is complete. It also specifies atomic booking capacity and recipient-scoped access for buyers and members. Implementation and runtime validation remain for later steps.