Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0004-scheduled-backups-speckit-20261209-013641-66063c/specs/001-scheduled-backups/tasks.md) for Scheduled Backups. All 33 tasks passed checklist validation for sequential IDs, story labels and file paths.

| Scope | Tasks | Independent verification |
|---|---:|---|
| Setup, foundation and cross-cutting verification | 8 | |
| US1 — Schedule an off-site backup | 12 | Probe storage, run a daily backup, and verify archive ownership, retention and history. |
| US2 — Recover pages after a bulk deletion | 9 | Verify original URLs, undo and preservation of newer pages. Confirm tampered archives fail before writes and restore-as-new creates fresh IDs. |
| US3 — Share backup administration | 4 | Verify managers can make permitted changes, unauthorized redirects and archive access are denied, and readers can see the last successful backup time. |

The suggested MVP is US1 plus the shared foundation. The task list identifies parallel work within each story, including independent contract tests and the storage, recurrence and export components. Only the Spec Kit task-generation step was run.