# Contract: Posting and editing as the team (`/posts`)

This extends existing endpoints in `app/controllers/posts_controller.rb`. The new parameter is the same for web sessions and API keys (FR-015).

## Parameter

`as_team_account_id` (integer, optional). If it is absent, behaviour is unchanged. If it is present, the request is evaluated by `TeamAccounts::ActAs`. Any rejection returns `403` (`error_type: "team_account_not_allowed"`) and creates or changes nothing.

---

## `POST /posts` with `as_team_account_id` (FR-014…FR-019, FR-026)

Accepted only when **all** of these hold:
1. `enable_team_accounts` is on, and the team account is not suspended or silenced.
2. The caller is a writer or manager now (one `group_users` lookup), and is not suspended, silenced, inactive or staged (FR-017).
3. The caller is not a team account and not an anonymous shadow (FR-013).
4. The request is a new topic with `category` in the team categories, or a reply with `topic_id` whose topic is in a team category.
5. The topic is not a PM. `archetype=private_message` or `target_recipients` cause a refusal.
6. The team user can create the topic or post there (`Guardian.new(team_user)`).
7. The writer's own `create_post`/`create_topic` rate limiter passes. If it fails, the response is `429`.

Parameter vetting: staff-gated parameters (`is_warning`, `whisper`, `skip_validations`, `import_mode`, `created_at`, `embed_url`, `external_id`, `auto_track`, `target_*`) are evaluated against the **caller's** Guardian (research R4).

| Outcome | Status | Body |
|---|---|---|
| Published | `200` | `NewPostResultSerializer` with `post.username` = team account and `post.team_writer` = caller (the caller passes the attribution check) |
| Queued (review on, caller is a writer) | `200` | `{ "action": "enqueued", "pending_post": {...}, "pending_count": n, "reason": "team_review" }` |
| Refused | `403` | `team_account_not_allowed` |
| Validation errors (length, similar) | `422` | Existing shape |

## `PUT /posts/:id` with `as_team_account_id` (FR-020…FR-024)

Accepted only when:
- `post.user_id == team_account.user_id`;
- the topic is not a PM;
- the post is not deleted;
- the post is in a team category **or** the caller can see the post as themselves;
- the caller is a writer or manager (checked as in 1–3 above);
- with `review_before_publish` on, the caller is a manager. Otherwise the error is `403 team_account_edit_requires_manager`, with a translated message telling the writer that a manager must make the change;
- `TeamAccounts::RestrictedGuardian.new(team_user).can_edit_post?(post)` passes. Locked posts, the edit time limit and archived topics apply as for a regular author (FR-021).

Topic title and category changes on the first post are allowed only if `RestrictedGuardian#can_edit_topic?` allows them **and** the new category is a team category.

The revision is saved as `PostRevisor#revise!(team_user, changes, team_editor: caller)` (research R7).

Response: the same as today. `post.last_editor_id` is the team account.

## Raw loading as the team (FR-022)

| Endpoint | Behaviour with `as_team_account_id` |
|---|---|
| `GET /posts/:id.json` | Raw is included only if the R6 edit predicate passes. Otherwise `403`, and nothing about the post beyond what the caller could already see is returned. |
| `GET /posts/:id/raw` | Same predicate |
| `GET /raw/:topic_id/:post_number` | Not extended. Team raw access is only through the post id endpoints above. |

Without `as_team_account_id`, these endpoints behave as today for the caller.

## Fields added to `PostSerializer` (per viewer)

| Field | Present when |
|---|---|
| `team_writer: {id, username, avatar_template}` | The post has a `team_account_posts` row **and** the viewer is staff, or a writer/manager of that team. Absent otherwise; the key is omitted, not null. |
| `can_edit_as_team: <team_account_id>` | The viewer passes the R6 predicate for that post |

## Revisions

- `GET /posts/:id/revisions/:n.json` is unchanged for everyone. The revision `username` is the team account.
- For staff and team writers/managers, the response also includes `team_editor: {id, username}` (FR-023 / US4-3).

## Webhooks

`post_created` / `post_edited` payloads include `team_writer: {id, username}` for team posts (FR-040).
