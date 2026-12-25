# Contract: Poll HTTP routes (actor-dependent actions)

Next.js route handlers under `apps/web/app/api/polls/`, wrapped with `defaultResponderForAppDir`. All request and response bodies are validated with Zod; response bodies are the DTOs in `data-model.md`. These routes are internal to the web app and embed. They are not a public developer API (spec Assumptions).

## Common behaviour

- **Feature gate**: every route returns `404 { code: "POLLS_DISABLED" }` when `meeting-polls` is off (FR-048).
- **Actor**: resolved per request from the NextAuth session and the participant cookie `poll_p_{publicId}` (`HttpOnly; Secure; SameSite=Lax; Path=/poll/{publicId}` for pages, mirrored with `Path=/api/polls/{publicId}` so API calls receive it; 180 days).
- **Responses**: `Cache-Control: private, no-store`, `Vary: Cookie`.
- **Errors**: `{ code, message }` with translatable `message` keys. Codes: `POLLS_DISABLED`, `POLL_NOT_FOUND`, `FORBIDDEN`, `VALIDATION_ERROR`, `POLL_CLOSED`, `POLL_DEADLINE_PASSED`, `POLL_ALREADY_FINALIZED`, `POLL_FULL`, `INVITED_ONLY`, `EMAIL_TAKEN`, `RATE_LIMITED` (429), `TIME_FULL`, `CLAIM_LIMIT_REACHED`, `TIME_IN_PAST`, `ADDRESS_NOT_PERMITTED`, `CALENDAR_UNREADABLE`, `CALENDAR_TOO_LARGE`, `CALENDAR_TIMEOUT`, `CALENDAR_CHECK_DISABLED`.
- **Unknown poll vs. forbidden**: a wrong `publicId` and a poll the actor can't see both return `404 POLL_NOT_FOUND`.

## Routes

| Method & path | Who | Purpose | Spec |
|---|---|---|---|
| `GET /api/polls/{publicId}` | anyone | Poll view for the actor's role (participant DTO variants or organizer DTO) | FR-018, FR-019, FR-022 |
| `POST /api/polls/{publicId}/answers` | anyone, subject to access mode | Save answers for a group poll: `{ name, email?, answers: [{ timeId, value }], comment? }`. Merges by normalised email, sets the cookie, sends the personal-link email. Returns the participant's own row plus view. | FR-009–FR-013, FR-017 |
| `POST /api/polls/{publicId}/claims` | anyone, subject to access mode | Claim a time: `{ name, email?, timeId }`. Returns `{ claim, booking: { uid, startTime, endTime, location } }` | FR-036–FR-041 |
| `DELETE /api/polls/{publicId}/claims/{timeId}` | the claiming participant, or organizers | Unclaim; cancels the booking via the normal cancellation path | FR-039 |
| `POST /api/polls/{publicId}/calendar-check` | anyone | `{ url }` or `{ useConnectedCalendars: true }` (signed-in only). Returns `{ answers }` pre-fill; stores nothing | FR-024–FR-030 |
| `PATCH /api/polls/{publicId}/participants/{participantId}` | self, or organizers | Edit row. Participants: name, own answers, comment. Organizers: also email, role, any row. One shared validator | FR-014, FR-016, FR-042 |
| `DELETE /api/polls/{publicId}/participants/{participantId}` | organizers | Remove a row | FR-014 |
| `POST /api/polls/{publicId}/invitations` | organizers | `{ raw: string, message?: string }`; parses lines and `name,email` CSV; returns `{ invited: [...], skipped: [{ line, reason }] }` | FR-007 |
| `GET /api/polls/{publicId}/conflicts` | organizers | Owner-calendar conflicts per time (title, start, end, calendar name) | FR-020 |
| `POST /api/polls/{publicId}/finalize` | organizers | Group poll only: `{ timeId? , customTime?: { start, end }, attendees: [{ name, email }], allowPast?: boolean }`. Returns `{ bookingUid }` | FR-031, FR-032 |
| `POST /api/polls/{publicId}/close` | organizers | Close | FR-006 |
| `GET /api/polls/{publicId}/export.csv` | organizers | CSV with cell neutralisation (`text/csv; charset=utf-8`, `Content-Disposition: attachment`) | FR-006, FR-050 |
| `GET /api/polls/{publicId}/activity` | organizers | Activity log | FR-045 |
| `GET /api/cron/polls` | cron key | `?apiKey=` or header, same as `bookingReminder`; deadline close, auto-finalize, reminders, stale sweeps | FR-034 |

Page routes (not API):

| Path | Purpose |
|---|---|
| `/poll/{publicId}` | Poll page (participant or organizer view by actor). Handles `?p={token}`: exchanges for cookie, redirects to the clean URL. Sets `noindex, nofollow` and `Referrer-Policy: no-referrer` |
| `/polls` | Owner's list (signed in) |
| `/polls/new` | Create, with `?eventTypeId=` prefill |
| `/polls/{publicId}/edit` | Owner edits details and times |

## Role matrix

| Action | anonymous | participant (own row) | co-organizer | owner |
|---|---|---|---|---|
| View poll (filtered) | ✔ (access mode) | ✔ | ✔ full | ✔ full |
| Answer / claim | ✔ | ✔ | ✔ | ✔ |
| Edit own row (not role) | n/a | ✔ | ✔ | ✔ |
| Edit any row, role, remove row | ✘ | ✘ | ✔ | ✔ |
| Invite, finalize, close, export, activity, conflicts | ✘ | ✘ | ✔ | ✔ |
| Edit poll details/times, duplicate | ✘ | ✘ | ✘ | ✔ |
| Delete poll | ✘ | ✘ | ✘ | ✔ |

Rights for a co-organizer come only from a valid token for a row currently holding `CO_ORGANIZER`, or a signed-in session whose verified email matches such a row. Typing a co-organizer's email into the answer form grants participant rights only (FR-016).

## Rate limits (research R14)

| Action | Key | Initial limit |
|---|---|---|
| Answers, comment | `poll-answer:{publicId}:{visitor}` | 20 / min |
| Claim | `poll-claim:{publicId}:{visitor}` | 30 / min per visitor, 3000 / min per poll |
| Calendar check | `poll-calcheck:{visitor}` and `poll-calcheck:poll:{publicId}` | 5 / min and 300 / min |

`visitor` = participant row id if a cookie is held, otherwise client IP.

## Calendar-check specifics

- Accepts `https://`, `http://` and `webcal://` (rewritten to `https://`).
- Per-hop validation of scheme, host and resolved IP at connection time; allowlist from `PollInstanceSettings.allowedInternalHosts`; metadata addresses never allowed.
- ≤ 5 redirects, ≤ 10 s total, ≤ 5 MB, aborted while streaming.
- Refused addresses return only `ADDRESS_NOT_PERMITTED` with a fixed message, never a body excerpt.
- A permitted fetch whose body doesn't parse returns `CALENDAR_UNREADABLE` plus `preview` (first 300 characters, plain text).
- Success returns `{ answers: { [timeId]: "YES" | "NO" } }`. The URL is not stored, and logs carry only host, status, latency and size.

## Page-level security headers

`/poll/*` responses: `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer`, `Cache-Control: private, no-store`. Embed rendering follows the existing embed CSP handling in `apps/web/proxy.ts`.
