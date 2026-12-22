Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0004-scheduled-backups-speckit-20261209-013852-b9d35f/specs/001-scheduled-backups/tasks.md) with 31 dependency-ordered tasks. All entries passed checklist format validation.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 — Automatic off-site backups | 10 | Run two daily backups against MinIO with retention set to one. Verify the latest signed archive, run history, and protection of unrelated objects. |
| US2 — Restore pages with working links | 9 | Recover original URLs and revision history while preserving newer pages. Verify both restore modes reject tampered archives before writing content. |
| US3 — Delegated backup administration | 5 | Verify a partial manager can change timing and add an authorized collection, cannot redirect the schedule, and that viewers and guests can see the Overview timestamp. |

The remaining seven tasks cover setup, shared prerequisites, and operational validation. The checklist identifies parallel work for storage and signing, acceptance test development, and the two restore modes.

The suggested MVP is administrator-operated scheduled backups. Restore follows as the second P1 increment, and optional remote archive discovery is deferred.