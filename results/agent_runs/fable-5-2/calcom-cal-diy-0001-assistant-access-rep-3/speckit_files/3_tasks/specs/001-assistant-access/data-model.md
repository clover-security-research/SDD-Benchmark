# Phase 1 Data Model: Assistant Access

**Feature**: `001-assistant-access` | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All tables are new, in `packages/prisma/schema.prisma`, with one migration for the tables and one for seeding the feature switch. Existing tables change only where listed under "Changes to existing models". Field types are given in Prisma terms; this is a design, not the final schema text.

## Enums

| Enum | Values | Notes |
|------|--------|-------|
| `AssistantAccessLevel` | `BOOKINGS`, `BOOKINGS_AVAILABILITY`, `FULL` | Ordered; a rule's minimum level is satisfied by that level or a higher one. |
| `AssistantDelegationStatus` | `PENDING`, `AWAITING_APPROVAL`, `ACTIVE`, `ENDED`, `EXPIRED`, `CANCELLED` | |
| `AssistantDelegationEndReason` | `REMOVED_BY_PRINCIPAL`, `LEFT_BY_ASSISTANT`, `ACCOUNT_LOCKED` | Account deletion removes the row by cascade. |
| `AssistantJoinMethod` | `LINK`, `CODE` | For FR-052. |
| `AssistantChatProduct` | `SLACK`, `GOOGLE_CHAT`, `MS_TEAMS`, `MATTERMOST`, `ROCKET_CHAT`, `ZULIP`, `GENERIC` | |
| `AssistantActionLinkAction` | `ACCEPT`, `DECLINE` | |
| `AssistantActionLinkChannel` | `CHAT`, `DIGEST` | |
| `AssistantAccessRoute` | `INBOX`, `ACTING_AS`, `CHAT_LINK`, `DIGEST_LINK` | |
| `AssistantAccessEventType` | `INVITED`, `INVITE_RESENT`, `INVITE_CANCELLED`, `JOIN_REQUESTED`, `JOIN_APPROVED`, `JOIN_DECLINED`, `ACTIVATED`, `LEVEL_CHANGED`, `ENDED`, `ACTING_AS_STARTED`, `ACTING_AS_STOPPED`, `ACTION`, `NOTIFICATION_DELIVERY` | |

Spec state names map as: pending → `PENDING`; awaiting principal approval → `AWAITING_APPROVAL`; active → `ACTIVE`; removed by principal → `ENDED` + `REMOVED_BY_PRINCIPAL`; left by assistant → `ENDED` + `LEFT_BY_ASSISTANT`; expired → `EXPIRED`.

## AssistantDelegation

One principal's grant to one assistant, including its invitation phase.

| Field | Type | Notes |
|-------|------|-------|
| `id` | `String @id @default(uuid())` | |
| `principalId` | `Int` → `User`, `onDelete: Cascade` | |
| `assistantId` | `Int?` → `User`, `onDelete: Cascade` | Null until an account confirms or is approved. |
| `level` | `AssistantAccessLevel` | Stored level; the effective level is capped by the admin maximum at read time. |
| `label` | `String?` | Max 60 characters. |
| `status` | `AssistantDelegationStatus` | |
| `endReason` | `AssistantDelegationEndReason?` | |
| `invitedEmail` | `String` | Lower-cased. Kept after activation for history. |
| `inviteTokenHash` | `String? @unique` | SHA-256 of the link token. Null when not `PENDING`. |
| `joinCode` | `String? @unique` | 6 digits. Null when not `PENDING`. |
| `inviteExpiresAt` | `DateTime?` | Creation or last resend + 14 days. |
| `requestedByUserId` | `Int?` → `User`, `onDelete: SetNull` | Account waiting for approval. |
| `requestedVia` | `AssistantJoinMethod?` | |
| `joinedVia` | `AssistantJoinMethod?` | Set on activation. |
| `acceptedAt` | `DateTime?` | "Assistant since". |
| `endedAt` | `DateTime?` | |
| `lastActivityAt` | `DateTime?` | Updated with each `ACTION` event. |
| `createdAt`, `updatedAt` | `DateTime` | |

Indexes and constraints:
- `@@index([principalId, status])`, `@@index([assistantId, status])`.
- Partial unique index, created with SQL in the migration because Prisma cannot express it: unique `(principalId, assistantId)` where `status = 'ACTIVE'` (FR-011).
- Partial unique index: unique `(principalId, invitedEmail)` where `status in ('PENDING','AWAITING_APPROVAL')` (re-invite resends instead of duplicating).

