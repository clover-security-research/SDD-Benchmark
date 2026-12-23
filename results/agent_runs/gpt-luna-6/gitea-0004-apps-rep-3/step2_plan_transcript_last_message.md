## Plan complete

Spec Kit selected branch `001-gitea-apps`; the checkout is currently detached at `HEAD`.

- Plan: [plan.md](/data/tmp/ec2-user/agent_worktrees/gitea-0004-apps-speckit-20261222-020729-cbb4a6/specs/001-gitea-apps/plan.md)
- Research: [research.md](/data/tmp/ec2-user/agent_worktrees/gitea-0004-apps-speckit-20261222-020729-cbb4a6/specs/001-gitea-apps/research.md)
- Data model: [data-model.md](/data/tmp/ec2-user/agent_worktrees/gitea-0004-apps-speckit-20261222-020729-cbb4a6/specs/001-gitea-apps/data-model.md)
- Validation guide: [quickstart.md](/data/tmp/ec2-user/agent_worktrees/gitea-0004-apps-speckit-20261222-020729-cbb4a6/specs/001-gitea-apps/quickstart.md)
- Contracts: [API](/data/tmp/ec2-user/agent_worktrees/gitea-0004-apps-speckit-20261222-020729-cbb4a6/specs/001-gitea-apps/contracts/api.md), [authentication](/data/tmp/ec2-user/agent_worktrees/gitea-0004-apps-speckit-20261222-020729-cbb4a6/specs/001-gitea-apps/contracts/authentication.md), and [webhooks](/data/tmp/ec2-user/agent_worktrees/gitea-0004-apps-speckit-20261222-020729-cbb4a6/specs/001-gitea-apps/contracts/webhooks.md).

The design follows GitHub App patterns for short-lived app assertions, narrowed installation credentials, and user-token authorization, while retaining Gitea’s existing OAuth behavior ([GitHub authentication guidance](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/authenticating-as-a-github-app), [user-token guidance](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-a-user-access-token-for-a-github-app)). No `tasks.md` was created; no tests were run.