Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0004-scheduled-backups-speckit-20261209-013848-6aed12/specs/001-scheduled-backups/tasks.md) for Scheduled Backups. All 42 tasks passed checklist validation for sequential IDs, phase labels, and file paths. Every data-model field has an explicit citation.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Automatic off-site copies | 15 | Connect a test bucket, verify a scheduled signed archive and its history, then check retention and duplicate-run prevention. |
| US2 · Recover pages and URLs | 12 | Restore from an uploaded fixture, verify identities and references, and confirm tampered archives fail before content changes. |
| US3 · Delegate backups by collection | 6 | Verify managers can maintain authorized scope while private scope stays protected and schedules survive creator departure. |

The remaining 9 tasks cover setup, shared foundations, and cross-cutting verification. The task list identifies parallel work for all three stories, including restore development against uploaded fixtures while scheduled backup execution is underway.

The suggested MVP is US1, the admin workflow from destination setup through scheduled execution, retention, and history. Only the task-generation step was run.