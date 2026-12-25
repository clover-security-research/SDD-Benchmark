# Contract: User interface

Screens, where they live, who sees them, and the states each must handle. Strings go in `packages/i18n/src/locales/<lang>/integration.json` under a new `git_sync` key (every locale, `en` as source; use the `translate` skill and `pnpm --filter=@plane/i18n sync:check`). Primitives come from `@makeplane/propel`; composite pieces from `@plane/blocks`.

Every screen is hidden when the workspace payload has `git_sync_enabled: false`; the server enforces the same independently.

| Screen | Route / location | Visible to | Requirement |
|---|---|---|---|
| Git Sync settings (connections, summary-comment switch, default mappings) | `/:workspaceSlug/settings/integrations/git-sync` → `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/git-sync/page.tsx`; entry added to `WORKSPACE_SETTINGS` in `packages/constants/src/settings/workspace.ts` | WS admin (edit); WS member (read-only list) | US1, FR-012, FR-046 |
| Add / edit connection modal | same page | WS admin | US1 |
| Sync log | `…/integrations/git-sync/log` | WS admin | US8 |
| Legacy integrations page banner | existing `…/settings/(workspace)/integrations/page.tsx` | WS admin | FR-058 |
| Project Git Sync (links, mappings, project log) | `/:workspaceSlug/settings/projects/:projectId/git-sync`; entry in `packages/constants/src/settings/project.ts` | project admin | US2, US4, FR-052 |
| Profile → Connections | `/settings/profile/connections`; entry in `packages/constants/src/settings/profile.ts` | every user, per workspace they belong to | US7 |
| Development panel + actions | work-item detail: new collapsible in `apps/web/components/issues/issue-detail-widgets/` (also shown in peek view) | anyone who can view the item; actions for editors | US3, US6 |
| Activity entry | `apps/web/components/issues/issue-detail/issue-activity/` | item viewers | FR-042 |
| Instance → Git Sync | `apps/admin/app/(all)/(dashboard)/git-sync/page.tsx` | instance admin | FR-004, FR-055, FR-056 |

## Behaviour the UI must guarantee

**Add connection**
- Provider picker → provider-specific form. Secret inputs are `type="password"`, never pre-filled, and cleared from component state after submit.
- A `http://` base URL reveals a warning and a required checkbox; such connections carry an "Unencrypted" badge in every listing (FR-005).
- *Test connection* shows, per check, status, duration and the excerpt in a `<pre>` rendered as text.
- `destination_not_allowed` shows the explanation and what to ask the instance admin (FR-004).
- After save: webhook URL and secret with copy buttons and the notice "This secret will not be shown again"; closing the modal drops it from memory. The store never persists it.
- Editing the base URL blanks and requires the credential fields (FR-010).

**Connections list**: provider, account, base URL, connected by, status badge; `needs_reauth` shows whom to ask (connected-by / owner name). Members see only what `GET connections/` returns.

**Link repository**: connection picker (usable connections only, personal ones labelled with the owner's name) → debounced search → link. Each link row: repository, connection, flags (`needs_connection`, `mapping_error`, public), mappings editor limited to this project's states, and the "show full details on public repository" switch behind a confirmation that states the details become publicly visible (FR-044).

**Development panel**
- Sections Branches / Pull requests / Commits; draft PRs labelled "Draft"; CI status icon; commits capped at 20 with "20 of N".
- All provider-originated text is rendered as text nodes. Links are rendered only when the API returned a non-empty `url`, with `target="_blank" rel="noopener noreferrer"`. No provider avatars or images are loaded (FR-033).
- *Create branch* / *Open draft PR* shown when `actions.can_*`; with several repositories a picker opens first (US6). Errors surface as toasts with the API's message.
- Not rendered in `apps/space` (published views) — no code is added there (FR-032).

**Profile → Connections**
- *Connect GitHub / GitLab* per workspace and host → full-page redirect to the code host.
- A connected account shows the code-host login and "Used only to credit your Git activity to you".
- *Share with workspace* opens a dialog listing exactly what sharing permits (others can list repositories this account can see, link them, and cause branches, PRs and comments to be created under your code-host identity), requires a checkbox, then redirects for the second authorization. *Stop sharing* is one click (FR-016).

**Sync log**: filter by kind / connection / repository / status; detail drawer with payload (JSON viewer, text only) or outbound call; *Replay* on deliveries. Project admins get the reduced table in project settings.

**Instance → Git Sync**: GitHub App and OAuth app fields (secret fields show "Configured" rather than a value); trusted hosts / networks editors with inline validation; per-workspace enable switch on the existing workspace list; hidden notice on cloud builds that private destinations are never allowed.

## Frontend structure

| Concern | Location |
|---|---|
| Types | `packages/types/src/git-sync.ts` (exported from `index.ts`) |
| Constants (providers, triggers, statuses) | `packages/constants/src/git-sync.ts` |
| Service | `apps/web/services/git-sync.service.ts` (extends `APIService`) |
| Store | `apps/web/store/git-sync/{connection,link,development,log}.store.ts`, registered in `root.store.ts`; hook `apps/web/hooks/store/use-git-sync.ts` |
| Components | `apps/web/components/git-sync/{connections,links,development,log,profile}/` |
| Admin | `apps/admin/app/(all)/(dashboard)/git-sync/`, reusing the existing instance-configuration store and form components |

New `.ts` / `.tsx` / `.py` files carry the `COPYRIGHT.txt` header.
