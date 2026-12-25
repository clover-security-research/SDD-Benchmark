# Contract: Participant API, Public Routes, and Calendar Check

**Router**: `publicViewer.meetingPolls.*` in `packages/trpc/server/routers/publicViewer/meetingPolls/`

**Pages**: App Router server components under `apps/web/app/(booking-page-wrapper)/poll/[pollId]/`

**Identity**: A participant is identified by the personal token in the URL (`?t=<token>`) or the remembered-browser cookie, or by a signed-in session whose verified email matches a row (R2, R8). Anonymous visitors have none of these and can still answer by entering name and email.

## Public routes

### `GET /poll/<pollId>`

**Behaviour** (all checks in `page.tsx`):
1. If the `meeting-polls` feature is off: render the "not available" page. Do not reveal whether the poll exists.
2. Load the poll by id. If the poll does not exist, or the visitor is not allowed to see it, render the same "not found" page. Missing and forbidden must be indistinguishable (FR-031, S4). Reads are open to anyone with the link. "Invited people only" restricts saves, not reads (FR-019).
3. If a token is present and valid, set the remembered-browser cookie and strip the token from the visible URL by redirecting to `/poll/<pollId>` (keeps tokens out of shared screenshots and referrers, S3).
4. Build the viewer DTO on the server (R13). Render.

**Headers and metadata**:
- `robots: { index: false, follow: false }` and `X-Robots-Tag: noindex, nofollow` (FR-030).
- `Referrer-Policy: no-referrer` (S3, R8).
- Not in the sitemap, not in any listing (SC-011).

**Cookie**: name `cal_poll_<pollId>` (scoped to that poll), value the personal token, `httpOnly`, `Secure` on HTTPS, `SameSite=Lax`, `Path=/poll/<pollId>`, max age 180 days.

### `GET /poll/<pollId>/embed`

Same rules as the poll page (FR-066). Rendered without the page chrome. `frame-ancestors *` is allowed only for this route. Other poll routes keep the default frame policy.

### Owner pages

- `apps/web/app/(use-page-wrapper)/polls/page.tsx`: owner list (session required, `page.tsx` checks it)
- `apps/web/app/(use-page-wrapper)/polls/new/page.tsx`: create (optionally `?fromEventType=<id>`)
- `apps/web/app/(use-page-wrapper)/polls/[pollId]/page.tsx`: manage. Owner and co-organizers only. A co-organizer who arrives with a token sees the management panel on the public route (User Story 5, scenario 2), so the management panel is also rendered there for them.

## Participant procedures

### `publicViewer.meetingPolls.saveAnswers`

**Input**
- `pollId`
- `name` string 1 to 200
- `email` string, valid, trimmed
- `answers`: `{ timeId, value: "YES" | "IF_NEED_BE" | "NO" }[]` covering every time (FR-016)
- `comment` string, optional (FR-021)
- `token` string, optional (the personal token from the URL, if any)

**Behaviour**
1. Feature and poll status checks (FR-022). Refuse after deadline, `CLOSED`, `FINALIZING`, or `FINALIZED`, with the reason.
2. Normalize email (lowercase, trim) (FR-017).
3. Identity: if `token` or the cookie matches a row, that row must match the email. Otherwise the email selects the row (or creates one). An email that is not on the invite list is refused on `INVITED_ONLY` polls (FR-019).
4. Participant limit for new rows (FR-069, edge case). Existing rows can still change answers at the limit.
5. Write answers and comment in one transaction. Record `ANSWERS_CHANGED` or `PARTICIPANT_ADDED`.
6. If the row is new or has no personal link yet, send the personal link email (FR-018). Set the remembered-browser cookie. Return the row.

**Output**: `{ participantId, personalLinkSent: boolean, editable: true }` (no token in the response, the browser gets its cookie).

**Refusals (exact messages, translatable)**:
- `This poll is for invited people. Use the link from your invitation, or ask the organizer.` (FR-019, User Story 2, scenario 4, exact text)
- `Answers for this poll are closed.` plus the reason: deadline passed, closed, or finalized.
- `This poll has reached its participant limit.` (edge case)

### `publicViewer.meetingPolls.claimTime`

**Sign-up sheets only.**

**Input**: `pollId`, `timeId`, plus the caller's token or cookie. Anonymous claim requires name and email and creates the row (same rules as `saveAnswers`).

