# Contract: User Interface — Team Accounts

**Feature**: `001-team-accounts` | **Plan**: [../plan.md](../plan.md) | **API**: [http-api.md](./http-api.md)

Shared rules for all of the UI below:
- Every surface renders only when `siteSettings.enable_team_accounts` is on and the relevant `currentUser` data is present.
- UI is built from ui-kit primitives (`d-*` components) and forms use FormKit.
- CSS class names follow BEM.
- Strings are translatable, written in sentence case, and use placeholders for usernames, as in `"Signed in by %{username} via Switch"`.

## 1. Admin user page: convert and revert (US2)

- **Where**: the admin user detail page, in the user actions area (`frontend/discourse/admin/…/admin-user-index` template).
- **"Convert to team account"** button: shown when `model.can_convert_to_team_account`. It opens the `ConvertToTeamAccount` modal (`DModal` with a FormKit form). Fields:
  - *Team group*: radio choosing "Use an existing group" or "Create a new group".
    - Existing: a group chooser that excludes automatic groups, groups with free joining, and groups that already back a team.
    - New: a name input pre-filled with `<username>-team` (US2-3).
  - *Team categories*: a category multi-select. At least one is required.
  - A warning panel lists the consequences: the password, second factors and linked logins are removed, sessions are signed out, and the email is replaced.
  - Submit button: "Convert to team account".
- When the account is a team account, a **Team account panel** replaces the button. It shows the group (linked to its Team tab), the categories, the review setting, and who converted it and when.
- **"Revert to normal account"** opens a modal with a FormKit email field and a "Send password reset" checkbox (default on). The confirmation explains that switched sessions end (US2-8).
- Server `422` messages appear inline in the form.

## 2. Composer author picker (US1, FR-013)

- **Where**: the composer header, next to `composer-action-title`, rendered via `composer-container.gjs`.
- **Shown only when** all of these hold:
  - The action is `createTopic` or `reply`.
  - The topic or chosen category is in the `category_ids` of some entry of `currentUser.team_accounts`.
  - It is not a PM.
- **Control**: a `DMenu`-based dropdown, "Posting as". It offers "Me" (the user's avatar) plus one option per eligible team (team avatar and `@username`).
- **Selected team**:
  - The header avatar shows the team avatar (US1-1).
  - `composer.teamAccountId` is set, sent as `team_account_id`, and saved in the draft (research R19).
  - If the team has `review_before_publish` and the user's role is writer, a hint reads "Posts as @%{team} are reviewed by a manager before they are published".
- **Changing the category** to a non-team category resets the picker to "Me" and hides it.
- **Server response**:
  - `enqueued`: the existing "Your post is awaiting approval" modal.
  - `403`: an error toast, "You can no longer post as @%{team}". The draft is kept.

## 3. Edit as team (US3)

- The post menu **Edit** button shows when `post.can_edit || post.can_edit_as_team`.
- When only `can_edit_as_team` is set, the composer opens in edit mode:
  - It loads `raw` through `GET /posts/:id.json?team_account_id=`.
  - The author picker is locked to the team and shown read-only.
  - It sends `team_account_id` on save.
- `enqueued_edit` response: a toast says "Your edit is awaiting approval by a manager". The post on screen stays unchanged.

## 4. Internal attribution (US7, FR-027)

- When `post.team_writer` is present, show a small `post-team-writer` line below the post's names: "Written by @%{username}", linked to the writer's profile.
- In the edit history modal, revisions with `team_writer` show "Edited by @%{username}" next to the public @team name.
- Nothing renders when the attribute is absent. The server decides who can see it.

## 5. User menu (US5, US6)

- **Team notifications tab**:
  - It is a core `UserMenuTab` (`id: "team-<id>"`, one per entry in `currentUser.team_accounts`) placed before the review-queue tab.
  - Icon: the team avatar.
  - Title: "@%{team} notifications".
  - Count: `unread_notifications` from `currentUser.team_accounts`, kept current through the `/team-notifications/:id` ping and a counts refetch.
  - Panel: `TeamNotificationsList`, a subclass of `UserMenuNotificationsList`. It fetches `/team-accounts/:id/notifications` and its dismiss button calls the team mark-read endpoint.
- **Menu badge**: the personal unread count plus the team unread counts (US6-6).
- **Profile tab**: for each `team_accounts` entry with `can_switch`, a "Switch to @%{team}" item (US5-1). Clicking it calls `POST /team-accounts/:id/switch` and then reloads the page.

## 6. "Working as" banner (US5-2)

- Shown on every page when `currentUser.team_account_switch` is present. It is mounted in the site header in the same spot as `ImpersonationNotice` (`glimmer-site-header.gjs`).
- Text: "You are working as @%{team}". A **Switch back** button calls `DELETE /team-accounts/switch` and then reloads the page.
- Has `role="status"` and is keyboard reachable.
- Uses BEM classes: `team-account-switch-notice`, `team-account-switch-notice__action`.

## 7. Preferences while switched (US5-4)

- Account and Security preferences hide these controls, driven by the serializer flags `can_edit_email`, `can_edit_username`, `can_manage_second_factors`, `can_manage_passkeys`, `can_manage_associated_accounts` and `can_create_api_keys`:
  - email, username, password
  - second factor, passkeys
  - associated accounts
  - API keys
- The server refuses those requests anyway.
- The team account's session list shows "Signed in by @%{username} via Switch" for switched devices.

## 8. Group page Team tab (US7, FR-028)

- A new tab and route `group.team` (`/g/:name/team`). It is added to `controllers/group.js` `tabs` when `model.team_account_id` is present.
- Content, in `AdminConfigAreaCard`-style cards built from ui-kit:
  - **Writers**, **Managers**, **Needs staff status**: avatar lists, paginated.
  - **Team categories**: category badges.
  - **Review before publish**: on/off.
  - **Recent team posts**: a `d-table` with columns topic, post date and writer.
- **Managers and staff**: a FormKit form with a category multi-select and a review-before-publish toggle, saved with `PUT /team-accounts/:id`. Writers see the same information read-only.
- Users who are not on the team never see the tab. The route returns 404 for them.

## 9. Review queue (US4)

- `ReviewableTeamPostEdit` gets a reviewable item component (`components/reviewable-team-post-edit.gjs`). It shows the writer, a diff between `current_raw` and the proposed `raw`, and the title and category change if any.
- Approve and reject buttons come from the server's actions, as usual.
- Queued team posts show "Written by @%{writer} as @%{team}" in the existing queued-post item.
