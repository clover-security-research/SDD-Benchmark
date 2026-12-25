# Contract: HTTP API

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md) | **Permissions**: [services-and-permissions.md](./services-and-permissions.md)

All endpoints are conventional Rails JSON endpoints (not JSON:API Kit resources). State-changing requests need the usual CSRF token or API credentials. Path names follow the kebab-case style used in `config/routes.rb`; final route strings are fixed during implementation but the methods, parameters, status codes and bodies below are the contract.

Conventions used below:

- **Generic refusal**: `403` with the standard `invalid_access` error body. Used for every "may not act for this team" outcome. The body is identical whether the named account is not a team account, is a reverted team, the sender has no role, the sender is ineligible, or the feature is off (FR-023).
- **Not visible**: `404`, identical to the response for a topic, post or category that does not exist.
- `:team` in a path is the team account's username.

## 1. Changes to existing endpoints

### `POST /posts` — create as the team

New optional parameter:

| Parameter | Type | Meaning |
|-----------|------|---------|
| `as_team_account_id` | integer | User id of the team account to post as. |

Behaviour when the key `as_team_account_id` is present in the request (any value, including blank):

- The request is handled only by the team path. It is never published under the sender's own name.
- Accepted parameters: `raw`, `title`, `topic_id`, `category`, `tags[]`, `reply_to_post_number`, `image_sizes`, `typing_duration_msecs`, `composer_open_duration_msecs`, `locale`, `draft_key`. Any other create parameter → `400`.

| Outcome | Status | Body |
|---------|--------|------|
| Published | `200` | Existing create-post result; `post.user_id`/`username` are the team account's; `post.team_writer` is the sender. |
| Queued (team review or a site rule) | `200` | Existing enqueued result (`action: "enqueued"`, `pending_post`, `pending_count`) with `reason: "team_review"` when the team's setting queued it. |
| Sender may not act for the team; sender is in a switched or impersonated session | `403` | Generic refusal. |
| Topic/category not visible to the sender as themselves | `404` | Not visible. |
| Destination is a personal message | `403` | Generic refusal. |
| Team account may not post there (closed to it, no category permission, suspended/silenced team) | `403`/`422` | The team account's own reason, as the ordinary endpoint would return for that account. |
| Per-person or team rate limit, slow mode | `429` | Existing rate-limit body. |
| Content validation or blocked word | `422` | Existing error body. |

### `PUT /posts/:id` — edit as the team

New optional parameter `as_team_account_id` (top level), with the same key-presence rule.

Accepted: `post[raw]`, `post[edit_reason]`, `post[original_text]`, `image_sizes`; for the first post of a topic started by the team account also `title`, `tags[]`. Anything else (`post[category_id]`, `post[reply_to_post_number]`, `bypass_bump`, plugin parameters) → `400`.

| Outcome | Status | Body |
|---------|--------|------|
| Saved | `200` | Existing `{ post: … }` body; public editor fields show the team account; a revision always exists. |
| Sender may not act for the team | `403` | Generic refusal. |
| Post not visible to the sender as themselves | `404` | Not visible. |
| Post not authored by the team account, or not a regular post | `403` | Generic refusal. |
| Writer on a team with review on | `403` | `team_accounts.errors.manager_must_edit`. |
| Team account's own edit rules refuse (time limit, locked post, slow mode) | `403`/`422`/`429` | The team account's own reason. |
| Edit conflict | `409` | Existing body. |

### Post JSON (`PostSerializer` and subclasses)

| Attribute | Type | Included when |
|-----------|------|---------------|
| `team_writer` | `{ id, username, name, avatar_template }` | The post has an attribution **and** the viewer is staff or has a current role on that team. Otherwise the key is absent. |
| `can_edit_as_team` | integer (team account user id) | The viewer could edit this post as the team right now. Otherwise absent. |

Web hook post payloads never contain `team_writer` unless the hook has `include_team_writer` (see §6).

### Post revision JSON (`PostRevisionSerializer`)

| Attribute | Type | Included when |
|-----------|------|---------------|
| `team_editor` | `{ id, username, name, avatar_template }` | The revision has an edit attribution and the viewer is staff or has a current role on that team. |

`username`, `display_username`, `avatar_template` continue to describe the team account.

### Current user JSON (`CurrentUserSerializer`)

| Attribute | Type | Included when |
|-----------|------|---------------|
| `team_accounts` | array of `{ id, username, name, avatar_template, role: "writer"\|"manager", category_ids: [int], review_before_publish: bool, can_switch: bool, group_name }` | Feature on, own (not switched, not impersonated) session, at least one role. |
| `team_switch` | `{ manager_username, team_username }` | The session is switched. |

### Session list (`UserAuthTokenSerializer`, team account's security preferences)

For a team account the list contains the managers' switched sessions. Each entry adds `switched_by_username`. Revoking an entry ends the switch for that session; it does not sign the manager out.

### `POST /user-api-key` (and the device-authorisation variant)

In a switched session: allowed only when every requested scope is in `read`, `write`, `push`, `notifications`, `message_bus`, `session_info`; otherwise `403`. The created key records the manager. `one_time_password` endpoints → `403`.

### Group update (`PUT /groups/:id`, admin groups endpoints, groups API)

