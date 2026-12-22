# Contract: User Interface

UI strings use US English with full grammar. Translation strings are extracted automatically; nothing is added manually.

## Settings navigation (`app/hooks/useSettingsConfig.ts`)

- New entry **Directory sync** (`settingsPath("directory-sync")`), group "Workspace", visible when `can.manageDirectory` on the team.
- Directory managers who are not admins see only this entry plus their personal entries. Existing admin entries already require admin.

## Settings → Authentication (admin only)

- Toggle **Directory sync**. Description: "Let your identity provider add, update and suspend people and groups in this workspace." Turning it off shows a confirm dialog: "Turning off directory sync revokes all tokens. People keep their current access, and their names, emails and roles become editable here again."

## Settings → Directory sync (`app/scenes/Settings/DirectorySync.tsx`)

Tabs (styled-components tab bar, URL `?tab=`):

1. **Overview**: stat tiles: People provisioned, Groups, Last request (relative time, absolute in tooltip), Errors in the last 24 hours (links to Log filtered by 4xx/5xx).
2. **Setup**:
   - **Identity provider** select (Okta, Microsoft Entra ID, JumpCloud, OneLogin, Other). It sets the help text with links to the IdP's SCIM setup docs.
   - **Base URL** read-only input + **Copy**.
   - **Token**: "…last4, created <date>" and **Generate token**. After generation, a dialog shows the token once with **Copy** and the note "This token won't be shown again. The previous token keeps working for one hour." **Revoke now** (destructive confirm: "Every token for this connection stops working immediately.").
3. **Roles**:
   - **Default role** select. The Admin option is disabled for non-admins and when "Allow the directory to manage admins" is off.
   - **Role mapping** table: IdP group (picker of directory groups) → role. Add or remove rows. Admin rows are read-only for directory managers.
   - **Allow the directory to manage admins** switch (admin only; hidden for directory managers). When on, a warning notice: "Anyone holding the directory token can grant admin rights in this workspace."
4. **Log**:
   - Filters: Status (All, 2xx, 4xx, 5xx), Method, Resource, and a search box "Email or external ID".
   - Paginated table: Time, Method, Path, Status (colored badge), Duration.
   - Clicking a row opens a drawer showing request headers, request body and response body as formatted JSON (redacted values shown as `[REDACTED]`).
   - **Download** button exports the current filters as JSON.

Accessibility: tabs use `role="tablist"`/`role="tab"`/`aria-selected`. The table uses semantic `<table>`. Copy buttons have `aria-label`s. The log drawer traps focus.

## Settings → Members (`UsersTable`, user context menu)

- Directory-managed rows show a **Managed by <IdP>** badge (admins and directory managers only).
- In the role menu, name edit and email edit for those rows, controls are disabled with a tooltip "Managed by <IdP>" while the connection is enabled.
- Suspended rows with `suspensionSource = directory` show "Suspended by <IdP>" with the time.
- New context menu action **Allow managing directory sync** / **Remove directory sync access** (admin only; hidden for guests and suspended users).

## Settings → Groups

- Directory-created groups show a **Managed by <IdP>** badge. Rename, member add/remove and delete actions are disabled with an explanation. Collection access remains editable.

## Profile

- `title` shows under the name on the profile card and member hover cards. No IdP is revealed to regular members.

## Login

- `/login?email=` prefills the email field (existing or added) and highlights the workspace's allowed sign-in methods.
- `/login?notice=welcome-expired` shows: "This welcome link has expired or is no longer available. Sign in below, or ask your IT team for help."

## Emails

- **Directory welcome** (`DirectoryWelcomeEmail`): heading "Welcome to <workspace>". Body says that your IT team added you. **Get started** button (welcome link). Note: "This link works for 7 days."
- **Directory email changed** (`DirectoryEmailChangedEmail`, to the new address): heading "Your Outline sign-in email changed" (uses `APP_NAME`). Notice only, no sign-in link.
- Old address: existing `EmailUpdatedEmail`.
- **Directory access revoked** (`DirectoryAccessRevokedEmail`, to workspace admins): "<name> was suspended by <IdP>. These integrations used their credentials and stopped working:" followed by a list of API key names (…last4) and connected apps.
