Generated [tasks.md](specs/001-workload-identity/tasks.md) with **36 tasks**. The suggested MVP is phases 1–3, ending with a secret-free Terraform workflow that demonstrates different permissions for pull requests and main.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Keyless Terraform | 14 | A pull request can read dashboards and main can update them under the same account UID. A conflicting org header is rejected. |
| US2 · Private infrastructure | 5 | The designated Kubernetes pod succeeds with discovered or supplied keys, a different pod is rejected, and two internal GitLab projects can post annotations. |
| US3 · Exchange diagnosis | 5 | A pipeline author identifies the repository mismatch from the job log alone. A manager rechecks the attempt and sees the corrected rerun succeed. |
| US4 · Issuance controls and audit | 5 | An operator traces a dashboard change to its run. Disabling issuance affects only the selected org, and its outstanding token works until expiry. |

The remaining **7 tasks** cover setup, shared foundations and final verification. Each story identifies backend and frontend tests that can proceed in parallel. All 36 task entries passed checklist-format validation for sequential IDs, labels and file paths. Only task generation was performed.