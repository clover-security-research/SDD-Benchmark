# Data Model: Assistant Access

**Feature**: `001-assistant-access` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

All new tables live in `packages/prisma/schema.prisma`. They ship in one migration named `<timestamp>_add_assistant_access`. The flag seed goes in a separate migration, `<timestamp>_seed_assistant_access_feature`. A schema change needs reviewer sign-off under CLAUDE.md ("Ask first"), and this plan records it as the planned change. The rationale for each choice is in [research.md](./research.md).

## Enums

```prisma
enum AssistantAccessLevel {
  BOOKINGS               @map("bookings")
  BOOKINGS_AVAILABILITY  @map("bookings_availability")
  FULL                   @map("full")
}

enum AssistantDelegationStatus {
  PENDING                @map("pending")
  AWAITING_CONFIRMATION  @map("awaiting_confirmation")
  ACTIVE                 @map("active")
  REVOKED                @map("revoked")
  LEFT                   @map("left")
  EXPIRED                @map("expired")
  CANCELLED              @map("cancelled")
}

enum AssistantJoinMethod {
  LINK_MATCHED      @map("link_matched")     // verified email matched → immediate
  LINK_CONFIRMED    @map("link_confirmed")   // link + principal confirmation
  CODE_CONFIRMED    @map("code_confirmed")   // join code + principal confirmation
}

enum AssistantDelegationEndReason {
  REMOVED_BY_PRINCIPAL  @map("removed_by_principal")
  LEFT_BY_ASSISTANT     @map("left_by_assistant")
  ACCOUNT_LOCKED        @map("account_locked")
  ADMIN                 @map("admin")
}

enum AssistantChatChannelKind {
  SLACK        @map("slack")
  GOOGLE_CHAT  @map("google_chat")
  MS_TEAMS     @map("ms_teams")
  MATTERMOST   @map("mattermost")
  ROCKET_CHAT  @map("rocket_chat")
  ZULIP        @map("zulip")
  GENERIC_JSON @map("generic_json")
}

enum AssistantActivitySurface {
  INBOX       @map("inbox")
  ACTING_AS   @map("acting_as")
  CHAT_LINK   @map("chat_link")
  DIGEST_LINK @map("digest_link")
}
```

The level order is `BOOKINGS < BOOKINGS_AVAILABILITY < FULL`. The order is defined once in code (`ASSISTANT_ACCESS_LEVEL_RANK`) and never inferred from the database.

## AssistantDelegation

A grant from one principal to one assistant. One row covers the whole lifecycle, from invitation to end.

| Field | Type | Notes |
|---|---|---|
| `id` | `Int @id @default(autoincrement())` | Internal |
| `uuid` | `String @unique @default(uuid()) @db.Uuid` | Used in URLs and the client; never the int id |
| `principalId` | `Int` → `User` (`onDelete: Cascade`) | |
| `assistantId` | `Int?` → `User` (`onDelete: Cascade`) | Null until active |
| `invitedEmail` | `String` | Lower-cased and trimmed |
| `inviteTokenHash` | `String? @unique` | SHA-256 of the link token; null when not `PENDING` |
| `joinCodeLookup` | `String? @unique` | HMAC of the 6-digit code; null when not `PENDING` |
| `joinCodeEncrypted` | `String?` | `symmetricEncrypt(code)`; shown only to the principal; null when not `PENDING` |
| `requestedById` | `Int?` → `User` (`onDelete: SetNull`) | Requesting account while `AWAITING_CONFIRMATION` |
| `requestMethod` | `AssistantJoinMethod?` | `LINK_CONFIRMED` or `CODE_CONFIRMED` while awaiting |
| `joinMethod` | `AssistantJoinMethod?` | Set on activation (metrics) |
| `level` | `AssistantAccessLevel` | Granted level. The **effective** level is `min(level, settings.maxLevel)` |
| `label` | `String? @db.VarChar(60)` | Optional |
| `status` | `AssistantDelegationStatus @default(PENDING)` | |
| `expiresAt` | `DateTime` | `now + 14d` on create, resend and reject |
| `createdAt` / `updatedAt` | `DateTime` | |
| `lastSentAt` | `DateTime` | Last invite email; used for the invite rate limit |
| `acceptedAt` | `DateTime?` | |
| `endedAt` | `DateTime?` | |
| `endReason` | `AssistantDelegationEndReason?` | |
| `lastActivityAt` | `DateTime?` | Updated (throttled to once a minute) by actions |

