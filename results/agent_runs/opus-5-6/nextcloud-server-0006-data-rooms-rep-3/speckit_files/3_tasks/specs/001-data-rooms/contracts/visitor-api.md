# Contract: Visitor pages and API

Base: `/index.php/apps/datarooms/r/{token}`. All are `#[PublicPage]` methods of controllers extending `AVisitorController`. They return HTML or JSON, not OCS. Changing requests need the `requesttoken` header; there is no `OCS-APIRequest` bypass.

`token` identifies the room and gives no right by itself. All other IDs are random public IDs. The group is **always** taken from the session; a group ID in a request is ignored.

## Stages

| Stage | Meaning |
|-------|---------|
| Link | Room exists and is open |
| Pending | Code confirmed, group not yet chosen |
| SignedIn | Valid session, active participant |
| Full | SignedIn and current NDA version accepted |
| Lead | Full and role lead, read from the database per request |

A method without a declared stage is refused.

## Refusals

| Status | `error` | When |
|--------|---------|------|
| 404 | `not_available` | Unknown token, Draft room, or app unusable for visitors; identical for all |
| 403 | `room_closed` | Closed, deadline passed, ended, folder gone, or public links disabled. Takes precedence over 401 |
| 401 | `sign_in_required` | No valid session, or participant or group removed |
| 403 | `nda_required` | Current version not accepted |
| 404 | `not_found` | Any item, participant or view that is missing, not granted or belongs to someone else; one fixed body |
| 403 | `forbidden` | Member calls a Lead method; downloading with a View grant on a visible document |
| 409 | `document_changed` | `rev` is not the current revision |
| 422 | `cannot_prepare` | Password-protected, corrupt, too large, or no converter |
| 429 | `slow_down` | Rate limit; also the sign-in pause |

HTML requests get a page with the same information. No refusal contains the room name, and none states whether something exists. All responses carry `Cache-Control: private, no-store` and `X-Robots-Tag: noindex`.

## Sign-in

| Method and path | Stage | Body | Answer |
|-----------------|-------|------|--------|
| `GET /` | Link | | HTML; before sign-in the title is only "Data room" |
| `POST /code` | Link | `email` | `202 {}` for every syntactically valid address, also over the hourly limit or while paused |
| `POST /sign-in` | Link | `email`, `code` | `200 {next: "nda"\|"room"}` or `200 {next: "choose", groups: [{id, name}]}`; `403 {error: "code_wrong"}`; `429` while paused |
| `POST /sign-in/group` | Pending | `groupId` | `200 {next}` |
| `POST /sign-out` | SignedIn | | `204` |

- `code_wrong` covers wrong, expired, used and never-sent codes. The 5th wrong code starts the pause; during it even a correct code gets `429`.
- Uninvited addresses pass through the same steps, statuses and timing.

## NDA

| Method and path | Stage | Answer |
|-----------------|-------|--------|
| `GET /nda` | SignedIn | `{versionId, roomName, kind: "text"\|"pages", text?, pageCount?, recordingNotice}` |
| `GET /nda/{versionId}/pages/{n}?w=` | SignedIn | Marked JPEG |
| `POST /nda/{versionId}/accept` | SignedIn | `200 {next: "room"}`; `409` if the version is no longer current |

## Room

| Method and path | Stage | Answer |
|-----------------|-------|--------|
| `GET /room` | Full | `{name, group: {name}, me: {email, role}, closesAt, closesAtZone}` |
| `GET /items?parent=` | Full | `{items: [Item]}`; without `parent`, the topmost granted folders |
| `GET /tree` | Full | Granted folders only |
| `GET /search?q=` | Full | `{items: [Item]}`, names only, at most 100 |
| `GET /index?format=pdf\|xlsx` | Full | File with granted items only |

`Item`: `{id, number, name, kind: "folder"|"document", mime, size, uploadedAt, level: "view"|"download", viewable, downloadable}`. Folder sizes and totals count granted items only. Owner, shares, comments, tags, versions, file IDs, etags and names of ungranted parents never appear. A granted folder below an ungranted one is listed at the top level with its full number.

## Documents

| Method and path | Stage | Answer |
|-----------------|-------|--------|
| `POST /documents/{id}/views` | Full | `200 {viewId, rev, pageCount, pages: [{width, height}], widths: [800, 1400, 2200]}`, or `202 {retryAfterMs}` during conversion. Records `document.viewed` once it answers 200 |
| `GET /views/{viewId}/pages/{n}?w=&rev=` | Full | `image/jpeg`, marked for this session and moment. `w` must be an offered width and `1 ≤ n ≤ pageCount` |
| `POST /views/{viewId}/time` | Full | `{page, seconds}` → `204`; bounded by the server clock |
| `POST /documents/{id}/download/prepare` | Full, Download | `200 {ready: true}` or `202 {done, total}`; repeat until ready |
| `GET /documents/{id}/download` | Full, Download | Marked PDF for PDF and Office files; original for other types, as `attachment` with `nosniff`. `409 not_prepared` if step one is missing. No range requests |

The grant is checked again for **every** page and download, including pages of an open view.

## My team

| Method and path | Stage | Body | Answer |
|-----------------|-------|------|--------|
| `GET /team` | Lead | | `{limit, count, participants: [{id, email, role, status, invitedBy}]}`, own group; `invitedBy` is a participant's address or "Deal team" |
| `POST /team` | Lead | `email`, `role` | `201 {participant}`, the same whether or not the address is in another group |
| `PUT /team/{participantId}` | Lead | `role` | `200` |
| `DELETE /team/{participantId}` | Lead | | `204` |

Extra refusals: `409 {error: "group_full", limit}`, `409 {error: "last_lead"}`, `409 {error: "already_member"}` (own group only), `429` for the daily invitation limit.

## Emails

- **Code**: sent only to invited addresses, with the configured sender name; contains the code and its validity, no room name.
- **Invitation**: room name, **Join room** button to `/r/{token}`; no group names, no inviter, no personal token.
