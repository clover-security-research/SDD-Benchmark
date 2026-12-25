Generated [tasks.md](specs/001-container-checkpoint-restore/tasks.md) with **64 tasks**, including 23 parallelizable tasks.

| Story | Tasks | Independent validation |
|---|---:|---|
| US1 — Capture and download | 12 | Verify selected container archive and digest |
| US2 — Workload exclusion | 4 | Confirm zero excluded captures |
| US3 — Forensic retention | 5 | Verify 400-day protection and extensions |
| US4 — Warm restore | 7 | Restore 40 replicas with median readiness under 30 seconds |
| US5 — Job recovery | 6 | Resume training within the 120-second drill |
| US6 — Registry diagnostics | 5 | Detect authentication failure and recover after rotation |
| US7 — External imports | 4 | Resume both supported archive formats |
| Setup, foundation and polish | 21 | Validate shared infrastructure and operational safety |

**Suggested MVP:** Phases 1–3, covering default-store capture and verified download in an isolated environment.

All 64 tasks passed checklist format validation, including sequential IDs, story labels and file paths. Dependencies and parallel execution examples are included.

No extension hooks were registered. No implementation or other Spec Kit steps were performed.