# HTTP API Contract: Team Accounts

**Feature**: `001-team-accounts` | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

Conventions: JSON, CSRF-protected for browser sessions, and standard Discourse error shape `{ errors: [..], error_type? }`. "Team request" below means any request that carries `as_team_account_id` or hits `/team-accounts/*`.

**Common gate for every team request** (evaluated server-side on every call, FR-011/FR-018):

1. `SiteSetting.enable_team_accounts` → else **404**.
2. Signed in, not a team account itself and not in a switched session (switched sessions act as the team directly, not "as team") → else **403**.
3. The `TeamAccount` exists → else **404**.
4. The actor is a current member or owner of the team group (live query) → else **403** `{ error_type: "invalid_access" }`.
5. API callers: an admin `ApiKey` acts for its `api_username` user, who must pass (4). A `UserApiKey` needs the `team_accounts` scope → else **403**.

---

## Admin

### `POST /admin/users/:user_id/team-account` — convert (FR-003 – FR-006, FR-010)

Admin only (`AdminConstraint`, plus `guardian.ensure_can_convert_to_team_account!(user)`).

Request:

```json
{ "group_id": 42, "new_group_name": null, "category_ids": [5, 7] }
```

Exactly one of `group_id` or `new_group_name` is required. `new_group_name` defaults client-side to `<username>-team`.

- **201** `{ "team_account": TeamAccountDetail }`
- **422** with a translated reason, and nothing is changed: `admin_user`, `system_user`, `already_team_account`, `user_in_group`, `user_in_other_team_group`, `group_already_linked`, `automatic_group`, `group_public_admission`, `moderator_group_self_service`, `max_reached`, `categories_required`, `feature_disabled`.

### `DELETE /admin/users/:user_id/team-account` — revert (FR-009, FR-010)

