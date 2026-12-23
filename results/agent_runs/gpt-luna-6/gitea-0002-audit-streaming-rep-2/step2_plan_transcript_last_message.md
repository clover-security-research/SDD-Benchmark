Completed the Spec Kit planning step for feature branch `001-audit-streaming`. The checkout is currently detached, so I left its branch state unchanged.

Created:

- [plan.md](/data/tmp/ec2-user/agent_worktrees/gitea-0002-audit-streaming-speckit-20261222-013405-e72f0b/specs/001-audit-streaming/plan.md)
- [research.md](/data/tmp/ec2-user/agent_worktrees/gitea-0002-audit-streaming-speckit-20261222-013405-e72f0b/specs/001-audit-streaming/research.md)
- [data-model.md](/data/tmp/ec2-user/agent_worktrees/gitea-0002-audit-streaming-speckit-20261222-013405-e72f0b/specs/001-audit-streaming/data-model.md)
- [quickstart.md](/data/tmp/ec2-user/agent_worktrees/gitea-0002-audit-streaming-speckit-20261222-013405-e72f0b/specs/001-audit-streaming/quickstart.md)
- [audit-api.md](/data/tmp/ec2-user/agent_worktrees/gitea-0002-audit-streaming-speckit-20261222-013405-e72f0b/specs/001-audit-streaming/contracts/audit-api.md)
- [audit-stream.md](/data/tmp/ec2-user/agent_worktrees/gitea-0002-audit-streaming-speckit-20261222-013405-e72f0b/specs/001-audit-streaming/contracts/audit-stream.md)

The design extends Gitea’s existing audit system with durable recording, an asynchronous delivery outbox, scoped APIs, retention holds, redaction, and integrity evidence. It draws on [GitLab](https://docs.gitlab.com/administration/compliance/audit_event_streaming/) and [GitHub](https://docs.github.com/en/enterprise-server@3.22/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/streaming-the-audit-log-for-your-enterprise) streaming guidance and [RFC 5424](https://www.rfc-editor.org/rfc/rfc5424.html) for syslog.

No `tasks.md` was created; that belongs to the separate Spec Kit tasks step. No extension hooks file was present. I did not run tests or change implementation code.