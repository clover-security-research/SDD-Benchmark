Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0003-export-migration-speckit-20261127-220844-7f5c35/specs/001-workspace-data-portability/tasks.md) with **41 tasks**. All tasks passed checklist validation for sequential IDs, story labels, and file paths.

| Story | Tasks | Independent validation |
|---|---:|---|
| US1 · Export and download | 9 | Export live data, race two requests, resume across lease expiry, and verify audit events and role revocation. |
| US2 · Scheduled backups | 7 | Replay a nightly occurrence during a manual export and verify one recovery point, separate delivery outcomes, and expiry cleanup. |
| US3 · Clone | 9 | Resolve an ambiguous identity and approve a clone. Verify remapped links, target-owned assets, grants, and replay safety. |
| US4 · Migrate and restore | 8 | Restore by file and HTTPS across instances. Verify preserved IDs and byte-identical assets, and confirm rejected imports publish nothing. |
| Setup, foundation, and release | 8 | |

**Suggested MVP** is setup, foundation, and US1. The task list identifies parallel work in each story, including archive writing alongside snapshot traversal. Clone work can proceed alongside backups once US1 is complete, with shared file edits coordinated.

The task list uses proposed Vault module paths within the plan’s package layout and follows the repository guide and plan for unit and contract coverage because the constitution is an unratified template. No implementation was performed.