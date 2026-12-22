Generated [Session Packs tasks.md](/data/tmp/ec2-user/agent_worktrees/calcom-cal-diy-0005-session-packs-speckit-20261209-060347-541367/specs/001-sell-session-packs/tasks.md) with **44 tasks**. All tasks passed checklist validation for sequential IDs, story labels, and file paths. Only the Spec Kit tasks step was performed.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 Publish and sell | 11 | Complete sandbox checkout, replay the callback, and verify that archiving blocks new sales. |
| US2 Book a prepaid session | 7 | Book from seeded purchases in web and embed, then verify exactly one success in a 100-way race for the last session. |
| US3 Sell a practice-wide pack | 4 | Add coverage after purchase and use the same balance across six practitioners. |
| US4 Share and manage | 5 | Activate an offline purchase, book as a verified member, audit a balance correction, and close the purchase. |
| US5 Move, cancel or repeat | 6 | Book a series, then verify balance changes through rescheduling, cancellation, and retries. |

The other 11 tasks cover setup, foundational work, and cross-cutting verification. The dependency plan identifies parallel work in each story, including checkout adapter and access work in US1 and verified lookup and capacity work in US2.

**Suggested MVP:** Deliver US1 as the sales MVP. Add US2 for the first end-to-end purchase-to-booking release. New module paths are proposed in the task file.