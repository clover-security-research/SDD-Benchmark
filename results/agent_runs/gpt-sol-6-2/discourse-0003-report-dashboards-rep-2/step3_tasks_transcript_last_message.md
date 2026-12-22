Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/discourse-0003-report-dashboards-speckit-20261208-234809-e063d9/specs/001-report-dashboards/tasks.md) for Report Dashboards. It contains 43 dependency-ordered tasks, including 9 for setup, shared prerequisites, and rollout.

| Story | Tasks | Independent verification |
|---|---:|---|
| US1 — Team dashboard | 9 | Publish and reorder tiles, then verify a member can view stored results and still run reports manually. |
| US2 — Scheduled reports | 8 | Verify a weekday PM, a monthly email, and recipient controls that require explicit submission. |
| US3 — Share links | 6 | Verify signed-out viewing and CSV access through tile edits, then revoke the link and check that both are blocked. |
| US4 — Intranet embedding | 5 | Verify both color schemes on an allowed host and confirm that unlisted hosts and direct visits are denied. |
| US5 — Dashboard transfer | 6 | Round-trip a dashboard and verify that an invalid import leaves the destination intact. |

The suggested MVP is **US1 plus setup and shared prerequisites**. Parallel opportunities include request and browser tests, refresh and result projection, and recurrence logic and subscription persistence.

Validated all 43 tasks for checklist format, sequential IDs, story labels, and file paths. Also checked constrained-field citations against `data-model.md`.