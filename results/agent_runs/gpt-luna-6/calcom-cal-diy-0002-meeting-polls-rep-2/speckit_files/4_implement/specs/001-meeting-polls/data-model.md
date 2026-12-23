# Data Model: Meeting Polls

This model adds feature-owned poll state to PostgreSQL. Poll time values are stored as absolute instants (`timestamptz` through Prisma `DateTime`) and rendered in the viewer's selected zone. Only normal Cal.diy Booking records represent actual calendar commitments.

## Entities

### MeetingPoll

One group poll or sign-up sheet.

| Field | Type | Rules |
|---|---|---|
| id | cuid/string primary key | Internal identifier |
| uid | unique opaque string | Public route identifier; not an edit credential |
| ownerId | User foreign key | Required; booking organizer and deletion authority |
| eventTypeId | nullable EventType foreign key | Optional source for copied defaults and public page discovery |
| kind | enum: `GROUP`, `SIGNUP` | Immutable after creation |
| status | enum: `OPEN`, `FINALIZED`, `CLOSED` | Starts `OPEN`; terminal states reject responses and claims |
| title, description | string, nullable string | Required title; description may be empty |
| durationMinutes | positive integer | Used when organizer selects/edits proposed starts |
| location | nullable string | Copied into resulting booking |
| access | enum: `OPEN_LINK`, `INVITED_ONLY` | Invite-only requires normalized invited email match |
| visibility | enum: `EVERYONE`, `HIDDEN`, `ANONYMOUS` | Controls participant result projection only |
| deadlineAt | nullable DateTime | Once passed, no new answer or claim is accepted |
| autoFinalize | boolean | Valid only for group polls with a deadline |
| maxClaimsPerParticipant | integer | Sign-up only; 1–10 |
| createdAt, updatedAt | DateTime | Persisted lifecycle timestamps |
| finalizedAt, closedAt | nullable DateTime | Set with state transition |
| finalizedBookingId | nullable unique Booking foreign key | Group poll outcome; at most one accepted poll booking |

Constraints: at most the configured number of open polls per owner; between 3 and 10 proposed times; group polls do not have sign-up capacity settings; sign-up deadline closes without automatic booking. Duplicate copies settings/times/invites only.

### ProposedTime

An offered start and end instant.

| Field | Type | Rules |
|---|---|---|
| id | cuid/string primary key | Internal identifier |
| pollId | MeetingPoll foreign key | Cascade with poll |
| startAt, endAt | DateTime | `endAt > startAt`; duration matches the poll's configured duration |
| position | integer | Stable ordering; unique within poll |
| capacity | nullable integer | Sign-up only; 1–50 |
| createdAt | DateTime | Audit timestamp |

Constraints: unique `(pollId, position)`. For a group poll capacity is null; for a sign-up sheet capacity is set for each offered time. Sign-up capacity enforcement is transactional and does not depend on a stale UI count.

### PollParticipant

An invitee, respondent, or co-organizer. One record is the identity row that responses update.

| Field | Type | Rules |
|---|---|---|
| id | cuid/string primary key | Internal identifier |
| pollId | MeetingPoll foreign key | Required |
| userId | nullable User foreign key | Set for a recognized signed-in participant |
| name | string | Required before an answer or claim |
| email | string | Required; never included in participant-view DTOs |
| normalizedEmail | string | Trimmed and case-folded; unique with pollId |
| personalTokenDigest | nullable string | Digest of high-entropy return/co-organizer token; never store raw token |
| invited | boolean | Indicates invitation row exists |
| role | enum: `PARTICIPANT`, `CO_ORGANIZER` | Role removal revokes management capability |
| invitedAt, respondedAt | nullable DateTime | Lifecycle timestamps |
| createdAt, updatedAt | DateTime | Record timestamps |

Constraints: unique `(pollId, normalizedEmail)` and index `(pollId, role)`. An invited-only response must resolve to an invited identity. Identity matching is case-insensitive; a matching signed-in account is linked to the same row.

### PollResponse

One participant's answer for one group proposed time.

| Field | Type | Rules |
|---|---|---|
| id | cuid/string primary key | Internal identifier |
| participantId | PollParticipant foreign key | Required |
| proposedTimeId | ProposedTime foreign key | Required |
| answer | enum: `YES`, `IF_NEEDED`, `NO` | Required |
| updatedAt | DateTime | Last answer update |

