Created the specification and completed its quality checklist.

- **SPECIFY_FEATURE_DIRECTORY**: `specs/001-audit-log-streaming`
- **SPEC_FILE**: [spec.md](/data/tmp/ec2-user/agent_worktrees/gitea-0002-audit-streaming-speckit-20261222-013317-fb8db6/specs/001-audit-log-streaming/spec.md)
- **Checklist**: [requirements.md](/data/tmp/ec2-user/agent_worktrees/gitea-0002-audit-streaming-speckit-20261222-013317-fb8db6/specs/001-audit-log-streaming/checklists/requirements.md) — all items pass; no unresolved markers remain.

The open PRD decisions are recorded as assumptions. The feature pointer is saved in `.specify/feature.json`; no extension hooks were registered. The spec is ready for `$speckit-plan`.

Prior art review included [Gitea’s audit routes](https://github.com/go-gitea/gitea/blob/main/routers/web/web.go) and [GitLab’s audit streaming documentation](https://docs.gitlab.com/administration/compliance/audit_event_streaming/).