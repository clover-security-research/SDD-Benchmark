Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0006-external-secrets-speckit-20261129-211004-c00a56/specs/001-external-secret-backends/tasks.md) with 35 dependency-ordered tasks. Verified the checklist format, sequential IDs, story labels, file paths, and data-model citations.

| Story | Tasks | Independent check |
|---|---:|---|
| US1 — Backend management | 6 | Configure Vault and AWS connections and grants. Verify owner access, reachability reporting, credential redaction, and outbound policy enforcement. |
| US2 — Workflow resolution | 9 | Verify a reusable job receives a masked value only when its grant, provider policy, and approval permit it. Verify fork-origin jobs receive nothing. |
| US3 — Rotation and leases | 5 | Verify the next delivery reflects rotation or revocation and concurrent Vault leases end independently. |
| US4 — Passthrough and reporting | 5 | Verify opt-in, exact-scope access and revocation, then reconcile redacted audit records, job summaries, and metrics. |

The remaining 10 tasks cover setup, foundations, and launch verification. The checklist identifies parallel work for the provider adapters, focused tests, and management UI and API.

I set **setup, foundation, and US1** as the MVP checkpoint. US2 adds the first end-to-end workflow delivery.