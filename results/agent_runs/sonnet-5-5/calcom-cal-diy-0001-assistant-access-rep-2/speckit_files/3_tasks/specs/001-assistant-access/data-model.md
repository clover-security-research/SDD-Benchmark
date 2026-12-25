# Data Model: Assistant Access

Prisma conventions follow `packages/prisma/schema.prisma`. Prisma enums stay in the persistence layer; DTOs (`packages/lib/dto/assistantAccess.ts`) expose string-literal unions.

## Enums

| Enum | Values |
|---|---|
| `AssistantAccessLevel` | `BOOKINGS`, `BOOKINGS_AND_AVAILABILITY`, `FULL` (ordered; each a superset of the previous) |
| `AssistantDelegationStatus` | `PENDING`, `ACTIVE`, `REVOKED`, `LEFT`, `EXPIRED`, `CANCELLED` |
| `AssistantChatKind` | `SLACK`, `GOOGLE_CHAT`, `MS_TEAMS`, `MATTERMOST`, `ROCKET_CHAT`, `ZULIP`, `GENERIC_JSON` |
| `AssistantDeliveryStatus` | `PENDING`, `DELIVERED`, `RETRYING`, `FAILED` |
| `AssistantNotificationEvent` | `BOOKING_REQUESTED`, `BOOKING_CANCELLED`, `BOOKING_RESCHEDULED`, `SAMPLE` |
| `AssistantActionLinkAction` | `ACCEPT`, `DECLINE` |

## AssistantDelegation

One row per invitation/relationship (pending rows have no assistant).

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | |
| `principalId` | `Int` → `User` (onDelete Cascade) | Required |
| `assistantId` | `Int?` → `User` (onDelete Cascade) | Null while `PENDING` |
| `status` | `AssistantDelegationStatus` | default `PENDING` |
| `level` | `AssistantAccessLevel` | Effective level = `min(level, settings.maxAccessLevel)` |
| `label` | `String?` | ≤ 60 chars, trimmed |
| `inviteeEmail` | `String` | Lower-cased; used for display and dedupe only, never for authorization (FR-003) |
| `tokenHash` | `String? @unique` | SHA-256 of the link token; cleared on accept/cancel/resend rotation |
| `joinCode` | `String? ` | 6 digits; partial unique index where `status = 'PENDING'` |
| `expiresAt` | `DateTime` | `createdAt + 14d` for pending |
| `acceptedAt` / `endedAt` | `DateTime?` | "assistant since" = `acceptedAt` |
| `lastActivityAt` | `DateTime?` | Updated (throttled to once/min) by inbox/acting-as use |
| `notifyEvents` | `AssistantNotificationEvent[]` | Subset of the three real events; default empty |
| `digestEnabled` | `Boolean @default(false)` | |
| `lastDigestSentOn` | `DateTime? @db.Date` | Idempotency for hourly digest cron |
| `chatKind` | `AssistantChatKind?` | Set with the URL |
| `chatUrlEncrypted` | `String?` | `symmetricEncrypt` output; never selected except by delivery code |
| `chatUrlMasked` | `String?` | Display value |
| `createdAt` / `updatedAt` | `DateTime` | |

Indexes / constraints:
- `@@index([principalId, status])`, `@@index([assistantId, status])`, `@@index([status, expiresAt])`
- Raw SQL in migration: `CREATE UNIQUE INDEX … ON "AssistantDelegation"("joinCode") WHERE "status" = 'PENDING'`
- Raw SQL: `CREATE UNIQUE INDEX … ON "AssistantDelegation"("principalId","assistantId") WHERE "status" = 'ACTIVE'`
- Raw SQL: `CHECK ("principalId" <> "assistantId")` (self-delegation, FR-009)

Validation (service layer, Zod at the boundary):
- Invite: email valid and ≠ principal's own email; no existing `PENDING` row for same principal + email (dedupe → return existing and resend); active+pending count < `maxAssistantsPerPrincipal`; level ≤ instance max.
- Accept: status `PENDING`, `expiresAt > now`, accepter ≠ principal, accepter has no `ACTIVE` row with this principal; whole transition runs in one transaction with `UPDATE … WHERE status='PENDING'` to make accept single-use under concurrency.
- Destination: URL ≤ 2048 chars, passes `safeOutboundFetch` pre-validation; only the assistant on that delegation may set/replace/clear.

State transitions:

