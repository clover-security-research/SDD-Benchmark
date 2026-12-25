Generated [tasks.md](./specs/001-cross-namespace-secret-sharing/tasks.md) for Cross-Namespace Secret Sharing. It contains **39 tasks**: 10 setup and foundational tasks, 25 story tasks, and 4 final validation tasks.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Share and rotate a credential | 7 | Rotate after delisting. Verify the existing import updates, a new import is denied, and deletion cleans up the owned target. |
| US2 · Replace a registry replicator | 4 | Adopt the existing pull Secret and rotate it while an unchanged workload continues pulling images with the same Secret UID. |
| US3 · Publish a CA as a ConfigMap | 3 | Read only the mapped CA key with ConfigMap permissions and verify failed projections preserve the previous copy. |
| US4 · Import from a connected cluster | 7 | Verify delivery within 120 seconds, then check that revocation and disconnection produce distinct failures and preserve the last copy. |
| US5 · Diagnose a stale import | 4 | Describe failures as a viewer and identify corrective actions without exposing credentials. |

**Suggested MVP:** Phases 1–3, ending with US1 local pull and rotation. Each story includes a pair of test tasks that can be written in parallel.

Validated all 39 checklist entries for sequential IDs, phase-appropriate story labels, and file paths. No extension hooks were configured. Only the task-generation step was run.