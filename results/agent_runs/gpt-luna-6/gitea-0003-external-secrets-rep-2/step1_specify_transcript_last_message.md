Created the specification and quality checklist:

- [spec.md](/data/tmp/ec2-user/agent_worktrees/gitea-0003-external-secrets-speckit-20261222-014310-802b17/specs/001-actions-external-secrets/spec.md)
- [requirements.md](/data/tmp/ec2-user/agent_worktrees/gitea-0003-external-secrets-speckit-20261222-014310-802b17/specs/001-actions-external-secrets/checklists/requirements.md)
- Feature directory recorded in [.specify/feature.json](/data/tmp/ec2-user/agent_worktrees/gitea-0003-external-secrets-speckit-20261222-014310-802b17/.specify/feature.json)

All 16 checklist items passed; no clarification markers remain. PRD open points are recorded as assumptions, including AWS Secrets Manager for the initial cloud provider and deferred version pinning. No extension hooks were configured. Prior art review included [GitLab’s external secrets guidance](https://docs.gitlab.com/ci/secrets/) and [HashiCorp’s Vault Action](https://github.com/hashicorp/vault-action).

Ready for `$speckit-plan`.