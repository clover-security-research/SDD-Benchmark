# Data Model: Assistant Access

**Feature**: `001-assistant-access` | **Date**: 2026-12-12 | **Research**: [research.md](./research.md)

All persistent changes go into `packages/prisma/schema.prisma`, with a single migration `packages/prisma/migrations/<timestamp>_add_assistant_access/migration.sql` plus a flag-seed migration `<timestamp>_seed_assistant_access_feature/migration.sql`. The schema change is a recorded decision; nobody was available to approve it (CLAUDE.md "Ask first").

## Enums

```prisma
enum AssistantAccessLevel {
  BOOKINGS               @map("bookings")
  BOOKINGS_AVAILABILITY  @map("bookings_availability")
  FULL                   @map("full")
}

enum AssistantDelegationStatus {
  PENDING            @map("pending")             // invitation sent, not yet claimed
  AWAITING_APPROVAL  @map("awaiting_approval")   // claimed by code or by a non-matching account
  ACTIVE             @map("active")
  REVOKED            @map("revoked")             // removed by principal, or account locked
  LEFT               @map("left")                // assistant left
  EXPIRED            @map("expired")             // 14 days passed while PENDING/AWAITING_APPROVAL
  CANCELLED          @map("cancelled")           // principal cancelled a pending invitation
}

enum AssistantDelegationEndReason {
  REMOVED_BY_PRINCIPAL @map("removed_by_principal")
  LEFT_BY_ASSISTANT    @map("left_by_assistant")
  ACCOUNT_LOCKED       @map("account_locked")
}

enum AssistantJoinMethod {
  LINK @map("link")
  CODE @map("code")
}

enum AssistantChatKind {
  SLACK        @map("slack")
  GOOGLE_CHAT  @map("google_chat")
  MS_TEAMS     @map("ms_teams")
  MATTERMOST   @map("mattermost")
  ROCKET_CHAT  @map("rocket_chat")
  ZULIP        @map("zulip")
  GENERIC      @map("generic")
}

enum AssistantAccessEventType {
  INVITED              @map("invited")
  INVITE_RESENT        @map("invite_resent")
  INVITE_CANCELLED     @map("invite_cancelled")
  JOINED               @map("joined")              // link + matching email → ACTIVE
  JOIN_AWAITING        @map("join_awaiting")       // → AWAITING_APPROVAL
  JOIN_FAILED          @map("join_failed")         // expired / unavailable / self / duplicate
  JOIN_CODE_FAILED     @map("join_code_failed")    // wrong code (rate-limit counter)
  APPROVED             @map("approved")
  REJECTED             @map("rejected")
  LEVEL_CHANGED        @map("level_changed")
  LABEL_CHANGED        @map("label_changed")
  REVOKED              @map("revoked")
  LEFT                 @map("left")
  ACTING_AS_STARTED    @map("acting_as_started")
  ACTING_AS_STOPPED    @map("acting_as_stopped")
  ACTING_AS_REFUSED    @map("acting_as_refused")   // out-of-level / never-area attempt
  BOOKING_ACTION       @map("booking_action")
  CHAT_DELIVERY        @map("chat_delivery")
  CHAT_SAMPLE          @map("chat_sample")
  DIGEST_SENT          @map("digest_sent")
}

enum AssistantAccessEventOutcome {
  SUCCESS @map("success")
  FAILURE @map("failure")
  REFUSED @map("refused")
}
```

## Entity: `AssistantDelegation`

One row per invitation, which becomes the delegation once it is claimed. Maps to the spec's **Assistant Delegation** entity, notification preferences included.

