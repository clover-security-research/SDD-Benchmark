# Contract: Visitor (public) pages and API

All routes are `#[PublicPage]`, scoped to one room by its token. Base page:
`/apps/datarooms/r/{token}`; API: `/ocs/v2.php/apps/datarooms/api/v1/visitor/{token}/…`.
CSRF token required for all non-GET calls (public page session).

## Uniform responses

| Situation | Response |
|---|---|
| Unknown token | standard Nextcloud 404 page (tokens are unguessable; no room data involved) |
| Room `draft` / `unavailable` | neutral *Room not open* page; API 403 `{"state":"not_open"}` |
| Room `closed` (incl. deadline passed) | neutral *Room closed* page; API 403 `{"state":"closed"}` |
| No / expired / revoked session | API 401 `{"state":"signed_out"}`; page shows sign-in |
| NDA not accepted (current version) | API 403 `{"state":"nda_required"}` on every content route |
| Item outside room, not granted, or non-existent | **404 with identical empty OCS body** on every route (FR-011) |

`VisitorMiddleware` performs, in order and on every request: session lookup by token hash and
expiry → participant exists → group exists → room exists, state open, deadline not passed,
backing user valid → NDA version matches (content routes) → for lead-only routes, `role = lead`.

## Sign-in

| Method & path | Body | Response |
|---|---|---|
| `POST /visitor/{token}/code` | `{email}` | always `200 {"message":"Check your inbox"}`, padded to ≥1500 ms; email sent only if invited, room open, not locked, under rate limit. `#[BruteForceProtection(action:'datarooms_code')]`, `#[AnonRateLimit(limit: 10, period: 900)]` |
| `POST /visitor/{token}/verify` | `{email, code}` | `200 {"ndaRequired": bool}` and session established; `403 {"error":"invalid_or_expired"}` on any failure (wrong code, expired, locked, not invited — indistinguishable), throttled |
| `POST /visitor/{token}/signout` | — | `200`; session row deleted |
| `GET /visitor/{token}/nda` | — | `200 {version, text}` (session required, NDA not required) |
| `POST /visitor/{token}/nda` | `{version}` | `200`; refused if version ≠ current; records acceptance + `nda.accepted` event |

## Room home and documents (session + NDA)

| Method & path | Response |
|---|---|
| `GET /visitor/{token}/me` | `{email, groupName, role: 'lead'|'member', roomName, deadline, deadlineTz}` — own group only |
| `GET /visitor/{token}/tree?folderId=` | `VisitorTree`: `{folder: {id, name, indexNumber, navigationOnly}, children: [{id, name, indexNumber, isFolder, navigationOnly, size?, mtime?, canDownload}]}` |
| `GET /visitor/{token}/search?q=` | same item shape, only granted documents/folders |
| `GET /visitor/{token}/documents/{fileId}` | `{name, indexNumber, size, mtime, pageCount, status, canDownload}` |
| `GET /apps/datarooms/r/{token}/documents/{fileId}/pages/{page}?width=800|1600` | `image/jpeg` with this visitor's watermark; `Cache-Control: no-store, private` |
| `POST /visitor/{token}/views` | `{fileId}` → `{viewId}`; writes `document.viewed` |
| `POST /visitor/{token}/views/{viewId}/pages` | `{page, durationMs}` heartbeat; duration capped to elapsed time |
| `GET /apps/datarooms/r/{token}/documents/{fileId}/download` | Download grant: watermarked PDF (PDF/Office) or original (other types), writes `document.downloaded`; View grant: `403 {"error":"download_not_allowed"}`; not granted: 404 |
| `GET /apps/datarooms/r/{token}/index.pdf`, `index.xlsx` | filtered index (FR-037) |

Decision for View-grant download: return **403 `download_not_allowed`** — the visitor already knows the
document exists (it is granted), so this reveals nothing; ungranted items return 404.

No endpoint ever returns: original bytes under View, non-watermarked page images, group ids,
other groups' names, counts or participants, or any activity.

## *My team* (session + NDA + role lead)

The group is **always** the caller's own `participant.group_id`; no group id is accepted.

| Method & path | Body | Response / errors |
|---|---|---|
| `GET /visitor/{token}/team` | — | `[{id, email, role, invitedBy, invitedAt}]` own group only |
| `POST /visitor/{token}/team` | `{email}` | `201`, member + invitation (same template as deal team, FR-023); `409 group_full`; `409 email_taken` (address already in this room — message does not say which group) |
| `PUT /visitor/{token}/team/{participantId}` | `{role}` | `200`; `404` if participant not in own group; `409 last_lead` |
| `DELETE /visitor/{token}/team/{participantId}` | — | `200`; `404` if not in own group; `409 last_lead` |

Members (non-lead) get `404` on all `/team` routes (FR-022; US4-6 "refused").

## Viewer UI requirements (FR-033)

Page images only (no text layer); CSS `user-select: none`; `@media print` hides all content;
context menu and drag of images suppressed. Text-only rendering of all user-provided strings.
