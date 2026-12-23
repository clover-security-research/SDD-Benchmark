## Specification complete

- **Feature directory:** [specs/001-rulesets-push-protection](/data/tmp/ec2-user/agent_worktrees/gitea-0006-rulesets-speckit-20261222-024141-80e278/specs/001-rulesets-push-protection)
- **Spec:** [spec.md](/data/tmp/ec2-user/agent_worktrees/gitea-0006-rulesets-speckit-20261222-024141-80e278/specs/001-rulesets-push-protection/spec.md)
- **Checklist:** [requirements.md](/data/tmp/ec2-user/agent_worktrees/gitea-0006-rulesets-speckit-20261222-024141-80e278/specs/001-rulesets-push-protection/checklists/requirements.md)
- **Feature pointer:** [.specify/feature.json](/data/tmp/ec2-user/agent_worktrees/gitea-0006-rulesets-speckit-20261222-024141-80e278/.specify/feature.json)

All 16 checklist items pass; no clarification markers remain. The spec records the decisions to keep organization rulesets authoritative, defer CSV export and branch-protection conversion, start with 40 common secret patterns, and show Evaluate findings only in Rule Insights.

Prior art reviewed: [GitHub rulesets](https://docs.github.com/en/enterprise-cloud%40latest/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository), [GitHub push protection](https://docs.github.com/en/code-security/concepts/secret-security/push-protection), and [GitLab repository protection](https://docs.gitlab.com/user/project/repository/protect/).

The spec is ready for **`$speckit-plan`**.