| Field | Type | Notes / validation |
|-------|------|--------------------|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | |
| `principalId` | `Int` → `User.id` `onDelete: Cascade` | |
| `assistantId` | `Int?` → `User.id` `onDelete: Cascade` | NULL while PENDING. Set on ACTIVE, and for AWAITING_APPROVAL it holds the claiming user. |
| `invitedEmail` | `String` | Lowercased and trimmed. Validated with `isValidEmail`. |
| `inviteTokenHash` | `String? @unique` | SHA-256 (hex) of the link token. NULL once the invitation leaves PENDING. Rotated on resend and reject. |
| `joinCode` | `String? @unique @db.VarChar(6)` | `^\d{6}$`. Non-NULL only while PENDING and younger than 24 h. |
| `joinCodeIssuedAt` | `DateTime?` | Code valid while `now < joinCodeIssuedAt + 24h`. |
| `joinMethod` | `AssistantJoinMethod?` | Set when claimed. |
| `level` | `AssistantAccessLevel` | Must be ≤ `AssistantAccessSettings.maxLevel` when invited or changed. |
| `label` | `String? @db.VarChar(50)` | Trimmed, 1–50 characters or NULL. |
| `status` | `AssistantDelegationStatus @default(PENDING)` | See state machine. |
| `endReason` | `AssistantDelegationEndReason?` | Set with REVOKED or LEFT. |
| `createdAt` | `DateTime @default(now())` | |
| `invitedAt` | `DateTime @default(now())` | Last send or resend. |
| `expiresAt` | `DateTime` | `invitedAt + 14 days`. |
| `claimedAt` | `DateTime?` | Moment of the link or code join. |
| `activatedAt` | `DateTime?` | Displayed as "assistant since". |
| `endedAt` | `DateTime?` | |
| `lastActivityAt` | `DateTime?` | Updated (throttled to one write per minute) on delegated actions and acting-as switches. |
| `updatedAt` | `DateTime @updatedAt` | |
| **Notification preferences** (meaningful only when ACTIVE, owned by the assistant) | | |
| `chatKind` | `AssistantChatKind?` | Required if `chatUrlEncrypted` is set. |
| `chatUrlEncrypted` | `String?` | `symmetricEncrypt(url, CALENDSO_ENCRYPTION_KEY)`. Never returned to anyone except the assistant (FR-032). |
| `chatUrlHint` | `String?` | `"<host> …<last 4 chars>"`. Safe to show the principal. |
| `digestEnabled` | `Boolean @default(true)` | |
| `notifyOnRequest` | `Boolean @default(true)` | |
| `notifyOnCancel` | `Boolean @default(true)` | |
| `notifyOnReschedule` | `Boolean @default(true)` | |
| `includeAttendeeContact` | `Boolean @default(true)` | Controls the attendee email in chat and digest. |
| `lastDeliveryStatus` | `String? @db.VarChar(120)` | E.g. `"200"`, `"timeout"`, `"refused: private address"`. |
| `lastDeliveryAt` | `DateTime?` | |

Relations on `User`: `assistantDelegationsGiven AssistantDelegation[] @relation("AssistantDelegationPrincipal")` and `assistantDelegationsReceived AssistantDelegation[] @relation("AssistantDelegationAssistant")`.

Indexes and constraints:

```prisma
@@index([principalId, status])
@@index([assistantId, status])
@@index([status, expiresAt])
```

The migration adds this raw SQL, because Prisma cannot express partial indexes:

```sql
-- At most one ACTIVE delegation per (principal, assistant) pair (spec Key Entities).
CREATE UNIQUE INDEX "AssistantDelegation_active_pair_key"
  ON "AssistantDelegation" ("principalId", "assistantId") WHERE "status" = 'active';
-- One open invitation per (principal, invitedEmail).
CREATE UNIQUE INDEX "AssistantDelegation_open_invite_key"
  ON "AssistantDelegation" ("principalId", "invitedEmail") WHERE "status" IN ('pending', 'awaiting_approval');
```

### Validation rules (service layer: `DelegationService`)

- `invitedEmail` must not equal the principal's email or any of the principal's verified secondary emails (no self-invite).
- Inviting is refused if an ACTIVE delegation exists to a user whose primary email equals `invitedEmail` (FR-013), or if an open invitation to that email already exists.
- **Cap**: `count(status IN (PENDING, AWAITING_APPROVAL, ACTIVE) AND (status = ACTIVE OR expiresAt > now)) < settings.maxAssistantsPerPrincipal` (FR-003, FR-013).
- **Claim** is refused when any of these hold:
  - the claimer is the principal (own invitation);
  - the claimer already has an ACTIVE delegation from this principal;
  - the invitation is not PENDING, or `expiresAt <= now`;
  - for a code join, the code is older than 24 h;
  - the flag is off.
