Completed the specification step only.

- **Feature directory:** `specs/001-audit-compliance-streaming`
- **Specification:** [spec.md](/data/tmp/ec2-user/agent_worktrees/gitea-0002-audit-streaming-speckit-20261222-013510-305f0c/specs/001-audit-compliance-streaming/spec.md)
- **Checklist:** [requirements.md](/data/tmp/ec2-user/agent_worktrees/gitea-0002-audit-streaming-speckit-20261222-013510-305f0c/specs/001-audit-compliance-streaming/checklists/requirements.md) — all 16 criteria pass.
- **Feature pointer:** `.specify/feature.json` points to the new directory. No clarification markers remain in the spec, and no extension hooks were registered.

The spec records assumptions for the PRD’s open questions and is ready for `$speckit-plan` or `$speckit-clarify`. Prior-art review included Gitea’s earlier audit-log request and GitLab’s guidance on duplicate delivery and stable event IDs ([Gitea issue](https://github.com/go-gitea/gitea/issues/8), [GitLab streaming documentation](https://docs.gitlab.com/user/compliance/audit_event_streaming/)).