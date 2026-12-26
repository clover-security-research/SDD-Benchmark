Implemented the Legal Hold and eDiscovery app in the working tree, including case management, preservation, notifications, search, evidence review, exports, delivery, and audit integration.

**54 of 61 tasks are complete.** Seven validation tasks remain open in [tasks.md](specs/001-legal-hold-ediscovery/tasks.md), covering additional concurrency and integration scenarios, external retention compatibility, and independent human validation.

Verification passed for the production build, frontend lint, eight Vue tests, 25 PHP tests on both SQLite and PostgreSQL, trash and versions tests, and the autoloader check. Live WebDAV testing also verified preservation and archive integrity.

The app requires `admin_audit` with INFO-level audit logging enabled. It should remain disabled by default until the outstanding release checks pass.

All changes remain uncommitted and unpushed.