```text
PENDING --accept--> ACTIVE --revoke (principal)--> REVOKED
   |  \                 \--leave (assistant)-----> LEFT
   |   \--cancel (principal)--> CANCELLED
   \--14d elapsed--> EXPIRED
```

On any transition out of `ACTIVE`: null `chatUrlEncrypted`/`chatKind`, set `endedAt`, delete unused `AssistantActionLink` rows, stop digests. Level change updates `level` only (applies at next authorization).

## AssistantChatDelivery

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | |
| `delegationId` | → `AssistantDelegation` (Cascade) | |
| `bookingUid` | `String?` | Plain string, no FK (booking may be deleted) |
| `event` | `AssistantNotificationEvent` | |
| `status` | `AssistantDeliveryStatus` | |
| `attempts` | `Int @default(0)` | max 3 |
| `nextAttemptAt` | `DateTime?` | |
| `lastHttpStatus` | `Int?` | |
| `lastError` | `String?` | Short, scrubbed of URLs |
| `createdAt` / `updatedAt` | `DateTime` | |

Index: `@@index([delegationId, createdAt])`. Retention: rows older than 30 days are deleted by the existing cleanup task. The response body is **not** persisted (only returned live for samples).

## AssistantActionLink

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | |
| `tokenHash` | `String @unique` | SHA-256 of 32-byte token |
| `delegationId` | → `AssistantDelegation` (Cascade) | |
| `bookingUid` | `String` | |
| `action` | `AssistantActionLinkAction` | |
| `groupId` | `String @db.Uuid` | Accept/Decline siblings share it; consuming one consumes the group |
| `expiresAt` | `DateTime` | `min(booking start, createdAt + 7d)` |
| `usedAt` | `DateTime?` | Set atomically on consume |
| `createdAt` | `DateTime` | |

Index: `@@index([delegationId])`, `@@index([groupId])`, `@@index([expiresAt])`. Expired rows are purged by the cleanup task.

## AssistantAccessSettings (single row, `id = 1`)

| Field | Type | Default |
|---|---|---|
| `id` | `Int @id @default(1)` | |
| `maxAccessLevel` | `AssistantAccessLevel` | `FULL` |
| `maxAssistantsPerPrincipal` | `Int` | `10` (1–100) |
| `allowedInternalDestinations` | `String[]` | `[]` — hostnames (`chat.corp.example`), wildcards (`*.corp.example`), or CIDRs (`10.20.0.0/16`); loopback/link-local/metadata entries rejected on save |
| `updatedAt` / `updatedBy` | `DateTime` / `Int?` | |

The global on/off switch is the `Feature` row `assistant-access` (default `false`), not a column here.

## Existing models touched (no column changes)

- `BookingAudit.context` (JSON, `BookingAuditContextSchema`): add optional `onBehalfOfUserUuid: string`, `assistantDelegationId: string`, `via: "assistant-chat-link"`. Existing `impersonatedBy: string` is reused for acting-as.
- `Feature`: one seeded row.
- `User`: relations `assistantDelegationsAsPrincipal`, `assistantDelegationsAsAssistant` (back-relations only).

## DTOs (`packages/lib/dto/assistantAccess.ts`)

- `AssistantAccessLevelDto`, `AssistantDelegationStatusDto`, `AssistantChatKindDto` — string unions.
- `AssistantForPrincipalDto` — `{ delegationId, assistant: { name, email, avatarUrl }, level, label, assistantSince, lastActivityAt }`
- `PendingInvitationDto` — `{ delegationId, inviteeEmail, level, label, joinCode, expiresAt }` (join code visible to principal only; never in assistant DTOs)
- `PrincipalForAssistantDto` — `{ delegationId, principal: { name, avatarUrl, timeZone }, level, destination: { kind, masked } | null, notifyEvents, digestEnabled }`
- `InboxBookingDto` — booking summary + `principal` (name, avatar) + `allowedActions[]` derived from level.
- `BusyBlockDto` — `{ start, end }` only.
- `ChatDeliveryDto` — `{ id, event, status, attempts, lastHttpStatus, createdAt }`.

## Relationships

```text
User (principal) 1 ──< AssistantDelegation >── 0..1 User (assistant)
AssistantDelegation 1 ──< AssistantChatDelivery
AssistantDelegation 1 ──< AssistantActionLink
AssistantAccessSettings (singleton)    Feature('assistant-access') (global switch)
BookingAudit ··(bookingUid, context.impersonatedBy / actor)·· AssistantDelegation   (logical, no FK)
```
