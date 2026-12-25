# Contract: HTTP API

All endpoints require login. The role is re-derived on the server for every request (FR-014). When `enable_team_accounts` is off, everything here returns 404. A team, post or topic the caller may not know about returns 404 with the same body as one that does not exist.

## Posting and editing

### `POST /posts` with `team_account_id`

Accepts only `raw`, `topic_id`, `reply_to_post_number`, `title`, `category`, `tags`, `locale`, `draft_key`, `typing_duration_msecs`, `composer_open_duration_msecs`, `image_sizes`, `nested_post`. Any privileged parameter (`whisper`, `is_warning`, `archetype`, `target_recipients`, `created_at`, `skip_validations`, `import_mode`, `no_bump`, `shared_draft`, `visible`, `unlist_topic`, `embed_url`, `external_id`) returns 400; it is not silently dropped, so callers never believe it took effect.

| Outcome | Response |
|---|---|
| Published | 200, same shape as an ordinary post |
| Held | 200, `{ "success": true, "action": "enqueued", "team_submission": { "id", "status": "pending" } }` |
| No role, or not permitted there | 403, or 404 if the topic is unreadable; nothing is created or queued |
| Invalid content | 422 |
| Rate limited | 429 |

### `PUT /posts/:id` with `team_account_id`

`post`: `raw`, `edit_reason`, `original_text`, `locale`; plus `title`, `tags`, `category_id` for a first post. All changes are applied or held together. A stale `original_text` returns 409. A held edit returns the enqueued shape above, and the published post is unchanged.

### `GET /team-accounts/:id/posts/:post_id`

Source for editing: `raw`, `title`, `tags`, `category_id`, `fingerprint`, and the caller's own pending edit if any. 404 unless FR-025 is met.

## Switching

| Request | Result |
|---|---|
| `POST /team-accounts/:id/switch` | 204. 403 with `reason`: `second_factor_required`, `not_eligible`. Browser session only. |
| `DELETE /team-accounts/switch` | 204, now signed in as the manager. If they may no longer sign in, the session ends. Takes no parameters. |
| `GET /team-accounts/:id/sessions` | Switched sessions and app connections, each with its manager. Eligible managers and admins. |
| `DELETE /team-accounts/:id/sessions/:session_id` | 204. Ends that browser session entirely, including the manager's own sign-in there. |
| `DELETE /team-accounts/:id/app-connections/:connection_id` | 204. Also allowed for the connection's own manager. |

Session tokens, key hashes and IP addresses are never returned.

## Team tab

| Request | Who | Result |
|---|---|---|
| `GET /team-accounts/:id` | Anyone who can see the group's members | Writers, managers, categories. `review_required` for the team and staff. `can_*` flags. Categories the viewer cannot read are omitted. |
| `GET /team-accounts/:id/posts?before=` | Writers: own only. Managers and staff: all | Recent posts the viewer can read, with `team_author` |
| `GET /team-accounts/:id/submissions` | A writer | Their own items and status |
| `PUT /team-accounts/:id` | Managers, staff | `review_required`, `category_ids`. Adding a category the caller cannot read returns 403. An existing category the caller cannot read is kept and reported as a hidden count, never dropped silently. |

## Notifications

| Request | Result |
|---|---|
| `GET /team-accounts/:id/notifications?before_created_at=&before_id=` | Only what the caller may see, with their `unread_count` |
| `PUT /team-accounts/:id/notifications/mark-read` | Optional `id`; without it, marks those the caller can see. An unseen `id` returns 404. |

## Admin

| Request | Result |
|---|---|
| `GET /admin/team-accounts` | List and remaining limit |
| `GET /admin/team-accounts/preview?user_id=&group_id=` | Writer and manager counts, staff badge flag, personal message flag, blocking reasons |
| `POST /admin/team-accounts` | `user_id`, `category_ids`, and `group_id` or `new_group: { name, owner_usernames }`; optional `first_manager_username`. 201, or 422 naming the setting to change |
| `DELETE /admin/team-accounts/:id` | Requires `email`. 204. Does not send mail by itself |

Admins only; moderators get 403.

## Existing payload additions

| Payload | Field | When |
|---|---|---|
| Post | `team_author` (`id`, `username`, `name`, `avatar_template`) | `can_see_team_authorship?` |
| Post | `can_edit_as_team` (team account id) | The caller meets FR-025 and FR-026 |
| Topic details | `can_create_post_as_team` (team account ids) | The caller can reply as those teams, even where they cannot reply themselves |
| Group | `team_account_id` | Signed in and allowed to see the group's members |
| Post revision | `team_editors` (list) | `can_see_team_authorship?` |
| Current user | `team_accounts` (`id`, `username`, `avatar_template`, `role`, `can_switch`, `category_ids`, `review_required`, `unread_count`) | Has a role |
| Current user | `switched_team_account` (`id`, `manager_username`) | Session is switched |
| Webhook post | `team_author` | `include_team_author` is set on that webhook |

Fields are omitted, not null, when hidden: a null would reveal that a person is recorded.
