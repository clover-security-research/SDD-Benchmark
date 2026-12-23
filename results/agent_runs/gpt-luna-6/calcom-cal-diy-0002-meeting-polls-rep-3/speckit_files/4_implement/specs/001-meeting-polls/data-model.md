# Meeting Polls Data Model

This model is a design proposal for Phase 1. Prisma names are illustrative and should be aligned with repository naming conventions during implementation. All poll-owned records are scoped by `pollId`; services must use narrow Prisma `select` shapes.

## Entities

### MeetingPollsSettings

Singleton instance-level limits and optional capability control. The master enabled state is represented by the existing global `Feature` flag `meeting-polls`.

| Field | Type | Rules |
|---|---|---|
| `id` | Int | Fixed singleton key, default 1 |
| `maxOpenPollsPerUser` | Int | Default 50; positive bounded admin setting |
| `maxParticipantsPerPoll` | Int | Default 500; positive bounded admin setting |
| `calendarComparisonEnabled` | Boolean | Default true |
| `updatedBy` | Int? | Admin user who last changed settings |
| `updatedAt` | DateTime | Updated on admin change |

Insert the default singleton row during the feature migration so upgrades and new installations begin with the same documented values. Admin procedures require an admin session.

### Poll

Represents one group poll or sign-up sheet.

| Field | Type | Rules |
|---|---|---|
| `id` | Int | Primary key |
| `uid` | String | Unique, unguessable public identifier; not an authorization credential |
| `ownerId` | Int | Required User relation; deleting the owner cascades poll data according to account deletion policy |
| `sourceEventTypeId` | Int? | Optional source link; null if source event type is deleted |
| `type` | Enum | `GROUP` or `SIGNUP` |
| `status` | Enum | `OPEN`, `FINALIZING`, `CLOSED`, or `FINALIZED` |
| `title` | String | Required, trimmed, bounded length |
| `description` | String? | Bounded length; escaped/sanitized for display |
| `durationMinutes` | Int | Positive; copied from event type when applicable |
| `location` | String? | Snapshot of location details; no payment fields |
| `bookingQuestions` | Json? | Snapshot of permitted event type questions and answers configuration |
| `organizerTimeZone` | String | Valid IANA zone used for organizer defaults |
| `accessMode` | Enum | `PUBLIC_LINK` or `INVITE_ONLY` |
| `visibility` | Enum | `EVERYONE`, `HIDDEN`, or `ANONYMOUS` |
| `deadlineAt` | DateTime? | Optional absolute instant |
| `autoFinalize` | Boolean | Only meaningful for group polls with a deadline |
| `finalizedAt` | DateTime? | Set once when a group poll creates its final booking |
| `finalBookingId` | Int? | Optional unique Booking relation for group finalization |
| `finalizationKey` | String? | Stable idempotency key allocated when finalization starts |
| `deadlineReminderSentAt` | DateTime? | Idempotency marker for the one owner deadline reminder |
| `deletedAt` | DateTime? | Null while retained; delete action removes poll response PII and leaves bookings intact with poll provenance nullable |
| `createdAt`, `updatedAt` | DateTime | Standard timestamps |

**Relationships**: Poll has 3–10 PollTimes; many PollParticipants; group PollAnswers or sign-up PollClaims; PollActivity records; zero or more poll-origin Bookings. An optional EventType is only a source snapshot, not a requirement for booking.

### PollTime

Represents one proposed time.

| Field | Type | Rules |
|---|---|---|
| `id` | Int | Primary key |
| `pollId` | Int | Required Poll relation, cascade on poll deletion |
| `startsAt` | DateTime | UTC instant |
| `endsAt` | DateTime | Must be after `startsAt`; must equal start plus poll duration |
| `position` | Int | Stable proposal order; unique within poll |
| `capacity` | Int? | Required for sign-up sheets, range 1–50; null for group polls |
| `claimedCount` | Int | Sign-up reservation counter, defaults to 0; updated under serialized claim/cancel operations |
| `createdAt` | DateTime | Creation timestamp |

**Constraints**: Unique `(pollId, position)`. Poll time count is validated as 3–10 on create/update; time rows cannot be removed while active claims or a finalized booking reference them.

### PollParticipant

Represents an invitee, answerer, or co-organizer, including invite rows prepared before the person responds.

| Field | Type | Rules |
|---|---|---|
| `id` | Int | Primary key |
| `pollId` | Int | Required Poll relation |
| `name` | String? | Required before first answer/claim; bounded and trimmed |
| `email` | String | Original address for display and delivery |
| `normalizedEmail` | String | Trimmed lowercase canonical comparison key |
| `accessTokenHash` | String? | Digest of a cryptographically random personal-link secret; never expose digest |
| `role` | Enum | `PARTICIPANT` or `CO_ORGANIZER` |
| `invitedAt` | DateTime? | Set when invited |
| `firstRespondedAt` | DateTime? | Set on first saved answer or claim |
| `lastReminderSentAt` | DateTime? | Optional idempotency marker for participant-facing mail |
| `createdAt`, `updatedAt` | DateTime | Standard timestamps |

