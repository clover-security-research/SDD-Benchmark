Generated [tasks.md](specs/001-scheduled-backups/tasks.md) for **Scheduled Backups**.

| Phase | Tasks | Independent validation |
|---|---:|---|
| Setup and foundation | 8 | Infrastructure and eligibility |
| US1 — Connect customer storage | 10 | Save and verify a destination |
| US2 — Keep a current off-site copy | 18 | Verify scheduling, retention and alerts |
| US3 — Recover pages without breaking links | 12 | Restore 300 original URLs |
| US4 — Share schedule maintenance | 6 | Verify delegated permissions and live coverage |
| US5 — Recover a separate copy | 5 | Import with fresh identities |
| Polish and validation | 4 | Regression, performance and release checks |
| **Total** | **63** | |

- **Parallel opportunities:** 30 tasks marked `[P]`.
- **Suggested MVP:** US1, through T018.
- **Format validation:** All 63 tasks passed checklist, sequential ID, story-label and file-path checks.

Only the task-generation step was performed. No implementation changes were made.