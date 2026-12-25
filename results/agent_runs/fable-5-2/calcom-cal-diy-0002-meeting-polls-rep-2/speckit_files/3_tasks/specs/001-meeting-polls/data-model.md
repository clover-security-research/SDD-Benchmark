# Phase 1 Data Model: Meeting Polls

**Feature**: `001-meeting-polls` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All models live in `packages/prisma/schema.prisma`. Conventions follow recent models
in that file: `String @id @default(uuid()) @db.Uuid`, PascalCase enums with
UPPER_SNAKE values, explicit `@@index` per foreign key, `createdAt` / `updatedAt`.
Only repositories in `packages/features/polls/repositories` touch these models; the
rest of the code works with DTOs in `packages/lib/dto` that use string unions, not
Prisma enums.

## Enums

| Enum | Values |
|---|---|
| `PollType` | `GROUP`, `SIGNUP` |
| `PollStatus` | `OPEN`, `FINALIZED`, `CLOSED` |
| `PollVisibility` | `ALL`, `HIDDEN`, `ANONYMOUS` |
| `PollAccess` | `LINK`, `INVITED` |
| `PollParticipantRole` | `PARTICIPANT`, `CO_ORGANIZER` |
| `PollAnswerValue` | `YES`, `IF_NEED_BE`, `NO` |
| `PollActorType` | `OWNER`, `CO_ORGANIZER`, `PARTICIPANT`, `SYSTEM` |
| `PollActivityType` | `ROW_CREATED`, `ANSWERS_CHANGED`, `COMMENT_ADDED`, `ROW_EDITED_BY_ORGANIZER`, `PARTICIPANT_INVITED`, `PARTICIPANT_REMOVED`, `CO_ORGANIZER_ADDED`, `CO_ORGANIZER_REMOVED`, `LINK_RESET`, `EMAIL_CHANGED`, `DUPLICATE_EMAIL_ATTEMPT`, `CLAIMED`, `UNCLAIMED`, `POLL_EDITED`, `FINALIZED`, `CLOSED` |

Existing enum extended (additive): `BookingAuditSource` gains `POLL`.

## Poll

| Field | Type | Notes |
|---|---|---|
| `id` | uuid, PK | Internal id. Used in owner pages, booking metadata, webhooks, tasks. |
| `publicId` | string, unique | 22 characters, 128 random bits, base64url. The only identifier in the shareable link. |
| `userId` | int, FK `User`, cascade | Owner. Deleting the account deletes the polls. |
| `eventTypeId` | int?, FK `EventType`, set null | Source event type, for prefill and the booking page link only. |
| `title` | string | 1 to 200 characters. |
| `description` | string? | Plain text, up to 5,000 characters. |
| `durationMinutes` | int | 1 to 1,440. |
| `location` | json? | Location snapshot in the same shape the booking flow stores. |
| `bookingFields` | json? | Snapshot of booking questions copied from the event type; asked when claiming. |
| `type` | `PollType` | Default `GROUP`. Not changeable after creation. |
| `visibility` | `PollVisibility` | Default `ALL`. |
| `access` | `PollAccess` | Default `LINK`. |
| `deadline` | datetime? | |
| `autoFinalize` | boolean | Default false. Must be false when `type = SIGNUP`. |
| `seatsPerOption` | int | Default 1, 1 to 50. Sign-up only. |
| `maxClaimsPerParticipant` | int | Default 1, 1 to 10. Sign-up only. |
| `showOnBookingPage` | boolean | Default false. See rules below. |
| `status` | `PollStatus` | Default `OPEN`. |
| `bookingId` | int?, unique, FK `Booking`, set null | The booking created by finalizing a group poll. |
| `finalizedStartTime`, `finalizedEndTime` | datetime? | Kept so the booked time still shows if the booking row is later removed. |
| `finalizedAt`, `closedAt` | datetime? | |
| `calendarCheckWindowStart` | datetime? | Start of the current throttle window. |
| `calendarCheckCount` | int | Checks in the current window. |
| `createdAt`, `updatedAt` | datetime | |

Indexes: `@@index([userId, status])`, `@@index([eventTypeId, status])`,
`@@index([status, deadline])`.

**Validation rules**

