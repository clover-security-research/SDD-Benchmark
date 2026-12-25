# Contract: Visitor interface (public, no account)

Everything an external person can reach. All routes belong to the `datarooms` app, are declared
with `#[PublicPage]`, and exist only while the app is enabled. `{token}` is the room token.

Base paths: pages and binary responses under `/index.php/apps/datarooms/r/{token}`, JSON under
`/ocs/v2.php/apps/datarooms/api/v1/r/{token}` (OCS envelope, `OCS-APIRequest: true`).
State-changing requests need the request token (CSRF) of the page.

## Rules that apply to every route

1. **Gate.** Each route is marked with exactly one gate; a route without a gate is rejected by
   middleware.
   - *none*: usable without sign-in. Receives and returns **no room data**.
   - *signed-in*: valid session for this room, participant and group still exist, room open for
     visitors (state open, not suspended, deadline not passed, owner still valid).
   - *accepted*: *signed-in* and the participant accepted the room's current NDA version.
2. **Identity comes from the session.** No request carries a group id, a participant's internal id,
   an email address of the caller, or a role. Sending such fields has no effect.
3. **One refusal.** "Not granted", "not in this room", "unknown id", "another group's participant"
   and "does not exist" all produce the same response: HTTP 404 with the same body. Insufficient
   level (View where Download is needed) produces the same 404.
4. **Gate failures.** Not signed in → 401 (pages redirect to sign-in). NDA not accepted → 403 with
   `{"reason":"nda"}` and nothing else (pages show the NDA). Room not open → pages show the neutral
   *not open* or *Room closed* page; JSON returns 403 with `{"reason":"closed"}`.
5. **No counts, no foreign names.** No response contains other groups, their names or number,
   participants of other groups, or internal ids of groups, participants or rooms.
6. **Documents and folders** are addressed by file id (`nodeId`). Before use, the service verifies
   that the node lies inside this room's folder and resolves the caller's effective level.
7. Responses with room content carry `Cache-Control: private, no-store`.

## Pages

| Method and path | Gate | Result |
|---|---|---|
| `GET /r/{token}` | none | Sign-in page, or *not open* / *Room closed* page. Identical for an unknown token and a draft room. Shows no room name, deadline or NDA (FR-025). Signed-in visitors are forwarded to the NDA or the room home. |
| `GET /r/{token}/home` | accepted | Room home (application shell; data comes from the JSON routes). |

## Sign-in

| Method and path | Gate | Request | Response |
|---|---|---|---|
| `POST …/signin/code` | none | `email` | Always `200 {}` and the page shows *Check your inbox*, whether or not the address is invited, the room is open, or the address is paused. Same duration for all cases as far as practical. Source-based throttling may answer 429 for any address. |
| `POST …/signin/verify` | none | `email`, `code` (6 digits) | `200 {"next":"nda"\|"home"}` and a session, or `403 {}` for every failure (wrong, expired, used, paused, not invited, room not open). |
| `POST …/signout` | signed-in | – | `200 {}`; session removed. |

## NDA

| Method and path | Gate | Response |
|---|---|---|
| `GET …/nda` | signed-in | `{"version": int, "text": string, "accepted": bool}`: the only room data available before acceptance. |
| `POST …/nda/accept` | signed-in | body `version`; must equal the current version, else 409. Records time, address and version. |

## Room content

| Method and path | Gate | Response |
|---|---|---|
| `GET …/room` | accepted | `{"name", "bidDeadline", "deadlineTimezone", "groupName", "role": "lead"\|"member"}`. `groupName` is the caller's own group. |
| `GET …/nodes?parent={nodeId}` | accepted | Children visible to the caller's group: `[{"nodeId","type":"folder"\|"file","name","indexNumber","size","mtime","mime","level":"view"\|"download"\|null}]`. `level` is `null` for a folder shown only as the path to a granted folder. Omitting `parent` lists the top level. |
| `GET …/search?q=` | accepted | Same item shape, granted items only; `q` min. 2 characters; max. 100 results. |
| `GET …/doc/{nodeId}` | accepted | `{"nodeId","name","indexNumber","viewable": bool,"pages": int\|null,"downloadable": bool,"reason": null\|"unsupported"\|"unrenderable"}`. Records *document viewed*. |
| `GET /r/{token}/doc/{nodeId}/page/{n}` | accepted | `image/png` of page `n`, watermarked for the caller at request time. Never served without the caller's watermark (FR-038, FR-039). Records *page viewed*. |
| `POST …/doc/{nodeId}/page/{n}/heartbeat` | accepted | `204`. Credits bounded viewing time to the caller's open page (FR-050). |
| `GET /r/{token}/doc/{nodeId}/download` | accepted + Download level | PDF and Office: `application/pdf`, watermarked on every page for the caller. Other types: the original. Records *document downloaded*. |
| `GET /r/{token}/index.{pdf\|xlsx}` | accepted | Room index restricted to the caller's grants, numbers unchanged (FR-046). Records *index downloaded*. |

There is no route for thumbnails, originals of PDF/Office files, versions, activity, other groups,
deal-team data or integrations.

## My team

The group is always the caller's own. `{pid}` is a participant's `public_id`.

| Method and path | Gate | Role | Request | Response |
|---|---|---|---|---|
| `GET …/team` | accepted | lead or member | – | `[{"id": public_id, "email", "role", "ndaAccepted": bool, "self": bool}]` for the caller's group. |
| `POST …/team` | accepted | lead | `email` | `201` with the new member, also when the address belongs to another group (then nothing is added or sent and room admins are notified; the response is indistinguishable, FR-034). `409` when the caller's own group is full. |
| `PUT …/team/{pid}` | accepted | lead | `role: "lead"\|"member"` | `200`; `409` when it would leave the group without a lead; common 404 for anyone outside the caller's group. |
| `DELETE …/team/{pid}` | accepted | lead | – | `200`; same `409` / 404 rules. |

Members calling the three writing routes get the common 404.

## Requirement coverage

FR-016 to FR-018, FR-020 to FR-027, FR-030 to FR-035, FR-037 to FR-039, FR-041, FR-044, FR-046,
FR-049, FR-050; SC-002, SC-003, SC-004, SC-008, SC-009.
