Generated [tasks.md](specs/001-legal-hold-ediscovery/tasks.md) for **Legal Hold and eDiscovery**. All 45 tasks passed validation for checklist format, sequential IDs, story labels and file paths. Only the task-generation step was performed.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Open a case and preserve evidence | 11 | Recover expected bytes after overwrite, deletion and purge. Verify notified and silent holds behave independently. |
| US2 · Release a hold and close a case | 5 | Close one of two overlapping holds. Verify evidence survives until final release and that reactivation prevents cleanup. |
| US3 · Find and review items | 7 | Reconcile three-source results and coverage gaps. Verify references still resolve after deleting a search run. |
| US4 · Hand evidence to counsel | 10 | Reconcile exported natives and checksums, then verify authorized delivery through a transient failure. |

The remaining 12 tasks cover setup, shared infrastructure and final validation. Each story identifies tests that can be developed in parallel in separate files.

**Suggested MVP:** setup, foundation and US1 through T019. Its acceptance checkpoint is immediate byte recovery and correct notice behavior.