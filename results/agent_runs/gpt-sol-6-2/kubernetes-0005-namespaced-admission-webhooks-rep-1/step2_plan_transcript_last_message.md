Completed Phase 0 research and Phase 1 design for `001-namespaced-admission-webhooks` in the detached checkout at `d576041686e`.

- [Implementation plan](/data/tmp/ec2-user/agent_worktrees/kubernetes-0005-namespaced-admission-webhooks-speckit-20261209-065139-e09e26/specs/001-namespaced-admission-webhooks/plan.md)
- [Research decisions](/data/tmp/ec2-user/agent_worktrees/kubernetes-0005-namespaced-admission-webhooks-speckit-20261209-065139-e09e26/specs/001-namespaced-admission-webhooks/research.md)
- [Data model](/data/tmp/ec2-user/agent_worktrees/kubernetes-0005-namespaced-admission-webhooks-speckit-20261209-065139-e09e26/specs/001-namespaced-admission-webhooks/data-model.md)
- [API, CLI, and operator contracts](/data/tmp/ec2-user/agent_worktrees/kubernetes-0005-namespaced-admission-webhooks-speckit-20261209-065139-e09e26/specs/001-namespaced-admission-webhooks/contracts/interfaces.md)
- [Validation quickstart](/data/tmp/ec2-user/agent_worktrees/kubernetes-0005-namespaced-admission-webhooks-speckit-20261209-065139-e09e26/specs/001-namespaced-admission-webhooks/quickstart.md)

The plan selects a shared ResourceQuota for both kinds, reloadable operator policy for destination and credential grants, and standard alpha API enablement alongside the feature gate. The constitution is an unfilled template, so the design check used the repository’s contributor instructions. Runtime validation is deferred to implementation.