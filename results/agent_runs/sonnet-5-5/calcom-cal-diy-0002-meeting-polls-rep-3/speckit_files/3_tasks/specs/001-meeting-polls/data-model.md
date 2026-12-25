# Data Model: Meeting Polls

Prisma models for `packages/prisma/schema.prisma`, one additive migration. Models use `select`-only access from repositories (`packages/features/polls/repositories/`). Names follow the existing schema style. Types below are logical; exact Prisma syntax is written during implementation.

> Schema changes require approval under CLAUDE.md. None could be requested, so the change is recorded here and kept purely additive: new tables, new enums, one seeded `Feature` row, and no change to existing columns.

## Enums

| Enum | Values |
|---|---|
| `PollType` | `GROUP_POLL`, `SIGN_UP_SHEET` |
| `PollVisibility` | `EVERYONE`, `HIDDEN`, `ANONYMOUS` |
| `PollAccess` | `ANYONE_WITH_LINK`, `INVITED_ONLY` |
| `PollStatus` | `OPEN`, `FINALIZING`, `FINALIZED`, `CLOSED` |
| `PollAnswerValue` | `YES`, `IF_NEED_BE`, `NO` |
| `PollParticipantRole` | `PARTICIPANT`, `CO_ORGANIZER` |
| `PollClaimStatus` | `RESERVED`, `BOOKED` |
| `PollActivityType` | `ROW_CREATED`, `ROW_MERGED`, `ANSWERS_CHANGED`, `COMMENT_ADDED`, `COORGANIZER_ADDED`, `COORGANIZER_REMOVED`, `INVITED`, `FINALIZED`, `CLOSED`, `CLAIMED`, `UNCLAIMED` |

`FINALIZING` is internal (see research R6) and is shown to users as Open.

## Poll

| Field | Type | Notes |
|---|---|---|
| `id` | Int, PK | internal only |
| `publicId` | String, unique | 22-char random base64url; used in every URL (FR-003) |
| `ownerId` | Int → User, cascade delete | owner deletion deletes poll tree (edge case) |
| `eventTypeId` | Int? → EventType, `onDelete: SetNull` | source event type; loses only the link (edge case) |
| `bookingEventTypeId` | Int? → EventType, `onDelete: SetNull` | hidden event type created lazily for bookings (R7) |
| `title` | String, 1–200 | plain text |
| `description` | String?, ≤ 5000 | plain text |
| `durationMinutes` | Int, 5–1440 | |
| `location` | Json? | same shape as event type `locations` entry; copied from event type when applicable |
| `bookingFields` | Json? | copied booking questions (FR-005) |
| `type` | PollType | default `GROUP_POLL` |
| `visibility` | PollVisibility | default `EVERYONE` |
| `access` | PollAccess | default `ANYONE_WITH_LINK` |
| `maxPerTime` | Int? | 1–50; sign-up sheets only, default 1 (FR-004) |
| `maxPerParticipant` | Int? | 1–10; sign-up sheets only, default 1 |
| `deadline` | DateTime? | |
| `autoFinalize` | Boolean | default false; group polls only |
| `status` | PollStatus | default `OPEN` |
| `bookingId` | Int? → Booking, `onDelete: SetNull`, unique | group poll result |
| `finalizedAt` | DateTime? | metric: time to finalize |
| `deadlineReminderSentAt` | DateTime? | reminder sent once |
| `timeZone` | String | creator's zone, default for the viewer switcher only |
| `createdAt`, `updatedAt` | DateTime | |

**Indexes**: `@@index([ownerId, status])`, `@@index([eventTypeId, status, access])` (public-page lookup, FR-033), `@@index([status, deadline])` (cron sweep).

**Validation (service layer, shared Zod schemas)**
- 3–10 proposed times at all times; each end after its start (FR-001).
- `maxPerTime`/`maxPerParticipant` must be null for `GROUP_POLL`; `autoFinalize` must be false for `SIGN_UP_SHEET` (FR-004).
- Open polls per owner ≤ instance limit (FR-049), counted where `status IN (OPEN, FINALIZING)`.
- Event type with a price sets a response flag `paidEventTypeNotice` (FR-005); it doesn't block creation.

**State transitions**

```
OPEN ──finalize (group only)──▶ FINALIZING ──booking ok──▶ FINALIZED
  │                                  └──booking failed──▶ OPEN
  ├──owner/co-organizer close──────────────────────────▶ CLOSED
  └──deadline passes: sign-up sheet ───────────────────▶ CLOSED
                       group + autoFinalize + Yes votes ▶ FINALIZED
                       group + autoFinalize + no Yes ───▶ CLOSED (owner told why)
                       group, no autoFinalize ──────────▶ answers refused, status stays OPEN
```

Answers and claims are refused whenever status ≠ `OPEN` or `deadline` is in the past (FR-017, FR-041), checked on every write regardless of cron timing.

## PollTime

| Field | Type | Notes |
|---|---|---|
| `id` | Int, PK | |
| `pollId` | Int → Poll, cascade | |
| `startTime`, `endTime` | DateTime (UTC) | stored unambiguously |
| `position` | Int | display order |

**Index**: `@@index([pollId, startTime])`.

**Rules**: Removing a time after answers or claims exist requires an explicit confirm flag from the caller; claims on it are cancelled through the normal cancel path with notification (US9 scenario 6). Past times can't be claimed (FR-041) and, for group polls, can be finalized only with `allowPast: true`.

## PollParticipant

