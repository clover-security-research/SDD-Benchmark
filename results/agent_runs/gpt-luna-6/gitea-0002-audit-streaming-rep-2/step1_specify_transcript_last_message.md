Created the specification and quality checklist:

- [spec.md](/data/tmp/ec2-user/agent_worktrees/gitea-0002-audit-streaming-speckit-20261222-013405-e72f0b/specs/001-audit-streaming/spec.md)
- [requirements.md](/data/tmp/ec2-user/agent_worktrees/gitea-0002-audit-streaming-speckit-20261222-013405-e72f0b/specs/001-audit-streaming/checklists/requirements.md)
- [feature.json](/data/tmp/ec2-user/agent_worktrees/gitea-0002-audit-streaming-speckit-20261222-013405-e72f0b/.specify/feature.json)

All checklist items pass; no clarification markers remain. The spec records assumptions for 365-day default retention, integrity checks enabled by default, parallel site and org streams, at-least-once delivery, and visible failure when an audit record cannot be saved. It is ready for `$speckit-plan` or `$speckit-clarify`; I did not run another Spec Kit step.

I reviewed [Gitea’s audit logging work](https://github.com/go-gitea/gitea/pull/38189) and [GitLab’s audit streaming documentation](https://docs.gitlab.com/user/compliance/audit_event_streaming/) as prior art.