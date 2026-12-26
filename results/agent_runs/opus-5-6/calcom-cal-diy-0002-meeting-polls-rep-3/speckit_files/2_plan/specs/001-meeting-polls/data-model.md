# Data Model: Meeting Polls

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

New models in `packages/prisma/schema.prisma`. Prisma enums are stored in lower case with `@map`, as elsewhere. Times are UTC. The migration only adds tables, enums and indexes, plus the feature row; no existing table is altered (relation fields on `User`, `EventType` and `Booking` add no columns there).

## Relationships

```text
User 1──* Poll *──0..1 EventType        Poll 0..1──1 Booking (final)
Poll 1──* PollOption 1──* PollAnswer *──1 PollParticipant *──1 Poll
PollOption 1──* PollClaim *──1 PollParticipant       PollClaim 0..1──1 Booking
PollParticipant 1──* PollBrowserSession
Poll 1──* PollVerification    Poll 1──* PollActivity
PollInstanceSettings (one row)    PollRateLimit (independent)
```

## Poll

| Field | Type | Notes |
|---|---|---|
| `id` | Int, PK | Internal; never sent to clients |
| `uid` | String, unique | 128 random bits, URL-safe; the shareable link |
| `ownerId` | Int → User, cascade | Host of all bookings |
| `eventTypeId` | Int? → EventType, set null | Must belong to the owner at creation |
| `title` | String | 1–200 characters |
| `description` | String? | ≤ 5000, plain text |
| `durationMinutes` | Int | 1–1440 |
| `location` | Json? | One `LocationObject`; validated with Zod on read and write |
| `bookingFields` | Json? | Snapshot of the event type's questions |
| `type` | `GROUP` \| `SIGN_UP` | Fixed once anyone has answered or claimed |
| `visibility` | `EVERYONE` \| `HIDDEN` \| `ANONYMOUS` | |
| `access` | `ANYONE` \| `INVITED` | |
| `opensAt`, `deadline` | DateTime? | `opensAt` < `deadline` |
| `autoFinalize` | Boolean, false | Needs `GROUP` and a deadline |
| `seatsPerOption` | Int, 1 | 1–50, `SIGN_UP` only |
| `claimsPerParticipant` | Int, 1 | 1–10, `SIGN_UP` only |
| `showOnBookingPage` | Boolean, false | Needs `eventTypeId`, `ANYONE`, and a public event type |
| `status` | `OPEN` \| `FINALIZED` \| `CLOSED` | |
| `closedReason` | `MANUAL` \| `DEADLINE` \| `AUTO_FINALIZE_FAILED`, null | |
| `bookingId` | Int? → Booking, unique, set null | Group polls only |
| `createdAt`, `updatedAt`, `finalizedAt` | DateTime | |

Indexes: `(ownerId, status)`, `(eventTypeId, showOnBookingPage, status, createdAt)`.

### Status

```text
          close / deadline passed / auto-finalize failed
   OPEN ────────────────────────────────────────────────► CLOSED
    ▲  ◄──────────────── reopen ─────────────────────────  │
    │                                                      │
    │ finalize (group)                    finalize (group) │
    ▼                                                      ▼
 FINALIZED ◄───────────────────────────────────────────────┘
    │
    └─ reopen, only if its booking is cancelled or gone ──► OPEN
```

- **Accepts answers** = `OPEN` and `opensAt` ≤ now (or null) and now < `deadline` (or null). Always computed; never trust status alone.
- Reopening checks the owner's open-poll limit and needs a future or empty deadline.
- Sign-up sheets never become `FINALIZED`.
- The final booking is resolved through `fromReschedule`, so a rescheduled booking shows its new time rather than "cancelled".

## PollOption (proposed time)

| Field | Type | Notes |
|---|---|---|
| `id` | String, uuid PK | Sent to clients |
| `pollId` | Int → Poll, cascade | |
| `startTime`, `endTime` | DateTime | End = start + duration |

Unique `(pollId, startTime)`. 1–100 per poll; must be in the future when added. Changing the poll duration recalculates ends and is refused while there are active claims. Changing or removing a time deletes its answers after a warning, and is refused while it has active claims.

## PollParticipant

| Field | Type | Notes |
|---|---|---|
| `id` | String, uuid PK | Sent to organizers, and to the person for their own row only |
| `pollId` | Int → Poll, cascade | |
| `email` | String | Trimmed, lower case, ≤ 254 |
| `name` | String? | ≤ 100; null until an invited person answers |
| `role` | `PARTICIPANT` \| `CO_ORGANIZER` | |
| `accessNonce` | String | Random; rotating it revokes all personal links |
| `userId` | Int? → User, set null | Set on a verified signed-in match |
| `emailVerifiedAt` | DateTime? | Mailbox proven; cleared when the email changes |
| `comment` | String? | ≤ 1000 |
| `timeZone`, `locale` | String? | Used for emails and bookings |
| `invitedAt`, `inviteSentAt`, `respondedAt` | DateTime? | |
| `inviteMessage` | String? | ≤ 1000; cleared once sent |
| `createdAt`, `updatedAt` | DateTime | |

