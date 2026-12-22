Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0010-time-tracking-speckit-20261208-150311-554c36/specs/001-add-time-tracking/tasks.md) with **61 tasks**. Verified sequential IDs, checkboxes, story labels, file paths, and data-model citations. Only the task-generation step was performed.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Worklogs and timer | 11 | Log time on a closed item as a guest, replace a timer across sessions without duplicate entries, and verify finance-only value. |
| US2 · Weekly timesheet | 7 | Reload retained rows, edit a cell while preserving manual time, and retry a CSV import without duplicating hours. |
| US3 · Approval | 7 | Verify routing and notifications, reject stale bulk items individually, and block reopening after an export is sent. |
| US4 · Reports and exports | 10 | Compare shared reports under different permissions and reconcile approved-only exports against dated rates and currencies. |
| US5 · Calendar suggestions | 11 | Convert a recurring occurrence once across retries, verify sanitized sync failures, and disconnect while preserving the worklog. |
| Setup, foundation, and cross-cutting validation | 15 | |

Each story identifies tests that can be written in parallel. US4 and US5 can also develop their domain modules concurrently after US3.

**Suggested MVP:** Setup, foundation, and US1. The foundation includes shared pricing and export-lock rules so US1 can verify finance visibility and US3 can verify reopening with seeded data.