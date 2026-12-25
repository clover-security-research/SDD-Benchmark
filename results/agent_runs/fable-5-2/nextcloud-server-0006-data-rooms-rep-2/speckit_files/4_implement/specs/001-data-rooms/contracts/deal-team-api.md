# Contract: Deal-team and administration API

Authenticated OCS API of the app, base `/ocs/v2.php/apps/data_rooms/api/v1`. Routes are declared with `#[ApiRoute]` and described in `apps/data_rooms/openapi.json`. Standard platform rules apply: signed-in account, CSRF token or `OCS-APIRequest` header, JSON bodies.

## Rules that apply to every route below `/rooms/{token}`

- `{token}` is the room's random token. `{groupId}` and `{participantId}` are random public ids; numeric row ids are never accepted or returned.
- The caller's row in the deal team is read for each request. Not on the team: `404`. On the team with a role below the one listed: `403`. A route without a declared role is refused.
- `{groupId}`, `{participantId}` and `{fileId}` are looked up within the room of `{token}`; anything else is `404`.
- Every change listed in FR-073 writes an audit entry with the acting account before the response is sent.

Roles: **A** room admin, **E** editor, **V** viewer, **O** owner only. A higher role includes the lower ones.

## Room lifecycle

| Method and path | Role | Purpose | Notes |
|---|---|---|---|
| `GET /eligibility/{fileId}` | signed in | May the caller turn this folder into a room? | `{ allowed: bool }`; drives the Files action (FR-002) |
| `POST /rooms` | signed in | Create a draft room | Body `fileId`, `name`, `ndaText?`, `openAt?`, `deadline?`. Checks, before anything is written: creator group, right to share the folder, right to share by link, folder readable and not encrypted, no room on, above or below the folder. `403` when a right is missing; `409` with one fixed message for any nesting conflict |
| `GET /rooms` | signed in | Rooms the caller is on the team of | |
| `GET /nodes/{fileId}/room` | reaches the folder in Files | Is this folder a data room, and who owns it? | `{ isRoom, ownerDisplayName }` only (FR-010) |
| `GET /rooms/{token}` | V | Room details | Never contains the webhook secret; webhook fields only for A |
| `PATCH /rooms/{token}` | A | Name, `openAt`, `deadline`, watermark template | Template without `{email}`: `400`. Deadline in the past: `400` |
| `PUT /rooms/{token}/nda` | A | Replace the NDA text | Creates a new version |
| `POST /rooms/{token}/open` | A | Open | `409` without NDA text or while suspended |
| `POST /rooms/{token}/close` | A | Close | |
| `POST /rooms/{token}/reopen` | A | Reopen | Body `deadline?`; a kept or new deadline must be in the future |
| `POST /rooms/{token}/owner` | O | Hand over ownership | Body `uid` of a room admin who has the right to share the folder; former owner stays admin |
| `POST /rooms/{token}/takeover` | A | Take over a suspended room | Caller must have the right to share the folder |
| `DELETE /rooms/{token}` | A | Delete the room | Folder and files stay |

## Deal team

| Method and path | Role | Purpose | Notes |
|---|---|---|---|
| `GET /rooms/{token}/team` | V | List members | |
| `GET /rooms/{token}/team/search?q=` | A | Find accounts to add | Uses the platform's sharee search and its restrictions (FR-007) |
| `POST /rooms/{token}/team` | A | Add `uid` with `role` | Re-checks the sharing restrictions on the server |
| `PATCH /rooms/{token}/team/{uid}` | A | Change role | Owner's row: `409` |
| `DELETE /rooms/{token}/team/{uid}` | A | Remove | Owner's row: `409` |

## Bidder groups, grants, preview

