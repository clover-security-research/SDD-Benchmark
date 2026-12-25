Generated [tasks.md](specs/001-scheduled-backups/tasks.md) for **Scheduled Backups**.

| Phase | Tasks | Independent verification |
|---|---:|---|
| Setup and foundation | 10 | Schema and permission boundaries |
| US1 — Connect customer storage | 9 | Save, check and reopen a destination |
| US2 — Automatic off-site copies | 17 | Scheduled execution and safe retention |
| US3 — Recover pages | 12 | Restore 300 pages while preserving URLs |
| US4 — Shared maintenance | 6 | Delegated access, alerts and coverage |
| US5 — Recover a separate copy | 6 | Fresh identities from an unsigned export |
| Polish and validation | 5 | Performance and rollout checks |
| **Total** | **65** | |

**33 tasks** are marked parallelizable. The document includes dependencies, parallel execution examples and data-model citations.

**Suggested MVP:** US1 for storage connectivity, followed by US2 and US3 for the complete P1 backup and recovery workflow.

All 65 tasks passed checklist format validation, including sequential IDs, applicable story labels and file paths. Only the task-generation step was performed.