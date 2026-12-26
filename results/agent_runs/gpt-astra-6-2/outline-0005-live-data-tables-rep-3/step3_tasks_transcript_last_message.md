Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0005-live-data-tables-speckit-20261225-235239-7a4bae/specs/001-live-data-tables/tasks.md) for Live Data Tables. It contains **45 tasks** across eight phases, including 10 shared setup, foundation, and release tasks.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Warehouse runbook | 13 | A guest sees the configured columns, and equivalent expired tables refresh with one source read. |
| US2 · Public CSV or JSON | 4 | A 75-row CSV previews 50 rows and inserts all 75. Sorting and filtering stay local to each reader. |
| US3 · Google Sheets ownership | 6 | Range changes respect owner consent, disconnect stops reads, and verified transfer restores refresh. |
| US4 · Sharing and export | 7 | Both share domains and static exports show eligible saved rows in order with zero source requests. |
| US5 · Diagnostics | 5 | An editor distinguishes and repairs a wrong path and a wrong array selection. Readers cannot inspect attempts. |

The suggested **MVP is phases 1–3**, ending with the warehouse runbook. Each story identifies parallel work in separate files. All 45 checklist entries passed format checks for sequential IDs, file paths, and phase-appropriate story labels.