Completed the Spec Kit implementation plan for Gitea Apps. Spec Kit resolved the feature identifier as `001-gitea-apps`, and the checkout remains at detached HEAD.

- [Implementation plan](/data/tmp/ec2-user/agent_worktrees/gitea-0011-apps-speckit-20261208-132535-e56320/specs/001-gitea-apps/plan.md)
- [Research and design decisions](/data/tmp/ec2-user/agent_worktrees/gitea-0011-apps-speckit-20261208-132535-e56320/specs/001-gitea-apps/research.md)
- [Data model](/data/tmp/ec2-user/agent_worktrees/gitea-0011-apps-speckit-20261208-132535-e56320/specs/001-gitea-apps/data-model.md)
- [Interface contracts](/data/tmp/ec2-user/agent_worktrees/gitea-0011-apps-speckit-20261208-132535-e56320/specs/001-gitea-apps/contracts/interfaces.md)
- [Validation guide](/data/tmp/ec2-user/agent_worktrees/gitea-0011-apps-speckit-20261208-132535-e56320/specs/001-gitea-apps/quickstart.md)

The plan adopts a shared authorization policy across REST, Git over HTTP, LFS and packages. It requires package operations to resolve to an authorized repository and checks webhook eligibility again before dispatch. The constitution is an unfilled template, so I used the repository’s contribution guides for the design checks.

Verified the artifacts and local links. This step produced planning documents only.