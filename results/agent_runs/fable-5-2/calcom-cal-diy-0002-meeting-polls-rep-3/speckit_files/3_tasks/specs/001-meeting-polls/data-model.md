# Phase 1 Data Model: Meeting Polls

**Feature**: `001-meeting-polls` | **Date**: 2026-12-25 | Decisions referenced as R-numbers are in
[research.md](./research.md).

All tables are new Prisma models in `packages/prisma/schema.prisma` (PostgreSQL). Existing models gain
back-relations only; no existing column changes. Times are stored in UTC. Free-text lengths are enforced by
Zod at the API boundary and by `@db.VarChar(n)` where given.

## Enums

| Enum | Values |
|------|--------|
| `PollType` | `GROUP`, `SIGNUP` |
| `PollStatus` | `OPEN`, `FINALIZING` (internal, R8), `FINALIZED`, `CLOSED` |
| `PollVisibility` | `EVERYONE`, `HIDDEN`, `ANONYMOUS` |
| `PollAccess` | `ANYONE_WITH_LINK`, `INVITED_ONLY` |
| `PollParticipantRole` | `PARTICIPANT`, `CO_ORGANIZER` |
| `PollAnswerValue` | `YES`, `IF_NEED_BE`, `NO` |
| `PollClaimStatus` | `RESERVED`, `CONFIRMED`, `RELEASING` |
| `PollSessionProof` | `CREATED_ROW`, `EMAIL_LINK` |
| `PollBookingKind` | `FINALIZE`, `CLAIM` |
| `PollActorKind` | `OWNER`, `CO_ORGANIZER`, `PARTICIPANT`, `AUTO_DEADLINE` |
| `PollActivityType` | `POLL_CREATED`, `POLL_EDITED`, `ROW_CREATED`, `ANSWERS_CHANGED`, `COMMENT_ADDED`, `ROW_EDITED`, `ROW_REMOVED`, `INVITED`, `CO_ORGANIZER_ADDED`, `CO_ORGANIZER_REMOVED`, `LINK_RESET`, `DUPLICATE_EMAIL_HELD`, `PENDING_CONFIRMED`, `CLAIMED`, `RELEASED`, `FINALIZED`, `CLOSED` |

## Poll

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK | internal only; never delivered to participants |
| `publicId` | String, unique | 22-char random base64url (R3); the only identifier in links |
| `userId` | Int → `User`, `onDelete: Cascade` | owner (edge case "owner account deleted") |
| `backingEventTypeId` | Int, unique → `EventType`, `onDelete: Cascade` | R1. Cascade (not Restrict) so deleting the owner account, which cascades to both rows, cannot be blocked; the event-type routers refuse to delete a backing event type directly, and the poll service deletes it together with the poll |
| `sourceEventTypeId` | Int? → `EventType`, `onDelete: SetNull` | "created from event type"; poll survives its deletion |
| `title` | VarChar(200) | required |
| `description` | VarChar(5000)? | plain text |
| `durationMinutes` | Int | 5–1440 |
| `location` | Json | same shape as event-type `locations` (validated with `eventTypeLocations`) |
| `bookingFields` | Json? | copied from source event type; asked on sign-up claims only |
| `type` | `PollType` | default `GROUP`; immutable after creation |
| `visibility` | `PollVisibility` | default `EVERYONE` |
| `access` | `PollAccess` | default `ANYONE_WITH_LINK` |
| `deadline` | DateTime? | |
| `autoFinalize` | Boolean | default false; must be false when `type = SIGNUP` |
| `seatsPerTime` | Int | 1–50, default 1; sign-up only |
| `maxClaimsPerParticipant` | Int | 1–10, default 1; sign-up only |
| `showOnBookingPage` | Boolean | default false; effective only with `sourceEventTypeId`, `OPEN`, `ANYONE_WITH_LINK` |
| `status` | `PollStatus` | default `OPEN` |
| `statusChangedAt` | DateTime | used to recover stale `FINALIZING` |
| `bookingId` | Int?, unique → `Booking`, `onDelete: SetNull` | set when a group poll is finalized |
| `finalizedStart` / `finalizedEnd` | DateTime? | booked time (kept even if the booking row disappears) |
| `finalizedAt` | DateTime? | metrics |
| `anonymizationKey` | String | random per poll; orders/labels rows in Anonymous mode (R6); never delivered |
| `deadlineReminderSentAt`, `deadlineProcessedAt` | DateTime? | cron bookkeeping (R10) |
| `createdAt`, `updatedAt` | DateTime | |

