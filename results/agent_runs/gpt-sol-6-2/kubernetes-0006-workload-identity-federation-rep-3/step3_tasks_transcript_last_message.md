Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0006-workload-identity-federation-speckit-20261209-070347-0bdf04/specs/001-workload-identity-federation/tasks.md) with **35 tasks**. All tasks passed checklist validation for sequential IDs, story labels, and file paths.

| Story | Tasks | Independent test |
|---|---:|---|
| US1 · CI deployment | 10 | Use the same short-lived credential across two clusters. Verify authorized reads, denied writes, and revocation within 60 seconds. |
| US2 · Central CI consent | 3 | Verify access to two opted-in namespaces, denial without consent, and revocation after withdrawal. |
| US3 · Build-cluster deployment | 3 | Verify that a build-cluster token resolves to the runtime ServiceAccount through TokenReview. |
| US4 · Group mappings | 2 | Verify access through an approved group binding and reject reserved or unapproved mappings. |
| US5 · Diagnostics and audit | 5 | Verify health conditions, the 20 most recent distinct subjects, and matching review and audit attribution. |

The remaining 12 tasks cover setup, foundations, and final validation. The suggested MVP is setup, foundations, and US1. It rejects cross-namespace grants and group or extra mappings until their enforcement tasks land.

The task list identifies parallel work across independent test files, issuer and snapshot implementation, RBAC, and CLI work. No other Spec Kit step was run.