# Contract: `polls` tRPC router

Router: `packages/trpc/server/routers/viewer/polls/_router.ts`, served at `/api/trpc/polls/*`
(`apps/web/pages/api/trpc/polls/[trpc].ts`, registered in `packages/trpc/react/shared.ts` `ENDPOINTS`).
Handlers are thin: they call services from `packages/features/polls` (see [plan.md](../plan.md)).
Not part of API v1/v2 (out of scope for v1).

## Rules that apply to every procedure

1. **Feature switch**: when the `meeting-polls` flag is off, every procedure answers `NOT_FOUND`.
2. **Viewer**: the acting viewer is resolved on the server for each request from the NextAuth session and the
   poll cookie (`owner | coOrganizer | participant | visitor`). **No input field names the actor, a role, or
   the actor's row.** Unknown input keys are rejected (strict schemas).
3. **Origin check** on all mutations (research R4-4).
4. **Poll addressing**: by `publicId` only. An unknown, deleted or feature-hidden poll is `NOT_FOUND` with one
   message ("this poll no longer exists").
5. **Open rule**: procedures marked ⏱ are refused with `POLL_NOT_ACCEPTING` unless the poll is Open and its
   deadline has not passed, evaluated inside the write transaction.
6. **Secrets** (personal-link secret, confirmation secret, calendar URL) are only ever inputs of mutations and
   are never returned, stored in plain form, or logged.
7. Responses carry `Cache-Control: private, no-store`.
8. Error codes are raised as `ErrorWithCode` in services and converted by the existing
   `errorConversionMiddleware`.

Viewer column: **O** = signed-in owner, **C** = co-organizer (inbox-proven session or matching verified
account; never from an embed session), **P** = recognised participant, **V** = unrecognised visitor.

## Owner (signed-in) procedures — `authedProcedure`

| Procedure | Kind | Input | Output | Notes |
|-----------|------|-------|--------|-------|
| `list` | query | `{ status?, cursor?, limit≤50 }` | `PollListItemDto[]` + cursor | only the caller's own polls; includes link to resulting booking (US3-4) |
| `prefillFromEventType` | query | `{ eventTypeId }` | title, description, duration, location, bookingFields, `hasPrice` | caller must own the event type (FR-002) |
| `create` | mutation | details, `times[]`, settings (FR-003), `sourceEventTypeId?` | `{ publicId }` | enforces open-poll limit, time rules (FR-004); creates backing event type |
| `duplicate` | mutation | `{ publicId }` | `{ publicId }` | **O or C** (see below); copies details, settings, times only (FR-006) |
| `delete` | mutation | `{ publicId }` | `{}` | **owner only** (FR-021); rows, answers and claims are removed with the poll; bookings already created remain as normal bookings (edge case "Poll deleted") |
| `ownerAvailability` | query | `{ from, to }` | availability ranges for the editor week view | owner only |
| `ownerConflicts` | query | `{ publicId }` | per time: `{ title, start, end, calendarName }[]` | **owner only** (FR-025) |

`duplicate` creates a poll owned by the original owner; for a co-organizer it is refused if the owner is at
the open-poll limit.

## Viewing

| Procedure | Kind | Viewer | Input | Output |
|-----------|------|--------|-------|--------|
| `get` | query | O C P V | `{ publicId, embed?: boolean }` | `PollParticipantViewDto` — see [viewer-projections.md](./viewer-projections.md). Used by organizers for "View as participant" too. |
| `getManagement` | query | O C | `{ publicId }` | `PollOrganizerViewDto` |
| `ownerBusy` | query | O C | `{ publicId }` | `{ pollTimeId, busy: boolean }[]` — no titles, no calendars |
| `export` | mutation | O C | `{ publicId }` | CSV text (FR-009), formula-neutralised |

`embed: true` can only reduce what is returned and marks any session created in this context as an embed
session; it never grants anything.

## Recognition

| Procedure | Kind | Viewer | Input | Output / effect |
|-----------|------|--------|-------|-----------------|
| `redeemLink` | mutation | any | `{ publicId, secret }` | sets the poll cookie (proof `EMAIL_LINK`); `{ recognised: boolean }`. Wrong poll, reset or unknown secret → `recognised: false`, same timing, counted against the redeem limit (edge case "link for a different poll") |
| `previewPending` | mutation | any | `{ publicId, confirmSecret }` | the held name/answers/comment for display, or `EXPIRED` |
| `confirmPending` | mutation | any | `{ publicId, confirmSecret }` | applies held answers to the row, sets the cookie (`EMAIL_LINK`), deletes `CREATED_ROW` sessions of that row ⏱ |
| `forget` | mutation | P C | `{ publicId }` | deletes the current session and clears the cookie |

## Participant actions

