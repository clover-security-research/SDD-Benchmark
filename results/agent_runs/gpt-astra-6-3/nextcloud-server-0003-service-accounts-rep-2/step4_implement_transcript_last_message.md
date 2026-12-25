Implemented the service-account feature in the working tree, including administration, credential management, device pairing, automatic credential delivery, scanning, and metrics.

**49 of 62 tasks are complete.** The remaining tasks are documented in [tasks.md](specs/001-service-accounts/tasks.md), including incomplete test coverage, concurrency safeguards, and independent human validation.

Validation passed for the production build, autoloaders, 505 PHP tests, 915 Vue tests, and 13 focused PostgreSQL tests. Live checks also covered 50 concurrent pairings, 140 credential replacements, and 100 scan uploads.

Full results and limitations are recorded in [quickstart.md](specs/001-service-accounts/quickstart.md).

No changes were committed or pushed.