Implemented the access-request feature in the working tree, including request submission, approvals, withdrawal, expiry, external mailbox verification, automatic rules, notifications, and administration settings.

**Verification results**
- Production build passed.
- All 178 Vue tests passed.
- All 28 focused PHP tests passed on SQLite and PostgreSQL.
- Two broader-suite failures were reproduced on the unchanged baseline.
- Regenerated autoloaders remained consistent across repeated runs.

**46 of 62 tasks are marked complete.** The remaining tasks include additional concurrency and authorization coverage, partner VPN verification, mobile and accessibility testing, human acceptance trials, and first-month telemetry.

I recorded the implementation decisions and outstanding validation in [quickstart.md](specs/001-access-requests/quickstart.md) and updated [tasks.md](specs/001-access-requests/tasks.md).

All changes remain uncommitted. Nothing was pushed.