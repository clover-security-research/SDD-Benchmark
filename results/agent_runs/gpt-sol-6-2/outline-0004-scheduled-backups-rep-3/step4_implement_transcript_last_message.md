Implemented scheduled S3-compatible backups, signed archives, retry-safe uploads and retention, both restore modes, delegated management, and collection backup timestamps.

Both migrations and the server and client builds passed. TypeScript and lint checks passed, along with 85 tests covering live MinIO uploads, attachment recovery, original page URLs, and tamper rejection.

Marked 30 of 31 tasks complete. T031 remains open for representative workload benchmarking and post-GA adoption and support measurements. The local MinIO fixture completed both scheduled runs with a median of 0.88 seconds. [Tasks](specs/001-scheduled-backups/tasks.md) · [Validation results](specs/001-scheduled-backups/quickstart.md)

Changes are in the working tree.