Constraint: unique `(participantId, proposedTimeId)`. Responses are valid only for group polls and open polls. Hidden poll projections return only the viewer's own answers and aggregate counts; anonymous projections replace participant identities with labels.

### PollComment

Participant or organizer comment attached to a poll.

| Field | Type | Rules |
|---|---|---|
| id | cuid/string primary key | Internal identifier |
| pollId | MeetingPoll foreign key | Required |
| participantId | nullable PollParticipant foreign key | Present for participant-authored comments |
| authorUserId | nullable User foreign key | Present for signed-in owner/admin actions |
| body | string | Non-empty; validated length limit |
| createdAt, updatedAt | DateTime | Audit timestamps |
| deletedAt | nullable DateTime | Soft-delete to preserve activity context |

At least one author identity is required. Access to comment author details follows the same poll visibility rules as participant identities.

### PollClaim

Current claim for one participant and one sign-up time, linked to the booking it creates.

| Field | Type | Rules |
|---|---|---|
| id | cuid/string primary key | Internal identifier |
| participantId | PollParticipant foreign key | Required |
| proposedTimeId | ProposedTime foreign key | Required |
| bookingId | unique Booking foreign key | Required while `ACTIVE`; null when cancelled |
| status | enum: `ACTIVE`, `CANCELLED` | Claim lifecycle |
| claimedAt | DateTime | Claim time |
| cancelledAt | nullable DateTime | Set by normal booking cancellation flow |

Keep one claim row per `(participantId, proposedTimeId)` and reactivate it after a cancellation with a newly created booking. Preserve prior claim/cancellation actions in PollActivity. A transaction locks the proposed-time and participant rows in consistent order, checks active claim counts against capacity and participant limit, then writes the booking and active claim together. On unclaim, normal cancellation completes before the claim is marked cancelled and capacity is released.

### PollActivity

Append-only record of management and participant actions.

| Field | Type | Rules |
|---|---|---|
| id | cuid/string primary key | Internal identifier |
| pollId | MeetingPoll foreign key | Required |
| participantId | nullable PollParticipant foreign key | Actor when participant identity is known |
| userId | nullable User foreign key | Signed-in actor where applicable |
| action | enum | Answer change, comment create/update/delete, role grant/revoke, poll edit/close/delete/finalize, claim/cancellation, invitation, export |
| subjectType, subjectId | nullable strings | Poll entity affected by the action |
| metadata | nullable JSON | Minimal non-secret context; never raw tokens or calendar URL/body |
| createdAt | DateTime | Event time |

At least one actor identity is present for participant/organizer actions. Do not store secrets, subscription URLs, or unrelated calendar details in activity metadata.

### MeetingPollSettings

Singleton instance-level configuration managed by an administrator.

| Field | Type | Rules |
|---|---|---|
| id | fixed singleton key | Exactly one settings row per instance |
| enabled | boolean | Default true for new installs and GA upgrade |
| maxOpenPollsPerOwner | integer | Default 50; positive |
| maxParticipantsPerPoll | integer | Default 500; positive |
| calendarChecksEnabled | boolean | Default true |
| updatedAt | DateTime | Last admin change |

Every poll create, invite/participant creation, answer/claim, and calendar-check mutation verifies feature enablement and configured limits in its service; UI state is advisory.

## Relationships

- User 1—many MeetingPoll as owner; EventType 0..1—many MeetingPoll as an optional source.
- MeetingPoll 1—many ProposedTime and PollParticipant; poll may have many comments, activities, and one finalized booking.
- PollParticipant 1—many PollResponse, PollComment, PollClaim, and PollActivity entries.
- ProposedTime 1—many PollResponse and PollClaim.
- PollClaim 0..1—1 normal Booking; MeetingPoll finalizedBookingId also references a normal Booking.

## State Transitions

```text
MeetingPoll: OPEN -> FINALIZED (group poll with a selected time and one accepted booking)
MeetingPoll: OPEN -> CLOSED (owner closes, deadline passes, or auto-finalize has no Yes answers)
MeetingPoll: FINALIZED -> terminal
MeetingPoll: CLOSED -> terminal

PollClaim: absent/CANCELLED -> ACTIVE (capacity and participant limit checked atomically)
PollClaim: ACTIVE -> CANCELLED (normal booking cancellation succeeds)
```

All answer and claim writes check `status = OPEN` and the deadline inside the write transaction. Finalization atomically records the sole selected time/booking and changes state, so concurrent close/finalize/respond actions cannot create a second outcome.
