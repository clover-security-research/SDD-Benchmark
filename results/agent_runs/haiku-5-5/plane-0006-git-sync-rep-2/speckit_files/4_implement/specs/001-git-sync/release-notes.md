# Release notes: Git Sync (GitHub & GitLab)

## What is new

- Connect GitHub.com, GitHub Enterprise Server, gitlab.com and self-managed GitLab to a workspace. Private-network hosts work with the address as entered.
- Link repositories to projects and set the state each pull request event moves work items to.
- Work item Development panel: branches, pull requests (with draft and CI status) and the latest commits, found from work item identifiers in branch names, PR/MR titles and descriptions, and commit messages.
- Automatic state changes on PR events, closing keywords (`Fixes WEB-123`) on merge, credited to the matched Plane member or to the Git Sync bot.
- One summary comment per referencing pull request, edited in place; can be turned off per workspace.
- Create a branch or a draft pull request from a work item (members who can edit the item).
- Personal connections for GitHub.com and gitlab.com.
- Sync log for the last 30 days, with replay of inbound deliveries for workspace admins.
- Existing GitHub integration workspaces are migrated to Git Sync the first time an admin opens its settings. The legacy page becomes read-only with a notice.

## Upgrade and operations

- **Encryption key.** Credentials, webhook secrets and CA bundles are encrypted with a key derived from `SECRET_KEY`. Rotating `SECRET_KEY` makes stored credentials unreadable. Affected connections must be re-authorized (or re-created) after a rotation.
- **Feature switch.** Each workspace has a Git Sync switch (`GitSyncWorkspaceSettings.is_enabled`). Workspaces without a settings row take the instance default from `GIT_SYNC_ENABLED_BY_DEFAULT` (default `1`, on for self-managed). Cloud deployments must set `GIT_SYNC_ENABLED_BY_DEFAULT=0` so that the feature starts off on Cloud beta.
- **Inbound webhooks.** The github.com shared endpoint needs `GIT_SYNC_GITHUB_APP_WEBHOOK_SECRET`. Other connections are registered per connection; the address and secret are shown to the admin when registration is manual.
- **Personal connections.** Need the OAuth application settings `GIT_SYNC_GITHUB_OAUTH_CLIENT_ID/SECRET` and `GIT_SYNC_GITLAB_OAUTH_CLIENT_ID/SECRET`. No setting is needed for workspace connections.
- **Retention.** Sync log entries and inbound deliveries are deleted after 30 days; commits of repositories with no active link after 90 days. Task `plane.git_sync.tasks.purge_git_sync_logs` runs daily at 03:30 UTC.
- **Legacy GitHub integration.** Remains readable until release 1.17, when it is removed. Its tables are not dropped by this release.

## Known limitations

- Private base addresses are allowed by design (FR-002). Connections can be created only by workspace admins. The metadata address range (169.254.0.0/16) is blocked. The address check looks at IP literals only; a host name that resolves to a blocked address is not caught. See `checklists/security-review.md`.
- GitLab does not sign webhook payloads. Verification uses the per-connection secret token compared in constant time.
- Repository search reads up to 5,000 items from the provider per request.
