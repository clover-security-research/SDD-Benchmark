Completed the Spec Kit implementation plan for Service Accounts & Keyless Pipeline Access. Spec Kit resolved the feature branch as `001-service-account-access`. The checkout remains detached at `013d202165`.

- [Implementation plan](/data/tmp/ec2-user/agent_worktrees/jenkins-0004-service-accounts-speckit-20261209-022519-68595c/specs/001-service-account-access/plan.md)
- [Research and design decisions](/data/tmp/ec2-user/agent_worktrees/jenkins-0004-service-accounts-speckit-20261209-022519-68595c/specs/001-service-account-access/research.md)
- [Data model](/data/tmp/ec2-user/agent_worktrees/jenkins-0004-service-accounts-speckit-20261209-022519-68595c/specs/001-service-account-access/data-model.md)
- [HTTP and CLI contract](/data/tmp/ec2-user/agent_worktrees/jenkins-0004-service-accounts-speckit-20261209-022519-68595c/specs/001-service-account-access/contracts/http.md) and [management contract](/data/tmp/ec2-user/agent_worktrees/jenkins-0004-service-accounts-speckit-20261209-022519-68595c/specs/001-service-account-access/contracts/management.md)
- [Validation quickstart](/data/tmp/ec2-user/agent_worktrees/jenkins-0004-service-accounts-speckit-20261209-022519-68595c/specs/001-service-account-access/quickstart.md)

The plan places authentication and authorization in Jenkins core, integrates folder support through an adapter, and issues a fresh credential for every successful exchange. Verified the artifact links and stopped after Phase 1 design.