Generated and validated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0015-rulesets-speckit-20261209-030105-4f0b9c/specs/001-rulesets-push-protection/tasks.md). It contains **49 tasks** with sequential IDs, file paths, story labels where required, and phase dependencies. Each story has a parallel execution example, such as developing the REST and web Insights views after the shared query service is ready.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Organization policy | 7 | Compare enforcement in two covered repositories and an excluded sandbox, including an independent legacy veto. |
| US2 · Push protection | 5 | Push a synthetic credential added and removed across commits. Verify Active rejection, Evaluate recording, and safe diagnostics. |
| US3 · Delegated bypass | 6 | Race two reviewer decisions, then verify a rebased retry succeeds within the approval window and expires afterward. |
| US4 · Release automation | 4 | Push a branch and tag with the automatic token, verify attribution, and confirm a second policy can veto. |
| US5 · External checks | 8 | Return a stale verdict after a PR head change and verify that only current-head success satisfies the gate. |
| US6 · Rule Insights | 4 | Filter all four outcomes across visible and restricted repositories and trace an approved retry. |
| US7 · Rollout operations | 5 | Upgrade with legacy settings and verify defaults, quota, retention, audit events, and metrics. |

The suggested first MVP is the foundation plus US1. Adding US2 completes the P1 scope. Only the Spec Kit tasks step was run.