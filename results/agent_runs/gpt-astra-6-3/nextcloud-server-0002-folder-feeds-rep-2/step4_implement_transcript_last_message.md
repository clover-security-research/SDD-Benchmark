Implemented folder feeds and link imports in the working tree, including scheduling, signed triggers, transfer limits, permissions, administration, and notifications. No commits or pushes were made.

**Verification passed**
- SQLite and PostgreSQL — 223 tests and 837 assertions each
- Vitest — 359 tests
- Production build, autoloader check, and `git diff --check`
- Live Nextcloud and Chromium smoke tests

**59 of 63 tasks are complete.** Four remain partially verified, covering publication edge cases, group permissions, Docker-dependent browser testing, and independent usability and release measurements.

I recorded the outstanding checks and implementation limitations in the [task tracker](specs/001-add-folder-feeds/tasks.md) and [quickstart](specs/001-add-folder-feeds/quickstart.md). The feature is not fully release-validated.