# Meeting Polls Data Model

This is the logical model for the Prisma/PostgreSQL implementation. Store instants in UTC; render them in the viewer's selected time zone. Enforce uniqueness and capacity constraints in the database as well as in service validation.

## Entities

### Poll

An unlisted scheduling request owned by one Cal.diy user.

| Field | Meaning / validation |
|---|---|
| `id` | Primary key. |
| `slug` | Unique, opaque public identifier for the plain participant URL; generated with sufficient entropy to prevent enumeration. |
| `ownerId` | Required relation to the owner user. |
| `sourceEventTypeId` | Optional provenance relation; poll remains usable if the source event type is deleted. |
| `title`, `description`, `durationMinutes`, `location` | Snapshot of poll/booking details; duration is positive. Event type booking questions are copied as a snapshot where applicable. |
| `type` | `GROUP` or `SIGN_UP`. Immutable after publication. |
| `accessMode` | `OPEN_LINK` or `INVITED_ONLY`. |
| `visibility` | `EVERYONE`, `HIDDEN`, or `ANONYMOUS`. |
| `status` | `DRAFT`, `OPEN`, `CLOSED`, or `FINALIZED`; deadline expiry prevents writes even before a scheduled status update runs. |
| `deadline` | Optional UTC instant. Only group polls may enable automatic finalization. |
| `autoFinalize` | Boolean; only valid for a group poll with a deadline. |
| `resultingBookingId` | Optional unique relation to the single booking created by group finalization. Null for a no-Yes auto-close and before finalization. |
| `createdAt`, `updatedAt`, `closedAt`, `finalizedAt` | Lifecycle timestamps. |

**Relationships**: one poll has 3–10 `PollTime` records, participants, invitations, comments, and activity records; a group poll has at most one resulting booking. Owner open-poll and instance participant limits are checked by services against administrator settings.

**State transitions**: `DRAFT → OPEN → CLOSED` or `DRAFT → OPEN → FINALIZED`. Closing prevents new responses/claims but permits authorized result viewing. Automatic finalization closes with no booking when no proposed time has a Yes answer; otherwise it chooses the greatest Yes count, ties by earliest start, and uses the organizer confirmation/eligible attendees rules from the spec.

### PollTime

One proposed start/end interval belonging to a poll.

| Field | Meaning / validation |
|---|---|
| `id`, `pollId` | Primary key and required poll relation. |
| `position` | Stable ordering from 0 to 9; unique per poll. |
| `startAt`, `endAt` | UTC instants; end must be after start. |
| `capacity` | Sign-up capacity 1–50; unused for group polls. |
| `activeClaimCount` | Atomic reservation counter, constrained to `[0, capacity]`; maintained with claim transitions. |

No poll-wide display time zone is stored. The client sends the organizer's chosen instant when creating/editing times, and participants can select their own display zone.

### PollParticipant

One participant identity/row per normalized email in a poll. Invitations create or reuse a row.

| Field | Meaning / validation |
|---|---|
| `id`, `pollId` | Primary key and required poll relation. |
| `name`, `email` | Display name and contact email. Email is private from other participants. |
| `normalizedEmail` | `trim(email).toLowerCase()` used for matching; unique with `pollId`. Do not apply provider-specific alias transformations. |
| `userId` | Optional relation for a signed-in participant who matches their account email. |
| `role` | `PARTICIPANT` or `CO_ORGANIZER`; owner is represented by `Poll.ownerId` and cannot be demoted through participant management. |
| `personalTokenHash` | Hash of opaque personal-link token; never store the clear token. Rotate on reissue/revocation. |
| `activeClaimCount` | Atomic count used to enforce the poll's configured per-participant claim limit. |
| `createdAt`, `updatedAt`, `removedAt` | Row lifecycle; removed participants cannot answer or manage. |

**Constraints**: unique `(pollId, normalizedEmail)`; role changes and row changes create activity records. Co-organizer token permissions are checked against the current role on every request so revocation takes effect immediately.

### PollInvitation

Invitation delivery and eligibility record for a participant email.

| Field | Meaning / validation |
|---|---|
| `id`, `pollId`, `participantId` | Primary key and relations to poll and its reused/created participant row. |
| `email`, `normalizedEmail`, `name` | Address snapshot and optional invitee name; normalized value matches the participant identity. |
| `status` | `PENDING`, `SENT`, `ACCEPTED`, or `REVOKED`. |
| `createdAt`, `sentAt`, `acceptedAt` | Delivery and response timestamps. |

