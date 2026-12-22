Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/discourse-0006-team-accounts-speckit-20261209-051032-d0fd4e/specs/001-team-accounts/tasks.md) with 39 dependency-ordered tasks across five stories, setup, foundation, and release validation.

| Story | Tasks | Independent verification |
|---|---:|---|
| US1 Convert an existing account | 6 | Preserve identity and history, invalidate old credentials, then revert and recover by password reset. |
| US2 Publish and maintain team posts | 7 | Publish and cross-edit as two writers, compare attribution visibility, and verify that stale composer access is denied. |
| US3 Review outgoing team content | 6 | Approve one submission exactly once under concurrent requests and confirm that rejected content stays unpublished. |
| US4 Work the team inbox and manage the roster | 6 | Switch on web and a compatible DiscourseHub build, handle a message, update a preference and the roster, and verify access after ownership removal. |
| US5 Follow team activity | 6 | Compare role-based visibility and verify that shared reads update team counts while preserving personal read state. |

The remaining 8 tasks cover shared work and release validation. The checklist identifies parallel test work for each story. The suggested MVP is setup, foundation, and US1. US2 adds shared posting.

Verified all 39 entries for sequential IDs, checklist format, story labels, and file paths. Every constrained data-model field has an explicit citation in an implementing task. Only `tasks.md` was generated.