| Method and path | Role | Purpose | Notes |
|---|---|---|---|
| `GET /rooms/{token}/groups` | A | List groups with participant counts | |
| `POST /rooms/{token}/groups` | A | Create | `409` at the instance maximum |
| `PATCH /rooms/{token}/groups/{groupId}` | A | Rename | |
| `DELETE /rooms/{token}/groups/{groupId}` | A | Delete with grants, participants, sessions | |
| `GET /rooms/{token}/grants` | A | All grants of the room | |
| `PUT /rooms/{token}/groups/{groupId}/grants/{fileId}` | A | Set level `view` or `download` | `fileId` must be a folder inside the room on the room's storage, else `404` |
| `DELETE /rooms/{token}/groups/{groupId}/grants/{fileId}` | A | Remove grant | |
| `GET /rooms/{token}/preview/{groupId}/tree?folder=` | A | Room home and folders as the group would see them | Same output as the visitor tree; read-only; records nothing (FR-021) |

## Participants

| Method and path | Role | Purpose | Notes |
|---|---|---|---|
| `GET /rooms/{token}/participants` | A | All participants with group, role, inviter, NDA status | |
| `POST /rooms/{token}/groups/{groupId}/participants` | A | Invite `email` as `lead` or `member` | Duplicate in the group: `409`; at the limit: `409`; sends the invitation |
| `PATCH /rooms/{token}/participants/{participantId}` | A | Change role | May replace the last lead |
| `DELETE /rooms/{token}/participants/{participantId}` | A | Remove | Ends their sessions |

## Content, viewer, index

| Method and path | Role | Purpose | Notes |
|---|---|---|---|
| `GET /rooms/{token}/tree?folder=` | V | Folder listing with index numbers | Full room |
| `GET /rooms/{token}/search?q=` | V | Search by name | |
| `GET /rooms/{token}/documents/{fileId}` | V | Document metadata: name, index number, type, page count or "not renderable" | |
| `GET /rooms/{token}/documents/{fileId}/pages/{n}` | V | Page image watermarked with the caller's account | `Cache-Control: no-store` |
| `GET /rooms/{token}/documents/{fileId}/download` | V | PDF and Office: watermarked PDF; other types: original | Fails rather than falling back |
| `PUT /rooms/{token}/index/{folderId}/order` | E | New order of a folder's items | Body: complete list of the folder's file ids |
| `GET /rooms/{token}/index?format=pdf\|xlsx` | V | Room index, every document | See [exports.md](./exports.md) |

## Activity

| Method and path | Role | Purpose | Notes |
|---|---|---|---|
| `GET /rooms/{token}/activity?group=&participant=&type=&cursor=` | V | Events, newest first | |
| `GET /rooms/{token}/activity/summary` | V | Per visitor and per group: sign-ins, documents viewed, time spent, downloads | |
| `GET /rooms/{token}/activity/export` | V | CSV | See [exports.md](./exports.md) |

## Integrations (webhook)

| Method and path | Role | Purpose | Notes |
|---|---|---|---|
| `GET /rooms/{token}/webhook` | A | `{ url, hasSecret, lastStatus, lastError, lastAt }` | The secret is never returned (FR-068) |
| `PUT /rooms/{token}/webhook` | A | Set `url` and optionally `secret` | Destination not allowed or wrong scheme: `400` with "destination not allowed"; nothing is contacted |
| `DELETE /rooms/{token}/webhook` | A | Remove | |
| `POST /rooms/{token}/webhook/test` | A | Send the sample event | Rate limited. Returns `{ status, excerpt }`, excerpt at most 500 characters of plain text. See [webhook-events.md](./webhook-events.md) |

## Administration → Data rooms

| Method and path | Access | Purpose |
|---|---|---|
| `GET /settings` | Instance admin or delegated group (`#[AuthorizedAdminSetting]`) | Read the settings of FR-070 |
| `PUT /settings` | same | Change them; each changed key is written to the audit log with old and new value, except that webhook destinations are logged as a list |

Validation: limits are positive integers; the default template must contain `{email}`; approved destinations are `host` or `host:port` without scheme, path or wildcard.

## Files integration (front end)

- File action *Turn into data room* on folders, offered when `GET /eligibility/{fileId}` allows it; the server check on `POST /rooms` is the one that counts.
- Section in the sharing tab of the Files sidebar fed by `GET /nodes/{fileId}/room`.
- Room management page at `/apps/data_rooms/rooms/{token}` with tabs *Documents*, *Bidder groups*, *Participants*, *Activity*, *Integrations*, *Settings*; tabs are shown by role, access is decided by the API.
