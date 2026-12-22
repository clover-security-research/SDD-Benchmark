Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0005-namespaced-admission-webhooks-speckit-20261209-065546-edd104/specs/001-namespaced-admission-webhooks/tasks.md) for Namespaced Admission Webhooks. All 43 tasks passed checklist format validation for sequential IDs, story labels, and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 — Enforce team rules | 8 | Verify callbacks in existing and newly provisioned team namespaces, including eligible Namespace creation, and zero calls in unrelated or excluded namespaces. |
| US2 — Apply team defaults | 5 | Verify platform mutation runs first, validators see the final object, and protected Namespace changes are rejected. |
| US3 — Use a hosted policy service | 4 | Verify authorized bearer delivery and zero unauthorized disclosure across destination, redirect, and revocation cases. |
| US4 — Recover from an outage | 10 | Verify safe denial and timeout diagnostics, recovery during a 15-minute pause, automatic resumption, and preserved audit identity. |

The remaining 16 tasks cover setup, shared prerequisites, and cross-cutting verification. Each story has parallel test work. US2 and US3 can proceed in parallel after US1, with shared-file changes ordered.

The suggested MVP is setup, shared prerequisites, and US1. Authorized HTTPS and Service delivery are part of that increment, with bearer credentials added in US3.