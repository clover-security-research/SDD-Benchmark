Completed the `speckit-plan` step for feature branch `001-job-bundle-promotion`. The checkout is currently detached, so that branch name comes from Spec Kit setup rather than the active Git branch.

Created:

- [plan.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0003-job-promotion-speckit-20261222-063247-db041f/specs/001-job-bundle-promotion/plan.md)
- [research.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0003-job-promotion-speckit-20261222-063247-db041f/specs/001-job-bundle-promotion/research.md)
- [data-model.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0003-job-promotion-speckit-20261222-063247-db041f/specs/001-job-bundle-promotion/data-model.md)
- [quickstart.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0003-job-promotion-speckit-20261222-063247-db041f/specs/001-job-bundle-promotion/quickstart.md)
- [promotion-api.yaml](/data/tmp/ec2-user/agent_worktrees/jenkins-0003-job-promotion-speckit-20261222-063247-db041f/specs/001-job-bundle-promotion/contracts/promotion-api.yaml) and [promotion-cli.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0003-job-promotion-speckit-20261222-063247-db041f/specs/001-job-bundle-promotion/contracts/promotion-cli.md)

The plan uses Jenkins’ item and permission APIs, with a folder capability contract because concrete folders are plugin supplied. Its security choices align with the [Jenkins security guidance](https://www.jenkins.io/doc/developer/security/). The constitution file is still an unfilled template, so it provides no operative gates. No extension hooks were registered. Tests were not run; the quickstart documents planned validation scenarios.