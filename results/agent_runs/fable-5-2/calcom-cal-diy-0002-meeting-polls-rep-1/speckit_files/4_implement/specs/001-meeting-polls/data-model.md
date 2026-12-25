# Phase 1 Data Model: Meeting Polls

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All models are added to `packages/prisma/schema.prisma` with one migration per delivery slice. Names
and types below are the design; exact Prisma syntax is written during implementation. Internal primary
keys are never sent to participants; the only identifier that appears in links is `Poll.uid`.

## Enums

| Enum | Values |
|------|--------|
| `PollType` | `GROUP`, `SIGNUP_SHEET` |
| `PollStatus` | `OPEN`, `CLOSED`, `FINALIZED` |
| `PollVisibility` | `EVERYONE`, `HIDDEN`, `ANONYMOUS` |
| `PollAccess` | `ANYONE_WITH_LINK`, `INVITED_ONLY` |
| `PollParticipantRole` | `PARTICIPANT`, `CO_ORGANIZER` |
| `PollAnswerValue` | `YES`, `IF_NEED_BE`, `NO` |
| `PollClaimStatus` | `RESERVED`, `CONFIRMED`, `RELEASED`, `FAILED` |
| `PollSessionScope` | `FULL`, `EMBED` |
| `PollActivityAction` | `ROW_CREATED`, `ANSWERS_CHANGED`, `COMMENT_ADDED`, `CO_ORGANIZER_ADDED`, `CO_ORGANIZER_REMOVED`, `PARTICIPANT_REMOVED`, `LINK_RESET`, `INVITED`, `POLL_EDITED`, `POLL_CLOSED`, `POLL_REOPENED`, `POLL_FINALIZED`, `CLAIMED`, `UNCLAIMED` |
| `PollActorType` | `OWNER`, `CO_ORGANIZER`, `PARTICIPANT`, `SYSTEM` |

DTOs in `packages/lib/dto/` mirror these as string-literal unions (no Prisma enum imports outside
repositories).

## Poll

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK | internal |
| `uid` | String, unique | 16 random bytes, base64url; the only identifier in links (FR-005) |
| `ownerId` | Int → `User`, `onDelete: Cascade` | owner account deleted ⇒ polls deleted |
| `title` | String (≤ 200) | plain text |
| `description` | String? (≤ 5,000) | plain text |
| `durationMinutes` | Int | |
| `location` | Json | copied location, same shape as event type locations |
| `bookingFields` | Json? | copied booking questions |
| `type` | `PollType`, default `GROUP` | immutable after creation |
| `visibility` | `PollVisibility`, default `EVERYONE` | |
| `access` | `PollAccess`, default `ANYONE_WITH_LINK` | |
| `status` | `PollStatus`, default `OPEN` | |
| `deadline` | DateTime? | |
| `opensAt` | DateTime? | sign-up sheets only |
| `autoFinalize` | Boolean, default false | group polls only |
| `peoplePerTime` | Int, default 1 | 1–50, sign-up sheets |
| `timesPerParticipant` | Int, default 1 | 1–10, sign-up sheets |
| `showOnBookingPage` | Boolean, default false | only valid with a source event type and `ANYONE_WITH_LINK` |
| `sourceEventTypeId` | Int? → `EventType`, `onDelete: SetNull` | where it was copied from |
| `bookingEventTypeId` | Int, unique → `EventType` | backing event type (research R2) |
| `bookingId` | Int?, unique → `Booking`, `onDelete: SetNull` | group poll result |
| `finalizedAt` | DateTime? | |
| `finalizedTimeStart` / `finalizedTimeEnd` | DateTime? | kept even if the booking row is later removed |
| `finalizingAt` | DateTime? | finalize claim (research R11) |
| `participantOrdinalSeq` | Int, default 0 | source of stable "Participant n" labels |
| `createdAt` / `updatedAt` | DateTime | |

Indexes: `uid` unique; `(ownerId, status)`; `(sourceEventTypeId, showOnBookingPage, status)`;
`bookingEventTypeId` unique.

Rules
- At least 1 and at most 10 proposed times.
- Open polls per owner ≤ `PollInstanceSettings.maxOpenPollsPerUser`, checked on create, duplicate and
  reopen.
- `autoFinalize` rejected for `SIGNUP_SHEET`; `opensAt`, `peoplePerTime`, `timesPerParticipant`
  ignored for `GROUP`.