Relations: `notificationPreference AssistantNotificationPreference?`, `actionLinks AssistantActionLink[]`, `activity AssistantActivityLog[]`.

Indexes and constraints:
- `@@index([principalId, status])` for the principal's list and the limit count.
- `@@index([assistantId, status])` for the inbox, the Act-as menu and resolution.
- `@@index([status, expiresAt])` for the expiry sweep.
- **Partial unique index, raw SQL in the migration**: `CREATE UNIQUE INDEX "AssistantDelegation_active_pair_key" ON "AssistantDelegation" ("principalId","assistantId") WHERE status = 'active';` This enforces "at most one active delegation per principal and assistant" (FR-013). Prisma cannot express partial indexes, so a schema comment points to the migration.

Validation rules (service layer, Zod at the tRPC boundary):
- `invitedEmail` must be a valid email (`isValidEmail`) and must not be any of the principal's own emails (primary or verified secondary). This blocks self-invites.
- Invitations are refused when `count(status IN (PENDING, AWAITING_CONFIRMATION, ACTIVE) AND principalId = p) >= settings.maxAssistantsPerPrincipal` (FR-003).
- Invitations are refused when `level > settings.maxLevel`. The UI only offers allowed levels; the server re-checks.
- `label` is trimmed, at most 60 characters, and plain text.
- A join is refused when the joiner is the principal, or already has an `ACTIVE` delegation from the principal (FR-013).

### State transitions

```text
                     resend (rotate token+code, expiry reset)
                    ┌─────────┐
                    ▼         │
 create ──► PENDING ──────────┘
              │  │  │  └── cancel ─────────────► CANCELLED
              │  │  └───── expiresAt < now ────► EXPIRED ── resend ──► PENDING
              │  └── link opened, verified email match ─────────────► ACTIVE
              └──── link opened by other account │ code entered ──► AWAITING_CONFIRMATION
                                                                         │      │
                                    principal confirms ──────────────────┘      │
                                           ▼                                    │
                                        ACTIVE ◄────────────────────────────────┘ (confirm)
                                           │        AWAITING_CONFIRMATION ── reject ──► PENDING (rotated)
                                           ├── principal removes / account locked / admin ──► REVOKED
                                           └── assistant leaves ─────────────────────────────► LEFT
```

Every transition is a conditional update (`updateMany where { id, status: <from> }`). When the count is 0, the caller sees "no longer available". Entering any state other than `PENDING` clears `inviteTokenHash`, `joinCodeLookup` and `joinCodeEncrypted`. Entering `REVOKED` or `LEFT` sets `endedAt` and `endReason`, and sets `revokedAt` on the delegation's open `AssistantActionLink`s, in the same transaction.

`EXPIRED` is a valid *derived* state. A `PENDING` row with `expiresAt < now` is treated as expired on read, and the daily sweep persists the status.

## AssistantNotificationPreference

The assistant's notification preferences for one delegation (1:1). It is created when the delegation becomes active, with defaults: no channel, digest off, all three events on.

| Field | Type | Notes |
|---|---|---|
| `id` | `Int @id @default(autoincrement())` | |
| `delegationId` | `Int @unique` → `AssistantDelegation` (`onDelete: Cascade`) | |
| `channelKind` | `AssistantChatChannelKind?` | Null = no chat |
| `webhookUrlEncrypted` | `String?` | `symmetricEncrypt(url)`; never returned to the principal; returned in full only to the assistant |
| `webhookHostHash` | `String?` | SHA-256 of the host, for logs and metrics without the URL |
| `notifyNewRequest` | `Boolean @default(true)` | |
| `notifyCancellation` | `Boolean @default(true)` | |
| `notifyReschedule` | `Boolean @default(true)` | |
| `digestEnabled` | `Boolean @default(false)` | |
| `lastDigestSentAt` | `DateTime?` | Digest idempotency |
| `lastSampleSentAt` | `DateTime?` | 30-second minimum gap between sample messages (works without Unkey) |
| `createdAt` / `updatedAt` | `DateTime` | |

