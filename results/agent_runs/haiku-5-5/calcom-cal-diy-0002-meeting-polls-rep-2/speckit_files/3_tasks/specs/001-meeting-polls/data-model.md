# Data Model: Meeting Polls

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

This is the design for the Prisma schema change in PR 1. It needs human approval (CLAUDE.md "Ask first") before it is implemented.

## Enums

| Enum | Values | Notes |
|---|---|---|
| `MeetingPollType` | `GROUP`, `SIGN_UP` | FR-002. Default `GROUP` |
| `MeetingPollVisibility` | `EVERYONE`, `HIDDEN`, `ANONYMOUS` | FR-003. Default `EVERYONE` |
| `MeetingPollAccess` | `LINK`, `INVITED_ONLY` | FR-004. Default `LINK` |
| `MeetingPollStatus` | `OPEN`, `FINALIZING`, `FINALIZED`, `CLOSED` | R5. Default `OPEN` |
| `MeetingPollRole` | `PARTICIPANT`, `CO_ORGANIZER` | FR-037. Owner is `MeetingPoll.ownerId`, not a row |
| `MeetingPollAnswerValue` | `YES`, `IF_NEED_BE`, `NO` | FR-016 |
| `MeetingPollClaimStatus` | `RESERVED`, `BOOKED` | R4. Only set for sign-up sheets |
| `MeetingPollActivityType` | `PARTICIPANT_ADDED`, `ANSWERS_CHANGED`, `COMMENT_ADDED`, `CO_ORGANIZER_ADDED`, `CO_ORGANIZER_REMOVED`, `TOKEN_REISSUED`, `CLAIMED`, `UNCLAIMED`, `FINALIZED`, `CLOSED`, `DEADLINE_CLOSED`, `AUTO_FINALIZE_SKIPPED` | FR-039 list plus operational events. `AUTO_FINALIZE_SKIPPED` covers D10 |

Eight enums in total (the list above).

## Entities

### MeetingPoll

The poll itself. Not listed anywhere on the instance (FR-030).

| Field | Type | Constraints | Source |
|---|---|---|---|
| `id` | `String` | `@id`, UUID v4 (122 random bits), used in `/poll/<id>` | FR-009, S4 |
| `ownerId` | `Int` | FK `User`, `onDelete: Cascade` | FR-032 |
| `title` | `String` | required, max 200 | FR-001 |
| `description` | `String?` | | FR-001 |
| `location` | `String?` | | FR-001 |
| `durationMinutes` | `Int` | required, > 0 | FR-001 |
| `type` | `MeetingPollType` | default `GROUP` | FR-002 |
| `visibility` | `MeetingPollVisibility` | default `EVERYONE` | FR-003 |
| `access` | `MeetingPollAccess` | default `LINK` | FR-004 |
| `status` | `MeetingPollStatus` | default `OPEN` | R5 |
| `deadline` | `DateTime?` | UTC | FR-005 |
| `autoFinalize` | `Boolean` | default `false`. Group polls only (app-enforced) | FR-006 |
| `peoplePerTime` | `Int` | default 1, used only for sign-up | FR-007 |
| `timesPerParticipant` | `Int` | default 1, used only for sign-up | FR-007 |
| `sourceEventTypeId` | `Int?` | FK `EventType`, `onDelete: SetNull` | FR-010, edge case |
| `internalEventTypeId` | `Int?` | `@unique`, FK `EventType` (hidden), `onDelete: SetNull` | R3 |
| `finalBookingId` | `Int?` | `@unique`, FK `Booking`, `onDelete: SetNull` | FR-043, D12 |
| `finalizedAt` | `DateTime?` | | FR-043 |
| `showOnBookingPage` | `Boolean` | default `false` | FR-064 |
| `createdAt` | `DateTime` | default now | |
| `updatedAt` | `DateTime` | `@updatedAt` | |

Indexes:
- `@@index([ownerId, status])`: open-poll count (FR-069), owner list.
- `@@index([status, deadline])`: deadline sweep (R7).
- `@@index([sourceEventTypeId, status, showOnBookingPage])`: booking-page link lookup (FR-064).

Deleting the owner cascades to polls. Deleting a poll does not touch `Booking` (FR-034). `finalBookingId` is `SetNull` so the booking stays.

