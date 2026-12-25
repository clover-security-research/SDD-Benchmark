# Contract: Team Accounts HTTP API

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) (R-17)

All endpoints are JSON, require a signed-in user (except where stated), use POST/PUT/DELETE for state changes with CSRF protection, and return the errors listed. Every endpoint returns `404` when `enable_team_accounts` is off.

## Admin

### Convert an account to a team account

`POST /admin/users/:user_id/team-account.json`

- **Auth**: site admin only (FR-039). Staff-but-not-admin receive `403`.
- **Body**:
  ```json
  { "group_id": 123, "category_ids": [4, 9], "review_before_publish": false }
  ```
- **Behaviour**: runs `TeamAccounts::Convert` in one transaction: lock the user and the group, check the cap and the one-team-per-group rule, clear password and second factors, replace the primary email with a non-deliverable address, end all sessions, create `team_accounts` and `team_account_categories`, and write `UserHistory` (`convert_team_account`). Group settings are not changed (FR-044).
- **Responses**:
  - `201` with `{ "team_account": TeamAccount }`
  - `403` not an admin
  - `404` user or group not found
  - `409` group already backs a team account, or account is already a team account (`error_type: "already_team_account"` or `"group_already_linked"`)
  - `422` cap reached (`error_type: "team_account_limit"`), or account not eligible (`error_type: "ineligible_account"`), or a category the team cannot post in

### Revert a team account

`DELETE /admin/users/:user_id/team-account.json`

- **Auth**: site admin only (FR-039).
- **Behaviour**: runs `TeamAccounts::Revert`: removes the `team_accounts` row and its categories, leaves the account with no password, and records `revert_team_account`. Admin then sends a password reset to a new address through the existing admin password-reset action (FR-006).
- **Responses**: `204` on success; `403`; `404`.

## Team settings

### Read a team account

`GET /team-accounts/:id.json`

- **Auth**: team managers, team writers and staff. Others get `404` (the team's existence is not revealed).
- **Response** `200`: `{ "team_account": TeamAccount }`.

### Update team settings

`PUT /team-accounts/:id.json`

- **Auth**: team managers and staff (FR-040). Writers get `403`.
- **Body** (all optional):
  ```json
  { "review_before_publish": true, "category_ids": [4, 9] }
  ```
- **Behaviour**: `TeamAccounts::UpdateSettings`. Records `update_team_account_review` when the review flag changes (FR-043). Turning review off does not release held posts (FR-023).
- **Responses**: `200` with `{ "team_account": TeamAccount }`; `403`; `404`; `422` (invalid category, `error_type: "category_not_allowed"`).

### Manage writers and managers

Existing group endpoints are used (FR-007, FR-008, FR-040): `PUT /g/:name/members.json`, `DELETE /g/:name/members.json`, `PUT /g/:name/owners.json`, `DELETE /g/:name/owners.json`. The group page's Team tab is the UI for them. No new endpoint.

Owner-only checks already in place (FR-041) are used unchanged. Removals are enforced on the next request by the per-request check (FR-009).

## Switching

### Switch the browser into the team

`POST /team-accounts/:id/session.json`

- **Auth**: a current owner of the team group, signed in as themselves (not already switched) (FR-024). Writers and non-members get `403`.
- **Behaviour**: `TeamAccounts::SwitchTo` exchanges the caller's login to a successor token for the team user, retaining the login ID (R-5); the cookie lifetime follows the site session settings (R-5a). The manager's other devices are untouched (SC-006).
- **Responses**:
  - `201` with `{ "user": CurrentUser for the team account, "switched_by": { "id", "username" } }` and a new session cookie.
  - `403` not an owner.
  - `409` already switched (`error_type: "already_switched"`).
  - `422` team account has no owners left (`error_type: "no_managers"`).

### Switch back

`DELETE /team-accounts/session.json`

- **Auth**: signed in as a switched team account.
- **Behaviour**: `TeamAccounts::SwitchBack` exchanges the login back to the manager's token. Also performed automatically on the next request when the manager is no longer an owner (FR-009, R-5).
- **Responses**: `204` with the cookie replaced. `422` if the login is not switched (`error_type: "not_switched"`).

## Notifications

### List team notifications

`GET /team-accounts/:id/notifications.json?limit=30&offset=0`

- **Auth**: members of the team group (writers, managers) and staff (FR-030). Others get `404`.
- **Response** `200`: `{ "notifications": [ Notification ], "unread_count": 5 }`. Each entry has the usual `title`, `excerpt` and `read` fields, and never carries the writer (R-14).

### Mark team notifications read

`PUT /team-accounts/:id/notifications/read.json`

- **Auth**: members of the team group.
- **Body**: `{ "ids": [101, 102] }` or omitted to mark all read.
- **Behaviour**: updates the team's `Notification` rows, so every writer and manager sees them as read (FR-031).
- **Responses**: `204`; `404`.

## Errors

Common error shape, per Discourse convention:

```json
{ "errors": ["..."], "error_type": "already_switched" }
```

`error_type` is optional and used by the frontend to pick a message. Messages are translated keys, not raw strings.
