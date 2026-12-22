Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0002-policy-acknowledgements-speckit-20261208-171155-2c22f2/specs/001-policy-acknowledgements/tasks.md) with **42 dependency-ordered tasks** for Policy Acknowledgements.

| Story | Tasks | Independent verification |
|---|---:|---|
| US1 — In-app requests and confirmation | 9 | Send to overlapping audiences, confirm one pack document as a guest, and verify atomic rejection of invalid sends. |
| US2 — Signed-out mobile confirmation | 6 | Open an email link without recording a response, submit explicitly, and verify receipt, link revocation, and reminder suppression. |
| US3 — Reporting and evidence exports | 8 | Reconcile historical responses with exported policy versions after recipient departure and source deletion. |
| US4 — In-person briefings | 4 | Import a mixed CSV and verify manager scope, row outcomes, and retained evidence. |
| US5 — Request lifecycle | 5 | Change membership and deadlines, restart and withdraw, then verify delivery stops and evidence remains accessible. |

The remaining 10 tasks cover setup, shared foundations, and cross-cutting validation. The checklist identifies parallel work within each story, including contract tests, UI work, and persistence work where dependencies allow.

**Suggested MVP:** US1 for authenticated send and confirmation. Delivery-intent persistence is in the foundation because request creation writes initial intents atomically. US2 adds email delivery.

Validated sequential IDs, story labels, file paths, and data-model field citations. Only the task-generation step was performed.