# Data Model: Meeting Polls

**Feature**: [spec.md](./spec.md) | **Decisions**: [research.md](./research.md)

All changes are additive to `packages/prisma/schema.prisma`. Reads use `select`. Only repositories in `packages/features/polls/repositories` query these tables.

## Enums

| Enum | Values |
|---|---|
| `PollType` | `GROUP`, `SIGN_UP` |
| `PollVisibility` | `EVERYONE`, `HIDDEN`, `ANONYMOUS` |
| `PollAccess` | `LINK`, `INVITED` |
| `PollStatus` | `OPEN`, `CLOSED`, `FINALIZED` |
| `PollParticipantRole` | `PARTICIPANT`, `CO_ORGANIZER` |
| `PollAnswerValue` | `YES`, `IF_NEED_BE`, `NO` |
| `PollActorType` | `OWNER`, `CO_ORGANIZER`, `PARTICIPANT`, `SYSTEM` |
| `PollActivityAction` | `POLL_CREATED`, `SETTINGS_CHANGED`, `TIMES_CHANGED`, `ROW_CREATED`, `ROW_CHANGED`, `ROW_REMOVED`, `COMMENT_CHANGED`, `INVITED`, `LINK_SENT`, `ROLE_CHANGED`, `CLAIMED`, `UNCLAIMED`, `FINALIZED`, `CLOSED`, `REOPENED` |

## Poll

| Field | Type | Rules |
|---|---|---|
| `id` | Int, PK | Internal only |
| `uid` | String, unique | Random, at least 128 bits. Used in `/poll/<uid>` |
| `ownerId` | Int → User | Cascade on delete |
| `eventTypeId` | Int? → EventType | Set null on delete. The poll keeps its copied details |
| `createdFromEventType` | Boolean | Kept for measures after the event type is deleted |
| `title` | String | 1–255 characters, required |
| `description` | String? | Plain text, up to 5,000 characters |
| `durationMinutes` | Int | 1–1440 |
| `location` | Json? | Same shape as one event type location, and organizer-defined types only |
| `bookingFields` | Json? | Copied questions, without system fields |
| `finalizeResponses` | Json? | Manager's answers. Delivered only to managers |
| `type` | PollType | Default `GROUP`. Fixed once any claim or answer exists |
| `visibility` | PollVisibility | Default `EVERYONE` |
| `access` | PollAccess | Default `LINK` |
| `opensAt` | DateTime? | Must be before `deadline` |
| `deadline` | DateTime? | Must be in the future when set |
| `autoFinalize` | Boolean | Default false. Requires `GROUP` and a deadline |
| `placesPerTime` | Int | Default 1, range 1–50 |
| `timesPerParticipant` | Int | Default 1, range 1–10 |
| `showOnBookingPage` | Boolean | Default false. Requires `LINK` and an `eventTypeId` |
| `status` | PollStatus | Default `OPEN` |
| `finalizedBookingId` | Int?, unique → Booking | Set null on delete |
| `finalizedAt` | DateTime? | |
| `finalizeSequence` | Int | Default 0. Raised on reopening, part of the booking key |
| `creationDurationMs` | Int? | For SC-001 |
| `createdAt`, `updatedAt` | DateTime | |

Indexes: `(ownerId, status)`, `(eventTypeId, showOnBookingPage, status, createdAt)`, `(status, deadline)`.

Switching to `INVITED` sets `showOnBookingPage` to false.

### States

`status` stores a manager's or the system's decision. What people may do comes from `getPollPhase(poll, now)`:

| Phase | Condition, checked in this order | Participant | Manager |
|---|---|---|---|
| `FINALIZED` | status `FINALIZED` | View | View. Reopen if the booking is no longer accepted |
| `CLOSED` | status `CLOSED` | View | Reopen, finalize, edit settings |
| `DEADLINE_PASSED` | `deadline <= now` | View | Correct rows, finalize, extend deadline |
| `NOT_OPEN_YET` | `opensAt > now` | View times, confirm address | Everything except claims |
| `OPEN` | otherwise | Answer, comment, claim | Everything |

