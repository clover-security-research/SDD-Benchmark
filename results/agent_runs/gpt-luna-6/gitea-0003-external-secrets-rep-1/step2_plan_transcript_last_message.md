Completed the Phase 0 and Phase 1 plan for branch `001-external-secret-backends`.

- Plan: [plan.md](/data/tmp/ec2-user/agent_worktrees/gitea-0003-external-secrets-speckit-20261222-013735-5683ab/specs/001-external-secret-backends/plan.md)
- Research: [research.md](/data/tmp/ec2-user/agent_worktrees/gitea-0003-external-secrets-speckit-20261222-013735-5683ab/specs/001-external-secret-backends/research.md)
- Data model: [data-model.md](/data/tmp/ec2-user/agent_worktrees/gitea-0003-external-secrets-speckit-20261222-013735-5683ab/specs/001-external-secret-backends/data-model.md)
- Contracts: [connection management](/data/tmp/ec2-user/agent_worktrees/gitea-0003-external-secrets-speckit-20261222-013735-5683ab/specs/001-external-secret-backends/contracts/connection-management.md) and [workflow references](/data/tmp/ec2-user/agent_worktrees/gitea-0003-external-secrets-speckit-20261222-013735-5683ab/specs/001-external-secret-backends/contracts/workflow-reference.md)
- Validation guide: [quickstart.md](/data/tmp/ec2-user/agent_worktrees/gitea-0003-external-secrets-speckit-20261222-013735-5683ab/specs/001-external-secret-backends/quickstart.md)

The plan uses job-scoped OIDC for provider access, resolves secrets before runner dispatch, and limits passthrough to revocable Vault credentials. It records that static values cannot be recalled from active jobs; active-job cancellation depends on a provider-observable revocation signal. No extension hooks were registered. I did not run tests or change application code.