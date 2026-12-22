# Data Model: Assistant Access

**Feature**: `001-assistant-access` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All new tables live in `packages/prisma/schema.prisma` and are created by one migration, `<timestamp>_add_assistant_access`. The flag seed is a separate migration, `<timestamp>_seed_assistant_access_feature` (R19). Prisma access is confined to `Prisma*Repository` classes in `packages/features/assistant-access/repositories/`. Services and routers use the DTOs in `packages/lib/dto/AssistantAccess*Dto.ts`, which use string-literal unions instead of Prisma enums (`agents/rules/data-dto-boundaries.md`).

## Enums

```prisma
enum AssistantAccessLevel {
  BOOKINGS                  @map("bookings")
  BOOKINGS_AND_AVAILABILITY @map("bookings_and_availability")
  FULL_CALENDAR             @map("full_calendar")
}

enum AssistantDelegationStatus {
  PENDING           @map("pending")            // invitation sent, nobody has claimed it
  AWAITING_APPROVAL @map("awaiting_approval")  // claimed by a non-matching account or by code; no access yet
  ACTIVE            @map("active")
  REVOKED           @map("revoked")            // principal removed the assistant
  LEFT              @map("left")               // assistant left
  EXPIRED           @map("expired")            // invitation not completed within 14 days
  CANCELLED         @map("cancelled")          // principal cancelled a pending/awaiting invitation, or it was replaced
  ENDED             @map("ended")              // ended by the system: account locked or deleted (see endedReason)
}

enum AssistantDelegationEndReason {
  ACCOUNT_LOCKED  @map("account_locked")
  ACCOUNT_DELETED @map("account_deleted")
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

enum AssistantChatAction {
  ACCEPT  @map("accept")
  DECLINE @map("decline")
}

enum AssistantNotificationKind {
  BOOKING_REQUESTED   @map("booking_requested")
  BOOKING_CANCELLED   @map("booking_cancelled")
  BOOKING_RESCHEDULED @map("booking_rescheduled")
  SAMPLE              @map("sample")
}

enum AssistantNotificationOutcome {
  SENT    @map("sent")
  FAILED  @map("failed")
  REFUSED @map("refused")   // destination policy refused
  SKIPPED @map("skipped")   // delegation no longer active, flag off, unsubscribed
}
```

Level order (used everywhere a level is compared): `BOOKINGS < BOOKINGS_AND_AVAILABILITY < FULL_CALENDAR`. Effective level = `min(delegation.level, instance.maxLevel)`.

## Entities

### AssistantDelegation

The principal–assistant relationship, including its invitation phase (spec: *Assistant Delegation*).

| Field | Type | Notes |
|-------|------|-------|
| `id` | `Int @id @default(autoincrement())` | |
| `principalId` | `Int` | FK → `User.id`, `onDelete: Cascade` |
| `assistantId` | `Int?` | FK → `User.id`, `onDelete: SetNull`. `NULL` until active; never "active" while `NULL` |
| `assistantUserUuid` | `String? @db.Uuid` | Snapshot set at activation; survives user deletion |
| `invitedEmail` | `String` | Lower-cased and trimmed |
| `level` | `AssistantAccessLevel` | Requested/granted level |
| `label` | `String? @db.VarChar(64)` | Optional, free text |
| `status` | `AssistantDelegationStatus @default(PENDING)` | |
| `endedReason` | `AssistantDelegationEndReason?` | Only with `ENDED` |
| `inviteTokenHash` | `String? @unique` | `sha256(token)`, hex. `NULL` outside `PENDING`/`AWAITING_APPROVAL` |
| `joinCodeHash` | `String? @unique` | `HMAC-SHA256(NEXTAUTH_SECRET, code)`. `NULL` outside the pending states, so uniqueness covers live invitations only |
| `joinCodeEncrypted` | `String?` | `symmetricEncrypt(code)`, shown to the principal. Cleared with `joinCodeHash` |
| `requesterId` | `Int?` | FK → `User.id`, `onDelete: SetNull`. Account awaiting approval |
| `requestedVia` | `String?` | `"link"` or `"code"`, for logs and the approval UI |
| `requestedAt` | `DateTime?` | |
| `activePairKey` | `String? @unique` | `"{principalId}:{assistantId}"` while `ACTIVE`, otherwise `NULL`. Enforces FR-019 in the DB |
| `expiresAt` | `DateTime?` | 14 days after create/resend; `NULL` once active |
| `acceptedAt` | `DateTime?` | "Assistant since" |
| `endedAt` | `DateTime?` | Revoked, left, expired, cancelled or ended |
| `lastActivityAt` | `DateTime?` | Updated (throttled to once per 5 min) on inbox, chat and acting-as actions |
| `createdAt` / `updatedAt` | `DateTime` | |

