Implemented Scheduled Backups and completed all 42 tasks. The feature includes signed S3-compatible archives, retention, failure notifications, delegated schedule management, and restore to a new or existing collection. [Implementation record](/data/tmp/ec2-user/agent_worktrees/outline-0004-scheduled-backups-speckit-20261209-013848-6aed12/specs/001-scheduled-backups/tasks.md)

The production build, migration, type checking, lint, and all 81 focused tests passed. In the final disposable trial, all three scheduled backups succeeded with a median duration of 1.109 seconds. In-place restore preserved page URLs and references, updated a connected collaboration client and search results, and rejected a tampered archive before any content writes.

Changes are in the working tree.