Generated [Session Packs tasks.md](/data/tmp/ec2-user/agent_worktrees/calcom-cal-diy-0005-session-packs-speckit-20261209-060832-bdd3b6/specs/001-sell-session-packs/tasks.md) with **49 tasks**, including **31 marked for parallel execution** once their prerequisites are met.

| User story | Tasks | Independent test |
| --- | ---: | --- |
| US1 · Create and sell a pack | 12 | Publish a pack, buy as a guest, verify the confirmation, then replay settlement and archive the pack. |
| US2 · Book with prepaid sessions | 9 | Book through web and embed without a second charge, then verify that competing requests can spend the last session only once. |
| US3 · Sell across a practice | 4 | Add coverage across instructors, book with two instructors and verify that each sees only authorized booking data. |
| US4 · Share and manage a purchase | 5 | Issue a pack manually, add and remove a member, adjust the balance with a note and close the purchase. |
| US5 · Move or cancel a booking | 4 | Reschedule a funded booking, cancel the replacement twice and verify that the balance is restored once. |

The remaining 15 tasks cover setup, shared prerequisites and cross-cutting verification. I scoped **US1 as the first demo** and **US1 plus US2 as the first usable prepaid-booking release**.

Verified the checklist format, sequential IDs, story labels, file paths and data-model references. This turn generated the task list only.