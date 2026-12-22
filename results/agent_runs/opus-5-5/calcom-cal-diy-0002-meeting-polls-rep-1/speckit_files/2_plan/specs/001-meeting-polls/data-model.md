# Data Model: Meeting Polls

**Feature**: `001-meeting-polls` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new tables live in `packages/prisma/schema.prisma` and are created in one migration (`packages/prisma/migrations/<ts>_add_meeting_polls/`), plus a separate seed migration for the `meeting-polls` feature flag (`<ts>_seed_meeting_polls_feature`). Prisma access is confined to repositories in `packages/features/polls/repositories/`. DTOs (ORM-agnostic, string-literal unions) live in `packages/features/polls/dto/` and are what services and tRPC return.

## Enums

| Enum | Values | Notes |
|------|--------|-------|
| `PollType` | `GROUP`, `SIGNUP` | |
| `PollVisibility` | `ALL`, `HIDDEN`, `ANONYMOUS` | "Everyone sees everything" / Hidden / Anonymous |
| `PollAccess` | `LINK`, `INVITED` | "Anyone with the link" / "Invited people only" |
| `PollStatus` | `OPEN`, `FINALIZING`, `FINALIZED`, `CLOSED` | `FINALIZING` is internal (R6); shown to users as Open with writes refused |
| `PollParticipantRole` | `PARTICIPANT`, `CO_ORGANIZER` | Owner is not a participant row |
| `PollAnswerValue` | `YES`, `IF_NEED_BE`, `NO` | |
| `PollClaimStatus` | `PENDING`, `CONFIRMED` | Sign-up sheets only (R7); null for group polls |
| `PollActivityType` | `PARTICIPANT_CREATED`, `ANSWERS_CHANGED`, `COMMENT_ADDED`, `CO_ORGANIZER_ADDED`, `CO_ORGANIZER_REMOVED`, `PARTICIPANT_REMOVED`, `INVITED`, `FINALIZED`, `CLOSED`, `REOPENED`, `CLAIMED`, `UNCLAIMED`, `AUTO_FINALIZE_FAILED` | FR-054 |

## Poll

| Field | Type | Rules |
|-------|------|-------|
| `id` | `Int @id @default(autoincrement())` | Internal only, never exposed publicly |
| `uid` | `String @unique` | `randomBytes(16)` base64url (22 chars); non-sequential, unguessable (FR-005) |
| `ownerId` | `Int` → `User` | `onDelete: Cascade` (owner deleted → polls deleted) |
| `title` | `String` | 1–200 chars, trimmed |
| `description` | `String?` | ≤ 5,000 chars; rendered as plain text / existing markdown-safe renderer for booking descriptions |
| `lengthInMinutes` | `Int` | 5–720 |
| `locations` | `Json` | Same schema as `EventType.locations` (`eventTypeLocations` zod) |
| `bookingFields` | `Json?` | Copied from source event type (`eventTypeBookingFields` zod); null → default name/email |
| `sourceEventTypeId` | `Int?` → `EventType` | `onDelete: SetNull` (FR edge case: keep copied data, lose link); must be owned by `ownerId` at creation (FR-002) |
| `sourceEventTypeHadPrice` | `Boolean @default(false)` | Drives FR-004 notice |
| `type` | `PollType` | Immutable after first participant answers |
| `visibility` | `PollVisibility @default(ALL)` | |
| `access` | `PollAccess @default(LINK)` | |
| `peoplePerTime` | `Int @default(1)` | 1–50, SIGNUP only |
| `timesPerParticipant` | `Int @default(1)` | 1–10, SIGNUP only |
| `deadline` | `DateTime?` | Optional; writes refused when `deadline <= now()` |
| `autoFinalize` | `Boolean @default(false)` | GROUP only, requires `deadline` |
| `showOnBookingPage` | `Boolean @default(false)` | FR-007; only meaningful with `sourceEventTypeId` |
| `status` | `PollStatus @default(OPEN)` | See state machine |
| `finalizingAt` | `DateTime?` | Set while `FINALIZING` |
| `bookingId` | `Int? @unique` → `Booking` | Group result; `onDelete: SetNull` |
| `finalizedAt` | `DateTime?` | |
| `createdAt` / `updatedAt` | `DateTime` | |

Indexes: `@@index([ownerId, status])` (list + open-poll limit), `@@index([sourceEventTypeId, status, showOnBookingPage])` (FR-040 lookup), `@@index([status, deadline])`.

## PollTime

| Field | Type | Rules |
|-------|------|-------|
| `id` | `Int @id` | |
| `pollId` | `Int` → `Poll` | `onDelete: Cascade` |
| `startTime` | `DateTime` | UTC |
| `endTime` | `DateTime` | `= startTime + poll.lengthInMinutes` (recomputed when duration changes) |