Indexes: `@@index([principalId, status])`, `@@index([assistantId, status])`, `@@index([invitedEmail, status])`, `@@index([status, expiresAt])` (expiry sweep).

Relations: one `AssistantNotificationPreference` (optional, 1:1), many `AssistantChatActionLink`.

**Validation rules** (enforced in `AssistantInvitationService` / `AssistantDelegationService`, not in the repository):
- `invitedEmail` must be a valid email (`isValidEmail`), and must not equal the principal's primary or any verified secondary email (FR-007).
- No existing `ACTIVE` delegation from this principal to a user who owns `invitedEmail` (FR-007, FR-019).
- `level` ≤ instance `maxLevel` (FR-004).
- Count of the principal's delegations with status in (`PENDING`, `AWAITING_APPROVAL`, `ACTIVE`) < instance `maxAssistantsPerPrincipal` (FR-003, A10). A replaced invitation does not count twice (it is cancelled in the same transaction).
- A second pending invitation to the same `invitedEmail` from the same principal cancels the earlier one (edge case "same person invited twice").
- `label` ≤ 64 characters, trimmed. An empty string is stored as `NULL`.

**State transitions**:

```text
             create / resend (new token+code, expiry reset)
                    │
                    ▼
   ┌──────────── PENDING ─────────────┐──── cancel / replaced ───► CANCELLED
   │                │                 │
   │ link by        │ link by other   │ expiresAt passed
   │ matching email │ account, or code│
   │                ▼                 ▼
   │        AWAITING_APPROVAL ───► EXPIRED  (expiry sweep; requester told)
   │          │      │   └── cancel ─────► CANCELLED
   │  approve │      │ reject → PENDING (new join code, same link, requester cleared)
   ▼          ▼
 ACTIVE ◄─────┘
   │  change level (stays ACTIVE)
   ├── principal removes ───────────► REVOKED
   ├── assistant leaves ────────────► LEFT
   └── either account locked/deleted ► ENDED (endedReason)
```

Every transition out of `ACTIVE` clears `activePairKey`, sets `endedAt`, cancels queued chat tasks (`referenceUid = "assistant-delegation:{id}"`) and sends the matching email (FR-016, FR-017, FR-052). Terminal states are never reopened. Re-inviting creates a new row.

### AssistantNotificationPreference

Per delegation, owned by the assistant (spec: *Assistant Notification Preferences*).

| Field | Type | Notes |
|-------|------|-------|
| `id` | `Int @id @default(autoincrement())` | |
| `delegationId` | `Int @unique` | FK → `AssistantDelegation.id`, `onDelete: Cascade` |
| `channelKind` | `AssistantChatChannelKind?` | `NULL` = no chat channel |
| `webhookUrlEncrypted` | `String?` | `symmetricEncrypt(url)`. Decrypted only for delivery and for the owning assistant's edit form (FR-040) |
| `webhookHost` | `String?` | Host only, shown to the principal (D8, FR-015) |
| `digestEnabled` | `Boolean @default(true)` | |
| `notifyOnRequest` | `Boolean @default(true)` | |
| `notifyOnCancel` | `Boolean @default(true)` | |
| `notifyOnReschedule` | `Boolean @default(true)` | |
| `updatedAt` | `DateTime @updatedAt` | |

