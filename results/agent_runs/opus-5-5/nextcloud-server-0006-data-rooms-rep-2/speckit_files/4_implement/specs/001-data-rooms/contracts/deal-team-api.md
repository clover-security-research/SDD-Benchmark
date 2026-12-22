# Contract: Deal-team and administration API

**Feature**: `001-data-rooms` | Related: [data-model.md](../data-model.md), [research.md](../research.md)

OCS endpoints under `/ocs/v2.php/apps/datarooms/api/v1`, declared with `#[ApiRoute]` and documented in `apps/datarooms/openapi.json` (generated with `composer run openapi`). All require a logged-in internal account (`#[NoAdminRequired]`) unless noted. Request header `OCS-APIRequest: true`. Responses use the OCS envelope; shapes below show `ocs.data`.

## Authorisation

Every action first calls `RoomPermissionService::require($room, $user, $action)` before reading or changing anything (FR-060, R-18). A room the account is not a deal-team member of → `404` (no existence oracle). Insufficient role → `403`.

| Action key | admin | editor | viewer |
|---|---|---|---|
| `room.read`, `room.read_documents`, `room.download`, `index.read`, `activity.read` | ✔ | ✔ | ✔ |
| `index.reorder` | ✔ | ✔ | |
| `room.manage` (settings, state, delete, ownership, deal team), `groups.manage`, `grants.manage`, `participants.manage`, `webhook.manage`, `preview_as_group` | ✔ | | |

## Common objects

```jsonc
// Room
{ "id": "k3J9…", "name": "Project Falcon", "state": "draft|open|closed", "unavailable": false,
  "opensAt": 1767225600 | null, "deadline": 1769904000, "deadlineTimeZone": "Europe/Berlin",
  "ndaText": "…", "ndaVersion": 2, "watermarkTemplate": "{email} · {group} · {datetime}",
  "owner": "marc", "myRole": "admin|editor|viewer", "folder": { "fileId": 123, "path": "/Deals/Falcon" },
  "visitorUrl": "https://cloud.example/apps/datarooms/r/k3J9…",
  "webhook": { "url": "https://crm.example/hook" | null, "hasSecret": true, "lastStatus": 200 | null, "lastAt": 1767… | null } }
// BidderGroup
{ "id": "a8Fz…", "name": "Northwind Capital", "participantLimit": 25, "participantCount": 4 }
// Grant
{ "groupId": "a8Fz…", "nodeId": "Qm2x…", "level": "view|download" }
// Participant
{ "id": "p7Lq…", "groupId": "a8Fz…", "email": "jana@northwind.example", "role": "lead|member",
  "status": "active|removed", "invitedBy": { "type": "user|participant", "id": "marc", "displayName": "Marc" },
  "invitedAt": 1767…, "ndaAcceptedVersion": 2 | null, "ndaAcceptedAt": 1767… | null, "lastSignInAt": 1767… | null }
// IndexEntry
{ "nodeId": "Qm2x…", "number": "4.2.7", "groupNumber": "2.1.3" | null, "name": "…", "path": "4 Commercial/…",
  "type": "folder|file", "mimetype": "application/pdf", "size": 1234, "mtime": 1767…,
  "level": "view|download|container" | null }
```

The webhook secret is never returned (`hasSecret` only, FR-059/A-9).

## Rooms

| Method & path | Action | Body / query | Success | Errors |
|---|---|---|---|---|
| `GET /rooms` | member of room | – | `Room[]` (rooms where caller is deal-team member) | |
| `POST /rooms` | creation right (R-17) | `{fileId, name, deadline, deadlineTimeZone?, opensAt?, ndaText, watermarkTemplate?}` | `201 Room` (state draft; caller owner+admin) | `403` not allowed to create (US1-4); `400` with `error`: `not_a_folder`, `not_shareable` (US1-2), `already_room`, `nested_room` (US1-3), `link_sharing_disabled`, `invalid_deadline`, `invalid_template`; `404` folder not visible to caller |
| `GET /rooms/{roomId}` | `room.read` | | `Room` | |
| `PUT /rooms/{roomId}` | `room.manage` | any of `name, deadline, deadlineTimeZone, opensAt, ndaText, watermarkTemplate` | `Room`; changed `ndaText` → `ndaVersion+1` | `400` validation |
| `POST /rooms/{roomId}/open` | `room.manage` | | `Room` | `400 nda_missing` |
| `POST /rooms/{roomId}/close` | `room.manage` | | `Room` | |
| `POST /rooms/{roomId}/reopen` | `room.manage` | `{deadline?}` | `Room` | `400 invalid_deadline` |
| `POST /rooms/{roomId}/transfer` | owner only | `{userId}` (must be an admin) | `Room` | `400 not_admin`, `400 not_shareable` (R-03) |
| `POST /rooms/{roomId}/reconnect` | `room.manage` | | `Room` (new link share by caller) | `400 not_shareable` |
| `DELETE /rooms/{roomId}` | `room.manage` | | `200` | |

## Deal team

| Method & path | Action | Body | Success | Errors |
|---|---|---|---|---|
| `GET /rooms/{roomId}/members` | `room.read` | | `[{userId, displayName, role, addedBy, addedAt}]` | |
| `POST /rooms/{roomId}/members` | `room.manage` | `{userId, role}` | `201` | `400 unknown_user`, `400 already_member` |
| `PUT /rooms/{roomId}/members/{userId}` | `room.manage` | `{role}` | `200` | `400 last_admin`, `400 owner_must_be_admin` |
| `DELETE /rooms/{roomId}/members/{userId}` | `room.manage` | | `200` | `400 last_admin`, `400 is_owner` |

