Implemented Gitea Service Desk and completed all 41 tasks in [tasks.md](specs/001-service-desk/tasks.md). The changes are in the working tree, uncommitted and unpushed.

`make build`, Go and template lint, Swagger validation, focused integration tests, and four Chromium tests passed. Migration checks passed on SQLite, PostgreSQL, MySQL and SQL Server. Live checks covered email threading and replay, cross-desk portal access, attachment privacy, engineering handoff, and notification and webhook visibility.

The external documentation changes are included as a [patch](specs/001-service-desk/documentation.patch). The [quickstart](specs/001-service-desk/quickstart.md) records the post-release adoption follow-up.