| Procedure | Kind | Viewer | Input | Result |
|-----------|------|--------|-------|--------|
| `saveAnswers` ⏱ | mutation | V | `{ publicId, name, email, answers{pollTimeId→value}, comment?, usedCalendarCheck? }` | see outcomes below |
| `saveAnswers` ⏱ | mutation | P C (own row) | `{ publicId, name, answers, comment?, usedCalendarCheck? }` | `SAVED`; `email` in the input is ignored for recognised viewers and can never change the row's email |
| `claim` ⏱ | mutation | P C | `{ publicId, pollTimeId, responses? }` | `{ status: "RESERVED", claimId }` or `TIME_FULL` / `CLAIM_LIMIT_REACHED` (FR-036–038). Booking follows (research R7) |
| `claimStatus` | query | P C | `{ publicId, claimId }` | `RESERVED` \| `CONFIRMED { bookingUid }` \| `FAILED_RELEASED` |
| `release` | mutation | P C | `{ publicId, claimId }` | own claim only; cancels the booking through the normal path (FR-039). Allowed after the deadline/close for existing claims |
| `join` (sheet) ⏱ | mutation | V | `{ publicId, name, email }` | same outcomes as `saveAnswers` for a visitor, without answers |
| `calendarCheck` ⏱ | mutation | P V | `{ publicId, url }` or `{ publicId, useConnectedCalendars: true }` | see [calendar-check.md](./calendar-check.md) |

Outcomes of a **visitor** save / join (FR-013, FR-015–017):

| Situation | Result | Side effects |
|-----------|--------|--------------|
| Email not on the poll, access = anyone | `CREATED` | row created (lower-cased email), cookie set (`CREATED_ROW`), personal link emailed |
| Email not on the poll, access = invited only | `NOT_INVITED` (message from US5-3) | none |
| Email already has a row | `CONFIRMATION_SENT` | answers held 24 h, confirmation emailed; **row untouched, no cookie, nothing about the row returned** |
| Signed-in user with verified email (email taken from the account, not the input) | `SAVED` | row created or updated directly, linked to the account (FR-016) |
| Participant limit reached | `PARTICIPANT_LIMIT` (names the limit) | none |
| Email limit for that address reached | `CONFIRMATION_SENT` / `CREATED` as above, mail suppressed and logged | — responses do not reveal the suppression |

## Organizer actions (viewer O or C; each writes a `PollActivity` entry with the real actor)

| Procedure | Input | Notes |
|-----------|-------|-------|
| `update` | `{ publicId, details?, settings?, times? }` | `type` immutable; time rules FR-004; times with claims cannot be removed/moved; reopening allowed from Closed |
| `close` | `{ publicId }` | → `CLOSED` |
| `invite` ⏱ | `{ publicId, lines: string (≤ 20 kB), message? (≤ 1000) }` | returns `{ invited[], alreadyPresent[], invalid[], overLimit[] }`; one email per new row (FR-029) |
| `upsertRow` | `{ publicId, participantId?, name, email, answers? }` | add/edit on someone's behalf (FR-020). Email collision with another row → `EMAIL_IN_USE`, never a merge. Email change = link reset to the new address |
| `removeRow` | `{ publicId, participantId }` | ends recognition; sheet: releases claims, cancels bookings |
| `setRole` | `{ publicId, participantId, role }` | to `CO_ORGANIZER`: new link secret, non-proven sessions dropped, email sent (FR-023, research R4-2). To `PARTICIPANT`: effective on that person's next request |
| `resetLink` | `{ publicId, participantId }` | FR-018 |
| `removeComment` | `{ publicId, participantId }` | |
| `claimFor` / `releaseFor` | `{ publicId, participantId, pollTimeId }` / `{ publicId, claimId }` | FR-020; same guarantees as `claim` |
| `finalize` | `{ publicId, pollTimeId } \| { publicId, start }`, `attendeeParticipantIds[]`, `extraAttendees[{name,email}]` | group polls, status Open (deadline may have passed). Start must be in the future; ≥ 1 and ≤ 50 attendees besides the owner; exactly one booking under concurrency → loser gets `ALREADY_FINALIZED` (FR-032–034) |

A co-organizer can never call `delete`, `ownerConflicts`, `ownerAvailability`, `list`, or anything outside
this poll (FR-021).

## Admin — `authedAdminProcedure` (under the existing `viewer.admin` router)

| Procedure | Input | Output |
|-----------|-------|--------|
| `admin.polls.getSettings` | — | `PollInstanceSettingsDto` + flag state |
| `admin.polls.updateSettings` | `{ enabled?, maxOpenPollsPerUser? (1–1000), maxParticipantsPerPoll? (2–5000), calendarCheckEnabled?, allowedCalendarHosts? (≤ 50 entries, validated host[:port]) }` | updated settings |
| `admin.polls.stats` | `{ from, to }` | metrics of FR-054 |

## Error codes (stable strings for the UI)

`POLL_NOT_FOUND`, `POLL_NOT_ACCEPTING`, `NOT_INVITED`, `FORBIDDEN`, `EMAIL_IN_USE`, `PARTICIPANT_LIMIT`,
`OPEN_POLL_LIMIT`, `TIME_FULL`, `CLAIM_LIMIT_REACHED`, `TIME_HAS_CLAIMS`, `ALREADY_FINALIZED`,
`TIME_IN_PAST`, `NO_ATTENDEES`, `RATE_LIMITED`, `CALENDAR_CHECK_DISABLED`, `PENDING_EXPIRED`.
`FORBIDDEN` never distinguishes "row does not exist" from "not yours".
