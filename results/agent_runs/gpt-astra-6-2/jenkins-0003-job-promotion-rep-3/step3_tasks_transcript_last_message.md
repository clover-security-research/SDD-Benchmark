Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0003-job-promotion-speckit-20261225-223350-3f5aac/specs/001-promote-job-bundles/tasks.md) with **40 tasks**. All 40 passed checklist validation for sequential IDs, phase-appropriate story labels, and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Linked promotion | 6 | Preview a masked change, apply it, and run build #413 with the existing workspace and password. |
| US2 · Sandbox import | 4 | Round-trip a portable bundle, resolve a missing credential reference, and build the imported job. |
| US3 · Protected release | 5 | Deny self-approval, refresh under the original request ID and expiry, and apply through an eligible colleague. |
| US4 · Browser handoff | 3 | Open a populated target preview and verify that applying requires a separate authorized action. |
| US5 · Folder migration | 4 | Move 312 jobs, preserve target-only items and build records, and verify full rollback after an injected failure. |
| US6 · Automation | 5 | Verify token attribution, ordinary versus protected outcomes, and a single commit under concurrent approval. |

The remaining **13 tasks** cover setup, shared foundations, and final verification. Each story includes a parallel work example. The suggested **MVP is US1** after the shared foundation, with build #413 as its acceptance checkpoint.