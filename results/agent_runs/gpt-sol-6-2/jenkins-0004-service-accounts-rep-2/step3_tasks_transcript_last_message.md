Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0004-service-accounts-speckit-20261209-022515-fbdc26/specs/001-service-accounts-keyless/tasks.md) for **Service Accounts & Keyless Pipeline Access**. It contains 36 tasks, including 16 marked for parallel work. All 36 passed checklist validation for sequential IDs, story labels, and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Scoped deployment bot | 6 | Use a static token to build in two authorized folders through the API and CLI, and verify that out-of-scope access is denied. |
| US2 · Pipeline identity exchange | 9 | Exchange GitHub and GitLab identities against one rule, verify pull-request scope, and reuse the original bearer after a controller restart. |
| US4 · Offboarding | 4 | Verify immediate revocation for both credential types and confirm that importing a bot preserves the source user. |
| US3 · Exchange diagnostics | 4 | Diagnose a failed exchange as a folder reader, replay verified claims, and test a fresh identity without issuing a credential. |

The other 13 tasks cover setup, shared foundations, and cross-cutting work. The suggested MVP is setup, foundations, and US1. I placed US4 after US2 so offboarding can be verified with both credential types, and before US3 because offboarding is P1.