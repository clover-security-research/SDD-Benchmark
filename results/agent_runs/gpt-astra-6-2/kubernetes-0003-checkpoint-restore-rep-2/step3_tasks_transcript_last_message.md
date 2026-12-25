Generated [tasks.md](specs/001-container-checkpoint-restore/tasks.md) with **43 tasks**. All tasks passed checklist validation for sequential IDs, applicable labels, and file paths. No extension hooks were configured.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Diagnostic capture | 8 | Download a digest-verified archive containing the expected process state while the source keeps serving. |
| US2 · Forensic retention | 4 | Verify 400-day retention after early deletion and zero archive bytes from protected workloads. |
| US3 · Warm restore | 8 | Resume 40 replicas with median readiness ≤15 seconds on the partner fixture. An incompatible runtime must never cold-start the container. |
| US4 · Job migration | 4 | Resume the saved training step on another node. A failed upload leaves the source running. |
| US5 · Registry diagnostics | 4 | Identify rejected credentials within one minute and verify recovery on the next probe after correction. |
| US6 · CI import | 3 | Restore a verified external archive without a source Pod. Corrupt input never becomes available for restore. |

The remaining **12 tasks** cover setup, shared prerequisites, and final verification. Each story has a pair of test tasks that can run in parallel.

**Suggested MVP:** setup, foundation, and US1 through verified download. The task list preserves the plan’s approval and runtime-qualification gates for workload restore and migration handoff. Registry probing and import registration can proceed independently.