Validation: `channelKind` and `webhookUrlEncrypted` are both set or both `NULL`. The URL must be `http(s)`, at most 2,048 characters, and pass the destination policy at save time (FR-042). The row is created with defaults when the delegation becomes `ACTIVE`.

### AssistantPrincipalSettings

Per principal (spec: *Principal Chat Privacy Setting*).

| Field | Type | Notes |
|-------|------|-------|
| `userId` | `Int @id` | FK → `User.id`, `onDelete: Cascade` |
| `includeAttendeeDetailsInChat` | `Boolean @default(true)` | FR-046, A8 |
| `updatedAt` | `DateTime @updatedAt` | |

A missing row means the defaults apply.

### AssistantChatActionLink

Spec: *Chat Action Link*. See R14.

| Field | Type | Notes |
|-------|------|-------|
| `id` | `Int @id @default(autoincrement())` | |
| `tokenHash` | `String @unique` | `sha256(token)` |
| `bookingId` | `Int` | FK → `Booking.id`, `onDelete: Cascade` |
| `delegationId` | `Int` | FK → `AssistantDelegation.id`, `onDelete: Cascade` |
| `action` | `AssistantChatAction` | |
| `expiresAt` | `DateTime` | `min(booking.startTime, createdAt + 14 days)` |
| `usedAt` | `DateTime?` | Set when a Confirm/Decline is performed through it |
| `usedById` | `Int?` | Who performed it |
| `createdAt` | `DateTime @default(now())` | |

Index: `@@index([bookingId])`. A link is **usable** only if: not expired, `usedAt IS NULL`, the referenced delegation is `ACTIVE`, the booking's current owner is that delegation's principal, and the viewer is the principal or an assistant who passes R5 at `BOOKINGS`. Cleanup deletes rows 30 days after `expiresAt`.

### AssistantAccessInstanceSettings

Singleton (spec: *Instance Assistant Access Settings*). See R12.

| Field | Type | Notes |
|-------|------|-------|
| `id` | `Int @id @default(1)` | Always 1 |
| `maxLevel` | `AssistantAccessLevel @default(FULL_CALENDAR)` | |
| `maxAssistantsPerPrincipal` | `Int @default(10)` | 1–100 |
| `allowedHostnames` | `String[]` | Lower-cased, no wildcards, ≤ 100 entries, each ≤ 253 chars |
| `allowedCidrs` | `String[]` | Parsed with `ipaddr.parseCIDR`. Only private, unique-local or CGNAT ranges are accepted. Loopback, link-local and unspecified ranges are rejected at save (FR-041). ≤ 100 entries |
| `updatedAt` | `DateTime @updatedAt` | |
| `updatedById` | `Int?` | Admin who last saved |

A missing row means the defaults apply. The migration inserts the default row.

### AssistantJoinCodeAttempt

Brute-force accounting (R10).

| Field | Type | Notes |
|-------|------|-------|
| `id` | `BigInt @id @default(autoincrement())` | |
| `userId` | `Int` | FK → `User.id`, `onDelete: Cascade` |
| `succeeded` | `Boolean` | |
| `createdAt` | `DateTime @default(now())` | |

Indexes: `@@index([userId, createdAt])`, `@@index([succeeded, createdAt])`. Rows older than 24 h are deleted by cleanup. The code itself is never stored here.

### AssistantNotificationDelivery

Delivery log (R13). Contains no URL, token or code.

| Field | Type | Notes |
|-------|------|-------|
| `id` | `BigInt @id @default(autoincrement())` | |
| `delegationId` | `Int` | FK → `AssistantDelegation.id`, `onDelete: Cascade` |
| `requestedById` | `Int?` | For `SAMPLE`: the assistant who pressed the button (rate limit) |
| `bookingId` | `Int?` | No FK (log survives booking deletion) |
| `kind` | `AssistantNotificationKind` | |
| `attempt` | `Int` | 1–3 |
| `outcome` | `AssistantNotificationOutcome` | |
| `httpStatus` | `Int?` | |
| `latencyMs` | `Int?` | |
| `errorCode` | `String? @db.VarChar(64)` | e.g. `destination_refused`, `timeout`, `redirect_limit` |
| `createdAt` | `DateTime @default(now())` | |

