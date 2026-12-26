# Contract: HTTP API

JSON over the existing Rails routes. Browser requests need CSRF. All endpoints return 404 when `enable_team_accounts` is off, except revert, ending a session, and rejecting a held submission.

"Team" below means the `team_accounts` id. Unless noted, someone without a role gets **404**, not 403, so that private groups and topics are not revealed.

## Administration (site admins; admin API keys with global scope)

| Method and path | Body | Success |
|---|---|---|
| `GET /admin/users/:user_id/team-account/preview?group_id=` | | 200 preview |
| `POST /admin/users/:user_id/team-account` | `group_id` **or** `new_group: {name, owner_usernames[], member_usernames[]}`; `category_ids[]`; `preview_digest` | 201 `{team_account}` |
| `DELETE /admin/users/:user_id/team-account` | `email` (required) | 200 `{success: "OK"}` |

**Preview**

```json
{
  "group_name_suggestion": "support-team",
  "managers": [{"id": 1, "username": "alice"}],
  "writers": {"count": 139, "sample": [{"id": 2, "username": "bob"}]},
  "entry_routes": [
    {"type": "email_domain", "value": "school.example"},
    {"type": "membership_requests"},
    {"type": "associated_group", "value": "idp-staff"}
  ],
  "is_moderator": true,
  "managers_can_read_messages": true,
  "blockers": [],
  "digest": "sha256..."
}
```

`blockers` holds translated reasons, for example admin rights, free joining, the cap, or an email address in use. Creating with blockers returns 422. A stale `preview_digest` returns 409 with a new preview.

## Team settings (managers and staff)

| Method and path | Body | Success |
|---|---|---|
| `GET /team-accounts/:id` | | 200 [team page](#team-page) (writers too) |
| `GET /team-accounts/:id/members?role=&offset=` | | 200 paginated |
| `GET /team-accounts/:id/posts?before=` | | 200 recent posts the viewer can read |
| `PUT /team-accounts/:id` | `review_before_publish`, `category_ids[]` | 200 `{team_account}` |

A writer who sends `PUT` gets 403. Adding a category that the person or the team account cannot read returns 422. Existing categories the person cannot read are kept, and are reported to them only as a count.

### Team page

```json
{
  "team_account": {
    "id": 7,
    "user": {"id": 50, "username": "Support", "avatar_template": "..."},
    "role": "writer",
    "review_before_publish": true,
    "category_ids": [3, 9],
    "hidden_category_count": 0,
    "can_manage": false
  }
}
```

## Posting and editing as the team (writers and managers, not switched)

| Method and path | Body | Success |
|---|---|---|
| `POST /team-accounts/:id/posts` | Reply: `topic_id`, `raw`, `reply_to_post_number?`. Topic: `title`, `category_id`, `raw`, `tags[]?`. Both: `locale?`, `draft_key?`, `image_sizes?`, typing durations | 200, same shape as `POST /posts?nested_post=true` |
| `GET /team-accounts/:id/posts/:post_id` | | 200 `{raw, title, category_id, tags, version}` |
| `PUT /team-accounts/:id/posts/:post_id` | `raw?`, `original_text`, `title?`, `original_title?`, `category_id?`, `tags[]?`, `original_tags[]?`, `reply_to_post_number?`, `edit_reason?`, `locale?` | 200 |

**Published**: `{"success": true, "action": "create_post", "post": {...}}`. `post.username` is the team.

**Held**: `{"success": true, "action": "enqueued", "team_submission": {"id": 12, "status": "pending"}}`

**Errors**

| Status | When |
|---|---|
| 400 | A parameter outside the allowlist, or a personal message target |
| 403 `team_role_required` | The person had a role when the composer opened but has none now. Only returned if they can read the topic, so the composer can keep the text and explain |
| 404 | No role and cannot read the target, or the target is not a team post |
| 409 | The post, title or tags changed since loading |
| 422 | Validation, not a team category, content the person cannot reference, or the team account may not post |
| 429 | The team account's rate limit |

**API keys**: The request is attributed to the acting user. Granular admin keys need the new `team_accounts:post` scope. User API keys need `write`, including for the `GET`. An admin key naming the team account itself as `Api-Username` is refused with 403.

## Held submissions

These use `/review` and `PUT /review/:id/perform/:action` with `version`.

- `approve_submission`: publishes. Returns 409 `team_submission_conflict` if the published post changed. The item stays pending.
- `reject_submission`: optional `reject_reason`, shown to the writer.

`ReviewableTeamSubmissionSerializer` adds `team_account`, `written_by`, `submission_action`, `raw`, `cooked`, `title`, `tags`, `category_id`, and for edits `published` (current values) and `diff`.

## Notifications (writers and managers)

| Method and path | Success |
|---|---|
| `GET /team-accounts/:id/notifications?before_created_at=&before_id=` | 200 `{notifications: [... + excerpt], unread_count, load_more_notifications?}` |
| `PUT /team-accounts/:id/notifications/mark-read` with `id`, or without to mark all visible | 200 `{unread_count}` |

An id the person cannot see returns 404 and changes nothing.

## Switching

See [sessions.md](./sessions.md).
