Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0001-access-requests-speckit-20261208-160045-e7d5be/specs/001-access-requests/tasks.md) with **47 tasks**. All tasks passed checklist format validation for sequential IDs, phase-appropriate story labels, and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 — Request access from a Files link | 8 | Request Edit as a local user, confirm View from a signed-out mobile email session, and verify one revocable View grant and notification dismissal. |
| US2 — Upgrade an existing share | 5 | Verify a direct upgrade preserves the share ID and unrelated rights, and an inherited upgrade grants access only to the requester. |
| US3 — Request access externally | 10 | Verify email and federated identities, approve the federated request, and withdraw the email request through its private status page. |
| US4 — Auto-approve View requests | 7 | Verify a matching View request grants immediate access with Activity attribution, while matching Edit and nonmatching requests go to human review. |

The other 17 tasks cover setup, shared prerequisites, and cross-cutting validation. Each story identifies parallel test work. The external mailbox and federation implementations can also proceed in parallel after shared verification is in place.

**Suggested MVP** is setup, foundation, and US1. New filenames in the task list are proposed implementation targets. Only the task-generation step was performed.