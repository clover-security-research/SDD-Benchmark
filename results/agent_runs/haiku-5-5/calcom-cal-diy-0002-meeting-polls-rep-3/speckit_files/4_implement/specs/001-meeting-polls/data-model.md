# Data Model: Meeting Polls

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

This describes the intended Prisma models. It is not the migration. Field names follow the repo's camelCase Prisma conventions. **Schema changes require owner approval (gate G-1).**

## Entities

### MeetingPoll

| Field | Type | Notes |
|---|---|---|
| `id` | String `@id` | 128-bit random, URL-safe. The `/poll/<id>` identifier (FR-004). |
| `ownerId` | Int, FK `User` | `onDelete: Cascade` to match other user-owned data |
| `sourceEventTypeId` | Int?, FK `EventType` | Set when created from an event type (FR-003) |
| `internalEventTypeId` | Int, FK `EventType` | Hidden event type used by the normal booking path (research R-4, Complexity Tracking) |
| `title` | String | |
| `description` | String? | |
| `durationMinutes` | Int | Copied from the source event type when present |
| `location` | Json? | Same shape as `EventType.locations` |
| `bookingQuestions` | Json? | Copied from the source event type (FR-003) |
| `type` | Enum `MeetingPollType` (`GROUP`, `SIGNUP`) | Default `GROUP` (FR-013) |
| `visibility` | Enum `MeetingPollVisibility` (`EVERYONE`, `HIDDEN`, `ANONYMOUS`) | Default `EVERYONE` (FR-011) |
| `access` | Enum `MeetingPollAccess` (`ANYONE_WITH_LINK`, `INVITED_ONLY`) | Default `ANYONE_WITH_LINK` (FR-012) |
| `maxPeoplePerTime` | Int? | Sign-up only, 1–50, default 1 (FR-014) |
| `maxClaimsPerParticipant` | Int? | Sign-up only, 1–10, default 1 (FR-014) |
| `autoFinalize` | Boolean | Group only (FR-013). Default false. |
| `deadline` | DateTime? | Optional (FR-015) |
| `status` | Enum `MeetingPollStatus` (`OPEN`, `FINALIZED`, `CLOSED`) | See state machine |
| `finalizedAt` | DateTime? | |
| `autoFinalizedAt` | DateTime? | Idempotency marker for the scheduled job (research R-7) |
| `bookingId` | Int? unique, FK `Booking` | `onDelete: SetNull`. Poll deletion never deletes the booking (FR-006). |
| `createdAt`, `updatedAt` | DateTime | |

Indexes: `@@index([ownerId, status])` (owner list, open-poll cap check); `@@index([sourceEventTypeId, status])` (public-page "Vote on a time" link, FR-062); `@@index([status, deadline])` (scheduled job, partial condition in the query).

### MeetingPollTime

| Field | Type | Notes |
|---|---|---|
| `id` | Int `@id @autoincrement` | |
| `pollId` | String, FK `MeetingPoll` | `onDelete: Cascade` |
| `start` | DateTime | Must be in the future when proposed or finalized (FR-010) |
| `end` | DateTime | `end > start` |
| `claimedCount` | Int `@default(0)` | Sign-up only. Maintained by conditional updates (research R-3). |
| `isOffAvailability` | Boolean | Marked at proposal time for times outside the owner's availability (FR-002). Display only. |

Constraints: `@@unique([pollId, start])`; check `claimedCount >= 0`. Sorting: by `start` (spec Key Entities).

### MeetingPollParticipant

| Field | Type | Notes |
|---|---|---|
| `id` | Int `@id @autoincrement` | |
| `pollId` | String, FK `MeetingPoll` | `onDelete: Cascade` |
| `email` | String | Stored lowercased and trimmed (FR-021, spec edge cases) |
| `name` | String | |
| `role` | Enum `MeetingPollRole` (`PARTICIPANT`, `CO_ORGANIZER`) | FR-036 |
| `userId` | Int?, FK `User` | Set when a signed-in user answers (FR-024). `onDelete: SetNull` |
| `tokenHash` | String | SHA-256 of the personal token. Unique. Used for personal links. |
| `cookieTokenHash` | String? | SHA-256 of the "remembered browser" token. Rotated on each save from a new browser. |
| `comment` | String? | FR-025 |
| `invitedAt` | DateTime? | Set when an invitation was sent (FR-017). Null for self-registered rows. |
| `claimCount` | Int `@default(0)` | Sign-up only (FR-049). Maintained by conditional updates. |
| `createdAt`, `updatedAt` | DateTime | |

Constraints: `@@unique([pollId, email])` (FR-021, FR-018 idempotent invites, DB-enforced uniqueness under concurrent saves, edge case line 173); `@@unique([tokenHash])`; `@@index([userId])`.

