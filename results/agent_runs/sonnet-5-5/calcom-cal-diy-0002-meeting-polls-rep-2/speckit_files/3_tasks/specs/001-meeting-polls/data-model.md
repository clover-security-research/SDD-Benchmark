# Data Model: Meeting Polls

Prisma models in `packages/prisma/schema.prisma`. Enums are persisted as Prisma enums but exposed to the app as string-literal unions in DTOs (`packages/lib/dto`).

## Enums

| Enum | Values |
|---|---|
| `PollType` | `GROUP_POLL`, `SIGN_UP_SHEET` |
| `PollVisibility` | `EVERYONE`, `HIDDEN`, `ANONYMOUS` |
| `PollAccess` | `LINK`, `INVITED_ONLY` |
| `PollStatus` | `OPEN`, `FINALIZING`, `FINALIZED`, `CLOSED` |
| `PollParticipantRole` | `PARTICIPANT`, `COORGANIZER` |
| `PollAnswerValue` | `YES`, `IF_NEED_BE`, `NO` |
| `PollClaimStatus` | `RESERVED`, `CONFIRMED`, `RELEASED` |
| `PollActivityType` | `PARTICIPANT_CREATED`, `ANSWERS_CHANGED`, `COMMENT_ADDED`, `COORGANIZER_ADDED`, `COORGANIZER_REMOVED`, `FINALIZED`, `CLAIMED`, `UNCLAIMED`, `CLOSED`, `TIMES_CHANGED` |

`FINALIZING` is a short-lived guard state (research D9) and is shown to users as Open.

## Poll
| Field | Type | Notes |
|---|---|---|
| id | Int PK | |
| uid | String unique | 16 random bytes, base64url. This is the shareable, unguessable identifier (FR-004). |
| ownerId | Int FK User, cascade | Owner deleted → polls deleted. |
| sourceEventTypeId | Int? FK EventType, SetNull | Poll keeps copied details if the event type is deleted. |
| title | String | 1–200 chars |
| description | String? | ≤ 5000, plain text |
| durationMinutes | Int | 5–1440 |
| location | Json? | Same shape as booking `locations` entry |
| bookingFields | Json? | Copied booking questions |
| type | PollType | default GROUP_POLL |
| visibility | PollVisibility | default EVERYONE |
| access | PollAccess | default LINK |
| deadline | DateTime? | |
| autoFinalize | Boolean | default false; rejected when type = SIGN_UP_SHEET |
| peoplePerTime | Int | 1–50, default 1 (sheet only) |
| timesPerParticipant | Int | 1–10, default 1 (sheet only) |
| showOnBookingPage | Boolean | default true when sourceEventTypeId set and access = LINK; forced false for INVITED_ONLY |
| status | PollStatus | default OPEN |
| finalizedTimeId | Int? | group polls |
| bookingId | Int? FK Booking, SetNull | resulting booking (group polls) |
| reminderSentAt | DateTime? | deadline reminder idempotency |
| createdAt, updatedAt | DateTime | |

Indexes: `uid` unique; `(ownerId, status)` (open-poll limit count and list); `(sourceEventTypeId, status, showOnBookingPage)`; `(status, deadline)` (cron).

## PollTime
| Field | Type | Notes |
|---|---|---|
| id | Int PK | |
| pollId | Int FK, cascade | |
| startTime, endTime | DateTime | endTime > startTime; endTime − startTime = poll duration for proposed times |
| position | Int | display order |

Constraints: unique `(pollId, startTime)`. 3–10 times per poll (both types, FR-001) enforced in `PollService`. "Book another time" does not create a `PollTime`; it passes a start time to finalize and stores it in the booking only.

## PollParticipant
| Field | Type | Notes |
|---|---|---|
| id | Int PK | |
| pollId | Int FK, cascade | |
| name | String | 1–100 |
| email | String | stored as typed |
| emailNormalized | String | lowercase and trimmed. Unique `(pollId, emailNormalized)` gives the never-two-rows guarantee (FR-007, SC-002). |
| tokenHash | String unique | SHA-256 of the personal-link token (carries role powers) |
| sessionTokenHash | String? unique | SHA-256 of the email-matched browser token (participant-level only, research D2) |
| role | PollParticipantRole | default PARTICIPANT |
| userId | Int? FK User, SetNull | linked when a signed-in user answered |
| invitedAt | DateTime? | non-null means on the invite list |
| comment | String? | ≤ 1000, kept on the row for the CSV and a single note per person |
| createdAt, updatedAt | DateTime | |

