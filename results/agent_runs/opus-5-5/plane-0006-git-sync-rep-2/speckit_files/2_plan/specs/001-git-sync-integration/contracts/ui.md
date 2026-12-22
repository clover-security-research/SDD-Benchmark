# Contract: User Interface Surfaces

**Feature**: `001-git-sync-integration` | Covers user stories 1–9 | API: [app-api.md](./app-api.md)

All surfaces are hidden when `workspace.git_sync_enabled` is false. Strings come from `packages/i18n` (new keys under a `git_sync` group in every locale; `en` is the source). Primitives from `@makeplane/propel`, composites from `@plane/blocks`.

| Surface | Route / location (apps/web unless noted) | Visible to | Key elements |
|---|---|---|---|
| Git Sync settings — Connections | `/:workspaceSlug/settings/integrations/git-sync` (card added to existing Integrations page) | WM read; WA edit | Connection list (provider, account, base URL, connected by, status badge); "Add connection" (GitHub.com install button / GHES form / GitLab form with base URL, token, group path, CA bundle upload); **Test connection** result table (per check: status, elapsed, excerpt, error kind + hint); webhook URL + one-time secret modal with copy + "I've stored it" confirm; rotate / replace credential (write-only fields with "Set" indicator); repository scope; summary comment toggle; default mappings; legacy migration banner/report |
| Git Sync — Log | `/:workspaceSlug/settings/integrations/git-sync/log` | WA (all), PA (own projects) | Filter by direction/result/connection/project; detail drawer with redacted headers/body/payload; **Replay** (WA) |
| Project Git Sync | `/:workspaceSlug/settings/projects/:projectId/git-sync` | project members read; PA edit | Linked repositories list (repository, via connection + kind, status incl. "Needs a new connection"); **Link repository** modal (connection picker — others' personal connections shown disabled with "connected by"; searchable repository browser); per-link mapping selects for the 5 events (invalid/deleted state flagged); "Show details on public repo" toggle with warning confirm; "Hide draft PRs" |
| Development panel | Work item detail sidebar + peek overview (`components/issues/issue-detail/development/`) | VI | Sections Branches / Pull requests (title, #, author, state, Draft badge, CI icon) / Commits (latest 20; Git author labeled "reported by Git"); external links open provider; **Create branch** & **Open draft PR** (ED only; repo chooser when several links; "Performed as @login" note for personal links; "Branch exists – use it?" dialog; error toast) |
| Activity | Work item activity feed | VI | Git Sync origin rows: "<actor> moved WEB-123 to Done via !482" linking to the PR/commit; bot shown as "Git Sync" with provider login |
| Profile → Connections | `/settings/profile/connections` (new tab in `[profileTabId]`) | self | Per workspace: connect GitHub / GitLab (OAuth), list own connections, disconnect |
| Legacy GitHub page | existing `components/integration/github` | WA | Read-only with banner linking to Git Sync |
| God-mode Git Sync | `apps/admin` `/git-sync` (sidebar entry) | instance admins | GitHub App (id, slug, private key, webhook secret), GitHub OAuth client, GitLab OAuth app, allowed private networks/hosts (self-managed only) with validation messages; the shared github.com webhook URL to paste into the App |

Error copy requirements: destination refused → "This address isn't allowed for this Plane instance. An instance admin can allow private Git hosts in God mode → Git Sync." (shown with the "how to" link on self-managed only).
