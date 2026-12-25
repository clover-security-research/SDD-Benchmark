Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0003-job-promotion-speckit-20261225-114525-349d88/specs/001-job-bundle-promotion/tasks.md) with **51 tasks** across nine phases. All tasks passed format validation for checkboxes, sequential IDs, story labels where required, and file paths. Only the task-generation step was run.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Promote from production | 6 | Cancel a masked preview without side effects, then apply and run build #413 with the transferred password and prior history intact. |
| US2 · Require a second reviewer | 6 | Deny self-approval, refresh and restart, then let a second authorized user approve exactly once. |
| US3 · Try a job in a sandbox | 6 | Use an authorized offline secret on the first build and verify that a read-only export redacts it. |
| US4 · Start promotion on dev | 4 | Open an authenticated target preview and verify that changes require deliberate target submission. |
| US5 · Move a team folder | 5 | Account for all 312 jobs once, preserve target-only items and verify complete rollback after failure. |
| US6 · Release from a script | 5 | Verify that `apply=true` applies an ordinary change or opens a protected request under the token owner’s identity. |

The remaining **19 tasks** cover setup, shared infrastructure and release validation. The suggested MVP is **phases 1–3**, ending with US1’s linked release. After the foundation is ready, linked promotion and offline transfer can begin in parallel. The task list also identifies a parallel work pair for each story.