Generated [tasks.md](specs/001-workload-identity/tasks.md) and validated all 37 checklist entries for sequential IDs, story labels, parallel markers and file paths. Only the task-generation step was run.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Keyless Terraform | 15 | A pull request reads as Viewer, main applies as Admin, and a conflicting org is rejected. |
| US2 · Private workloads | 5 | A pod exchanges through discovery and offline keys. Two internal GitLab projects post annotations under one policy. |
| US3 · Exchange diagnostics | 6 | A manager diagnoses a repository mismatch from the job log, rechecks the recorded input without issuing a token, and confirms the successful rerun. |

The remaining 11 tasks cover setup, shared prerequisites and final validation. **The suggested MVP is US1 after setup and foundation.** US2 and US3 can then proceed in parallel, with shared API and account-page edits sequenced.