Generated [tasks.md](specs/001-git-sync/tasks.md) for **Git Sync for GitHub and GitLab**. It contains 58 tasks across nine phases. All 58 passed checklist validation for sequential IDs, labels and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Connect and link | 13 | Connect a private GitLab instance with its internal CA, distinguish failed and successful probes, and link a personal repository as a project lead. |
| US2 · View development work | 10 | Verify cross-project references, current CI, the newest 20 commits, guest visibility and preserved history after unlink. |
| US3 · Credit and advance items | 8 | Replay a merge and deliver a stale open. Verify the expected state, actor and exactly one transition and notification. |
| US6 · Diagnose and migrate | 8 | Interrupt and resume a legacy import, reconcile associations, replay a failed delivery and verify project-scoped diagnostics. |
| US4 · Publish review context | 7 | Edit references and item state. Verify the same provider comment updates, including when the last reference is removed. |
| US5 · Create branches and drafts | 4 | Create both artifacts as an editor without personal credentials, then verify collision handling and guest denial. |

The other **8 tasks** cover setup, shared infrastructure and release validation. US6 precedes the two P2 stories because the specification assigns migration and recovery P1 priority.

**Suggested MVP:** phases 1–3 deliver connection setup and repository linking. Each story includes a unit-test task and a contract-test task that can run in parallel. Only the task-generation step was performed.