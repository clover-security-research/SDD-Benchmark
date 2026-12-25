# Contract: Visitor interface

Public routes of the app for people without an account, declared with `#[PublicPage]` and `#[FrontpageRoute]`. Base: `/apps/data_rooms/r/{token}`; the page itself is served at the base, the JSON API under `/api`.

## Rules that apply to every route

1. **Who is asking is taken from the session only.** No route accepts a bidder group, and a participant id is accepted only on *My team* routes, where it is looked up inside the session's own group.
2. **Checks on every request, in this order**, before the controller runs: room exists; room is open at this moment (state, opening date, deadline) and not suspended; session exists, belongs to this room and is younger than 12 hours; participant and bidder group still exist; current NDA version accepted. The stage column says how far a route is exempt.
3. **One answer for "not there".** A document, folder, page or participant that does not exist, lies outside the room, or is not granted to the session's group gives the same `404` without detail.
4. **Room not available.** Without a session, a room that is in draft, closed, suspended, deleted or unknown gives the same neutral *Room unavailable* page and the same `404` body from the API. With a session row for that room that is still within its 12 hours, a closed room gives *Room closed* (`403`, `{ "state": "closed" }`).
5. **No identifiers that count.** Group and participant ids are random strings. No response contains totals of anything the visitor cannot see.
6. **Nothing is writable** except sign-in, NDA acceptance, heartbeat and *My team* (FR-032).
7. CSRF protection, brute-force protection and rate limits of the platform apply; page images and downloads are sent with `Cache-Control: no-store`.

Stages: **0** no session needed · **1** code verified · **2** group chosen · **3** NDA accepted (full access).

## Sign-in and NDA

| Method and path | Stage | Purpose | Notes |
|---|---|---|---|
| `GET /` | 0 | The room page | Before sign-in it shows the sign-in form and no room name (FR-026) |
| `POST /api/code` | 0 | Request a code for `email` | Always `200 { "status": "sent" }` after the same minimum time, invited or not (FR-025). Limited per address and per requester |
| `POST /api/verify` | 0 | Enter `email` and `code` | Success: `{ next: "choose" \| "nda" \| "home", teams?: [{ id, name }] }`. Any failure, including pause after 5 wrong codes, unknown address and expired code: the same `403 { "status": "failed" }` |
| `POST /api/team-choice` | 1 | Choose one of the visitor's own participations | `id` must be one of those offered |
| `GET /api/nda` | 2 | NDA text and version, room name | |
| `POST /api/nda/accept` | 2 | Accept `version` | Refused if `version` is not the current one; recorded with time, address and version |
| `POST /api/signout` | 1 | End the session | |

## Room content

| Method and path | Stage | Purpose | Notes |
|---|---|---|---|
| `GET /api/home` | 3 | Room name, own group name, own role, opening date and deadline with time zone, top-level folders | |
| `GET /api/tree?folder={fileId}` | 3 | Items of a folder: id, name, type, index number, size, grant level | Only granted items and folders on the way to granted ones |
| `GET /api/search?q=` | 3 | Search by name within the granted part | |
| `GET /api/documents/{fileId}` | 3 | Name, index number, type, whether it can be shown, page count when known, whether download is allowed | |
| `GET /api/documents/{fileId}/pages/{n}` | 3 | Page `n` as an image with the visitor's watermark | Records a page view; response header carries the view id for heartbeats. Never served without watermark |
| `POST /api/views/{viewId}/heartbeat` | 3 | "Still looking at this page" | No body values are used; time is measured by the server and bounded |
| `GET /api/documents/{fileId}/download` | 3 | Download | Only with a *Download* grant, else `404`. PDF and Office: watermarked PDF, or an error if it cannot be produced. Other types: the original. Recorded |
| `GET /api/index?format=pdf\|xlsx` | 3 | Room index, granted part only | See [exports.md](./exports.md) |

## My team (bidder leads)

The lead role is read from the participant row on each call; members get `404` on all of these.

| Method and path | Stage | Purpose | Notes |
|---|---|---|---|
| `GET /api/team` | 3 | Participants of the session's group: id, email, role, NDA accepted or not | |
| `POST /api/team` | 3 | Invite `email` as member | Duplicate in the own group: `409`. At the limit: `409`. An address that is in another group gives the normal success. Limited per lead and per group over time (FR-037) |
| `PATCH /api/team/{participantId}` | 3 | Make lead or member | Last lead cannot be demoted: `409` |
| `DELETE /api/team/{participantId}` | 3 | Remove | Last lead cannot remove themselves: `409` |

## What visitors never receive

Original files or unwatermarked renderings under a *View* grant; document text; names, paths, counts or ids of anything not granted; other bidder groups or their participants; deal-team accounts, uploader names or paths outside the room; any activity data; webhook or room settings.

## Emails

| Email | Sent when | Contains |
|---|---|---|
| Invitation | A room admin or a lead invites an address | Room name, sender name set by the instance admin, *Join room* button to the room address |
| Sign-in code | An invited address requests a code | Room name, sender name, the 6-digit code and its validity |

Invitations look the same whoever sent them. No email contains document names, participants or bidder groups (FR-038).