Rules: `access = INVITED_ONLY` requires `invitedAt != null` for any save. Changing `email` to another row's `emailNormalized` is refused by the unique constraint, mapped to a friendly error. Participant count is capped by `POLLS_MAX_PARTICIPANTS`.

## PollAnswer
One table serves both poll kinds.

| Field | Type | Notes |
|---|---|---|
| id | Int PK | |
| pollTimeId | Int FK, cascade | |
| participantId | Int FK, cascade | |
| value | PollAnswerValue? | group polls only |
| claimStatus | PollClaimStatus? | sheets only |
| bookingId | Int? FK Booking, SetNull | sheet claim booking |
| createdAt, updatedAt | DateTime | |

Constraints: unique `(pollTimeId, participantId)` (one answer per cell, upsert-friendly, last write wins, spec edge case). Partial unique index on `(pollTimeId, participantId) WHERE claimStatus IN ('RESERVED','CONFIRMED')`. `RELEASED` claims are kept for history and do not count. Indexes: `(pollTimeId, claimStatus)` for remaining-place counts; `(participantId, claimStatus)` for per-person limits. Capacity and per-person limits are enforced under row locks (research D7), not by constraints alone.

## PollComment
| Field | Type | Notes |
|---|---|---|
| id | Int PK | |
| pollId | Int FK, cascade | |
| participantId | Int? FK, SetNull | null when the owner comments |
| authorUserId | Int? | owner |
| body | String | ≤ 1000, rendered escaped |
| createdAt | DateTime | |

Comments follow poll visibility: in Hidden polls participants get none from others; in Anonymous polls the author is shown as "Participant n".

## PollActivity
| Field | Type | Notes |
|---|---|---|
| id | Int PK | |
| pollId | Int FK, cascade | |
| type | PollActivityType | |
| participantId | Int? FK SetNull | |
| actorName | String | snapshot so the log survives row removal |
| data | Json? | small, e.g. `{ times: [...] }`; never emails of others |
| createdAt | DateTime | |

Visible only to owner and co-organizers. Index `(pollId, createdAt)`.

## Existing models touched
- `Booking.metadata`: additive key `pollId` (and `pollClaim: true` for sheet claims). No column change.
- `Feature`: new row `meeting-polls` (data migration).
- `User`: back-relation `polls`.
- `EventType`: back-relation `polls`; hidden helper event type (research D6) is a normal row with metadata marker.

## State transitions

```
Group poll:  OPEN ──finalize──▶ FINALIZING ──booking ok──▶ FINALIZED
                │                    └──booking fails──▶ OPEN
                ├──owner close / deadline (no auto-finalize)──▶ CLOSED
                └──deadline + auto-finalize: winner ──▶ FINALIZED ; no Yes ──▶ CLOSED (+ owner email)
Sheet:       OPEN ──owner close / deadline──▶ CLOSED   (never auto-finalizes)
Claim:       (none) ──reserve──▶ RESERVED ──booking ok──▶ CONFIRMED ──unclaim/remove──▶ RELEASED
                                   └──booking fails──▶ RELEASED
```

Answering, claiming and editing answers are allowed only in `OPEN` with `deadline` unset or in the future. Unclaim is allowed in `OPEN` or `FINALIZED`/deadline-passed states until the booked time, but not once the owner has set `CLOSED` (A9). Owner and co-organizers can always remove a claim.

## Validation rules (summary)
- Times: 3–10 per poll; no duplicates; times on an existing poll can change only with the warnings in FR-039. Removing a claimed time requires cancelling its claims first. Lowering `peoplePerTime` below current claims is refused.
- Email: `isValidEmail`, lowercased for matching, max 254.
- Open polls per owner ≤ `POLLS_MAX_OPEN_PER_USER`; participants per poll ≤ `POLLS_MAX_PARTICIPANTS`.
- Strings are stored raw and escaped on output. CSV is neutralised on export.
