# Contract: `viewer.polls` tRPC router

**Endpoint**: `/api/trpc/polls/*` (registered in
`packages/trpc/server/routers/viewer/_router.tsx`,
`apps/web/pages/api/trpc/polls/[trpc].ts` and `ENDPOINTS` in
`packages/trpc/react/shared.ts`).

This is the only programmatic interface of the feature. There are no API v1 or v2
endpoints and no new webhook events.

## Rules that apply to every procedure

1. **Feature switch**: if the global flag `polls` is off, every procedure fails with
   `NOT_FOUND` and returns no poll data.
2. **Identity**: procedures that address a poll take `publicId` and call
   `resolvePollViewer` (see [links-sessions-and-routes.md](./links-sessions-and-routes.md)).
   The viewer is one of `OWNER`, `CO_ORGANIZER`, `PARTICIPANT`, `ANONYMOUS`, plus an
   `embed` scope flag. No procedure accepts a role, a participant id for "myself", or
   an owner id from the client.
3. **Object ownership**: every `participantId`, `timeOptionId`, `claimId` or
   `bookingId` in an input is loaded with the poll id in the `where` clause. An id
   from another poll fails with `NOT_FOUND`.
4. **Mutations** require an `Origin` header equal to the instance origin and, when
   present, `Sec-Fetch-Site: same-origin`; otherwise `FORBIDDEN`.
5. **Management procedures** additionally refuse embed-scoped viewers and requests
   whose `Referer` path ends in `/embed`.
6. **Unknown poll, and a poll the viewer may not see at all, look the same**:
   `NOT_FOUND`.
7. **Inputs** are strict Zod objects: unknown keys are rejected, so a request that
   carries a field the caller may not set fails as a whole and nothing is applied
   (US6 scenario 5).
8. **Outputs** are declared Zod schemas; responses carry
   `Cache-Control: private, no-store`.
9. **Errors**: services throw `ErrorWithCode`; the router's
   `errorConversionMiddleware` converts them. Messages never contain email addresses
   of other people, links or URLs supplied by users.
10. **Limits** on text and counts are those in research R18.

## Who may call what

`O` owner, `C` co-organizer, `P` recognised participant, `A` anonymous visitor,
`Adm` instance admin. "open" means status is Open and the deadline has not passed.

### Owner procedures (`authedProcedure`, Cal.diy session)

| Procedure | Kind | Who | Input | Result and rules |
|---|---|---|---|---|
| `list` | query | O | cursor, status filter | The caller's own polls only (filter on session user id). |
| `prefillFromEventType` | query | O | `eventTypeId` | Title, plain-text description, duration, location, booking fields, `hasPrice`. `NOT_FOUND` unless the event type belongs to the caller. |
| `create` | mutation | O | details, settings, times, optional `eventTypeId` | Creates an Open poll and returns `id` and `publicId`. Enforces event type ownership and the open-polls limit. |
| `duplicate` | mutation | O | `id` | Copies settings and times only. Owner check on `userId`. |
| `delete` | mutation | O | `id` | Owner check on `userId`. Bookings are kept. |
| `setShowOnBookingPage` | mutation | O | `id`, `enabled` | Refused unless the poll is eligible (data-model rules). |

### Procedures for anyone who can open the poll (`publicProcedure`)

