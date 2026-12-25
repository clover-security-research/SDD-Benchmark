# Data Model: Meeting Polls

**Plan**: [plan.md](./plan.md) | **Decisions**: [research.md](./research.md)

All tables are new except `Booking`. Ids are internal and never leave the server for participants. Times are UTC. Email addresses are stored trimmed and in lower case.

## Enums

| Enum | Values |
|------|--------|
| `PollType` | `GROUP`, `SIGN_UP` |
| `PollVisibility` | `EVERYONE`, `HIDDEN`, `ANONYMOUS` |
| `PollAccess` | `ANYONE`, `INVITED` |
| `PollStatus` | `OPEN`, `CLOSED`, `FINALIZED` |
| `PollCloseReason` | `MANUAL`, `NO_YES_ANSWERS`, `AUTO_FINALIZE_FAILED` |
| `PollRole` | `PARTICIPANT`, `CO_ORGANIZER` |
| `PollInvitationState` | `NONE`, `PENDING`, `SENT`, `FAILED` |
| `PollAnswerValue` | `YES`, `IF_NEED_BE`, `NO` |
| `PollConfirmationPurpose` | `SAVE_ANSWERS`, `RECOGNISE`, `CHANGE_EMAIL` |
| `PollFollowUpStatus` | `PENDING`, `PROCESSING`, `DONE`, `FAILED` |
| `PollActivityType` | `ROW_CREATED`, `ROW_CHANGED`, `ROW_REMOVED`, `ANSWERS_CHANGED`, `COMMENT_ADDED`, `CO_ORGANIZER_ADDED`, `CO_ORGANIZER_REMOVED`, `EMAIL_CHANGED`, `SETTINGS_CHANGED`, `CLAIMED`, `UNCLAIMED`, `FINALIZED` |
| `PollActorType` | `OWNER`, `CO_ORGANIZER`, `PARTICIPANT`, `SYSTEM` |

## Poll

