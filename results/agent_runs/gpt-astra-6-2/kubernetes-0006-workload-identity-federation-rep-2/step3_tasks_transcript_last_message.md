Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0006-workload-identity-federation-speckit-20261225-123840-ea4d0e/specs/001-workload-identity-federation/tasks.md) with **45 tasks**. The recommended MVP is phases 1–3, ending with main-branch deployment under a live ServiceAccount identity.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Main-branch deployment | 11 | Main succeeds on two clusters by changing only the server address. A feature branch gets 401, and an out-of-role request gets 403. |
| US2 · Central CI delegation | 4 | Only a uniquely approved target identity is issued. Withdrawal and ambiguity prevent access. |
| US3 · Build-cluster deployment | 3 | A projected runtime-audience token succeeds through an approved private issuer. A build-only token gets 401. |
| US4 · Existing group bindings | 4 | An approved mapped group grants its bound access. Unauthorized mapping outputs are rejected. |
| US5 · Workflow diagnosis | 5 | A namespace reader can distinguish HTTP, TLS and missing-target failures and identify the latest successful subject after recovery. |

The remaining 18 tasks cover setup, shared prerequisites and final validation. Every story has parallel test work identified. All 45 checklist entries have sequential IDs, applicable labels and file paths. No extension hooks were configured. Only task generation was performed.