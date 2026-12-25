# Contract: HTTP API

**Feature**: `001-team-accounts` | **Spec**: [../spec.md](../spec.md) | **Authorization rules**: [authorization.md](./authorization.md)

Conventions (repository rules):

- JSON over the site's normal session/CSRF or API-key authentication. State changes use POST/PUT/DELETE.
- `204 No Content` for successful actions that return nothing; `200` with a body when the client needs data; `201` when a resource is created.
- Refusals are `403` (`invalid_access`) unless stated. A resource the caller may not know exists is `404`, identical to a missing one.
- Validation failures are `422` with `{ "errors": [...] }`.
- `:id` in `/team-accounts/:id` is `team_accounts.id`.
- Every endpoint re-evaluates the caller's role and good standing at call time ([authorization.md](./authorization.md)). Nothing here trusts a role sent by the client.
- Unless stated, endpoints return `404` when `enable_team_accounts` is off.

---

## A. Admin: conversion, reversion, recovery

Admin only. Moderators and team managers receive `404` from the admin route constraint, as for other `/admin` routes. Revert, recover and list work when the feature is off.

### A1. `POST /admin/users/:user_id/team-account/preview`

Checks a proposed conversion without changing anything.

Request (one of `group_id` / `new_group_name`):

```json
{ "group_id": 41, "category_ids": [5, 9] }
```

Response `200`:

```json
{
  "suggested_group_name": "support-team",
  "manager_count": 2,
  "writer_count": 7,
  "open_enrolment_routes": ["public_admission", "automatic_membership_email_domains"],
  "membership_requests_enabled": true,
  "account_is_moderator": false,
  "blockers": [],
  "acknowledgement": "b1946ac92492d2347c6235b4d2611184"
}
```

- `blockers` holds machine-readable reasons the conversion would be refused: `admin_account`, `system_account`, `own_account`, `already_team_account`, `automatic_group`, `group_in_use`, `limit_reached`, `moderator_with_open_enrolment`, `invalid_account`. When non-empty, `acknowledgement` is `null`.
- `acknowledgement` is a digest of the manager ids, writer ids, enrolment routes, account id and group id.

### A2. `POST /admin/users/:user_id/team-account`

Converts the account.

```json
{ "group_id": 41, "category_ids": [5, 9], "acknowledgement": "b1946ac92492d2347c6235b4d2611184" }
```

or with `"new_group_name": "support-team"` instead of `group_id`.

- `201` → the team account (shape B1).
- `409` `{ "error_type": "acknowledgement_stale" }` when the digest no longer matches the group's current state; the client must call A1 again.
- `422` with the blocker reasons when a precondition fails (including the site limit, stating the limit).
- Effects: FR-002, FR-005, FR-006; staff action log `convert_to_team_account`.

### A3. `DELETE /admin/users/:user_id/team-account`

Reverts. `204`. `404` when the account is not a team account. Effects: FR-010; staff action log `revert_team_account`.

### A4. `POST /admin/users/:user_id/team-account/recovery`

Sets a new address on a reverted account and sends one password reset to it.

```json
{ "email": "new-owner@example.com" }
```

- `204`.
- `422` when the address is invalid, taken, or not allowed by the site's email rules.
- `403` unless the account is a reverted team account still holding its placeholder address.
- The reset email is addressed only to the supplied address. Staff action log `recover_team_account`.

### A5. `GET /admin/team-accounts`

Lists every team account, including when the feature is off.

```json
{
  "team_accounts": [
    {
      "id": 3,
      "user": { "id": 120, "username": "Support", "avatar_template": "...", "moderator": false },
      "group": { "id": 41, "name": "support-team" },
      "review_before_publish": true,
      "category_ids": [5, 9],
      "manager_count": 2,
      "writer_count": 7,
      "converted_by": { "id": 1, "username": "admin" },
      "created_at": "2027-01-20T10:00:00Z"
    }
  ],
  "max_team_accounts": 10
}
```

### A6. `GET /admin/team-accounts/:id/switches`

Switch records for one team account, newest first, cursor-paged. Keyed by team account user so it remains available after reversion via `?user_id=`.

```json
{
  "switches": [
    {
      "id": 88,
      "manager": { "id": 77, "username": "alice" },
      "started_at": "2027-02-01T09:00:00Z",
      "ended_at": "2027-02-01T17:05:00Z",
      "end_reason": "switched_back",
      "client_ip": "203.0.113.4"
    }
  ]
}
```

---

## B. Team page

### B1. `GET /team-accounts/:id`

Team tab data. Members of the team and staff; others `404`.

```json
{
  "team_account": {
    "id": 3,
    "user": { "id": 120, "username": "Support", "name": "Support", "avatar_template": "..." },
    "group": { "id": 41, "name": "support-team" },
    "review_before_publish": true,
    "category_ids": [5, 9],
    "managers": [{ "id": 77, "username": "alice", "avatar_template": "..." }],
    "writers": [{ "id": 78, "username": "bob", "avatar_template": "..." }],
    "can_manage": true,
    "can_switch": true,
    "can_see_writers": true
  }
}
```

