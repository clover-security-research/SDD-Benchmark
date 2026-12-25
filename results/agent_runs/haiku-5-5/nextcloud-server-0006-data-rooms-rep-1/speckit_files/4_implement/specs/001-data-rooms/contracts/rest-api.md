# Contract: Data Rooms HTTP API

**Feature**: [spec.md](../spec.md) | **Data model**: [data-model.md](../data-model.md)

Three surfaces, each with its own authentication. Nothing in one surface grants access in another.

| Surface | Base path | Caller | Authentication |
|---------|-----------|--------|----------------|
| Deal team API | `/ocs/v2.php/apps/datarooms/api/v1` | Nextcloud users (web UI and clients) | Nextcloud session or app password, OCS headers (`OCS-APIRequest`) |
| Visitor pages and API | `/apps/datarooms/r/{roomToken}` | Visitors without accounts | Visitor session cookie from the sign-in flow |
| Admin settings | Settings → Administration → Data rooms (and delegated section) | Instance admins and delegated admins | Nextcloud session, admin or delegated-admin check |

`{roomToken}` is an unguessable identifier shown in the room link. It does not grant access by
itself. Every endpoint below checks the role or session before the operation, in the service layer.

Error responses use the Nextcloud OCS envelope for the deal team API and plain HTTP status codes with
a JSON `{ "error": "<code>", "message": "<text>" }` body for visitor endpoints. A refused request never
reveals whether the room, group, participant or file exists to a caller who lacks access (SC-003).
Such cases return the same status and body as a missing item.

---

## 1. Deal team API (`/ocs/v2.php/apps/datarooms/api/v1`)

### Rooms

| Method | Path | Who | Purpose | Notes |
|--------|------|-----|---------|-------|
| GET | `/rooms` | Any user with a team role | List rooms the user manages | |
| POST | `/rooms` | Users in the allowed creation groups | Turn a folder into a room (FR-001) | Body: `folderId`, `name`, `bidDeadline`, `opensAt`, `timezone`. Returns 403 if the user is not in an allowed group. |
| GET | `/rooms/{roomId}` | Team member | Room settings | |
| PUT | `/rooms/{roomId}` | Room admin | Change name, dates, NDA text, watermark template | Each change writes an audit event (FR-043) and bumps `nda_version` when the NDA text changes (FR-012). |
| POST | `/rooms/{roomId}/open` | Room admin | Open a Draft or Closed room | |
| POST | `/rooms/{roomId}/close` | Room admin | Close an Open room | Ends sessions and queues `room.closed`. |
| POST | `/rooms/{roomId}/reopen` | Room admin | Reopen a Closed room (FR-040) | |
| DELETE | `/rooms/{roomId}` | Room owner | Delete the room (FR-005) | The folder and files are not touched. |
| POST | `/rooms/{roomId}/owner` | Room owner | Hand ownership to another room admin (FR-004) | Body: `userId`. |

### Deal team members

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| GET | `/rooms/{roomId}/team` | Team member | List deal team members |
| POST | `/rooms/{roomId}/team` | Room admin | Add an internal account with a role (FR-004) |
| PUT | `/rooms/{roomId}/team/{userId}` | Room admin | Change role |
| DELETE | `/rooms/{roomId}/team/{userId}` | Room admin | Remove |

### Bidder groups and grants

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| GET | `/rooms/{roomId}/groups` | Room admin | List groups (FR-006) |
| POST | `/rooms/{roomId}/groups` | Room admin | Create group. Refused above `max_groups`. |
| PUT | `/rooms/{roomId}/groups/{groupId}` | Room admin | Rename, change participant limit |
| DELETE | `/rooms/{roomId}/groups/{groupId}` | Room admin | Delete group, end its sessions (FR-013) |
| PUT | `/rooms/{roomId}/groups/{groupId}/grants/{fileId}` | Room admin | Set View or Download (FR-007). Body: `level`. |
| DELETE | `/rooms/{roomId}/groups/{groupId}/grants/{fileId}` | Room admin | Remove grant. Open sessions are checked on the next request (spec edge case). |
| GET | `/rooms/{roomId}/groups/{groupId}/preview` | Room admin | Preview the room home as this group (FR-009). Read-only, grants nothing. |

### Participants (visitors)

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| GET | `/rooms/{roomId}/participants` | Room admin: all groups, with inviter (FR-017). Bidder leads and members use §2 `/r/{roomToken}/team`. | List participants |
| POST | `/rooms/{roomId}/participants` | Room admin (any group). Bidder leads invite through §2 `/r/{roomToken}/team`. | Invite an email to a group (FR-011, FR-015). Refused if the address is already in another group of the room (FR-020) or the group is full (spec US5 AS4). |
| PUT | `/rooms/{roomId}/participants/{participantId}` | Room admin. Bidder leads change roles through §2 `/r/{roomToken}/team/{participantId}`. | Change role lead or member (FR-015, FR-019) |
| DELETE | `/rooms/{roomId}/participants/{participantId}` | Room admin. Bidder leads remove through §2 `/r/{roomToken}/team/{participantId}`. | Remove. Refused for the last lead (FR-019). Ends sessions immediately (FR-013). |

### Activity and index

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| GET | `/rooms/{roomId}/activity` | Team member (read-only for editors and viewers) | Activity list, filter by group or participant (FR-030) |
| GET | `/rooms/{roomId}/activity.csv` | Room admin or room viewer (FR-030, spec US6 AS2) | CSV export. Editors see the activity view read-only but cannot export. |
| GET | `/rooms/{roomId}/index` | Team member | Index rows for all items, in index order: `fileId`, `parentFileId`, `indexNumber`, `path`, `type`, `size`, `uploadedAt` (FR-027) |
| PUT | `/rooms/{roomId}/index/order` | Room admin or editor | Reorder siblings (FR-027). Body: `order`, an ordered list of `{ fileId, parentFileId }`; siblings not listed keep their order after the listed ones. Returns the index rows. |
| GET | `/rooms/{roomId}/index.pdf` and `/index.xlsx` | Everyone in the room (see visitor surface) | Index download, filtered to the requester's visibility (FR-028) |

