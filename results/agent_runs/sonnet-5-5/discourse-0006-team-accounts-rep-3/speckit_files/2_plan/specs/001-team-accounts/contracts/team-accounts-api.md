# Contract: Team Accounts HTTP API

Classic Discourse controllers returning JSON (not the JSON:API Kit). All routes require `team_accounts_enabled`, otherwise 404. State changes use POST/PUT/DELETE with CSRF protection. Errors use the standard `{errors: [...], error_type}` shape, with 403 for Guardian failures and 422 for validation or refusal reasons (FR-001 scenarios 4–7).

## Admin
| Method & path | Who | Request | Response |
|---|---|---|---|
| `POST /admin/team_accounts` | admin | `user_id`, `group_id` or `new_group: {name}` (default name `support-team`), `category_ids[]` | 201 `{team_account}` |
| `DELETE /admin/team_accounts/:id` (revert) | admin | none | 200 `{success: "OK"}`; the admin then calls the standard password-reset action with a new email |

Refusals (422, reason in `errors`): already a team account, group already backs a team, user is admin, max count reached, D1 group-safeguard failure.

## Team management
| Method & path | Who | Request | Response |
|---|---|---|---|
| `GET /team_accounts/:id` | team writers, managers, staff | none | `{team_account: {id, username, group, writers, managers, category_ids, review_before_publish, recent_posts, email_warning}}`. `writer` on recent posts only for managers and staff. |
| `PUT /team_accounts/:id` | managers, staff | `category_ids[]`, `review_before_publish` | 200 `{team_account}`; logs to the staff action log; writers get 403 |

## Switching
| Method & path | Who | Notes |
|---|---|---|
| `POST /team_accounts/:id/switch` | managers (not writers) | Exchanges the session token; returns 204 and the client reloads. Logs switch. |
| `POST /team_accounts/switch_back` | a switched session | Returns to the manager's own account; 204. |

## Posting and editing as the team (additions to existing endpoints)
- `POST /posts` accepts `team_account_id`. It is accepted only when the actor is a current, non-suspended, non-silenced writer or manager, the topic is in a team category, not a PM and visible. Otherwise 403. With review on and a writer actor, the response is the standard queued-post shape (`action: "enqueued"`, `pending_post`), the same as the existing queue response. Manager posts publish directly.
- `PUT /posts/:id` accepts `as_team: true`. It requires `post.user_id == team.user_id`, a writer or manager, and a visible non-PM post. With review on and a writer actor it returns `{post, pending: true}` and the published text is unchanged.
- `GET /posts/:id.json` for a team post adds `can_edit_as_team` and `team_writer` (the latter only for managers and staff). `GET /posts/:id/raw` is permitted for writers and managers of a team post they can see.
- `PUT /posts/:id/revisions/...` history payloads include `editor` only for managers and staff.

## Review (existing review endpoints, new type)
`ReviewableTeamPost` uses the standard `PUT /review/:id/perform/:action` with actions `approve_post` and `reject_post`. Approval of a closed or deleted topic returns a failure with a reason.

## Notifications
| Method & path | Who | Notes |
|---|---|---|
| `GET /team_accounts/:id/notifications` | writers, managers | Excludes PM notification types for writers; non-members get 403 |
| `PUT /team_accounts/:id/notifications/mark_read` | writers, managers | `id` optional; marks team notifications read for the team |

## Current-user / site payload additions
- `current_user.team_accounts`: `[{id, username, avatar_template, is_manager}]`, only for members, used by the composer picker and user menu.
- `current_user.switched_from` (`{username}`) while switched, which drives the banner.
- `current_user.team_unread_notifications`, which feeds the combined badge.
- `site.team_category_ids` is not exposed. The picker uses `team_accounts[].category_ids`.

Frontend model types (`Fields` interfaces and type tests) are updated with these serializer additions.
