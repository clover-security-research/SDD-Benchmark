# Contract: HTTP endpoints

**Feature**: `001-team-accounts` | **Date**: 2026-12-23

Conventional Rails JSON endpoints (not JSON:API Kit; see research R18). All state-changing requests require the CSRF token for browser sessions. Status codes follow the project's HTTP response rules. Who may call each endpoint is defined in [authorization.md](./authorization.md).

Shared rules:

- Every endpoint returns `404` when `team_accounts_enabled` is off, except the admin revert endpoint and the summary/convert endpoints, which return `403` with a message naming the setting.
- **Uniform refusal**: wherever this document says `403 invalid_access (uniform)`, the response body is identical for "no such team", "caller has no role on it", "caller is a team account or switched", and "feature off".
- `:username` is the team account's username.

---

## 1. Admin: conversion and revert

### `GET /admin/users/:user_id/team-account/conversion-summary`

Query: `group_id` **or** `new_group_name`; `category_ids[]`.

`200`:

```json
{
  "eligible": true,
  "ineligible_reasons": [],
  "account": { "id": 42, "username": "Support", "moderator": false, "other_groups": [{ "id": 7, "name": "helpers" }] },
  "group": {
    "id": 51, "name": "support-team", "is_new": false,
    "writers_count": 12, "managers_count": 2,
    "joining": {
      "public_admission": false,
      "allow_membership_requests": true,
      "automatic_membership_email_domains": [],
      "associated_identity_provider_groups": []
    },
    "account_membership_will_be_removed": false
  },
  "categories": [{ "id": 5, "name": "Help" }],
  "credentials_to_remove": { "password": true, "second_factors": 2, "passkeys": 1, "linked_logins": 1, "sessions": 3, "connected_apps": 1, "api_keys": 0 },
  "limit": { "current": 3, "max": 10 },
  "summary_digest": "b1946ac9…"
}
```

When `eligible` is false, `ineligible_reasons` holds translated messages (FR-003, FR-004, FR-006, FR-010) and no digest is returned.

### `POST /admin/users/:user_id/team-account`

Body:

```json
{
  "group_id": 51,
  "new_group": { "name": "support-team", "first_manager_username": "alice" },
  "category_ids": [5, 9],
  "summary_digest": "b1946ac9…"
}
```

Exactly one of `group_id` and `new_group`.

- `201` with the team object (section 3 shape).
- `409` `{ "errors": ["…"], "error_type": "summary_changed" }` when the digest no longer matches; the client reloads the summary.
- `422` with messages for eligibility, group, moderator/joining and limit refusals (the limit message names the limit).
- `403` for non-admins.

### `DELETE /admin/users/:user_id/team-account`

Body: `{ "recovery_email": "owner@example.com" }` (optional).

- `204` on success. With `recovery_email`, a password reset is sent there.
- `422` if the address is invalid or in use.
- `404` if the account is not a team account.

---

## 2. Acting as the team (changes to existing endpoints)

### `POST /posts` with `as_team_account_id`