| Field | Type | Notes |
|---|---|---|
| `id` | Int, PK | |
| `pollId` | Int → Poll, cascade | |
| `name` | String, 1–100 | plain text |
| `email` | String | as entered, trimmed |
| `emailNormalized` | String | trimmed + lower-cased |
| `tokenHash` | String, unique | SHA-256 of the personal token (R3) |
| `role` | PollParticipantRole | default `PARTICIPANT` |
| `userId` | Int? → User, `onDelete: SetNull` | set for signed-in answers (FR-013) |
| `invitedAt` | DateTime? | set for invited rows |
| `comment` | String?, ≤ 2000 | plain text |
| `usedCalendarCheck` | Boolean | default false; metric only (FR-047) |
| `createdAt`, `updatedAt` | DateTime | |

**Constraints**: `@@unique([pollId, emailNormalized])` (FR-011); `@@index([pollId, role])`; `@@index([userId])`.

**Rules**
- The invited-only check compares `emailNormalized` with rows where `invitedAt IS NOT NULL` (FR-012).
- The owner's own email invited as participant, or an existing co-organizer's email, reuses the existing row and changes no role (edge case).
- Count per poll ≤ instance participant limit; new rows beyond it are refused, existing rows may still update (FR-017, US11 scenario 3).
- Only organizers (via `PollAuthorizationService`) may change `role`, `email` or another row. A change of `email` to one already on the poll is refused.
- A participant can never change their own role (FR-016).

## PollAnswer (group polls)

| Field | Type | Notes |
|---|---|---|
| `id` | Int, PK | |
| `participantId` | Int → PollParticipant, cascade | |
| `timeId` | Int → PollTime, cascade | |
| `value` | PollAnswerValue | |
| `updatedAt` | DateTime | |

**Constraint**: `@@unique([participantId, timeId])`. **Index**: `@@index([timeId, value])` (ranking and totals).

**Rules**: A save writes one answer per time (upsert in a single transaction). Ranking for auto-finalize counts `YES` only; attendee defaults include `YES` and `IF_NEED_BE`.

## PollClaim (sign-up sheets)

| Field | Type | Notes |
|---|---|---|
| `id` | Int, PK | |
| `pollId` | Int → Poll, cascade | denormalised for locking and counts |
| `timeId` | Int → PollTime, cascade | |
| `participantId` | Int → PollParticipant, cascade | |
| `status` | PollClaimStatus | `RESERVED` then `BOOKED` (R5) |
| `bookingId` | Int? → Booking, `onDelete: SetNull`, unique | set when `BOOKED` |
| `createdAt` | DateTime | used to sweep stale reservations |

**Constraint**: `@@unique([timeId, participantId])` (one claim per participant per time). **Indexes**: `@@index([timeId, status])`, `@@index([participantId, status])`, `@@index([status, createdAt])`.

**Active claim** = `RESERVED` within 2 minutes, or `BOOKED` whose booking status is not `CANCELLED`/`REJECTED`. Per-time and per-participant limits count active claims only, under the row locks described in research R5.

## PollComment

Optional split from `PollParticipant.comment` if multiple comments per person are wanted. **Decision**: not a separate table in v1. A participant has one editable comment on their row, matching the CSV shape in the spec (name, email, role, answers, comment). Comment additions are recorded in `PollActivity`.

## PollActivity

| Field | Type | Notes |
|---|---|---|
| `id` | Int, PK | |
| `pollId` | Int → Poll, cascade | |
| `type` | PollActivityType | |
| `participantName` | String? | snapshot at the time, plain text |
| `createdAt` | DateTime | |

**Index**: `@@index([pollId, createdAt])`. Contains no emails and no tokens. Shown only to organizers (FR-045).

## PollInstanceSettings (single row)

| Field | Type | Default |
|---|---|---|
| `id` | Int, PK | always 1 |
| `maxOpenPollsPerUser` | Int | 50 |
| `maxParticipantsPerPoll` | Int | 500 |
| `calendarCheckEnabled` | Boolean | true |
| `allowedInternalHosts` | String[] | `{}` (hosts or CIDR ranges) |
| `updatedAt` | DateTime | |

A missing row is read as the defaults. Cloud-metadata addresses can't be allowlisted (R10).

## Seeded Feature flag

Migration inserts `meeting-polls` (`OPERATIONAL`, `enabled = true`) with `ON CONFLICT ("slug") DO NOTHING`, following `agents/rules/data-prisma-feature-flags.md`. Add `"meeting-polls": boolean` to `AppFlags` in `packages/features/flags/config.ts`.

## Relationships

```
User 1─* Poll 1─* PollTime
              1─* PollParticipant 1─* PollAnswer *─1 PollTime
              1─* PollClaim  (→ PollTime, → PollParticipant, → Booking)
              1─* PollActivity
Poll *─0..1 EventType (source) ; Poll *─0..1 EventType (booking event type)
Poll 1─0..1 Booking (group result)
```

Existing tables get no new columns. A booking points back to its poll through `Booking.metadata.pollId` plus the `Poll.bookingId` / `PollClaim.bookingId` foreign keys; the Bookings list resolves the link from those.

## DTOs (packages/lib/dto, Zod, strict)

Per `agents/rules/data-dto-boundaries.md` these are separate from Prisma types and use string-literal unions:

- `PollSummaryDto`: owner list rows.
- `PollOrganizerViewDto`: everything, including emails, activity and (separately fetched) conflicts.
- `PollParticipantViewDto`: three variants (`EVERYONE`, `HIDDEN`, `ANONYMOUS`), each `.strict()`; none has an email field, owner-calendar field or other-row token.
- `PollPublicLinkDto`: `{ publicId, title }` for the booking-page link.
- `CalendarCheckResultDto`: `{ answers: Record<timeId, "YES"|"NO"> }` or a typed error.
