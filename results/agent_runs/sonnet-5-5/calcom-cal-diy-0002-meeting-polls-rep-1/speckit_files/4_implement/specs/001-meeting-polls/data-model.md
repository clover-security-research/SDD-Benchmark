# Data Model: Meeting Polls

Prisma models are added to `packages/prisma/schema.prisma`. Items marked **SQL** go in the migration by hand because Prisma cannot express them.

## Enums

- `PollType`: `GROUP`, `SIGNUP`
- `PollVisibility`: `EVERYONE`, `HIDDEN`, `ANONYMOUS`
- `PollAccess`: `LINK`, `INVITED`
- `PollStatus`: `OPEN`, `FINALIZING`, `FINALIZED`, `CLOSED`
- `PollAnswerValue`: `YES`, `IF_NEED_BE`, `NO`
- `PollParticipantRole`: `PARTICIPANT`, `CO_ORGANIZER`

## Poll

| Field | Type | Notes |
|---|---|---|
| id | Int, PK | |
| slug | String, unique | 128-bit random, base64url; the shareable link (FR-006) |
| ownerId | Int → User, cascade delete | owner deletion deletes poll data (edge case) |
| title | String(200) | plain text |
| description | String?(4000) | plain text |
| durationMinutes | Int | CHECK 5–1440 |
| location | Json? | copied from event type or entered |
| bookingQuestions | Json? | copied from event type; asked only for SIGNUP |
| type | PollType | |
| visibility | PollVisibility | |
| access | PollAccess | |
| status | PollStatus | default OPEN |
| deadline | DateTime? | |
| opensAt | DateTime? | SIGNUP only |
| autoFinalize | Boolean | CHECK false when type = SIGNUP |
| peoplePerTime | Int | default 1, CHECK 1–50 (SIGNUP) |
| timesPerParticipant | Int | default 1, CHECK 1–10 (SIGNUP) |
| sourceEventTypeId | Int? → EventType, SetNull | keeps its own copied settings if deleted |
| showOnBookingPage | Boolean | default false (FR-020) |
| displayOrderSeed | String | per-poll random for anonymous numbering (R4) |
| finalizedBookingId | Int? → Booking, SetNull, unique | the finalize guard |
| finalizedTimeId | Int?, finalizedAt DateTime? | |
| reminderSentAt | DateTime? | deadline reminder once-only |
| createdAt / updatedAt | DateTime | |

Indexes: `(ownerId, status)`, `(status, deadline)` for the cron sweep, and `(sourceEventTypeId, showOnBookingPage, status)`.

Validation (service level):
- GROUP needs 2–10 times and SIGNUP needs 1–100 (FR-002).
- Time counts are enforced in the service, because the count spans a relation.
- Finalized is terminal, and Closed can reopen (Assumptions).

State transitions:

```text
OPEN → CLOSED → OPEN        (organizer close / reopen)
OPEN → FINALIZING → FINALIZED   (finalize or auto-finalize; success)
FINALIZING → OPEN               (booking creation failed, or stuck > 5 min)
SIGNUP: deadline passes → CLOSED
```

## PollTime

| Field | Type | Notes |
|---|---|---|
| id | Int, PK | |
| pollId | Int → Poll, cascade | |
| startTime / endTime | DateTime (UTC) | CHECK endTime > startTime |
| outsideAvailability | Boolean | informational marker (FR-002), set at save time |

**SQL**: unique `(pollId, startTime)`. Deleting a time removes its answers, and is refused in the service when a claim or the finalized booking references it.

## PollParticipant

| Field | Type | Notes |
|---|---|---|
| id | Int, PK | |
| pollId | Int → Poll, cascade | |
| name | String(100) | plain text |
| email | String | stored trimmed |
| role | PollParticipantRole | default PARTICIPANT; changed only by owner or co-organizers (FR-011) |
| userId | Int? → User, SetNull | linked account (FR-014) |
| invited | Boolean | |
| comment | String?(2000) | |
| tokenHash | String, unique | SHA-256 of the personal-link token (R2) |
| lastRecoveryEmailAt | DateTime? | DB-level recovery-email throttle (R8) |
| createdAt / updatedAt | DateTime | |

**SQL**: unique index on `(pollId, lower(email))` (FR-009). It is the final guard against duplicates, including double-submit and concurrent creation. Creation code catches the unique violation and treats it as "already exists" (R3). The participant limit (default 500) is checked in the service inside the insert transaction.

## PollAnswer

| Field | Type | Notes |
|---|---|---|
| id | Int, PK | |
| pollId | Int → Poll, cascade | denormalised for the capacity query |
| participantId | Int → PollParticipant, cascade | |
| timeId | Int → PollTime, cascade | |
| value | PollAnswerValue? | GROUP polls |
| claimed | Boolean | SIGNUP claims; default false |
| bookingId | Int? → Booking, SetNull | the claim's booking |
| idempotencyKey | String? | R5 |
| createdAt / updatedAt | DateTime | |

**SQL**: unique `(participantId, timeId)`. Partial unique `(pollId, participantId, idempotencyKey) WHERE idempotencyKey IS NOT NULL`. CHECK that exactly one of `value` (group) or `claimed = true` (sign-up) applies. Index `(timeId) WHERE claimed` for capacity counting.

## PollActivity

| Field | Type | Notes |
|---|---|---|
| id | Int, PK | |
| pollId | Int → Poll, cascade | |
| kind | enum | ROW_CREATED, ANSWERS_CHANGED, COMMENT_ADDED, COORGANIZER_ADDED, COORGANIZER_REMOVED, FINALIZED, plus CLAIMED, UNCLAIMED, AUTO_FINALIZE_SKIPPED |
| participantName | String | snapshot, so the log stays readable after row removal |
| createdAt | DateTime | |

Visible to organizers only. Contains no emails.

## PollSettings (single row, id = 1)

`enabledOverride` is not stored, because the on/off switch is the `Feature` row `meeting-polls`.

| Field | Type | Default |
|---|---|---|
| maxOpenPollsPerUser | Int | 50 |
| maxParticipantsPerPoll | Int | 500 |
| calendarCheckEnabled | Boolean | true |
| internalCalendarHostAllowlist | String[] | empty |

Allowlist entries are lowercase hostnames, with no schemes, paths or wildcards in v1.

## Relationships

```text
User 1─* Poll 1─* PollTime
              1─* PollParticipant 1─* PollAnswer *─1 PollTime
              1─* PollActivity
Poll 0..1─1 Booking   (finalizedBookingId)
PollAnswer 0..1─1 Booking  (claim booking)
Poll *─0..1 EventType (sourceEventTypeId)
```

## Derived (not stored)

- Per-time tallies of YES, IF_NEED_BE and NO, and remaining places (`peoplePerTime` minus claimed count). Computed in one pass over the answers.
- Conflict flags and details for proposed times, computed per organizer request only (R4).
- Participant labels in anonymous polls, from `displayOrderSeed`.