- `category_ids` contains only categories the caller can see.
- `managers` / `writers` are returned here to team members and staff regardless of the group's member-list visibility setting (FR-040).

### B2. `PUT /team-accounts/:id`

Managers and staff.

```json
{ "review_before_publish": false, "category_ids": [5] }
```

- `200` → shape B1.
- `category_ids` is intersected with categories the caller can see; the result replaces the stored set.
- Each changed attribute writes its staff action log entry with the caller as actor.
- A writer receives `403`.

### B3. `GET /team-accounts/:id/posts`

Recent team posts with their writers. Attribution audience only (current managers of this team, staff); others `403`. Cursor-paged (`before`).

```json
{
  "posts": [
    {
      "id": 9001,
      "topic_id": 300,
      "post_number": 4,
      "topic_title": "Refund policy",
      "excerpt": "…",
      "created_at": "2027-02-02T12:00:00Z",
      "writer": { "id": 78, "username": "bob", "avatar_template": "..." },
      "source": "acting"
    }
  ]
}
```

- Only posts the caller can see as themselves are returned.
- `writer` is `null` when the writer was removed.

### B4. `GET /team-accounts/:id/held-items`

The caller's **own** held items for this team. Writers and managers.

```json
{
  "held_items": [
    { "id": 555, "kind": "reply", "topic_id": 300, "status": "pending", "raw": "…", "created_at": "…", "reject_reason": null }
  ]
}
```

`kind` is `topic`, `reply` or `edit`. Never includes another person's items, the decider's identity, or queue counts.

---

## C. Acting as the team (existing endpoints, one new parameter)

`as_team_account_id` is honoured on exactly these three endpoints. It is ignored everywhere else. API-key and user-API-key scopes apply to these actions as they do today (FR-024).

Permitted fields when `as_team_account_id` is present: `raw`, `title`, `category`, `tags`, `topic_id`, `reply_to_post_number`, `locale`, `draft_key`, `typing_duration_msecs`, `composer_open_duration_msecs`, `edit_reason`, `original_text`, and plugin-registered post parameters. Any of `archetype` (other than regular), `target_recipients`, `whisper`, `is_warning`, `no_bump`, `shared_draft`, `visible`, `bypass_bump`, `skip_validations`, `import_mode`, `created_at`, `embed_url`, `external_id` makes the request `403`.

### C1. `POST /posts` with `as_team_account_id`

```json
{ "raw": "Thanks — fixed in 3.2.", "topic_id": 300, "as_team_account_id": 3 }
```

- Published: `200`, the normal create response; the post's `username`/`user_id` are the team account's; `team_written_by_me: true`.
- Held for team review: `200` `{ "action": "enqueued", "pending_post": { "id": 555, "raw": "…", "created_at": "…" }, "team_review": true }`.
- Held by the site's own approval rules: the existing `enqueued` response.
- Refused: `403` with no detail about the topic when the caller cannot see it; `422` for validation errors; `429` for per-person or team rate limits.

### C2. `PUT /posts/:id` with `as_team_account_id`

```json
{ "post": { "raw": "Updated answer", "edit_reason": "new version" }, "as_team_account_id": 3 }
```

- Published: `200`, the normal update response.
- Held: `202` `{ "action": "enqueued", "held_item_id": 556, "team_review": true }`; the published post is unchanged.
- `403` when the post's author is not that team account, when the caller cannot see the post, or when the team account may not edit it (time limit, locked). `409` on the existing edit-conflict check.

### C3. `PUT /t/:topic_id` with `as_team_account_id`

Title, category and tags of a topic whose first post is authored by the team account. Same responses as C2. Moving category additionally requires that the caller can see the destination category.

---

## D. Switching

### D1. `POST /team-accounts/:id/switch`

Managers only (plus FR-029). `204`. The session cookie is unchanged; subsequent requests on this session are served as the team account. Creates a switch record.

`403` with `error_type`:

| `error_type` | When |
|---|---|
| `not_manager` | caller is not an owner of the team group (also returned to non-members as `404`) |
| `staff_required` | the team account is a moderator and the caller is not staff |
| `team_account_unavailable` | the team account is suspended or inactive |
| `not_allowed_in_this_session` | API credential, impersonated session, anonymous mode, or already switched |

### D2. `DELETE /team-accounts/switch`

Switch back. `204`. Always succeeds for a switched session, including when the feature is off or the team was reverted; a no-op `204` otherwise. Accepts no parameter that names an account.

### While switched

- `GET /session/current.json` (and the preloaded current user) is the team account, with `switched_team_account` set ([client-payloads.md](./client-payloads.md)).
- These existing actions respond `403` (FR-032): set/change password; email change (create, confirm); second-factor, security-key and passkey management; account linking; API key and user-API-key creation other than D3; MCP OAuth authorisation; calendar subscription creation; browser push subscription; account deletion; anonymisation; `POST /u/toggle-anon`; D1; any `as_team_account_id` request.
- `DELETE /session/:username` ends this browser session only.

