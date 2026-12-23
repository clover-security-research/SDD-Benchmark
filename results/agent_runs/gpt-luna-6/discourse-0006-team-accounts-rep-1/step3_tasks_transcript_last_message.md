Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/discourse-0006-team-accounts-speckit-20261222-005840-022bc7/specs/001-team-accounts/tasks.md).

It contains **26 tasks**: US1: 7, US2: 2, US3: 2, US4: 3, US5: 4, US6: 2. The remaining 6 cover setup, foundational work, and cross-cutting cleanup. No extension hooks were registered. Test-writing tasks were omitted because the spec doesn’t explicitly request them.

**Independent test criteria**

- **US1:** Convert an existing account; verify its identity is retained, authorized members can post as the team, and nonmembers cannot.
- **US2:** Change membership, ownership, categories, and review policy; verify access and settings update and duplicate group associations are rejected.
- **US3:** Verify writer submissions queue, manager submissions and published-post edits are immediate, and queued posts can be approved or rejected.
- **US4:** Verify a manager can switch and return, a writer cannot switch, and session history identifies the manager.
- **US5:** Verify shared notification read state, email routing, and attribution visibility follow group permissions.
- **US6:** Verify staff reversion ends team access while preserving account history and leaving the account passwordless.

Parallel work is identified for setup, parts of US1, US2, US4, and US5. US3 and US6 have required sequential steps. **Suggested MVP:** US1 after Setup and Foundational.

Format validation passed: task IDs are sequential, all 26 tasks use the checklist format, story tasks have story labels, and each task names file paths.