### MeetingPollAnswer

| Field | Type | Notes |
|---|---|---|
| `id` | Int `@id @autoincrement` | |
| `participantId` | Int, FK `MeetingPollParticipant` | `onDelete: Cascade` |
| `timeId` | Int, FK `MeetingPollTime` | `onDelete: Cascade` |
| `value` | Enum `MeetingPollAnswerValue` (`YES`, `IF_NEED_BE`, `NO`) | Spec "Answer" entity |
| `claimBookingId` | Int? unique, FK `Booking` | Sign-up claims only. Set when the claim created a booking (spec "Claim" entity). `onDelete: SetNull`. |

Constraints: `@@unique([participantId, timeId])`; `@@index([timeId, value])` (tallies, FR-056).

### MeetingPollActivity

Activity log for FR-072: `id`, `pollId`, `participantId?`, `kind` (`ROW_CREATED`, `ANSWERS_CHANGED`, `COMMENT_ADDED`, `CO_ORGANIZER_ADDED`, `CO_ORGANIZER_REMOVED`, `FINALIZED`), `createdAt`. Owner and co-organizers only.

Note: the spec's "Invitation" entity is represented by `invitedAt` on `MeetingPollParticipant` (research R-2), so no separate table.

## Relationships

```text
User 1─* MeetingPoll (owner)
EventType 0..1─* MeetingPoll (sourceEventTypeId)
EventType 1─* MeetingPoll (internalEventTypeId, hidden)
MeetingPoll 1─* MeetingPollTime
MeetingPoll 1─* MeetingPollParticipant
MeetingPollParticipant 1─* MeetingPollAnswer *─1 MeetingPollTime
MeetingPollAnswer 0..1─1 Booking (claimBookingId)
MeetingPoll 0..1─1 Booking (bookingId)
MeetingPoll 1─* MeetingPollActivity
```

## State machine

```text
            create
              │
              ▼
          ┌───────┐   finalize (owner/co-org)        ┌────────────┐
          │ OPEN  │ ───────────────────────────────▶ │ FINALIZED  │ (terminal; bookingId set)
          └───────┘                                  └────────────┘
              │  deadline passed (request-time check, FR-015)
              │  or auto-finalize job with zero Yes (FR-053)
              ▼
          ┌────────┐
          │ CLOSED │  answers, edits, comments, claims, unclaims refused
          └────────┘
```

Rules:
- `OPEN → FINALIZED` happens once. A second finalize is refused (FR-044). The transition is a conditional update `WHERE status = 'OPEN'`.
- Deadline closure is evaluated at request time (`deadline < now`), so `status` may still read `OPEN` after the deadline. Writes check the deadline themselves. The job's `CLOSED` write is cosmetic and idempotent.
- Sign-up sheets never reach `FINALIZED` automatically (FR-054).
- Feature off (FR-067): no state changes, no deletes.

## Validation rules (from requirements)

| Rule | Source |
|---|---|
| 1 ≤ proposed times ≤ 100 | FR-002 |
| Proposed `start` in the future, `end > start` | FR-010 |
| `maxPeoplePerTime` ∈ [1, 50]; `maxClaimsPerParticipant` ∈ [1, 10] | FR-014 |
| `autoFinalize` only when `type = GROUP` | FR-013 |
| Open polls per owner ≤ `MEETING_POLLS_MAX_OPEN_PER_USER` (50) | FR-068, FR-069 |
| Participants per poll ≤ `MEETING_POLLS_MAX_PARTICIPANTS` (500) | FR-068, FR-069 |
| Email: trim, lowercase; must parse as an address | FR-021 |
| Invited-only: email must be in an invitation row (case-insensitive, trimmed) | FR-019 |
| Calendar link: http/https only after `webcal:` rewrite | FR-027 |
| Duplicate copies settings, times, invite list; never answers, comments, claims, bookings, or non-invite rows | FR-007 |

## Invariants (must be covered by tests)

1. At most one `MeetingPollParticipant` per `(pollId, lowercased email)` under concurrent saves (SC-003, edge case).
2. `MeetingPollTime.claimedCount ≤ poll.maxPeoplePerTime` at all times, including under 1,000 concurrent claims (SC-006).
3. `MeetingPollParticipant.claimCount ≤ poll.maxClaimsPerParticipant` (FR-049).
4. Exactly one `Booking` per finalize (SC-004). `MeetingPoll.bookingId` is unique.
5. A poll in `HIDDEN` or `ANONYMOUS` mode never returns another participant's name or email to a participant-role viewer (FR-055, SC-007).
6. A participant-role DTO never contains owner-calendar conflict data (FR-060, SC-008).
7. Deleting a poll leaves its `Booking` in place (FR-006).
8. Duplicate never copies answers, claims, bookings, or comments (FR-007).
