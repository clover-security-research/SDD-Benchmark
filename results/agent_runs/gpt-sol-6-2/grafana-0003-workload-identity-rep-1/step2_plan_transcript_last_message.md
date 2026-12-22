Completed the Spec Kit implementation plan for Workload Identity for Service Accounts. Spec Kit identified the feature as `001-workload-identity`. The Git checkout is detached.

- [Implementation plan](/data/tmp/ec2-user/agent_worktrees/grafana-0006-workload-identity-speckit-20261208-132535-faadb7/specs/001-workload-identity/plan.md)
- [Research decisions](/data/tmp/ec2-user/agent_worktrees/grafana-0006-workload-identity-speckit-20261208-132535-faadb7/specs/001-workload-identity/research.md)
- [Data model](/data/tmp/ec2-user/agent_worktrees/grafana-0006-workload-identity-speckit-20261208-132535-faadb7/specs/001-workload-identity/data-model.md)
- [HTTP and UI contracts](/data/tmp/ec2-user/agent_worktrees/grafana-0006-workload-identity-speckit-20261208-132535-faadb7/specs/001-workload-identity/contracts/workload-identity.md)
- [Validation quickstart](/data/tmp/ec2-user/agent_worktrees/grafana-0006-workload-identity-speckit-20261208-132535-faadb7/specs/001-workload-identity/quickstart.md)

The plan uses Grafana’s scoped service-account Admin permission for policy changes and checks, with local credential verification to keep database lookups off the authentication path. The constitution is an unfilled template, so the plan records its checks against the repository’s `AGENTS.md` guidance.

Verified artifact links and quickstart shell syntax. Runtime validation belongs to the implementation step.