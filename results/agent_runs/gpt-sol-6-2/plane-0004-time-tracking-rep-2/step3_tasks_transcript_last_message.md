Generated and validated [Time Tracking tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0010-time-tracking-speckit-20261208-150350-2553be/specs/001-time-tracking/tasks.md). It contains **63 tasks**, including 50 across six user stories and 13 for setup, foundations, and cross-cutting verification. Every task passed the checklist format checks for sequential IDs, story labels, and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Worklogs | 9 | Log 90 minutes as a guest, hand off a timer across browsers, and verify the disabled-project API error. |
| US2 · Weekly timesheet | 8 | Reload an empty row, edit grid time while preserving manual time, and reject an invalid CSV atomically. |
| US3 · Approvals | 9 | Verify approver routing, reject a stale review in a bulk approval, and block changes to approved time. |
| US4 · Calendar | 8 | Convert an eligible event once across retries, recover from sync failures, and retain logged time after disconnect. |
| US5 · Reports | 8 | Verify current viewer permissions, date-effective pricing, and separate currency totals. |
| US6 · Exports | 8 | Reconcile billing and payout files, reject stale dispatch, and verify that a sent export blocks reopening. |

The plan identifies parallel work in every story, starting with contract and unit coverage. The suggested MVP is setup, foundations, and US1, with the US5 rate schema and pricing brought forward to verify finance-only entry values. Only the task-generation step was performed.