# Contract: Deal-team API (OCS, authenticated Nextcloud users)

Base: `/ocs/v2.php/apps/dataroom/api/v1`. Auth: normal Nextcloud session/app password with CSRF. Every method first calls `PermissionService` (role in parentheses) before reading or writing. Unauthorised-for-room callers receive 404, not 403, when they are not on the team.

| Method & path | Role | Purpose |
|---|---|---|
| `POST /rooms` {fileId, name, deadline, timezone, ndaText} | creator group + read+share on folder | Create Draft room (FR-001..003) |
| `GET /rooms`, `GET /rooms/{uuid}` | team | List/read |
| `PUT /rooms/{uuid}` (settings, NDA, watermark) | admin | Bumps `nda_version` when NDA text changes |
| `DELETE /rooms/{uuid}` | admin | FR-006 |
| `POST /rooms/{uuid}/state` {open\|close\|reopen} | admin | Lifecycle |
| `POST /rooms/{uuid}/owner` {uid} | admin | Transfer ownership |
| `GET/POST/PUT/DELETE /rooms/{uuid}/team` | admin | Internal members |
| `GET/POST/PUT/DELETE /rooms/{uuid}/groups[/{id}]` | admin | ≤ max groups |
| `PUT /rooms/{uuid}/groups/{id}/grants` [{fileId, level}] | admin | Replace grants |
| `GET/POST/DELETE /rooms/{uuid}/participants[?groupId]` | admin (all groups) | With inviter shown |
| `PUT /rooms/{uuid}/index/order` | editor+ | Reorder |
| `GET /rooms/{uuid}/index.{pdf,xlsx}` | team | Full index |
| `GET /rooms/{uuid}/preview/{groupId}/…` | admin | Preview as group, same code path as visitor APIs with a synthetic group context, no events written |
| `GET /rooms/{uuid}/activity[?groupId&participantId&cursor]`, `GET …/activity.csv` | admin/editor/viewer | FR-028 |
| `PUT /rooms/{uuid}/webhook` {url, secret?}, `POST …/webhook/test` | admin | FR-029..032; secret write-only |

Errors: 400 validation, 401 unauthenticated, 404 unknown or not on team, 409 conflicts (folder already in room, group limit, email already in room), 429 throttled. Admin settings (creator groups, defaults, allow-list) are in the admin settings page via `IDelegatedSettings`.

The machine-readable form is generated into `apps/dataroom/openapi.json` from controller annotations.
