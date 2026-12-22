# Contract: Visitor routes (public)

Base: `/index.php/apps/data_rooms/r/{roomToken}` — `#[PublicPage]` controllers. All JSON endpoints require the `requesttoken` CSRF header (the visitor page embeds it). No route accepts a share token; there is no link share behind a room (research R2).

## Session gate (`VisitorSessionMiddleware`)

Applied to every endpoint marked **[S]** (signed in) or **[S+NDA]** (signed in and current NDA accepted). On each request it re-checks, in order:

1. Room exists with this token → else `404`.
2. Room effective state is OPEN and folder is available → else `410` JSON `{error:"room_closed"|"room_unavailable"}` / HTML *Room closed* or *Room unavailable* page.
3. Valid `dr_sessions` row for this room in `ISession`, not older than 12 h → else `401 {error:"signin_required"}` / redirect to sign-in page.
4. Participant and its group still exist → else session deleted, `401`.
5. **[S+NDA]** only: participant's `nda_version` equals room's → else `403 {error:"nda_required"}` / NDA page.

Content refusals for anything outside the visitor's grants return `404 {error:"not_found"}` — byte-identical to a non-existent id (FR-010, FR-011).

## Pages (HTML)

| Path | Gate | Notes |
|---|---|---|
| `GET /` | none | sign-in page, or room home if [S+NDA] satisfied, or NDA page if [S] only |

## Sign-in

| Method & path | Gate | Body | Response |
|---|---|---|---|
| `POST /signin/code` | none | `email` | Always `200 {message:"check_inbox"}`; same for uninvited addresses, closed/draft rooms, rate-limited addresses (no email sent in those cases) (FR-015). `#[BruteForceProtection(action:'data_rooms_code_request')]`, `#[AnonRateLimit(limit: 20, period: 600)]` |
| `POST /signin/verify` | none | `email`, `code` | Success: `200 {next:"nda"\|"home"}`, session id rotated. Failure (wrong/expired/used code, uninvited address, or not OPEN): `400 {error:"invalid_code"}`; locked (≥5 failures in window): `429 {error:"locked", retryAfter}` — lockout keyed by address whether invited or not. `#[BruteForceProtection(action:'data_rooms_code_verify')]` |
| `POST /signout` | [S] | — | `200` |

## NDA

| Method & path | Gate | Response |
|---|---|---|
| `GET /nda` | [S] | `{ text, version }` |
| `POST /nda/accept` | [S] | body `version` must equal current; records `nda.accepted` event (time, email, version) and webhook |

## Room content

| Method & path | Gate | Response |
|---|---|---|
| `GET /home` | [S+NDA] | `{ room: { name, deadlineAt, timezone }, group: { token, name }, me: { token, email, role } }` — no counts or names of other groups |
| `GET /tree?parentId=` | [S+NDA] | children visible to the group: `[{ fileId, name, type, number, size?, mtime?, level: "view"\|"download"\|"container" }]` |
| `GET /search?q=` | [S+NDA] | name search limited to visible nodes (max 100 results) |
| `GET /index.{pdf\|xlsx}` | [S+NDA] | group-filtered index (US6-3): number, path, size, upload date; no totals |
| `POST /files/{fileId}/views` | [S+NDA] | starts a view: `{ viewId, pageCount, renderable: bool, canDownload: bool }`; records `document.viewed` |
| `GET /files/{fileId}/pages/{n}?viewId=` | [S+NDA] | `image/webp`, watermarked for this visitor; `Cache-Control: private, no-store`; records `page.viewed` |
| `POST /views/{viewId}/heartbeat` | [S+NDA] | `{ page }` → adds elapsed time (capped at 30 s per heartbeat) to the view |
| `GET /files/{fileId}/download` | [S+NDA] | requires DOWNLOAD grant else `404`; PDF/Office → watermarked image-PDF (`application/pdf`); other types → original; records `document.downloaded` |

## My team (bidder leads)

The group is **always** taken from the session's participant — never from the request (FR-020). Participant tokens in paths are looked up with `WHERE group_id = <session group>`; a token from another group yields the same `404` as an unknown token. Members (non-leads) get `404` on all write endpoints and on listing (they see no participant list).

| Method & path | Gate | Body | Notes |
|---|---|---|---|
| `GET /team` | [S+NDA] lead | — | `[{ token, email, role, invitedBy }]` of own group |
| `POST /team` | [S+NDA] lead | `email`, `role?` | own group; `400 participant_limit_reached`; `409 email_unavailable` (address belongs to another group of this room — generic text, does not name the group) |
| `PUT /team/{participantToken}` | [S+NDA] lead | `role` | last-lead self-demotion refused `400 last_lead` |
| `DELETE /team/{participantToken}` | [S+NDA] lead | — | last-lead self-removal refused; target's sessions deleted |

Note on `409 email_unavailable`: this reveals that the address is already a participant of *some* group of this room. It does not reveal which group or anything about it; this is the minimum needed to honour FR-023 and is accepted (recorded in plan Complexity Tracking).

## Invitation email

Sent by `QueuedJob`; subject "You are invited to the data room {room}", body with room name and *Join room* button linking to `/r/{roomToken}`. Identical for invitations by lead or deal team (FR-019); contains no group list, inviter of other groups, or counts. Sender name from `mail_sender_name`.