Constraints: `@@unique([pollId, startTime])`; 1–30 times per poll (service validation, FR-003). Removing a time cascades its answers (group); refused while it has `PENDING`/`CONFIRMED` claims (US10-6).

## PollParticipant

| Field | Type | Rules |
|-------|------|-------|
| `id` | `Int @id` | Never exposed to non-organizers except own row (opaque `publicId` used instead) |
| `publicId` | `String @unique` | Random, used in organizer APIs for row actions |
| `pollId` | `Int` → `Poll` | `onDelete: Cascade` |
| `name` | `String` | 1–100 chars, plain text |
| `email` | `String` | Stored `trim().toLowerCase()` (FR-012); validated with `isValidEmail` |
| `tokenHash` | `String @unique` | `sha256(token)` hex (R8) |
| `tokenEncrypted` | `String` | `symmetricEncrypt(token)`; used only for emails |
| `role` | `PollParticipantRole @default(PARTICIPANT)` | Changeable only by owner / co-organizers (FR-018/019) |
| `userId` | `Int?` → `User` | Linked account (FR-016); `onDelete: SetNull` |
| `invitedAt` | `DateTime?` | Set by invite (FR-008) |
| `comment` | `String?` | ≤ 1,000 chars, plain text |
| `pendingAnswers` | `Json?` | `{ name, comment, answers: {timeId, value}[] }` from FR-015 flow; never applied automatically |
| `pendingExpiresAt` | `DateTime?` | now + 24h |
| `lastLinkEmailAt` | `DateTime?` | DB-level email flood guard (R13) |
| `createdAt` / `updatedAt` | `DateTime` | `createdAt` defines "Participant n" ordering |

Constraints: `@@unique([pollId, email])` (FR-012 — the DB guarantees no duplicates even under races; violations map to the FR-015 path), `@@index([userId])`. Participant count per poll ≤ `PollInstanceSettings.maxParticipantsPerPoll` (service check before insert).

## PollAnswer

| Field | Type | Rules |
|-------|------|-------|
| `id` | `Int @id` | |
| `participantId` | `Int` → `PollParticipant` | `onDelete: Cascade` |
| `timeId` | `Int` → `PollTime` | `onDelete: Cascade` (group); SIGNUP deletion of a time with claims is refused before reaching DB |
| `value` | `PollAnswerValue` | SIGNUP claims are stored as `YES` |
| `claimStatus` | `PollClaimStatus?` | SIGNUP only |
| `claimedAt` | `DateTime?` | Used for stale-`PENDING` sweep |
| `bookingId` | `Int? @unique` → `Booking` | Claim booking; `onDelete: SetNull` |

Constraints: `@@unique([participantId, timeId])` (one answer per participant per time); `@@index([timeId, claimStatus])` (capacity count under lock).

## PollComment

| Field | Type | Rules |
|-------|------|-------|
| `id` | `Int @id` | |
| `pollId` | `Int` → `Poll` | Cascade |
| `participantId` | `Int?` → `PollParticipant` | Cascade; null when written by owner |
| `authorUserId` | `Int?` → `User` | Owner as author; SetNull |
| `authorName` | `String` | Snapshot for display |
| `body` | `String` | 1–1,000 chars, plain text (FR-020) |
| `createdAt` | `DateTime` | |

Visibility: comments follow the poll visibility — ALL: shown with author name; ANONYMOUS: shown with "Participant n" / "Organizer"; HIDDEN: participants see only their own comments and organizer comments.

> Note: the per-row `PollParticipant.comment` (single comment on the answer row, used in CSV export) and `PollComment` (discussion thread) are distinct. FR-020's "add a comment" maps to `PollParticipant.comment` on the row; `PollComment` backs the activity-panel discussion and organizer notes. If `/speckit-tasks` needs to cut scope, `PollComment` is the deferrable part.

## PollActivity

| Field | Type | Rules |
|-------|------|-------|
| `id` | `Int @id` | |
| `pollId` | `Int` → `Poll` | Cascade |
| `type` | `PollActivityType` | |
| `actorName` | `String` | Snapshot ("System" for auto-finalize) |
| `actorParticipantId` | `Int?` | SetNull |
| `actorUserId` | `Int?` | SetNull |
| `data` | `Json?` | e.g. `{ timeId }`, `{ bookingUid }` — never emails/tokens |
| `createdAt` | `DateTime` | `@@index([pollId, createdAt])` |

Visible to owner and co-organizers only.

## PollInstanceSettings (single row, `id = 1`)