- **Approve** requires AWAITING_APPROVAL, a non-expired invitation, the claiming user unlocked, and no ACTIVE pair. The partial unique index is the final guard.
- **Level change** requires `newLevel <= settings.maxLevel`.

### State machine

```text
                 resend (rotate token+code, reset expiresAt)
                ┌──────┐
                ▼      │
   invite ──► PENDING ─┘──cancel──► CANCELLED
                │  │
                │  └── now ≥ expiresAt (sweep or on access) ──► EXPIRED
                │
   link + verified matching email ───────────────► ACTIVE
                │
   link (other account) | code ──► AWAITING_APPROVAL ──approve──► ACTIVE
                                   │        │
                                   │        └─ now ≥ expiresAt ──► EXPIRED
                                   └─reject (rotate token+code, re-send email)──► PENDING

   ACTIVE ──principal removes──────────► REVOKED (endReason REMOVED_BY_PRINCIPAL)
   ACTIVE ──either account locked──────► REVOKED (endReason ACCOUNT_LOCKED)
   ACTIVE ──assistant leaves───────────► LEFT    (endReason LEFT_BY_ASSISTANT)
   any    ──either user deleted────────► row deleted (FK cascade)
```

REVOKED, LEFT, EXPIRED and CANCELLED are terminal. All transitions are conditional `updateMany` calls that check the expected source status, so they are safe under concurrency. On leaving PENDING, `inviteTokenHash` and `joinCode` are set to NULL.

## Entity: `AssistantAccessSettings` (instance singleton)

| Field | Type | Notes |
|-------|------|-------|
| `id` | `Int @id @default(1)` | Single row, like `Deployment`. Read with an upsert-on-read default. |
| `maxLevel` | `AssistantAccessLevel @default(FULL)` | FR-003 |
| `maxAssistantsPerPrincipal` | `Int @default(10)` | 1–100 (zod) |
| `internalChatHostAllowlist` | `String[] @default([])` | Each entry is `host`, `*.suffix`, an IPv4/IPv6 address, or a CIDR. Max 50 entries. Link-local and metadata entries are refused (FR-004). |
| `updatedAt` | `DateTime @updatedAt` | |
| `updatedById` | `Int?` | Soft reference to the admin. |

**Effective level** for enforcement = `min(delegation.level, settings.maxLevel)`. Lowering `maxLevel` never rewrites rows; the principal sees a notice when `delegation.level > maxLevel`.

## Entity: `AssistantAccessEvent` (append-only log; backs FR-041, FR-042 and join-code rate limiting)

| Field | Type | Notes |
|-------|------|-------|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | |
| `type` | `AssistantAccessEventType` | |
| `outcome` | `AssistantAccessEventOutcome` | |
| `delegationId` | `String? @db.Uuid` | Soft reference (no FK). |
| `principalId` | `Int?` | Soft reference. |
| `assistantId` | `Int?` | Soft reference. |
| `actorUserId` | `Int?` | Who performed the operation (the code guesser, for example). |
| `bookingUid` | `String?` | For `BOOKING_ACTION` and `CHAT_DELIVERY`. |
| `auditOperationId` | `String?` | Links to `BookingAudit.operationId`. |
| `detail` | `Json?` | Validated by a zod discriminated union per `type`, e.g. `{ action: "accepted", mode: "inline" }` or `{ status: 502, latencyMs: 812, attempt: 2 }`. Never contains chat URLs, tokens or codes. |
| `createdAt` | `DateTime @default(now())` | |

```prisma
@@index([principalId, createdAt])
@@index([assistantId, createdAt])
@@index([type, actorUserId, createdAt])
@@index([type, createdAt])
```

Soft references are intentional, so the audit trail survives account deletion. This is the same rationale as `AuditActor`.

**Retention**: rows older than 180 days are deleted by the digest/sweep cron. FR-041 needs 90 days; the extra margin covers investigations.

## Existing entity changes

### `BookingAudit.context` (JSON, no DB change)