| Field | Type | Rules |
|-------|------|-------|
| `id` / `uid` | Int / String unique | `uid` is public and random (at least 128 bits) |
| `ownerId` | Int → User, cascade | Never changes. Polls of a locked owner are treated as not found |
| `eventTypeId` | Int? → EventType, set null | Source, for webhooks and the booking page |
| `linkBookings` | Boolean | `false` if the source has seats or recurrence (R14) |
| `requireVerification` | Boolean | Copied from the source event type (R14) |
| `title` / `description` | String (1–255) / String? (≤ 5,000) | Plain text |
| `duration` | Int | 5–1,440 minutes |
| `location` | Json? | One `LocationObject`, validated on write; private parts go only to organizers |
| `bookingFields` | Json? | Snapshot of the booking questions |
| `type` | PollType | Fixed once an answer or claim exists |
| `visibility`, `access` | enums | Default `EVERYONE`, `ANYONE` |
| `opensAt`, `deadline` | DateTime? | `opensAt < deadline` when both are set |
| `deadlineSetAt`, `reminderSentFor` | DateTime? | Decide whether a reminder is due for the **current** deadline |
| `autoFinalize` | Boolean | Group polls only |
| `autoFinalizeAttempts`, `autoFinalizeNextAt` | Int, DateTime? | Retries; at most 5. Reset when the deadline changes |
| `placesPerTime` / `timesPerParticipant` | Int | 1–50 / 1–10; default 1 |
| `showOnBookingPage` | Boolean | Needs `eventTypeId` and `access = ANYONE`; reset when access becomes `INVITED` |
| `status`, `closeReason` | enums | See [States](#states) |
| `finalBookingId` | Int? unique → Booking, set null | Set in the same transaction as `FINALIZED` |
| `finalStart`, `finalEnd`, `finalizedAt` | DateTime? | Kept if the booking row is ever deleted |
| `createdAt`, `updatedAt` | DateTime | |

Indexes: `(ownerId, status)`, `(eventTypeId, showOnBookingPage, status, createdAt)`, `(status, autoFinalize, deadline)`, `(status, deadline)`.

## PollTime

`id`, `uid` unique, `pollId` → Poll (cascade), `startTime`, `endTime`.

- Unique `(pollId, startTime, endTime)`, and `endTime > startTime`.
- 2–50 per group poll and 1–100 per sheet.
- A time with active claims cannot be changed or removed. Removing a time with answers deletes them after a warning.

## PollParticipant

| Field | Type | Rules |
|-------|------|-------|
| `id` / `uid` | Int / String unique | `uid` goes to organizers, and to participants only when visibility is `EVERYONE` |
| `pollId` | → Poll, cascade | |
| `name` / `email` | String (1–100) / String | **Unique `(pollId, email)`** |
| `userId` | Int? → User, set null | Set only from the signed-in session |
| `role` | PollRole | Changed only by organizers |
| `emailConfirmedAt` | DateTime? | Cleared when the address changes |
| `anonymousNumber` | Int | Unique `(pollId, anonymousNumber)`; random (R7) |
| `comment` | String? | ≤ 1,000 characters, plain text |
| `timeZone`, `locale` | String? | For emails and bookings |
| `respondedAt` | DateTime? | Null while only invited |
| `usedCalendarCheck` | Boolean | For aggregates only |
| `invitationState`, `invitationMessage`, `invitedAt` | enum, String?, DateTime? | Message ≤ 1,000 characters, removed after sending |
| `finalizedNoticeState` | PollInvitationState | Default `NONE` |
| `personalLinkState` | PollInvitationState | Default `NONE`; `PENDING` when a claim created the row, until the tick has sent the link (R4) |
| `sendLeaseUntil`, `sendAttempts` | DateTime?, Int | Shared by these emails |
| `version` | Int | Raised on every change; stale saves are refused |

The owner has no participant row. If the owner answers, the row is an ordinary one and ownership still comes from `Poll.ownerId`.

## PollAnswer

`id`, `participantId` → PollParticipant (cascade), `timeId` → PollTime (cascade), `value`. Unique `(participantId, timeId)`, index `(timeId, value)`. Group polls only. The service checks that both belong to the same poll.

## PollClaim

| Field | Type | Rules |
|-------|------|-------|
| `id` | String uuid | Created before the booking; part of its idempotency key |
| `participantId`, `timeId` | → cascade | Unique `(participantId, timeId)` |
| `bookingId` | Int unique → Booking, cascade | **Required**, so no claim exists without a booking |
| `createdAt` | DateTime | |
| `followUpStatus`, `followUpLeaseUntil`, `followUpAttempts` | | At most 5 attempts |
| `calendarDoneAt`, `emailsDoneAt`, `webhooksDoneAt` | DateTime? | Finished stages are not repeated |

**Active** means `booking.status = ACCEPTED`. Only active claims count towards limits. An inactive row is replaced when the person claims that time again, and removed by the tick, which also records `UNCLAIMED`.

## PollRecognition

`id`, `participantId` → cascade, `browserHash`, `confirmed`, `createdAt`, `expiresAt` (≤ 180 days). Unique `(participantId, browserHash)`, index `browserHash`. Within a poll, a browser has one recognition; a new one replaces it.

## PollPersonalLink

`id`, `participantId` → cascade, `tokenHash` unique, `createdAt`, `revokedAt`. The token is never stored. Several links can be valid at once (R6).

## PollEmailConfirmation

| Field | Rules |
|-------|-------|
| `id` uuid, `pollId` → cascade, `browserHash`, `email` | A new request replaces the open one for the same poll, browser and purpose |
| `purpose`, `participantId?` | `participantId` only for `CHANGE_EMAIL` |
| `codeHash?` | Null = decoy that never succeeds |
| `heldPayload` Json? | Name, answers, comment, time zone and whether the calendar check was used, only. Role is never read from it |
| `attempts`, `expiresAt`, `consumedAt?` | 5 attempts, 15 minutes, one use |

Rows are deleted after use or expiry.

## PollActivity

`id`, `pollId` → cascade, `type`, `actorType`, `actorName`, `actorParticipantId?` (set null), `subjectName?`, `subjectParticipantId?` (set null), `details` Json (changed field names and times; no email, link or code), `createdAt`. Index `(pollId, createdAt)`. Organizers only.

## PollInstanceSettings (one row, `id = 1`)

`maxOpenPollsPerUser` (50), `maxParticipantsPerPoll` (500), `calendarCheckEnabled` (true), `approvedCalendarHosts` String[] (empty; each `host:port`, lower case, no wildcard), `lastTickAt`, `updatedById`, `updatedAt`.

## PollRateLimit and PollMetric

- `PollRateLimit`: `key` (keyed hash), `windowStart`, `count`, `expiresAt`. Primary key `(key, windowStart)`.
- `PollMetric`: `metric`, `bucketStart`, `count`, `sum`. Primary key `(metric, bucketStart)`. Metrics: `created`, `created_from_event_type`, `finalized` (`sum` = seconds since creation), `participants`, `participants_calendar_check`, `claims` (per minute). The duplicate rate is a live aggregate: polls with two rows sharing a normalised name.

## Changes to existing tables

- `Booking.attendeesHidden Boolean @default(false)` (R11), plus back-relations to `Poll` and `PollClaim`.
- `User` and `EventType`: back-relations only.
- `Feature`: seed `meeting-polls`, type `OPERATIONAL`, `ON CONFLICT DO NOTHING`. Disabled while in development; the last delivery step enables it by migration, so releases ship with it **on**.

Adding a column with a constant default does not rewrite the table in supported PostgreSQL versions.

## States

```text
             manual close, or auto-finalize ended without a booking
   OPEN ───────────────────────────────────────────────▶ CLOSED
     │                                                      │
     └────────────── finalize (group polls) ────────────────┴──▶ FINALIZED (final)
```

What participants may do is computed on each request:

| Computed state | Condition | Participants | Organizers |
|----------------|-----------|--------------|------------|
| Not open yet | `OPEN`, `now < opensAt` | View | Everything |
| Accepting | `OPEN`, within opening time and deadline | Answer, comment, claim | Everything |
| Deadline passed | `OPEN`, `now ≥ deadline` | View; unclaim own | Correct rows, finalize, extend the deadline |
| Closed | `CLOSED` | View; unclaim own | Correct rows, finalize |
| Finalized | `FINALIZED` | View the booked time | View, export, duplicate; owner deletes |

The booked time follows the booking: moved bookings show the new time and cancelled ones show "cancelled". The poll does not reopen.

Only polls that are "Not open yet" or "Accepting" count towards the open-poll limit. Extending a deadline checks the limit again.

## Deleting

- **Poll**: everything above is removed by cascade and bookings stay. Refused while claim follow-ups are unfinished, as their emails and calendar entries would be lost.
- **Participant**: active claims are cancelled first, after confirmation by the organizer.
- **Owner's account**: polls are removed with the user.
