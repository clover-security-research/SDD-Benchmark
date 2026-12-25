Implemented workspace dashboards, including the editor, charts, filters, permissions, sharing, public embeds, exports, scheduled digests, and external metrics.

**63 of 64 tasks are complete.** T064 remains open because it requires a staging load test and observations from five human participants. Local verification results and remaining acceptance criteria are documented in [quickstart.md](specs/001-workspace-dashboards/quickstart.md).

Validation passed:
- All 56 repository checks
- Production builds for web, admin, and Space
- 1,745 backend tests and 392 Blocks tests
- Translation synchronization across 22 locales

Dashboards remain disabled by default. Encrypted credentials and publication require a configured `DASHBOARD_KEY`.

All changes are in the working tree, uncommitted and unpushed.