# Contract: Management API (authenticated, OCS)

Base: `/ocs/v2.php/apps/dataroom/api/v1`. Standard OCS envelope; CSRF/auth per AppFramework. Roles: **admin** (room admin), **editor**, **viewer**, **creator** (allowed by admin setting). Role checks (`RoomPermissionService`) run before any work. Documented in `apps/dataroom/openapi.json`.

| Method & path | Role | Purpose |
|---|---|---|
| `POST /rooms` `{folderId,name,deadline,timezone,ndaText,openAt?}` | creator + share permission on folder | Create Draft room; 403 without share permission; 409 on overlap |
| `GET /rooms`, `GET /rooms/{id}` | team | |
| `PUT /rooms/{id}` | admin | settings, NDA text (bumps version), watermark template |
| `POST /rooms/{id}/open`, `/close`, `/reopen`; `DELETE /rooms/{id}` | admin | lifecycle |
| `POST /rooms/{id}/transfer` `{uid}` | admin | hand over ownership |
| `GET/POST/PUT/DELETE /rooms/{id}/team` | admin | deal-team members and roles |
| `GET/POST/PUT/DELETE /rooms/{id}/groups` | admin | bidder groups (≤ limit) |
| `PUT /rooms/{id}/groups/{gid}/grants` `{folderId, level|null}` | admin | set/remove grant |
| `GET /rooms/{id}/preview/{gid}/…` | admin | preview as group: same visitor routes with `preview` flag, no events, no identities |
| `GET /rooms/{id}/participants`, `POST …` `{groupId,email,role}` | admin | all groups, with inviter; invite into any group |
| `PUT/DELETE /rooms/{id}/participants/{pid}` | admin | role change/removal |
| `PUT /rooms/{id}/index/order` `{parentId, orderedIds[]}` | admin, editor | reorder |
| `GET /rooms/{id}/index.{pdf|xlsx}` | any team role | full index |
| `GET /rooms/{id}/activity?group&participant&from&to` | any team role | paginated events; `GET …/activity.csv` sanitised |
| `GET/PUT /rooms/{id}/webhook`, `POST …/webhook/test`, `GET …/webhook/deliveries` | admin only | secret write-only; test returns status + ≤2 KiB excerpt |
| `GET/PUT /settings` (admin settings; delegated section) | instance admin / delegated | creator groups, default template, limits, sender name, webhook allowlist |

Errors: 400 validation (limits, bad template, bad URL), 403 role, 404 unknown room, 409 overlap/ownership/last-lead conflicts.
