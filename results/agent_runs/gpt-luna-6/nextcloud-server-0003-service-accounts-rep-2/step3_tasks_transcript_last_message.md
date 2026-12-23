Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0003-service-accounts-speckit-20261222-140308-a1135b/specs/001-service-accounts/tasks.md).

**57 tasks total**: setup 2, foundational 5, user stories 47, polish 3.

| Story | Tasks | Independent test criterion |
|---|---:|---|
| US1 — Create and identify | 10 | Create and convert accounts; verify Settings and sharing badges, manager access, and authentication restrictions. |
| US2 — Manage team access | 6 | Verify assigned managers can change group access, direct shares remain intact, and unassigned users are denied. |
| US3 — Service tokens | 8 | Issue a scoped token, verify its secret is shown once, then renew and revoke it. |
| US4 — Device pairing | 5 | Pair up to the code’s device limit; verify extra pairings and exhausted codes are rejected. |
| US5 — Delivery and rotation | 6 | Simulate delivery success and outage; verify retries, history, and token continuity. |
| US6 — Scan to me | 6 | Verify scans reach each recipient’s own folder and cross-user file access is denied. |
| US7 — Policy and ownership | 6 | Verify policy limits, managerless-account alerts, and credential cleanup on disable/delete. |

Parallel opportunities include the independent core interface and migration tasks, separate story test files, and US2/US3 after US1. US4/US5 can proceed after token support; US6/US7 can proceed after their stated prerequisites.

**Suggested MVP:** US1, after setup and foundational work. All 57 tasks passed checklist, ID, label, and path-format checks; all 58 constrained data-model fields are cited. No extension hooks were configured.