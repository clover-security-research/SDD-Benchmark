Completed Spec Kit planning for `001-workload-identity-federation` in the detached checkout.

- [Implementation plan](specs/001-workload-identity-federation/plan.md)
- [Research decisions](specs/001-workload-identity-federation/research.md)
- [Data model](specs/001-workload-identity-federation/data-model.md)
- [Interface contracts](specs/001-workload-identity-federation/contracts/interfaces.md)
- [Validation quickstart](specs/001-workload-identity-federation/quickstart.md)

The plan proposes UID-bound ServiceAccount consent, a 30-second freshness deadline to support the 60-second revocation requirement, and transactional enforcement of namespace limits and destination audience assignments. These choices are recorded in the research and contracts. The quickstart scenarios are for the implementation phase and have yet to be run.