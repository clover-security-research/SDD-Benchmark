Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0006-external-secrets-speckit-20261127-103203-947201/specs/001-actions-external-secrets/tasks.md) with **35 tasks**. Validated every checklist entry for its checkbox, sequential ID, applicable story label, and file path.

| Story | Tasks | Independent test |
|---|---:|---|
| US1 · Connect a backend and use a secret | 11 | Connect Vault and AWS, then run a reusable workflow that resolves a granted field and masks its value. |
| US2 · Enforce repository and environment boundaries | 4 | Compare authorization and backend audit results across repositories, environments, and fork-triggered runs. |
| US3 · Use rotated and leased credentials | 5 | Rotate a cached value and verify that two concurrent jobs have independent lease lifecycles. |
| US4 · Use a backend-aware tool | 4 | Read a granted path from a certified runner, verify denial elsewhere, and confirm revocation after the job ends. |

The remaining 11 tasks cover setup, foundations, and release verification. The task list identifies parallel work for each story, including the management UI and API, provider adapters, and cache and lease test authoring.

The internal MVP is **US1**, with fresh reads and named-environment access gated until US2. All three P1 stories are required for launch qualification. Only the Spec Kit tasks step was run.