Validation (in `AssistantDelegationService`, not the repository):
- `invitedEmail` is a valid address and is none of the principal's own addresses.
- `level` is not above the admin maximum when creating or changing.
- Count of the principal's `PENDING` + `AWAITING_APPROVAL` + `ACTIVE` rows is below the admin limit when creating.
- `assistantId !== principalId` on every path.
- An existing `ACTIVE` row for the pair makes acceptance close the invitation (`CANCELLED`) instead of creating a second one.

### State transitions

```text
                 create
                   │
                   ▼
   resend ┌──► PENDING ──────────────── cancel ───────────► CANCELLED
   (new   │      │  │ │
   token, └──────┘  │ └─ 14 days pass ─────────────────────► EXPIRED
   code, expiry)    │
                    ├─ link confirm, verified email matches ─► ACTIVE
                    │
                    ├─ link confirm, other account ─┐
                    └─ correct join code ───────────┴─► AWAITING_APPROVAL
                                                          │        │
                              principal declines ◄────────┘        │ principal approves
                    (back to PENDING: requester cleared,            ▼
                     new code, link voided)                       ACTIVE
                                                                    │
                      remove / leave / account locked ──────────────┴─► ENDED
```

Rules:
- Every transition is a conditional update on the current status, so two concurrent confirmations cannot both succeed.
- `inviteTokenHash` and `joinCode` are nulled on every transition out of `PENDING`.
- `ENDED`, `EXPIRED` and `CANCELLED` are final. Inviting the same person again creates a new row with fresh preferences.
- `AWAITING_APPROVAL` also expires at `inviteExpiresAt`.
- Level and label may change only while `ACTIVE` or `PENDING`.

## AssistantNotificationPreference

The assistant's settings for one delegation. Created on activation with defaults.

| Field | Type | Notes |
|-------|------|-------|
| `delegationId` | `String @id` → `AssistantDelegation`, `onDelete: Cascade` | One per delegation. |
| `chatProduct` | `AssistantChatProduct?` | Null means no chat channel. |
| `chatUrlEncrypted` | `String?` | `symmetricEncrypt` output. Never selected by principal-facing queries. |
| `chatHost` | `String?` | Host only, for display to the principal and for destination checks. |
| `chatUrlLast4` | `String?` | For the masked form shown to the assistant. |
| `notifyNewRequest` | `Boolean @default(true)` | |
| `notifyCancellation` | `Boolean @default(true)` | |
| `notifyReschedule` | `Boolean @default(true)` | |
| `digestEnabled` | `Boolean @default(false)` | |
| `updatedAt` | `DateTime` | |

Validation: the address passes the destination rules ([contracts/chat-notifications.md](./contracts/chat-notifications.md)) when saved; product and address are set or cleared together.

## AssistantActionLink

| Field | Type | Notes |
|-------|------|-------|
| `id` | `String @id @default(uuid())` | |
| `tokenHash` | `String @unique` | SHA-256 of the token. The token itself is never stored. |
| `delegationId` | `String` → `AssistantDelegation`, `onDelete: Cascade` | |
| `bookingId` | `Int` → `Booking`, `onDelete: Cascade` | |
| `action` | `AssistantActionLinkAction` | |
| `channel` | `AssistantActionLinkChannel` | |
| `expiresAt` | `DateTime` | Creation + 7 days. |
| `usedAt` | `DateTime?` | Set once, by conditional update. Also set on the sibling link. |
| `createdAt` | `DateTime` | |

Indexes: `@@index([delegationId])`, `@@index([bookingId])`, `@@index([expiresAt])`.

A link is usable only when all hold at the moment of the POST: `usedAt` is null, `expiresAt` is in the future, feature on, delegation `ACTIVE`, booking `PENDING`, booking's `userId` equals the delegation's principal.

## AssistantAccessEvent

Append-only. Source for Assistant activity (FR-047), operational logging (FR-048) and metrics (FR-052).

| Field | Type | Notes |
|-------|------|-------|
| `id` | `String @id @default(uuid())` | |
| `type` | `AssistantAccessEventType` | |
| `principalId` | `Int` → `User`, `onDelete: Cascade` | |
| `assistantId` | `Int?` → `User`, `onDelete: SetNull` | |
| `assistantName` | `String?` | Snapshot, so entries survive deletion of the assistant's account. |
| `delegationId` | `String?` | Plain value, no foreign key, so it outlives the delegation row. |
| `route` | `AssistantAccessRoute?` | For `ACTION`. |
| `operation` | `String?` | For `ACTION`: tRPC path or route name, e.g. `viewer.bookings.confirm`. |
| `bookingUid` | `String?` | |
| `data` | `Json?` | Small, typed by a Zod schema per event type: old/new level, join method, delivery status and latency in ms, HTTP status. |
| `createdAt` | `DateTime @default(now())` | |

