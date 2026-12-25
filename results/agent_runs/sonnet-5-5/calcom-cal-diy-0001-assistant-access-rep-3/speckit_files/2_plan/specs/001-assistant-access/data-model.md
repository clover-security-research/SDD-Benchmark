# Data Model: Assistant Access

Additive only: four new tables, three new enums, and one `Feature` seed row. No existing table is altered. Types shown are Prisma-style.

## Enums

- `AssistantAccessLevel`: `BOOKINGS` < `BOOKINGS_AVAILABILITY` < `FULL`. A numeric rank lives in `lib/levels.ts` (not in the DB).
- `AssistantDelegationStatus`: `PENDING | ACTIVE | REVOKED | LEFT | EXPIRED | CANCELLED`.
- `AssistantChatKind`: `SLACK | GOOGLE_CHAT | TEAMS | MATTERMOST | ROCKETCHAT | ZULIP | GENERIC`.
- `AssistantAcceptedVia`: `LINK | CODE`.
- `AssistantOutboxStatus`: `PENDING | DELIVERED | FAILED | CANCELLED`.

DTOs expose these as string-literal unions (`packages/lib/dto/AssistantDelegation.dto.ts`), not Prisma enums.

## AssistantDelegation (invitation and delegation in one row)

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid(7))` | Referenced by the acting-as cookie and chat tokens |
| `principalId` | `Int` → `User` (`onDelete: Cascade`) | Account deletion ends the delegation (US5.5) |
| `assistantId` | `Int?` → `User` (`onDelete: Cascade`) | Null while `PENDING` |
| `invitedEmail` | `String` | Lower-cased. Informational only: any signed-in user may accept (FR-003) |
| `label` | `String?` (≤ 60) | e.g. "Front desk" |
| `level` | `AssistantAccessLevel` | The granted level. The effective level is `min(level, settings.maxLevel)` |
| `status` | `AssistantDelegationStatus @default(PENDING)` | See the state machine |
| `tokenHash` | `String? @unique` | `sha256(linkToken)`. Null once the delegation is no longer pending |
| `joinCodeHash` | `String?` | `HMAC(code)`. Partial unique index where `status='PENDING'` |
| `joinCodeEncrypted` | `String?` | So the principal can display the code. Null after acceptance |
| `expiresAt` | `DateTime` | `createdAt` or resend time + 14 days |
| `acceptedAt` | `DateTime?` | |
| `acceptedVia` | `AssistantAcceptedVia?` | FR-044 metric |
| `endedAt` | `DateTime?` | Set on `REVOKED`, `LEFT`, `EXPIRED`, `CANCELLED` |
| `lastActivityAt` | `DateTime?` | Shown as "last activity". Updated on inbox or acting-as actions (throttled to 1 write per 5 min) |
| `chatKind` | `AssistantChatKind?` | Visible to the principal (FR-036) |
| `chatWebhookUrlEncrypted` | `String?` | `symmetricEncrypt`. **Never** returned by any query used by the API. Nulled when the delegation ends |
| `chatWebhookHostMasked` | `String?` | e.g. `https://hooks.slack.com/…` for the assistant's own UI |
| `notifyOnNewRequest` / `notifyOnCancellation` / `notifyOnReschedule` | `Boolean` (defaults true/true/true) | FR-010 |
| `digestEnabled` | `Boolean @default(false)` | FR-010, FR-037 |
| `createdAt` / `updatedAt` | `DateTime` | |

**Indexes and constraints**

- `@@unique([tokenHash])`.
- Partial unique (raw SQL in the migration): `(principalId, assistantId) WHERE status = 'ACTIVE'`.
- Partial unique (raw SQL): `(joinCodeHash) WHERE status = 'PENDING'`.
- `@@index([assistantId, status])` (per-request access check and the inbox principal set).
- `@@index([principalId, status])` (Settings → Assistants, count toward the limit).
- `@@index([status, expiresAt])` (expiry sweep).
- `CHECK (assistantId IS NULL OR assistantId <> principalId)` (FR-006 self-accept, defence in depth).

**Validation rules** (Zod in the tRPC schema, rechecked in the service)

- `invitedEmail`: valid email. `label`: trimmed, 0-60 chars. `level`: one of the enum, and ≤ `settings.maxLevel` (FR-012).
- `chatWebhookUrl`: `https?://`, no embedded credentials, length ≤ 2048, passes the destination rules at save time (research D11).
- Creating an invitation requires: the flag is enabled; `count(PENDING + ACTIVE for principal) < maxAssistantsPerPrincipal` (US6.4); fewer than 20 invitations created in the last 24 h (FR-008).

**State machine**

```text
            create                      accept (atomic UPDATE, unexpired, not self)
 (none) ───────────► PENDING ───────────────────────────────────────────► ACTIVE
                      │  │  │                                               │  │
        resend:       │  │  └─ cancel ─► CANCELLED                 remove ──┘  └── leave
   new token+code,    │  └──── expiresAt < now (lazy + sweep) ─► EXPIRED     ▼        ▼
   expiresAt reset    ▼                                                  REVOKED     LEFT
   (stays PENDING)
```