| Procedure | Kind | Who | Input | Result and rules |
|---|---|---|---|---|
| `get` | query | O C P A | `publicId` | The viewer's payload, see [poll-view-payload.md](./poll-view-payload.md). |
| `saveAnswers` | mutation | P; A on `LINK` polls | `publicId`, `name`, `comment?`, `answers[]`, `timeZone?`, and `email` only when the viewer is anonymous | Poll must be open. Recognised participant: updates own row; `email` in the input is rejected. Anonymous with a new email: creates the row, sets the cookie, emails the personal link, returns `SAVED`. Anonymous with an existing email: writes nothing, emails the link (throttled), returns `LINK_SENT`. Signed-in verified user: account email is used. Never available to anonymous viewers on `INVITED` polls. |
| `requestLink` | mutation | A | `publicId`, `email` | Always returns the same fixed response. Sends the row's link if a row exists (throttled per row). Never creates a row. |
| `redeemLink` | mutation | A P | `publicId`, `key` | Verifies the signature against the current `linkVersion`, applies the first-confirmation rule, sets the cookie, returns nothing sensitive. Wrong or outdated key: `NOT_FOUND`. Rate-limited. |
| `forget` | mutation | P C | `publicId` | Clears this browser's cookie for the poll. |
| `claim` | mutation | P; A on `LINK` polls (creates the row as `saveAnswers` does, same duplicate-email rule) | `publicId`, `timeOptionId`, `responses` (booking questions) | Sign-up sheets only, poll open. Returns the booking uid and times, or `FULL` / `LIMIT_REACHED`. Transaction in research R3. |
| `unclaim` | mutation | P (own claims only) | `publicId`, `claimId` | Allowed after the deadline. Cancels the booking through `handleCancelBooking`. |
| `checkCalendar` | mutation | whoever may answer | `publicId`, and either `url` or `useConnected: true` (session required) | See [calendar-check.md](./calendar-check.md). |

### Management procedures (owner or co-organizer; never in an embed)

| Procedure | Kind | Who | Notes |
|---|---|---|---|
| `manage.update` | mutation | O C | Title, description, duration, location, visibility, access, deadline, auto-finalize, sign-up limits. Re-schedules deadline tasks. Resets `showOnBookingPage` if the poll stops being eligible. |
| `manage.setTimes` | mutation | O C | Add or remove proposed times. Removing discards answers; refused for a time with active claims. |
| `manage.invite` | mutation | O C | Pasted text and optional message. Returns counts and the invalid lines. Creates rows without answers, skips existing addresses, enforces the participants limit, sends invitations. |
| `manage.updateParticipant` | mutation | O C | Name, comment, answers of any row. Works after the deadline. |
| `manage.changeEmail` | mutation | O C | New address must not be on the poll. Invalidates the old link and remembered browsers; sends a new link. |
| `manage.setRole` | mutation | O C | Promote: new link emailed, previous link and browsers invalidated. Demote: immediate. A co-organizer may demote themself. |
| `manage.resetLink` | mutation | O C | Invalidates the link and remembered browsers; emails a new link. |
| `manage.removeParticipant` | mutation | O C | On sign-up sheets cancels the row's bookings first. |
| `manage.releaseClaim` | mutation | O C | Cancels the booking of any claim on this poll. |
| `manage.finalize` | mutation | O C | Group polls only. Input: `timeOptionId` **or** custom `start`/`end` (future, end after start), `participantIds[]` (each must belong to the poll), `extraAttendees[]` (name, email). Total attendees ≤ participants limit. Returns the booking uid, or `ALREADY_FINALIZED`. |
| `manage.close` | mutation | O C | Open → Closed. |
| `manage.activity` | query | O C | Poll activity, newest first, paginated. |
| `manage.ownerConflicts` | query | O C | Owner: events overlapping each proposed time (title, start, end, calendar name). Co-organizer: a boolean per time. Two distinct output schemas. Rate-limited. |
| `manage.export` | mutation | O C | CSV text, spreadsheet-safe. |

### Instance admin (`authedAdminProcedure`)

| Procedure | Kind | Notes |
|---|---|---|
| `admin.getSettings` | query | Flag state and `PollSettings`. |
| `admin.updateSettings` | mutation | Validates limits (positive integers with sane maxima) and host entries (`host` or `host:port`, no scheme, path or wildcard). |
| `admin.stats` | query | Aggregates for SC-011. No participant data. |

## Outcomes that are not errors

Procedures return a discriminated `outcome` for expected cases so the page can explain
them: `SAVED`, `LINK_SENT`, `CLOSED_FOR_ANSWERS`, `FULL`, `LIMIT_REACHED`,
`ALREADY_FINALIZED`, `PARTICIPANT_LIMIT`, `OPEN_POLL_LIMIT`, `RATE_LIMITED`.

## Side effects on existing interfaces

- `BOOKING_CREATED` and `BOOKING_CANCELLED` webhook payloads for poll bookings carry
  `metadata.pollId` and `metadata.pollSource`. `metadata` is a new optional field on
  the cancelled payload; nothing is renamed or removed.
- The bookings list response gains an optional poll reference for bookings whose
  metadata has `pollId`.
