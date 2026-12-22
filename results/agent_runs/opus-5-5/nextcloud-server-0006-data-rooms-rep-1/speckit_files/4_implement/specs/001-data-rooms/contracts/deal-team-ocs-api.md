# Contract: Deal-team OCS API

Base: `/ocs/v2.php/apps/data_rooms/api/v1` — `OCSController`s with `#[ApiRoute]`, `#[NoAdminRequired]`, OpenAPI-annotated (generated into `apps/data_rooms/openapi.json`). JSON envelope is the standard OCS one. Authentication: logged-in Nextcloud account.

**Authorization rule (FR-042)**: every endpoint first loads the room by `roomId` and the caller's `dr_members` row, and checks the role from the table below *before* any read or write. A caller with no membership gets `404` (room existence is not revealed). Insufficient role → `403`.

Roles: `A` = room admin (incl. owner), `E` = editor, `V` = viewer.

## Rooms

| Method & path | Role | Body / params | Result |
|---|---|---|---|
| `GET /rooms` | any member | — | rooms the caller is a member of |
| `POST /rooms` | account in `allowed_groups` | `folderId`, `name`, `deadlineAt?`, `opensAt?`, `ndaText` | `201` room (state DRAFT). `403` if not allowed to create; `400 not_shareable` if folder lacks SHARE permission in the caller's view (US1-2); `409 nested_room` if folder is, is inside, or contains a room (US1-3); `400 invalid_dates` |
| `GET /rooms/{roomId}` | A,E,V | — | room incl. `hasWebhookSecret`, `effectiveState`, `warnings[]` (e.g. `office_watermark_unavailable`, `folder_unavailable`) |
| `PUT /rooms/{roomId}` | A | `name?`, `deadlineAt?`, `opensAt?`, `watermarkTemplate?` | room |
| `POST /rooms/{roomId}/nda` | A | `ndaText` | room with `ndaVersion` + 1 (all visitors must re-accept, US3-5) |
| `POST /rooms/{roomId}/open` · `/close` · `/reopen` | A | `deadlineAt?` on reopen | room |
| `POST /rooms/{roomId}/owner` | A | `userId` (must be an admin with SHARE on folder) | room |
| `DELETE /rooms/{roomId}` | A | — | `200`; folder untouched (FR-006) |
| `GET /folders/{fileId}/room` | any account | — | `{ canCreate: bool, roomId?: int }` for the Files action; `roomId` only if caller is a member |

## Deal team

| Method & path | Role | Body | Notes |
|---|---|---|---|
| `GET /rooms/{roomId}/members` | A,E,V | — | |
| `POST /rooms/{roomId}/members` | A | `userId`, `role` (`admin`/`editor`/`viewer`) | user must exist |
| `PUT /rooms/{roomId}/members/{userId}` | A | `role` | owner cannot be demoted |
| `DELETE /rooms/{roomId}/members/{userId}` | A | — | owner cannot be removed |

## Bidder groups, grants, preview

| Method & path | Role | Body | Notes |
|---|---|---|---|
| `GET /rooms/{roomId}/groups` | A | — | `[{ token, name, participantLimit, participantCount }]` |
| `POST /rooms/{roomId}/groups` | A | `name`, `participantLimit?` | `400 group_limit_reached` (US2-6) |
| `PUT /rooms/{roomId}/groups/{groupToken}` | A | `name?`, `participantLimit?` | |
| `DELETE /rooms/{roomId}/groups/{groupToken}` | A | — | ends sessions of its visitors immediately |
| `GET /rooms/{roomId}/grants` | A | — | `[{ groupToken, fileId, path, level }]` |
| `PUT /rooms/{roomId}/grants` | A | `groupToken`, `fileId`, `level` (`view`/`download`/`none`) | `none` deletes the grant; file must be a folder in the room |
| `GET /rooms/{roomId}/preview/{groupToken}/tree?parentId=` | A | — | exactly the visitor tree for that group; **no events recorded** (FR-012) |

## Participants (deal-team side)

| Method & path | Role | Body | Notes |
|---|---|---|---|
| `GET /rooms/{roomId}/participants` | A | `groupToken?` | `[{ token, email, groupToken, groupName, role, invitedBy, ndaVersion, ndaAcceptedAt }]` (FR-021) |
| `POST /rooms/{roomId}/participants` | A | `groupToken`, `email`, `role` | `400 participant_limit_reached`, `409 email_in_other_group` (FR-022/023); sends invitation mail |
| `PUT /rooms/{roomId}/participants/{token}` | A | `role` | |
| `DELETE /rooms/{roomId}/participants/{token}` | A | — | ends sessions immediately |

## Content for the deal team

| Method & path | Role | Notes |
|---|---|---|
| `GET /rooms/{roomId}/tree?parentId=` | A,E,V | full tree with index numbers |
| `PUT /rooms/{roomId}/order` | A,E | `parentId`, `fileIds[]` (complete ordered list of children) |
| `GET /rooms/{roomId}/index.{pdf\|xlsx}` | A,E,V | full index (US6-4); `#[NoCSRFRequired]` frontpage route variant for direct download |
| `GET /rooms/{roomId}/files/{fileId}/pages/{n}` | A,E,V | page image watermarked with the member's email/display name and group "Deal team" |
| `GET /rooms/{roomId}/files/{fileId}/download` | A,E,V | original file |

## Activity

| Method & path | Role | Notes |
|---|---|---|
| `GET /rooms/{roomId}/activity?groupToken=&participantToken=&type=&since=&limit=&offset=` | A,E,V | events, newest first |
| `GET /rooms/{roomId}/activity.csv?…` | A,E,V | streamed CSV; columns: time (ISO 8601 with zone), type, group, email, index number, path, page, duration seconds, NDA version. Never contains the webhook secret |

## Webhook

| Method & path | Role | Body | Notes |
|---|---|---|---|
| `PUT /rooms/{roomId}/webhook` | A | `url` (nullable), `secret?` (string to set, `""` to remove, omitted to keep) | `400 internal_target_not_allowed` / `400 invalid_url`; response has `hasSecret`, never the secret |
| `POST /rooms/{roomId}/webhook/test` | A | — | `{ status: int\|null, bodyExcerpt: string (≤1024 bytes), error?: string }`; same SSRF policy |

## Error shape

`{ ocs: { meta: { status: "failure", statuscode: <http> }, data: { error: "<code>", message: "<translated text>" } } }`
