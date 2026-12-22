Completed the Spec Kit planning step for `001-workload-identity-federation` in a detached checkout.

- [Implementation plan](specs/001-workload-identity-federation/plan.md)
- [Research and design decisions](specs/001-workload-identity-federation/research.md)
- [Data model](specs/001-workload-identity-federation/data-model.md)
- [Interface contract](specs/001-workload-identity-federation/contracts/interfaces.md)
- [Validation quickstart](specs/001-workload-identity-federation/quickstart.md)

The plan proposes UID-bound target approval, an atomic namespace cap in etcd, and a 30-second freshness lease to meet the 60-second revocation requirement. The validation scenarios are for the implementation phase and have not been run.