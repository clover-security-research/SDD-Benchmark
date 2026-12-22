# Data Model: Meeting Polls

**Feature**: `001-meeting-polls` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All models are new Prisma models in `packages/prisma/schema.prisma` and arrive in one migration, `YYYYMMDDHHMMSS_add_meeting_polls`. The `meeting-polls` feature-flag seed is a separate migration, `YYYYMMDDHHMMSS_seed_meeting_polls_feature`. Changes to existing models are additive only: back-relations and one enum value.

Times are stored as `timestamp(3)` UTC instants. Ids are `Int @id @default(autoincrement())` internally. The only id ever exposed in a URL is `Poll.uid`.

---

## Enums

| Enum | Values | Notes |
|---|---|---|
| `PollType` | `GROUP`, `SIGNUP` | FR-004 |
| `PollVisibility` | `ALL`, `HIDDEN`, `ANONYMOUS` | FR-004, FR-026 |
| `PollAccess` | `OPEN`, `INVITED` | "Anyone with the link" / "Invited people only" |
| `PollStatus` | `OPEN`, `FINALIZING`, `FINALIZED`, `CLOSED` | `FINALIZING` is internal, see the state machine below |
| `PollParticipantRole` | `PARTICIPANT`, `CO_ORGANIZER` | FR-020, FR-029 |
| `PollAnswerValue` | `YES`, `IF_NEED_BE`, `NO` | FR-018 |
| `PollClaimStatus` | `RESERVED`, `CONFIRMED`, `RELEASED` | research R9 |
| `PollActivityType` | `PARTICIPANT_CREATED`, `ANSWERS_CHANGED`, `COMMENT_ADDED`, `PARTICIPANT_REMOVED`, `CO_ORGANIZER_ADDED`, `CO_ORGANIZER_REMOVED`, `INVITED`, `CLAIMED`, `UNCLAIMED`, `FINALIZED`, `CLOSED`, `REOPENED`, `EDITED`, `EMAIL_SENT` | FR-055. `EMAIL_SENT` is used only for the per-poll email cap (R10) and is hidden in the UI |
| `CreationSource` *(existing)* | adds `POLL` | Booking provenance (R7) |

DTOs use matching string-literal unions in `packages/lib/dto/poll/`, never Prisma enums.

---

## Poll

A request to agree on a time.

| Field | Type | Rules |
|---|---|---|
| `id` | Int PK | |
| `uid` | String `@unique` | 22-char base64url of `crypto.randomBytes(16)` (128 bits), generated in `PollService` with no new dependency. Unguessable (FR-007). The only public identifier. |
| `ownerId` | Int → `User.id` | `onDelete: Cascade` (edge case: deleting the owner account removes its polls) |
| `sourceEventTypeId` | Int? → `EventType.id` | `onDelete: SetNull` (edge case: the poll keeps working without the event type). The event type must be owned by the owner when set. |
| `title` | String | 1–200 chars, trimmed |
| `description` | String? | ≤ 5000 chars, plain text |
| `lengthInMinutes` | Int | 5–720 |
| `location` | Json? | Same shape as a single event-type location entry (`{ type, address?, link?, … }`), validated with the existing `eventTypeLocations` Zod element schema |
| `bookingFields` | Json? | Copied from the event type (FR-002). Validated with the existing `eventTypeBookingFields` schema. Used for the finalize/claim booker form. |
| `sourceEventTypeHadPrice` | Boolean, default false | Drives the "made without payment" notice (FR-002) |
| `type` | `PollType`, default `GROUP` | Can't change after the first answer or claim exists |
| `visibility` | `PollVisibility`, default `ALL` | |
| `access` | `PollAccess`, default `OPEN` | |
| `deadline` | DateTime? | Must be in the future when set or changed |
| `autoFinalize` | Boolean, default false | Only allowed when `type = GROUP` and `deadline` is set |
| `seatsPerTime` | Int, default 1 | 1–50. Used only for `SIGNUP`. |
| `timesPerParticipant` | Int, default 1 | 1–10. Used only for `SIGNUP`. |
| `showOnBookingPage` | Boolean, default false | Effective only if `visibility != HIDDEN` and `access = OPEN` (FR-050) |
| `status` | `PollStatus`, default `OPEN` | |
| `finalizingSince` | DateTime? | Set while `FINALIZING` (R8 stale recovery) |
| `finalBookingId` | Int? `@unique` → `Booking.id` | `onDelete: SetNull`. Group polls only. |
| `finalizedAt` | DateTime? | |
| `closedAt` | DateTime? | |
| `createdAt` / `updatedAt` | DateTime | |

