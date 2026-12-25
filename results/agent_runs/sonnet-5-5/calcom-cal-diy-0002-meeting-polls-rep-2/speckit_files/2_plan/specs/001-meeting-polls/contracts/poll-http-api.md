# Contract: Poll HTTP API (`/api/polls/[uid]/*`)

Route handlers in `apps/web/app/api/polls/[uid]/…/route.ts`. Internal to the web app, not a public API (A6), so there is no API v2 versioning. All bodies are JSON validated with Zod. Errors use `{ "error": { "code": string, "message": string } }`, mapped from `ErrorWithCode`.

## Authentication (every endpoint)
Actor is resolved by `PollAccessService`, in this order:
1. NextAuth session of the poll owner → `owner`.
2. `?p=<token>` query (personal link). The first `GET` sets the cookie and redirects to the clean URL.
3. Cookie `poll_<uid>` (personal-link token or email-matched session token).
4. Signed-in non-owner user → `participant` identity from account email (FR-010).
5. Otherwise → `visitor`.

All responses: `Cache-Control: private, no-store`. If `meeting-polls` is disabled: `404` for every endpoint (FR-040).

## Endpoints

| Method & path | Actor | Purpose | Success |
|---|---|---|---|
| `GET /api/polls/[uid]` | any | Poll view DTO for the actor (see poll-view-dtos.md). `?view=participant` allowed for owner and co-organizer ("View as participant" is also done client-side from the organizer payload and needs no reload). | 200 view DTO |
| `POST /api/polls/[uid]/answers` | visitor, participant, signed-in | Body `{ name, email?, answers: [{ timeId, value }], comment? }`. Upserts the row by `emailNormalized`. Sets the cookie and sends the personal-link email on first creation. | 200 `{ participantId, created }` |
| `POST /api/polls/[uid]/claims` | visitor, participant | Body `{ name, email?, timeId }`. Reserve then book. | 201 `{ claimId, status: "CONFIRMED" \| "CONFIRMING", bookingUid? }` |
| `DELETE /api/polls/[uid]/claims/[claimId]` | own row, owner, co-organizer | Unclaim. Cancels the booking. | 200 |
| `POST /api/polls/[uid]/comments` | participant, organizers | `{ body }` | 201 |
| `POST /api/polls/[uid]/invites` | owner, co-organizer | `{ raw: string, message?: string }`. Accepts one address per line or `name,email`. | 200 `{ invited: n, duplicates: [...], invalid: [...] }` |
| `PATCH /api/polls/[uid]/participants/[id]` | own row (name, comment, answers only); owner and co-organizer (any field including `email`, `role`) | Role/email changes by anyone else return `403 POLL_FORBIDDEN`. | 200 |
| `DELETE /api/polls/[uid]/participants/[id]` | owner, co-organizer | Removes row, revokes token, releases claims. | 200 |
| `POST /api/polls/[uid]/finalize` | owner, co-organizer | `{ timeId? , startTime? , attendees: [{ name, email }] }`. Exactly one of `timeId` / `startTime` ("Book another time"). | 200 `{ bookingUid }`; `409 POLL_ALREADY_FINALIZED` |
| `POST /api/polls/[uid]/close` | owner, co-organizer | | 200 |
| `POST /api/polls/[uid]/calendar-check` | any with access | `{ url?: string, useConnectedCalendars?: boolean }` → per-time `busy`/`free` map. Never stores or logs the URL. | 200 `{ times: [{ timeId, busy }] }` |
| `GET /api/polls/[uid]/export` | owner, co-organizer | CSV (formula-neutralised) | 200 `text/csv` |
| `GET /api/polls/[uid]/activity` | owner, co-organizer | Activity log | 200 |

### Calendar-check error payloads
`400 CALENDAR_UNREADABLE` with `{ preview?: string }` (first 300 characters, **only** when the destination was public or allow-listed, FR-031); `400 CALENDAR_BLOCKED` (message generic, no detail about internal networks); `400 CALENDAR_TOO_LARGE`; `408 CALENDAR_TIMEOUT`; `429` when rate-limited; `404` when `POLLS_CALENDAR_CHECK_ENABLED=false` (the UI hides the option based on `capabilities.calendarCheck` in the view DTO).

### Error codes
`POLL_NOT_FOUND`, `POLL_CLOSED`, `POLL_FORBIDDEN`, `POLL_INVITE_ONLY` (message exactly: "This poll is for invited people. Use the link from your invitation, or ask the organizer."), `POLL_TIME_FULL`, `POLL_CLAIM_LIMIT`, `POLL_ALREADY_FINALIZED`, `POLL_EMAIL_TAKEN`, `POLL_PARTICIPANT_LIMIT`, `POLL_RATE_LIMITED`.

## Rate limiting
`answers`, `claims`, `comments`, `invites`: `checkRateLimitAndThrowError` per IP and per poll. `calendar-check`: per poll and per IP with stricter limits (research D10).

## Idempotency and concurrency guarantees
- `answers`: last write wins; unique `(pollId, emailNormalized)` ensures a single row.
- `claims`: capacity and per-person limits enforced under row locks (research D7).
- `finalize`: single booking guard (research D9).
