# Contract: HTTP API

Ordinary Discourse JSON. All state-changing routes need CSRF protection for browser sessions. With `team_accounts_enabled` off, every route here returns 404 except revert, which admins still need for rollback.

Errors use the standard shape: `{ "errors": [...], "error_type": "..." }`.

## Posts

### `POST /posts.json`

Adds one optional parameter, `team_account_id`. With it, only these are accepted; any other content parameter returns 400:

`raw`, `topic_id`, `reply_to_post_number`, `title`, `category`, `tags`, `locale`, `draft_key`, `image_sizes`, `typing_duration_msecs`, `composer_open_duration_msecs`, `composer_version`, `nested_post`

| Result | Status | Body |
|---|---|---|
| Published | 200 | As today; the author is the team account |
| Held | 200 | `{ "action": "enqueued", "success": true, "pending_post": { … } }` |
| Not allowed (role, place, suspended, impersonating) | 403 | `error_type: "invalid_access"` |
| Validation failure | 422 | As today |

Without `team_account_id`, the post is by the current user. An API request whose own user **is** a team account is refused with 403 before reaching any controller.

### `PUT /posts/:id.json`

Adds `team_account_id` (inside or beside `post`). Accepts `post[raw]`, `post[original_text]`, `post[edit_reason]`, `post[locale]`, `title`, `post[category_id]`, `tags`.

Published: 200, as today. Held: 202 with `{ "action": "enqueued", "pending_post": { … } }`. A changed original returns 409, as today.

### `GET /team-accounts/:id/posts/:post_id.json`

Loads a post for editing. Same permission as editing it.

```json
{ "id": 12, "topic_id": 3, "post_number": 1, "version": 4, "raw": "…",
  "title": "…", "category_id": 7, "tags": [{ "id": 1, "name": "faq" }], "locale": null }
```

`title`, `category_id` and `tags` appear only for first posts. Returns 404, never 403, for any post the person could not edit, so its existence is not confirmed.

## Teams

| Route | Who | Purpose |
|---|---|---|
| `GET /team-accounts/:id.json` | Team, staff | Team tab: writers and managers, categories, review setting, edit window, `can_*` flags |
| `PUT /team-accounts/:id.json` | Managers, staff | `review_required`, `category_ids`. Returns the updated team |
| `GET /team-accounts/:id/recent-posts.json?before=` | Team, staff | Recent team posts the viewer can see, with permitted attribution |
| `GET /team-accounts/:id/sessions.json` | Managers, staff | Open switched sessions and connected apps, with the manager, device and last use |
| `DELETE /team-accounts/:id/sessions/:session_id.json` | Managers, staff | Ends it; 204. The person is signed out |
| `GET /team-accounts/:id/switches.json` | Managers, staff | Switch log |

Member lists are paginated by the existing group members endpoint; this response has counts and the first page only.

## Switching

`POST /team-accounts/:id/switch.json` → 204. Managers only, from a browser session. Rotates the session cookie. The client then does a full page load.

`DELETE /team-accounts/switch.json` → 204. Returns to the person's own account, or signs out entirely if that account may no longer sign in.

Both are refused with 403 for API and user API requests. There is no `GET` form.

When a switched session stops being valid, the next request is treated as signed out, with the existing `Discourse-Logged-Out` header.

**`Discourse-Expected-User-Id`** (optional request header): if present on a state-changing request and different from the current user's id, the response is 409 with `error_type: "identity_changed"` and nothing is done.

## Submissions

Reviewers use the existing `/review` endpoints. `ReviewableTeamSubmission` adds to the standard reviewable JSON:

```json
{ "type": "ReviewableTeamSubmission",
  "payload": { "kind": "edit", "raw": "…", "title": "…" },
  "team_account": { "id": 1, "username": "Support" },
  "submitted_by": { "id": 9, "username": "alice" },
  "conflict": { "fingerprint": "…", "current": { "raw": "…" }, "base": { "raw": "…" } } }
```

`conflict` is present only when the content changed after submission.

`PUT /review/:id/perform/approve?version=&acknowledged_fingerprint=` returns 409 with `error_type: "team_submission_conflict"` and the current `conflict` when the fingerprint is missing or out of date. `reject` takes an optional `reject_reason`, which is shown to the writer.

| Route | Who | Purpose |
|---|---|---|
| `GET /team-accounts/submissions.json` | Self | The current person's own submissions and outcomes |
| `DELETE /team-accounts/submissions/:id.json` | Its writer | Withdraw; 204. 409 if already decided |

These work even after the writer has left the team.

## Notifications

| Route | Purpose |
|---|---|
| `GET /team-accounts/:id/notifications.json?limit=&before_created_at=&before_id=` | Visible notifications, in the existing notification format |
| `GET /team-accounts/notification-counts.json` | `{ "counts": { "1": 4 } }` for all the person's teams |
| `PUT /team-accounts/:id/notifications/mark-read.json` | `id` for one; omit it for all visible |

Writers and managers only. Marking a notification that is not visible to the person returns 404.

MessageBus channel `/team-account/:id/notifications` is limited to the team group and carries only `{ "changed": true }`.

## Conversion

Admins only. Routes are under `/admin` with `AdminConstraint`, and the services check again.

`GET /admin/users/:id/team-account/preview.json?group_id=`

```json
{ "blockers": [{ "code": "group_public_admission", "message": "…" }],
  "suggested_group_name": "support_team",
  "writers_count": 12, "managers_count": 2,
  "email_domains": ["example.com"], "account_is_moderator": true,
  "private_messages_count": 340, "edit_window_minutes": 43200,
  "fingerprint": "…" }
```

`POST /admin/users/:id/team-account.json` with `category_ids`, `review_required`, `fingerprint`, and either `group_id` or `new_group: { name, owner_usernames, usernames }`.

Returns 201 with the team. Returns 409 if the members, owners, joining rules or moderator status changed since the preview, so the admin never confirms out-of-date numbers. Returns 422 with `blockers` if conversion is not allowed. `writers_count` is everyone in the group who can post, including managers.

`DELETE /admin/users/:id/team-account.json` with `email` → 200. The address must be valid and unused. The account stays inactive until it is confirmed.

## Additions to existing responses

| Response | Field | Included for |
|---|---|---|
| Current user | `team_accounts`: `[{ id, user_id, username, avatar_template, group_name, category_ids, review_required, can_switch }]` | People on a team |
| Current user | `switched_team`: `{ id, person: { username } }` | Switched sessions |
| Topic details | `can_create_post_as_team_ids` | People on a team |
| Post | `team_edit_account_id` | Those who can edit it as the team |
| Post, revision | `team_attribution`: `{ written_by, edited_by, approved_by }`; a deleted person is `{ "former_member": true }` | Permitted viewers |
| Group | `team_account`: `{ id, username }` | The team and staff |
| Admin user | `team_account`, `can_convert_to_team_account` | Admins |

`written_by` is the author of the post; `edited_by` lists the people behind later edits.