**Indexes**: `@@index([ownerId, status])` for the list and the open-poll limit count, `@@index([sourceEventTypeId, status, showOnBookingPage])` for the public-page link, and `@@index([status, deadline])`.

**Validation and invariants**
- The number of `PollTime` rows is between 1 and 10 (FR-001), enforced in the service on create and update.
- Creating a poll is refused with `PollOpenLimit` when the owner already has `count(status in (OPEN, FINALIZING)) >= maxOpenPollsPerUser` (Story 1 scenario 5). The same check applies on reopen.
- `autoFinalize = false` is forced for `SIGNUP`.

### State machine

```text
            create
              │
              ▼
   ┌──────► OPEN ──── finalize CAS (R8) ───► FINALIZING ── booking ok ──► FINALIZED (terminal)
   │          │  ▲                               │
   │          │  └──── booking failed / stale ───┘
   │   close / deadline task (no winner or not auto)
   │          ▼
   └─ reopen ─ CLOSED
      (only if never finalized; re-checks open-poll limit; deadline must be null or future)
```

- **Accepting answers**: `acceptingAnswers = status == OPEN && (deadline == null || now < deadline)`. Saves, comments, claims, unclaims and row creation by participants require it (FR-023).
- **Organizer actions after the deadline**: finalize, close, editing rows and export stay allowed while `status == OPEN` (FR-023).
- **Editing times**:
  - Removing a `PollTime` deletes its answers silently.
  - On `SIGNUP`, removing a time that has active claims is refused (edge case).
  - Changing `lengthInMinutes` recomputes `endTime` for all times. This is refused on `SIGNUP` while any claim is active.

---

## PollTime (Proposed Time)

| Field | Type | Rules |
|---|---|---|
| `id` | Int PK | |
| `pollId` | Int → `Poll.id` | `onDelete: Cascade` |
| `startTime` | DateTime | |
| `endTime` | DateTime | `startTime + poll.lengthInMinutes` |
| `outsideAvailability` | Boolean, default false | Computed at save for the dashed outline (FR-003). Organizer-only in DTOs. |

`@@unique([pollId, startTime])` and `@@index([pollId, startTime])`. Times are always ordered by `startTime`.

Proposed times may be in the past only if they already existed. New times must be in the future.

---

## PollParticipant

| Field | Type | Rules |
|---|---|---|
| `id` | Int PK | |
| `pollId` | Int → `Poll.id` | `onDelete: Cascade` |
| `name` | String | 1–100 chars, trimmed, plain text (FR-044) |
| `email` | String | Stored normalised (`trim().toLowerCase()`), validated with `isValidEmail` |
| `role` | `PollParticipantRole`, default `PARTICIPANT` | Changed only by organizers (FR-020) |
| `userId` | Int? → `User.id` | `onDelete: SetNull`. Linked when a verified signed-in user saves or is recognised (FR-015). |
| `tokenHash` | String `@unique` | SHA-256 of the personal token (R3). **Never selected into DTOs.** |
| `tokenEncrypted` | String | `symmetricEncrypt(token)`, used only to email the link again (R3). **Never selected into DTOs.** |
| `invitedAt` | DateTime? | Set when created through an invite (FR-008) |
| `comment` | String? | ≤ 2000 chars. The participant's per-row note. |
| `lastSystemEmailAt` | DateTime? | Email throttle (R10) |
| `createdAt` / `updatedAt` | DateTime | `createdAt` orders anonymous labels (R5) |

`@@unique([pollId, email])` (FR-012), `@@index([pollId, createdAt])`, `@@index([userId])`.

