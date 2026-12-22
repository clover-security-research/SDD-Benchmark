# Contract: UI surfaces (`apps/web`, `apps/admin`)

Every string comes from the `git-sync` i18n namespace (`packages/i18n/src/locales/<lang>/git-sync.json`). Every surface is hidden when `workspace.git_sync_enabled` is false.

| Surface | Route / mount point | Visible to | Contents |
|---|---|---|---|
| Git Sync settings | `/:workspaceSlug/settings/integrations/git-sync` (card on the existing Integrations page links here) | WM sees the reduced list; WA can manage | Connection list (FR-009 columns); *Add connection* modal (provider → host kind → credentials → CA bundle → *Test connection* panel with the per-check status, HTTP code, ms and excerpt → Save → **secret-shown-once** dialog with copy buttons and a "registered automatically" or "add manually" message); credential fields show "Set · Replace"; summary-comment toggle; default state mappings |
| Sync log | `/:workspaceSlug/settings/integrations/git-sync/logs` | WA, or PA (filtered) | Table modelled on the webhook log (`components/web-hooks`): time, direction, event/method, repository, result, status, duration; detail drawer with redacted headers and body; *Replay* button (WA) |
| Project Git Sync | `/:workspaceSlug/settings/projects/:projectId/git-sync` | Project members read; PA edits | Linked repositories (connection, access owner, status badge), *Link repository* modal (connection picker limited to usable connections → searchable browser with a "narrow your search" notice at 5,000), state-mapping form (5 events × project states, each optional), "full details in public repositories" toggle with a warning |
| Profile → Connections | `/settings/profile/connections` (new `PROFILE_SETTINGS_TABS` entry) | Self | Personal connections per workspace; *Connect GitHub/GitLab* (OAuth) or a token for self-managed hosts; delete; status |
| Development panel | Work-item detail sidebar group (`components/issues/issue-detail/sidebar.tsx`) and peek view | VIEW | Branches, PRs/MRs (state badge, **Draft** label, CI icon), 20 latest commits with "+N more" text; external links open in a new tab with `rel="noopener noreferrer"` |
| Actions | Same panel header | EDIT, with at least one active link | *Create branch* (repository picker when there are several links), *Open draft PR*; errors appear as a toast with the provider message (redacted) |
| Activity | Existing activity list | VIEW | "{actor} moved {ID} to {State} via #482" with a Git Sync origin icon and link |
| Legacy GitHub page | `components/integration/github/*` | WA | Read-only banner: "This integration has moved to Git Sync" + link; inputs disabled |
| Instance admin | `apps/admin` `/git-sync` | Instance admins | GitHub App credentials, GitLab OAuth app, default enablement, network allowances (with the inherited webhook allowances listed read-only) |
