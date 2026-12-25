# Contract: HTTP API — Team Accounts

**Feature**: `001-team-accounts` | **Plan**: [../plan.md](../plan.md) | **Data**: [../data-model.md](../data-model.md)

All endpoints are JSON, under the existing Discourse routing and CSRF rules. State-changing requests use POST, PUT or DELETE. Status codes follow the repo's HTTP conventions: `200` with a body when the client needs data back, `201` when a resource is created, `204` when an action succeeds with no data to return. Permission failures use the standard `403`; validation and business refusals use `422` with a message that names the reason. The feature is off while `enable_team_accounts` is off, and every endpoint then returns `404`.

## 1. Admin: convert and revert

### `POST /admin/team-accounts.json` — convert an account (FR-001, FR-005, FR-007, FR-008)

Admin only.

Request:

```json
{
  "user_id": 123,
  "group_id": 45,
  "category_ids": [7, 9],
  "create_group": false
}
```

- `create_group: true` creates the team group named `support-team` and ignores `group_id`. If the name is taken, the response is `422` and the admin chooses an existing group.
- `category_ids` may be empty (the admin can add categories later).

Responses:
- `201` — the team account (see §5).
- `422` — one of: `account_is_admin`, `team_limit_reached` (names the limit, FR-008), `group_already_linked` (FR-005), `account_already_team`, `invalid`. The body has `errors` with the reason key and a translated message.
- `403` — not an admin.

### `PUT /admin/team-accounts/:id.json` — change team categories (FR-013 setup)

Request: `{ "category_ids": [7, 11] }`.

- `200` — the team account (§5).
- `422` — invalid category.

### `DELETE /admin/team-accounts/:id.json` — revert to a normal account (FR-006)

Request body: `{ "new_email": "person@example.org" }`. Required.

- `204` — reverted. Switched sessions are ended, pending queued posts are rejected with writers notified, and a password reset is sent to `new_email`.
- `422` — `new_email` missing or invalid, or the address is already in use.
- `403` — not an admin.

## 2. Manager: settings and switching

### `PUT /team-accounts/:id.json` — review setting (FR-024)

Request: `{ "review_before_publish": true }`. Managers of the team only.

- `200` — the team account (§5).
- `403` — not a manager of this team (including when the team has no owners and the caller is only a writer).

### `POST /team-accounts/:id/switch.json` — switch the browser to the team (FR-032, FR-034)

