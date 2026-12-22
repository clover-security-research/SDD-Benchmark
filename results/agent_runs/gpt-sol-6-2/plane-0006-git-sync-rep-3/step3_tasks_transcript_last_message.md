Generated [Git Sync tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0012-git-sync-speckit-20261208-230005-4f565b/specs/001-git-sync/tasks.md) with **50 dependency-ordered tasks**. All entries passed checklist format validation. No extension hooks were configured, and no other Spec Kit step was run.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Connect providers and link repositories | 12 | Connect self-managed GitLab with an internal CA, link one repository to two projects, and verify unlink preserves history. |
| US2 · Track and automate work | 10 | Deliver branch, PR, CI, and merge events across projects, then verify replay creates no duplicate effects and Completed items stay completed. |
| US3 · Publish review context | 5 | Verify one comment shows only authorized items and updates when references, state, or permissions change. |
| US4 · Start development from an item | 5 | Create a branch and draft from an editable item, verify repository selection and retry behavior, and confirm viewers cannot write. |
| US5 · Diagnose and recover sync | 7 | Replay a transient failure, verify diagnostic access by role, and retry an interrupted legacy migration without duplication. |

The remaining 11 tasks cover setup, shared foundations, and release validation. Parallel work includes story tests, provider adapters and personal authorization, and diagnostics and migration after their shared schema lands.

**Suggested MVP:** US1 for connection and repository setup, followed by US2 for end-to-end synchronization.