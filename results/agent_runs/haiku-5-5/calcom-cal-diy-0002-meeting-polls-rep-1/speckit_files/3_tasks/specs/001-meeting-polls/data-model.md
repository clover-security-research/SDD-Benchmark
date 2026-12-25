# Data Model: Meeting Polls

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

Models are described in Prisma terms. Field names are proposals; the migration is written in the implementation step after approval (CLAUDE.md "Ask first": schema changes).

## Enums

| Enum | Values | Notes |
|------|--------|-------|
| `MeetingPollType` | `GROUP`, `SIGNUP` | FR-006. Default `GROUP`. |
| `MeetingPollVisibility` | `EVERYONE`, `HIDDEN`, `ANONYMOUS` | FR-007. Default `EVERYONE`. |
| `MeetingPollAccess` | `LINK`, `INVITED_ONLY` | FR-008. Default `LINK`. |
| `MeetingPollStatus` | `OPEN`, `FINALIZED`, `CLOSED` | Sign-up sheets use `CLOSED` at deadline (FR-056). |
| `MeetingPollAnswerValue` | `YES`, `IF_NEED_BE`, `NO` | FR-014. |
| `MeetingPollRole` | `PARTICIPANT`, `CO_ORGANIZER` | FR-032. |
| `MeetingPollClaimStatus` | `PENDING`, `CONFIRMED`, `CANCELLED` | Lifecycle in research.md section 5. |
| `MeetingPollActivityType` | `ROW_CREATED`, `ANSWERS_CHANGED`, `COMMENT_ADDED`, `CO_ORGANIZER_ADDED`, `CO_ORGANIZER_REMOVED`, `FINALIZED`, `CLAIM_ADDED`, `CLAIM_REMOVED`, `DEADLINE_CLOSED` | FR-068. Claim types are extra, for the sign-up audit trail. |

## MeetingPoll

One poll, owned by one user.

| Field | Type | Rules |
|-------|------|-------|
| `id` | Int, PK | |
| `uid` | String, unique | Public identifier in `/poll/<uid>`. Random, at least 16 characters. |
| `ownerId` | Int, FK → `User` | `onDelete: Cascade` (spec: owner deletion deletes polls). |
| `title` | String | Required. |
| `description` | String? | Optional. |
| `durationMinutes` | Int | Positive. Copied from source event type when created from one. |
| `location` | String? | Copied from source event type when created from one. |
| `type` | `MeetingPollType` | Default `GROUP`. |
| `visibility` | `MeetingPollVisibility` | Default `EVERYONE`. |
| `access` | `MeetingPollAccess` | Default `LINK`. |
| `status` | `MeetingPollStatus` | Default `OPEN`. |
| `deadline` | DateTime? | Optional (FR-009). |
| `autoFinalize` | Boolean | Default `false`. Group polls only (FR-010). Enforced in the service, not in the schema. |
| `claimsPerParticipant` | Int | Sign-up only, 1 to 10, default 1 (FR-011). |
| `sourceEventTypeId` | Int?, FK → `EventType` | `onDelete: SetNull`. Set when created from an event type. |
| `hiddenEventTypeId` | Int?, FK → `EventType`, unique | The hidden event type used to book through the normal path (research.md section 6). |
| `finalBookingId` | Int?, FK → `Booking` | Set when finalized. `onDelete: SetNull`. |
| `finalStartTime` | DateTime? | Booked time shown at the top of a finalized poll (FR-046). |
| `reminderSentAt` | DateTime? | Idempotence for the owner's deadline reminder (FR-059). |
| `createdAt`, `updatedAt` | DateTime | |

**Indexes**: `(ownerId, status)` for the owner's open-poll count (FR-064); `(status, deadline)` for the sweep.

**Validation (service layer)**:
- Group polls: 3 to 10 proposed times at creation (FR-001); the 10-time limit also applies on add (acceptance scenario US1.2).
- Sign-up sheets: `autoFinalize` must be `false` (FR-010).
- Deadline may be set on create or edit; it must be in the future when set.
- Changing `type` after answers or claims exist is refused.

**State transitions**:

```text
OPEN ──finalize (owner or co-organizer, manual)──▶ FINALIZED   (terminal)
OPEN ──deadline + auto-finalize with a Yes ──────▶ FINALIZED
OPEN ──deadline, no Yes answers / sign-up sheet ─▶ CLOSED     (owner notified for group polls)
OPEN ──instance feature turned off──▶ (links show "no longer available"; status unchanged)
```

Finalize is refused unless status is `OPEN` (FR-047). A second finalize returns a conflict error.

## MeetingPollTime

One proposed time (group poll) or one sign-up slot.

| Field | Type | Rules |
|-------|------|-------|
| `id` | Int, PK | |
| `pollId` | Int, FK → `MeetingPoll` | `onDelete: Cascade`. |
| `startTime`, `endTime` | DateTime | `endTime > startTime`. Duration equals the poll's `durationMinutes`. |
| `capacity` | Int | Sign-up only, 1 to 50, default 1 (FR-011). Group polls use 1 and ignore it. |
| `outsideAvailability` | Boolean | Computed when added (FR-004). Shown as a marker, not blocked. |

