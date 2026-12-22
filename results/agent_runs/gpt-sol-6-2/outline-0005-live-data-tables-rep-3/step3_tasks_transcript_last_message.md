Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0005-live-data-tables-speckit-20261209-064301-b97f3e/specs/001-live-data-tables/tasks.md) for Live Data Tables. It contains 36 tasks, including 13 shared tasks and 9 marked for parallel execution. All task entries passed checklist format validation. `Entity.field` citations use proposed names for fields described in prose in the data model.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 — Reusable connections | 7 | Verify two runbooks reuse one fetch, personalized rows stay isolated, and retained rows expire after connection deletion. |
| US2 — Public links and exports | 6 | Publish a CSV-backed table on a custom domain and verify shares and exports use saved rows without contacting the source. |
| US3 — Google Sheets ownership | 6 | Publish a restricted range, verify readers need no Google access, and exercise consent, transfer, and reassignment. |
| US4 — Diagnostics and recovery | 4 | Correct a failing mapping using sanitized diagnostics and verify readers retain the last eligible result after a failed refresh. |

The suggested MVP is **US1 after setup and foundation**. This turn completed only task generation.