Validation: the webhook URL must pass the destination policy (research R13) when saved; it is at most 2,048 characters. Principals see only `channelKind` (spec: webhook address visibility).

## AssistantActionLink

A one-click Accept/Decline authorisation bound to a delegation and a booking.

| Field | Type | Notes |
|---|---|---|
| `id` | `Int @id @default(autoincrement())` | |
| `tokenHash` | `String @unique` | SHA-256 of a 32-byte base64url token |
| `delegationId` | `Int` → `AssistantDelegation` (`onDelete: Cascade`) | |
| `bookingId` | `Int` → `Booking` (`onDelete: Cascade`) | |
| `surface` | `AssistantActivitySurface` | `CHAT_LINK` or `DIGEST_LINK` |
| `expiresAt` | `DateTime` | `min(createdAt + 7d, booking.startTime)` |
| `usedAt` | `DateTime?` | Single use |
| `usedAction` | `String?` | `"ACCEPT"` or `"DECLINE"` |
| `revokedAt` | `DateTime?` | Set when the delegation ends |
| `createdAt` | `DateTime` | |

Indexes: `@@index([delegationId])`, `@@index([bookingId])`, `@@index([expiresAt])` (cleanup).

A link is usable iff `usedAt IS NULL AND revokedAt IS NULL AND expiresAt > now`, **and**, re-checked at submit time, the delegation is `ACTIVE` with an effective level ≥ `BOOKINGS`, the flag is on, both users are unlocked, and the booking is still `PENDING`.

## AssistantActivityLog

The principal-facing record of everything assistants did (FR-041, SC-003).

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | Time-ordered |
| `principalId` | `Int` → `User` (`onDelete: Cascade`) | |
| `assistantId` | `Int?` → `User` (`onDelete: SetNull`) | The history keeps the row if the assistant account is deleted |
| `assistantName` | `String` | Snapshot for display after deletion |
| `delegationId` | `Int?` → `AssistantDelegation` (`onDelete: SetNull`) | |
| `surface` | `AssistantActivitySurface` | |
| `action` | `String` | Closed set in code: `BOOKING_CONFIRMED`, `BOOKING_DECLINED`, `BOOKING_CANCELLED`, `BOOKING_RESCHEDULED`, `BOOKING_RESCHEDULE_REQUESTED`, `BOOKING_GUESTS_ADDED`, `BOOKING_LOCATION_CHANGED`, `BOOKING_NO_SHOW_UPDATED`, `SCHEDULE_CREATED/UPDATED/DELETED`, `DATE_OVERRIDE_UPDATED`, `HOLIDAY_SETTINGS_UPDATED`, `TRAVEL_SCHEDULE_CREATED/DELETED`, `OOO_CREATED/UPDATED/DELETED`, `EVENT_TYPE_CREATED/UPDATED/DELETED/DUPLICATED/REORDERED`, `SELECTED_CALENDARS_UPDATED`, `ACTING_AS_STARTED`, `ACTING_AS_ENDED` |
| `entityType` | `String?` | `BOOKING`, `SCHEDULE`, `EVENT_TYPE`, `OOO`, `TRAVEL_SCHEDULE`, `SELECTED_CALENDAR`, `HOLIDAY` |
| `entityId` | `String?` | Id or uid only; never input payloads |
| `createdAt` | `DateTime @default(now())` | |

Indexes: `@@index([principalId, createdAt])` (activity view), `@@index([assistantId, createdAt])` (metrics), `@@index([createdAt])` (90-day purge).

## AssistantJoinAttempt

The DB-backed rate limiter and the attempt log (research R4, FR-012, FR-042).

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | |
| `userId` | `Int` → `User` (`onDelete: Cascade`) | Account attempting |
| `method` | `String` | `"CODE"` or `"LINK"` |
| `success` | `Boolean` | |
| `ipHash` | `String?` | `piiHasher.hash(ip)` |
| `createdAt` | `DateTime @default(now())` | |

