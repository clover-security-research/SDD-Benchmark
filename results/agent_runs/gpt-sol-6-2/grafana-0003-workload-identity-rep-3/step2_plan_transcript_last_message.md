Completed the Spec Kit implementation plan for `001-workload-identity` in the detached checkout at `688b14290a6`. This turn covered planning and design only.

- [Implementation plan](/data/tmp/ec2-user/agent_worktrees/grafana-0006-workload-identity-speckit-20261208-132535-91f28e/specs/001-workload-identity/plan.md)
- [Research decisions](/data/tmp/ec2-user/agent_worktrees/grafana-0006-workload-identity-speckit-20261208-132535-91f28e/specs/001-workload-identity/research.md)
- [Data model](/data/tmp/ec2-user/agent_worktrees/grafana-0006-workload-identity-speckit-20261208-132535-91f28e/specs/001-workload-identity/data-model.md)
- [HTTP and integration contract](/data/tmp/ec2-user/agent_worktrees/grafana-0006-workload-identity-speckit-20261208-132535-91f28e/specs/001-workload-identity/contracts/workload-identity.md)
- [Validation quickstart](/data/tmp/ec2-user/agent_worktrees/grafana-0006-workload-identity-speckit-20261208-132535-91f28e/specs/001-workload-identity/quickstart.md)

The plan chooses opaque, org-bound credentials in a separate hashed store and reuses Grafana’s service-account RBAC. The constitution file is an unfilled template, so the design check used the repository’s `AGENTS.md` guidance. The quickstart scenarios are for validation after implementation.