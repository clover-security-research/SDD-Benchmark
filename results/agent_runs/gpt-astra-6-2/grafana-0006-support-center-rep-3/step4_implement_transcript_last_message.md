Implemented Support Center in the working tree. **35 of 37 tasks are complete**, including scoped bundles, connectivity diagnostics, archive inspection, revocable sharing, and signed diagnostic recipes.

Backend and frontend builds, TypeScript checks, and focused tests passed. Verification covered SQLite, PostgreSQL, MySQL, legacy rollback, and signed-out downloads larger than 25 MiB. The four-hour soak produced exactly one bundle and one share, and a second replica served the download.

Two release tasks remain open in [tasks.md](specs/001-support-center/tasks.md). **T028** requires the authentic Grafana Labs Support public key. **T037** schedules Cloud preview for February 23, 2027, and GA for April 20, 2027. The nightly flag remains off by default.

All changes are uncommitted and unpushed.