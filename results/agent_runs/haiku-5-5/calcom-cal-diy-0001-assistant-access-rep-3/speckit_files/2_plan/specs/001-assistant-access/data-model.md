# Data Model: Assistant Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

This describes the shape of the new persistent data. The Prisma definitions are a sketch for the schema change in `packages/prisma/schema.prisma`. The schema change itself needs maintainer sign-off (CLAUDE.md "Ask first"); see plan.md.

## Enums

- `AssistantAccessLevel`: `BOOKINGS`, `BOOKINGS_AVAILABILITY`, `FULL`
- `AssistantDelegationStatus`: `PENDING`, `ACTIVE`, `REVOKED`, `LEFT`, `EXPIRED`
- `AssistantChatKind`: `SLACK`, `GOOGLE_CHAT`, `MICROSOFT_TEAMS`, `MATTERMOST`, `ROCKET_CHAT`, `ZULIP`, `GENERIC_JSON`

## Entities

### AssistantDelegation

The relationship between one principal and one assistant (spec "Assistant Delegation"). One row per (principal, assistant) pair, reused across re-invites, so the "one active delegation per pair" rule (FR-011) is a unique constraint.

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | Matches the repo's UUIDv7 convention. |
| `principalId` | `Int` | FK to `User.id`, `onDelete: Cascade` (FR-036). |
| `assistantId` | `Int?` | Null while pending. FK to `User.id`, `onDelete: Cascade`. |
| `invitedEmail` | `String` | Lower-cased. Used for the invitation email and the duplicate check. |
| `status` | `AssistantDelegationStatus` | See state machine below. |
| `accessLevel` | `AssistantAccessLevel` | Changed by the principal (FR-017). |
| `label` | `String?` | Free text, max 100 chars (FR-001, FR-032). |
| `joinCode` | `String?` | 6 digits. Set only while `PENDING`. Unique among pending rows by a partial index. |
| `inviteTokenHash` | `String?` | SHA-256 of the invitation link token. Only the hash is stored (the link is never logged). |
| `expiresAt` | `DateTime?` | `createdAt + 14 days` while pending (FR-002). |
| `acceptedAt` | `DateTime?` | |
| `revokedAt` | `DateTime?` | Set on removal, cancellation, lock or delete. |
| `endedBy` | `AssistantEndedBy?` | `PRINCIPAL`, `ASSISTANT`, `SYSTEM` (for account lock or delete and feature suspension). |
| `digestEnabled` | `Boolean @default(false)` | Assistant-controlled (FR-049). |
| `digestLastSentOn` | `DateTime? @db.Date` | Local date (assistant TZ) of the last digest, prevents double sends. |
| `notifyOnNewRequest` | `Boolean @default(true)` | FR-044. |
| `notifyOnCancellation` | `Boolean @default(true)` | FR-044. |
| `notifyOnReschedule` | `Boolean @default(true)` | FR-044. |
| `createdAt` / `updatedAt` | `DateTime` | |

Indexes and constraints:
- `@@unique([principalId, assistantId])` is not enough, because `assistantId` is null while pending. Use a partial unique index in a raw SQL migration: `UNIQUE (principal_id, assistant_id) WHERE status IN ('ACTIVE')`, and `UNIQUE (join_code) WHERE status = 'PENDING'`.
- `@@index([assistantId, status])`: inbox and Act-as lookup.
- `@@index([principalId, status])`: per-principal cap count and management list.
- `@@index([status, expiresAt])`: expiry sweep.

Validation rules:
- `principalId != assistantId` (self-delegation, edge case; FR-011).
- A user who is themselves an assistant for someone else cannot be a principal's assistant through this chain. Acting-as never resolves through two delegations (spec Edge Cases, "Chain of delegation"). This is enforced in the acting-as resolver, not by a constraint.
- Count of `PENDING` + `ACTIVE` rows for a principal must be below `AssistantAccessSettings.maxAssistantsPerPrincipal` when inviting (FR-012).
- `accessLevel` must not exceed `AssistantAccessSettings.maxGrantableLevel` (FR-013).

