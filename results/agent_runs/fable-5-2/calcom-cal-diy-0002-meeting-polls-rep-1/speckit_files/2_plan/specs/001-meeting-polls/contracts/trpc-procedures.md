# Contract: tRPC procedures

Three routers. For each procedure: who may call it, its input, its result, and the refusals it must
produce. Inputs are Zod objects that **reject unknown keys**. Payload shapes are in
[view-payloads.md](./view-payloads.md).

Conventions
- `pollUid` is the poll's public identifier. No procedure accepts a numeric poll id.
- "Actor" is resolved on the server per request (owner session → remembered-browser cookie → signed-in
  verified email match → anonymous). Nothing in an input says who the caller is or what role they have.
- A poll the caller may not manage is reported as `NOT_FOUND`, the same as a poll that does not exist.
- When the `meeting-polls` flag is off every procedure below answers `NOT_FOUND` ("polls unavailable").
- Errors: services throw `ErrorWithCode`; routers may throw `TRPCError`. Refusal codes used below:
  `NOT_FOUND`, `FORBIDDEN`, `BAD_REQUEST`, `CONFLICT`, `TOO_MANY_REQUESTS`.
- Every public mutation and the public queries are rate-limited (research R8).

## 1. `viewer.polls` — signed-in owner (`authedProcedure`)

Every query and mutation is scoped by `ownerId = ctx.user.id` in the repository call.

| Procedure | Input | Result | Refusals |
|-----------|-------|--------|----------|
| `list` (query) | `{ status?, cursor?, limit? }` | `PollListItem[]` (own polls only; includes `bookingUid` when finalized) | — |
| `getPrefillFromEventType` (query) | `{ eventTypeId }` | title, description (plain text), duration, location, booking questions, `hasPrice` | `NOT_FOUND` if the event type is not the caller's |
| `getOwnerAvailability` (query) | `{ dateFrom, dateTo }` | the caller's own availability for the time picker | — |
| `create` (mutation) | poll details, settings, `times[1..10]`, `sourceEventTypeId?` | `{ uid, url }` | `CONFLICT` open-poll limit (message names the limit); `BAD_REQUEST` invalid combination (e.g. auto-finalize on a sign-up sheet, show-on-booking-page without source or with invited-only) |
| `duplicate` (mutation) | `{ pollUid, copyInviteList?: boolean = false }` | `{ uid, url }` | as `create`; copies no answers, comments, roles; sends no email |
| `delete` (mutation) | `{ pollUid }` | `{ ok }` | owner only — there is no other delete procedure |
| `getTimeConflicts` (query) | `{ pollUid }` | per time: conflicting event title, start/end, calendar name (live) | owner only |
| `checkMyConnectedCalendars` (mutation) | `{ pollUid }` | `{ times: { timeKey, busy }[] }` | uses `ctx.user.id` only; refused when the calendar-check flag is off or the poll is not accepting answers |

## 2. `publicViewer.polls` — anyone holding a poll link (`publicProcedure`)

### 2.1 Viewing and answering

| Procedure | Input | Result | Rules |
|-----------|-------|--------|-------|
| `getParticipantView` (query) | `{ pollUid }` | `PollParticipantView` | Built only by the participant projection for the resolved actor. `no-store`. |
| `saveMyAnswers` (mutation) | `{ pollUid, name, email?, answers: { timeKey, value }[], comment?, bookingResponses? }` | one of `{ outcome: "saved" }`, `{ outcome: "confirmation_sent" }`, `{ outcome: "invited_only" }` | See below. |
| `getPendingSubmission` (query) | `{ pollUid, token }` | the held name/answers/comment for display | Unknown or expired token → `NOT_FOUND`. Does not change anything. |
| `confirmPendingSubmission` (mutation) | `{ pollUid, token }` | `{ outcome: "saved" }` + sets the remembered-browser cookie | Applies the held answers to the existing row, deletes the pending submission. Refused when the poll no longer accepts answers. |
| `checkCalendarLink` (mutation) | `{ pollUid, url }` | see [calendar-check.md](./calendar-check.md) | Saves nothing. |

`saveMyAnswers` behaviour

- Recognised participant: updates **their own** row's name, answers and comment. `email` in the input
  is ignored. There is no field for role or for another participant.
- Unrecognised visitor, `ANYONE_WITH_LINK`, email not on the poll: creates one row, sets the cookie,
  emails the personal link → `saved`.
- Unrecognised visitor, email already on the poll (any letter case): the row is untouched, the
  submission is held, a confirmation email goes to that address → `confirmation_sent`. The response
  contains nothing from the existing row.
- Unrecognised visitor, `INVITED_ONLY`: nothing is saved → `invited_only`, identical in shape and
  timing class whether or not the address is on the invite list; if it is, its invitation is re-sent
  (subject to the per-address email limit).
- Signed-in user with a verified account email: `email` is taken from the session; an existing row with
  that email is used directly, no confirmation email.