- Terminal states never return to `ACTIVE` (FR-027). A re-grant creates a new row.
- On every transition out of `PENDING`/`ACTIVE`: `tokenHash`, `joinCodeHash`, `joinCodeEncrypted`, `chatWebhookUrlEncrypted` and `chatWebhookHostMasked` are set to null, and pending outbox rows are cancelled.
- Expiry is evaluated lazily (`status = PENDING AND expiresAt <= now` is treated as expired on read and on accept) and swept by the outbox cron.
- Account deletion cascades the row. A locked account leaves the row `ACTIVE` but grants nothing, because every check re-reads the account state, and the cron housekeeping marks such rows `REVOKED`.

## AssistantAccessSettings (single row, `id = 1`)

| Field | Type | Default |
|---|---|---|
| `id` | `Int @id @default(1)` | 1 |
| `maxLevel` | `AssistantAccessLevel` | `FULL` |
| `maxAssistantsPerPrincipal` | `Int` (1-100) | 10 |
| `allowedChatDestinations` | `String[]` | `[]` (a hostname, `*.suffix`, or CIDR; loopback, link-local and metadata are never allowable) |
| `updatedAt` / `updatedBy` | `DateTime` / `Int?` | |

The enabled switch is the existing `Feature` row `assistant-access` (`type = OPERATIONAL`, `enabled = false`), seeded in the migration with `ON CONFLICT DO NOTHING`, and added to `AppFlags` in `packages/features/flags/config.ts`.

Lowering `maxLevel` or `maxAssistantsPerPrincipal` never rewrites delegations (US6.3 and the spec's assumption). It only changes the computed effective level and blocks new invitations.

## AssistantNotificationOutbox

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid(7))` | |
| `delegationId` | `String` → `AssistantDelegation` (`onDelete: Cascade`) | |
| `event` | `String` (`NEW_REQUEST \| CANCELLATION \| RESCHEDULE \| SAMPLE`) | |
| `bookingUid` | `String?` | |
| `payload` | `Json` | A pre-built, secret-free, provider-agnostic message model (the formatter runs at send time, so a changed `chatKind` applies). It **does not** contain the webhook URL or tokens: tokens are minted at send time |
| `status` | `AssistantOutboxStatus @default(PENDING)` | |
| `attempts` | `Int @default(0)` | Max 3 |
| `nextAttemptAt` | `DateTime` | Now, then +2 min, then +8 min (about 10 min overall) |
| `lastStatusCode` / `lastError` | `Int?` / `String?` (≤ 200) | Error text never includes the URL |
| `createdAt` / `deliveredAt` | `DateTime` / `DateTime?` | |

Index: `@@index([status, nextAttemptAt])`. Rows older than 7 days in a terminal status are pruned.

## AssistantJoinThrottle

| Field | Type | Notes |
|---|---|---|
| `scope` | `String` (`USER \| INSTANCE`) | |
| `key` | `String` | User id, or `"*"` for the instance |
| `windowStart` | `DateTime` | |
| `failures` | `Int` | |
| `lockedUntil` | `DateTime?` | |

`@@id([scope, key])`. User limit: 5 failures in 15 min locks for 15 min. Instance limit: 100 failures in 1 hour locks code entry for 15 min. A successful join does not reset the instance counter.

## Derived, non-persisted entities

- **Acting-as pointer** (cookie): `{delegationId, principalId, assistantId, issuedAt}` plus an HMAC. It is never authoritative (see research D4).
- **Effective access** (`AssistantAccess`): `{ delegationId, principalId, assistantId, level: effective level }`, produced by `AssistantAccessResolver` per request.
- **Chat action token** (encrypted): `{v, bookingUid, delegationId, action, exp}`.
- **Assistant activity entry** (DTO from `BookingAudit`): `{ at, bookingUid, bookingTitle, action, assistantName, via: "inbox" | "acting_as" | "chat" }`. It is limited to the principal's own bookings in the last 90 days.

## Changes to existing structures (non-schema)

- `BookingAudit.context` JSON (`packages/features/booking-audit/lib/dto/types.ts`): new optional keys `viaAssistant: boolean`, `onBehalfOf: string` (principal uuid), `channel: "assistant_chat"`. This is backwards compatible, because old rows lack the keys.
- `AppFlags`: add `"assistant-access": boolean`.
- Booking question field config (JSON in `EventType.bookingFields`): optional `showInNotifications?: boolean`.
- Email data for attendee confirmed/declined/cancelled/rescheduled: optional `actedOnBehalf`.
- NextAuth session typing (`packages/types/next-auth.d.ts`): `user.actingAs?: { delegationId: string; assistantId: number; assistantUuid: string; assistantName: string; level: "BOOKINGS" | "BOOKINGS_AVAILABILITY" | "FULL" }`.
