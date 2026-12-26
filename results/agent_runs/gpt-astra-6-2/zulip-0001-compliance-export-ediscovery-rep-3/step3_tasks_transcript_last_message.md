Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/zulip-0001-compliance-export-ediscovery-speckit-20261226-002625-068794/specs/001-compliance-export-ediscovery/tasks.md) with **44 tasks**. All 44 passed checklist validation for sequential IDs, story labels where required, and file paths.

| Story | Tasks | Independent verification |
| --- | ---: | --- |
| US1 · Delegate authority | 5 | Grant and revoke discovery access, repeat with a token, and confirm ordinary permissions stay unchanged. |
| US2 · Preserve evidence | 8 | Verify evidence survives overlapping holds, deletion and retention until the last hold ends. |
| US3 · Reconstruct conversations | 8 | Import a snapshot into a clean server and compare evidence, relationships and file contents with a known inventory. |
| US5 · Account for automation | 3 | Export a stable, paginated audit history after resource removal and verify that routine polling produces no activity entries. |
| US4 · Deliver and manage exports | 11 | Interrupt and resume HTTPS and MinIO delivery, then verify interval coverage, link invalidation and transfer history. |

The remaining **9 tasks** cover setup, shared foundations and final verification. Each story has a pair of test tasks that can run in parallel. US5 precedes US4 because audit is P1. US4 then verifies the audit history with real transfers.

**Suggested MVP:** T001–T011, through owner delegation, scoped tokens, job listing and immediate revocation. Only the task-generation step was performed.