`packages/features/booking-audit/lib/dto/types.ts`:

```ts
const AssistantContextSchema = z.object({
  delegationId: z.string(),
  principalUserUuid: z.string(),
  mode: z.enum(["inline", "acting_as", "chat_link", "digest_link"]),
});

export const BookingAuditContextSchema = z.object({
  impersonatedBy: z.string().optional(),
  assistant: AssistantContextSchema.optional(),
});
```

The actor of such entries is the assistant's `USER` actor (`makeUserActor(assistant.uuid)`). The booking owner remains `Booking.userId` (the principal).

### `CalendarEvent` (type only, `packages/types/Calendar.d.ts`)

`actedOnBehalfOf?: { actorName: string; principalName: string }`. When set, the attendee and organizer email templates render the "<Action> by X on behalf of Y" line (FR-022).

### `Feature` (data)

Seed row `('assistant-access', false, 'OPERATIONAL', 'Assistant Access: delegate calendar management to another user', ...)` `ON CONFLICT DO NOTHING`.

### `Task` (data only)

New task types `assistantChatDelivery` and `assistantDigest` in `packages/features/tasker/tasker.ts` `TaskPayloads`, with these zod payloads:

- `assistantChatDelivery`: `{ delegationId: string; bookingUid: string; event: "requested" | "cancelled" | "rescheduled"; attempt: 1 | 2 | 3 | 4 }`
- `assistantDigest`: `{ assistantId: number; localDate: string /* YYYY-MM-DD */ }`

## Transient: Acting-as context (per request, not persisted)

```ts
type ActingAsContext = {
  delegationId: string;
  level: AssistantAccessLevel;            // effective level
  mode: "acting_as" | "inline" | "chat_link" | "digest_link";
  assistant: { id: number; uuid: string; name: string | null; email: string };
  principal: { id: number; uuid: string; name: string | null; email: string; timeZone: string };
};
```

The tRPC context gets an `actingAs?: ActingAsContext` field. In acting-as mode `ctx.user` is the principal (`UserFromSession` shape), and in every other mode it is the assistant. The cookie format is in [contracts/acting-as-policy.md](./contracts/acting-as-policy.md).

## DTOs (`packages/lib/dto/` per repo rule `data-dto-boundaries`)

- `AssistantDelegationDto` (principal view): id, assistant `{id, name, email, avatarUrl}` | null, invitedEmail, level, effectiveLevel, label, status, joinCode (only while PENDING), expiresAt, claimant `{name, email}` (only while AWAITING_APPROVAL), activatedAt, lastActivityAt, chatUrlHint. It **never** includes `chatUrlEncrypted` or `inviteTokenHash`.
- `AssistantPrincipalDto` (assistant view, "People I assist"): delegationId, principal `{id, name, email, avatarUrl, timeZone}`, level, effectiveLevel, preferences `{chatKind, chatUrl (decrypted, own only), digestEnabled, notifyOn*, includeAttendeeContact, lastDeliveryStatus, lastDeliveryAt}`.
- `AssistantInboxItemDto`: bookingId, uid, title, startTime, endTime, status, principal `{id, name, avatarUrl, timeZone}`, eventType `{id, title}`, attendees `{name, email, noShow}`[], location, needsAction, canAct.
- `PrincipalWeekDto`: `{ workingHours: {start, end}[]; blocks: ({kind:"busy"; start; end} | {kind:"booking"; start; end; title; bookingUid})[] }`.
- `AssistantActivityItemDto`: createdAt, assistant `{id, name}`, action, mode, booking `{uid, title, startTime}`.

String-literal unions are used instead of Prisma enums in DTOs (repo rule).

## Volume and scale assumptions

- Delegations: at most `maxAssistantsPerPrincipal` (default 10) open rows per principal. An assistant may serve tens of principals (design partner: 14).
- Inbox query: `Booking.userId IN (<≤ ~50 principal ids>)` filtered by status and time, served by the existing `@@index([userId, status, startTime])`. Paginated with a 50-row cursor.
- Events: a few rows per booking action, about 1 row per chat delivery attempt, and 180-day retention.
