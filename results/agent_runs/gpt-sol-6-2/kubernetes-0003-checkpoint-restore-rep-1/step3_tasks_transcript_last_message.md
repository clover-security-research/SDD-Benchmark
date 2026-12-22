Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0003-checkpoint-restore-speckit-20261209-013858-d253fc/specs/001-container-checkpoint-restore/tasks.md) with **46 tasks**. All entries passed checklist validation for sequential IDs, story labels, and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Capture and download | 8 | Capture as a namespace developer, verify concurrent capture waits, and download a digest-matching archive while the source keeps running. |
| US2 · Promote a warmed workload | 6 | Restore 40 replicas across namespaces and nodes, verify destination resources and readiness, then test grant revocation and failed restores. |
| US3 · Configure a team registry | 3 | Observe an actionable authentication failure, rotate credentials, and verify readiness and capture recover. |
| US4 · Preserve forensic evidence | 4 | Verify a 400-day hold blocks shortening and early deletion, the archive retains its digest, and `Never` blocks capture. |
| US5 · Import an external checkpoint | 4 | Import and restore a compatible fixture, reject corrupt or unauthorized imports, and preserve the externally owned artifact on deletion. |
| US6 · Resume a preempted Job | 5 | Verify publication precedes source stop and the replacement resumes. Exercise upload failure and expired notice. |

The remaining 16 tasks cover setup, shared prerequisites, and cross-cutting validation. The suggested MVP is **US1 plus its prerequisites**, including default-store readiness and durable artifact claims. Parallel work includes API, node, and CLI acceptance coverage, and the Pod API and CRI contract changes for restore.