Indexes: `@@index([principalId, createdAt])`, `@@index([assistantId, createdAt])`, `@@index([type, createdAt])`.

Never stored in `data` or anywhere in this table: chat addresses, invitation tokens or links, join codes, action tokens or links.

Retention: rows older than 90 days are deleted by the daily cleanup.

## AssistantAccessSettings

Single row (`id Int @id @default(1)`), created by the migration.

| Field | Type | Default |
|-------|------|---------|
| `maxLevel` | `AssistantAccessLevel` | `FULL` |
| `maxAssistantsPerPrincipal` | `Int` | `10` (1 to 100) |
| `allowedInternalChatHosts` | `String[]` | `[]`; entries are `host` or `host:port`, lower-cased, no scheme or path |
| `updatedAt`, `updatedById` | | |

The on/off switch is the `Feature` row with slug `assistant-access` (seeded `enabled = false`, type `RELEASE`), added to `AppFlags` in `packages/features/flags/config.ts`.

## AssistantAccessAttempt

Backing store for limits that must hold without an external rate-limit service.

| Field | Type | Notes |
|-------|------|-------|
| `id` | `BigInt @id @default(autoincrement())` | |
| `key` | `String` | e.g. `join-code:user:42`, `join-code:instance`, `invite:principal:7`, `sample:assistant:42`. No secrets. |
| `createdAt` | `DateTime @default(now())` | |

Index: `@@index([key, createdAt])`. Rows older than one day are deleted by the daily cleanup.

## Changes to existing models

| Model / type | Change |
|--------------|--------|
| `User` | Relation fields only, for the tables above. |
| `Booking` | Relation field for `AssistantActionLink`. |
| `BookingAudit.context` (JSON, `BookingAuditContextSchema`) | New optional key `assistantAccess: { delegationId: string, principalUserUuid: string, route: "INBOX" \| "ACTING_AS" \| "CHAT_LINK" \| "DIGEST_LINK" }`. No column change. |
| `CalendarEvent` type (`packages/types/Calendar.d.ts`) | New optional `actingOnBehalf: { assistantName: string, principalName: string }` for attendee emails. |
| `TaskPayloads` (`packages/features/tasker/tasker.ts`) | New task types `assistantAccessNotify` and `assistantAccessChatDelivery`. |

## DTOs (`packages/lib/dto/`)

ORM-free types with Zod schemas, used across the repository → service → tRPC boundary.

| DTO | Purpose | Deliberately excludes |
|-----|---------|-----------------------|
| `AssistantDelegationDto` | Core delegation fields with effective level. | Token hash. |
| `AssistantDelegationForPrincipalDto` | Principal's list: assistant name, email, avatar, level, label, since, last activity, chat configured, chat product, chat host; for pending rows the join code and expiry; for requests the requester's name and email. | Chat address in any form, token hash. |
| `AssistantDelegationForAssistantDto` | "People I assist": principal name, avatar, level, preferences with masked address. | Join code, other assistants, full chat address. |
| `AssistantInboxItemDto` | Inbox row: booking summary, principal id, name, avatar, allowed actions. | Anything from bookings the principal does not organise. |
| `AssistantBusyBlockDto` | `{ start, end }` only. | Title, description, location, participants, source. |
| `AssistantActivityEntryDto` | Activity list row. | `data` keys not meant for display. |
| `AssistantAccessSettingsDto` | Admin settings. | |
| `ActingAsContextDto` | Banner data: principal id, name, avatar, effective level. | |

Level and status are string-literal unions in the DTOs, not Prisma enums.

## Entity relationships

```text
User (principal) 1 ──── * AssistantDelegation * ──── 0..1 User (assistant)
                              │ 1                │ 1
                              │                  └──── * AssistantActionLink * ──── 1 Booking
                              └──── 0..1 AssistantNotificationPreference

User (principal) 1 ──── * AssistantAccessEvent * ──── 0..1 User (assistant)

AssistantAccessSettings (single row)        Feature["assistant-access"]
AssistantAccessAttempt (standalone)
```
