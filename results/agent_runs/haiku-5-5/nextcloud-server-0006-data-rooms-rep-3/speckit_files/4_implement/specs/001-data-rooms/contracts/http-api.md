# HTTP API Contract: Data Rooms

**Date**: 2026-12-24 | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

Three audiences use three route groups. Routes are declared in `apps/data_rooms/appinfo/routes.php`. All JSON responses use the repository's OCS-free controller style (`DataResponse`). Errors use `{"error": {"code": "...", "message": "..."}}` with the status codes below.

## Common rules

- Every endpoint checks its permission on the server before the operation (AGENTS.md). Failure returns `403` (`forbidden`) or `404` (`not_found`). `404` is used when a caller must not learn that an object exists (other groups, other rooms, grant-less folders).
- Deal-team routes require a logged-in Nextcloud user (`#[NoAdminRequired]` where the role check is in the service). CSRF applies to all state-changing requests.
- Visitor routes are `#[PublicPage]` and `#[NoCSRFRequired]` only for the code-request and code-verify endpoints. They use the room entry token in the path and the session cookie for everything else.
- Rate limiting (research R-07): code requests use `ILimiter` (20 per IP and 5 per address within 10 minutes). Code verification uses `IThrottler`. Both return `429` (`rate_limited`).
- Responses to sign-in requests are identical for invited and uninvited addresses (FR-016).
- Dates in request bodies are local datetime strings, read in the room owner's time zone. Dates are stored as instants.
- Errors from visitor routes use the JSON error body too. An unknown room token returns `404` (`not_found`).

## 1. Deal-team routes (`/api/v1/rooms`)

