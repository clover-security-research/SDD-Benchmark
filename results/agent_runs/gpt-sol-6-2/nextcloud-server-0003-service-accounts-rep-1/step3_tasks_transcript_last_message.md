Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0003-service-accounts-speckit-20261209-002327-80172f/specs/001-service-accounts/tasks.md) for Service Accounts. All 45 tasks passed checklist validation for sequential IDs, story labels, and file paths. The file uses proposed paths for new files and identifies parallel test work for every story.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 — Create and delegate | 7 | Create a delegated account, verify direct and group folder access, and confirm interactive sign-in is blocked. |
| US2 — Manage credentials | 7 | Verify scoped access, both expiry reminders, renewal, rotation, and revocation. |
| US3 — Pair devices | 5 | Race for the final slot, verify the failed-attempt limit, and enroll 50 devices while rejecting the 51st. |
| US4 — Convert and retire | 5 | Preserve valid app passwords during conversion, then verify disablement, cleanup, and manager recovery. |
| US5 — Deliver replacements | 5 | Retry the same replacement, activate it on acknowledgment, and verify terminal failure, cancellation, and redacted history. |
| US6 — Scan to a personal folder | 6 | Deliver six scans to a verified recipient, preview the latest five, retrieve one, and verify access denials. |

The remaining 10 tasks cover setup, shared foundations, and release acceptance. The suggested MVP is US1 after setup and foundation.