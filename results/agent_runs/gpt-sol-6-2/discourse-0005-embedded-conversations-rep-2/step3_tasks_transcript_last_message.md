Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/discourse-0005-embedded-conversations-speckit-20261209-050534-00ff44/specs/001-embedded-conversations/tasks.md) for Embedded Conversations. All **37 tasks** passed checklist format validation for checkboxes, sequential IDs, story labels, and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Comment under an article | 11 | Block third-party cookies, sign in through the publisher, post and manage a comment, and open the same forum topic under the verified account. |
| US2 · Keep members-only discussions private | 3 | Compare eligible and ineligible views, then revoke access and verify that the next request protects comment content. |
| US3 · Run a host without admin intervention | 4 | Configure an assigned host, rotate its key, change the destination for future articles, and verify that group removal revokes access. |
| US4 · Moderate and report on a host | 5 | Resolve flags and verify that moderation, reports, and exports stay scoped to readable articles from the assigned host. |
| US5 · Open discussions when articles are published | 6 | Poll supported feeds and verify deduplication, first-post updates, diagnostics, and approved intranet retrieval. |

The other 8 tasks cover setup, foundations, documentation, rollout planning, and validation. The task list identifies parallel work within each story and records the decision to use the specification’s acceptance scenarios and existing regression suites for verification.

**Suggested MVP** Complete setup, foundations, and US1 for public-article commenting and forum handoff.