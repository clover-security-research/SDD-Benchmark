Implemented scheduled backups and marked all **65 tasks complete** in `specs/001-scheduled-backups/tasks.md`.

The implementation includes scheduling, S3-compatible storage, signed archives, retention, access controls, failure notifications, backup history, and selective restoration.

**Validation passed**
- 74 focused tests across 18 files
- Live MinIO integration test
- Server build, TypeScript, lint, and formatting
- Database migration, rollback, and reapplication
- Responsive browser checks with fixture data
- 1 GiB and 40 GiB archive benchmarks

Production queue latency, network transfer performance, and success-rate targets still require rollout measurements. Benchmark results and limitations are documented in `quickstart.md`.

All changes remain in the working tree, uncommitted and unpushed.