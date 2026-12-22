# Contract: Team Accounts HTTP API

These are conventional Discourse JSON endpoints, not JSON:API Kit endpoints (see research R20). All state-changing calls are `POST`/`PUT`/`DELETE` with a CSRF token for browser sessions, or an `Api-Key`/`User-Api-Key` header. Errors use the standard `{ "errors": [..], "error_type": .. }` shape. Every endpoint returns `404` when `enable_team_accounts` is off. The exceptions are `switch-back`, which still works so switched sessions can end (spec edge case "Feature turned off"), and admin revert.

Status codes follow `CLAUDE.md`:
- `200` when data is returned
- `201` for created resources
- `204` for successful actions with no body
- `403` for a refusal by policy
- `404` when the resource is invisible to the caller
- `422` for validation failures

---

## Admin

### `POST /admin/team-accounts`: convert (US2, FR-001…FR-005, FR-008, FR-010)

Request:
```json
{
  "user_id": 123,
  "group_id": 45,             // either group_id …
  "new_group_name": "support-team", // … or new_group_name (default suggestion: "<username>-team")
  "category_ids": [7, 9]
}
```

| Result | Status | Body |
|---|---|---|
| Converted | `201` | `{ "team_account": TeamAccount }` |
| Caller not admin | `403` | |
| User is admin / system / bot / shadow / already team / member of group | `422` | `errors: ["<translated reason>"]` |
| Group already backs a team / `max_team_accounts` reached | `422` | |
| Group `public_admission` on, automatic group, or email-domain membership on a moderator team | `422` | names the setting to turn off |
| No categories | `422` | |

Side effects:
- password, second factors and passkeys removed
- all `user_auth_tokens`, `user_api_keys`, admin `api_keys` for the user and MCP authorizations revoked
- email replaced (research R14)
- `UserHistory team_account_convert` recorded

### `DELETE /admin/team-accounts/:id`: revert (FR-007, FR-008)

Optional body: `{ "new_email": "x@example.com", "send_password_reset": true }`

| Result | Status |
|---|---|
| Reverted | `200` `{ "user": AdminDetailedUser }` |
| Not admin | `403` |
| Bad email | `422` |

Side effects:
- switched tokens and keys revoked
- `team_accounts` row deleted (history rows kept)
- `UserHistory team_account_revert` recorded

### `GET /admin/users/:id.json` (existing, extended)

Adds the following to `AdminDetailedUserSerializer`:
- `team_account: TeamAccount | null`
- `can_convert_to_team_account: bool`
- `convert_to_team_account_blockers: [string]`

---

## Team (writers, managers, staff)

### `TeamAccount` representation

```json
{
  "id": 1,
  "user": { "id": 123, "username": "Support", "avatar_template": "…", "moderator": false },
  "group": { "id": 45, "name": "support-team" },
  "category_ids": [7, 9],
  "review_before_publish": false,
  "role": "manager",            // caller's role: "manager" | "writer" | null (staff non-member)
  "can_manage": true,           // manager or staff
  "can_switch": true            // SwitchPolicy result for the caller
}
```

### `GET /team-accounts/:id`: Team tab (FR-039)

Visible to writers, managers and staff. Others get `404`.

Response `200`:
```json
{
  "team_account": TeamAccount,
  "writers":  [BasicUser],   // group members (paged via group members endpoint for large teams)
  "managers": [BasicUser],
  "recent_posts": [ { "post_id": 1, "topic_id": 2, "post_number": 3, "title": "…", "created_at": "…",
                      "writer": BasicUser | null } ]   // last 30, only posts the caller can see
}
```

### `PUT /team-accounts/:id`: update settings (FR-025, FR-039)

Body: `{ "review_before_publish": true, "category_ids": [7, 9] }`. Both fields are optional.

| Caller | Status |
|---|---|
| Manager or staff | `200` `{ "team_account": TeamAccount }`. Each changed field writes a `UserHistory` row. |
| Writer | `403` |
| Not on team | `404` |
| Empty `category_ids` | `422` |

### `POST /team-accounts/:id/switch`: switch (US6, FR-028, FR-031, FR-033)

Browser session only. Refused for API keys and user API keys (`403`), as with `toggle_anon`.

| Result | Status | Body |
|---|---|---|
| Switched | `200` | `success_json`. The response sets a new auth cookie for the team user, and the client reloads. |
| Not a manager / feature off / team suspended | `403` | |
| Moderator team and caller not staff | `403` | `error_type: "team_account_switch_requires_staff"` |
| Second factor required and missing | `403` | `error_type: "team_account_switch_requires_2fa"` (client routes to `/my/preferences/second-factor`) |

### `POST /team-accounts/switch-back`: switch back (US6-2)

This works only in a switched browser session (`switched_by_user_id` present). It is not gated by the feature setting.

| Result | Status |
|---|---|
| Back to manager | `200` `success_json`. A new cookie is set for the manager, and the team token is destroyed. |
| Session not switched | `403` |
| Manager now suspended or inactive | `403`. The team token is still destroyed and the user is logged out. |

### `GET /team-accounts/:id/notifications`: Team tab in the user menu (FR-034, FR-035)

Query: `limit` (≤ 60), `offset`, `filter=unread|read|all`.

Response `200`: `{ "notifications": [Notification], "total_rows_notifications": n, "seen_notification_id": id }`. This is the same `NotificationSerializer` shape as `/notifications`.
- Writers never receive PM notifications (`topic.archetype = private_message`, or `notification_type` in the PM set) or notifications for topics they cannot see as themselves.
- Managers receive all of them.
- A non-member gets `404`.

### `PUT /team-accounts/:id/notifications/mark-read` (FR-036)

Body: `{ "notification_id": 987 }` marks one notification read. An empty body marks all notifications visible to the caller as read. Response: `204`. Writers can only mark notifications they can see.

### MessageBus

Channel `/team-account-notifications/:team_account_id`. Payload: `{ unread_notifications: n }`. The count is computed per role: the publisher sends separate messages to the writer user ids and to the manager user ids, each with their filtered count. Subscribers are limited by `user_ids:` to current group members.

---

## Sign-in surfaces (FR-006): contract for refusals

| Route | Team account response |
|---|---|
| `POST /session` (password) | `200` `{ "error": I18n "login.team_account", "reason": "team_account" }`. Same pattern as `failed_to_login`. |
| `POST /session/email-login/:token`, `/session/email-login` request | Request: identical response to an unknown user (no enumeration). Token redemption: `{ error }`. |
| `POST /session/forgot_password` | Identical response to an unknown user. No email sent. |
| OAuth / OIDC callback | Auth result error `team_account`, no session |
| DiscourseConnect `/session/sso_login` | Refused with `login.team_account`. DiscourseConnect never links to a team account. |
| `POST /user-api-key` (authorize) | `403` unless the browser session is switched. A switched session issues a key with `switched_by_user_id`. |
| `POST /admin/api/keys` with `user_id` = team account | `422` |
| `log_on_user` (any other path) | `Discourse::InvalidAccess` |