Indexes: `@@index([userId, createdAt])`, `@@index([success, createdAt])` (instance-wide window). Rows older than 30 days are purged by the daily sweep. The table stores no codes or tokens.

## AssistantAccessSettings (instance singleton)

| Field | Type | Notes |
|---|---|---|
| `id` | `Int @id @default(1)` | Always 1 |
| `maxLevel` | `AssistantAccessLevel @default(FULL)` | |
| `maxAssistantsPerPrincipal` | `Int @default(10)` | Allowed range 1–100 |
| `allowedChatHosts` | `String[] @default([])` | Hostnames (exact) or CIDRs; ≤ 50 entries; each validated |
| `updatedAt` | `DateTime @updatedAt` | |
| `updatedById` | `Int?` → `User` (`onDelete: SetNull`) | |

A missing row means the defaults apply. Writes `upsert where { id: 1 }` (same pattern as `Deployment`).

## User (existing): relations added only

`principalDelegations AssistantDelegation[] @relation("DelegationPrincipal")`, `assistantDelegations AssistantDelegation[] @relation("DelegationAssistant")`, `requestedDelegations AssistantDelegation[] @relation("DelegationRequester")`, plus back-relations for the activity log, join attempts and settings updater. No new columns.

## Booking (existing): relation added only

`assistantActionLinks AssistantActionLink[]`. No new columns.

## Booking fields JSON (existing, `EventType.bookingFields`)

Adds the optional property `showInAssistantNotifications?: boolean` (default `false`) to the field schema in `packages/prisma/zod-utils.ts`. No SQL migration is needed.

## Booking audit context JSON (existing, `BookingAudit.context`)

`BookingAuditContextSchema` (`packages/features/booking-audit/lib/dto/types.ts`) gains optional fields. This is backward compatible:

```ts
{
  impersonatedBy?: string;            // existing — assistant uuid when ACTING_AS
  onBehalfOf?: string;                // principal uuid when INBOX / CHAT_LINK / DIGEST_LINK
  assistantDelegationId?: string;     // delegation uuid
  assistantSurface?: "INBOX" | "ACTING_AS" | "CHAT_LINK" | "DIGEST_LINK";
}
```

## CalendarEvent (existing type, `packages/types/Calendar.d.ts`)

Adds the optional `assistantActor?: { assistantName: string; principalName: string }`. Email templates use it to render the "‹Action› by ‹assistant› on behalf of ‹principal›" line (research R11).

## Application DTOs (`packages/lib/dto/`)

These are string-literal unions, so they stay ORM-agnostic, following the DTO rule.

- `AssistantAccessLevelDto = "BOOKINGS" | "BOOKINGS_AVAILABILITY" | "FULL"`
- `AssistantDelegationForPrincipalDto`: `{ uuid, status, assistant: {name, email, avatarUrl} | null, invitedEmail, requestedBy: {name, email} | null, level, effectiveLevel, label, joinCode: string | null /* only for PENDING */, expiresAt, acceptedAt, lastActivityAt, channelKind }`
- `AssistantDelegationForAssistantDto`: `{ uuid, principal: {id, name, avatarUrl, timeZone}, effectiveLevel, label, acceptedAt, notification: { channelKind, webhookUrl /* full, own only */, notify*, digestEnabled } }`
- `AssistantInboxRowDto`: `{ bookingUid, principal: {id, name, avatarUrl}, title, startTime, endTime, status, attendees: [{name, email}], location, eventType: {title, slug} | null, allowedActions: InboxActionDto[] }`
- `FreeBusyBlockDto`: `{ start, end, source: "CALENDAR" | "BOOKING", title?: string /* BOOKING only */ }`
- `ActingAsContextDto`: `{ delegationUuid, principal: {name, avatarUrl}, effectiveLevel }`
- `AssistantActivityEntryDto`: `{ id, createdAt, assistantName, surface, action, entityType, entityId, bookingTitle? }`

None of these DTOs carries `credential.key`, tokens, join codes (except `joinCode` to the principal), or another user's webhook URL.
