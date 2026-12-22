Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0015-rulesets-speckit-20261209-030106-ef389b/specs/001-rulesets-push-protection/tasks.md) with **48 dependency-ordered tasks**, including 26 marked for parallel execution. All tasks passed checklist validation for sequential IDs, story labels where required, and explicit file paths.

| Story | Tasks | Independent acceptance check |
| --- | ---: | --- |
| US1 · Organization policy | 8 | Verify Evaluate and Active behavior in two included repositories and one excluded sandbox. |
| US2 · Push protection | 6 | Reject a finding removed later in the same push, verify reveal permissions, and accept corrected history. |
| US3 · Delegated bypass | 6 | Race reviewer decisions and verify that an approved rebased retry respects scope and expiry. |
| US4 · Release automation | 3 | Verify the automatic Actions token receives the configured bypass and a personal token receives ordinary policy evaluation. |
| US5 · External checks | 7 | Verify that only authoritative success for the current PR head satisfies the required external check. |
| US6 · Rule Insights | 5 | Filter policy outcomes, enforce read permissions, and verify Insights and audit retention. |

The suggested MVP is **Setup, Foundation, and US1**. I scheduled the specification’s acceptance exercises and used the plan’s proposed repository structure for new file paths. No extension hooks were configured.