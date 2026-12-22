Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/zulip-0008-history-import-speckit-20261208-231019-006d24/specs/001-import-history/tasks.md) with **38 dependency-ordered tasks**. All tasks passed checklist-format validation, and the data-model field references resolve.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 — Import into a live organization | 17 | Import a small export from each supported source into a populated organization. Verify account and channel mapping, DM access, chronological search results, and notification suppression. |
| US2 — Review and approve a delegated import | 4 | Verify owner review on mobile, permission checks, approval and decline, scheduling, cancellation, and races at execution start. |
| US3 — Import a large archive and recover attachments | 5 | Verify partial preview reads for an archive above the upload cap, full retrieval at execution, continued access to copied files, and original-link fallback for failed copies. |

The remaining 12 tasks cover setup, shared prerequisites, and rollout validation. Parallel opportunities include the three source adapters and backend and web test work. The task list places end-to-end equivalent-link refresh verification in US3, where linked archives become available.

**Suggested MVP** — Complete setup and foundational work, then validate US1 with owner-led uploads.