Unique `(pollId, email)`; index `(userId)`. The count per poll is checked with the poll row locked. An email change to an address already in the poll is refused. Bookings already made keep the old address, and the organizer is told so.

## PollAnswer

`participantId` → PollParticipant (cascade), `optionId` → PollOption (cascade), `value` (`YES` \| `IF_NEED_BE` \| `NO`), `updatedAt`. Primary key `(participantId, optionId)`; index `(optionId, value)`. Group polls only. Both ids must belong to the same poll.

## PollClaim

| Field | Type | Notes |
|---|---|---|
| `id` | String, uuid PK | Generated before booking; part of the idempotency key |
| `optionId` | → PollOption, cascade | |
| `participantId` | → PollParticipant, cascade | |
| `bookingId` | Int? → Booking, unique, set null | |
| `createdAt`, `releasedAt` | DateTime, DateTime? | |

Index `(participantId)`. Raw SQL in the migration: unique `(optionId, participantId) WHERE "releasedAt" IS NULL`.

**Active** = `releasedAt` null and booking `ACCEPTED` and `booking.startTime = option.startTime`. This rule lives in one repository method used by every count.

Answers to booking questions stay on `Booking.responses`; they are not copied here.

## PollBrowserSession

`id`, `participantId` (cascade), `tokenHash` (unique, SHA-256 of a 256-bit token), `mailboxProven`, `isEmbed`, `createdAt`, `expiresAt` (180 days). Index `(participantId)`.

## PollVerification (pending code)

| Field | Type | Notes |
|---|---|---|
| `id` | String, uuid PK | |
| `pollId` | → Poll, cascade | |
| `email` | String | Normalised |
| `codeHash` | String? | HMAC over id and code; null when no mail was sent |
| `browserTokenHash` | String | Ties it to the requesting browser |
| `payload` | Json | Pending answers, or a pending claim with its question answers |
| `attempts` | Int, 0 | Raised atomically; unusable from 5 |
| `expiresAt` | DateTime | 10 minutes |
| `consumedAt` | DateTime? | Single use |

Index `(expiresAt)`. Consumed and expired records are removed opportunistically when new ones are written for that poll. A record without `codeHash` behaves like a wrong code.

## PollActivity

`id`, `pollId` (cascade), `type`, `actorType` (`OWNER` \| `CO_ORGANIZER` \| `PARTICIPANT` \| `SYSTEM`), `actorParticipantId` and `subjectParticipantId` (set null), `actorName` and `subjectName` (kept after a row is removed), `metadata` (Json, no comment text, links or codes), `createdAt`. Index `(pollId, createdAt)`. Organizers only.

Types: `POLL_CREATED`, `PARTICIPANT_ADDED`, `PARTICIPANT_REMOVED`, `PARTICIPANT_EDITED`, `ANSWERS_CHANGED`, `COMMENT_ADDED`, `CO_ORGANIZER_ADDED`, `CO_ORGANIZER_REMOVED`, `LINK_RESET`, `INVITED`, `CLAIMED`, `UNCLAIMED`, `CLOSED`, `REOPENED`, `FINALIZED`, `CALENDAR_CHECKED`.

## PollInstanceSettings

| Field | Default |
|---|---|
| `id` (fixed 1) | |
| `maxOpenPollsPerUser` | 50 |
| `maxParticipantsPerPoll` | 500 |
| `calendarCheckEnabled` | true |
| `approvedCalendarHosts` (Json) | `[]` of `{ host, port, allowHttp }` |
| `updatedById`, `updatedAt` | |

A missing row means defaults. Loopback, link-local and metadata hosts are rejected on save as well as on use.

## PollRateLimit

`key` (hashed) + `windowStart` primary key, `count`, `expiresAt` (indexed). Contains no plain addresses.

## Existing data touched

| Item | Change |
|---|---|
| `Booking.metadata` | Gains `pollUid` on poll bookings |
| `Booking.idempotencyKey` | `poll:` prefix on poll bookings (research R2) |
| `BookingAudit.data` | Optional `pollUid` in created and cancelled records |
| `Feature` | Row `meeting-polls`; seeded disabled, enabled by the final migration |

## Integrity rules

| Rule | Enforced by |
|---|---|
| One row per email | Unique index on normalised email |
| One final booking | Poll row lock, unique `bookingId`, idempotency key |
| People per time, times per person | Row locks, then count of active claims |
| Open polls per user | `pg_advisory_xact_lock` on the owner, then count |
| Participants per poll | Poll row lock, then count |
| Visibility never less private after a response | Poll row lock; order `EVERYONE` < `ANONYMOUS` < `HIDDEN` |
| Ids belong to the poll | Every repository query filters by `pollId` |