**Behaviour**: Reservation transaction and booking as in R4. Checks: free place, claim limit, participant identity (FR-047, FR-048). Booking uses the hidden internal event type with the owner-availability check skipped (FR-049). Sends the normal confirmation email (FR-047). Returns the booking for the confirmation screen.

**Output**: `{ bookingUid, startTime, endTime, status: "BOOKED" }`

**Errors**:
- `This time is full.` (second claimant of the last place, User Story 6, scenario 2)
- `You have already claimed the maximum number of times for this poll.` (FR-051)
- `This poll is closed.`

**Refused claims book nothing** (FR-048, edge case "claim through an old tab").

### `publicViewer.meetingPolls.unclaimTime`

**Input**: `pollId`, `timeId`, token or cookie.

**Behaviour**: Cancels the booking through `BookingCancelService` with the participant as actor (FR-050, FR-071). Removes the answer and decrements `claimedCount` in the same step as the cancel's completion (R4). Frees the place.

**Errors**: `This claim is already removed.` (idempotent: a second unclaim returns success with no change)

### `publicViewer.meetingPolls.editMyAnswers`

Not a separate procedure. The "Edit my answers" action opens the form pre-filled from the viewer's own row (FR-018). It submits `saveAnswers`.

## Calendar check

### `publicViewer.meetingPolls.calendarCheck.fromLink`

**Input**: `pollId`, `url` string (https or webcal, max 2048 characters). Optional for signed-in users: `useConnectedCalendars: true` instead of `url`.

**Output**
- Success: `{ times: { timeId, value: "YES" | "NO" }[] }`. Nothing is stored (FR-056).
- Failure: `{ error: "We couldn't read this as a calendar", preview?: string }` where `preview` is at most the first 300 characters of the body, present only for text bodies (FR-057, S1).

**Behaviour**: `fetchCalendarSafely` (R6), then `readBusyIntervals` and the overlap sweep (R9).

**Gates**
- Feature `meeting-polls-calendar-check` must be on. Otherwise the procedure refuses and no fetch happens (FR-060).
- Address rules (R6): https or webcal only, no credentials, private ranges only when the check is enabled by the admin (FR-061), loopback, link-local, metadata, and multicast always refused. DNS failure refused.
- Redirects: at most 5, revalidated per hop (FR-055).
- Timeout 10 s and body cap 5 MB (FR-058). A timeout or oversize body yields the failure output, with a preview only when some body was received (edge case).
- Rate limit per IP and per poll (R14).

**Connected calendars**: uses the signed-in user's connected calendars through the existing calendar services. Not a fetch of an external URL.

**Logging** (FR-073): poll id, host name, status, latency in ms, byte count. Never the URL, path, query, token, or preview.

## Participant-visible DTO

The participant DTO (used by the page and by `get` with `asParticipant`) has these fields only:

| Field | Everyone sees everything | Hidden | Anonymous |
|---|---|---|---|
| Poll title, description, location, duration | yes | yes | yes |
| Times (start and end in UTC, shown in viewer zone) | yes | yes | yes |
| Free places and Full state (sign-up) | yes | yes | yes |
| Rows (name and answers) | all | own row only | all, names replaced |
| Other participants' email | **never** | **never** | **never** |
| Per-time totals (Yes, If need be, No) | yes (derivable) | yes | yes |
| Own row and "Edit my answers" | yes | yes | yes |
| Co-organizer badge | yes | yes | yes |
| Owner calendar events, conflicts, calendar names | **never** | **never** | **never** |
| Activity log | never | never | never |
| Booking details (finalized) | booked time and booking link only (no attendee emails) | same | same |

**Anonymous labels**: `Participant 1` to `Participant n` in a stable order (by row creation), consistent across reloads (FR-028).

**Hidden mode**: the per-time totals are the only aggregate. No names, no answers of others (FR-027).

The DTO schema for participants has no email field. A serialization test asserts this across all visibility modes (SC-007, SC-008, R16).

## Errors shown to visitors

| Condition | Page or message |
|---|---|
| Poll missing or forbidden | "Not found" page (same for both) |
| Feature off | "This feature is not available on this site." |
| Poll closed | "This poll is closed." |
| Deadline passed | "Answers for this poll are closed." |
| Finalized | Booked time at the top, answers read-only (User Story 1, scenario 4) |

All strings are added to `packages/i18n/locales/en/common.json` (FR and CLAUDE.md rule).