- `eventTypeId`, when given at creation, must belong to `userId` (FR-003).
- `showOnBookingPage` may be true only when `status = OPEN`, `access = LINK`,
  `visibility ≠ HIDDEN`, `eventTypeId` is set and that event type is not hidden. Only
  the owner may set it. Changing any of those conditions resets it to false.
- `autoFinalize = true` requires `type = GROUP` and a `deadline`.
- Open polls per owner must not exceed `PollSettings.maxOpenPollsPerUser`.

**State transitions**

```text
OPEN ──finalize (manual or automatic, group polls only)──▶ FINALIZED
OPEN ──close (organizer) / auto-finalize with no bookable winner──▶ CLOSED
```

- `FINALIZED` and `CLOSED` are final in v1. A finalized poll stays `FINALIZED` if its
  booking is later cancelled; the page then shows that the booking was cancelled.
- Past the deadline an `OPEN` poll refuses participant answers and claims.
  Organizers may still correct rows and finalize; participants may still unclaim.
- A sign-up sheet never becomes `FINALIZED`.

## PollTimeOption (proposed time)

| Field | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `pollId` | uuid, FK `Poll`, cascade | |
| `startTime`, `endTime` | datetime (UTC) | `endTime > startTime`; `endTime − startTime = durationMinutes` at creation. |
| `createdAt` | datetime | |

Constraints: `@@unique([pollId, startTime, endTime])`, `@@index([pollId])`.

