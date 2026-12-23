Completed the planning step for Spec Kit branch `001-plugin-hub`. The checkout itself is currently detached at `HEAD`.

Created:

- [plan.md](/data/tmp/ec2-user/agent_worktrees/grafana-0001-nightmare-plugin-hub-speckit-20261222-025712-f19e43/specs/001-plugin-hub/plan.md)
- [research.md](/data/tmp/ec2-user/agent_worktrees/grafana-0001-nightmare-plugin-hub-speckit-20261222-025712-f19e43/specs/001-plugin-hub/research.md)
- [data-model.md](/data/tmp/ec2-user/agent_worktrees/grafana-0001-nightmare-plugin-hub-speckit-20261222-025712-f19e43/specs/001-plugin-hub/data-model.md)
- [Plugin Hub API contract](/data/tmp/ec2-user/agent_worktrees/grafana-0001-nightmare-plugin-hub-speckit-20261222-025712-f19e43/specs/001-plugin-hub/contracts/plugin-hub-api.md)
- [quickstart.md](/data/tmp/ec2-user/agent_worktrees/grafana-0001-nightmare-plugin-hub-speckit-20261222-025712-f19e43/specs/001-plugin-hub/quickstart.md)

The design keeps account-wide catalog and fleet state in the platform control plane, while Grafana handles stack installation and trust enforcement through its existing plugin lifecycle. No extension hooks were configured. I did not run tests; this step created planning documents only.