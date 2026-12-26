# Contract: Deal-team API (accounts)

OCS API for signed-in accounts of the instance. Base: `/ocs/v2.php/apps/datarooms/api/v1`. Standard OCS envelope, JSON, CSRF/`OCS-APIRequest` rules of the server. The machine-readable form is the generated `apps/datarooms/openapi.json`.

**Authorisation** is checked first in every action by `RoomAccessService` against the caller's deal-team role (spec FR-047). Column *Needs*: `A` admin, `E` editor, `V` viewer (each includes the roles to its left), `C` may create rooms, `O` room owner.

**Errors**

| Status | Meaning |
|---|---|
| 400 | Validation failed; `message` names the field and, for limits, the limit |
| 403 | Caller is in the deal team but the role does not allow the action; or caller may not create rooms |
| 404 | Room unknown, or caller is not in its deal team (not distinguished) |
| 409 | Conflict: folder already in/around a room, address already in another group, last owner/admin rules |

Rooms are addressed by `{roomId}` (internal ID, accounts only). IDs in this API are never usable on visitor routes.

## Rooms

| Method | Path | Needs | Purpose |
|---|---|---|---|
| GET | `/rooms` | — | Rooms where the caller is in the deal team |
| POST | `/rooms` | C + share right on folder | Create from `folderId`, `name`, `deadline`, `ndaText`, optional `opensAt`, `team[]` |
| GET | `/rooms/by-node/{fileId}` | owner of the node, or V | Whether the folder is a room, its name and owner (FR-010) |
| GET | `/rooms/{roomId}` | V | Room details; webhook fields and other admin-only settings only for A |
| PUT | `/rooms/{roomId}` | A | Name, deadline, opening date, watermark template |
| PUT | `/rooms/{roomId}/nda` | A | Replace NDA text; increments version |
| POST | `/rooms/{roomId}/open` | A | Draft/Closed → Open; refuses past deadline and failed sharing-policy check |
| POST | `/rooms/{roomId}/close` | A | Open → Closed |
| PUT | `/rooms/{roomId}/owner` | O | Hand ownership to another admin (`uid`) |
| DELETE | `/rooms/{roomId}` | A | Delete room; password confirmation required |

Room object: `id, token, link, name, state, opensAt, deadline, timezone, ownerUid, ndaVersion, watermarkTemplate, participantLimit, role` (caller's role), and for A: `ndaText, webhook { url, hasSecret }`. The secret is never part of any response.

## Deal team

| Method | Path | Needs | Purpose |
|---|---|---|---|
| GET | `/rooms/{roomId}/team` | V | List members |
| POST | `/rooms/{roomId}/team` | A | Add `uid` with `role` |
| PUT | `/rooms/{roomId}/team/{uid}` | A | Change role (not the owner's) |
| DELETE | `/rooms/{roomId}/team/{uid}` | A | Remove (not the owner) |

## Bidder groups and grants

| Method | Path | Needs | Purpose |
|---|---|---|---|
| GET | `/rooms/{roomId}/groups` | V | Groups with participant counts |
| POST | `/rooms/{roomId}/groups` | A | Create (`name`); 400 with the limit when the maximum is reached |
| PUT | `/rooms/{roomId}/groups/{groupId}` | A | Rename |
| DELETE | `/rooms/{roomId}/groups/{groupId}` | A | Delete with grants and participants |
| GET | `/rooms/{roomId}/groups/{groupId}/grants` | A | List grants |
| PUT | `/rooms/{roomId}/groups/{groupId}/grants/{folderId}` | A | Set `level` (`view` \| `download`); folder must be inside the room |
| DELETE | `/rooms/{roomId}/groups/{groupId}/grants/{folderId}` | A | Remove grant |
| GET | `/rooms/{roomId}/groups/{groupId}/preview` | A | Room home as that group sees it (tree + index); creates no activity |

`{groupId}` must belong to `{roomId}`; otherwise 404.

## Participants (whole room)

| Method | Path | Needs | Purpose |
|---|---|---|---|
| GET | `/rooms/{roomId}/participants` | A | All participants: email, group, role, inviter, NDA version and time |
| POST | `/rooms/{roomId}/groups/{groupId}/participants` | A | Invite `email`; first of a group becomes lead; 400 with the limit when full; 409 if the address is in another group |
| PUT | `/rooms/{roomId}/participants/{participantId}` | A | Set `role` (`lead` \| `member`) |
| DELETE | `/rooms/{roomId}/participants/{participantId}` | A | Remove |

Invitations take no free text (FR-030).

## Documents and index

| Method | Path | Needs | Purpose |
|---|---|---|---|
| GET | `/rooms/{roomId}/tree?folder={fileId}` | V | Children of a room folder with index numbers |
| GET | `/rooms/{roomId}/documents/{fileId}` | V | Metadata, page count, render status |
| GET | `/rooms/{roomId}/documents/{fileId}/pages/{page}` | V | Page image, no watermark |
| GET | `/rooms/{roomId}/documents/{fileId}/download` | V | Original file |
| PUT | `/rooms/{roomId}/order/{folderId}` | E | Ordered list of child file IDs; all must be children of that folder inside the room |
| GET | `/rooms/{roomId}/index?format=pdf\|xlsx` | V | Complete index |

`{fileId}` is resolved inside the room folder only; anything else is 404.

## Activity

| Method | Path | Needs | Purpose |
|---|---|---|---|
| GET | `/rooms/{roomId}/activity?group=&participant=&type=&cursor=&limit=` | V | Events, newest first |
| GET | `/rooms/{roomId}/activity/summary` | V | Totals per group and per visitor (views, time spent, downloads) |
| GET | `/rooms/{roomId}/activity/export` | V | CSV of the same events; formula-safe |

## Webhook

| Method | Path | Needs | Purpose |
|---|---|---|---|
| GET | `/rooms/{roomId}/webhook` | A | `{ url, hasSecret }` |
| PUT | `/rooms/{roomId}/webhook` | A | Set `url` and optionally `secret`; omitting `secret` keeps it, `null` removes it; refused by the destination policy with 400 |
| DELETE | `/rooms/{roomId}/webhook` | A | Remove address and secret |
| POST | `/rooms/{roomId}/webhook/test` | A | Send sample event; returns `{ status, excerpt }` — `excerpt` is plain text, at most 256 characters; 400 and no request when the policy refuses |

## Capabilities

`datarooms: { canCreate: bool }` — present only while the app is enabled; used by the Files action.
