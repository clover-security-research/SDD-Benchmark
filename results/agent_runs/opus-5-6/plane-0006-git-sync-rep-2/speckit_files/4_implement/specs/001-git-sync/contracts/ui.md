# Contract: User interface

Built from `@makeplane/propel` and `@plane/blocks`. All text goes through `packages/i18n` (`git-sync.json`, same keys in every locale, using the `translate` skill). Provider text is rendered as plain text.

| Place | Route or component | Who | Content |
|---|---|---|---|
| Workspace settings → Git Sync | `/:workspaceSlug/settings/git-sync` | Admin; Member read-only | Connections, defaults, comment switch |
| … → Accounts | `/:workspaceSlug/settings/git-sync/accounts` | Admin | Suggested mappings, bulk confirm |
| … → Sync log | `/:workspaceSlug/settings/git-sync/log` | Admin | Filters, detail drawer, replay |
| Project settings → Git Sync | `/:workspaceSlug/settings/projects/:projectId/git-sync` | Project Admin | Links, mappings, options, project log |
| Profile settings → Git accounts | `/settings/profile/git-accounts` | Member and above | Workspace selector, connect, share, remove |
| Work item | Development section in `components/issues/issue-detail-widgets/` | Anyone who can view the item | Panel; actions for Members and Admins |
| Activity feed | `issue-activity/activity/actions/state.tsx` | same | "… moved WEB-123 to Done via !482"; for the bot, also the provider account |
| Old integrations page | `/:workspaceSlug/settings/integrations` | Admin | Read-only banner linking to Git Sync, until 1.17 |
| God-mode → Git Sync | `/god-mode/git-sync` | Instance admin | GitHub App, GitLab OAuth, permitted hosts, per-workspace switch |

## Text that must be shown before saving

| When | Must say |
|---|---|
| Choosing repository access | Project admins can link these repositories, and any member who creates a project is a project admin (FR-014) |
| Unencrypted HTTP | Credentials will be sent unencrypted (FR-009) |
| Linking | Project members and guests will see branch, PR and commit titles on items they can view; item details may be shown to people who can read the repository (FR-024) |
| Allowing public details | Exactly who can read them, by current visibility (FR-048) |
| Sharing a personal repository | Project admins can link it; its activity becomes visible in linked projects; branches, PRs and comments are created from this account. For GitLab: the access granted covers the whole account (FR-019) |
| Branch or PR in a non-private repository | The exact text, editable, marked as public (FR-055) |

## Behaviour

- Secret inputs are never pre-filled; they show "Saved" and offer "Replace".
- A generated webhook secret appears once, with a copy button.
- *Create branch* is one click in a private repository when the project has one link, otherwise it opens the dialog.
- The panel polls every 5 s while visible and focused, otherwise every 60 s.
- Links that need attention say why and who can fix it.
