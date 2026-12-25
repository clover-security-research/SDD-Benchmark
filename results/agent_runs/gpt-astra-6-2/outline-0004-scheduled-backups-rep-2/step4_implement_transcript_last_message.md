Implemented scheduled backups and marked all 48 tasks complete. The working tree contains customer-owned S3-compatible destinations, scheduling and retention, failure alerts, delegated management, and both in-place and fresh-collection restore. Changes are uncommitted.

Client and server builds and TypeScript checks passed. Lint completed with warnings and zero errors. The focused suites passed 59 tests, and the opt-in 40 GB scale test passed separately.

A 300-page restore completed in 2.73 seconds. All 300 original URLs resolved to their expected documents, and the newer page survived. The 40 GB archive writer used 27 MiB of additional peak memory. Mixed-version rollout and rollback checks also passed.

[Validation record](specs/001-scheduled-backups/quickstart.md) · [Completed tasks](specs/001-scheduled-backups/tasks.md)