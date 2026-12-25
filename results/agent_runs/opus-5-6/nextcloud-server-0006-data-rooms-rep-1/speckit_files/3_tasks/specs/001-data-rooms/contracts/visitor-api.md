# Contract: Visitor API

For people identified by email. All paths contain the room `token`. None of these endpoints looks at a Nextcloud login.

- **JSON (OCS)**: `/ocs/v2.php/apps/data_rooms/api/v1/visitor/{token}`
- **Pages and binaries**: `/index.php/apps/data_rooms/r/{token}`
- **Session**: cookie `nc_dataroom_{first 8 characters of SHA-256(token)}`, set by the server (research R10)

## Common answers

Checked in this order; the first match wins. `error` is a field of the OCS data.

| Status | `error` | When |
|---|---|---|
| 404 | `not_found` | Unknown room token |
| 403 | `room_closed` | Room is draft or closed, past its deadline, or its folder is unavailable |
| 401 | `sign_in_required` | No valid session, participant or group removed, session older than 12 hours |
| 403 | `nda_required` | Current NDA version not accepted |
| 403 | `forbidden` | Role is not sufficient, for example a member on team management |
| 404 | `not_found` | Object hidden, foreign, deleted or never existing; identical body in all cases |
| 429 | `too_many_requests` | Per-source throttling |

The gate column below states what must be passed: **R** room open, **S** session, **N** NDA accepted, **L** lead.

## Sign-in

| Method and path | Gate | Request | Answer |
|---|---|---|---|
| `POST /code` | R | `email` | 200 `{}` in every case that is not paused or throttled; 429 `paused` with `retryAfter` |
| `POST /session` | R | `email`, `code` | 200 `{status: "signed_in"}` or `{status: "choose_group"}`; 403 `invalid_code`; 429 `paused` |
| `GET /session/choices` | R, pending session | | `[{uid, groupName}]`, only the person's own participations |
| `POST /session/choice` | R, pending session | `uid` | 200 `{status: "signed_in"}` |
| `DELETE /session` | – | | 200 |

- 400 `invalid_email` depends only on the syntax of the address.
- Answer, pause, limits and response time are the same for invited and other addresses. When the hourly send limit is reached, the answer stays 200 and nothing is sent.
- Limits per source: `POST /code` 10 per 10 minutes, `POST /session` 20 per 10 minutes, plus brute force protection on wrong codes.

## NDA

| Method and path | Gate | Answer |
|---|---|---|
| `GET /nda` | R S | `{uid, version, content, accepted}` |
| `POST /nda` with `uid` | R S | 200; 409 `nda_outdated` if a newer version exists |

## Room and documents

| Method and path | Gate | Answer |
|---|---|---|
| `GET /` | R S N | `{name, groupName, role, email, deadline, deadlineTimezone}` |
| `GET /tree` | R S N | Visible roots with nested children |
| `GET /documents/{fileId}` | R S N | `{fileId, name, number, mimetype, size, kind, status, version, pageCount, canDownload, failureReason}` |
| `POST /documents/{fileId}/time` with `version`, `page`, `seconds` | R S N | 200; only for pages delivered to this session |

Tree node: `{fileId, type, number, name, size, uploadedAt, kind, canDownload, children}`. A root whose real parent is hidden is given without any reference to it. No counts or totals of hidden items appear. Search works on this tree in the browser.

`kind` is `pages` (PDF, Office, raster image) or `other`. `status` is `preparing`, `ready` or `failed`; `pageCount` is null while unknown.

## Pages and binaries

| Method and path | Gate | Answer |
|---|---|---|
| `GET /r/{token}` | – | HTML page; without a session it contains only the sign-in form, or the *Room closed* page |
| `GET /r/{token}/documents/{fileId}/pages/{page}?version=` | R S N | `image/jpeg` with watermark |
| `GET /r/{token}/documents/{fileId}/download` | R S N, Download grant | Watermarked PDF for PDF and Office; original for all other types |
| `GET /r/{token}/index.pdf`, `/index.xlsx` | R S N | Index of the group's documents only |

- 409 `version_changed`: the document has changed since it was opened.
- 202 `preparing` with `{preparedPages, pageCount}` on download: request again; each request prepares a further block.
- 422 `cannot_render`: never followed by an unmarked file.
- 403 `forbidden` on download with a View grant, since the document itself is visible.
- Every answer has `Cache-Control: private, no-store`. Originals are sent as attachment with `X-Content-Type-Options: nosniff` and a restrictive content security policy.
- The activity row is written before the first byte is sent.
- No route may match the service worker rule for `/preview` (research R14).

## My team

The group always comes from the session. There is no group parameter; an unexpected one is ignored.

| Method and path | Gate | Request | Answer |
|---|---|---|---|
| `GET /team` | R S N L | | `{limit, participants: [{uid, email, role, invitedAt, isSelf}]}` |
| `POST /team` | R S N L | `email`, `role` | 201 participant; 409 `already_member` (own group only); 409 `limit_reached` with `limit` |
| `PUT /team/{uid}` | R S N L | `role` | 200; 409 `last_lead`; 404 for anyone outside the group |
| `DELETE /team/{uid}` | R S N L | | 200; 409 `last_lead`; 404 for anyone outside the group |

An invitation of someone who is in another group gives the ordinary 201. A failed delivery is not shown to the lead; room admins see it.
