Generated and validated [tasks.md](specs/001-embedded-conversations/tasks.md) for **Embedded Conversations**. It contains **41 tasks** across setup, foundation, five user stories and release validation. All tasks have sequential IDs and file paths, and every story task has its story label.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Comment where you read | 10 | With third-party cookies blocked, post once and continue to the same forum topic under the same identity. |
| US2 · Keep subscriber comments private | 4 | Alternate subscriber, visitor and nonmember requests to a 40-comment article. Verify that unauthorized readers receive only the count and teaser. |
| US3 · Let a desk run its section | 6 | Manage and moderate the assigned host, then verify that authority ends at the host boundary and on revocation. |
| US4 · Open discussions at publication | 6 | Import and revise an intranet article. Verify one topic, preserved comments and a bounded diagnostic after a failed check. |
| US5 · Understand participation | 5 | Verify two signed-in readers, 50% continuation and one scoped CSV row for a reader with two comments. |

The remaining **10 tasks** cover setup, shared prerequisites and release validation. Each story includes a pair of test tasks that can run in parallel.

**Suggested MVP:** phases 1–3 deliver public-article sign-in, commenting and forum continuation with live read-access checks. The plan places subscriber privacy and cache validation before partner traffic.