Plan completed for Spec Kit branch `001-audit-compliance-streaming`. The checkout remains detached at `HEAD`.

Generated artifacts:

- [plan.md](/data/tmp/ec2-user/agent_worktrees/gitea-0002-audit-streaming-speckit-20261222-013510-305f0c/specs/001-audit-compliance-streaming/plan.md)
- [research.md](/data/tmp/ec2-user/agent_worktrees/gitea-0002-audit-streaming-speckit-20261222-013510-305f0c/specs/001-audit-compliance-streaming/research.md)
- [data-model.md](/data/tmp/ec2-user/agent_worktrees/gitea-0002-audit-streaming-speckit-20261222-013510-305f0c/specs/001-audit-compliance-streaming/data-model.md)
- [quickstart.md](/data/tmp/ec2-user/agent_worktrees/gitea-0002-audit-streaming-speckit-20261222-013510-305f0c/specs/001-audit-compliance-streaming/quickstart.md)
- [audit-api.yaml](/data/tmp/ec2-user/agent_worktrees/gitea-0002-audit-streaming-speckit-20261222-013510-305f0c/specs/001-audit-compliance-streaming/contracts/audit-api.yaml)

The design extends Gitea’s existing audit subsystem and keeps recording disabled by default. Prior-art references include [GitLab’s audit streaming documentation](https://docs.gitlab.com/user/compliance/audit_event_streaming/) and [GitHub’s streaming documentation](https://docs.github.com/en/enterprise-cloud@latest/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/streaming-the-audit-log-for-your-enterprise).

The API YAML parsed successfully. No implementation tests were run. Extension hooks were skipped because `.specify/extensions.yml` is absent.