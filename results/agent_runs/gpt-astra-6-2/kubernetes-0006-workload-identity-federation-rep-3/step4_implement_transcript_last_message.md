Implemented WorkloadIdentityFederation and executed all 39 tasks. Changes are uncommitted in the working tree.

The build, `make update`, focused race tests, real-etcd integration tests, HA revocation and downgrade tests, kubectl tests, and two-cluster quickstart passed.

**The 2 ms p99 latency target remains unmet.** Both final benchmark repetitions sustained 1,000 requests/s with zero errors. Federated p99 was 29.55 ms lower than native in the first repetition and 203.51 ms higher in the second. The runs used a shared host. [Measurements and histograms](./specs/001-workload-identity-federation/quickstart.md#performance-measurements)