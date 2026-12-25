# Contract: Team Accounts HTTP API

Classic Discourse controllers (not JSON:API Kit). All endpoints require feature `team_accounts_enabled` (else 404/403) and respect session or API-key auth. Success codes follow repo conventions (200 JSON, 204 for actions without a body).

## Admin
- `GET /admin/team-accounts` — list of team accounts (id, username, group, categories, review setting). Admin only.
- `POST /admin/team-accounts` — body `{ username | user_id, group_id | new_group: {name?}, category_ids[], review_before_publish? }` → 201 with team account. Errors 422: admin account, already team, group already used, limit reached (names the limit). Admin only.
- `DELETE /admin/team-accounts/:id` — revert → 204. Ends switched sessions.

## Manager/staff
- `PUT /team-accounts/:id` — `{ category_ids[], review_before_publish }` → 200. Managers (group owners) and staff only; logs to staff action log.
- `GET /team-accounts/:id` — team summary (writers, managers, categories, setting; recent posts with writers only for managers/staff).

## Posting / editing
- `POST /posts.json`, `POST /posts` (topic create) — optional `as_team_account=<user id>`. 403 if not writer/manager, not team category, or team user cannot post; 422 rate limit uses team's limits. Review on + writer ⇒ response `{action: "enqueued"}` as existing queued-post response.
- `PUT /posts/:id.json` — optional `as_team_account`; 403 if post not authored by the team, writer when review on, or team user cannot edit.
- `GET /posts/:id.json`, `GET /posts/:id/raw` — optional `as_team_account`; only team-authored posts visible to team user; never PMs.

## Switching
- `POST /team-accounts/:id/switch` — managers only; 204; sets switched session. Refused when already switched/anonymous (422).
- `POST /team-accounts/switch-back` — 204.

## Notifications
- `GET /team-accounts/:id/notifications` — writers/managers; PM-derived notifications for managers only; 403 otherwise.
- `PUT /team-accounts/:id/notifications/mark-read` — marks read for the team.

## Serializer additions
- Post: `written_by` ({id, username}) only for team managers/staff.
- CurrentUser: `team_accounts` ([{id, username, avatar_template, role: writer|manager, review_before_publish, category_ids}]), `switched_by` (when switched), `team_unread_count`.
- Group: `team_account` summary when team group.
- Sessions: `switched_by` username.
Update the corresponding frontend `Fields` interfaces and type tests in the same change.

## Open decision: writer in API and webhook payloads (FR-034)
`written_by` is omitted from webhook payloads and from API-key requests. A dedicated scope that releases it to specific consumers has not been defined yet; until it is, no consumer receives the writer.
