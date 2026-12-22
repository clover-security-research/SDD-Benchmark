Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0015-rulesets-speckit-20261209-030412-638864/specs/001-rulesets-push-protection/tasks.md) with 54 dependency-ordered tasks. Every task passed validation for checkbox format, sequential ID, story label where applicable, and file path.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Organization policy | 9 | Verify that inherited policy applies to matching repositories, excludes the sandbox, and respects enforcement modes across write paths. |
| US2 · Push protection | 7 | Block a synthetic credential in an intermediate commit, verify restricted disclosure, and accept a clean retry. |
| US3 · Delegated bypass | 7 | Race two reviewer decisions and verify that a rebased retry succeeds only within the approved scope and time window. |
| US4 · Merge and release controls | 5 | Verify approval, current-head status, signature, and automatic-token bypass rules. |
| US5 · External checks | 10 | Test a connection without writing a commit status and verify that only trusted current-head results satisfy a required check. |
| US6 · Rule Insights | 7 | Compare web and API filters and verify that private and expired records are excluded from results and counts. |

The remaining nine tasks cover setup, shared foundations, and release verification. The checklist identifies parallel work within every story, including API contract coverage alongside Git or workflow coverage where the files are independent.

The suggested MVP is setup, foundation, and US1. US2 completes the P1 scope. No extension hooks were configured.