**Rules**
- Creating a participant row (self-save, organizer-added, invite) is refused with `PollParticipantLimit` when `count >= maxParticipantsPerPoll`. Existing rows can still edit.
- In `INVITED` polls, a self-save is accepted only when the normalised email matches an existing row. Rows in invited-only polls are always created in advance by invite.
- **Changing an email**:
  - Refused if another row on the poll already has the new email (FR-021).
  - On an `INVITED` poll a participant can't change their own email at all, because the invite list is the set of rows. Organizers can.
- Deleting a participant also deletes their answers. On `SIGNUP` polls, deleting a participant with active claims is refused until those claims are cancelled.

---

## PollAnswer

| Field | Type | Rules |
|---|---|---|
| `participantId` | Int → `PollParticipant.id` | `onDelete: Cascade` |
| `timeId` | Int → `PollTime.id` | `onDelete: Cascade` |
| `value` | `PollAnswerValue` | |
| `updatedAt` | DateTime | |

`@@id([participantId, timeId])`, which gives one answer per participant per time. `@@index([timeId])` supports the totals.

Used by `GROUP` polls. A save must contain an answer for every current time (Story 2 scenario 1). Missing times are rejected with a validation error.

---

## PollClaim

Only for sign-up sheets (R9).

| Field | Type | Rules |
|---|---|---|
| `id` | Int PK | |
| `timeId` | Int → `PollTime.id` | `onDelete: Restrict`. Times with claims can't be deleted. |
| `participantId` | Int → `PollParticipant.id` | `onDelete: Restrict` |
| `status` | `PollClaimStatus`, default `RESERVED` | |
| `bookingId` | Int? `@unique` → `Booking.id` | `onDelete: SetNull` |
| `createdAt` / `updatedAt` | DateTime | |

`@@unique([timeId, participantId])` and `@@index([timeId, status])`.

**Active claim**: either `status = RESERVED` with `createdAt > now − 5 min`, or `status = CONFIRMED` where the linked booking's status is not `CANCELLED` or `REJECTED`.
- **Invariant 1**: the active claims for a time never exceed `poll.seatsPerTime`.
- **Invariant 2**: the active claims for a participant never exceed `poll.timesPerParticipant`.
- Both invariants are enforced under row locks (R9).
- **Unclaim**: cancel the booking through the cancellation flow, then set `RELEASED`. A booking cancelled elsewhere stops counting automatically through the join.
- A participant re-claiming a time whose earlier claim was `RELEASED` reuses the row: an `upsert` back to `RESERVED`, as required by the unique key.

**Claim state machine**: `RESERVED → CONFIRMED` (booking created) · `RESERVED → (deleted)` (booking failed or stale) · `CONFIRMED → RELEASED` (unclaim or organizer cancel) · `RELEASED → RESERVED` (re-claim).

---

## PollComment

| Field | Type | Rules |
|---|---|---|
| `id` | Int PK | |
| `pollId` | Int → `Poll.id` | `onDelete: Cascade` |
| `participantId` | Int? → `PollParticipant.id` | `onDelete: Cascade`. Null when the owner comments without a participant row. |
| `authorUserId` | Int? → `User.id` | `onDelete: SetNull`. Set for owner comments. |
| `body` | String | 1–2000 chars, plain text (FR-044) |
| `createdAt` | DateTime | |

`@@index([pollId, createdAt])`.

**Who sees a comment** (FR-022):
- `ALL`: everyone, with the author's name.
- `HIDDEN`: organizers. A participant sees only their own comments plus organizers' comments. An organizer comment is an announcement to all, so it is still visible.
- `ANONYMOUS`: everyone, with the author's anonymous label. Organizer comments show "Organizer".

---

## PollIdentityConfirmation (Pending Identity Confirmation)

| Field | Type | Rules |
|---|---|---|
| `id` | Int PK | |
| `pollId` | Int → `Poll.id` | `onDelete: Cascade` |
| `participantId` | Int → `PollParticipant.id` | `onDelete: Cascade` |
| `tokenHash` | String `@unique` | SHA-256 of a 32-byte one-time token |
| `pendingPayload` | Json | `{ name?, answers?: {timeId, value}[], comment? }`, validated by Zod on read |
| `expiresAt` | DateTime | `createdAt + 24h` |
| `consumedAt` | DateTime? | Set atomically on use (`updateMany … where consumedAt is null and expiresAt > now`) |
| `createdAt` | DateTime | Email throttle (R10) |

