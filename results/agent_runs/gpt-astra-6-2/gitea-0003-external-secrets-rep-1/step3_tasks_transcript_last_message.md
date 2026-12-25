Generated [tasks.md](./specs/001-actions-external-secrets/tasks.md) for **External Secret Backends & Rotation for Actions**. All 34 tasks passed checklist validation for sequential IDs, story labels and file paths. Only the task-generation step was performed.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Granted workflow reads | 13 | Two permitted service inputs resolve and are masked. An ungranted input starts no steps and makes no secret read. |
| US2 · Rotation and withdrawal | 5 | The next resolution observes rotation or fails closed. Cancelling one job preserves the other job’s lease. |
| US3 · Direct credentials | 3 | A trusted job can read exactly one granted field. Withdrawal ends access, and fork reruns receive no token. |
| US4 · Diagnostics | 4 | Reviewers distinguish denied, unreachable and successful jobs without seeing credentials. |

The remaining **9 tasks** cover setup, shared foundations and release validation. The suggested **MVP is US1 after the shared prerequisites**, delivering fresh masked reads on qualified Vault and AWS profiles with a compatible runner. The two provider adapters can be implemented in parallel, as can the owner API and web forms once their shared service is ready.