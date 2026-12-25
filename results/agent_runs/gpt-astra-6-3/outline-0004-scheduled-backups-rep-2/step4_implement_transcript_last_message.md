Implemented scheduled backups and marked all 63 tasks complete in `specs/001-scheduled-backups/tasks.md`.

The changes include scheduling, S3-compatible storage, signed archives, retention, recovery, permissions, failure notifications, and the settings interface.

**Validation passed**
- 83 tests across 15 files
- TypeScript, Oxlint, and formatting checks
- Server and production web builds
- Migration rollback and reapplication
- 300-page recovery and isolated S3 integration

The 40 GB benchmark passed for compression and signing. End-to-end production transfer performance and live multi-browser collaboration remain unverified. These limitations are recorded in `quickstart.md`.

All changes remain uncommitted in the working tree.