Generated and validated [tasks.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0006-shared-build-links-speckit-20261209-072518-90ff8d/specs/001-shared-build-links/tasks.md). It contains 41 tasks. Each has a sequential ID, the applicable labels, and concrete file paths.

| User story | Tasks | Independent verification |
|---|---:|---|
| US1 · Share one build | 8 | Open links while signed out, verify page and JSON isolation, and confirm console polling stops at completion. |
| US2 · Control and audit access | 4 | Verify role-scoped inventories, extension, expiry, policy changes, bulk revocation, and restart persistence. |
| US3 · Resume a capped download | 3 | Resume an interrupted download and verify exactly three completions under contention. |
| US4 · Follow related builds | 3 | Follow authorized relationships, find a newly eligible build, and verify out-of-scope requests are denied. |
| US5 · Request a rerun | 4 | Queue an approved edit, follow progress, and verify invalid submissions leave the queue unchanged. |
| US6 · Deliver a link | 5 | Test a permitted destination and verify deferred delivery, retry recovery, cancellation, and safe diagnostics. |

The other 14 tasks cover setup, shared prerequisites, and release validation. The suggested MVP is setup, foundation, and US1. The schedule identifies parallel work on creation interfaces, inventories, transfer accounting, and delivery components. New implementation filenames are proposed within the modules named in the plan.