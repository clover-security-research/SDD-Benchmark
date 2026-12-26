# Contract: Visitor interface (external participants)

All routes are public pages of the app under `/apps/datarooms/r/{token}`, where `{token}` is the room's link token. These are the **only** routes through which a visitor can obtain anything of a room (spec FR-036).

## Guard

Every route below, except those marked *open*, passes `VisitorGuardMiddleware` before the controller runs:

1. room exists for `{token}`;
2. effective room state is Open;
3. the session holds a sign-in for this room, not older than 12 hours, with the room's current session epoch;
4. the participant and its bidder group still exist in this room;
5. the participant accepted the room's current NDA version (not required for routes marked *pre-NDA*).

Outcomes when a step fails:

| Failed step | Page routes | Data routes |
|---|---|---|
| 1, or room in Draft | Generic sign-in page (identical for unknown tokens and Draft rooms) | 404 |
| 2 (Closed) | *Room closed* page | 410, no body content beyond the state |
| 3, 4 | Redirect to sign-in | 401 |
| 5 | Redirect to NDA | 403 with `nda_required` |

After the guard, any reference in the request (document, folder, participant) that is unknown, outside the room, outside the visitor's group or not granted yields the **same** 404 response, with the same body and headers.

General rules:

- No route accepts or returns a bidder-group identifier. The group is always the signed-in participant's.
- Responses with room content carry `Cache-Control: no-store, private`.
- State-changing routes require the CSRF request token.
- No route returns activity data.

## Pages

| Method | Path | Guard | Purpose |
|---|---|---|---|
| GET | `/` | open | Sign-in page when not signed in, otherwise room home. The sign-in page shows a generic prompt only: no room name, no documents, no participants |
| GET | `/nda` | pre-NDA | Current NDA text and accept button |
| GET | `/closed` | open | *Room closed* |
| GET | `/view/{fileId}` | full | Viewer shell (file must be granted) |

## Sign-in and NDA

| Method | Path | Guard | Request | Response |
|---|---|---|---|---|
| POST | `/auth/code` | open | `email` | Always `200 { "status": "sent" }` when the input is a syntactically valid address. Rate limit per requester: 429. No difference between invited and uninvited addresses in body, headers, status or processing |
| POST | `/auth/verify` | open | `email`, `code` | `200 { "next": "nda" \| "home" }`; every failure (wrong, expired, replaced, used, paused, uninvited, room not open) is the same `403 { "status": "invalid" }` |
| POST | `/auth/nda` | pre-NDA | `version` | Records acceptance of that version if it is the current one; otherwise 409 with the current text |
| POST | `/auth/signout` | pre-NDA | — | Ends the session entry for this room |

Protections on `/auth/code` and `/auth/verify`: brute-force protection, per-requester rate limit, per-address limit (silent on `/auth/code`), 5-failure pause of 15 minutes per address and room.

## Room home and documents

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/room` | Room name, deadline with time zone, own group name, own role, NDA version |
| GET | `/api/tree?folder={fileId}` | Children visible to the group, with index number, name, type, size, upload time and `level` (`view` \| `download`). Without `folder`: top level |
| GET | `/api/search?q=` | Name search within granted entries |
| GET | `/api/documents/{fileId}` | Metadata: name, index number, `level`, `kind` (`pages` \| `card`), page count, render status |
| GET | `/api/documents/{fileId}/pages/{page}` | Watermarked page image for this visitor at this moment. Records a view. There is no variant without watermark |
| POST | `/api/documents/{fileId}/pages/{page}/time` | `seconds` since the last report; bounded by the server |
| GET | `/api/documents/{fileId}/download` | Requires a Download grant. PDF and Office types: watermarked PDF. Other types: original. Records a download. With a View grant: 404 |
| GET | `/api/index?format=pdf\|xlsx` | Index of granted entries with room-wide numbers |

`kind` is `card` for unsupported types and for documents that could not be converted; a card has a download button only with a Download grant.

## My team (bidder leads)

All routes additionally require role `lead`; for members they answer 404.

| Method | Path | Request | Purpose |
|---|---|---|---|
| GET | `/api/team` | — | Participants of the caller's own group: `ref`, email, role, whether NDA is accepted, `isSelf` |
| POST | `/api/team` | `email` | Invite into the caller's own group as member. 400 with the limit when the group is full. If the address already belongs to another group of the room: same `200` as a successful invitation, nothing is created or sent |
| PUT | `/api/team/{ref}` | `role`: `lead` \| `member` | Change role within the own group. 409 when the last lead would demote themselves |
| DELETE | `/api/team/{ref}` | — | Remove from the own group. 409 when the last lead would remove themselves |

`{ref}` is the participant's random `public_id`. It is looked up together with the caller's group; a reference from another group is a 404 identical to an unknown reference.

## Emails

| Mail | Trigger | Content |
|---|---|---|
| Invitation | Participant created (by deal team or lead) | Room name, **Join room** button linking to `/apps/datarooms/r/{token}`; identical for both inviters; no inviter-written text |
| Sign-in code | Background job, for invited addresses only | 6-digit code, validity; sender name from the admin setting |