```text
OPEN ──close / deadline task──▶ CLOSED ──reopen──▶ OPEN
OPEN | CLOSED ──finalize (GROUP only)──▶ FINALIZED
FINALIZED ──reopen, only if the booking was cancelled──▶ OPEN
```

- Reopening counts towards the open-poll limit. If the deadline has passed, the manager must set a new one or remove it.
- Reopening a finalized poll clears `finalizedBookingId` and raises `finalizeSequence`.

## PollOption (proposed time)

| Field | Type | Rules |
|---|---|---|
| `id` | Int, PK | Internal |
| `uid` | String, unique | Used in requests |
| `pollId` | Int → Poll | Cascade |
| `start`, `end` | DateTime (UTC) | `end = start + durationMinutes`. New times must be in the future |

Unique `(pollId, start)`. A group poll has 1–50 times and a sign-up sheet 1–200.

- Removing or moving an answered time needs confirmation, and deletes its answers.
- A time with active claims cannot be removed or moved, and the duration cannot change.

## PollParticipant

| Field | Type | Rules |
|---|---|---|
| `id` | Int, PK | Internal |
| `uid` | String, unique | Delivered only to managers and the participant |
| `pollId` | Int → Poll | Cascade |
| `email` | String | As entered, trimmed |
| `emailKey` | String | Lower-cased `email`. **Unique `(pollId, emailKey)`** |
| `name` | String? | Up to 255 characters. Empty for address-only invitations |
| `role` | PollParticipantRole | Default `PARTICIPANT` |
| `userId` | Int? → User | Set null. Set only for a verified matching account |
| `invitedAt` | DateTime? | On the invite list when set |
| `confirmedAt` | DateTime? | First proof of control of the address |
| `linkVersion` | Int | Default 1. Raising it cancels earlier links |
| `comment` | String? | Plain text, up to 2,000 characters |
| `answeredAt` | DateTime? | First save |
| `usedCalendarCheckAt` | DateTime? | For measures |
| `timeZone`, `locale` | String? | Used for emails and the attendee record |
| `createdAt`, `updatedAt` | DateTime | |

Indexes: `(emailKey)`, `(userId)`.

What ends earlier access:

| Event | `linkVersion` | Remembered browsers | `confirmedAt` |
|---|---|---|---|
| First confirmation of the address | unchanged | all others deleted | set |
| New personal link sent | +1 | all deleted | unchanged |
| Co-organizer role granted | +1 | all deleted | unchanged |
| Co-organizer role removed | unchanged | kept (role is read live) | unchanged |
| Email changed by a manager | +1 | all deleted | cleared |
| Row removed | row deleted | cascade | – |

## PollAnswer

`participantId`, `optionId` (composite primary key, both cascade), `value` PollAnswerValue, `updatedAt`. Index `(optionId, value)`. Used by group polls only. The service checks that both belong to the same poll. No row means "not answered".

## PollClaim

| Field | Type | Rules |
|---|---|---|
| `id` | String (uuid), PK | Part of the booking key |
| `pollId`, `optionId`, `participantId` | FK | Cascade |
| `bookingId` | Int?, unique → Booking | Set null on delete. Set in the same transaction |
| `responses` | Json? | Visible to managers and this participant |
| `createdAt` | DateTime | |
| `movedAt` | DateTime? | Set when the booking is moved to another time |
| `releasedAt` | DateTime? | Set when unclaimed, or when a cancelled claim is replaced |

Indexes: `(optionId)`, `(participantId)`, `(pollId)`. A partial unique index on `(participantId, optionId) WHERE "releasedAt" IS NULL AND "movedAt" IS NULL` is written in SQL, because Prisma cannot express it.

| Counts towards | Rule |
|---|---|
| Places at a time | `releasedAt` and `movedAt` are null, and the booking is `ACCEPTED` |
| Participant's limit | `releasedAt` is null, and the booking is `ACCEPTED`, or `CANCELLED` with `rescheduled = true` |

### Claim transaction

1. Outside the transaction: check the feature, identity, invite list, blocked emails, required questions and rate limits.
2. Begin. Lock poll `FOR SHARE`, participant `FOR UPDATE`, time `FOR UPDATE`, in that order.
3. Check the phase against the database clock and that the time is in the future.
4. If this participant already holds this time, return that claim and stop.
5. Mark this participant's cancelled claims as released, except those waiting to be rescheduled. If a waiting claim is for this same time, release it too, because the new claim replaces it. Count both limits and stop if either is reached.
6. Insert the booking with its attendee, then the claim, fulfilment row, task and activity entry. Commit.

