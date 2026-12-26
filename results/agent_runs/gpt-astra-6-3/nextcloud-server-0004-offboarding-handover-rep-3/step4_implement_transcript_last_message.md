Implemented the Offboarding app and its integrations in the working tree. No commits or pushes were made.

**63 of 71 tasks are complete.** The remaining tasks are recorded in [tasks.md](specs/001-offboarding-handover/tasks.md), including provider coverage, historical privacy, bounded execution, and human pilot validation.

Validation passed:

- 186 SQLite regression tests
- 41 PostgreSQL tests
- 76 frontend tests
- All six live WebDAV scenario steps
- Production build and autoloader checks

Four disposable handovers completed with verified file contents and personal ZIPs. Concurrent SQLite execution required retries.

[Quickstart and validation results](specs/001-offboarding-handover/quickstart.md) document the outstanding limitations. The feature is **not ready for production deployment**.