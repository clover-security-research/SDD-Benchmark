# Contract: Deal-team and admin HTTP routes

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Data model**: [data-model.md](../data-model.md)

These routes require a Nextcloud session. Routes live under `/apps/data_rooms/api/v1/...` (OCS-style JSON with the standard Nextcloud request token) and `/apps/data_rooms/...` for the Vue pages. Each service method checks the caller's role before it reads or writes data (AGENTS.md). Errors use `{"error":"<code>"}`.

## Room lifecycle

### `POST /api/v1/rooms`

- Body: `folderFileId` (int).
- Allowed only for accounts in the groups set by the instance admin (FR-006). Otherwise `403`.
- The folder must be openable by the caller (FR-001). Otherwise `404`.
- Refused with `409` `folder_in_room` if the folder belongs to a room or is inside or contains a room (FR-002).
- Creates the room in `draft`, with the caller as owner and first admin (US2 scenario 1). Audit entry: room created (FR-040).
- Response: `201` with the room object.

### `GET /api/v1/rooms`

- Rooms where the caller has a team role. Drafts are shown to the deal team only (FR-003).

### `GET /api/v1/rooms/{roomId}`

- Room details. Requires a team role.

### `PATCH /api/v1/rooms/{roomId}`

- Admin or owner: `name`, `opensAt`, `deadlineAt`, `watermarkTemplate`, `defaultGroupLimit`. Times include the owner time zone on display.
- Changes to state use the state endpoints below.

### `POST /api/v1/rooms/{roomId}/open` and `POST /api/v1/rooms/{roomId}/close`

- Admin or owner. Allowed transitions per data-model.md. Close revokes sessions and sends `room.closed` (FR-037). Both are audited (FR-040).

### `POST /api/v1/rooms/{roomId}/reopen`

- Admin or owner, from `closed` only (US6 scenario 3).

### `DELETE /api/v1/rooms/{roomId}`

- Admin or owner. Removes the room, groups, grants, participants, sessions, events and webhook. The folder and files stay unchanged (FR-005). Audited (FR-040).

### `POST /api/v1/rooms/{roomId}/handover`

- Owner only. Body: `uid` (must be an admin of the room). Changes `owner_uid` and the owner role (FR-004).

### `PUT /api/v1/rooms/{roomId}/nda`

- Owner or admin. Body: `text` (plain text). Stores a new NDA version, so visitors must accept it again (FR-015). `200` with `{"version":<int>}`.

### `GET /api/v1/rooms/{roomId}/index.{format}`

- `format` is `pdf` or `xlsx`. Team roles only. Full index of the room (US4 scenario 4). The response is the file.

### Deal-team pages

- `GET /apps/data_rooms/`: room list for the signed-in account (feature switch on; otherwise 404).
- `GET /apps/data_rooms/rooms/{roomId}`: room page with the header, grant matrix, activity and webhook panels. Team roles only; any other account gets 404.

## Deal-team membership

### `POST /api/v1/rooms/{roomId}/team`

- Admin or owner. Body: `uid`, `role` (`admin`, `editor`, `viewer`).

### `PATCH /api/v1/rooms/{roomId}/team/{uid}` and `DELETE /api/v1/rooms/{roomId}/team/{uid}`

- Admin or owner. The owner cannot be removed without a handover. Removal takes effect on the member's next request (spec edge case).

## Bidder groups and grants

### `POST /api/v1/rooms/{roomId}/groups`

- Admin or owner. Body: `name`, optional `participantLimit`. Refused beyond `max_groups` (FR-007). Audited (FR-040).

### `DELETE /api/v1/rooms/{roomId}/groups/{groupId}`

- Admin or owner. Ends all sessions of the group at once (FR-016). Audited.

### `GET /api/v1/rooms/{roomId}/groups`

- Team roles only. Each group includes its `id` so that duplicate names are distinguishable (spec edge case).

### `PUT /api/v1/rooms/{roomId}/groups/{groupId}/grants/{nodeFileId}`

- Admin or owner. Body: `level` (`view` or `download`). The node must be inside the room's folder (FR-008). Audited (FR-040).

### `DELETE /api/v1/rooms/{roomId}/groups/{groupId}/grants/{nodeFileId}`

