Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/zulip-0011-message-review-speckit-20261209-045607-5cb6f6/specs/001-message-review/tasks.md) with **41 tasks**, including **15 marked for parallel execution**. All tasks passed checklist format validation for sequential IDs, story labels, and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Configure review | 5 | Check policy boundaries, subscriber privacy, and ordinary delivery after approval. |
| US2 · Edit or withdraw | 5 | Verify live edits and status updates, then withdraw and restore to compose. |
| US3 · Share review work | 6 | Race claims, verify hand-off access and revocation, and check outcomes for a 50-item batch. |
| US4 · Trust a sender | 3 | Exercise automatic group creation, shared-group scope, and system-group restrictions. |
| US5 · Act from email | 5 | Confirm signed-out actions and verify preview, stale-link, and replay behavior. |
| US6 · Use a classifier | 6 | Exercise sample testing, verdicts, retries, and obsolete-result handling. |

**MVP scope** — Validate US1 first through the shared approval transition. Deliver US1–US3 as the first user-facing release so administrators can configure review, senders can manage held posts, and reviewers can resolve them. Mobile client implementation is outside this repository. The checklist covers server contract fixtures and acceptance with a compatible client.