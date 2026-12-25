# Data Model: Assistant Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Names follow the repository's Prisma conventions (`@@map` to snake_case tables where the surrounding models do so). Types here are the Prisma-facing shape; DTOs use string literal unions (`data-dto-boundaries`). **Schema change: requires sign-off (research R1).**

## Entities

### AssistantDelegation

One grant from a principal to an assistant, or one pending invitation.

| Field | Type | Notes |
|-------|------|-------|
| `id` | `Int` autoincrement | PK |
| `principalId` | `Int` → `User.id` | Owner of the calendar; `onDelete: Cascade` (spec FR-038) |
| `assistantId` | `Int?` → `User.id` | Null while pending (invitee may have no account yet); set on accept |
| `inviteEmail` | `String` | Address the invitation was sent to, normalised to lower case |
| `status` | `AssistantDelegationStatus` | `PENDING`, `ACTIVE`, `REVOKED`, `LEFT`, `EXPIRED` |
| `accessLevel` | `AssistantAccessLevel` | `BOOKINGS`, `BOOKINGS_AND_AVAILABILITY`, `FULL` |
| `label` | `String?` | Optional, principal-entered (FR-001) |
| `inviteTokenHash` | `String?` unique | SHA-256 of the invitation token; cleared on accept or cancel |
| `joinCode` | `String?` | Six digits; unique among `PENDING` rows (partial index) |
| `expiresAt` | `DateTime?` | Set for `PENDING`: created or last resent + 14 days |
| `acceptedAt` | `DateTime?` | |
| `revokedAt` | `DateTime?` | Used for cancel, remove and admin cascade |
| `endedBy` | `String?` | `principal`, `assistant`, `system` (for leave, remove, cascade) |
| `digestEnabled` | `Boolean` | default `false` |
| `notifyNewRequest` | `Boolean` | default `true` |
| `notifyCancellation` | `Boolean` | default `false` |
| `notifyReschedule` | `Boolean` | default `false` |
| `chatChannelType` | `AssistantChatChannelType?` | `SLACK`, `GOOGLE_CHAT`, `MICROSOFT_TEAMS`, `MATTERMOST`, `ROCKET_CHAT`, `ZULIP`, `GENERIC_JSON` |
| `chatWebhookUrlEncrypted` | `Json?` | Keyring envelope from `encryptSecret` (AAD: `{ delegationId, purpose: "assistant-chat" }`); never returned in full (FR-041) |
| `chatWebhookUrlMasked` | `String?` | e.g. `https://chat.example.com/…Xy7q`, shown after save |
| `chatLastStatusCode` | `Int?` | Last delivery HTTP status |
| `chatLastStatusAt` | `DateTime?` | |
| `chatLastError` | `String?` | Truncated error or response body on failure |
| `lastDigestSentOn` | `DateTime?` | Local-date dedupe for the 07:00 digest (R9) |
| `lastActivityAt` | `DateTime?` | Shown as "last activity" to the principal (FR-034) |
| `createdAt` / `updatedAt` | `DateTime` | |

Relations: `principal` (User), `assistant` (User, nullable), `deliveries` (AssistantChannelDelivery[]).

**Indexes and constraints**

- Partial unique: `(principalId, assistantId)` where `status = 'ACTIVE'` — one active delegation per pair (spec Key Entities).
- Partial unique: `(principalId, inviteEmail)` where `status = 'PENDING'` — one pending invitation per address per principal (FR-010).
- Partial unique: `joinCode` where `status = 'PENDING'` — codes unique among pending (FR-002).
- Index: `(assistantId, status)` — inbox and Act-as menu lookups.
- Index: `(principalId, status)` — principal's settings list.
- Index: `expiresAt` where `status = 'PENDING'` — expiry sweep.

**Validation rules**

- Principal cannot invite own account (FR-010): checked in service against `principalId` vs. resolved invitee user id, and by email equality.
- Invitee already `ACTIVE` for this principal → refused with "already has access" (spec edge case).
- Count of `PENDING` + `ACTIVE` rows for principal must be below `ASSISTANT_ACCESS_MAX_PER_PRINCIPAL` (FR-011).
- `accessLevel` must be ≤ `ASSISTANT_ACCESS_MAX_LEVEL` at grant and at change time (FR-018).
- `chatWebhookUrlEncrypted` allowed only with `chatChannelType` set; scheme must be `http:` or `https:`.