Indexes: `publicId` unique; `(userId, status)`; `(status, deadline)`; `(sourceEventTypeId, showOnBookingPage, status)`.

Validation: group poll has 2–100 times, sign-up 1–100; no two times with identical start and end (FR-004);
open polls per owner ≤ `PollInstanceSettings.maxOpenPollsPerUser` (FR-008), checked in the create/duplicate/
reopen transaction.

State transitions (FR-007, FR-034, FR-035):

```text
OPEN ──finalize (CAS)──▶ FINALIZING ──booking created──▶ FINALIZED
  │                          └──booking failed / stale──▶ OPEN
  ├──organizer closes / deadline (sheet, or group without auto-finalize or without a Yes)──▶ CLOSED
CLOSED ──organizer reopens (deadline cleared or moved to the future; within open-poll limit)──▶ OPEN
FINALIZED: terminal for answers; later cancel/reschedule of the booking does not change the poll state
```

Answers, comments and claims are accepted only when `status = OPEN` **and** (`deadline` is null or in the
future), evaluated inside the write transaction.

## PollTime (proposed time)

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK | delivered to all viewers as the time's handle |
| `pollId` | → `Poll`, Cascade | |
| `start`, `end` | DateTime | `end = start + durationMinutes` |

Unique `(pollId, start, end)`. Places per time are `Poll.seatsPerTime` (edge case: lowering the limit keeps
existing claims). Removing a time deletes its answers (cascade); a time with claims cannot be removed or
moved (service rule).

## PollParticipant (row)

| Field | Type | Notes |
|-------|------|-------|
| `id` | String (uuid), PK | delivered to organizers only |
| `pollId` | → `Poll`, Cascade | |
| `name` | VarChar(100) | may be empty for invited rows not yet answered |
| `email` | VarChar(254) | stored trimmed and lower-cased |
| `role` | `PollParticipantRole` | default `PARTICIPANT`; changed only by organizer procedures |
| `linkTokenHash` | String | SHA-256 of the personal-link secret (R3) |
| `linkIssuedAt` | DateTime | |
| `userId` | Int? → `User`, SetNull | set when recognised through a verified account (FR-016) |
| `invitedAt` | DateTime? | set for invited rows (FR-029) |
| `emailProvenAt` | DateTime? | first time an emailed link/confirmation or verified account was used |
| `comment` | VarChar(1000)? | one comment per participant |
| `answeredAt` | DateTime? | null = unanswered (invited row) |
| `usedCalendarCheckAt` | DateTime? | metric only |
| `createdAt`, `updatedAt` | DateTime | |

Unique `(pollId, email)` — the hard guarantee behind FR-014 (emails are always lower-cased before write).
Index `(pollId)`; index `(linkTokenHash)`.
Participants per poll ≤ `maxParticipantsPerPoll`, checked under a lock on the poll row when inserting.

## PollAnswer

`participantId` → `PollParticipant` (Cascade), `pollTimeId` → `PollTime` (Cascade), `value` `PollAnswerValue`,
`updatedAt`. PK `(participantId, pollTimeId)`. Group polls only.

## PollClaim (sign-up sheets)

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK | |
| `pollId`, `pollTimeId`, `participantId` | FKs, Cascade | |
| `status` | `PollClaimStatus` | all three count as holding a place |
| `bookingId` | Int? → `Booking`, SetNull | set when `CONFIRMED` |
| `bookingUid` | String? | for the confirmation screen and cancellation |
| `createdAt`, `updatedAt` | DateTime | `RESERVED` older than 2 min is reconciled by the cron |

Unique `(pollTimeId, participantId)`. Index `(pollTimeId)`, `(participantId)`.
Invariants (FR-038), enforced under row locks on the participant then the time (R7):
`count(claims of time) ≤ seatsPerTime` for new claims; `count(claims of participant) ≤ maxClaimsPerParticipant`.
Removing a participant row on a sheet first releases their claims (bookings cancelled).

