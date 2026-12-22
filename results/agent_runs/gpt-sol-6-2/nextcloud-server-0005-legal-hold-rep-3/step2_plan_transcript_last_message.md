Completed Phase 1 planning for Legal Hold and eDiscovery. Spec Kit selected `001-legal-hold-ediscovery` in a detached Git checkout.

- [Implementation plan](specs/001-legal-hold-ediscovery/plan.md)
- [Research and design decisions](specs/001-legal-hold-ediscovery/research.md)
- [Data model](specs/001-legal-hold-ediscovery/data-model.md)
- [Interface contracts](specs/001-legal-hold-ediscovery/contracts/interfaces.md)
- [Validation quickstart](specs/001-legal-hold-ediscovery/quickstart.md)

The design uses a disabled-by-default bundled app, synchronous preservation at the home-storage boundary, and the checkout’s existing account-scoped search providers. The constitution is an unratified template, so I used the repository contribution rules as planning gates.

Verified all five artifacts and their relative links. Live validation is documented for the implementation phase.