**State transitions**

```text
            invite                      accept (link or code, signed in)
  (none) ─────────────▶ PENDING ─────────────────────────────────────▶ ACTIVE
                          │  │                                          │  │
             cancel /     │  │ 14 days pass          remove (principal) │  │ leave (assistant)
             resend-only  │  ▼                                          │  ▼
                          │ EXPIRED                                     │ LEFT
                          ▼                                             ▼
                       REVOKED ◀───────────── remove / cascade ─────────┘
                                              (account deleted or locked)

  ACTIVE → ACTIVE  (level or label or prefs change; level change takes effect on next action)
  PENDING → PENDING (resend: new joinCode, new token hash, expiresAt = now + 14 days)
  Admin ceiling reduction: ACTIVE with level > max → ACTIVE at max (email both parties)
```

- Cancelling a pending invitation sets `REVOKED` (not deleted), so a later link or code shows "cancelled" (spec US2 scenario 3).
- An invitation past `expiresAt` is treated as `EXPIRED` by the query layer even before the sweep runs; both give the same rejection.
- Feature flag off: no transitions happen; rows keep their status and the guard treats `ACTIVE` as inactive (FR-055).

### AssistantChannelDelivery

One row per delivery attempt for a chat notification (FR-054, FR-045). Kept for diagnostics and the "last status" display.

| Field | Type | Notes |
|-------|------|-------|
| `id` | `String` uuid | PK |
| `delegationId` | `Int` → `AssistantDelegation.id` | Cascade on delete |
| `bookingUid` | `String` | Plain string (same reasoning as `BookingAudit.bookingUid`) |
| `eventKind` | `String` | `NEW_REQUEST`, `CANCELLED`, `RESCHEDULED`, `SAMPLE` |
| `attempt` | `Int` | 1 to 4 |
| `statusCode` | `Int?` | HTTP status |
| `responseSnippet` | `String?` | Truncated body (shown in sample result, FR-044) |
| `outcome` | `String` | `SENT`, `FAILED_RETRYABLE`, `FAILED_FINAL`, `SKIPPED_NOT_PENDING` |
| `latencyMs` | `Int?` | For FR-054 and SC-007 |
| `createdAt` | `DateTime` | |

Index: `(delegationId, createdAt)`. Retention: 90 days (matches the activity window), pruned by the digest cron.

### Derived (no table)

- **Access level map** (`constants.ts`): level → allowed action set. `BOOKINGS` ⊂ `BOOKINGS_AND_AVAILABILITY` ⊂ `FULL` (FR-013). Action sets are defined once and used by the guard, the inbox row actions, and nav filtering.
- **Assistant activity** (FR-053): query over existing `BookingAudit` rows, filtered by owner = principal and actor (or impersonator) ∈ assistants of the principal, `createdAt ≥ now − 90 days`. No new table.

## Relationships to existing entities

- `User` (principal and assistant): two new back-relations (`assistantDelegationsOwned`, `assistantDelegationsServed`). No changes to `User` columns.
- `Booking` and `BookingAudit`: unchanged. Assistant actions write audit rows naming the assistant (research R8).
- `Feature`: one row, `slug = 'assistant-access'`, `enabled = false`, `type = 'OPERATIONAL'` (per `data-prisma-feature-flags`).

## Migration outline

Single migration `<timestamp>_assistant_access`:

1. `CREATE TYPE` for `AssistantDelegationStatus`, `AssistantAccessLevel`, `AssistantChatChannelType`.
2. `CREATE TABLE "AssistantDelegation"` and `"AssistantChannelDelivery"` with foreign keys: `principalId` `ON DELETE CASCADE`; `assistantId` `ON DELETE SET NULL`. Deleting or locking an account ends the delegation first (status `REVOKED`, `endedBy = system`) in the service layer, so the row and its history survive and the assistant's activity keeps its entries (spec edge case, "Assistant's account is deleted").
3. Partial unique indexes (raw SQL, as Prisma cannot express them directly), per the list above.
4. `INSERT INTO "Feature" ("slug", "enabled", "type", "description", "createdAt", "updatedAt") VALUES ('assistant-access', false, 'OPERATIONAL', 'Let a user give other users access to manage their bookings and calendar', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP) ON CONFLICT ("slug") DO NOTHING;`

No backfill is needed. The migration is additive, so it is safe to deploy with the flag off.
