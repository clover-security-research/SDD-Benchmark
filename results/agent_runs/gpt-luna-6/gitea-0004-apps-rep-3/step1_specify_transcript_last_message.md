**Specification complete**

- `SPECIFY_FEATURE_DIRECTORY`: `specs/001-gitea-apps`
- `SPEC_FILE`: [spec.md](/data/tmp/ec2-user/agent_worktrees/gitea-0004-apps-speckit-20261222-020729-cbb4a6/specs/001-gitea-apps/spec.md)
- Checklist: [requirements.md](/data/tmp/ec2-user/agent_worktrees/gitea-0004-apps-speckit-20261222-020729-cbb4a6/specs/001-gitea-apps/checklists/requirements.md) — all items pass.
- Recorded the feature path in `.specify/feature.json`. The specification has 30 testable functional requirements and no clarification markers.
- Ready for `$speckit-plan`; no extension hooks were configured.

Prior art review confirmed GitHub App credentials can be limited by repository and permission and expire after one hour; GitHub also documents installation suspension. GitLab documents non-billable bot identities for group access tokens. [GitHub token guidance](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app), [GitHub suspension guidance](https://docs.github.com/en/apps/maintaining-github-apps/suspending-a-github-app-installation), [GitLab group access tokens](https://docs.gitlab.com/user/group/settings/group_access_tokens/).