- `showOnBookingPage` rejected unless `sourceEventTypeId` is set and `access = ANYONE_WITH_LINK`;
  cleared when access becomes `INVITED_ONLY`.
- **Accepting answers** (derived, never stored): `status = OPEN` and (`deadline` is null or in the
  future) and (`opensAt` is null or in the past).
- Deleting a poll deletes its times, participants, answers, claims, sessions, pending submissions and
  activity (cascade) and its backing event type. Bookings stay (their event type reference becomes
  null, as for any deleted event type).

State transitions

```text
OPEN ──close / deadline──▶ CLOSED ──reopen (deadline not passed or cleared)──▶ OPEN
OPEN | CLOSED ──finalize (group polls; exactly once)──▶ FINALIZED   (terminal)
```

## PollTime (proposed time)

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK | |
| `pollId` | Int → `Poll`, cascade | |
| `startTime` / `endTime` | DateTime (UTC) | `endTime > startTime` |
| `createdAt` | DateTime | |

Unique `(pollId, startTime, endTime)`. Index `(pollId, startTime)`.

Rules: removing a time deletes its answers; on a sign-up sheet a time with active claims cannot be
removed or moved. Places per time is `Poll.peoplePerTime`.

## PollParticipant

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK | never sent to participants |
| `pollId` | Int → `Poll`, cascade | |
| `ordinal` | Int | assigned from `Poll.participantOrdinalSeq` at creation; label in Anonymous mode |
| `name` | String (≤ 100) | plain text |
| `email` | String (≤ 254) | trimmed and lower-cased before storage |
| `role` | `PollParticipantRole`, default `PARTICIPANT` | changed only by `manage.setRole` |
| `linkSecretHash` | String | SHA-256 of the personal-link secret; the secret itself is not stored |
| `userId` | Int? → `User`, `onDelete: SetNull` | set when recognised via verified account email |
| `invitedAt` | DateTime? | set for rows created by invitation |
| `answeredAt` | DateTime? | null = invited, not yet answered |
| `comment` | String? (≤ 1,000) | plain text |
| `bookingResponses` | Json? | optional answers to copied booking questions (group polls) |
| `createdAt` / `updatedAt` | DateTime | |

Unique `(pollId, email)` — enforces "never two rows with the same email" under concurrency (FR-010).
Unique `(pollId, ordinal)`. Unique `(pollId, linkSecretHash)`. Index `(pollId, userId)`.

Rules
- New rows refused when the poll already has `maxParticipantsPerPoll` rows (existing rows stay
  editable).
- In `INVITED_ONLY` polls rows are created only by organizers (invite / add row).
- `email` and `role` are not writable through the participant's own save.

## PollAnswer

| Field | Type | Notes |
|-------|------|-------|
| `participantId` | Int → `PollParticipant`, cascade | |
| `pollTimeId` | Int → `PollTime`, cascade | |
| `value` | `PollAnswerValue` | |
| `updatedAt` | DateTime | |

Primary key `(participantId, pollTimeId)`. Index `(pollTimeId, value)` for totals. Used by group polls.

## PollClaim (sign-up sheets)

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK | |
| `uid` | String, unique | random; identifies the claim to its participant's browser |
| `pollId` | Int → `Poll`, cascade | |
| `pollTimeId` | Int → `PollTime`, `onDelete: Restrict` | a time with claims cannot be deleted |
| `participantId` | Int → `PollParticipant`, cascade | |
| `status` | `PollClaimStatus`, default `RESERVED` | |
| `bookingId` | Int?, unique → `Booking`, `onDelete: SetNull` | set when confirmed |
| `bookingResponses` | Json? | answers to booking questions asked when claiming |
| `failureReason` | String? | short internal code |
| `fulfilmentStartedAt` | DateTime? | lease held by the attempt that is creating the booking; a stale lease may be taken over |
| `createdAt` / `updatedAt` | DateTime | |

Indexes: `(pollTimeId, status)`, `(participantId, status)`. Partial unique index on
`(pollTimeId, participantId)` where `status IN ('RESERVED','CONFIRMED')`.

**Active claim** = `RESERVED`, or `CONFIRMED` whose booking exists and is not `CANCELLED`/`REJECTED`.

Invariants (enforced inside the reserve transaction, research R6)
- active claims per time ≤ `Poll.peoplePerTime`
- active claims per participant ≤ `Poll.timesPerParticipant`

State transitions

