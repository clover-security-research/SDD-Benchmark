Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0006-workload-identity-federation-speckit-20261209-070329-70bfbb/specs/001-workload-identity-federation/tasks.md) with **34 tasks**. Only the Spec Kit tasks step was performed.

| User story | Tasks | Independent verification |
|---|---:|---|
| US1 — CI deployment | 7 | Deploy to two clusters with the same default audience. Reject invalid credentials after warming the cache. |
| US2 — Central CI delegation | 3 | Allow only the approved destination. Verify consent withdrawal takes effect on every server within 60 seconds. |
| US3 — Build-cluster deployment | 3 | Deploy with a projected Job token. Verify revocation within 60 seconds, including after ServiceAccount recreation. |
| US4 — Group-based access | 2 | Exercise an approved group RoleBinding and reject an out-of-policy mapping. |
| US5 — Diagnostics and identity | 6 | Verify sanitized diagnostics and match review and audit identity to the ServiceAccount and federation. |

The remaining 13 tasks cover setup, foundational work, and acceptance. The suggested MVP is setup, foundation, and US1, using manifests until the US5 CLI is available. The task list identifies parallel work for every story, including issuer and authentication tests, build-cluster and HA revocation tests, and kubectl create and describe implementation.

All 34 entries passed checklist validation for unchecked boxes, sequential IDs, phase-appropriate story labels, and file paths. No extension hooks were configured.