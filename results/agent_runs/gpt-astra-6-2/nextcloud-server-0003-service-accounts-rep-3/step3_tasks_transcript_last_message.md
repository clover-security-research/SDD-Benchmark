Generated [tasks.md](./specs/001-service-accounts/tasks.md) for Service Accounts. All **47 tasks** passed checklist validation for sequential IDs, phase-appropriate story labels and file paths. Only the task-generation step was performed.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Account ownership | 7 | A delegated admin creates an account, its manager grants and removes group access, and an unrelated user can share with it but cannot manage it. |
| US2 · Backup credentials | 10 | Conversion preserves existing DAV access. Scope, renewal, rotation, revocation and disablement take effect as specified. |
| US3 · Device pairing | 5 | Three concurrent requests for two places yield exactly two tokens. Five wrong attempts exhaust a fresh code. |
| US4 · Credential delivery | 6 | A retry delivers the same replacement, acknowledgement retires the old credential, and a 24-hour outage alerts managers. |
| US5 · Ward scanning | 6 | A confirmed recipient sees the five newest files and can reprint on the requesting device. Removing audience access blocks further operations. |

The remaining **13 tasks** cover setup, shared foundations and final validation. Each story has a pair of test tasks that can run in parallel.

**Suggested MVP:** Setup, foundation and US1 deliver the first independently testable ownership workflow. The January beta additionally requires US2 and US3.