### AssistantChatChannel

One chat channel per delegation (FR-039). Kept in its own table so the encrypted secret is not selected by accident (`select` rule, `data-prefer-select-over-include.md`).

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | |
| `delegationId` | `String @unique @db.Uuid` | FK to `AssistantDelegation.id`, `onDelete: Cascade`. |
| `kind` | `AssistantChatKind` | |
| `webhookUrlEncrypted` | `String` | `symmetricEncrypt(url, CALENDSO_ENCRYPTION_KEY)` (FR-040). Never returned to clients. |
| `webhookUrlMasked` | `String` | For display, for example `https://hooks.example.com/••••`. |
| `lastDeliveryStatus` | `String?` | `OK` or `FAILED`, for display. |
| `lastDeliveryAt` | `DateTime?` | |
| `createdAt` / `updatedAt` | `DateTime` | |

Deletion: clearing the channel deletes this row, and no further messages are sent (spec Edge Cases).

### AssistantAccessSettings

Singleton, `id = 1` (FR-056).

| Field | Type | Default |
|---|---|---|
| `id` | `Int @id @default(1)` | `1` |
| `maxAssistantsPerPrincipal` | `Int` | `10` |
| `maxGrantableLevel` | `AssistantAccessLevel` | `FULL` |
| `updatedAt` / `updatedById` | `DateTime` / `Int?` | |

Reads fall back to the defaults when the row is missing.

## Entities that are reused, not changed

- **User**: unchanged. The relations are added to the `User` model as back-relations only.
- **Feature**: a seed row `assistant-access`, disabled by default (migration `seed_assistant_access_feature`).
- **BookingAudit / AuditActor**: unchanged. Assistant attribution is written into `BookingAudit.data` as `{ onBehalfOfUserId, assistantDelegationId }`.
- **Booking, Attendee, EventType, Schedule, Credential**: unchanged. No assistant-specific columns.

## State machine (AssistantDelegation.status)

```
                 invite
   (none) ────────────────▶ PENDING
                              │ ── code or link accepted ──▶ ACTIVE
                              │ ── 14 days pass ───────────▶ EXPIRED
                              │ ── principal cancels ──────▶ REVOKED
                              │
   PENDING/ACTIVE ── principal removes ─────────────▶ REVOKED
   ACTIVE ────────── assistant leaves ─────────────▶ LEFT
   ACTIVE/PENDING ── account deleted or locked ────▶ REVOKED (endedBy SYSTEM)
   ACTIVE ────────── feature switched off ─────────▶ ACTIVE (suspended: resolver treats as inactive; no status change)
```

Notes:
- `EXPIRED` rows still count toward nothing; they can be reused by a resend, which returns them to `PENDING` with a new code (FR-008, FR-009).
- Feature suspension (FR-055) does not change `status`. Every resolver checks the flag first, so suspended delegations become inert and resume when the flag is switched back on.
- `REVOKED` and `LEFT` are terminal for that row. Re-inviting creates a new `PENDING` status on the same row.

## Validation summary (where each rule is enforced)

| Rule | Enforced in |
|---|---|
| No self-delegation (FR-011) | `AssistantInviteService` (service layer, `ErrorWithCode`) |
| Duplicate active or pending pair refused | Service check plus partial unique index |
| Cap on assistants (FR-012) | `AssistantInviteService` against `AssistantAccessSettings` |
| Level cap (FR-013) | `AssistantInviteService` and `AssistantManagementService.changeLevel` |
| Join-code uniqueness (FR-005) | Partial unique index plus bounded retry |
| Lapsed codes and links (FR-047, FR-008) | `AssistantJoinService` and the signed-link verifier |
| Access per action (FR-029) | `AssistantAccessService.resolveActingAs` on every request |
