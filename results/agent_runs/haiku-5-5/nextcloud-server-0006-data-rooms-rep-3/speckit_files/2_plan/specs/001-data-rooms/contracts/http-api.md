# HTTP API Contract: Data Rooms

**Date**: 2026-12-24 | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

Three audiences use three route groups. Routes are declared in `apps/data_rooms/appinfo/routes.php`. All JSON responses use the repository's OCS-free controller style (`DataResponse`). Errors use `{"error": {"code": "...", "message": "..."}}` with the status codes below.

## Common rules

- Every endpoint checks its permission on the server before the operation (AGENTS.md). Failure returns `403` (`forbidden`) or `404` (`not_found`). `404` is used when a caller must not learn that an object exists (other groups, other rooms, grant-less folders).
- Deal-team routes require a logged-in Nextcloud user (`#[NoAdminRequired]` where the role check is in the service). CSRF applies to all state-changing requests.
- Visitor routes are `#[PublicPage]` and `#[NoCSRFRequired]` only for the code-request and code-verify endpoints. They use the room entry token in the path and the session cookie for everything else.
- Rate limiting: `ILimiter` on the code-request and code-verify endpoints, and `IThrottler` on sign-in (research R-07).
- Responses to sign-in requests are identical for invited and uninvited addresses (FR-016).

## 1. Deal-team routes (`/api/v1/rooms`)

| Method | Path | Who | Purpose | Notes |
|---|---|---|---|---|
| POST | `/api/v1/rooms` | any user who may create rooms | Create a draft room from a folder | Body: `folderId`, `name`, `bidDeadline?`, `opensAt?`, `ndaText`. Refused with `409` when the folder is inside or contains a room (FR-002). Creates no copies (FR-001) |
| GET | `/api/v1/rooms` | any user with a role | List rooms where the user is owner, admin, editor or viewer | |
| GET | `/api/v1/rooms/{roomId}` | deal team | Room detail, state, NDA version, dates | Lead and visitors cannot call this |
| PATCH | `/api/v1/rooms/{roomId}` | admin, owner | Name, dates, NDA text (increments version), watermark template | Each change audited (FR-036) |
| POST | `/api/v1/rooms/{roomId}/open` | admin, owner | Open a draft or closed room | Audited |
| POST | `/api/v1/rooms/{roomId}/close` | admin, owner | Close; ends all visitor sessions (FR-007) | Audited; emits `room.closed` (FR-038) |
| POST | `/api/v1/rooms/{roomId}/reopen` | admin, owner | Reopen a closed room for a final round (User Story 9) | Audited |
| DELETE | `/api/v1/rooms/{roomId}` | admin, owner | Delete room, groups, grants, sessions, webhook. Folder kept (FR-005) | Audited |
| POST | `/api/v1/rooms/{roomId}/owner` | owner | Hand over ownership to an admin | Audited |
| GET | `/api/v1/rooms/{roomId}/members` | deal team | List internal members | |
| POST | `/api/v1/rooms/{roomId}/members` | admin, owner | Add an internal account with role `admin`, `editor` or `viewer` | Viewer may not call (User Story 1) |
| DELETE | `/api/v1/rooms/{roomId}/members/{uid}` | admin, owner | Remove a member | |
| GET | `/api/v1/rooms/{roomId}/groups` | deal team | List groups, limits, participant counts | |
| POST | `/api/v1/rooms/{roomId}/groups` | admin, editor, owner | Create group. Refused above 50 (FR-008) | Audited |
| DELETE | `/api/v1/rooms/{roomId}/groups/{groupId}` | admin, owner | Delete group; ends its sessions at once (spec edge case) | Audited |
| PUT | `/api/v1/rooms/{roomId}/grants` | admin, editor, owner | Set one grant: body `groupId`, `fileId`, `level` (`none`, `view`, `download`) | Audited with old and new level (FR-036) |
| GET | `/api/v1/rooms/{roomId}/groups/{groupId}/preview` | deal team | "Preview as bidder group" data: the visible tree for that group (FR-012) | Never served to visitors |
| GET | `/api/v1/rooms/{roomId}/visitors` | deal team | All participants with their group and inviter (FR-024) | |
| POST | `/api/v1/rooms/{roomId}/visitors` | admin, editor, owner | Invite an address to a group (FR-013 uniqueness, FR-022 limit) | Audited; sends the same invitation mail as a lead's invite (FR-021) |
| DELETE | `/api/v1/rooms/{roomId}/visitors/{visitorId}` | admin, editor, owner | Remove a visitor; ends session at once (FR-018) | Audited |
| GET | `/api/v1/rooms/{roomId}/activity` | deal team | Paged activity list (FR-033) | Query: `groupId?`, `visitorId?`, `type?`, `from?`, `to?`, `page`, `size` |
| GET | `/api/v1/rooms/{roomId}/activity.csv` | deal team | CSV export (FR-033, SC-007) | Columns: `room,group,visitor_email,index,event,time` |
| PUT | `/api/v1/rooms/{roomId}/items/order` | editor, admin, owner | Reorder siblings; body `parentItemId`, `itemIds[]` | Numbers follow (FR-030) |
| GET | `/api/v1/rooms/{roomId}/index.pdf` | deal team | Full index (deal team view) | |
| GET | `/api/v1/rooms/{roomId}/webhook` | admin, owner | Webhook URL, last status, last response excerpt. Secret is never returned; response has `hasSecret: bool` | |
| PUT | `/api/v1/rooms/{roomId}/webhook` | admin, owner | Set URL and optional secret; `http`/`https` only (FR-041) | Secret write-only. Audited with URL change (FR-036) |
| POST | `/api/v1/rooms/{roomId}/webhook/test` | admin, owner | Send `test` event; returns `{status, responseBody}` within 10 s (FR-040, SC-008) | Timeout returns `{status: null, error: "timeout"}` |
| GET | `/api/v1/rooms/{roomId}/webhook/deliveries` | admin, owner | Failed and recent deliveries with final failure (FR-039) | |