Managers only. Replaces any existing switched session in this browser (edge case: switching to another team returns to the manager's own account first).

- `200` — `{ "team_account": { "id": 123, "username": "Support" }, "switched": true }`. The client reloads the current user.
- `403` — not a manager.
- `422` — the team account is suspended or silenced (edge case), with a reason.

### `DELETE /team-accounts/switch.json` — switch back (FR-034)

- `204` — the browser is the manager's own account again. The client reloads the current user.
- `404` — the browser was not switched.

## 3. Posting and editing as the team

### `POST /posts.json` — post as the team (FR-013, FR-014, FR-016, FR-017)

Existing endpoint. One new optional field:

| Field | Type | Notes |
|-------|------|-------|
| `as_team_account_id` | integer | The team account to post as. Omit to post as yourself. |

Rules:
- The caller must be a live writer or manager of the team (FR-012, SC-006). A caller who is not, gets `403`, including when the id is sent directly.
- The topic must be in a team category (FR-013). Otherwise `422` with `reason: "not_team_category"`.
- The post is created as the team account (`user_id` = team account). The writer is recorded in `team_post_attributions`.
- Team rate limits and slow mode apply (FR-015).
- The writer stays signed in (FR-017).
- If the team has review on and the caller is a writer, the response is the existing "enqueued" result with the queued item's id (FR-025). Managers publish immediately (FR-026).
- If the writer was removed while composing, `403` with `reason: "no_longer_team_member"`. The client keeps the typed text (US2 scenario 8).

Response: the existing `NewPostResult` shape. `action` is `create_post` or `enqueued`.

### `PUT /posts/:id.json` — edit a team post (FR-019 to FR-023)

Existing endpoint, unchanged request shape. For a team post, the server checks team membership and team edit rules (FR-019, FR-020). The response is the existing post. The edit is recorded in the post history with the writer as editor (FR-022).

- `403` — not a live writer or manager of the post's team, or the team's edit window, grace or lock rules refuse it.
- The edit form loads the current stored raw text through the existing post-raw endpoint (FR-021); no new endpoint.

## 4. Team tab, notifications and roster

### `GET /g/:group_name/team.json` — team group page (FR-044)

Visible to anyone who can see the group's member list.

Response:

```json
{
  "team_account": { "id": 123, "username": "Support", "review_before_publish": false },
  "can_see_writers": true,
  "writers": [{ "id": 5, "username": "ana" }],
  "managers": [{ "id": 6, "username": "bo" }],
  "categories": [{ "id": 7, "name": "Help" }],
  "recent_posts": [
    { "id": 88, "topic_id": 40, "title": "Reset your PIN", "excerpt": "…", "writer": { "id": 5, "username": "ana" } }
  ]
}
```

- `can_see_writers` is true for managers and staff. The client uses it for the review setting and the writer lists, because an empty `writers` array is falsy in templates.
- `writer` in `recent_posts` and the `writers`/`managers` lists are shown only to managers and staff (FR-042, FR-044). Other viewers get the same body with `writer` omitted and the `writers` list omitted (FR-044 "recent team posts shown without the writer names").
- `404` if the group has no team account.

### `GET /notifications.json?team_account_id=:id` — team notifications (FR-038)

Returns the team account's notifications in the usual shape. Only live writers and managers of the team receive them; others receive `403` (US6 scenario 5).

### `PUT /notifications/mark-read.json` — mark team notifications read (FR-039)

Accepts the existing body plus `team_account_id`. Marks the team account's notifications read for everyone on the team.

- `204` — done.
- `403` — not a writer or manager of the team.

### Current user payload (FR-040)

The current-user payload gains a list the client uses for the menus and the badge:

```json
"team_accounts": [
  { "id": 123, "username": "Support", "unread_notifications": 2, "is_manager": true, "review_before_publish": false }
],
"team_unread_notifications_count": 2
```

`team_unread_notifications_count` is the sum of the per-team counts, computed in one grouped query. The header badge shows `all_unread_notifications_count` plus this total. The group show payload (`GET /g/:name.json`) adds `has_team_account`, true when the group backs a team and the viewer can see its members.

Only teams the viewer is a live writer or manager of are listed. The menu badge sums `unread_notifications` from this list with the viewer's own unread count (FR-040).

## 5. Team account resource

Returned by admin and manager endpoints.

```json
{
  "id": 123,
  "user": { "id": 123, "username": "Support", "avatar_template": "…" },
  "group": { "id": 45, "name": "support-team", "incoming_email": "support@example.org" },
  "categories": [{ "id": 7, "name": "Help" }],
  "review_before_publish": false,
  "converted_by": { "id": 1, "username": "admin" },
  "created_at": "2027-02-22T10:00:00Z"
}
```

- `group.incoming_email` appears only to admins and managers.
- `converted_by` appears only to admins.

## 6. Reviewable (queued team posts)

Queued team posts use the existing reviewable endpoints (`GET /review.json`, `PUT /review/:id/perform/:action.json`). The only differences are:

- Items with a team account as target do not offer silence or suspend actions (research D7).
- The writer appears as the submitter (`created_by`), and the team as target.
- A second decision on an item that is no longer pending returns the existing reviewable refusal. The client shows "already handled" (FR-029).

## 7. Error keys (for the client)

| Key | Meaning |
|-----|---------|
| `account_is_admin` | Admin accounts cannot be converted (D5). |
| `team_limit_reached` | Cap from `team_accounts_max_count` reached (FR-008). |
| `group_already_linked` | The group already backs a team account (FR-005). |
| `account_already_team` | The account is already a team account. |
| `not_team_category` | Team author chosen for a category that is not a team category (FR-013). |
| `no_longer_team_member` | Writer was removed while composing (US2 scenario 8). |
| `team_suspended` | The team account is suspended or silenced (edge case). |
| `invalid` | Generic validation failure; see `errors`. |