Within one server process, claims for the same time and new participants of the same poll also queue in memory before they open a transaction, so that waiting for a lock does not use up the database connections. The locks remain the authority between processes.

Finalizing, closing, reopening and editing lock the poll `FOR UPDATE`, so they cannot overlap with a claim or save. Creating a participant also locks the poll `FOR UPDATE` in its own earlier transaction, to enforce the participant limit. Creating, duplicating and reopening polls take a transaction-level advisory lock per owner to enforce the open-poll limit.

## PollBookingFulfilment

One row per poll booking. It drives retries (research R5).

| Field | Type | Rules |
|---|---|---|
| `bookingId` | Int, PK → Booking | Cascade |
| `pollUid` | String | Copy, so it survives poll deletion |
| `actorType`, `actorUserUuid`, `actorName`, `actorEmail` | | Who acted, for booking history |
| `integrationsDoneAt`, `emailsDoneAt`, `webhooksDoneAt`, `auditDoneAt` | DateTime? | A finished step is not repeated |
| `integrationAttempts` | Int | Default 0 |
| `leaseUntil` | DateTime? | Taken atomically, for 2 minutes |

## Identity tables

**PollBrowserGrant** – a browser remembered for a participant.

| Field | Rules |
|---|---|
| `browserHash` | SHA-256 of the cookie value |
| `pollId`, `participantId` | Cascade. **Primary key `(browserHash, pollId)`** |
| `createdAt`, `expiresAt` | At most 180 days |

**PollEmailChallenge** – a one-time code.

| Field | Rules |
|---|---|
| `id` | Random uuid, returned to the browser |
| `pollId`, `browserHash`, `emailKey` | Unique together. A new code replaces the old one |
| `email` | Address as typed |
| `codeHash` | HMAC over challenge id and code |
| `attempts` | At most 5, raised atomically before comparing |
| `expiresAt` | 15 minutes |
| `consumedAt` | Set on success. A code works once |

**PollRateLimit** – `key` (hashed) and `windowStart` as primary key, `count`, `expiresAt`.

## Records and settings

**PollActivity** – `id`, `pollId` (cascade), `action`, `actorType`, `actorName`, `actorEmail`, `subjectParticipantId` (set null), `subjectName`, `data` Json, `createdAt`. Index `(pollId, createdAt)`. `data` holds changed field names and safe values, never links or codes. Claims cancelled outside the poll are added to the list when it is read, from the booking's `cancelledBy` and time.

**PollInstanceSettings** – a single row with `id = 1`:

| Field | Default |
|---|---|
| `maxOpenPollsPerUser` | 50 |
| `maxParticipantsPerPoll` | 500 |
| `calendarCheckEnabled` | true |
| `approvedCalendarHosts` | empty list of `host` or `host:port` |

Hosts are stored lower-case. Wildcards, paths, schemes and always-refused addresses are rejected on save.

**PollDailyMetric** – `(date, name)` primary key and `count`. Contains no personal data.

## Changes to existing models

| Model | Change |
|---|---|
| `Booking` | `guestListHidden Boolean @default(false)`, and relations to poll, claim and fulfilment |
| `User`, `EventType` | Relations only |
| `Feature` | Row `meeting-polls`. The first migration inserts it switched off, and the release migration switches it on |

New `Task` types: `pollBookingFulfilment`, `pollDeadline`, `pollDeadlineReminder`, `pollEmail`. Payloads contain ids only.

## Deletion and cleanup

- Deleting a poll removes all poll tables' rows and cancels its deadline tasks. Bookings stay.
- Deleting an owner removes their polls and, as today, their bookings.
- `/api/tasks/cleanup` also deletes expired grants, challenges and rate-limit rows.

## Migration notes

The migration only adds tables, one defaulted column and one flag row, so existing data is unaffected and older code keeps working. Add SQL `CHECK` constraints for the 1–50 and 1–10 ranges.
