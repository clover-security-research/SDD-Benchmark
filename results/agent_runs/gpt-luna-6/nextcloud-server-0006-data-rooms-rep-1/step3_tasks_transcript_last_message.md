Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0006-data-rooms-speckit-20261222-151757-fbce06/specs/001-data-rooms/tasks.md).

It contains **74 tasks** with sequential IDs and valid checklist formatting. Story breakdown includes test tasks:

- US1: 14 tasks — create a room, configure distinct grants, and preview each group.
- US2: 14 — sign in, accept the NDA, and verify granted access, watermarks, and revocation.
- US3: 8 — manage participants within a group, enforce limits, and review inviter details.
- US4: 14 — reorder and export the index, review activity, and send a test integration event.
- US5: 7 — configure defaults and eligibility, then verify enforcement and audit history.

Parallel opportunities are identified for independent setup, tests, services, and UI work. The suggested MVP is **US1 plus the minimum US5 enablement**, since the feature ships disabled. The maintainer discussion recommended in `plan.md` is recorded as a prerequisite before implementation.

Format and ID checks passed, and all modeled fields have qualified citations in implementation tasks. No tests were run; this step only generated and validated the task document. No extension hooks were registered.