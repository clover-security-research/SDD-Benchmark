Generated [tasks.md](./specs/001-message-review/tasks.md) with **42 tasks** for Message review. The suggested MVP is **US1**, including basic claim and approval so the sender-to-publication journey can be tested end to end.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Reviewed channel post | 13 | Edit a claimed post and replace its attachment. Verify privacy before approval, exactly one corrected post after approval, and successful withdrawal of a second post. |
| US2 · Shared review shift | 5 | Race two claims, hand off one item across channels, and verify item-only access and a private rejection reason. |
| US3 · Signed-out email review | 7 | Approve and trust from a phone, verify the student’s next post goes through, and withdraw a separate post by email. |
| US4 · Classifier fallback | 6 | Exercise each verdict, a stale revision and a timeout. Verify uncertain or failed items remain available for human review. |

The other **11 tasks** cover setup, shared prerequisites and release verification. **12 tasks** are marked parallelizable, with examples for every story. All 42 checklist entries passed validation for sequential IDs, labels and file paths. Only the task-generation step was performed.