### MeetingPollTime

A proposed time.

| Field | Type | Constraints | Source |
|---|---|---|---|
| `id` | `Int` | autoincrement `@id` | |
| `pollId` | `String` | FK `MeetingPoll`, `onDelete: Cascade` | |
| `start` | `DateTime` | UTC | FR-001 |
| `end` | `DateTime` | UTC, `end > start` (app and CHECK) | FR-001 |
| `position` | `Int` | display order | |
| `capacity` | `Int` | default 1, 1 to 50 (app-enforced; CHECK `capacity >= 1`) | FR-007 |
| `claimedCount` | `Int` | default 0. Incremented by reservations (R4). CHECK `claimedCount >= 0 AND claimedCount <= capacity` | FR-048 |
| `outsideAvailability` | `Boolean` | default `false`. Set when the owner adds a time outside availability | FR-008 |

Constraints: `@@unique([pollId, start])`. Between 2 and 10 times per poll is enforced in the service (D11).

Conflicts (FR-029) are not stored. They are computed for owners at view time from connected calendars (Assumptions, "Other reasonable defaults").

### MeetingPollParticipant

A person on a poll: an invited row, an answering row, or a co-organizer.

| Field | Type | Constraints | Source |
|---|---|---|---|
| `id` | `Int` | autoincrement `@id` | |
| `pollId` | `String` | FK `MeetingPoll`, `onDelete: Cascade` | |
| `name` | `String` | required, max 200 | FR-016 |
| `email` | `String` | stored lowercase and trimmed. `@@unique([pollId, email])` | FR-017 |
| `role` | `MeetingPollRole` | default `PARTICIPANT` | FR-037 |
| `userId` | `Int?` | FK `User`, `onDelete: SetNull`. Set when a verified account email matches | FR-020 |
| `tokenHash` | `String` | `@unique`. `sha256` of the personal token (R8) | FR-018, S3 |
| `invitedAt` | `DateTime?` | set on invite | FR-013 |
| `comment` | `String?` | | FR-021 |
| `createdAt` | `DateTime` | default now | |
| `updatedAt` | `DateTime` | `@updatedAt` | |

Invariants:
- At most one row per poll per email (DB unique, with email stored lowercase).
- The owner is not a row. Trying to add the owner as a row, or to make the owner a co-organizer, is refused (edge case).
- Sign-up limits (`timesPerParticipant`) and co-organizer rights are checked in services, never trusted from the client.
- The participant's name may change on return, but the email is the key (edge case).

### MeetingPollAnswer

One participant's answer to one time. For sign-up sheets it may also be a claim.

| Field | Type | Constraints | Source |
|---|---|---|---|
| `id` | `Int` | autoincrement `@id` | |
| `participantId` | `Int` | FK `MeetingPollParticipant`, `onDelete: Cascade` | |
| `timeId` | `Int` | FK `MeetingPollTime`, `onDelete: Cascade` | |
| `value` | `MeetingPollAnswerValue?` | Group polls always set it. Sign-up claims set `YES` | FR-016 |
| `claimStatus` | `MeetingPollClaimStatus?` | Sign-up only (R4) | FR-047 |
| `bookingId` | `Int?` | `@unique`, FK `Booking`, `onDelete: SetNull` | FR-047 |
| `updatedAt` | `DateTime` | `@updatedAt` | |

Constraints: `@@unique([participantId, timeId])`. For sign-up claims, the value is `YES` and `claimStatus` is set.

Derived values, not stored: per-time totals of Yes, If need be and No (FR-027), and the "2 of 3 left" text (FR-051). Both come from aggregate queries over `claimedCount` and answers.

### MeetingPollActivity

Log of changes shown to owners and co-organizers (FR-039).

| Field | Type | Constraints |
|---|---|---|
| `id` | `Int` | autoincrement `@id` |
| `pollId` | `String` | FK `MeetingPoll`, `onDelete: Cascade` |
| `actorParticipantId` | `Int?` | FK `MeetingPollParticipant`, `onDelete: SetNull`. Null for owner actions (owner is not a row) |
| `type` | `MeetingPollActivityType` | |
| `metadata` | `Json?` | Never contains tokens, personal links, or calendar URLs (FR-073) |
| `createdAt` | `DateTime` | default now |

