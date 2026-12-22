# Contract: Settings UI, Welcome Link and Emails

Client code follows the repo conventions: React functional components with hooks, MobX stores in `app/stores/`, styled-components, `observer` components with stable props, translated strings via `useTranslation` (extracted automatically, US English, full sentences). See [admin-api.md](./admin-api.md) for the endpoints each screen calls.

## Settings navigation

- New entry **Directory sync** in `app/hooks/useSettingsConfig.ts`, group "Workspace", path `settingsPath("directory-sync")`, lazy-loaded scene `app/scenes/Settings/DirectorySync.tsx`.
- Visible when `env.DIRECTORY_SYNC_ENABLED` and `can.manageDirectorySync` on the team (Admin, or Manager per FR-002). Hidden entirely otherwise (FR-001). Managers who are not admins see this entry and their personal settings only (US3-7).

## Directory sync scene (`app/scenes/Settings/DirectorySync.tsx`)

Tabs (accessible `role="tablist"`), each a component in `app/scenes/Settings/components/DirectorySync/`:

| Tab | Content | Requirements |
|---|---|---|
| **Overview** | Toggle "Directory sync" (Admin only; Managers see status). Stat tiles: people provisioned, groups, last request (relative time), errors in last 24 hours. Issues list (e.g. "<name> kept the Admin role because they are the last admin."). | FR-001, FR-006, US4-7 |
| **Connection** | IdP picker (Okta, Microsoft Entra ID, JumpCloud, OneLogin, Other) with IdP-specific setup help. Base URL with copy button. Token status (last 4, created at, previous token expiry). **Generate token** / **Rotate token** with confirm dialog; the resulting dialog shows token and base URL once, each with `CopyButton`, warning "Copy the token now. You won’t be able to see it again." Disabled with explanation for Managers while "Directory may assign Admin" is on. | FR-003, FR-024, US3-3/4 |
| **Roles** | Default role select (Admin option shown only to admins and only when admin assignment is on). "Directory may assign Admin" switch (Admin only). Mapping table: directory group picker → role select, add/remove rows, one **Save** that calls `directorySync.updateRoleMappings`. Admin option disabled for Managers. | FR-020 – FR-024 |
| **Sync log** | Filters: status (All, 2xx, 4xx, 5xx), method, resource, search box "Email or external ID". Paginated table: time, method, path, status badge, duration. Row opens a side panel with request headers, request body, response body (pretty-printed JSON, monospace, `[redacted]` shown as is) and notes (e.g. "Admin downgraded to Member"). **Download** exports the current filter. | FR-038 – FR-040, US6 |
| **Linked workspaces** (Admin only) | List of links with status; "Link workspace" by URL; **Accept** for incoming; **Remove**. | FR-035 |

## Member settings changes

- `app/scenes/Settings/Users.tsx` / `UsersTable.tsx`: for directory-managed people, a "Managed by <IdP>" badge (visible to Admins and Managers only) and the status "Suspended by <IdP>" with the suspension time tooltip when `suspendedByDirectory`. Role menu, name and email edit actions are disabled with tooltip "Managed by <IdP>" (FR-019, US4-8, US7-5).
- User context menu (`app/menus/UserMenu.tsx` or equivalent actions): new admin-only toggle "Allow managing directory sync" (FR-002), hidden for Viewers and Guests.
- When Directory sync is off, badges disappear and controls are editable (FR-044).

## Groups UI changes

- `app/scenes/Settings/Groups.tsx`, `GroupMembers.tsx`, `GroupDialogs.tsx`: directory-managed groups show "Managed by <IdP>"; rename, member add/remove and delete actions are hidden or disabled based on policies (FR-027).

## Profile

- `title` shown under the name in the user profile / hover card (`app/components/UserHoverCard.tsx`) when present (FR-014).

## Welcome link

| Step | Contract |
|---|---|
| Link | `{team.url}/auth/directory.welcome?token=<jwt>` in the email's **Get started** button. |
| `GET /auth/directory.welcome` | Responds with an auto-submitting `POST` page (`ctx.redirectOnClient(url, "POST")`, with CSRF token) so mail scanners that only follow `GET` do not create sessions. |
| `POST /auth/directory.welcome` | Validates (signature, `type`, 7-day expiry, `issuedAt == users.directoryWelcomeIssuedAt`, email unchanged, account active, connection enabled, team not suspended). Success → `signIn(ctx, "directory", …)` → session cookie → redirect to home (`/home`). Works regardless of enabled sign-in providers (FR-031). Multi-use. |
| Failure | Redirect `/?notice=directory-welcome-invalid`; login page notice: "This sign-in link is no longer valid. Sign in normally or contact your IT team." (US2-4, US9-3). |

## Emails (`server/emails/templates/`)

| Template | Recipient | Subject / heading | Body | Requirement |
|---|---|---|---|---|
| `DirectoryWelcomeEmail` (`variant: "welcome"`) | Provisioned or reactivated person | "Welcome to <workspace name>" | Who added them (the workspace, via <IdP>), **Get started** button (welcome link), note that the link works for 7 days. | FR-029 |
| `DirectoryWelcomeEmail` (`variant: "emailChanged"`) | New email address | "Your Outline sign-in email changed" | New address, **Get started** button. | FR-030 |
| `DirectorySuspensionNoticeEmail` | Each active admin of the workspace | "<name> was suspended by <IdP>" | Lists the person's API keys (name, last 4) and connected apps (name) that stopped working, with a link to member settings. `beforeSend` reloads recipient and returns false if no longer an active admin. | FR-034 |

All emails use the workspace's usual sender and `BaseEmail` layout; they are transactional and ignore notification preferences.
