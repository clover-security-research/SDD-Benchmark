Generated [tasks.md](./specs/001-embedded-conversations/tasks.md) for Embedded Conversations. It contains **42 tasks** across five user stories, with 7 setup and foundation tasks and 4 release tasks. All 42 passed checklist validation for sequential IDs, phase-appropriate labels and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Comment where you read | 8 | With third-party cookies blocked, publish a reply and open the forum topic as the same reader. |
| US2 · Read a members-only conversation | 4 | Alternate a member, visitor and nonmember on a warm cache. Verify restricted readers see only the count and teaser, and membership loss prevents submission. |
| US3 · Run a desk’s host | 5 | Manage two assigned hosts, change the destination for future imports and verify that removing membership revokes both grants. |
| US4 · Moderate and report on a desk | 6 | Verify moderation stays within one host in a shared category and its CSV counts only qualifying comments in the selected period. |
| US5 · Open discussions as articles appear | 8 | Import an unvisited article by the next poll, update its opener without losing replies and inspect diagnostics after a failed check. |

**Suggested MVP:** US1 on an explicitly configured public host. US3 can proceed alongside reader work after the foundation is ready. The task list identifies parallel work within every story and gates restricted-article rollout on US2.