Invited-only access checks an active invitation for the normalized email, regardless of whether the person arrived via their personal or plain poll link. Duplication copies invite addresses/names into fresh records and issues fresh participant links, without copying answers, claims, or bookings.

### PollAnswer

One group-poll response for a participant and proposed time.

| Field | Meaning / validation |
|---|---|
| `id`, `participantId`, `pollTimeId` | Primary key and required relations. |
| `value` | `YES`, `MAYBE` (shown as the localized “If need be”), or `NO`. |
| `updatedAt` | Last change time. |

**Constraints**: unique `(participantId, pollTimeId)`; answer writes upsert this row and are valid only for a group poll that is open and before deadline.

### PollClaim

One sign-up reservation and its standard Cal.diy booking.

| Field | Meaning / validation |
|---|---|
| `id`, `participantId`, `pollTimeId` | Primary key and required relations. |
| `bookingId` | Optional unique relation to the resulting standard booking. Required when confirmed. |
| `idempotencyKey` | Unique key for retry-safe claim creation. |
| `status` | `PENDING`, `CONFIRMED`, `CANCELLED`, or `FAILED`. |
| `createdAt`, `confirmedAt`, `cancelledAt` | Claim lifecycle timestamps. |

Capacity and participant counters change in the same short transaction as claim reservation/state transition. A confirmed claim has exactly one booking. Failed booking creation releases both counters. Cancellation goes through the standard cancellation service and decrements active-claim counters; the closed/deadline state independently prevents that freed capacity from being claimed again.

### PollComment

Comment associated with a poll and participant row.

| Field | Meaning / validation |
|---|---|
| `id`, `pollId`, `participantId` | Primary key and required relations. |
| `body` | Validated bounded text; no HTML rendering without existing sanitization. |
| `createdByType`, `createdByParticipantId`, `createdByUserId` | Actor attribution for participant comments and organizer-entered comments. |
| `createdAt`, `updatedAt` | Comment lifecycle. |

### PollActivity

Append-only record of material poll actions.

| Field | Meaning / validation |
|---|---|
| `id`, `pollId` | Primary key and required poll relation. |
| `actorType`, `actorUserId`, `actorParticipantId` | Authenticated owner, co-organizer, participant, system, or administrator attribution. |
| `action` | Row creation, answer change, comment, co-organizer grant/revoke, poll close/finalization, and related management actions. |
| `targetParticipantId`, `metadata` | Optional subject and minimal structured change metadata; do not copy raw calendar URLs or secrets. |
| `createdAt` | Event timestamp. |

### MeetingPollSettings

Instance-scoped administrator policy. Seed enabled by default on new installation and upgrade; admins may change the values.

| Field | Meaning / validation |
|---|---|
| `enabled` | Whether Meeting Polls can be created/accessed. Defaults true. |
| `maxOpenPollsPerOwner` | Positive configured owner limit. |
| `maxParticipantsPerPoll` | Positive configured poll limit. |
| `calendarChecksEnabled` | Master switch for subscription and connected-calendar prefill. |
| `authorizedCalendarNetworks` | Administrator-controlled, narrowly scoped policy for permitted self-hosted destinations; never use a blanket private-network bypass. |
| `updatedAt`, `updatedByUserId` | Admin policy audit fields. |

## Cross-entity invariants

- Only open polls before their deadline accept answers or claims.
- An invited-only poll accepts only an active invited email after normalization.
- Participant-facing projections apply visibility mode before serialization and omit all other participants' email addresses in every mode.
- Group answer rows and sign-up claims are distinct; a poll type cannot use the other type's write path.
- Group finalization is serialized/idempotent and creates no more than one booking. A manual finalization permits attendee edits; automatic finalization follows the selection/tie/no-Yes rules in the specification.
- Sign-up reservation is atomic across concurrent requests; `activeClaimCount` and `PollParticipant.activeClaimCount` remain within configured limits and agree with pending/confirmed claim rows.
- Calendar URLs and raw calendar bodies are request-scoped only and are excluded from persistent models, logs, and activity metadata.
