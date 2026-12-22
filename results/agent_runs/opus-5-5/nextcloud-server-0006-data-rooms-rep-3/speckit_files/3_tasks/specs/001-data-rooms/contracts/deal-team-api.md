# Contract: Deal-team OCS API

Base: `/ocs/v2.php/apps/datarooms/api/v1` — authenticated users, OCS envelope, `OCS-APIRequest: true`.
Declared with `#[ApiRoute]` + `#[NoAdminRequired]`; documented in `apps/datarooms/openapi.json`
(types in `lib/ResponseDefinitions.php`).

**Authorization** (FR-046, enforced by `RoomPermissionMiddleware` before the method body):
the caller must be a `dr_members` row of `{roomId}` with the role listed. A non-member receives
**404** (same as non-existent room). Wrong role → **403**.

Roles: `A` admin, `E` editor, `V` viewer.

## Rooms

| Method & path | Role | Body / query | Success | Errors |
|---|---|---|---|---|
| `GET /rooms` | any member | — | `200 DataRoomsRoom[]` (rooms the caller is member of) | |
| `GET /capabilities` | any user | — | `200 {canCreate: bool}` | |
| `POST /rooms` | allowed creator | `{fileId, name, deadline?, deadlineTz?, opensAt?, ndaText}` | `201 DataRoomsRoom` (state `draft`, caller owner+admin) | 403 not allowed / no share permission; 409 folder already room / nested; 404 folder not visible |
| `GET /rooms/{roomId}` | A,E,V | — | `200 DataRoomsRoom` | 404 |
| `PUT /rooms/{roomId}` | A | `{name?, deadline?, deadlineTz?, opensAt?, ndaText?, watermarkTemplate?}` | `200 DataRoomsRoom` (NDA change → new version) | 400 validation |
| `POST /rooms/{roomId}/open` | A | — | `200` | 409 no NDA / deadline passed / unavailable |
| `POST /rooms/{roomId}/close` | A | — | `200` (`room.closed` event) | |
| `POST /rooms/{roomId}/reopen` | A | `{deadline}` | `200` | 400 deadline in past |
| `DELETE /rooms/{roomId}` | A | — | `200` | |
| `POST /rooms/{roomId}/owner` | A (owner or admin) | `{userId}` | `200` | 400 target not admin |

`DataRoomsRoom`: `{id, token, name, state: 'draft'|'open'|'closed', unavailableReason: string|null,
fileId, path (caller's view, null if not visible to caller), owner, opensAt, deadline, deadlineTz,
ndaVersion, ndaText, watermarkTemplate, role: 'admin'|'editor'|'viewer', visitorUrl}`.

## Deal team

| Method & path | Role | Body | Success | Errors |
|---|---|---|---|---|
| `GET /rooms/{roomId}/members` | A,E,V | — | `200 [{userId, displayName, role, addedBy, addedAt}]` | |
| `POST /rooms/{roomId}/members` | A + own share permission | `{userId, role}` | `201` | 403 no share permission; 409 already member |
| `PUT /rooms/{roomId}/members/{userId}` | A | `{role}` | `200` | 409 last admin / owner |
| `DELETE /rooms/{roomId}/members/{userId}` | A | — | `200` | 409 last admin / owner |

## Bidder groups and grants

| Method & path | Role | Body | Success | Errors |
|---|---|---|---|---|
| `GET /rooms/{roomId}/groups` | A,E,V | — | `200 [{id, name, participantLimit, participantCount}]` | |
| `POST /rooms/{roomId}/groups` | A | `{name, participantLimit?}` | `201` | 409 limit (50) / duplicate name |
| `PUT /rooms/{roomId}/groups/{groupId}` | A | `{name?, participantLimit?}` | `200` | 400 above instance max |
| `DELETE /rooms/{roomId}/groups/{groupId}` | A | — | `200` (ends sessions) | |
| `GET /rooms/{roomId}/grants` | A | — | `200 [{groupId, fileId, level: 'view'|'download'}]` | |
| `PUT /rooms/{roomId}/grants` | A | `{groupId, fileId, level: 'view'|'download'|null}` | `200` (null removes) | 404 folder not in room; 400 not a folder |
| `GET /rooms/{roomId}/preview/{groupId}/tree?folderId=` | A | — | `200 VisitorTree` exactly as visitor endpoint (no events) | |

`{groupId}` is always checked to belong to `{roomId}`; otherwise 404.

## Participants

| Method & path | Role | Body | Success | Errors |
|---|---|---|---|---|
| `GET /rooms/{roomId}/participants?groupId=` | A | — | `200 [{id, groupId, groupName, email, role, invitedBy, invitedAt, ndaVersion, ndaAcceptedAt}]` | |
| `POST /rooms/{roomId}/participants` | A | `{groupId, email, role?}` | `201` + invitation email | 409 email in another group of room; 409 group full |
| `PUT /rooms/{roomId}/participants/{id}` | A | `{role}` | `200` | 409 last lead |
| `DELETE /rooms/{roomId}/participants/{id}` | A | — | `200` (sessions deleted) | 409 last lead |

## Documents, index, viewer (deal team)

| Method & path | Role | Notes |
|---|---|---|
| `GET /rooms/{roomId}/tree?folderId=` | A,E,V | full tree with index numbers and grants summary (A only) |
| `PUT /rooms/{roomId}/order` | A,E | `{parentId, fileIds: int[]}` — sibling order; bumps `positions_version` |
| `GET /rooms/{roomId}/documents/{fileId}` | A,E,V | `{pageCount, status: 'ready'|'preparing'|'unsupported'|'failed', name, indexNumber, size, mtime}` |
| `GET /rooms/{roomId}/documents/{fileId}/pages/{page}?width=` | A,E,V | `image/jpeg`, watermark with account identity (FR-035), `Cache-Control: no-store` |
| `GET /rooms/{roomId}/documents/{fileId}/download` | A,E,V | watermarked PDF or original (FR-046 download row) |
| `GET /rooms/{roomId}/index.{pdf|xlsx}` | A,E,V | full index |

(Binary endpoints are plain `#[FrontpageRoute]` routes under `/apps/datarooms/rooms/{roomId}/…`
returning `FileDisplayResponse`/`StreamResponse`; they use the same middleware.)

## Activity

| Method & path | Role | Notes |
|---|---|---|
| `GET /rooms/{roomId}/activity?groupId=&participantId=&type=&since=&limit=&offset=` | A,E,V | `200 [DataRoomsEvent]` |
| `GET /apps/datarooms/rooms/{roomId}/activity.csv?…` | A,E,V | `text/csv`; cells starting with `= + - @ \t \r` prefixed with `'` (FR-039) |

## Integrations

| Method & path | Role | Body | Success | Errors |
|---|---|---|---|---|
| `GET /rooms/{roomId}/webhook` | A | — | `200 {url, hasSecret, status, statusAt}` (secret never returned) | |
| `PUT /rooms/{roomId}/webhook` | A | `{url|null, secret?: string|null}` (`secret` omitted = unchanged, `null` = remove) | `200` | 400 scheme / local-network refused (clear message) |
| `POST /rooms/{roomId}/webhook/test` | A | — | `200 {status: int|null, excerpt: string|null, error: string|null}`; excerpt ≤ 1024 chars plain text; error generic; redirects not followed | 400 refused destination |

## Audit (FR-008/014/027/045)

Every mutating endpoint dispatches `CriticalActionPerformedEvent` with message and parameters, e.g.
`'Data room "%s" (%d) created by %s on file id %d'`. Webhook URL change logs the URL, never the secret.