### D3. Mobile app connection — existing `/user-api-key` flow

When performed in a switched session:

- Requested scopes are reduced to the intersection with `push`, `notifications`, `session_info`. If nothing remains: `403`.
- The created key belongs to the team account and is recorded against the manager.
- The device-authorisation variant of the flow is not available while switched (`403`).

A request authenticated by such a key is refused with `403` and the key revoked as soon as its manager no longer passes the switch check.

---

## E. Team notifications

Writers and managers of the team in good standing; everyone else `404`.

### E1. `GET /team-accounts/:id/notifications`

Query: `limit`, `before` (cursor), `filter` (`unread`), `recent` (menu list).

```json
{
  "notifications": [ { "id": 1, "notification_type": 1, "read": false, "topic_id": 300, "post_number": 5, "slug": "refund-policy", "fancy_title": "Refund policy", "data": { "display_username": "customer1", "excerpt": "…" }, "created_at": "…" } ],
  "load_more_notifications": "/team-accounts/3/notifications?before=…"
}
```

The list is already filtered to what this caller may see (authorization §5). Items the caller may not see are absent, not redacted.

### E2. `GET /team-accounts/:id/notifications/totals`

```json
{ "unread_notifications": 4, "unread_high_priority_notifications": 1 }
```

Counts cover only what the caller may see.

### E3. `PUT /team-accounts/:id/notifications/mark-read`

```json
{ "id": 1 }
```

or `{}` to mark everything the caller may see. `204`. An id outside the caller's visible set is `404`. Marks the team account's notification read (read for the whole team).

### E4. MessageBus `/team-notifications/:team_account_id`

Restricted to the team group. Payload `{}` — a signal to refetch E2. No titles, excerpts or counts.

---

## F. Review queue (existing `/review` endpoints)

Two new reviewable types appear in the existing endpoints for site staff and for current managers of the item's team:

- `GET /review`, `GET /review/:id`, `GET /review/count` — include `ReviewableTeamPost` and `ReviewableTeamPostEdit` for those callers only. A team manager who is not staff sees only their own teams' items of these two types and nothing else in the queue.
- `PUT /review/:id/perform/:action_id` — actions `approve_team_item`, `reject_team_item` (optional `reject_reason`).
- `PUT /review/:id` (editing the payload) — not available for these types.
- `DELETE /review/:id` — not available for these types.

Serialised item (additions to the base reviewable shape):

```json
{
  "type": "ReviewableTeamPostEdit",
  "team_account": { "id": 3, "username": "Support" },
  "created_by": { "id": 78, "username": "bob" },
  "kind": "edit",
  "post_id": 9001,
  "payload": { "raw": "…", "title": null, "category_id": null, "tags": null, "edit_reason": "…" },
  "current": { "raw": "…", "title": "…", "category_id": 5, "tags": ["billing"] },
  "stale": false
}
```

`approve_team_item` → `422` `{ "error_type": "stale_edit" }` when `stale` is true.

---

## G. Existing endpoints whose behaviour changes for a team account

| Endpoint | Change |
|---|---|
| `POST /session` (password), passkey login, `POST /u/email-login`, `GET/POST /session/email-login/:token`, login-code create/verify, `POST /session/forgot_password`, password-reset pages, `POST /u/admin-login`, account activation, OAuth callback, DiscourseConnect login, one-time-password login | A team account is treated exactly as a non-existent account; response body and status are identical to the unknown-account case; no email is queued |
| Any request with `Api-Key` + `Api-Username`/`Api-User-Id` naming a team account | `403` |
| Any request with a user API key owned by a team account | `403` unless it is a valid D3 connection |
| `GET /posts/:id.json`, topic JSON, `GET /posts/:id/revisions/:n.json` | add `team_writer` / `team_written_by_me` / `can_edit_as_team` per [client-payloads.md](./client-payloads.md) |
| `GET /u/:username.json` own security data / session list for a team account | switched sessions are listed with `switched_by` |
| `POST /u/:username/preferences/revoke-auth-token` on a team account | ends switched sessions (clears the switch); does not destroy managers' own sessions |
| `DELETE /admin/users/:id`, anonymise, merge; `DELETE /admin/groups/:id` | `403`/`422` with reason `team_account` while the team exists |
| `PUT /groups/:id` | `422` when enabling free joining or email-domain membership on a group backing a moderator team account |
| `PUT /admin/users/:id/grant_admin` | refused for a team account |
| `PUT /admin/users/:id/grant_moderation` | refused for a team account whose group has open enrolment |
| Incoming mail (`POST /admin/email/handle_mail`, POP3 poller) | mail whose sender resolves to a team account, or that is the site's own outgoing mail, is rejected and logged |