- **204**. Effects are listed in [data-model lifecycle](../data-model.md#lifecycle-summary).
- **404** if the user is not a team account.

### Sign-in refusal (FR-007)

There is no new endpoint. `POST /session`, `POST /session/email-login/:token`, `PUT /u/password-reset/:token`, `/auth/:provider/callback`, `/session/sso_login`, `POST /user-api-key`, `POST /user-api-key/otp` and admin `ApiKey` `api_username=<team>` all return the same failure shape as invalid credentials or **403**. A team account never receives a session cookie or key, except through the switch endpoints below.

---

## Posting and editing as the team

### `POST /posts` with `as_team_account_id` (FR-017 – FR-021, FR-027)

There are additional params on the existing endpoint. Only these keys are honoured when `as_team_account_id` is set: `raw`, `title`, `topic_id`, `category`, `tags[]`, `reply_to_post_number`, `image_sizes`, `typing_duration_msecs`, `composer_open_duration_msecs`, `composer_version`, `draft_key`, `locale`. All others are ignored.

Extra checks on top of the common gate (each failure → **403**, except where noted):

- The topic is not a PM. For a new topic, the archetype is regular.
- `topic.category_id` (or `category`) is a team category. Managers are subject to the same rule for **new** posts. The manager exception (FR-024) applies to edits only.
- The actor can see the topic or category.
- The actor is not suspended or silenced, and the team account is not suspended or silenced (→ **403** with `team_account_silenced` / `actor_silenced` messages for the composer).
- Tags are permitted for both the actor and the team account.

Then creation runs as the team account. Rate limit, slow mode or validation failures return the existing **422** / **429** shapes, evaluated for the team account.

Responses (existing `NewPostResultSerializer`):

- Published: `{ action: "create_post", post: {..., "team_actor": {...} } }`
- Held (review on, actor is a writer): `{ action: "enqueued", pending_post: {...}, pending_count, reason: "team_review" }`

### `PUT /posts/:id` with `as_team_account_id` (FR-022 – FR-025, FR-027)

Body as today: `post[raw]`, `post[edit_reason]`, `title`, `post[category_id]`, `tags`, `post[original_text]`.

Extra checks (→ **403**):

- `post.user_id == team.user_id`
- The actor can see the post
- Not a PM
- The topic is in a team category, **or** the actor is a manager

Then the team account's guardian `can_edit?` (time limit, lock, archived) applies → **403** or the existing `too_late_to_edit` **422**. Edit conflict → **409** (existing). Ignored: `bypass_bump`, `post[wiki]`, `post[locked]`, `post[user_id]`.

- Applied: **200** `{ post: PostSerializer }`. The revision is always created and attributed.
- Held: **202** `{ action: "enqueued", reviewable_id, reason: "team_review" }`

### `GET /team-accounts/:id/posts/:post_id/source` — edit-as source (FR-025, FR-026)

Same checks as edit-as, minus the team account's edit rules.

**200**:

```json
{ "post_id": 1, "topic_id": 2, "version": 3, "raw": "...", "title": "only for first post", "category_id": 5, "tags": ["faq"] }
```

**403** for any post not authored by the team or not visible to the actor. There are no other fields (no cooked text, no other posts).

---

## Team management

### `GET /team-accounts/:id` — Team tab data (FR-040)

Team members and staff. **404** for anybody else, including when the group's member list is public.

```json
{
  "team_account": {
    "id": 3, "review_before_publish": true,
    "user": { "id": 9, "username": "support", "avatar_template": "...", "moderator": false },
    "group": { "id": 42, "name": "support-team" },
    "categories": [{ "id": 5, "name": "Help", "slug": "help" }],
    "managers": [BasicUser], "writers": [BasicUser],
    "can_manage": true
  },
  "recent_posts": [{ "post_id": 1, "url": "/t/x/2/3", "excerpt": "...", "created_at": "...", "actor": BasicUser, "approved_by": BasicUser|null }]
}
```

`recent_posts` is filtered to posts the viewer can see and paginated with `?before=<post_id>`. Writers and managers are listed from the group, so membership changes show up immediately (FR-012).

### `PUT /team-accounts/:id` — settings (FR-027, FR-040, FR-010)

Managers of this team, or staff.

```json
{ "review_before_publish": true, "category_ids": [5, 7] }
```

- **200** `{ team_account: ... }`
- **422** `categories_required` / `category_not_found`
- **403** for writers and others

Each change writes a StaffActionLogger entry.

---

## Switching (FR-029 – FR-034)

### `POST /team-accounts/:id/switch`

Managers only, from an authenticated browser session (`with_authenticated_session`). Not allowed from API keys, from a switched session (no chaining), or from an anonymous-mode shadow.

- Moderator team account: the manager must be staff (→ **403** `staff_required`). When 2FA is required, the response is the standard second-factor challenge (**403** `{ second_factor_challenge_nonce }`), and the client completes it through `/session/2fa` and retries with `second_factor_nonce`.
- Team account suspended or silenced → **403**.
- **200** `success_json`. The cookie now holds a team-account token with `switched_by_user_id = manager`. The client does a full page reload.

### `POST /team-accounts/switch-back`

Only valid in a switched session. Exchanges back to the manager's own account with no password.

- **200** `success_json`
- **403** if the session is not switched

If the manager is no longer a manager, the switched session is destroyed and the client is logged out (**403** plus `/logout` MessageBus).

### Switched-session restrictions (FR-033, Story 5 AS-4)

While `switched_by_user_id` is present, these return **403** `switched_session_restricted`: `PUT /u/:username/preferences/email`, `/u/:username/preferences/username`, password change and reset, the second-factor endpoints (`/u/second_factors*`, `/u/create_second_factor_*`, `/u/enable_second_factor_totp`, security keys and passkeys), associated-account connect and revoke, MCP authorization creation, and `POST /team-accounts/:id/switch` (no chaining). `POST /user-api-key` is allowed only for the mobile app client with notification-safe scopes (`notifications, session_info, push, one_time_password, message_bus, read`). It records `created_by_user_id`.

`GET /u/:team/preferences/account` auth-token list: each `UserAuthToken` row gains `switched_by: { username }`.

---

## Team notifications (FR-035 – FR-037)

### `GET /team-accounts/:id/notifications?limit=30&offset=0`

Common gate. A non-member gets **403** (FR-037). The response matches the existing user-menu notification list shape:

```json
{ "notifications": [Notification], "load_more_notifications": "...", "total_rows_notifications": 42 }
```

Per-viewer filtering rules are in [research R-12](../research.md#r-12-team-notification-tab-fr-035--fr-037).

### `GET /team-accounts/:id/notifications/totals`

`{ "unread": 7 }` (filtered, capped at 99)

### `PUT /team-accounts/:id/notifications/mark-read`

Body: `{ "id": 123 }` or `{}` for all *visible-to-viewer* notifications.

- **204**
- **404** for a notification that is not visible to this viewer

### MessageBus

- `/team-notifications/:team_account_id`: payload `{ unread }`, published to current members' `user_ids` on new notifications and on mark-read.
- `/logout/:team_user_id`: published when a switched session is revoked.

---

## Attribution on existing payloads

| Payload | Field | Visible to |
|---|---|---|
| `PostSerializer` (topic view, single post, `/posts/:id.json`) | `team_actor: { id, username, avatar_template } \| absent`, `can_edit_as_team: boolean \| absent` | Team members of that post's team, and staff. Absent for everyone else. |
| `PostRevisionSerializer`, search, RSS, user activity, `/posts.json` latest, embed | — | Never (FR-039) |
| `WebHookPostSerializer` (`post_created`, `post_edited`) | `team_actor_id`, `team_actor_username` | Webhook consumers (admin-configured, FR-041) |
| Reviewable serializers for `ReviewableTeamPost`/`ReviewableTeamEdit` | `team_actor` | That team's managers, and staff |
| `CurrentUserSerializer` | `team_accounts[]`, `switched_from` | The current user |

**Leak test requirement (SC-005/SC-008)**: a request spec has to assert that `team_actor` and the actor's username are absent from every payload above when the viewer is a non-member, an anonymous visitor, or a member of a *different* team, with the team group's member list public.
