Completed the Spec Kit planning step for `001-data-rooms`. The checkout is currently detached at `HEAD`.

Created:

- [Implementation plan](</data/tmp/ec2-user/agent_worktrees/nextcloud-server-0006-data-rooms-speckit-20261222-151757-fbce06/specs/001-data-rooms/plan.md>)
- [Research decisions](</data/tmp/ec2-user/agent_worktrees/nextcloud-server-0006-data-rooms-speckit-20261222-151757-fbce06/specs/001-data-rooms/research.md>)
- [Data model](</data/tmp/ec2-user/agent_worktrees/nextcloud-server-0006-data-rooms-speckit-20261222-151757-fbce06/specs/001-data-rooms/data-model.md>)
- [HTTP API contract](</data/tmp/ec2-user/agent_worktrees/nextcloud-server-0006-data-rooms-speckit-20261222-151757-fbce06/specs/001-data-rooms/contracts/http-api.md>)
- [Validation guide](</data/tmp/ec2-user/agent_worktrees/nextcloud-server-0006-data-rooms-speckit-20261222-151757-fbce06/specs/001-data-rooms/quickstart.md>)

The plan proposes a dedicated `apps/data_rooms` app with centralized visitor authorization and app-owned rendering and export paths. The repository constitution is still an unfilled template, and no extension hooks were registered. Because the feature spans several subsystems, the plan recommends a maintainer discussion ticket before implementation.

I did not run tests or create `tasks.md`; the validation guide records the planned checks for a later step.