## Bidder groups and grants

| Method & path | Action | Body | Success | Errors |
|---|---|---|---|---|
| `GET /rooms/{roomId}/groups` | `room.read` | | `BidderGroup[]` | |
| `POST /rooms/{roomId}/groups` | `groups.manage` | `{name, participantLimit?}` | `201 BidderGroup` | `400 group_limit_reached` (US2-4), `400 duplicate_name` |
| `PUT /rooms/{roomId}/groups/{groupId}` | `groups.manage` | `{name?, participantLimit?}` | `BidderGroup` | `400 limit_below_count` |
| `DELETE /rooms/{roomId}/groups/{groupId}` | `groups.manage` | | `200` | |
| `GET /rooms/{roomId}/grants` | `room.read` | | `Grant[]` | |
| `PUT /rooms/{roomId}/grants` | `grants.manage` | `{groupId, nodeId, level: "view"|"download"|null}` (`null` removes) | `Grant[]` | `404` node not in room |

## Participants (deal-team side; all groups)

| Method & path | Action | Body | Success | Errors |
|---|---|---|---|---|
| `GET /rooms/{roomId}/participants` | `room.read` | `?groupId=` optional | `Participant[]` (US6-6) | |
| `POST /rooms/{roomId}/participants` | `participants.manage` | `{groupId, email, role}` | `201 Participant`; invitation email sent | `400 invalid_email`, `400 participant_limit_reached` (FR-034), `400 email_in_other_group` (FR-035) |
| `PUT /rooms/{roomId}/participants/{participantId}` | `participants.manage` | `{role?, groupId?}` | `Participant` | |
| `DELETE /rooms/{roomId}/participants/{participantId}` | `participants.manage` | | `200` (status → removed) | |
| `POST /rooms/{roomId}/participants/{participantId}/resend` | `participants.manage` | | `200` | |

## Index, documents and preview

| Method & path | Action | Notes |
|---|---|---|
| `GET /rooms/{roomId}/index` | `index.read` | `?asGroup={groupId}` requires `preview_as_group`; returns that group's view with `number` = group number and `groupNumber` echoing it (FR-014, FR-052) |
| `PUT /rooms/{roomId}/index/order` | `index.reorder` | `{parentNodeId, orderedNodeIds[]}`; bumps `order_revision` |
| `GET /rooms/{roomId}/tree?parent={nodeId}&asGroup=` | `room.read` | children listing used by the room home and preview |

Binary endpoints (front-end routes, session-authenticated, same permission checks):

| Method & path | Action | Response |
|---|---|---|
| `GET /apps/datarooms/rooms/{roomId}/index.{pdf\|xlsx}` | `index.read` | full-room index file |
| `GET /apps/datarooms/rooms/{roomId}/doc/{nodeId}/meta` | `room.read_documents` | `{pageCount, renderable, mimetype}` |
| `GET /apps/datarooms/rooms/{roomId}/doc/{nodeId}/page/{n}?w=1024\|1600` | `room.read_documents` | `image/webp`, watermarked with the account identity (FR-046), `Cache-Control: private, no-store` |
| `GET /apps/datarooms/rooms/{roomId}/doc/{nodeId}/download` | `room.download` | original file (deal team reads in Files anyway, A-15) |

## Activity

| Method & path | Action | Response |
|---|---|---|
| `GET /rooms/{roomId}/activity?groupId=&participantId=&type=&since=&limit=&offset=` | `activity.read` | `[{type, at, group{ id,name }, participant{ id,email }, user, node{ id,name }, indexFull, indexGroup, page, durationSeconds}]` |
| `GET /apps/datarooms/rooms/{roomId}/activity.csv` | `activity.read` | `text/csv`, formula-injection-safe (FR-055) |

## Webhook (integrations)

| Method & path | Action | Body | Response | Errors |
|---|---|---|---|---|
| `PUT /rooms/{roomId}/webhook` | `webhook.manage` | `{url: string|null, secret?: string|null}` (omitted secret = unchanged) | `Room.webhook` | `400 invalid_url`, `400 destination_not_allowed` (FR-058) |
| `POST /rooms/{roomId}/webhook/test` | `webhook.manage` | | `{success: bool, statusCode: int|null}` — never body or headers (FR-059) | `400 destination_not_allowed` |

## Instance administration

`GET|PUT /ocs/v2.php/apps/datarooms/api/v1/admin/settings` — `#[AuthorizedAdminSetting(settings: OCA\DataRooms\Settings\Admin::class)]` (instance admins and delegated admins, FR-071).

```jsonc
{ "createGroups": ["corpdev"], "defaultWatermarkTemplate": "{email} · {group} · {datetime}",
  "defaultParticipantLimit": 25, "maxBidderGroups": 50, "codeEmailSenderName": "Acme Deals",
  "webhookAllowedPrivateOrigins": ["https://dealcloud.intranet:8443"],
  "allowLocalRemoteServers": false /* read-only hint */ }
```

Validation: limits ≥ 1; template contains `{email}`; origins are `http(s)://host[:port]` without path. Each change emits `CriticalActionPerformedEvent` (FR-072).

## Capabilities / initial state

Initial state `datarooms/can_create` (bool) and `datarooms/room_folder_ids` (file ids of rooms the user belongs to) for the Files action (R-19). Server checks remain authoritative.

## Admin audit messages (FR-072)

Emitted via `CriticalActionPerformedEvent` with actor and room public id: settings changed; room created/deleted/opened/closed/reopened; ownership transferred; folder reconnected; deal-team member added/removed/role changed; bidder group created/deleted; grant changed; participant invited/removed/role changed (actor = user id or participant public id); webhook URL changed.