**Rules**: 1 to 30 per poll. Removing a time deletes its answers. A time with active
claims cannot be removed or changed. Places per time is `Poll.seatsPerOption`
(one value for the whole sheet, as in the spec's settings).

## PollParticipant (row)

| Field | Type | Notes |
|---|---|---|
| `id` | uuid, PK | Delivered only to organizers and to the participant themself. |
| `pollId` | uuid, FK `Poll`, cascade | |
| `name` | string | 1 to 100 characters. May be empty for an invited row that has not answered. |
| `email` | string | Stored trimmed and lower-cased. Up to 254 characters. |
| `role` | `PollParticipantRole` | Default `PARTICIPANT`. |
| `comment` | string? | Plain text, up to 500 characters. |
| `timeZone` | string? | Browser time zone at last save; used for the attendee record. |
| `invited` | boolean | True when the row was created by an invitation. |
| `emailVerifiedAt` | datetime? | Set the first time an emailed link for this row is redeemed, or when a verified account is linked. |
| `userId` | int?, FK `User`, set null | Linked Cal.diy account. |
| `linkVersion` | int | Default 1. Part of the personal-link signature. |
| `sessionVersion` | int | Default 1. Part of the remembered-browser cookie signature. |
| `linkEmailLastSentAt` | datetime? | Throttle for personal-link emails. |
| `linkEmailCountToday` | int | Throttle for personal-link emails. |
| `usedCalendarCheck` | boolean | Metric only. |
| `respondedAt` | datetime? | First time answers or a claim were saved. |
| `createdAt`, `updatedAt` | datetime | |

Constraints: `@@unique([pollId, email])`, `@@index([pollId])`, `@@index([userId])`.
The migration adds a check constraint `email = lower(email)` so the
case-insensitive uniqueness (FR-018) cannot be bypassed by a code path that forgets to
normalise. No personal-link secret is stored (see research R6).

**Rules**

- Participants per poll must not exceed `PollSettings.maxParticipantsPerPoll`,
  counted under a lock on the poll row.
- On `access = INVITED`, rows are created only by organizers.
- A participant may change only `name`, `comment`, `timeZone`, their answers and
  their claims. `role` and `email` are changed only through organizer procedures.
- Changing `email`: the new address must not exist on the poll; `linkVersion` and
  `sessionVersion` are incremented, `emailVerifiedAt` and `userId` are cleared, and a
  new link is sent.
- Version changes for other events are listed in research R6.
- Removing a row on a sign-up sheet first cancels its bookings through the normal
  cancellation path.

## PollAnswer

| Field | Type | Notes |
|---|---|---|
| `participantId` | uuid, FK `PollParticipant`, cascade | |
| `timeOptionId` | uuid, FK `PollTimeOption`, cascade | |
| `value` | `PollAnswerValue` | |
| `updatedAt` | datetime | |

Constraints: `@@id([participantId, timeOptionId])`, `@@index([timeOptionId])`.
Group polls only. The service verifies that the time and the participant belong to
the same poll.

## PollClaim

| Field | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `pollId` | uuid, FK `Poll`, cascade | |
| `timeOptionId` | uuid, FK `PollTimeOption`, restrict | A time with claims cannot be deleted. |
| `participantId` | uuid, FK `PollParticipant`, cascade | |
| `bookingId` | int, unique, FK `Booking`, cascade | The booking created for this claim. |
| `createdAt` | datetime | |

Constraints: `@@unique([participantId, timeOptionId])`, `@@index([timeOptionId])`,
`@@index([pollId])`.

**Rules**

- A claim row is always created in the same transaction as its booking, so neither
  exists without the other.
- A claim is **active** when its booking's status is `ACCEPTED`. All capacity counts
  and "my claims" queries use active claims only.
- Active claims per time ≤ `seatsPerOption`; active claims per participant ≤
  `maxClaimsPerParticipant`. Both are checked under row locks (research R3).
- A claim row is deleted when its booking is cancelled (hook in the cancellation
  path) and stale rows are also removed at the start of the next claim on that time
  by the same participant.
- Deleting a poll deletes its claim rows and leaves the bookings in place.

## PollActivity

| Field | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `pollId` | uuid, FK `Poll`, cascade | |
| `type` | `PollActivityType` | |
| `actorType` | `PollActorType` | |
| `actorUserId` | int? | No foreign key; history survives account deletion. |
| `actorParticipantId` | uuid? | No foreign key; history survives row removal. |
| `actorName` | string? | Snapshot of the display name at the time. |
| `targetParticipantId` | uuid? | No foreign key. |
| `targetName` | string? | Snapshot. |
| `data` | json? | Small, typed per activity type (for example the booking uid). Never contains links or cookie values. |
| `createdAt` | datetime | |

Constraints: `@@index([pollId, createdAt])`. Delivered only to organizers.

## PollSettings (instance)

Single row (`id = 1`), created by the migration.

| Field | Type | Default |
|---|---|---|
| `id` | int, PK | 1 |
| `maxOpenPollsPerUser` | int | 50 |
| `maxParticipantsPerPoll` | int | 500 |
| `calendarCheckEnabled` | boolean | true |
| `allowedCalendarHosts` | string[] | empty. Entries are `host` or `host:port`, lower-cased, no scheme, no path, no wildcards. |
| `updatedAt` | datetime | |

Feature on/off is the global feature flag `polls` in the existing `Feature` table,
seeded enabled by a migration that follows
`20260226000000_seed_sink_shortener_feature`.

## Existing entities touched

| Entity | Change |
|---|---|
| `Booking` | No schema change. Poll bookings have `eventTypeId = null`, `status = ACCEPTED`, `creationSource = WEBAPP`, `metadata.pollId` (internal poll id) and `metadata.pollSource` (`finalize` or `claim`). New back-relations to `Poll` and `PollClaim`. |
| `User`, `EventType` | Back-relations only. |
| `BookingAuditSource` | New value `POLL`. |
| `Feature` | New row `polls`. |
| `Task` | New task types `pollDeadline`, `pollDeadlineReminder`, `pollBookingSideEffects`; payloads contain ids only. |

## Relationships

```text
User 1 ── * Poll * ── 0..1 EventType
Poll 1 ── * PollTimeOption
Poll 1 ── * PollParticipant ── 0..1 User
PollParticipant 1 ── * PollAnswer * ── 1 PollTimeOption        (group polls)
PollParticipant 1 ── * PollClaim  * ── 1 PollTimeOption        (sign-up sheets)
PollClaim 1 ── 1 Booking
Poll 0..1 ── 1 Booking                                          (finalized group poll)
Poll 1 ── * PollActivity
```

## Derived values (never stored)

- Per-time totals of Yes / If need be / No.
- Remaining places per time: `seatsPerOption − active claims`.
- "Answers closed": `status ≠ OPEN` or `deadline ≤ now`.
- Personal link and cookie signatures.

## Migration plan

1. Enums and the seven tables, the check constraint on `PollParticipant.email`, and
   the single `PollSettings` row.
2. Seed the `polls` feature flag.
3. Add `POLL` to `BookingAuditSource`.

All three are additive and safe to deploy before the code that uses them. Before
merging the migration, confirm that no account has the username `poll`
(research R5).
