Implemented Change Events behind the disabled-by-default `changeEvents` flag and completed **45 of 48 tasks**. The changes are in the working tree, uncommitted and unpushed.

The backend and frontend build. Targeted tests passed on SQLite, PostgreSQL, and MySQL. Playwright verified that a user could investigate the same deployment from a dashboard, Explore, and an alert rule. Live checks also verified Alertmanager silence creation, extension, and closure, plus annotation compatibility with the previous Grafana binary.

Three tasks remain open:

| Task | Outstanding requirement |
|---|---|
| T046 — Terraform | Grafana provider v5.3.0 rejected `grafana_change_source` during validation. The apply, import, and destroy lifecycle requires a compatible provider release. |
| T047 — Capacity and user trials | The final five-minute run accepted all 15,000 deliveries at 50/s and produced all 225,000 expected annotations. Acknowledgment p99 was **805 ms** against a **150 ms** limit. Peak sampled lag was **24.3 s** against a **5 s** limit. Participants were unavailable for the setup and incident trials. |
| T048 — Rollout and GA | The January–March 2027 rollout checkpoints and June 2027 adoption measurements require future deployment data. |

The [validation results](./specs/001-change-events/quickstart.md) record the measurements and compatibility checks. The [task list](./specs/001-change-events/tasks.md) tracks the open gates.