Setting `public_admission: true` on a group that backs a team account → `422` with `team_accounts.errors.group_public_admission`. Deleting such a group → `422` with `team_accounts.errors.group_in_use`.

### Review queue (`GET /review`, `PUT /review/:id/perform/:action`)

`ReviewableTeamPost` items appear for staff and, when `team_review_only`, for current managers of the team. Serialized fields add `team_account: { id, username }`, `writer: { id, username, avatar_template }`, `writer_left_team: bool`. Actions: `approve_post`, `reject_post`. A failed approval re-check → `422` with the reason; the item stays pending.

## 2. Switching

### `POST /team-accounts/:team/switch`

Starts working as the team in the current browser session.

| Outcome | Status |
|---------|--------|
| Switched | `200` `{ success: "OK" }`; the client reloads. |
| Not an eligible manager; API or user-API credential; impersonated or already switched session | `403` generic refusal |
| Second factor required for the team's access level and not set up on the manager's account | `403` `team_accounts.errors.second_factor_required` |

Rate limited per person.

### `DELETE /team-accounts/switch`

Switches back. `200` in a switched session; `200` no-op otherwise. Always returns to the token's owner.

### Any request in a switched session whose switch is no longer valid

`403` with error type `team_switch_ended`; the pointer is cleared and the client reloads as the manager.

## 3. Team notifications

### `GET /team-accounts/:team/notifications`

Query: `limit`, `offset`/`before` and `filter` as on `GET /notifications`.

`200` `{ notifications: [NotificationSerializer…], total_rows_notifications, load_more_notifications }` containing only what the caller may see (manager: all; writer: topic notifications outside personal messages that the writer can see as themselves).

No role → `403` generic refusal.

### `GET /team-accounts/notification-totals`

`200` `{ teams: [{ id, unread_notifications }] }` for every team the caller has a role on, counted over the same visible set.

### `PUT /team-accounts/:team/notifications/mark-read`

Body: `id` (one notification) or none (all visible to the caller).

`204` on success. An `id` outside the caller's visible set → `404`. No role → `403`.

## 4. Team page

### `GET /g/:group_name/team`

| Viewer | Body |
|--------|------|
| Anyone who can see the group, when it backs a team account | `{ team: { id, username, name, avatar_template, categories: [id], review_before_publish, recent_posts: [BasicPost…] } }` — no writers on posts; `members` present only as the group's `members_visibility_level` allows. |
| Writer, manager, staff | Additionally `recent_posts[].team_writer`, `managers`, `writers`, `ineligible_members: [{ user, reason }]`, `without_managers: bool`, `can_edit_settings: bool`. |

Group has no team account, or feature off → `404`.

### `PUT /team-accounts/:team`

Body: `review_before_publish` (bool), `category_ids` (array of ints).

`200` with the updated team object. Caller is not a current manager of the team or staff → `403`. Unknown category id → `422`.

## 5. Admin

Admin-only (moderators and team managers get `404`/`403` exactly as for other admin-only routes).

### `GET /admin/users/:user_id/team-account/preview`

Query: `group_id` (existing group) or `new_group_name`.

`200`:

```json
{
  "user": { "id": 1, "username": "Support", "trust_level": 2, "moderator": false,
            "groups": [{ "id": 1, "name": "…" }] },
  "group": { "id": 2, "name": "support-team", "new": false,
             "owners": [{ "id": 1, "username": "…" }], "members": [{ "id": 1, "username": "…" }],
             "join_methods": ["owners_add", "membership_requests", "email_domains:example.com"] },
  "removed_credentials": ["password", "second_factors", "passkeys", "associated_accounts",
                          "api_keys", "sessions", "secondary_emails"],
  "blocking_errors": []
}
```

`blocking_errors` lists every refusal reason from FR-006, FR-007, FR-009 that currently applies.

### `POST /admin/users/:user_id/team-account`

Body: exactly one of `group_id` / `new_group_name`; `category_ids[]`; `confirmed: true`.

`201` with the team object. Refusals → `422` with one of: `feature_disabled`, `limit_reached`, `already_team_account`, `own_account`, `admin_account`, `system_account`, `anonymous_shadow`, `staged`, `suspended`, `inactive`, `not_approved`, `group_automatic`, `group_in_use`, `group_public_admission`, `not_confirmed`.

### `DELETE /admin/users/:user_id/team-account`

Body: `confirmed: true`. `204`. Not a team account → `404`.

### Existing admin user actions

Delete, anonymise, merge, grant admin on a team account → `403`/`422` with `team_accounts.errors.revert_first`. Assigning a real email address or sending a password reset → refused while the `team_accounts` row exists; allowed after revert.

### Web hooks admin (`POST`/`PUT /admin/api/web_hooks`)

New boolean `include_team_writer`.

## 6. Web hook payloads

Post events delivered to a hook with `include_team_writer: true` add `post.team_writer: { id, username }`. All other hooks receive no writer field.

## 7. MessageBus

| Channel | Audience | Payload |
|---------|----------|---------|
| `/team-accounts/notifications` | user ids of the team group | `{ team_id }` only — no counts, titles or excerpts. Clients refetch totals. |
| `/team-accounts/switch-ended` | the manager | `{}` — client reloads. |