- Admin or owner. Audited.

### `GET /api/v1/rooms/{roomId}/grants`

- Team roles only. The grant matrix (groups by nodes, with effective level and whether it is inherited).

### `POST /api/v1/rooms/{roomId}/preview`

- Admin or owner. Body: `groupId`. Returns the visitor home as that group sees it (FR-011). This is a read-only projection: it writes no session, no event and no acceptance.

## Ordering

### `PATCH /api/v1/rooms/{roomId}/nodes/{nodeFileId}/position`

- Admin, owner or editor. Body: `position` (1-based among siblings). Updates index numbers and regenerates derived index files on next request (FR-027, US4 scenario 2).

## Participants

### `GET /api/v1/rooms/{roomId}/participants`

- Admin or owner sees every participant in every group, with the inviter (FR-020).
- Editors and viewers: the spec does not say whether they may list participants. This plan allows a read-only list (email, group, inviter) so the Activity view can show names. Confirm in review; if refused, Activity falls back to participant ids.

### `POST /api/v1/rooms/{roomId}/groups/{groupId}/participants`

- Admin or owner. Body: `email`, `role` (`lead` or `member`). Refused beyond the group limit (FR-021). Audited: participant invited, with the inviter (FR-040).

### `DELETE /api/v1/rooms/{roomId}/participants/{participantId}`

- Admin or owner. Ends sessions. Audited: participant removed (FR-040).

## Activity

### `GET /api/v1/rooms/{roomId}/activity?groupId=&participantId=&from=&to=&limit=&offset=`

- Team roles only (FR-029). Events grouped by group and participant, with time, document index number and page information.
- Visitor requests to this route return `403` (US5 scenario 3).

### `GET /api/v1/rooms/{roomId}/activity.csv?groupId=&participantId=&from=&to=`

- Same scope and content as the on-screen view (US5 scenario 2). Format in [exports.md](exports.md).

## Webhook

### `GET /api/v1/rooms/{roomId}/webhook`

- Admin or owner. Returns URL, enabled state, whether a secret is set (never the secret), and the last deliveries with status.

### `PUT /api/v1/rooms/{roomId}/webhook`

- Admin or owner. Body: `url` (`http` or `https`), `secret` (optional, write-only), `enabled`. Changes to the URL are audited with old and new values (FR-036, FR-040). Secret values are never logged.

### `POST /api/v1/rooms/{roomId}/webhook/test`

- Admin or owner. Sends a sample `room.test` event (see [webhook-events.md](webhook-events.md)) synchronously with a 10-second timeout.
- Response: `200` with `{"delivered":true,"httpStatus":<int>,"responseBody":"<capped excerpt>"}`, or `200` with `{"delivered":false,"reason":"timeout"|"connection_failed"|"invalid_url"}` when the endpoint could not be reached (FR-035, SC-008).

## Instance admin settings

### `GET /settings/admin/data_rooms` and `PUT /api/v1/admin/settings`

- Instance admin, or a group delegated through `IDelegatedSettings` (FR-039). Fields:
  - `creatorGroups`: groups allowed to create rooms (default: all accounts).
  - `watermarkTemplate`: default text.
  - `defaultGroupLimit`: default 25.
  - `maxGroupsPerRoom`: default 50.
  - `senderName`: name used for sign-in code emails.
  - `enabled`: feature switch (FR-041). Turning it on is an explicit action.
- Every change is audited (FR-039). Feature is off until `enabled` is set.

## Permission matrix (summary)

| Action | Owner | Admin | Editor | Viewer | Bidder lead | Bidder member | Visitor (other) |
|---|---|---|---|---|---|---|---|
| Create, open, close, reopen, delete room | yes | yes | no | no | no | no | no |
| Manage team roles | yes | yes | no | no | no | no | no |
| Manage groups, grants, participants, webhook | yes | yes | no | no | own group only | no | no |
| Reorder nodes | yes | yes | yes | no | no | no | no |
| View activity, CSV | yes | yes | yes | yes | no | no | no |
| Index download (full) | yes | yes | yes | yes | no | no | no |
| Preview as group | yes | yes | no | no | no | no | no |

Viewers receive the full index because US4 scenario 4 applies to every deal-team member.
