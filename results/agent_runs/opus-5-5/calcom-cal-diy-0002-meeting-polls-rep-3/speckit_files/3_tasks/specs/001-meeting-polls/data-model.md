# Data Model: Meeting Polls

**Feature**: `001-meeting-polls` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All models are added to `packages/prisma/schema.prisma` in one migration, `packages/prisma/migrations/<ts>_add_meeting_polls/`, plus a separate seed migration `<ts>_seed_meeting_polls_feature/` for the feature flag. Only repositories in `packages/features/polls/repositories/` touch these models (see `data-repository-pattern`).

## Enums

| Enum | Values | Notes |
|------|--------|-------|
| `PollType` | `GROUP`, `SIGNUP` | Default `GROUP` |
| `PollVisibility` | `EVERYONE`, `HIDDEN`, `ANONYMOUS` | Default `EVERYONE` |
| `PollAccess` | `OPEN`, `INVITED` | Default `OPEN` ("Anyone with the link") |
| `PollStatus` | `OPEN`, `FINALIZING`, `FINALIZED`, `CLOSED` | `FINALIZING` is an internal lock state (research R5); it is shown to users as Open (in progress) |
| `PollParticipantRole` | `PARTICIPANT`, `CO_ORGANIZER` | |
| `PollAnswerValue` | `YES`, `IF_NEED_BE`, `NO` | |
| `PollClaimStatus` | `PENDING`, `CONFIRMED` | |
| `PollActorType` | `USER`, `PARTICIPANT`, `SYSTEM` | |
| `PollActivityAction` | `ROW_CREATED`, `ANSWERS_CHANGED`, `COMMENT_ADDED`, `COMMENT_DELETED`, `CO_ORGANIZER_ADDED`, `CO_ORGANIZER_REMOVED`, `LINK_RESET`, `ROW_REMOVED`, `INVITED`, `CLAIMED`, `UNCLAIMED`, `FINALIZED`, `CLOSED`, `DETAILS_UPDATED` | FR-046 |

DTOs use string-literal unions with the same values (`packages/lib/dto/PollDto.ts`). Prisma enums are never imported outside repositories (see `data-dto-boundaries`).

## Poll

| Field | Type | Rules |
|-------|------|-------|
| `id` | `Int @id @default(autoincrement())` | Internal only, never in DTOs |
| `uid` | `String @unique` | 128-bit random, base64url (22 chars). Generated with `crypto.randomBytes(16)`. This is the public identifier `/poll/<uid>` (FR-006) |
| `ownerId` | `Int` → `User` `onDelete: Cascade` | Edge case "owner account deleted" |
| `sourceEventTypeId` | `Int?` → `EventType` `onDelete: SetNull` | Edge case "source event type deleted" |
| `title` | `String` | 1–255 chars, trimmed |
| `description` | `String?` | ≤ 5,000 chars (FR-050) |
| `length` | `Int` | Minutes, 5–720 |
| `locations` | `Json?` | Same shape as `EventType.locations` (validated with the existing `eventTypeLocations` zod schema) |
| `bookingFields` | `Json?` | Copied from the event type (existing `eventTypeBookingFields` schema). Asked when answering or claiming (FR-005) |
| `type` | `PollType` | Immutable after the first participant row exists |
| `visibility` | `PollVisibility` | |
| `access` | `PollAccess` | |
| `peoplePerTime` | `Int @default(1)` | 1–50; SIGNUP only |
| `timesPerParticipant` | `Int @default(1)` | 1–10; SIGNUP only |
| `deadline` | `DateTime?` | Must be in the future when set |
| `autoFinalize` | `Boolean @default(false)` | Allowed only when `type = GROUP` and `deadline` is set |
| `showOnBookingPage` | `Boolean @default(false)` | Default `true` when created from a visible event type (FR-041) |
| `status` | `PollStatus @default(OPEN)` | See state machine |
| `finalizingStartedAt` | `DateTime?` | Lease for the `FINALIZING` lock (stale after 5 minutes) |
| `statusBeforeFinalizing` | `PollStatus?` | `OPEN` or `CLOSED`; restored if booking creation fails |
| `finalizedStart` | `DateTime?` | Booked start time (proposed or "Book another time") |
| `bookingId` | `Int? @unique` → `Booking` `onDelete: SetNull` | GROUP only; the resulting booking |
| `closedAt` | `DateTime?` | |
| `version` | `Int @default(0)` | Incremented on every write that changes the participant-visible snapshot (cache key, research R7) |
| `createdAt` / `updatedAt` | `DateTime` | |

Indexes: `@@index([ownerId, status])` (list and open-poll limit), `@@index([sourceEventTypeId, status, showOnBookingPage, createdAt])` (FR-041 lookup), `@@index([status, deadline])`.

