Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0005-namespaced-admission-webhooks-speckit-20261209-065139-e09e26/specs/001-namespaced-admission-webhooks/tasks.md) with 31 tasks. All entries passed checklist format validation for sequential IDs, story labels, and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 — Local enforcement | 6 | Verify webhook calls stay within coverage, platform mutation runs first, and denials identify the webhook. |
| US2 — Team coverage | 4 | Provision a namespace and immediately verify workload coverage, trusted reassignment, and protected metadata. |
| US3 — Hosted policy | 3 | Verify authenticated delivery to approved endpoints and zero payload or credential delivery to unapproved redirect targets. |
| US4 — Outage recovery | 6 | Time out a webhook, pause it with authorized access, and verify platform denial and automatic expiry. |

The remaining 12 tasks cover setup, shared infrastructure, and cross-story verification. Parallel work includes feature-gate registration, API types, operator policy, and RBAC, followed by separate contract cases and independent implementation files within each story.

The suggested MVP is setup, shared infrastructure, and US1. I placed approved single-hop transport in the MVP because local enforcement needs a dispatch path. US3 extends it with delegated credentials and redirects.