**Constraints**: unique `(pollId, startTime)`. Index on `pollId`.

**Edit rule (FR-012)**: Removing a time that has answers or claims requires the owner to confirm, and the answers are discarded. Claims on a removed sign-up time are cancelled through the normal cancellation path (edge case, US5.5 family). The service returns the count of affected answers so the UI can warn first.

## MeetingPollParticipant

A person on a poll. One row per `(pollId, email)`.

| Field | Type | Rules |
|-------|------|-------|
| `id` | Int, PK | |
| `pollId` | Int, FK → `MeetingPoll` | `onDelete: Cascade`. |
| `name` | String | Required. |
| `email` | String | Stored lowercased and trimmed (research.md section 3). |
| `role` | `MeetingPollRole` | Default `PARTICIPANT`. |
| `userId` | Int?, FK → `User` | Set when a signed-in user answers (FR-019). `onDelete: SetNull`. |
| `comment` | String? | Optional (FR-020). |
| `invitedAt` | DateTime? | Set on invitation (FR-022). Used for the INVITED_ONLY check (FR-018). |
| `accessTokenHash` | String | SHA-256 of the personal-link token. Never returned to clients. |
| `createdAt`, `updatedAt` | DateTime | |

**Constraints**: unique `(pollId, email)` (FR-015). Index on `accessTokenHash` for credential lookup.

**Role rules**: A `CO_ORGANIZER` row keeps its answers. Removing co-organizer status sets the role back to `PARTICIPANT` (FR-035).

## MeetingPollAnswer

One participant's answer for one proposed time (group poll).

| Field | Type | Rules |
|-------|------|-------|
| `id` | Int, PK | |
| `participantId` | Int, FK → `MeetingPollParticipant` | `onDelete: Cascade`. |
| `timeId` | Int, FK → `MeetingPollTime` | `onDelete: Cascade`. |
| `value` | `MeetingPollAnswerValue` | Required. |
| `updatedAt` | DateTime | Used to pick the later save in a race (edge case). |

**Constraints**: unique `(participantId, timeId)`. Index on `timeId` (per-time totals).

**Save rule (FR-014)**: A save must include a value for every time on the poll, or it is refused. The save runs in one transaction that upserts all answers and the participant row.

## MeetingPollClaim

A sign-up claim: a participant holds one slot on a sign-up time, linked to a booking.

| Field | Type | Rules |
|-------|------|-------|
| `id` | Int, PK | |
| `participantId` | Int, FK → `MeetingPollParticipant` | `onDelete: Cascade` (edge case: removed row cancels its claims through the normal path before delete). |
| `timeId` | Int, FK → `MeetingPollTime` | `onDelete: Cascade`. |
| `status` | `MeetingPollClaimStatus` | `PENDING` counts against capacity while the booking is created. |
| `bookingId` | Int?, FK → `Booking`, unique | Set on confirm. `onDelete: SetNull`. |
| `createdAt`, `updatedAt` | DateTime | |

**Constraints**: unique `(participantId, timeId)`. Index on `(timeId, status)` for capacity counts. Index on `(participantId, status)` for the per-person limit.

**Capacity rule (FR-051, FR-052)**: Count of `PENDING` plus `CONFIRMED` claims on the time must be below `capacity`, and the participant's count must be below `claimsPerParticipant`. Both checks run under row locks (research.md section 5).

## MeetingPollActivity

Audit trail for the owner and co-organizers (FR-068).

| Field | Type | Rules |
|-------|------|-------|
| `id` | Int, PK | |
| `pollId` | Int, FK → `MeetingPoll` | `onDelete: Cascade`. |
| `type` | `MeetingPollActivityType` | |
| `actorParticipantId` | Int?, FK → `MeetingPollParticipant` | Null for owner actions; owner id is in `actorUserId`. |
| `actorUserId` | Int?, FK → `User` | Set for owner actions (FR-066 uses the owner as acting user for bookings). |
| `detail` | Json? | Small, non-sensitive: time ids and counts. No emails, no tokens, no calendar links. |
| `createdAt` | DateTime | Index `(pollId, createdAt)`. |

## Relations to existing models

- `Booking.metadata` (existing JSON) stores `{ meetingPollId: <uid> }` for bookings created by finalize or claim (FR-066). No new columns on `Booking`.
- `EventType` gains no columns. The hidden event type is an ordinary row with a flag in its metadata so it is excluded from the owner's event type list and public page (research.md section 6). **Verify in implementation** how existing hidden event types are filtered and reuse that filter.
- `Feature` rows for `meeting-polls` and `meeting-polls-calendar-check` (research.md section 9).

## Retention

- Expired or closed polls are kept until the owner deletes them or the owner account is deleted (spec: owner deletion cascades).
- `PENDING` claims older than 10 minutes are removed by the sweep (research.md section 5).
- Activity rows follow their poll.
