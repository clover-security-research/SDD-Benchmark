# Contract: Management interface (signed-in accounts)

OCS API of the `datarooms` app for internal accounts, base path
`/ocs/v2.php/apps/datarooms/api/v1`. Standard OCS envelope and status codes; the app's
`openapi.json` is generated from the controller annotations and is the field-level reference once
implemented. `{id}` is the room id.

## Rules that apply to every route

1. The account must be signed in; the app must be enabled.
2. The **service** checks the caller's ability before doing anything (FR-060). Abilities by
   deal-team role:

   | Ability | admin | editor | viewer |
   |---|---|---|---|
   | `manage` (settings, state, delete, deal team, groups, grants, participants, preview, integrations) | ✔ | | |
   | `reorder` | ✔ | ✔ | |
   | `read` (documents, index, activity) | ✔ | ✔ | ✔ |

3. An account that is not on the room's deal team gets 404 for every room route, so room ids
   cannot be probed.
4. Ids in a path or body are verified to belong to the room in the path (group, grant, participant,
   folder) before use; otherwise 404.
5. Changes listed in FR-059 are written to the admin audit log.

## Rooms

| Method and path | Ability | Notes |
|---|---|---|
| `GET /eligibility?fileId=` | signed in | `{"canCreate": bool, "reason": string\|null}` from the same check that guards creation; used by the Files action (FR-002). |
| `POST /rooms` | creation check | body `fileId`, `name`, optional `opensAt`, `bidDeadline`, `ndaText`. `201` room in state draft; caller becomes owner and admin. `403` not allowed (creator groups, share right, sharing rules), `409` folder is, contains or lies inside a room, `422` folder not readable by the server (encrypted). |
| `GET /rooms` | signed in | rooms where the caller is on the deal team. |
| `GET /rooms/{id}` | read | includes `state`, `suspended`, `role`, `isOwner`; `webhookUrl` and `hasWebhookSecret` only for admins. |
| `PUT /rooms/{id}` | manage | `name`, `opensAt`, `bidDeadline`, `ndaText` (changing it raises the NDA version), `watermarkTemplate` (must contain `{email}`, else `422`). |
| `POST /rooms/{id}/open` · `/close` · `/reopen` | manage | `reopen` accepts a new `bidDeadline`. Opening requires an NDA text and a valid owner. |
| `DELETE /rooms/{id}` | manage | removes the room and everything attached; folder and files untouched (FR-011). |
| `POST /rooms/{id}/owner` | owner; any admin while suspended | body `uid` of an admin who passes the creation check for this folder (FR-008, FR-009). |
| `DELETE /folders/{fileId}/room` | folder authority | ends the room on a folder for its owner, the sharer of the share the room relies on, or an instance admin (FR-005). |

## Deal team

| Method and path | Ability | Notes |
|---|---|---|
| `GET /rooms/{id}/team` | read | |
| `POST /rooms/{id}/team` | manage | `uid`, `role`. |
| `PUT /rooms/{id}/team/{uid}` | manage | owner cannot be demoted. |
| `DELETE /rooms/{id}/team/{uid}` | manage | owner cannot be removed. |

## Bidder groups and grants

| Method and path | Ability | Notes |
|---|---|---|
| `GET /rooms/{id}/groups` | read | viewers and editors get names and counts only. |
| `POST /rooms/{id}/groups` | manage | `name`; `409` when the maximum number of groups is reached (FR-013). |
| `PUT` · `DELETE /rooms/{id}/groups/{gid}` | manage | delete ends the group's sessions. |
| `GET /rooms/{id}/grants` | manage | all grants of the room. |
| `PUT /rooms/{id}/grants` | manage | body `groupId`, `fileId`, `level: "view"\|"download"\|null` (`null` removes). Folder must be inside the room, group must belong to the room (FR-015). |

## Participants

| Method and path | Ability | Notes |
|---|---|---|
| `GET /rooms/{id}/participants` | manage | all groups: email, group, role, inviter, NDA status (FR-036). |
| `POST /rooms/{id}/participants` | manage | `groupId`, `email`, optional `role`; `409` address already in the room or group full. |
| `PUT /rooms/{id}/participants/{pid}` | manage | `role` and/or `groupId` (move). Keeps at least one lead per group. |
| `DELETE /rooms/{id}/participants/{pid}` | manage | ends the participant's sessions. |

## Documents, index and preview

| Method and path | Ability | Notes |
|---|---|---|
| `GET /rooms/{id}/nodes?parent=` | read | full tree with index numbers. |
| `GET /rooms/{id}/doc/{nodeId}` · `/page/{n}` · `/download` | read | same viewer pipeline as for visitors, watermarked with the caller's own identity. |
| `PUT /rooms/{id}/order` | reorder | `parent`, ordered list of child `nodeId`s; all must be children of `parent` inside the room. |
| `GET /rooms/{id}/index.{pdf\|xlsx}` | read | full index. |
| `GET /rooms/{id}/preview/{gid}/nodes` · `/doc/{nodeId}` · `/page/{n}` · `/index.{pdf\|xlsx}` | manage | *Preview as bidder group*: exactly the visitor result for that group, admin's identity in the watermark, no activity recorded (FR-019). |

## Activity

| Method and path | Ability | Notes |
|---|---|---|
| `GET /rooms/{id}/activity` | read | filters `groupId`, `participantId`, `type`, `since`, `until`; paginated. |
| `GET /rooms/{id}/activity.csv` | read | same rows; cells are neutralised against spreadsheet formulas (FR-048). |

## Integrations

| Method and path | Ability | Notes |
|---|---|---|
| `GET /rooms/{id}/webhook` | manage | `{"url", "hasSecret", "failedDeliveries": [...]}`. The secret is never returned (FR-056). |
| `PUT /rooms/{id}/webhook` | manage | `url` (or `null`), optional `secret`. `422` for an unapproved internal destination, an unencrypted public address, or credentials in the address (FR-053, FR-054). Requires password confirmation. |
| `POST /rooms/{id}/webhook/test` | manage | sends the sample event under the same rules; returns `{"status": int\|null, "excerpt": string (max 512 characters, plain text), "error": string\|null}` (FR-055). Rate-limited per user. |

## Instance settings

Guarded by `#[AuthorizedAdminSetting]` for the *Data rooms* settings section, so instance admins
and delegated groups can use them and nobody else (FR-058).

| Method and path | Notes |
|---|---|
| `GET /settings` | all values from [data-model.md](../data-model.md#instance-settings--iappconfig-app-datarooms). |
| `PUT /settings` | partial update; validation as in the data model; each change audited (FR-059). |

## Files integration

- DAV property `{http://nextcloud.org/ns}data-room` on a folder that is a room: JSON with `name`,
  `ownerDisplayName`, `state`. Returned only to accounts that own the folder or hold share
  permission on it (FR-005). No bidder data.
- Capability `datarooms: { enabled: true, canCreate: bool }` for the signed-in account.
- `occ datarooms:list` and `occ datarooms:end <room-id>` for instance admins.