## 2. Bidder-lead routes (`/api/v1/rooms/{roomId}/team`)

A lead is a visitor with role `lead`. These routes are called from the visitor session (`#[PublicPage]`), not a Nextcloud login. Every route checks that the target belongs to the lead's own group (FR-020).

| Method | Path | Purpose | Refused when |
|---|---|---|---|
| GET | `/team` | List own group's participants | Caller is not a lead |
| POST | `/team/invitations` | Invite an address to own group; same email as deal-team invite (FR-021) | Address is in another group (neutral message, FR-013 edge case); group at limit (User Story 5) |
| PATCH | `/team/members/{visitorId}` | Promote to `lead` or demote to `member` | Target is in another group; demoting the last lead (FR-023) |
| DELETE | `/team/members/{visitorId}` | Remove a person from own group | Target is in another group |

## 3. Visitor routes (`/r/{roomToken}`)

Public pages. `{roomToken}` is the room entry token. Each request resolves the room from `token_hash`, then the session from the cookie.

| Method | Path | Purpose | Notes |
|---|---|---|---|
| GET | `/r/{roomToken}` | Room entry page | Shows sign-in, or "Room closed" when the room is closed (FR-007) |
| POST | `/r/{roomToken}/code` | Request a sign-in code for an email | Body: `email`. Always returns the same "Check your inbox" response (FR-016). Sends mail only for invited addresses. Throttled (R-07) |
| POST | `/r/{roomToken}/verify` | Verify a code | Body: `email`, `code`. Rejects reused, expired, wrong and paused cases with the same `400 invalid_code` response, so a pause does not reveal that an address was invited (FR-014, FR-015, FR-016). On success sets the session cookie |
| POST | `/r/{roomToken}/nda` | Accept the current NDA version | Stores time, address and version (FR-017) |
| POST | `/r/{roomToken}/signout` | End own session | |
| GET | `/r/{roomToken}/tree` | Visible tree for the visitor's group | Only granted items (FR-010). Requires current NDA |
| GET | `/r/{roomToken}/search?q=` | Search within visible items | Only granted items (FR-010) |
| GET | `/r/{roomToken}/items/{fileId}` | Metadata for one visible item | `404` when not visible |
| GET | `/r/{roomToken}/items/{fileId}/pages/{page}` | Watermarked page image (PNG or WebP) | Refused when the group has no grant, when the page is out of range, or when the room is closed. Records `document.viewed` (FR-033, FR-035) |
| GET | `/r/{roomToken}/items/{fileId}/download` | Download | Refused unless grant is `download` (FR-029) and room is open. PDF and Office files: watermarked PDF (FR-027). Other types: original file |
| GET | `/r/{roomToken}/index.{pdf,xlsx}` | Index for the visitor's group | Lists only what the group can see (FR-032) |

**Response rules for viewer pages**: `Cache-Control: private, no-store` on pages and downloads. Images may be cached privately per session only. The viewer disables text selection and print through the page shell (FR-028). This is a deterrent only (spec Assumptions), not a security boundary.

## 4. Admin routes

| Method | Path | Who | Purpose |
|---|---|---|---|
| GET | `/settings/admin/data_rooms` | instance admin or delegated "Data rooms" section members | Instance settings (FR-043) |
| PUT | `/api/v1/admin/settings` | same | Update: `creatorGroups`, `watermarkTemplate`, `defaultParticipantLimit` (25), `maxGroupsPerRoom` (50), `senderName`. Audited with old and new values (FR-036) |

## Error codes

| HTTP | `code` | When |
|---|---|---|
| 400 | `invalid_input` | Validation failed (name, URL scheme, level, dates) |
| 403 | `forbidden` | Caller has a role but not the required one |
| 404 | `not_found` | Object missing or not visible to the caller |
| 409 | `conflict` | Nested room, group limit reached, last-lead demotion, duplicate address |
| 410 | `room_closed` | Room is closed for this action |
| 400 | `invalid_code` | Visitor sign-in failed for any reason, including a pause (FR-016 keeps this generic) |
| 429 | `rate_limited` | Throttled by `ILimiter` or `IThrottler` |
