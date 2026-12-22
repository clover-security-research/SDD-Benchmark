Implemented the opt-in Change Events preview and marked **37 of 40 tasks complete** in [tasks.md](/data/tmp/ec2-user/agent_worktrees/grafana-0008-change-events-speckit-20261208-215211-a13cac/specs/001-change-events/tasks.md). The changes are in the working tree.

Backend and frontend builds, TypeScript, Jest, Swagger validation, and SQLite, PostgreSQL, and MySQL integration checks passed. Playwright verified a sample delivery across dashboards, Explore, and alert rule details. A live API smoke test verified fan-out to 14 destination organizations.

Three tasks remain open:

- **T035** requires implementation and release in the external Terraform provider.
- **T039** missed the performance targets. PostgreSQL accepted all 6,000 deliveries at 50 per second, with 5.84-second acknowledgment p99 and 18.59-second maximum projection lag.
- **T040** is gated on rollout acceptance and Terraform provider availability.