## PollPendingAnswers (FR-015)

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK | |
| `participantId` | → `PollParticipant`, Cascade | the existing row for that email |
| `tokenHash` | String, unique | SHA-256 of the confirmation secret |
| `name` | VarChar(100) | as submitted |
| `answers` | Json | `{ pollTimeId: value }`, validated on write and again on apply |
| `comment` | VarChar(1000)? | |
| `expiresAt` | DateTime | now + 24 h |
| `createdAt` | DateTime | |

At most one pending record per participant (a newer submission replaces the older). Applied only by an
explicit confirm action (R4-1); deleted on apply, on expiry (cron), or when the poll stops being open.

## PollSession (remembered browser)

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK | |
| `participantId` | → `PollParticipant`, Cascade | removal of the row ends recognition (FR-018) |
| `tokenHash` | String, unique | SHA-256 of the cookie value |
| `proof` | `PollSessionProof` | organizer abilities require `EMAIL_LINK` (R4-2) |
| `embed` | Boolean | true = created inside an embed; never organizer-capable (R4-3) |
| `expiresAt` | DateTime | now + 180 days (FR-011) |
| `createdAt`, `lastUsedAt` | DateTime | |

Reset link / email change / make-co-organizer delete sessions as described in R3–R4.

## PollBooking (origin of a booking — authoritative)

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK | |
| `pollId` | Int? → `Poll`, SetNull | booking outlives the poll |
| `pollPublicId` | String | kept for history after poll deletion |
| `bookingUid` | String, unique | plain string like `BookingAudit.bookingUid` |
| `kind` | `PollBookingKind` | |
| `onBehalfOfUserId` | Int | the owner |
| `triggeredBy` | `PollActorKind` | FR-052 |
| `triggeredByParticipantId` | String? | plus `triggeredByName` snapshot |
| `releasedBy` | `PollActorKind`? | plus `releasedByName`, `releasedAt` |
| `createdAt` | DateTime | |

## PollActivity (FR-053)

`id`, `pollId` (Cascade), `type` `PollActivityType`, `actorKind` `PollActorKind`, `actorUserId` Int?,
`actorParticipantId` String?, `actorName` (snapshot), `targetParticipantId` String?, `targetName` (snapshot),
`data` Json? (old/new values for row edits; never secrets, link tokens or calendar URLs), `createdAt`.
Index `(pollId, createdAt)`. Delivered to organizers only.

## PollInstanceSettings (single row, `id = 1`)

| Field | Default |
|-------|---------|
| `maxOpenPollsPerUser` Int | 50 |
| `maxParticipantsPerPoll` Int | 500 |
| `calendarCheckEnabled` Boolean | true |
| `allowedCalendarHosts` String[] | `[]` — exact lower-case `host` or `host:port` (R9) |
| `updatedAt`, `updatedById` | |

The feature on/off switch is the `Feature` row `meeting-polls`, seeded `enabled = true` (R12).

## PollRateLimitBucket (R11)

`key` String (hash; no raw email/IP), `windowStart` DateTime, `count` Int. PK `(key, windowStart)`.
Incremented with an atomic upsert; pruned by the cron.

## Changes to existing models

| Model | Change |
|-------|--------|
| `EventType` | back-relations `backingForPoll Poll?` and `sourcedPolls Poll[]` only |
| `User` | back-relations `polls Poll[]`, `pollParticipations PollParticipant[]` |
| `Booking` | back-relations `finalizedPoll Poll?`, `pollClaims PollClaim[]` |
| `Feature` (data) | seed row `meeting-polls`, enabled, type `OPERATIONAL` |

## Migrations (in order)

1. `add_meeting_polls` — enums and the tables above, plus the `PollInstanceSettings` row with defaults
   (first delivery step).
2. `seed_meeting_polls_feature` — `INSERT … ON CONFLICT DO NOTHING` for the `meeting-polls` flag, enabled
   (last delivery step, see plan.md "Delivery sequence"). A missing flag row means the feature is off.

## DTOs (`packages/lib/dto/`, ORM-free string unions)

`PollDto`, `PollTimeDto`, `PollTotalsDto`, `PollOwnRowDto`, `PollVisibleRowDto`,
`PollParticipantViewDto`, `PollOrganizerRowDto`, `PollOrganizerViewDto`, `PollActivityEntryDto`,
`PollListItemDto`, `PollInstanceSettingsDto`. Field-by-field content per audience is fixed in
[contracts/viewer-projections.md](./contracts/viewer-projections.md).