`@@index([participantId, createdAt])`.

Expired or consumed rows are purged by the poll deadline task and by a lazy delete on create. Only the latest unconsumed confirmation per participant is valid: creating a new one marks older ones consumed.

---

## PollActivity (Poll Activity Entry)

| Field | Type | Rules |
|---|---|---|
| `id` | Int PK | |
| `pollId` | Int → `Poll.id` | `onDelete: Cascade` |
| `type` | `PollActivityType` | |
| `actorKind` | String | `"OWNER" \| "CO_ORGANIZER" \| "PARTICIPANT" \| "SYSTEM"` |
| `actorParticipantId` | Int? | No FK, so history survives row deletion |
| `actorName` | String | Name snapshot at the time of the action |
| `subjectName` | String? | e.g. the row affected by a co-organizer change |
| `data` | Json? | Small, non-sensitive details (e.g. `{ startTime }` for finalize, `{ kind: "PERSONAL_LINK" }` for `EMAIL_SENT`). **Never tokens, emails of others or calendar URLs.** |
| `createdAt` | DateTime | |

`@@index([pollId, createdAt])`. This is an organizer-only DTO (FR-055).

---

## MeetingPollSettings (Instance Poll Settings)

Single row (R16).

| Field | Type | Default | Rules |
|---|---|---|---|
| `id` | Int `@id @default(1)` | 1 | Always 1 |
| `maxOpenPollsPerUser` | Int | 50 | 1–10 000 |
| `maxParticipantsPerPoll` | Int | 500 | 1–10 000 |
| `calendarCheckEnabled` | Boolean | true | FR-049 |
| `calendarCheckAllowedHosts` | String[] | `[]` | ≤ 100 entries. Each entry is a lowercase hostname or literal IP with no scheme, port, path or wildcard. |
| `updatedAt` | DateTime | | |

A missing row means all defaults apply (Story 8 scenario 3: fresh install or upgrade).

---

## Changes to existing models

| Model | Change |
|---|---|
| `User` | Back-relations `polls Poll[]`, `pollParticipations PollParticipant[]`, `pollComments PollComment[]` |
| `EventType` | Back-relation `polls Poll[]` |
| `Booking` | Back-relations `poll Poll?` (via `finalBookingId`), `pollClaim PollClaim?` (via `bookingId`) |
| `CreationSource` enum | `+ POLL` |
| `Feature` table (data) | Seed row `meeting-polls`, enabled, `OPERATIONAL` |

No existing columns change, and the migration has no destructive steps.

---

## Relationship overview

```text
User 1─* Poll *─0..1 EventType
Poll 1─* PollTime 1─* PollAnswer *─1 PollParticipant *─1 Poll
                 1─* PollClaim  *─1 PollParticipant
                       PollClaim 0..1─1 Booking
Poll 0..1─1 Booking (finalBookingId)
Poll 1─* PollComment, PollActivity, PollIdentityConfirmation
PollParticipant *─0..1 User
```

## Derived values (computed in services or pure helpers, not stored)

| Value | Definition | Used by |
|---|---|---|
| `totals[timeId]` | counts of YES / IF_NEED_BE / NO | All viewers (FR-026) |
| `placesLeft[timeId]` | `seatsPerTime − activeClaims(time)` | Sign-up view (FR-038) |
| `canClaimMore` | `activeClaims(self) < timesPerParticipant` | Sign-up view |
| `winner` | the time with max YES; ties go to the earliest `startTime`; null when max YES = 0 | Auto-finalize (FR-036) |
| `prefillAttendees[timeId]` | participants with YES or IF_NEED_BE for that time | Finalize dialog (FR-032) |
| `anonLabel[participantId]` | "Participant n" in order of `(createdAt, id)`, excluding the viewer | Anonymous view (R5) |
| `conflicts[timeId]` | owner busy titles overlapping the time | Organizer view only (R13) |
