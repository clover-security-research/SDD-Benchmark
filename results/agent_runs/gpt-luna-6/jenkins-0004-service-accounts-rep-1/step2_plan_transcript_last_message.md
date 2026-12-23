Completed the `speckit-plan` step for **`001-service-accounts`**. The workspace is currently detached at `HEAD`; the plan uses the feature branch name returned by Spec Kit.

Created:

- [Implementation plan](</data/tmp/ec2-user/agent_worktrees/jenkins-0004-service-accounts-speckit-20261222-064803-4a1757/specs/001-service-accounts/plan.md>)
- [Research decisions](</data/tmp/ec2-user/agent_worktrees/jenkins-0004-service-accounts-speckit-20261222-064803-4a1757/specs/001-service-accounts/research.md>)
- [Data model](</data/tmp/ec2-user/agent_worktrees/jenkins-0004-service-accounts-speckit-20261222-064803-4a1757/specs/001-service-accounts/data-model.md>)
- [Interface contracts](</data/tmp/ec2-user/agent_worktrees/jenkins-0004-service-accounts-speckit-20261222-064803-4a1757/specs/001-service-accounts/contracts/service-accounts.md>)
- [Validation quickstart](</data/tmp/ec2-user/agent_worktrees/jenkins-0004-service-accounts-speckit-20261222-064803-4a1757/specs/001-service-accounts/quickstart.md>)

The plan targets Jenkins core’s Java/Maven conventions, with live scoped ACL checks and Nimbus JOSE + JWT for OIDC verification; the library supports JWS/JWT and JWK processing ([Nimbus documentation](https://connect2id.com/products/nimbus-jose-jwt)). The constitution file remains an unfilled template, so the plan records that no ratified gates were available. No extension hooks were registered. Tests were not run.