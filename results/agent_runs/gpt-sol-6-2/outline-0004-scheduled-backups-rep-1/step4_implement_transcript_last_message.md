Implemented Scheduled Backups, including S3-compatible destinations, signed archives, retention, failure notifications, and both restore modes. All 33 tasks are marked complete in [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0004-scheduled-backups-speckit-20261209-013641-66063c/specs/001-scheduled-backups/tasks.md).

The build, type checks, lint, migration rollback and reapply, and focused tests passed. Local MinIO testing verified all 300 original page URLs after restore and recovered a 32 MiB attachment. Four fixture backups succeeded with a median duration of 4.49 seconds.

Changes are in the working tree. No commits or pushes were made.