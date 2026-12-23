**Planning is complete** for Spec Kit branch `001-agent-pools-self-enrollment`.

Created:

- [plan.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0001-agent-self-enrollment-speckit-20261222-055756-ce439a/specs/001-agent-pools-self-enrollment/plan.md)
- [research.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0001-agent-self-enrollment-speckit-20261222-055756-ce439a/specs/001-agent-pools-self-enrollment/research.md)
- [data-model.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0001-agent-self-enrollment-speckit-20261222-055756-ce439a/specs/001-agent-pools-self-enrollment/data-model.md)
- [contracts/enrollment-api.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0001-agent-self-enrollment-speckit-20261222-055756-ce439a/specs/001-agent-pools-self-enrollment/contracts/enrollment-api.md)
- [quickstart.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0001-agent-self-enrollment-speckit-20261222-055756-ce439a/specs/001-agent-pools-self-enrollment/quickstart.md)

The plan uses Jenkins’ native inbound agents and node lifecycle, with separate pool metadata and token storage. Design choices include rejecting admission redirects and limiting enrollment JSON bodies to 64 KiB. The repository Constitution is still an unfilled template, so it provides no gates to assess. No extension hooks were configured, and no tests were run.