```text
RESERVED ──booking created──▶ CONFIRMED ──unclaim / participant removed──▶ RELEASED
RESERVED ──booking failed after retries──▶ FAILED
CONFIRMED + booking cancelled elsewhere ⇒ counted as not active (no status write required)
```

## PollParticipantSession (remembered browser)

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK | |
| `participantId` | Int → `PollParticipant`, cascade | binds the session to one poll |
| `tokenHash` | String, unique | SHA-256 of the cookie value |
| `scope` | `PollSessionScope` | `EMBED` sessions never carry management ability |
| `expiresAt` | DateTime | creation + 180 days |
| `createdAt` / `lastUsedAt` | DateTime | |

Deleted on link reset, participant removal and expiry cleanup.

## PollPendingSubmission (held answers)

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK | |
| `participantId` | Int, unique → `PollParticipant`, cascade | one live pending submission per row |
| `tokenHash` | String, unique | SHA-256 of the confirmation token |
| `payload` | Json | `name`, `answers`, `comment` (validated again when applied) |
| `expiresAt` | DateTime | creation + 24 hours |
| `createdAt` | DateTime | |

Applied only by an explicit POST from the confirmation page; deleted on apply, expiry, link reset.

## PollActivity (activity log)

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK | |
| `pollId` | Int → `Poll`, cascade | |
| `action` | `PollActivityAction` | |
| `actorType` | `PollActorType` | |
| `actorUserId` | Int? | owner actions |
| `actorParticipantId` | Int? | soft reference (no FK) so the entry survives removal |
| `actorName` | String | snapshot at the time of the action |
| `targetParticipantName` | String? | snapshot |
| `details` | Json? | small, non-sensitive (e.g. which fields changed); never secrets, links or emails of third parties |
| `createdAt` | DateTime | |

Index `(pollId, createdAt)`. Delivered only in the management view.

## PollInstanceSettings (single row)

| Field | Type | Default |
|-------|------|---------|
| `id` | Int, PK | 1 |
| `maxOpenPollsPerUser` | Int | 50 |
| `maxParticipantsPerPoll` | Int | 500 |
| `calendarCheckAllowedHosts` | String[] | empty; entries are lower-cased `host[:port]` |
| `updatedAt` / `updatedById` | DateTime / Int? | |

Lowering a limit never deletes data; it only refuses new polls, invitations and rows.

Feature flags (rows in the existing `Feature` table, enabled by default once the final slice ships): `meeting-polls`,
`meeting-polls-calendar-check`.

## PollRateLimitBucket (fallback limiter, research R8)

| Field | Type | Notes |
|-------|------|-------|
| `key` | String | hashed composite key (action + visitor/poll/participant/email hash) |
| `windowStart` | DateTime | |
| `count` | Int | incremented atomically |

Primary key `(key, windowStart)`. Rows older than a day are deleted by the nightly cleanup. No raw IP
addresses or email addresses are stored.

## Existing models touched

| Model | Change |
|-------|--------|
| `EventType` | back-relations only (`backedPoll`, `sourcedPolls`); no new columns |
| `Booking` | back-relations only (`poll`, `pollClaim`); `metadata.pollUid` / `metadata.pollBookingKind` set by the poll booking service |
| `User` | back-relations (`polls`, `pollParticipants`) |
| `Feature` | two seeded rows |
| booking-audit `context` (Zod, not a table change) | optional `pollUid`, `onBehalfOfUserUuid` |

## Requirement coverage

| Requirement | Enforced by |
|-------------|-------------|
| FR-005 unguessable link | `Poll.uid` 128-bit random |
| FR-010 one row per email | lower-casing + unique `(pollId, email)` |
| FR-011 held answers, 24 h | `PollPendingSubmission` |
| FR-012 secrets never delivered | only hashes stored |
| FR-013 reset | rotate `linkSecretHash`, delete sessions and pending |
| FR-014 per-poll, script-unreadable marker | `PollParticipantSession` + HttpOnly per-poll cookie |
| FR-026 immediate role effect | role read from `PollParticipant` on every request |
| FR-028 activity log | `PollActivity` |
| FR-032 exactly one booking | `finalizingAt` conditional update, unique `Poll.bookingId` |
| FR-038 capacity under load | row locks + counts in one transaction, partial unique index |
| FR-039 place frees on any cancellation | "active" derived from booking status |
| FR-050 admin controls | `Feature` rows + `PollInstanceSettings` |
| FR-051 rate limits everywhere | `PollRateLimitBucket` fallback |