| Field | Type | Default |
|-------|------|---------|
| `id` | `Int @id @default(1)` | |
| `maxOpenPollsPerUser` | `Int` | 50 |
| `maxParticipantsPerPoll` | `Int` | 500 |
| `calendarCheckEnabled` | `Boolean` | true |
| `calendarCheckAllowedHosts` | `String[]` | `[]` — lower-case hostnames, no scheme/port/wildcards |
| `updatedAt` | `DateTime` | |

Repository returns defaults when the row does not exist (no seed needed).

## Relations on existing models

- `User`: `polls Poll[]`, `pollParticipations PollParticipant[]` (back-relations only).
- `EventType`: `polls Poll[]` (back-relation).
- `Booking`: `poll Poll?`, `pollAnswer PollAnswer?` (back-relations only, no new columns). Booking also carries `metadata.pollUid`.
- `Feature`: seed row `meeting-polls` (enabled `true`, type `OPERATIONAL`).

## State machine — `Poll.status`

```text
           create
             │
             ▼
   ┌────── OPEN ◄─────────────── reopen (owner/co-org; open-poll limit applies)
   │        │  │                         ▲
   │ close  │  │ finalize (GROUP)        │
   │        │  ▼                         │
   │        │ FINALIZING ── booking fails / stale>10min & no booking ──► OPEN
   │        │  │
   │        │  └─ booking created ──► FINALIZED (terminal; no reopen)
   │        │
   │        └─ deadline passes: GROUP+autoFinalize → finalize (system actor) or CLOSED + owner email
   │                            otherwise → CLOSED (SIGNUP claims & bookings remain)
   ▼
 CLOSED ──────────────────────────────────────────────────────────┘
```

"Accepts participant writes" = `status = OPEN` **and** (`deadline` is null or > now). Organizers may edit rows while `CLOSED` (FR-021) but not when `FINALIZED`.

## State machine — `PollAnswer.claimStatus` (SIGNUP)

```text
(none) ──claim (locked capacity check)──► PENDING ──booking ok──► CONFIRMED ──unclaim──► (row deleted, booking cancelled)
                                            │
                                            └─booking fails / stale >10 min──► (row deleted)
```

Capacity invariant (enforced under `FOR UPDATE` on `PollTime` then `PollParticipant`):
`count(claims on time where status ∈ {PENDING, CONFIRMED}) ≤ peoplePerTime` and
`count(claims by participant where status ∈ {PENDING, CONFIRMED}) ≤ timesPerParticipant`.

If a claim's booking is cancelled outside the poll (owner cancels from Bookings), the claim is released lazily: views count only claims whose booking is not `CANCELLED`/`REJECTED`, and the row is deleted on the next write to that time.

## Validation summary (from requirements)

| Rule | Where |
|------|-------|
| 1–30 times, each `poll.lengthInMinutes` long, unique start | `PollService.validateTimes` + `@@unique` |
| Owner owns source event type | `PollService.create` via `EventTypeRepository` (FR-002) |
| Email normalisation + uniqueness | `normalizeEmail()` + `@@unique([pollId, email])` |
| Role changes only by organizers | `PollParticipantService.updateRow` actor check (FR-018) |
| Email change can't collide | unique constraint → `ErrorWithCode(PollEmailTaken)` |
| Invited-only gate | `PollAnswerService.save` (FR-017) |
| Open-poll limit on create/reopen/duplicate | `PollService` + `PollInstanceSettings` (FR-047) |
| Participant limit | `PollAnswerService`/`PollInviteService` (edge case) |
| Writes refused when closed/finalized/past deadline | `assertPollAcceptsWrites()` (FR-021) |
| Sign-up claim on started time refused | `PollClaimService` (FR-038) |
| `autoFinalize` ⇒ `type = GROUP` and `deadline` set | Zod refinement on create/update |

## DTOs (packages/features/polls/dto)

- `PollSummaryDto` — list row: `uid, title, type, status, participantCount, deadline, createdAt`.
- `PollOrganizerViewDto` — full poll, times, all participants (incl. emails, roles, `publicId`), answers, comments, activity, `conflicts` (owner: titled; co-organizer: `hasConflict` only), viewer role, booking link.
- `PollParticipantViewDto` — poll public fields, times, `totals` per time (`yes`, `ifNeedBe`, and for SIGNUP `claimed`, `capacity`), `me` (own row incl. own email, answers, comment, pendingAnswers), `others` (projection per visibility: ALL → `{name, answers, comment}`; ANONYMOUS → `{label, answers}`; HIDDEN → omitted). Never contains other emails, tokens, internal ids, owner calendar data.
- `PollAnonymousViewDto` — `PollParticipantViewDto` with `me = null`.
- `PollFinalizeResultDto` — `{ bookingUid, startTime, endTime }`.
- `CalendarCheckResultDto` — `{ ok: true, prefill: {timeId, value}[] } | { ok: false, reason: "UNREACHABLE" | "UNREADABLE", preview?: string }`.