**Constraints**: Unique `(pollId, normalizedEmail)`; unique token digest when non-null. The database constraint is authoritative for capitalization-insensitive duplicate prevention. Invited participants may exist with no name and no response yet. A poll row must not grant organizer permissions solely because of an email match; co-organizer authority requires its assigned role and personal token (or owner session).

### PollAnswer

Represents one group-poll participant's answer for one proposed time.

| Field | Type | Rules |
|---|---|---|
| `id` | Int | Primary key |
| `pollId` | Int | Required Poll relation for scoped reads |
| `pollTimeId` | Int | Required PollTime relation |
| `participantId` | Int | Required PollParticipant relation |
| `value` | Enum | `YES`, `IF_NEEDED`, or `NO` |
| `updatedAt` | DateTime | Updated on each change |

**Constraints**: Unique `(participantId, pollTimeId)` and validation that poll, participant, and time all belong together and the poll type is `GROUP`. A participant submission for an existing normalized email upserts these answer rows and never creates a second participant.

### PollClaim

Represents a sign-up claim and its booking lifecycle.

| Field | Type | Rules |
|---|---|---|
| `id` | Int | Primary key |
| `pollId` | Int | Required Poll relation |
| `pollTimeId` | Int | Required PollTime relation |
| `participantId` | Int | Required PollParticipant relation |
| `status` | Enum | `RESERVED`, `BOOKED`, or `CANCELLED` |
| `bookingId` | Int? | Unique Booking relation; required in `BOOKED` state |
| `idempotencyKey` | String | Unique request key for retries |
| `createdAt`, `updatedAt` | DateTime | Standard timestamps |

**Constraints**: Validate poll type `SIGNUP`, poll/time/participant ownership, open status, deadline, capacity, and participant claim limit in the serialized service operation. A cancelled claim does not count toward active capacity or participant limit. Re-claim after cancellation creates a new claim and booking. The reservation is released if booking creation fails.

### PollActivity

Append-only poll history for row creation, answer changes, comments, invitations, co-organizer changes, closure, and finalization.

| Field | Type | Rules |
|---|---|---|
| `id` | String/UUID | Primary key |
| `pollId` | Int | Required Poll relation |
| `participantId` | Int? | Optional affected participant; set null when participant is deleted |
| `actorParticipantId` | Int? | Optional link actor; set null after participant deletion |
| `actorUserId` | Int? | Set for owner/admin session actions when applicable |
| `type` | Enum | Finite poll activity action set |
| `details` | Json? | Minimal non-secret event details; never store personal link tokens or calendar URL/body |
| `createdAt` | DateTime | Event timestamp |

Access to activity is through the same owner/co-organizer and visibility rules as poll management. Activity records must not disclose hidden participant answers to participants.

### Booking provenance

Extend `Booking` with nullable poll provenance (`pollId`, optional `pollTimeId`/claim relation as needed) and a poll-specific `CreationSource` discriminator. Group finalization stores `Poll.finalBookingId`; a sign-up `PollClaim` points to its one Booking. Use `onDelete: SetNull` for poll references so ordinary Booking records and cancellation remain available after poll deletion. The booking continues to use existing attendee, status, calendar, cancellation, and notification fields. Poll bookings are unpaid and do not require an EventType.

## State transitions

### Poll

```text
OPEN ──owner/co-organizer closes or deadline passes──> CLOSED
OPEN ──group finalization begins──> FINALIZING ──booking succeeds──> FINALIZED
OPEN ──deadline + auto-finalization begins──> FINALIZING ──booking succeeds──> FINALIZED
```

`FINALIZING`, `CLOSED`, and `FINALIZED` reject new answers and claims. A closed sign-up poll has no winning booking. A finalized group poll has exactly one accepted poll-origin booking and no longer accepts answers. Use one stable finalization key as the Booking idempotency key; retries resume or return that booking, while a failed attempt can be retried without allocating a second booking. A close/finalize race is resolved by a conditional state transition.

### PollClaim

```text
RESERVED ──booking creation succeeds──> BOOKED ──normal cancellation succeeds──> CANCELLED
RESERVED ──booking creation fails/timeout is recovered──> CANCELLED
```

Capacity is reserved before booking creation and released only through an idempotent transition. Booking cancellation continues through the normal booking cancellation service.

## Cross-record invariants

- Every poll has 3–10 PollTimes; every time's end matches its duration.
- One participant row exists per normalized email per poll.
- Group answers are only `YES`, `IF_NEEDED`, or `NO`; group polls never create capacity claims.
- Sign-up claims never consult owner availability; each successful claim creates exactly one accepted booking and attendee.
- `claimedCount` equals active reserved/booked claims and is reconciled under the same database lock/transaction used for claim transitions.
- Invite-only access requires a matching invited email; a personal token is required to manage a row or exercise co-organizer privileges.
- Public poll serialization applies visibility filtering before returning data. Owner/co-organizer management serialization can include named rows.
- Calendar comparison input and response body are transient and are excluded from Poll, PollActivity, logs, and analytics payloads.
