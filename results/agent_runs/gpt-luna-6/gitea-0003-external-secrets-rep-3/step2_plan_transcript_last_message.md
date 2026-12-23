Completed the Spec Kit plan step. The setup reported target branch `001-external-secrets-actions`; the worktree itself is detached at `23836eb610`.

Generated:

- [plan.md](/data/tmp/ec2-user/agent_worktrees/gitea-0003-external-secrets-speckit-20261222-014335-ec8bfe/specs/001-external-secrets-actions/plan.md)
- [research.md](/data/tmp/ec2-user/agent_worktrees/gitea-0003-external-secrets-speckit-20261222-014335-ec8bfe/specs/001-external-secrets-actions/research.md)
- [data-model.md](/data/tmp/ec2-user/agent_worktrees/gitea-0003-external-secrets-speckit-20261222-014335-ec8bfe/specs/001-external-secrets-actions/data-model.md)
- [quickstart.md](/data/tmp/ec2-user/agent_worktrees/gitea-0003-external-secrets-speckit-20261222-014335-ec8bfe/specs/001-external-secrets-actions/quickstart.md)
- [Organization API contract](/data/tmp/ec2-user/agent_worktrees/gitea-0003-external-secrets-speckit-20261222-014335-ec8bfe/specs/001-external-secrets-actions/contracts/organization-connections.yaml) and [workflow contract](/data/tmp/ec2-user/agent_worktrees/gitea-0003-external-secrets-speckit-20261222-014335-ec8bfe/specs/001-external-secrets-actions/contracts/workflow-declarations.md)

The plan uses Gitea’s Actions OIDC, task assembly, audit, and egress patterns, informed by [GitHub Actions secrets](https://docs.github.com/en/actions/concepts/security/secrets), [GitLab external secrets](https://docs.gitlab.com/ci/secrets/), [Vault JWT authentication](https://developer.hashicorp.com/vault/docs/auth/jwt), and [AWS web identity federation](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRoleWithWebIdentity.html).

I ran `make help`. No tests or lint were run for this documentation-only step. The API contract YAML could not be parser-validated because no YAML parser is installed. No `tasks.md` was created.