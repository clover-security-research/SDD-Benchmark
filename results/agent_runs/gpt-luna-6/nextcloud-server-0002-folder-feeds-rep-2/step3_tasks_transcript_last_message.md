Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0002-folder-feeds-speckit-20261222-140308-f653c8/specs/001-link-import-feeds/tasks.md).

- **Total:** 60 tasks, with sequential IDs and file paths on every task.
- **By story:** US1 9; US2 9; US3 7; US4 7; US5 8; US6 5. The remaining 15 are setup, foundational, and polish tasks.
- **Independent checks:** US1 imports a permitted file and verifies naming, conflicts, and access denials. US2 verifies immediate fetches, changed-content versions, and unchanged-content behavior. US3 checks folder-wide management and permission denial. US4 checks anonymous triggers, overrides, signatures, and rate limits. US5 checks administrative limits and secret-safe records. US6 checks pause, notification, resume reassignment, and creator-deletion takeover.
- **Parallel work:** Persistence entities, isolated tests, and several story areas can proceed concurrently after shared foundations.
- **MVP scope:** US1 plus the admin enable controls in US5, since both feature switches default off.
- **Format:** All 60 task entries have checkboxes, sequential IDs, required story labels where applicable, and file paths.

No extension hooks were configured. Before implementation, follow the plan’s recommendation to discuss the cross-cutting core HTTP security change with maintainers.