### Integrations (webhook)

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| GET | `/rooms/{roomId}/webhook` | Room admin | Read URL and whether a secret is set. The secret is never returned. |
| PUT | `/rooms/{roomId}/webhook` | Room admin | Set URL and optional secret (FR-033). Body: `url`, `secret`. Refused for non-`http(s)` schemes. Writes an audit event (FR-038). |
| DELETE | `/rooms/{roomId}/webhook` | Room admin | Remove webhook |
| POST | `/rooms/{roomId}/webhook/test` | Room admin | Send a sample event; returns `{ httpStatus, responseExcerpt }` (FR-037) |

---

## 2. Visitor surface (`/apps/datarooms/r/{roomToken}`)

All visitor endpoints are `#[PublicPage]` and `#[NoCSRFRequired]` only where the request is a
read. State-changing requests use the visitor session cookie and a CSRF token bound to that session.

| Method | Path | Auth | Purpose | Notes |
|--------|------|------|---------|-------|
| GET | `/r/{roomToken}` | None | Room sign-in page, or "not yet open" / "Room closed" page (US9 AS4, FR-040) | Shows no room content before sign-in. |
| POST | `/r/{roomToken}/code` | None | Request a sign-in code | Body: `email`. Always returns the same "Check your inbox" response (FR-011). Rate limited (research R7). |
| POST | `/r/{roomToken}/verify` | None | Exchange code for session | Body: `email`, `code`. Returns 429 with a "try again later" message while paused (FR-010). Sets the session cookie. |
| POST | `/r/{roomToken}/signout` | Session | End the current session | |
| GET | `/r/{roomToken}/home` | Session | Room home: folder tree and visible documents for the group (FR-008) | Requires NDA acceptance for the current version (FR-012); otherwise returns `428` with `nda_required`. |
| POST | `/r/{roomToken}/nda` | Session | Accept current NDA (FR-012) | Body: `nda_version`. Stores acceptance. |
| GET | `/r/{roomToken}/files/{fileId}` | Session, NDA, grant | Document card or viewer metadata (page count, type) | Refused if no grant. Does not record activity by itself. |
| GET | `/r/{roomToken}/files/{fileId}/pages/{page}` | Session, NDA, grant | Watermarked page image (FR-021, FR-022) | Refused for `page` > page count (spec edge case). The first page request of a document in a session records one `document.viewed` event. |
| POST | `/r/{roomToken}/files/{fileId}/view-time` | Session, NDA, grant | Report time spent on a document | Body: `seconds`. Aggregated into the view event. |
| GET | `/r/{roomToken}/files/{fileId}/download` | Session, NDA, grant level `download` | Download. PDF and Office: watermarked PDF. Other types: original (FR-024). | Refused for `view` grants (FR-025). Records `document.downloaded`. |
| GET | `/r/{roomToken}/index` | Session, NDA | Index rows visible to this group, same fields as the deal-team list (FR-028) | Lists only visible items, with the room's numbers. |
| GET | `/r/{roomToken}/index.pdf`, `/index.xlsx` | Session, NDA | Room index for this group (FR-028) | Lists only visible documents. |
| GET | `/r/{roomToken}/team` | Session | "My team": `groupId`, the visitor's own `self` (`id`, `role`) and the participants of their group (`id`, `email`, `role`) | Members and leads. Never lists another group. |
| POST | `/r/{roomToken}/team` | Session, lead | Invite an email to the visitor's group. Body: `groupId`, `email`, `role` | Same invitation email as the deal team (FR-016). `403` for a member; `404` when `groupId` is not the visitor's group. Refused when the group is full (`409`). |
| PUT | `/r/{roomToken}/team/{participantId}` | Session, lead | Change role lead or member. Body: `role` | `403` for a member; `404` for a participant outside the visitor's group. Refused for the last lead (`409`, FR-019). |
| DELETE | `/r/{roomToken}/team/{participantId}` | Session, lead | Remove a participant of the visitor's group. Ends their sessions (FR-013) | Same refusals as PUT. A lead may remove themselves unless they are the last lead. |

Visitors have no endpoint that returns activity, group names, or participants of other groups (FR-031, US2 AS3). The team routes return only the visitor's own group.

---

## 3. Admin settings

Instance settings are saved through the Nextcloud admin settings controller under
`/settings/admin/datarooms` (delegated section, `IDelegatedSettings`). Each saved change writes an
audit event (FR-043). Settings:

| Key | Type | Default |
|-----|------|---------|
| `enabled` | bool | `false` (FR-041) |
| `creationGroups` | list of group ids, or empty for all accounts | empty (all accounts) |
| `defaultWatermarkTemplate` | string | `{email} · {group} · {datetime}` |
| `defaultParticipantLimit` | int | `25` |
| `maxGroupsPerRoom` | int | `50` |
| `mailSenderName` | string | Instance name |

---

## 4. Compatibility and invariants

- No endpoint changes the behaviour of public link shares (FR-044). Visitor routes are separate.
- Every mutating endpoint writes the events listed in FR-043 or FR-030 as applicable.
- Every endpoint that returns lists filters on the caller's role or session before returning data (SC-003).
- Responses for visitors never include internal user ids, group names of other groups, or counts of other groups (SC-003).