- Refusals: `BAD_REQUEST` when the poll is closed, finalized, past its deadline or before it opens
  (message explains the poll no longer / does not yet accept answers); `CONFLICT` when the poll is full
  (new rows only); `BAD_REQUEST` for a `timeKey` that is not one of this poll's times.

### 2.2 Sign-up sheets

| Procedure | Input | Result | Rules |
|-----------|-------|--------|-------|
| `claimTime` (mutation) | `{ pollUid, timeKey, bookingResponses? }` | `{ outcome: "reserved", claim }` or `{ outcome: "full" \| "limit_reached", freeTimes }` | Requires a recognised participant (`FORBIDDEN` otherwise). Capacity decided in one transaction. A refusal creates no booking, calendar event or email. |
| `getMyClaim` (query) | `{ pollUid, claimUid }` | `{ status, booking?: { uid, startTime, endTime } }` | Only the claim's own participant or an organizer. |
| `unclaim` (mutation) | `{ pollUid, claimUid }` | `{ ok }` | Own claims only; organizers use `manage.unclaim`. Cancels the booking through the normal cancellation path. |

### 2.3 Management — `publicViewer.polls.manage.*`

Callable by the owner (signed in) or a co-organizer (recognised in a **full**-scope session). Every
procedure starts with actor resolution and a permission check against the participant's current role;
an ordinary participant, an anonymous visitor, or any embed-scope session receives `FORBIDDEN`. Child
records are always addressed as `participantKey` / `timeKey` / `claimUid` and looked up **within the
poll**.

| Procedure | Input | Result / notes |
|-----------|-------|----------------|
| `getManagementView` (query) | `{ pollUid }` | `PollManagementView` |
| `updatePoll` (mutation) | details, settings, times | Times with active claims cannot be removed or moved (`CONFLICT`). Removing a time discards its answers. Type cannot change. |
| `setStatus` (mutation) | `{ pollUid, status: "OPEN" \| "CLOSED" }` | Reopen refused when finalized, or when it would exceed the owner's open-poll limit. |
| `upsertRow` (mutation) | `{ pollUid, participantKey?, name, email, answers, comment? }` | Add a row on someone's behalf or edit any row, including email (uniqueness enforced). Does not accept `role`. |
| `removeParticipant` (mutation) | `{ pollUid, participantKey }` | Deletes row, sessions, pending; on sign-up sheets cancels their claims' bookings. |
| `setRole` (mutation) | `{ pollUid, participantKey, role }` | The only way a role changes. Promotion emails the person, naming the appointer and the poll. |
| `resetLink` (mutation) | `{ pollUid, participantKey }` | Old link and all remembered browsers stop working; new link emailed. The new link is not returned. |
| `invite` (mutation) | `{ pollUid, lines: string, message? }` | `{ invited: n, alreadyOnPoll: n, invalidLines: string[] }`. `CONFLICT` if it would exceed the participant limit (message names the limit). |
| `exportCsv` (query) | `{ pollUid }` | CSV text: name, email, answers per time, comment; formula-safe. |
| `finalize` (mutation) | `{ pollUid, time: { timeKey } \| { start, end }, attendees: { participantKeys: string[], extra: { name, email }[] } }` | `{ bookingUid }`. `CONFLICT` "already finalized" for every caller but the first. `BAD_REQUEST` for a past time or end ≤ start. Group polls only. |
| `unclaim` (mutation) | `{ pollUid, claimUid }` | Organizer unclaims any claim. |

No `manage.delete` exists.

## 3. `viewer.admin.polls` — instance admin (`authedAdminProcedure`)

| Procedure | Input | Result |
|-----------|-------|--------|
| `getSettings` (query) | — | `{ enabled, calendarCheckEnabled, maxOpenPollsPerUser, maxParticipantsPerPoll, calendarCheckAllowedHosts }` |
| `updateSettings` (mutation) | same fields (all optional) | updated settings. Hosts validated: `host[:port]`, lower-cased, no scheme, path, wildcard or metadata host. Limits ≥ 1. |

## 4. Existing procedures and endpoints whose behaviour changes

| Surface | Change |
|---------|--------|
| Booking creation (`/api/book/event`, API v1/v2 booking creation, any caller of `RegularBookingService`) | A new booking on a poll-backing event type is refused (`event_type_not_found`) unless created by the poll booking service. `metadata.pollUid` / `metadata.pollBookingKind` supplied by a client are dropped. No change for other event types. |
| Public event lookup (`[user]/[type]` page, `publicViewer.event`) | A poll-backing event type is not found unless a valid reschedule of one of its bookings is in progress. |
| Event type listings for the owner (web and API) | Poll-backing event types are excluded. |
| Public profile event list | Each event type may carry `pollUid` of its newest eligible poll (opt-in, research R16). No other poll data. |
| Booking webhooks payloads | `metadata.pollUid`, `metadata.pollBookingKind` present on poll bookings. No new trigger types. |
| Booking history | entries for poll bookings show the acting person and, where applicable, "on behalf of" the owner. |

These are additive or tightening changes; no existing public API field is removed or renamed
(`agents/rules/api-no-breaking-changes.md`).
