# Contract: Visitor HTTP routes

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Data model**: [data-model.md](../data-model.md)

Visitors are external people without a Nextcloud account. They use routes under `/apps/data_rooms/r/{roomId}/...`. Every route below is `#[PublicPage]`, except that all but the sign-in request require a valid visitor session cookie. A session is checked before any other work, including the NDA check and the room state check.

## Conventions

- **Session cookie**: `data_rooms_session_{roomId}`, HttpOnly, Secure, SameSite=Strict, path `/apps/data_rooms/r/{roomId}`.
- **Not-visible response**: for a folder or document with no grant for the visitor's group, for a nonexistent item, and for an item in another room, the response is the same status and body (`404`, `{"error":"not_found"}`). This is required by FR-010.
- **Closed room**: `403` with `{"error":"room_closed"}` and the "Room closed" page for HTML requests (FR-037).
- **NDA not accepted**: `403` with `{"error":"nda_required"}`; the HTML flow redirects to the NDA step (US1 scenario 3).
- **Cache**: every response that includes room content sends `Cache-Control: private, no-store`.
- **CSRF**: state-changing routes require the Nextcloud request token. Sign-in routes use `#[NoCSRFRequired]` with the token issued in the sign-in page.

## Sign-in

### `POST /apps/data_rooms/r/{roomId}/sign-in`

Request an emailed code.

- Body: `email` (string).
- Rate limit: `#[AnonRateLimit]`, plus `#[BruteForceProtection]` through `IThrottler`.
- Response: always `202` with `{"status":"check_inbox"}`, whatever the address (FR-014). A code is sent by `SendSignInCodeJob` only if the address is an active participant of an open room. The timing of the response must not depend on whether the address is invited (queued send).
- If the room is closed or in draft: the same `202` response, and no code is sent.

### `POST /apps/data_rooms/r/{roomId}/sign-in/code`

Exchange the code for a session.

- Body: `email`, `code` (six digits).
- Success: `200` with `{"status":"signed_in","nda":{"version":<int>,"accepted":<bool>}}` and a session cookie.
- Wrong code: `401` with `{"error":"invalid_code","attemptsLeft":<int>}`. The fifth wrong code locks the address: `423` with `{"error":"locked","retryAfterSeconds":900}` (FR-013).
- Expired, used or unknown code: `401` with `{"error":"invalid_code"}`; the same body for all three (spec edge cases).
- Other addresses are not affected by a lock (spec edge case).

### `POST /apps/data_rooms/r/{roomId}/sign-out`

- Revokes the current session. `204`.

## NDA

### `GET /apps/data_rooms/r/{roomId}/nda`

- Returns the current NDA text and version. `200` with `{"version":<int>,"text":"..."}`.

### `POST /apps/data_rooms/r/{roomId}/nda/accept`

- Body: `version` (int, must equal the current version).
- `200` with `{"accepted":true,"version":<int>}`. Writes an acceptance and an `nda.accepted` event (FR-015).
- A stale version: `409` with `{"error":"nda_version_changed"}`.

## Room home, folders and documents

All of the following require an accepted current NDA, except the NDA routes above.

### `GET /apps/data_rooms/r/{roomId}`

- Room home for the visitor's group: name, deadline with time zone, team contact (group lead), and the visible top-level items with index numbers.
- Response: `200` JSON (for the Vue viewer) or the server-rendered page shell.

### `GET /apps/data_rooms/r/{roomId}/folders/{nodeId}`

- Lists the visible children of a folder, with index number, type, name, size, upload date, and the visitor's effective level (`view` or `download`) for each document.
- `404` (not visible) for folders without a grant, per FR-010.

### `GET /apps/data_rooms/r/{roomId}/search?q=...`

- Searches only visible items. Results carry the same numbers. Hidden items never appear, not even as counts (spec US2 scenario 6).

### `GET /apps/data_rooms/r/{roomId}/documents/{nodeId}`

- Document metadata: name, type, index number, the visitor's level and a `viewable` flag. No page count (spec Q1).
- For unsupported types: file card only (FR-023).

### `GET /apps/data_rooms/r/{roomId}/documents/{nodeId}/pages/{page}?width=<px>`

- The only route that returns document content for View grants.
- Response: `200 image/png` (or `image/webp` if the renderer supports it), watermarked (FR-024).
- Page index starts at 1. `page` beyond the last page: `404`. A page that cannot be rendered: `422` with `{"error":"render_failed"}`, and only this document fails (spec edge case).
- Width is clamped to a server maximum; the cache key uses the clamped value.
- Requires an existing viewing session; each request writes a `document.viewed` event only once per page per session window (heartbeat-based duration is sent separately).

### `POST /apps/data_rooms/r/{roomId}/documents/{nodeId}/heartbeat`

- Body: `page`, `seconds` (client-measured, capped server-side).
- Adds time spent to the `document.viewed` event. `204`.

## Downloads

Only Download grants reach these routes. A View grant gets `403` with `{"error":"download_not_permitted"}` on every route in this section. This matches FR-025: no other route returns file bytes.

### `GET /apps/data_rooms/r/{roomId}/documents/{nodeId}/download`

- PDF and Office documents: watermarked PDF (R6), `Content-Type: application/pdf`, `Content-Disposition: attachment`.
- Other types: the original file.
- Writes `document.downloaded`.
- Failure to assemble the PDF (no Imagick, or render failure): `503` with `{"error":"download_unavailable"}`, and an admin notice is raised.
- If the deadline passes during the transfer, the transfer completes and no new download starts (spec edge case).

## Index

### `GET /apps/data_rooms/r/{roomId}/index.pdf`
### `GET /apps/data_rooms/r/{roomId}/index.xlsx`

- Visitor view: granted documents only, with room-wide numbers (FR-027, FR-028). Columns and format in [exports.md](exports.md).
- Available to every visitor with an accepted NDA (FR-028).

## Team (bidder leads and members)

### `GET /apps/data_rooms/r/{roomId}/team`

- Lead: members of the lead's own group only (US3 scenario 3).
- Member: `403` with `{"error":"not_a_lead"}` (US3 scenario 2).

### `POST /apps/data_rooms/r/{roomId}/team/invitations`

- Lead only. Body: `email`. Adds the person to the lead's group and sends the invitation email naming the room (FR-019).
- Refused when the group is at its limit, with `409` and `{"error":"group_full","limit":<int>}` (FR-021).

### `PATCH /apps/data_rooms/r/{roomId}/team/participants/{participantId}`

- Lead only. Body: `role` (`lead` or `member`). Refused with `403` for participants of another group (US3 scenario 4).

### `DELETE /apps/data_rooms/r/{roomId}/team/participants/{participantId}`

- Lead only, own group only. `204`. Ends that participant's sessions at once (FR-016).

## Route coverage requirement

Every route that can return document bytes or file metadata for a visitor is listed in this document. A test must enumerate the app's routes and fail if a new route returns file content without going through the grant and level check. The list above is the expected set for View grants: `pages/{page}` and the metadata and listing routes only.