Indexes: `@@index([delegationId, createdAt])`, `@@index([requestedById, kind, createdAt])`. 30-day retention.

### AssistantDigestState

| Field | Type | Notes |
|-------|------|-------|
| `userId` | `Int @id` | FK → `User.id`, `onDelete: Cascade` (the assistant) |
| `lastSentLocalDate` | `String @db.Char(10)` | `YYYY-MM-DD` in the assistant's time zone |
| `updatedAt` | `DateTime @updatedAt` | |

### Changes to existing entities

| Entity | Change | Migration? |
|--------|--------|-----------|
| `User` | Back-relations only: `assistantDelegationsAsPrincipal`, `assistantDelegationsAsAssistant`, `assistantDelegationRequests`, `assistantPrincipalSettings`, `assistantDigestState`, `assistantJoinCodeAttempts` | No column change |
| `Booking` | Back-relation `assistantChatActionLinks` | No column change |
| `BookingAudit.context` (JSON) | Schema `BookingAuditContextSchema` gains optional `assistant: { delegationId: number; principalUuid: string; mode: "inbox" \| "chat" \| "acting_as" }`. `impersonatedBy` is reused for acting-as (R7) | Raw SQL in the migration: `CREATE INDEX "BookingAudit_assistant_principal_ts_idx" ON "BookingAudit" (((context->'assistant'->>'principalUuid')), "timestamp") WHERE context ? 'assistant';` |
| `Feature` | Row `assistant-access` (`enabled = false`, `OPERATIONAL`) | Seed migration |
| `EventType.bookingFields` (JSON) | Field schema gains optional `showInNotifications: boolean` (R15a) | No |
| `CalendarEvent` (TS type, `packages/types/Calendar.d.ts`) | Optional `actedBy` (R8) | No |
| `Task` | New task type `assistantChatDelivery` in `TaskPayloads` and `tasksConfig` | No |

## DTOs (`packages/lib/dto/`)

| DTO | Purpose | Notable fields |
|-----|---------|----------------|
| `AssistantAccessLevelDto` | `"BOOKINGS" \| "BOOKINGS_AND_AVAILABILITY" \| "FULL_CALENDAR"` | |
| `AssistantDelegationForPrincipalDto` | Principal's Settings → Assistants rows | `id, status, level, label, invitedEmail, assistant {id,name,email,avatarUrl}?, requester {name,email}?, joinCode?` (pending only), `expiresAt?, acceptedAt?, lastActivityAt?, chatDestinationHost: string \| null` |
| `AssistantDelegationForAssistantDto` | "People I assist" | `id, level, label, principal {id,name,avatarUrl,timeZone}, preferences` (with `webhookUrl` decrypted for the owner only) |
| `AssistantInboxRowDto` | Inbox rows | `bookingId, uid, title, startTime, endTime, status, principal {id,name,avatarUrl}, eventTypeTitle?, attendees [{name,email}]` (first 3 + count), `location?, availableActions: InboxAction[]` |
| `AssistantBusyWeekDto` | Calendar tab | `workingHours[], dateOverrides[], bookings[{start,end,title,status}], busy[{start,end}]`: busy entries never include a title |
| `ActingAsStateDto` | Banner | `principal {id,name}, level, delegationId` or `null` |
| `AssistantAccessInstanceSettingsDto` | Admin page | all settings fields |

All DTO mappers parse through Zod before returning (`agents/rules/data-dto-boundaries.md`). `webhookUrlEncrypted`, `inviteTokenHash`, `joinCodeHash` and `joinCodeEncrypted` never appear in a DTO. `joinCode` appears decrypted only in `AssistantDelegationForPrincipalDto` and only for the owning principal.