Validation (service layer, `PollService`):
- 1–10 `PollTime`s; none may start in the past at save time (FR-003). Times that already exist and are now in the past are kept when other fields are edited.
- Creating a poll is refused when the owner's polls with `status IN (OPEN, FINALIZING)` number at least `maxOpenPollsPerUser` (`ErrorWithCode` `PollOpenLimitReached`).

## PollTime

| Field | Type | Rules |
|-------|------|-------|
| `id` | `Int @id` | Exposed in DTOs as an opaque id (needed to submit answers; not sensitive) |
| `pollId` | `Int` → `Poll` `onDelete: Cascade` | |
| `start` | `DateTime` | UTC |
| `end` | `DateTime` | `start + poll.length` (recomputed when the length changes) |

`@@unique([pollId, start])`, `@@index([pollId])`.

Editing rules: removing a time deletes its `PollAnswer`s (cascade). Removing a time that has active claims, or lowering `peoplePerTime` below the current active-claim count of any time, is refused with `PollTimeHasClaims` (edge case "times edited after answers").

## PollParticipant

| Field | Type | Rules |
|-------|------|-------|
| `id` | `Int @id` | Exposed to organizers only (participants see their own row id) |
| `pollId` | `Int` → `Poll` `onDelete: Cascade` | |
| `name` | `String` | 1–100 chars |
| `email` | `String` | ≤ 254, lower-cased and trimmed before every write and lookup |
| `tokenHash` | `String @unique` | SHA-256 hex of the personal token (lookup) |
| `tokenEncrypted` | `String` | `symmetricEncrypt(token, CALENDSO_ENCRYPTION_KEY)`, used only to re-send the link |
| `role` | `PollParticipantRole @default(PARTICIPANT)` | Changed only by an organizer (FR-018) |
| `userId` | `Int?` → `User` `onDelete: SetNull` | Set when a verified signed-in user is matched (FR-013) |
| `invitedAt` | `DateTime?` | Set for invited rows (FR-009); used for the `INVITED` access check |
| `responses` | `Json?` | Answers to copied booking questions |
| `comment` | `String?` | Row comment, ≤ 2,000 chars |
| `createdAt` / `updatedAt` | `DateTime` | `createdAt` orders the stable "Participant n" labels |

`@@unique([pollId, email])` (FR-015, one row per email per poll; the database enforces it, which also covers concurrent saves), `@@index([pollId, createdAt])`.

Count limit: inserting rows beyond `maxParticipantsPerPoll` is refused (`PollParticipantLimitReached`).

## PollAnswer

| Field | Type | Rules |
|-------|------|-------|
| `id` | `Int @id` | |
| `participantId` | `Int` → `PollParticipant` `onDelete: Cascade` | |
| `timeId` | `Int` → `PollTime` `onDelete: Cascade` | Must belong to the same poll (checked in the service) |
| `value` | `PollAnswerValue` | |

`@@unique([participantId, timeId])`, `@@index([timeId])`. Used for GROUP polls. A row save replaces the participant's full answer set in one transaction.

## PollClaim (sign-up sheets)

| Field | Type | Rules |
|-------|------|-------|
| `id` | `Int @id` | |
| `pollId` | `Int` → `Poll` `onDelete: Cascade` | |
| `timeId` | `Int` → `PollTime` `onDelete: Restrict` | Times with claims cannot be removed silently |
| `participantId` | `Int` → `PollParticipant` `onDelete: Cascade` | |
| `status` | `PollClaimStatus @default(PENDING)` | |
| `bookingId` | `Int? @unique` → `Booking` `onDelete: SetNull` | Set when CONFIRMED |
| `createdAt` | `DateTime` | Stale `PENDING` claims older than 2 minutes do not count |

`@@index([timeId, status])`, `@@index([participantId, status])`.

A claim is **active** when `(status = PENDING AND createdAt > now() - 2 min) OR (status = CONFIRMED AND booking.status NOT IN (CANCELLED, REJECTED))`. The invariants below are enforced under `SELECT … FOR UPDATE` (research R5):
- active claims per `timeId` ≤ `poll.peoplePerTime`
- active claims per `participantId` ≤ `poll.timesPerParticipant`
- at most one active claim per (`participantId`, `timeId`)

The spec's "Answer … for sign-up sheets a claim" is modelled as this separate table, so claim bookkeeping and locking do not affect group answers.

## PollComment

| Field | Type | Rules |
|-------|------|-------|
| `id` | `Int @id` | |
| `pollId` | `Int` → `Poll` `onDelete: Cascade` | |
| `participantId` | `Int?` → `PollParticipant` `onDelete: Cascade` | Author when the author is a participant or co-organizer |
| `authorUserId` | `Int?` → `User` `onDelete: SetNull` | Author when the author is the owner |
| `text` | `String` | 1–2,000 chars |
| `createdAt` | `DateTime` | |

