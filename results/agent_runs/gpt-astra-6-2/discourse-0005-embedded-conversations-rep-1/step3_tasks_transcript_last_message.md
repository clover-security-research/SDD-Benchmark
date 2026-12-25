Generated [tasks.md](./specs/001-embedded-conversations/tasks.md) for **Embedded Conversations**. It contains 44 dependency-ordered tasks: 32 across five user stories and 12 for setup, foundation, and release validation.

| Story | Tasks | Independent acceptance check |
| --- | ---: | --- |
| US1 · Join a conversation | 10 | With third-party cookies blocked, verify linked-reader posting, first-time account creation, visitor sign-in, and same-account continuation. |
| US2 · Read a subscriber discussion | 4 | Alternate subscribers and visitors, then revoke access. Unauthorized readers receive only the count and teaser. |
| US3 · Run a desk’s host | 5 | Verify host assignment, key rotation, future-article destination changes, and immediate loss of access after membership removal. |
| US4 · Moderate and report | 7 | Verify moderation applies only to the assigned host and the CSV contains one row per commenter with only permitted fields. |
| US5 · Open discussions from feeds | 6 | Verify discovery before first visit, updates to the same topic, backlog processing, and recovery without duplicates. |

The suggested **MVP is US1 on an explicitly enabled public host**. US2 is the acceptance gate for subscriber discussions. Each story includes a pair of parallel coverage tasks.

Validated all 44 checklist entries for sequential IDs, story labels, and file paths. Only the task-generation step was performed.