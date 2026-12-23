Completed the Spec Kit planning step for feature branch `001-service-accounts`. The checkout is currently detached at `HEAD`.

Generated:

- [plan.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0003-service-accounts-speckit-20261222-140308-828d70/specs/001-service-accounts/plan.md)
- [research.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0003-service-accounts-speckit-20261222-140308-828d70/specs/001-service-accounts/research.md)
- [data-model.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0003-service-accounts-speckit-20261222-140308-828d70/specs/001-service-accounts/data-model.md)
- [contracts/ocs-api.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0003-service-accounts-speckit-20261222-140308-828d70/specs/001-service-accounts/contracts/ocs-api.md)
- [quickstart.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0003-service-accounts-speckit-20261222-140308-828d70/specs/001-service-accounts/quickstart.md)

The plan records the repository’s constitution as an unfilled template and recommends maintainer discussion before implementation because this feature spans several subsystems. It interprets credential scope using existing app-password API scopes, not per-folder ACLs.

No extension hooks were configured. I checked the documentation for leftover template markers and ran `git diff --check`; I did not run tests.