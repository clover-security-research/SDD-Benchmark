Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0006-data-rooms-speckit-20261222-152833-6c23d8/specs/001-data-rooms/tasks.md).

It contains **38 tasks**: US1—6, US2—7, US3—3, US4—6, US5—5; the remaining 11 cover setup, foundation, and polish. The checklist format and sequential IDs validate, and `git diff --check` is clean. No extension hooks were registered.

Independent criteria: configure a room and verify grants; sign in visitors from two groups and verify access separation; have a bidder lead manage their team and verify inviter history; review/export activity and verify closure revokes access; reorder content and verify index exports match each user’s access.

Parallel work is identified across story tests, separate story services and UI, and activity versus webhook work once shared foundations are ready. Suggested MVP: **US1, room configuration**. The tasks also capture the maintainer decision gate for rendering, exports, webhook policy, and activity retention.