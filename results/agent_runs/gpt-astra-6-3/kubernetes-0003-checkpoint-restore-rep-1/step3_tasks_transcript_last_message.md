Generated [tasks.md](specs/001-container-checkpoint-restore/tasks.md) with **58 tasks**, including 20 marked parallelizable.

| Story | Tasks | Independent acceptance test |
|---|---:|---|
| US1 – Capture | 13 | Verify download digest and continued execution |
| US2 – Restore | 7 | Resume 40 replicas with median readiness ≤15 seconds |
| US3 – Forensics | 5 | Preserve evidence through a simulated 400-day hold |
| US4 – Team storage | 6 | Diagnose rejected credentials and recover after rotation |
| US5 – Job migration | 5 | Resume progress within the preemption workflow |
| US6 – Import | 4 | Restore external artifacts without cold starts |

The remaining 18 tasks cover setup, shared prerequisites, and final verification.

**Suggested MVP:** US1 through T028, including shared prerequisites.

All 58 tasks passed checklist-format validation for sequential IDs, story labels, checkboxes, and file paths. Dependencies and parallel execution examples are included.

Only the task-generation step was performed.