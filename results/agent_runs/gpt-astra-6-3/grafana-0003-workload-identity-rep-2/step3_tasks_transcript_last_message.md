Generated [tasks.md](specs/001-workload-identity/tasks.md) with **60 dependency-ordered tasks**, including 30 marked for parallel execution.

| Story | Tasks | Independent verification |
|---|---:|---|
| US1 — Secret-free pipelines | 23 | Verify Viewer and Admin access for PR and main jobs |
| US2 — Private and hosted workloads | 6 | Verify all five issuer presets and offline Kubernetes |
| US4 — Rollout controls | 6 | Verify issuance shutdown and existing grant expiry |
| US3 — Exchange diagnostics | 12 | Diagnose, recheck and resolve a failed exchange |
| Setup, foundation and polish | 13 | Validate shared infrastructure and rollout readiness |

**Suggested MVP:** US1 after setup and foundational tasks.

All 60 tasks passed checklist format validation, including sequential IDs, applicable story labels and file paths. The document includes model citations, dependencies and parallel execution examples.

Only the task-generation step was performed. No implementation changes were made.