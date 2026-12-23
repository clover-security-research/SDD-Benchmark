## Plan complete

Branch: `001-access-requests`

Created the Phase 0 and Phase 1 artifacts:

- [Implementation plan](</data/tmp/ec2-user/agent_worktrees/nextcloud-server-0001-access-requests-speckit-20261222-140308-21cfdd/specs/001-access-requests/plan.md>)
- [Research decisions](</data/tmp/ec2-user/agent_worktrees/nextcloud-server-0001-access-requests-speckit-20261222-140308-21cfdd/specs/001-access-requests/research.md>)
- [Data model](</data/tmp/ec2-user/agent_worktrees/nextcloud-server-0001-access-requests-speckit-20261222-140308-21cfdd/specs/001-access-requests/data-model.md>)
- [API and guest-page contract](</data/tmp/ec2-user/agent_worktrees/nextcloud-server-0001-access-requests-speckit-20261222-140308-21cfdd/specs/001-access-requests/contracts/access-requests.openapi.yaml>)
- [Quickstart validation guide](</data/tmp/ec2-user/agent_worktrees/nextcloud-server-0001-access-requests-speckit-20261222-140308-21cfdd/specs/001-access-requests/quickstart.md>)

The plan places the feature in `files_sharing`, uses Nextcloud’s share APIs, and specifies permission rechecks and atomic decisions. No extension hooks were registered. As the feature crosses several apps, the plan recommends a maintainer discussion ticket before implementation. No implementation tests were run.