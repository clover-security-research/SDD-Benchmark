Generated [tasks.md](specs/001-session-packs/tasks.md) for **Session Packs**. It contains **55 tasks** across eight phases. All tasks have a checkbox, sequential ID and file path. Every story task has its story label.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Sell a practice-wide pass | 14 | Publish across six instructors and verify that replaying payment confirmation produces one active pass and one buyer email. |
| US2 · Book a prepaid session | 7 | Verify pack selection on web and embed, then race two requests for the last session. Exactly one booking is funded. |
| US3 · Move or cancel an appointment | 5 | Move a funded booking twice and cancel at its start. The moves preserve the balance and the cancellation returns one session. |
| US4 · Share a block of lessons | 5 | Book three recurring lessons as a member, inspect the shared history and verify that removal revokes access. |
| US5 · Support pack holders | 5 | Record an offline sale, adjust its balance, archive the offer and verify that closing the purchase prevents further spending. |

The remaining **19 tasks** cover setup, foundation and cross-cutting work. **21 tasks** are marked parallelizable, including the five payment adapters once their shared contract is ready.

The suggested MVP is **setup, foundation and US1**, ending when a coordinator with no events of their own can publish a pass, collect payment and give the buyer private management access. Only the task-generation step was performed.