Generated [tasks.md](specs/001-session-packs/tasks.md) for **Session Packs**. All 56 tasks passed checklist validation for sequential IDs, phase-appropriate story labels, and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Sell a practice-wide pass | 16 | A coordinator sells a ten-session pass across six instructors. The receipt opens the active purchase, and archiving stops new sales. |
| US2 · Spend a session | 8 | Book through web and embed. Two concurrent requests for the last session produce exactly one funded booking. |
| US3 · Move or cancel | 4 | Move a booking twice, cancel the replacement, and verify that replaying the cancellation returns no additional credit. |
| US4 · Share and book a series | 5 | A member books within the shared balance. Removing the member revokes access and preserves existing appointments. |
| US5 · Reconcile offline sales | 3 | Record an offline sale, adjust and close it, then verify the owner’s audit history and instructor access restrictions. |

The remaining **20 tasks** cover setup, shared foundations, and rollout. **20 tasks are marked parallelizable**, including the six payment adapters once their shared contract is ready.

The suggested MVP is **US1 after setup and foundations**, ending with a verified sandbox sale and buyer receipt. Only task generation was performed.