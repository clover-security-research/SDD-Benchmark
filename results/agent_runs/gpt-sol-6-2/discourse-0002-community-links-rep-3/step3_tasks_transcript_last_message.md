Generated [Community Links tasks.md](/data/tmp/ec2-user/agent_worktrees/discourse-0002-community-links-speckit-20261208-160025-bb9aad/specs/001-community-links/tasks.md) with **45 tasks**, including 38 across five user stories.

| Story | Tasks | Independent verification |
|---|---:|---|
| US1 · Link two communities | 7 | Confirm a bilateral link, reject invalid invitations, and verify the 24-hour credential rotation window. |
| US2 · Share a category | 14 | Verify approval, directional backfill, cross-site replies, and stable ordering across moves and retries. |
| US3 · Recognize authors and preserve attachments | 7 | Verify matched and shadow attribution, local attachment access with the partner offline, and failure reporting. |
| US4 · Moderate a shared conversation | 5 | Verify scoped moderation, synchronized topic states, and convergence on one flag resolution. |
| US5 · Control sharing and inspect health | 5 | Verify pause and catch-up, removal with queued work, preserved copies, dated notices, and accurate Activity. |

The suggested MVP is **US1**, covering verified linking and credential rotation. For the next increment, the task list schedules US3’s shadow-author storage and resolution early because US2 needs a native author for mirrored posts. File names under the new plugin are proposed implementation paths.

The task list includes parallel opportunities for every story. All 45 entries passed checklist format validation, and all 64 data-model field citations resolve.