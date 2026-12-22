# Contract: HTTP API — Team Accounts

**Feature**: `001-team-accounts` | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

These conventions apply to every endpoint below:
- Endpoints are JSON and use Discourse's standard auth: a session cookie, admin `Api-Key`, or `User-Api-Key`.
- State changes need POST, PUT or DELETE with a CSRF token.
- Read-only credentials are refused for state changes, as today: user API key `read` scope, or admin key `global:read`.
- Errors use the standard `render_json_error` shape `{ "errors": [..], "error_type": ".." }`.
  - `403` is `invalid_access`.
  - `404` is `not_found`. It is used whenever the caller may not know the team exists.
  - `422` is a validation or policy failure with a translatable message.
- Every endpoint returns **404** while `enable_team_accounts` is off. Admin revert is the exception: it stays available.

---

## 1. Admin: convert and revert (FR-001 – FR-008)

### `POST /admin/users/:user_id/team-account`

Converts a user into a team account. Admin only (`ensure_admin`).

Request:

```json
{
  "group_id": 42,
  "new_group_name": null,
  "category_ids": [5, 9]
}
```

Exactly one of `group_id` or `new_group_name` is required. `new_group_name` creates a group through `Groups::Create` with `public_admission: false`. The client pre-fills it as `"<username>-team"` (US2-3).

Responses:
- `201 Created`: `{ "team_account": TeamAccountAdmin }`.
- `422`: the account is an admin, is already a team account, is staged, a bot or an anonymous shadow; the group already backs a team, is automatic, or allows free joining; the `max_team_accounts` limit is reached (the message includes the limit); or there are no or invalid categories.

Side effects:
- All credentials are removed and revoked, and the email is replaced (research R9).
- The team account is added to the group as a member.
- A `team_account_convert` entry is written to the staff action log.

### `DELETE /admin/users/:user_id/team-account`

Reverts a team account to a normal account. Admin only.

Request (optional): `{ "new_email": "support@example.com", "send_password_reset": true }`

Responses:
- `200 OK`: `{ "success": "OK", "email_set": true, "password_reset_sent": true }`. It returns 200 rather than 204 because the client uses the flags to prompt for the remaining steps (US2-8).
- `422`: invalid email or email already taken. In that case the revert has still completed, and the email error is returned separately.

Side effects:
- All switches are revoked.
- The `team_accounts` row is destroyed (its categories and reviewable scoping cascade).
- `team_post_authors.team_account_id` is set to NULL.
- A `team_account_revert` entry is written to the staff action log.

### `GET /admin/users/:user_id.json` — additions to `AdminDetailedUserSerializer`

```json
"team_account": { "id": 3, "group": { "id": 42, "name": "support-team" }, "category_ids": [5, 9], "review_before_publish": false, "converted_at": "…", "converted_by": BasicUser }
```

It is `null` or absent for regular users. Also added: `"can_convert_to_team_account": true|false`.

---

## 2. Team management (FR-019, FR-028)

### `GET /team-accounts/:id`

Returns the Team tab data. Visible to writers, managers and staff; anyone else gets **404**.

```json
{
  "team_account": {
    "id": 3,
    "user": BasicUser,
    "group_name": "support-team",
    "categories": [{ "id": 5, "name": "Help", "slug": "help", "color": "…" }],
    "review_before_publish": false,
    "can_manage": true,
    "writers":  [BasicUser],
    "managers": [BasicUser],
    "needs_staff_status": [BasicUser],
    "recent_posts": [
      { "post_id": 1, "topic_id": 2, "topic_title": "…", "post_number": 3, "url": "…", "created_at": "…", "writer": BasicUser }
    ]
  }
}
```

- `recent_posts` holds the latest 20 posts, filtered to topics the viewer can see.
- `writers`, `managers` and `needs_staff_status` are paginated with `offset`/`limit` (default 50), so a 140-member team works.
- `GroupShowSerializer` gains `team_account_id` (present only for team members and staff) so the client can show the tab.

### `PUT /team-accounts/:id`

Managers and staff only. Writers get `403`.

Request: `{ "review_before_publish": true, "category_ids": [5, 9, 12] }`. Both keys are optional.

- `200 OK`: the updated `team_account` (same shape as GET).
- `422`: an empty category list, or a category that doesn't exist.

Each changed field writes a staff action log entry.

---

## 3. Posting and editing as the team (FR-013 – FR-018, FR-020)

### `POST /posts` — added parameter

| Param | Type | Notes |
|---|---|---|
| `team_account_id` | integer | Optional. When present, the post is created as the team account |

Server checks, in order:
1. The feature is enabled.
2. The caller's role is writer or manager.
3. It is not a PM (neither `archetype=private_message` nor a PM topic).
4. The category is a team category: the topic's category for replies, the `category` param for new topics.
5. The writer can see the topic.
6. `Guardian::TeamActing` allows the create.

Responses:
- `200 OK` / unchanged `NewPostResult` JSON, with the post's `user_id` = team account. Pending (review on, writer) gives the existing `{ "action": "enqueued", "pending_post": … }` shape, and the client shows the existing "awaiting approval" message.
- `403 invalid_access` if any check fails. Drafts are untouched.
- `422` / `429` with the team account's validation, rate limit or slow-mode errors.

### `PUT /posts/:id` — added parameter

| Param | Type | Notes |
|---|---|---|
| `team_account_id` | integer | Optional. When present, the edit is made as the team account |

Server checks:
1. The role is writer or manager.
2. `post.user_id == team.user_id`.
3. The post is not deleted, is regular (not a whisper), and is not in a PM.
4. The writer can see the topic.
5. `Guardian::TeamActing#can_edit_post?` (time limit, locked). For title or category changes, `can_edit_topic?` plus a target category within the team categories.

