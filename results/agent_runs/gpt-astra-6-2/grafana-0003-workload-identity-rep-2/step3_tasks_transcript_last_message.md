Generated [tasks.md](specs/001-workload-identity/tasks.md) for **Workload Identity for Service Accounts**. All 39 tasks passed checklist validation for sequential IDs, story labels and file paths.

| Story | Tasks | Independent acceptance test |
| --- | ---: | --- |
| US1 · Keyless Terraform | 13 | A delegated manager configures trust. A PR reads as Viewer, main applies as Admin, and cross-org access fails. |
| US2 · Private issuers and CI | 5 | Kubernetes exchange works online and offline for the configured subject. Two authorized GitLab projects can post annotations. |
| US3 · Diagnose a failed run | 5 | A job author identifies a renamed repository from the failure log. A manager rechecks the attempt, corrects the policy and verifies success. |
| US4 · Trace and stop exchanges | 7 | An admin traces a request to its run and stops new exchanges for one org while the other remains eligible. |

The remaining nine tasks cover setup, shared foundations and final validation. Each story identifies backend and frontend tests that can proceed in parallel.

**Suggested MVP:** phases 1–3 deliver the GitHub Actions and Terraform journey. The task list keeps downstream client changes in their owning projects. Only the task-generation step was run.