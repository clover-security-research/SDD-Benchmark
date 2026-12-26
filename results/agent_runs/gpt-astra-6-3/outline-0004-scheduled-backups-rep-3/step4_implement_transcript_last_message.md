Implemented scheduled backups in the working tree, including scheduling, storage validation, signed archives, retention, restore workflows, permissions, notifications, and settings UI.

**Verification passed**
- 72 tests across 15 test files
- Production build and TypeScript checks
- Formatting and whitespace checks
- Oxlint with warnings and no errors

**65 of 70 tasks are complete.** The remaining five have partial verification coverage. Live-editor and mobile testing, additional failure scenarios, large-scale benchmarks, and deployment rehearsal remain outstanding. I documented these gaps in `specs/001-scheduled-backups/tasks.md`.

All changes remain uncommitted.