Index: `@@index([pollId, createdAt])`.

Owner actions carry `actorIsOwner` in `metadata` (since the owner has no row).

## Relationships

```text
User ──< MeetingPoll ──< MeetingPollTime ──< MeetingPollAnswer >── MeetingPollParticipant >── User (optional)
                 │                                   │
                 ├──< MeetingPollParticipant         └── Booking (optional, claim)
                 ├──< MeetingPollActivity
                 ├── EventType (source, optional, SetNull)
                 ├── EventType (internal hidden, optional, unique)
                 └── Booking (final, optional, unique)
```

## State transitions

### Poll status (R5)

```text
            finalize (owner or co-organizer)
OPEN ───────────────────────────────────────► FINALIZING ──(booking ok)──► FINALIZED
 │  ▲                                              │
 │  └────────────(booking failed: revert)──────────┘
 │
 ├── close (owner or co-organizer) ─────────► CLOSED
 └── deadline passed ───► CLOSED  (sign-up)
                       ──► FINALIZING ──► FINALIZED  (group, auto-finalize on, Yes exists)
                       ──► CLOSED + owner emailed    (group, auto-finalize on, no Yes; D10)
                       ──► CLOSED                    (group, auto-finalize off)
```

- `FINALIZING → OPEN` is the only backward transition, and only on booking failure.
- `CLOSED` and `FINALIZED` refuse saves (FR-022). `CLOSED` allows no booking (FR-034).
- Delete removes the poll and its rows. It does not change any booking (FR-034, D12).

### Claim (sign-up, R4)

```text
(none) ──reserve (txn: limit check, capacity UPDATE)──► RESERVED
RESERVED ──booking ok──► BOOKED  (bookingId set)
RESERVED ──booking failed (compensate: row deleted, claimedCount-1)──► (none)
RESERVED older than 5 min ──sweep (same compensation)──► (none)
BOOKED ──unclaim (cancel through BookingCancelService, participant actor)──► (none), claimedCount-1
```

## Invariants (checked by tests)

| # | Invariant | Enforced by | Test |
|---|---|---|---|
| I1 | One row per poll per lowercase email | DB unique | Race of two invite and save calls with different casing |
| I2 | `claimedCount <= capacity` | Conditional `UPDATE` plus CHECK | Concurrent claims on capacity 1 |
| I3 | Participant claims `<= timesPerParticipant` | Row lock on participant in claim transaction | Concurrent claims by one participant |
| I4 | At most one booking per finalize | Status transition R5 plus unique `finalBookingId` | Two concurrent finalize calls |
| I5 | Deleting a poll keeps bookings | `finalBookingId` and `bookingId` are `SetNull`, no cascade to `Booking` | Delete after finalize |
| I6 | Tokens never stored in plain text | Only `tokenHash` is a column | Schema test and a grep test in CI |
| I7 | Owner is never a row | Service rule | Attempt to add owner as participant is refused |
| I8 | Times are 2 to 10 per poll | Service rule (D11) | Boundary tests |

## Migration (PR 1)

One migration `<timestamp>_meeting_polls`:

1. Create enums and the five tables with the constraints above. Add the CHECK constraints for `claimedCount` and `end > start` as raw SQL, since Prisma does not express them.
2. Seed two feature flags using the pattern in `agents/rules/data-prisma-feature-flags.md`:

```sql
INSERT INTO "Feature" ("slug", "enabled", "type", "description", "createdAt", "updatedAt")
VALUES
  ('meeting-polls', true, 'OPERATIONAL', 'Group polls and sign-up sheets', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP),
  ('meeting-polls-calendar-check', true, 'OPERATIONAL', 'Pre-fill poll answers from a calendar link', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
ON CONFLICT ("slug") DO NOTHING;
```

`ON CONFLICT DO NOTHING` means an admin's later choice is not overwritten on upgrade.

No change to the `Booking` table. The `metadata` JSON key is used as described in R12. If `bookingMetadataSchema` is strict, the Zod schema is updated in PR 1 with an optional `meetingPollId`.

## Generated code

After the schema change, `yarn prisma generate` regenerates the client types. Generated files are not edited by hand.
