Generated [tasks.md](specs/001-container-checkpoint-restore/tasks.md) with **68 tasks**, including 21 parallelizable tasks.

| User story | Tasks | Independent acceptance test |
|---|---:|---|
| US1 — Capture and download | 14 | Verify archive digest and continued source execution |
| US2 — Exclude sensitive workloads | 3 | Confirm `PolicyNever` produces zero archive bytes |
| US3 — Promote a warm server | 8 | Restore 40 replicas without cold starts |
| US4 — Preserve evidence | 5 | Verify protection through a simulated 400-day hold |
| US5 — Diagnose a team registry | 6 | Detect authentication failure and recover after correction |
| US6 — Resume a preempted Job | 7 | Resume within a two-minute notice without repeated work |
| US7 — Import external state | 5 | Restore external archives and reject invalid manifests |
| Setup, foundation and polish | 20 | |

**Suggested MVP:** US1 with the mandatory `Never` safeguard, followed by US2 acceptance before wider use.

All 68 tasks passed checklist-format validation, including sequential IDs, applicable story labels and file paths. Dependency ordering and parallel execution examples are included.

Only the tasks-generation step was performed.