Visibility of comments follows FR-020 and US10 (see [contracts/poll-view-dto.md](./contracts/poll-view-dto.md)).

## PollActivity

| Field | Type | Rules |
|-------|------|-------|
| `id` | `Int @id` | |
| `pollId` | `Int` → `Poll` `onDelete: Cascade` | |
| `action` | `PollActivityAction` | |
| `actorType` | `PollActorType` | |
| `actorUserId` | `Int?` | |
| `actorParticipantId` | `Int?` | No FK, so entries survive row removal |
| `actorName` | `String` | Snapshot of the name at the time of the action |
| `targetName` | `String?` | e.g. the row made co-organizer |
| `data` | `Json?` | Small, non-secret details (e.g. `{ timeId }`, `{ bookingUid }`). Never tokens, emails of others, or calendar URLs |
| `createdAt` | `DateTime` | |

`@@index([pollId, createdAt])`. Delivered only to organizers.

## PollInstanceSettings (single row)

| Field | Type | Default |
|-------|------|---------|
| `id` | `Int @id @default(1)` | 1 |
| `maxOpenPollsPerUser` | `Int` | 50 |
| `maxParticipantsPerPoll` | `Int` | 500 |
| `calendarCheckEnabled` | `Boolean` | `true` |
| `calendarCheckAllowlist` | `String[]` | `[]`. Each entry is a hostname, `*.suffix` or a CIDR (validated on save) |
| `updatedAt` | `DateTime` | |

If the row is missing, the code reads the defaults (no seed needed).

## PollRateLimit

| Field | Type | Rules |
|-------|------|-------|
| `key` | `String @id` | e.g. `link:<pollId>:<email>`, `cal:<pollId>:<ipHmac>` |
| `windowStart` | `DateTime` | |
| `count` | `Int` | |

Updated only with the single atomic upsert described in research R11. `@@index([windowStart])` for cleanup.

## Booking (existing, no schema change)

- `metadata.pollUid: string` is set on bookings created by finalize or claim (FR-042, FR-044).
- Back-relations: `Poll.bookingId` (group) and `PollClaim.bookingId` (sign-up).
- Back-relations are also added on `User` (`polls`, `pollParticipations`) and `EventType` (`polls`), as Prisma requires.

## Feature flag seed

`INSERT INTO "Feature" ("slug","enabled","type","description","createdAt","updatedAt") VALUES ('meeting-polls', true, 'OPERATIONAL', 'Meeting polls and sign-up sheets', now(), now()) ON CONFLICT ("slug") DO NOTHING;`

## State machine: Poll.status

```text
            create
              │
              ▼
   ┌────────► OPEN ─────────── close (organizer) / deadline (signup or group w/o autoFinalize)
   │          │  │                         │
   │ booking  │  └── auto-finalize with ───┤
   │ failed   │      no YES answers        ▼
   │          ▼                          CLOSED (no answers/claims; group polls can still be finalized)
   └──── FINALIZING ◄──── manual finalize from CLOSED (group polls)
              │   (lease 5 min; stale lease re-acquirable after booking check)
              │ booking created
              ▼
          FINALIZED (terminal; bookingId + finalizedStart set)
```

- Answers, comments and claims are accepted only when `status = OPEN AND (deadline IS NULL OR deadline > now())` (FR-019). In `FINALIZING` they are refused.
- Finalize (GROUP only) is allowed from `OPEN` **and from `CLOSED`**. The deadline task moves a poll to `CLOSED`, and US8-1 requires that "organizers can still finalize manually" after the deadline. The same applies after an auto-finalize that found no YES answers. The lock transition is therefore `status IN (OPEN, CLOSED) → FINALIZING`, and a failed booking restores the previous status, which is kept in the transition.
- Delete (owner only) is allowed in any state. Bookings remain (`onDelete: SetNull` on the booking side, US8-8).

## State machine: PollClaim.status

```text
reserve (tx, row locks) → PENDING ──booking ok──► CONFIRMED ──unclaim / booking cancelled elsewhere──► (deleted / inactive)
                              └──booking failed──► (deleted)
                              └──> 2 min stale──► inactive (deleted lazily)
```

## Viewer roles (derived, not stored)

`OWNER` (session user = `ownerId`), `CO_ORGANIZER` (recognised participant with role `CO_ORGANIZER`), `PARTICIPANT` (recognised participant), `VISITOR` (unrecognised). Resolution order is in research R6. "Organizer" means `OWNER` or `CO_ORGANIZER`.
