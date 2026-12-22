Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/discourse-0005-embedded-conversations-speckit-20261209-050536-8c3746/specs/001-embedded-conversations/tasks.md) with **35 tasks**. All tasks passed checklist validation for sequential IDs, story labels, and file paths. Only `tasks.md` was changed.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Reader commenting | 7 | Link existing and new readers, post, edit and delete comments, and open the forum as the same user with third-party cookies blocked. |
| US2 · Restricted conversations | 3 | Verify subscriber access, count-only views for other readers, and authorization after membership changes. |
| US3 · Host management | 5 | Verify delegated settings, category eligibility, one-time key disclosure, and rotation grace. |
| US4 · Host moderation | 3 | Resolve flags within the assigned host and verify delegation ends when access is removed. |
| US5 · Scheduled imports | 5 | Import and refresh articles from supported feeds, including approved intranet sources, and verify failure diagnostics. |
| US6 · Participation reporting | 4 | Verify host-scoped metrics and period exports containing only public profile fields and activity totals. |

The remaining **8 tasks** cover setup, foundation, and cross-cutting validation and release work. Parallel opportunities include key and reader-link persistence, anonymous caching and authenticated authorization, and feed scheduling, parsing, and destination approvals.

**Suggested MVP:** Complete setup, foundation, and US1 for public articles behind the default-off feature gate. Complete US2 before enabling restricted conversations.