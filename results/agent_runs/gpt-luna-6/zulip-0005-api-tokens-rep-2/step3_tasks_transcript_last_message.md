Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/zulip-0005-api-tokens-speckit-20261222-205418-69e3d1/specs/001-api-tokens-connected-apps/tasks.md).

**Task count:** 41 total — US1: 8, US2: 7, US3: 7, US5: 6, US4: 5, plus 8 setup, foundational, and polish tasks.

**Independent test criteria:**

- **US1:** Verify one-time secret display, permitted versus denied access, channel and DM limits, current permissions, expiry, and token limits.
- **US2:** Verify request updates, approval routing, 24-hour expiry, and one-time credential claim.
- **US3:** Verify approval decisions, organization inventory, activity visibility, and revocation or disconnect.
- **US5:** Verify legacy API-key compatibility, token invalidation after account security changes, notices, and administrator discovery.
- **US4:** Verify scheduled rotation, the 24-hour overlap, signed delivery, retry limits, and expiry behavior.

Parallel opportunities are identified for independent story test work. The suggested MVP is US1 after setup and foundational work. Checklist validation found 41 unique sequential IDs, no format errors, and a file path in every task. No extension hooks were registered. I did not run implementation tests as part of this task-generation step.