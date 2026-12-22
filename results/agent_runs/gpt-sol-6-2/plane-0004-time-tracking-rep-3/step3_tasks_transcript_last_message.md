Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0010-time-tracking-speckit-20261208-150351-8bc4af/specs/001-time-tracking/tasks.md) with 52 dependency-ordered tasks. All tasks passed checklist-format validation, and 78 field citations resolved against the data model.

| Story | Tasks | Independent check |
|---|---:|---|
| US1 · Work-item time | 8 | Log manual time, switch timers across devices, and verify totals and disabled-project errors. |
| US2 · Weekly timesheet | 6 | Reload empty rows, edit time across projects, and verify CSV validation preserves manual entries. |
| US3 · Approval and locking | 6 | Submit, edit, reject, resubmit, approve, and verify reopening rules with sent and unsent exports. |
| US4 · Reports and exports | 9 | Verify shared report permissions and reconcile billing and payout exports against dated rates. |
| US5 · Calendar suggestions | 8 | Sync recurring events, verify conversion creates one entry, and disconnect while preserving logged time. |
| Shared setup, foundation, and verification | 15 | |

Parallel opportunities include contract and transaction tests, the header timer and work-item controls, and report aggregation and export generation. Export lineage is part of the foundation so US3 can verify reopening before US4 delivers export generation.

**Suggested MVP** — Complete the setup, foundation, and US1 to deliver work-item time capture and totals. Only the Spec Kit tasks step was run.