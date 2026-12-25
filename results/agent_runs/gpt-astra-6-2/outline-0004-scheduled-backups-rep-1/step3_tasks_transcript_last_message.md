Generated [tasks.md](specs/001-scheduled-backups/tasks.md) with **36 dependency-ordered tasks**. Validated all 36 for checklist format, sequential IDs, story labels and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Nightly off-site copy | 12 | Run 31 backups, verify the newest 30 archives survive, and confirm a paused occurrence records a skip. |
| US2 · Recover Runbooks | 9 | Restore 300 original URLs, verify an edit can be undone, reject a changed archive before any content writes, and restore an ordinary export as a fresh copy. |
| US3 · Shared management | 4 | Verify coverage survives the creator’s departure, a partial manager cannot redirect delivery, and a guest can see the last successful backup. |

The remaining **11 tasks** cover setup, shared infrastructure and final verification. The suggested MVP is **phases 1–3**, ending with an admin-operated nightly backup. Recovery and delegated management can proceed in parallel after that checkpoint.