| Method | Path | Who | Purpose | Notes |
|---|---|---|---|---|
| POST | `/api/v1/rooms` | any user who may create rooms | Create a draft room from a folder | Body: `folderId`, `name`, `bidDeadline?`, `opensAt?`, `ndaText`. Refused with `409` when the folder is inside or contains a room (FR-002). Creates no copies (FR-001). Returns `201` with `room` and the plaintext `token`, shown once (only its hash is stored) |
| GET | `/api/v1/rooms` | any user with a role | List rooms where the user is owner, admin, editor or viewer | |
| GET | `/api/v1/rooms/{roomId}` | deal team | Room detail, state, NDA version, dates | Lead and visitors cannot call this |
| PATCH | `/api/v1/rooms/{roomId}` | admin, owner | Name, dates, NDA text (increments version), watermark template | Each change audited (FR-036). A blank watermark template resets to the instance default. At most 500 characters |
| POST | `/api/v1/rooms/{roomId}/open` | admin, owner | Open a draft or closed room | Audited. Any other state returns `409` |
| POST | `/api/v1/rooms/{roomId}/close` | admin, owner | Close; ends all visitor sessions (FR-007) | Audited; emits `room.closed` (FR-038). Only an open room can be closed (`409` otherwise). Sessions end in the same transaction as the state change |
| POST | `/api/v1/rooms/{roomId}/reopen` | admin, owner | Reopen a closed room for a final round (User Story 9) | Audited. Only a closed room can be reopened (`409` otherwise) |
| DELETE | `/api/v1/rooms/{roomId}` | admin, owner | Delete the room and every row it owns: members, groups, grants, visitors, NDA acceptances, sign-in codes, sessions, activity events, items, webhook and deliveries. Folder kept (FR-005) | Audited. One transaction. No node is deleted, moved or written |
| POST | `/api/v1/rooms/{roomId}/owner` | admin, owner | Hand over ownership to a member with role `admin` | Audited. The target must be an admin. The previous owner stays in the deal team as admin |
| GET | `/api/v1/rooms/{roomId}/members` | deal team | List internal members | The owner is listed first |
| POST | `/api/v1/rooms/{roomId}/members` | admin, owner | Add an internal account with role `admin`, `editor` or `viewer` | Viewer may not call (User Story 1). The owner cannot be added. An account already a member returns `409`. Returns `201` |
| DELETE | `/api/v1/rooms/{roomId}/members/{uid}` | admin, owner | Remove a member | |
| GET | `/api/v1/rooms/{roomId}/groups` | deal team | List groups, limits, participant counts | Returns `{groups}`. Participant counts are not included yet |
| POST | `/api/v1/rooms/{roomId}/groups` | admin, editor, owner | Create group. Refused above the instance limit (default 50, FR-008) | Audited. Returns `201` with the group. Above the limit returns `409` |
| DELETE | `/api/v1/rooms/{roomId}/groups/{groupId}` | admin, owner | Delete group; ends its sessions at once (spec edge case) | Audited. Removes the group's grants and ends its visitors' sessions in one transaction |
| PUT | `/api/v1/rooms/{roomId}/grants` | admin, editor, owner | Set one grant: body `groupId`, `fileId`, `level` (`none`, `view`, `download`) | Audited with old and new level (FR-036). `none` removes the group's own grant, so the folder takes the level of its nearest granted ancestor. Returns `{groupId, fileId, level}` |
| GET | `/api/v1/rooms/{roomId}/tree` | deal team | Every item in the room, without grant filtering, for the grant editor | Returns `{tree}`. Items carry `level` as `view` or `download` when granted. Never served to visitors |
| GET | `/api/v1/rooms/{roomId}/groups/{groupId}/preview` | deal team | "Preview as bidder group" data: the visible tree for that group (FR-012) | Returns `{group, tree}`. Never served to visitors |
| GET | `/api/v1/rooms/{roomId}/visitors` | deal team | All participants with their group and inviter (FR-024) | Returns `{visitors}`. `invitedBy` is the inviter's email for a lead. Removed visitors and visitors of deleted groups are left out |
| POST | `/api/v1/rooms/{roomId}/visitors` | admin, editor, owner | Invite an address to a group (FR-013 uniqueness, FR-022 limit) | Audited; sends the same invitation mail as a lead's invite (FR-021). The mail links to the room entry page. A room created before its entry token was stored refuses the invitation with `409`. A failed mail rolls the invite back. Returns `201` |
| DELETE | `/api/v1/rooms/{roomId}/visitors/{visitorId}` | admin, editor, owner | Remove a visitor; ends session at once (FR-018) | Audited. `409` when it would remove the group's last lead (FR-023) |
| GET | `/api/v1/rooms/{roomId}/activity` | deal team | Paged activity list (FR-033) | Query: `groupId?`, `visitorId?`, `type?` (an event type or `room.closed`), `from?` and `to?` (`YYYY-MM-DD` in the room's time zone; `to` includes its whole day), `page` (from 1, default 1), `size` (1 to 200, default 50). Returns `{events, total}`, oldest first. Bad values return `400`. Visitors have no route |
| GET | `/api/v1/rooms/{roomId}/activity.csv` | deal team | CSV export (FR-033, SC-007) | Columns: `room,group,visitor_email,index,event,time`, one row per event in the same order as the list. Text cells that start with `=`, `+`, `-`, `@`, tab or CR are prefixed with `'`. Streamed in batches. Access is checked before the response starts |
| PUT | `/api/v1/rooms/{roomId}/items/order` | editor, admin, owner | Reorder siblings. Body: `parentItemId` (file ID of the folder, `null` for the room root) and `itemIds[]` (file IDs of its children, each listed once) | Returns `{items: [{fileId, number}]}`. Numbers follow (FR-030) |
| GET | `/api/v1/rooms/{roomId}/items` | deal team | Numbered items for the reorder view | Returns `{items: [{fileId, number}]}` |
| GET | `/api/v1/rooms/{roomId}/index.{pdf,xlsx}` | deal team | Full index (deal team view), as PDF or XLSX | Anyone in the room can download the index (FR-032) |
| GET | `/api/v1/rooms/{roomId}/webhook` | admin, owner | Webhook URL, last status, last response excerpt. Secret is never returned | Returns `{webhook}`, with `url`, `hasSecret: bool`, `lastStatus`, `lastResponseExcerpt` and `updatedAt`, or `{webhook: null}` |
| PUT | `/api/v1/rooms/{roomId}/webhook` | admin, owner | Set URL and optional secret; `http`/`https` only (FR-041) | Secret write-only. An omitted or `null` `secret` keeps the stored one, an empty string removes it, and a string replaces it. Audited with URL change (FR-036). Returns `{webhook}` |
| POST | `/api/v1/rooms/{roomId}/webhook/test` | admin, owner | Send `test` event; returns `{status, responseBody}` within 10 s (FR-040, SC-008) | Timeout returns `{status: null, error: "timeout"}`. A refused destination or a connection failure returns `{status: null, error}`. `404` when the room has no webhook. The result is stored as the last response |
| GET | `/api/v1/rooms/{roomId}/webhook/deliveries` | admin, owner | Failed and recent deliveries with final failure (FR-039) | Returns `{deliveries}`: the 100 newest, each with `id`, `eventId`, `type`, `status`, `attempts`, last HTTP status and last error. The payload is left out because it holds visitor emails |

## 2. Bidder-lead routes (`/r/{roomToken}/team`)

A lead is a visitor with role `lead`. A lead has no Nextcloud login, so these routes use the room entry token and the visitor session cookie, like the other visitor routes (`#[PublicPage]`). Every route checks that the target belongs to the lead's own group (FR-020). A target in another group returns `404` (`not_found`), so other groups' participant IDs cannot be probed. A visitor who is not a lead returns `403` (`forbidden`).

| Method | Path | Purpose | Refused when |
|---|---|---|---|
| GET | `/team` | List own group's participants. Returns `{members: [{id, email, role}]}` | Caller is not a lead (`403`) |
| POST | `/team/invitations` | Invite an address by `email` to own group; same email as deal-team invite (FR-021). The group is always the caller's. Returns `201` with the single member | Address is already in the room, in any group: `409` with a neutral message that does not name the group (FR-013 edge case); group at limit (`409`, User Story 5) |
| PATCH | `/team/members/{visitorId}` | Set `role` to `lead` or `member`. Returns the single member | Target is in another group (`404`); demoting the last lead (`409`, FR-023) |
| DELETE | `/team/members/{visitorId}` | Remove a person from own group. Returns `[]` | Target is in another group (`404`); removing the last lead (`409`, FR-023) |

`invitedBy` is not sent to leads, so deal-team user IDs stay hidden.

## 3. Visitor routes (`/r/{roomToken}`)

Public pages. `{roomToken}` is the room entry token. Each request resolves the room from `token_hash`, then the session from the cookie. The session cookie is named `data_rooms_visitor_{roomId}`, because the cookie path is always the web root.

| Method | Path | Purpose | Notes |
|---|---|---|---|
| GET | `/r/{roomToken}` | Room entry page | Shows sign-in when the room is open. Any other state, including a draft, shows the "Room closed" page (FR-007) |
| POST | `/r/{roomToken}/code` | Request a sign-in code for an email | Body: `email`. Always returns `{status: "accepted"}` with the same "Check your inbox" text (FR-016). Sends mail only for invited addresses. Earlier unused codes stay valid until they expire after 600 s. Throttled (`429`, R-07) |
| POST | `/r/{roomToken}/verify` | Verify a code | Body: `email`, `code`. Rejects reused, expired, wrong and paused cases with the same `400 invalid_code` response, so a pause does not reveal that an address was invited (FR-014, FR-015, FR-016). Five failed attempts pause the address for 900 s. On success returns `{status: "signed_in"}` and sets the session cookie. Throttled (`429`) |
| POST | `/r/{roomToken}/nda` | Accept the current NDA version | Stores time, address and version (FR-017). Returns `{status: "accepted"}`. Accepting the current version again writes nothing |
| POST | `/r/{roomToken}/signout` | End own session | |
| GET | `/r/{roomToken}/tree` | Visible tree for the visitor's group | Returns `{tree}`. Only granted items (FR-010). Requires current NDA |
| GET | `/r/{roomToken}/search?q=` | Search within visible items | Case-insensitive substring match on names, no pagination. An empty `q` returns no items. Returns `{items: [{id, name, type, level}]}`. Only granted items (FR-010) |
| GET | `/r/{roomToken}/items/{fileId}` | Metadata for one visible item | Returns `{item}`. `404` when not visible |
| GET | `/r/{roomToken}/items/{fileId}/pages/{page}` | Watermarked page image (PNG) | Refused when the group has no grant or the page is out of range (`404`), when the file type is not viewable (`415` `unsupported_file`), when the viewer cannot render it (`503` `viewer_unavailable`), or when the room is not open. Records `document.viewed` (FR-033, FR-035) |
| GET | `/r/{roomToken}/items/{fileId}/download` | Download | Refused with `403` `forbidden` unless grant is `download` (FR-029) and room is open. PDF: watermarked PDF (FR-027). Office files: `415` `unsupported_file`, because core has no conversion to PDF and an unwatermarked copy is never sent (open decision, see T077). Other types: original file |
| GET | `/r/{roomToken}/index.{pdf,xlsx}` | Index for the visitor's group | Lists only what the group can see (FR-032) |

**Response rules for viewer pages**: `Cache-Control: private, no-store` on pages, downloads, item and search responses. Images may be cached privately per session only. The viewer disables text selection and print through the page shell (FR-028). This is a deterrent only (spec Assumptions), not a security boundary.

**Document view**: a page request extends the visitor's latest `document.viewed` for the same file while its last activity is within 1800 seconds. Otherwise a new view starts (FR-035).

## 4. Admin routes

| Method | Path | Who | Purpose |
|---|---|---|---|
| GET | `/settings/admin/data_rooms` | instance admin or delegated "Data rooms" section members | Instance settings (FR-043). Rendered by core's admin settings page; the app adds no route for it |
| PUT | `/api/v1/admin/settings` | same | Update: `creatorGroups`, `watermarkTemplate`, `defaultParticipantLimit` (25), `maxGroupsPerRoom` (50), `senderName`. Only keys sent are changed, and each is validated. Audited with old and new values (FR-036); `creatorGroups` is logged as a comma-separated list, with null meaning all accounts. Refused before the action by the security middleware for users outside the section |

## Error codes

| HTTP | `code` | When |
|---|---|---|
| 400 | `invalid_input` | Validation failed (name, URL scheme, level, dates, activity query or paging) |
| 403 | `forbidden` | Caller has a role but not the required one. Also a View grant on download (FR-029) |
| 404 | `not_found` | Object missing or not visible to the caller, including another group's participant |
| 409 | `conflict` | Nested room, group limit reached, last-lead demotion or removal, duplicate address, invitation refused for a room without a stored entry token, lifecycle state not allowed |
| 410 | `room_closed` | Room is closed for this action |
| 400 | `invalid_code` | Visitor sign-in failed for any reason, including a pause (FR-016 keeps this generic) |
| 415 | `unsupported_file` | The file type is not shown in the viewer, or cannot be downloaded in watermarked form (Office files) |
| 429 | `rate_limited` | Throttled by `ILimiter` or `IThrottler` |
| 503 | `viewer_unavailable` | A page cannot be rendered on this server: Imagick is missing for PDFs, a page cannot be decoded, or FPDI cannot read a PDF. The file is never sent without its watermark (FR-026) |
