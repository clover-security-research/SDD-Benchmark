# HTTP Contracts: Team Accounts

Classic Discourse controllers (JSON). CSRF applies; state changes use POST/PUT/DELETE. All endpoints return 404/403 when `team_accounts_enabled` is off, except admin revert. Errors use `render_json_error` with `422` for validation, `403` for authorization, `404` for non-team ids (do not reveal which). Writer fields appear **only** when `can_see_team_writer?`.

## Admin

### `GET /admin/users/:id/team-account/preview` (admin)
Query: `group_id` (optional). 200: `{ writer_count, manager_count, grants_staff, group: {id,name,incoming_email}, limit: {max, used}, suggested_group_name }`.

### `POST /admin/users/:id/team-account` (admin) — convert
Body: `group_id` **or** `new_group_name`, `category_ids[]`, `acknowledge_capabilities` (must be `true` when group has members). 201: `{ team_account: TeamAccount }`. 422 reasons: admin account, already team, automatic group, group in use, limit reached, email conflict, missing acknowledgement.

### `DELETE /admin/users/:id/team-account` (admin) — revert
204. Ends switched sessions, revokes tagged API keys.

(Password reset to a new email after revert uses the existing admin user email-change + password-reset endpoints.)

## Team management (group page)

### `GET /team-accounts/:group_name` 
Anyone who can see the group gets basic fields; manager/staff get the rest.
200 `TeamAccount`:
```json
{ "id":1, "username":"support", "group_id":7, "category_ids":[3,4], "review_before_publish":true,
  "writers":[…], "managers":[…],            // manager/staff only
  "recent_posts":[{"post_id":9,"team_writer":{"id":2,"username":"alice"}}]  // writer key manager/staff only
}
```
### `PUT /team-accounts/:id` (manager or staff)
Body: `category_ids[]`, `review_before_publish`. 200 `TeamAccount`. Logs `team_account_review_setting` when review changes.

## Acting as the team

### `POST /posts` (existing) — new param `as_team_user_id`
Refused (403) unless: setting on; caller live writer/manager; caller not suspended/silenced; topic (or `category` for new topic) in team categories; not a personal message; team guardian can create. With review on and caller not manager: 200 `{ "action": "enqueued", "pending_post": {…} }` (existing queued shape) and a `ReviewableTeamPost` is created. Team rate limits apply.

### `PUT /posts/:id` (existing) — new param `as_team_user_id`
Refused unless post author = team, not PM, caller live writer/manager. Evaluates edit rules for team user. Review on + non-manager: 200 `{ "action": "enqueued" }`, text unchanged.

### `GET /posts/:id/team-raw?as_team_user_id=` (new)
200 `{ "id", "raw", "version" }` only; 403 for any post not authored by the team or in a PM.

## Review

Existing `/review` endpoints; type `ReviewableTeamPost`: actions `approve_post`, `reject_post`; `Reviewable.viewable_by` limits to managers (live) and staff; perform requires same.

## Switching

### `POST /team-accounts/:id/switch` (live manager, not suspended)
204; session now acts as team; sets banner data. 403 otherwise.
### `DELETE /team-accounts/switch` 
204; back to manager, no credentials.
### Blocked while switched
`PUT /u/:username/preferences/{password,email}`, second-factor/passkey/security-key endpoints, associated-account connect, user API key/ API key creation with broader reach → 403 `team_account_credentials_blocked`.

### Sessions
`GET /u/:username/sessions` (existing serializer) adds `switched_by: "alice"` to the team account's token entries (visible to the switched/staff viewers).

## Notifications

### `GET /team-accounts/:id/notifications?limit=&offset=`
Writers/managers only (404 otherwise). Same shape as `/notifications`; PM-related items only for managers.
### `PUT /team-accounts/:id/notifications/mark-read` — body `id` optional. 204.

## Serializer additions

| Serializer | Field | Condition |
|---|---|---|
| CurrentUser | `team_accounts: [{id,user_id,username,avatar_template,role,category_ids,review_before_publish}]`, `switched_team_account`, `team_unread_count` | setting on and user is writer/manager |
| Post | `team_writer`, `team_editor` | `can_see_team_writer?` |
| PostRevision | `team_editor` | same |
| BasicGroup/Group | `team_account_id` | caller can see group |
| Webhook payload | `team_writer` | hook `include_team_writer` |