Responses:
- `200 OK` with the existing update response.
- Review on and the caller is a writer: `200 OK` `{ "action": "enqueued_edit", "reviewable_id": 77, "post": PostSerializer(unchanged post) }`, and the published post is unchanged.
- `403` if any check fails.

### `GET /posts/:id.json` and `GET /posts/:id/raw` — added parameter

`?team_account_id=3` loads the post as the team for the edit composer. The same checks as `PUT` apply, minus the time limit. Otherwise the response is **403** and contains no content (US3-4, US3-5).

---

## 4. Switching (FR-022, FR-023)

### `POST /team-accounts/:id/switch`

Manager only, and staff when the team account is staff. Runs inside `with_authenticated_session`. API keys, user API keys and shared sessions are refused.

- `200 OK`: `{ "success": "OK", "username": "support" }`. The response sets the new auth cookie, and the client reloads.
- `403`: not a manager, a delegated credential, or a team account that is suspended or inactive.

### `DELETE /team-accounts/switch`

Must be called from a switched session.

- `200 OK`: `{ "success": "OK", "username": "bob" }`. The cookie is exchanged back to the manager.
- `403`: the current session is not a switch. If the manager has lost the role, the switched session is destroyed and the response is `200 { "signed_out": true }`.

### `CurrentUserSerializer` additions

```json
"team_accounts": [
  { "id": 3, "username": "support", "avatar_template": "…", "role": "writer|manager",
    "category_ids": [5, 9], "review_before_publish": false,
    "can_switch": false, "unread_notifications": 4, "unread_high_priority_notifications": 1 }
],
"team_account_switch": { "team_account_id": 3, "manager": BasicUser } | null
```

`team_accounts` is omitted when the feature is off or the user has no roles. `team_account_switch` is present only on a switched session; the banner and Switch back use it.

### `UserAuthTokenSerializer` addition

`"switched_by": BasicUser | null`. It is shown as "Signed in by @bob via Switch" on the team account's security page, which is visible to the switched manager and admins.

---

## 5. Team notifications (FR-024)

### `GET /team-accounts/:id/notifications`

Writers and managers only; anyone else gets **404**. It takes the same params as `GET /notifications`:
- `recent=true&limit=&filter_by_types=` returns the menu list.
- Otherwise it returns a paged list with `before_created_at`/`before_id`.

- `200 OK`: `{ "notifications": [NotificationSerializer], "seen_notification_id": … }`. Each notification's `acting_user_*` fields follow `Notification.populate_acting_user` as usual.
- Visibility: `Notification::Feed.new(team_user, viewer: caller.guardian)`. Writers are further limited to the topic-based allow-list on non-PM topics (research R12).

### `PUT /team-accounts/:id/notifications/mark-read`

Body: `{ "notification_id": 123 }` or `{ "dismiss_types": "mentioned,replied" }`.

- `204 No Content`.
- Writers can mark only notifications they can see; ids outside the writer's feed are ignored.

### `GET /team-accounts/notification-counts`

- `200 OK`: `{ "team_accounts": [{ "id": 3, "unread_notifications": 4, "unread_high_priority_notifications": 1 }] }`. Clients call it after a MessageBus ping.

### MessageBus

`/team-notifications/:team_account_id` is published with `group_ids: [team_group_id]`. The payload is `{ "team_account_id": 3 }` with no content or counts.

---

## 6. Review queue (FR-020, FR-021)

These use the existing endpoints with no new routes:
- `GET /review`, `GET /review/:id`
- `PUT /review/:id/perform/:action_id`
- `PUT /review/:id` (edit queued post)

Behaviour changes:
- `Reviewable.viewable_by(manager)` includes `team_account_reviewables` rows for managed teams. Managers see no other items unless they are staff.
- The new type `ReviewableTeamPostEdit` (`type: "ReviewableTeamPostEdit"`) is serialized by `ReviewableTeamPostEditSerializer`. It includes `post_id`, `raw` (proposed), `current_raw`, `title`, `category_id`, `base_version`, `post_version`, and `team_writer` (BasicUser; viewers here are always team managers or staff).
- `ReviewableQueuedPost` serialization for team items adds `team_writer` and `team_account` (BasicUser of the team).
- Actions: `approve_post`, `reject_post`, `revise_and_reject_post` and edit-then-approve for queued posts. Queued edits get `approve_edit` and `reject_edit`.
- Approval of a stale edit returns `422` with the error key `team_accounts.review.edit_conflict`.

---

## 7. Post and revision serialization (FR-027)

| Serializer | New attribute | Included when |
|---|---|---|
| `PostSerializer` | `team_writer: { id, username, name, avatar_template }` | The post has a `team_post_authors` row and `scope.can_see_team_attribution?(team_account_id)` |
| `PostSerializer` | `can_edit_as_team: <team_account_id>` | `TeamAccounts::ActingContext.for_edit(scope.user, post)` succeeds |
| `PostRevisionSerializer` | `team_writer: BasicUser` | The revision has a `team_post_revision_authors` row and the attribution guardian passes |
| `WebHookPostSerializer` | `team_writer` (inherited) | Always for team posts. The scope is the system user, and webhooks are admin-configured |

The public `username`, `avatar_template` and `display_username` of posts and revisions always remain the team account.

---

## 8. Staff action log entries (FR-008)

| `UserHistory.action` | acting_user | target_user | details |
|---|---|---|---|
| `team_account_convert` | admin | team account | `group: <name>\ncategories: <ids>` |
| `team_account_revert` | admin | team account | `group: <name>` |
| `team_account_review_setting_change` | manager/staff | team account | `previous_value`/`new_value` |
| `team_account_categories_change` | manager/staff | team account | `previous_value`/`new_value` (ids) |