Additional parameter: `as_team_account_id` (integer, the team account's user id).

- Published: unchanged response; the post's author is the team account.
- Held for team review: the existing "enqueued" result shape (`action: "enqueued"`, `pending_post`), with `pending_post.team_review: true`.
- `403 invalid_access (uniform)` for refusals about the team or the caller's role.
- Destination not in a team category, or a personal message: `403` with a translated reason, **only** for callers who hold a role.
- Topic not visible to the caller: the same response an unseen topic gives today.
- Per-person safeguard exceeded: `429`, as for other rate limits.
- Parameters that select staff-only options are honoured only if the caller could use them as themselves; otherwise they are ignored or refused exactly as they are today for that caller.
- Programmatic access: evaluated against the user the key acts for; a user API key needs the `write` scope.

### `PUT /posts/:id` with `as_team_account_id`

- Accepts `post[raw]` and `post[edit_reason]` for the team. Title, category and tag changes sent in the same request are applied only where the caller could make them as themselves.
- `200` with the usual post payload when applied.
- `202` `{ "pending_edit": { "reviewable_id": 913 } }` when held for review.
- `409` with `"error_type": "edit_awaiting_approval"` when the post already has an edit awaiting approval, or the existing edit-conflict `409`.
- `403 invalid_access (uniform)` when the post is not authored by that team account, is in a personal message, or the caller holds no role. A post the caller cannot see returns the response an unseen post gives today, with no content.

### `GET /posts/:id/team-attributions`

`200`:

```json
{
  "attributions": [
    { "action": "create", "via": "posted_as_team", "user": { "id": 3, "username": "alice", "avatar_template": "…" }, "created_at": "…", "post_revision_number": null },
    { "action": "edit", "via": "switched", "user": null, "removed_user": true, "created_at": "…", "post_revision_number": 2 }
  ]
}
```

`404` for callers who may not see the writer (indistinguishable from a post with no attributions).

---

## 3. Team page

### `GET /g/:group_name/team`

`200`:

```json
{
  "team": {
    "account": { "id": 42, "username": "Support", "name": "Support", "avatar_template": "…", "moderator": false },
    "review_before_publish": true,
    "categories": [{ "id": 5, "name": "Help" }],
    "managers": [{ "id": 3, "username": "alice", "avatar_template": "…" }],
    "writers": [{ "id": 4, "username": "bob", "avatar_template": "…" }],
    "recent_posts": [{ "id": 1001, "topic_id": 77, "post_number": 4, "excerpt": "…", "created_at": "…", "writer": { "id": 4, "username": "bob" } }],
    "my_pending": [{ "reviewable_id": 913, "kind": "reply", "topic_id": 77, "created_at": "…" }],
    "can_manage": true,
    "can_switch": true
  }
}
```

- `categories` and `recent_posts` contain only what the caller can see as themselves.
- `404` for callers who are neither on the team nor staff.

### `PUT /g/:group_name/team`

Body: `{ "review_before_publish": true, "category_ids": [5, 9] }` (either key optional).

- `200` with the team object.
- `422` if an added category is not visible to the caller.
- `403` for writers; `404` for others.

---

## 4. Switching

### `POST /team-accounts/:username/switch`

- `204`; subsequent requests on this browser session act as the team account. The client reloads.
- `403 invalid_access (uniform)` for every refusal (not a manager, FR-036 not met, standing, API or app-key request, already switched or impersonating).

### `DELETE /team-accounts/switch`

- `204`; the session returns to its owner. Idempotent: `204` when not switched.

### `GET /team-accounts/:username/sessions`

`200`:

```json
{
  "sessions": [
    { "id": 12, "kind": "browser", "user": { "id": 3, "username": "alice" }, "started_at": "…", "ended_at": null, "end_reason": null, "device": "Chrome on macOS", "location": "…", "is_current": true }
  ]
}
```

### `DELETE /team-accounts/:username/sessions/:id`

`204`. Ends that switched session or app connection.

---

## 5. Team notifications

### `GET /team-accounts/:username/notifications`

Query: `limit`, `offset`, `filter` (`all`, `unread`).

`200` in the same shape as `GET /notifications` (`notifications`, `total_rows_notifications`, `load_more_notifications`), limited to what the caller may see.

### `GET /team-accounts/notifications/totals`

`200`: `{ "teams": [{ "team_account_id": 42, "unread": 3 }], "unread": 3 }`. Counts include only notifications the caller may see.

### `PUT /team-accounts/:username/notifications/mark-read`

Body: `{ "id": 555 }` or empty for "all that I can see".

- `204`.
- `404` when the id is not a notification of that team that the caller can see.

All three: `403 invalid_access (uniform)` for callers without a role.

---

## 6. Review queue (changes to existing endpoints)

- `GET /review` and `GET /review/:id`: include `ReviewableTeamPost` items for callers allowed by [authorization.md](./authorization.md). Item payload adds `team_account` (basic user), `kind`, and for edits a diff against the published text. `created_by` is the writer.
- `PUT /review/:id/perform/approve_team_post`
  - `200` with the usual perform result; for `topic`/`reply` includes the created post id.
  - `422` with a reason when the content cannot be published (team reverted, team account may no longer post there, post changed since the edit was submitted). The item stays pending.
- `PUT /review/:id/perform/reject_team_post`: `200`; the writer receives a message.

---

## 7. Other changed endpoints

| Endpoint | Change |
|---|---|
| `PUT /g/:id` and admin group update | Turning on open joining, email-domain membership or identity-provider membership for a team group: `403` unless admin; `422` if the team account is a moderator |
| `DELETE /admin/groups/:id` | `422` while the group backs a team account |
| `PUT /admin/users/:id/grant_admin` | `422` for a team account |
| `PUT /admin/users/:id/grant_moderation` | `422` while the team group has an automatic joining option |
| `POST /admin/users/:id/merge` | `422` while either account is a team account |
| `DELETE /admin/users/:id`, `PUT /admin/users/:id/anonymize` | Remove the team link first (same cleanup as revert) |
| `POST /session`, `POST /session/forgot_password`, `POST /u/email-login`, passkey, social login and single sign-on callbacks | For a team account: the same generic failure as an unknown account; no mail is sent |
| Requests with a global API key and `Api-Username` of a team account | `403` |
| `POST /user-api-key` while switched | Key is recorded with the manager; scopes outside the allowed set: `403` |
| FR-039 actions while switched (password, email, second factors, passkeys, linked logins, API keys, export, delete, anonymise, merge, anonymous mode, switching onward, conversion or group link) | `403` |
| Admin webhook create/update | New boolean `include_team_post_writer` (default `false`) |

## 8. Changed serialized payloads

| Serializer | Addition | Included when |
|---|---|---|
| `CurrentUserSerializer` | `team_accounts`: `[{ id, username, name, avatar_template, role, can_switch, category_ids, review_before_publish }]` | Feature on and the user holds at least one role |
| `CurrentUserSerializer` | `team_switch`: `{ team_account_id, actor_username }` | The request is a switched session |
| `CurrentUserSerializer` | `team_unread_notifications` | As `team_accounts` |
| `PostSerializer` | `team_writer`: basic user or `{ removed: true }` | `can_see_team_post_writer?` |
| `PostSerializer` | `team_account_id` | The caller may edit this post as that team |
| `PostRevisionSerializer` | `team_editor` | `can_see_team_post_writer?` |
| `WebHookPostSerializer` | never includes `team_writer`; the delivery job adds it for hooks with `include_team_post_writer` | |
| `AdminDetailedUserSerializer` | `team_account`: `{ group, categories, converted_by, converted_at }`, `can_convert_to_team_account` | Admin |
| `GroupShowSerializer` | `is_team_group`, `can_see_team` | Always (boolean only); `can_see_team` is false for non-team, non-staff |
| Connected-apps listing for a user | `acting_user` | Team app connections |

Frontend `Fields` interfaces and type tests for the affected models change in the same commits as these serializers.
