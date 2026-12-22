# Contract: User Interface

All UI strings use US English and full sentences (AGENTS.md). Translation strings are extracted automatically.

## Settings navigation (`app/hooks/useSettingsConfig.ts`)

| Item | Path | Group | Visible when |
|---|---|---|---|
| Directory sync | `/settings/directory-sync` | Workspace (after Authentication) | `can.manageDirectorySync` on the team. This covers admins and directory managers, only when the feature is available. |

A directory manager who is not an admin sees no other admin-only item (FR-002, User Story 5).

Sub-routes are registered in `app/routes/settings.tsx`:
- `/settings/directory-sync` (Overview)
- `/settings/directory-sync/token`
- `/settings/directory-sync/roles`
- `/settings/directory-sync/log`
- `/settings/directory-sync/log/:id`

## Settings → Authentication (admins)

- A "Directory sync" `SettingRow` with a `Switch` (FR-001).
  - Turning it off opens a `ConfirmationDialog`: "Turning off directory sync revokes the token immediately. Accounts keep their current state and become editable again."
  - A link takes the admin to **Settings → Directory sync**.
- On cloud without the plan, the row shows the upsell or locked state, using the existing entitlement mechanism.

## Settings → Directory sync

### Header and tabs

The page header shows the IdP name. Below it are the tabs **Overview**, **Token**, **Roles** and **Log**.

### Overview (FR-003, FR-006)

- An IdP picker (Okta, Microsoft Entra ID, JumpCloud, OneLogin, Other) with the matching setup help text.
- Stats cards: people provisioned, groups, last request (relative time) and errors in the last 24 hours.
- **Linked workspaces** (admins only, FR-033): a list of links with their status (Pending or Linked) and direction, **Link workspace** (URL input), **Confirm** on incoming pending links, and **Remove**.

### Token (FR-004)

- Shows the base URL with a copy button.
- If no token exists, it shows **Generate token**. If one exists, it shows the masked `ol_scim_…last4`, the creation time, and **Regenerate token** with confirmation: "The current token keeps working for one hour."
- After generating, the token and the base URL are shown once, each with `CopyButton`, together with the notice "Copy the token now. It will not be shown again." Navigating away discards the value.

### Roles (FR-022–FR-024)

- **Default role** select.
- Mapping table: IdP group (a select of team groups, with directory groups first) → role, plus remove and add rows.
- Rows with a deleted group show "Group no longer exists".
- **Directory may assign the Admin role** switch: interactive for admins only. Directory managers see it read-only, with "Only admins can change this setting."
- While that switch is off, "Admin" is disabled in every role select for everyone, with the hint "Turn on 'Directory may assign the Admin role' to use this option."
- Saving shows the toast "Roles will be updated within a minute."

### Log (FR-038)

- `StickyFilters` with:
  - a status filter (All, Success 2xx, Client error 4xx, Server error 5xx)
  - a method filter
  - a resource filter (People, Groups, Discovery, Other)
  - `InputSearch` for an email or external ID
- A table with the columns Time, Method, Path, Status (badge colored by class) and Duration. It is paginated through `useTableRequest`.
- A row opens the entry detail: request headers, request body and response body as pretty-printed, read-only JSON, plus the copy action.
- **Download** exports the current filter as JSON through `directorySync.logs.export`, in the same shape as the list.

## Settings → Members (`UsersTable`, `UserMenu`)

- **Role column**: for directory-managed users, the role badge is followed by `Badge` "Managed by {IdP}" (FR-021). It is shown only to admins and directory managers, because `managedBy` is presented only to them.
- **Read-only state**:
  - The "Change role", "Change name" and "Change email" actions are hidden for directory-managed users, through the policy abilities `promote`, `demote` and `update` (name/email).
  - "Suspend" and "Activate" stay available to admins.
- **Suspended badge**: a user suspended by the directory shows "Suspended by {IdP}" with a tooltip containing the time.
- **Directory manager action**: the ⋯ menu gets a new toggle action "Allow managing directory sync" or "Remove directory sync access" (`users.update_directory_manager`). It is visible when the `grantDirectoryManager` or `revokeDirectoryManager` ability is present, and confirms with a toast.

## Groups

- Directory-linked groups show the source "{IdP}" in `GroupsTable` (the existing "Source" column) and "Managed by {IdP}" on the group detail.
- Edit, delete and membership controls are disabled through the existing `isExternallyManaged` and the policies (FR-027).

## Profile

`title` is shown under the name in the user profile popover and page (FR-016).

## Sign-in page

`notice=welcome-link-expired` renders the notice "This link is no longer valid. Sign in to continue."

## Accessibility

- Tabs use the existing `Tabs` component with ARIA tab semantics.
- Switches have labels.
- Log rows are keyboard-focusable buttons.
- Copy buttons have tooltips and accessible names.
