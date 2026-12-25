Generated [tasks.md](specs/001-legal-hold-ediscovery/tasks.md) for **Legal Hold and eDiscovery**. Only the task-generation step was performed.

The checklist contains **48 tasks**: 38 across five user stories, plus 3 setup, 5 foundational and 2 final validation tasks.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Open a confidential case | 5 | Verify guest, manager and admin visibility across two cases, including direct links. |
| US2 · Preserve a custodian’s files | 8 | Recover revisions byte-for-byte after overwrite, deletion and purge. Verify overlapping holds and notice timing. |
| US3 · Find and review evidence | 8 | Compare seeded matches with saved results, partial-coverage indicators, current viewer content and case-local tags. |
| US4 · Produce and deliver a collection | 11 | Reconcile ZIP entries with manifest rows and checksums, reuse a reference after result deletion and verify delivery retries. |
| US5 · Close the matter | 6 | Verify closure releases only that case’s holds, preserves authorized historical reads and retains the admin audit trail after deletion. |

**Suggested MVP:** setup, foundation and US1, through T013. Each story identifies two test tasks that can run in parallel. All 48 checklist entries were validated for sequential IDs, checkbox syntax, story labels and file paths.