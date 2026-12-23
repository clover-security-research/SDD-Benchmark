**Specification complete.** The feature directory is `specs/001-deployment-environments`.

- Spec: [spec.md](/data/tmp/ec2-user/agent_worktrees/gitea-0001-deployment-environments-speckit-20261222-010758-6cf3ca/specs/001-deployment-environments/spec.md)
- Quality checklist: [requirements.md](/data/tmp/ec2-user/agent_worktrees/gitea-0001-deployment-environments-speckit-20261222-010758-6cf3ca/specs/001-deployment-environments/checklists/requirements.md)
- Feature pointer: [.specify/feature.json](/data/tmp/ec2-user/agent_worktrees/gitea-0001-deployment-environments-speckit-20261222-010758-6cf3ca/.specify/feature.json)

All 16 checklist items pass; the spec has no unresolved clarification markers. Decisions such as disallowing self-approval, counting each reviewer once, and making secrets write-only are recorded as assumptions. No extension hooks were configured. The specification is ready for `$speckit-plan`.

I checked GitHub Actions and GitLab deployment guidance as prior art for protection rules and approval behavior; the GitLab default against initiator self-approval informed that assumption. [GitHub deployment environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments), [GitLab deployment approvals](https://docs.gitlab.com/ci/environments/deployment_approvals/).