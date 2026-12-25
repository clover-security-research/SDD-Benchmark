# HTTP contract: Data Rooms

Conventions: JSON, OCS-style envelopes are not used; controllers extend `OCP\AppFramework\Controller` with attribute routes and are described in `apps/datarooms/openapi.json`. Errors for anything the caller may not know about (wrong room, other group, no grant) are **404 with an identical body**; authorisation is checked before any lookup result is returned (FR-012).

## Deal team (Nextcloud login, CSRF protected)
Base `/apps/datarooms/api/v1`. Role per matrix FR-035: A=admin, E=editor, V=viewer.

| Method & path | Role | Purpose |
|---|---|---|
| POST `/rooms` {fileId, name, deadline, tz} | creator (allowed to create + share rights) | create room (FR-001/002/007) |
| GET `/rooms`, GET `/rooms/{id}` | any team | list/read |
| PATCH `/rooms/{id}` | A | name, NDA, dates, watermark |
| POST `/rooms/{id}/open`, `/close`, `/reopen` | A | state |
| DELETE `/rooms/{id}` | A | delete room data only |
| PUT `/rooms/{id}/team/{uid}` , DELETE, POST `/rooms/{id}/owner` | A | deal team, ownership |
| GET/POST/DELETE `/rooms/{id}/groups[/{gid}]` | A | groups |
| PUT/DELETE `/rooms/{id}/groups/{gid}/grants/{fileId}` {level} | A | grants |
| GET/POST/PATCH/DELETE `/rooms/{id}/participants[/{pid}]` | A | all groups, shows inviter |
| GET `/rooms/{id}/tree?asGroup={gid}` | A, E, V (as group: A only) | browse; preview creates no events |
| PUT `/rooms/{id}/index/order` | A, E | reorder |
| GET `/rooms/{id}/index.pdf`, `/index.xlsx` | team | full index |
| GET `/rooms/{id}/activity`, `/activity.csv` | A, E, V | filters group/participant |
| PUT/GET `/rooms/{id}/webhook` (secret write-only), POST `/webhook/test` | A | webhook, test returns status + truncated body |

## Visitor (app session cookie, no Nextcloud login)
Base `/apps/datarooms/r/{publicToken}`. All content routes use `VisitorSessionMiddleware` + `RoomAccessGuard`.

| Method & path | Purpose |
|---|---|
| GET `/` | shell page; sign-in form or room home depending on session |
| POST `/code` {email} | always the same 200 response "Check your inbox"; throttled per client and address |
| POST `/verify` {email, code} | sets session; same error for all failures; lockout silent-neutral |
| POST `/nda` | accept current NDA version |
| POST `/logout` | end session |
| GET `/tree?folder={id}` | only granted folders/documents, index numbers group-relative |
| GET `/doc/{fileId}/info` | page count, kind (pages/card), `canDownload` |
| GET `/doc/{fileId}/page/{n}` | watermarked page image; `no-store` |
| POST `/doc/{fileId}/heartbeat` {page, seconds} | time spent |
| GET `/doc/{fileId}/download` | requires Download grant; watermarked PDF or original |
| GET `/index.pdf`, `/index.xlsx` | group-scoped index |
| GET/POST/PATCH/DELETE `/team[/{pid}]` | leads only; group taken from session, any client group value ignored |

Guard order for every content route: room exists and open (and before deadline) → session valid and not expired → participant active and group exists → NDA of current version accepted (except `/nda`, `/logout`) → grant on the node (404 if none; 403-equivalent 404 for View-only download) → act → record event.

## Admin
`IDelegatedSettings` section "Data rooms"; settings in D13 of research.md; each change emits an audit event.
