Generated [tasks.md](specs/001-workspace-vault/tasks.md) for **Vault workspace export, backup and migration**.

| Phase | Tasks | Independent validation |
|---|---:|---|
| Setup and foundation | 15 | Shared infrastructure and permissions |
| US1 — Portable export (MVP) | 12 | Archive fidelity, downloads and audit |
| US2 — Nightly backups | 9 | 31-day retention and delivery simulation |
| US3 — Workspace cloning | 15 | Independent IDs, relationships and assets |
| US4 — Migration and restore | 8 | Cross-instance fidelity and rollback |
| Polish | 4 | Performance and release readiness |
| **Total** | **63** | |

**38 tasks** are marked parallelizable. US2 and US3 can proceed independently after the export MVP.

All 63 tasks passed checklist format validation, including sequential IDs, applicable story labels and file paths. No extension hooks were configured.

Only the task-generation step was performed. No implementation changes were made.