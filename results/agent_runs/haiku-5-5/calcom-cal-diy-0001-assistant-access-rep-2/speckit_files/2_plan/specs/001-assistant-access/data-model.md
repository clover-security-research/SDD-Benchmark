# Data Model: Assistant Access

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md) | **Date**: 2026-12-24

This model extends `packages/prisma/schema.prisma`. Migrations are generated with `yarn prisma migrate dev --create-only`. Partial unique indexes that Prisma cannot express are added by hand in the same migration. Schema changes are in the "Ask first" list of `CLAUDE.md`, so the plan treats this model as a gate (see plan.md).

---

## Enums

| Enum | Values | Notes |
|------|--------|-------|
| `AssistantAccessLevel` | `BOOKINGS`, `BOOKINGS_AND_AVAILABILITY`, `FULL_CALENDAR_MANAGEMENT` | Ordered. Each level includes the levels before it (FR-014). Ordering is defined in the policy code, not by the database. |
| `AssistantDelegationStatus` | `PENDING`, `ACTIVE`, `REVOKED`, `LEFT`, `EXPIRED` | Spec Key Entities. `PENDING` is the invitation form. |
| `AssistantChatChannelKind` | `SLACK`, `GOOGLE_CHAT`, `MICROSOFT_TEAMS`, `MATTERMOST`, `ROCKET_CHAT`, `ZULIP`, `GENERIC_JSON` | FR-041. |
| `AssistantChatDeliveryResult` | `DELIVERED`, `FAILED_RETRYING`, `FAILED_FINAL`, `SAMPLE` | `SAMPLE` marks "Send a sample message" (FR-043). |

---

## AssistantDelegation

One row per principal and assistant pair, covering both pending invitations and delegations that are active or ended.

| Field | Type | Constraints | Purpose |
|-------|------|-------------|---------|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | PK | Stable reference; also used as AAD for encryption (R5). |
| `principalId` | `Int` | FK → `User.id`, `onDelete: Cascade` | Account whose calendar is delegated (FR-038). |
| `assistantId` | `Int?` | FK → `User.id`, `onDelete: Cascade`, nullable | Null while `PENDING` (the invitee may not have joined yet). Set on acceptance. |
| `invitedEmail` | `String` | Lower-cased | Address the invitation was sent to (Key Entities). Not used for authorisation (Edge Cases). |
| `status` | `AssistantDelegationStatus` | default `PENDING` | Lifecycle state. |
| `accessLevel` | `AssistantAccessLevel` | required | Granted level (FR-001, FR-015). |
| `label` | `String?` | max 100 chars | Such as "Front desk" (FR-040). |
| `inviteTokenHash` | `String?` | unique; SHA-256 hex of the raw token (R3) | Credential in `/assistants/join/<token>`. Null after acceptance. |
| `joinCodeLookupHash` | `String?` | HMAC-SHA256 of the 6-digit code (R3) | Lookup key for code entry. Partial unique among `PENDING` rows. |
| `joinCodeEncrypted` | `Json?` | `SecretEnvelopeV1`, AAD = `id` + `joinCode` (R5) | Lets the principal see the code again (Story 2). |
| `expiresAt` | `DateTime?` | set to `createdAt + 14 days` on create and on resend (FR-008) | Null once active. |
| `acceptedAt` | `DateTime?` | | Set on acceptance. |
| `revokedAt` | `DateTime?` | | Set on removal or cancellation. |
| `endedAt` | `DateTime?` | | Set on leave, account deletion or lock. |
| `lastActivityAt` | `DateTime?` | | Updated on each acting-as request, for FR-054. |
| `createdAt` | `DateTime @default(now())` | | |
| `updatedAt` | `DateTime @updatedAt` | | |

**Indexes and constraints**

- `@@index([principalId, status])`: counting active plus pending per principal (FR-011) and listing for the principal's Settings page.
- `@@index([assistantId, status])`: the inbox and the Act-as menu, which list a user's active delegations.
- Partial unique index (raw SQL): `UNIQUE (principalId, assistantId) WHERE status = 'ACTIVE'`. This enforces FR-009 at the database layer, not only in code.
- Partial unique index (raw SQL): `UNIQUE (joinCodeLookupHash) WHERE status = 'PENDING'`. Enforces FR-005 "unique among pending invitations".
- Unique on `inviteTokenHash` (Prisma `@unique`).

**Validation rules**

- `principalId <> assistantId` (FR-009). Checked in the service and as a check constraint in the migration.
- `accessLevel` must be at or below `ASSISTANT_ACCESS_MAX_GRANTABLE_LEVEL` (FR-012). Checked in the service only, because the ceiling is an environment setting, not a database rule.
- Count of rows in `(PENDING, ACTIVE)` for a principal must be below `ASSISTANT_ACCESS_MAX_ASSISTANTS_PER_PRINCIPAL` (FR-011).

**State transitions**

```
            invite               accept (link or code)
 (none) ───────────► PENDING ─────────────────────────► ACTIVE
                       │  │                              │   │
          cancel (FR-039) │ expiry (FR-008, 14 days)     │   │ remove by principal (FR-035) ──► REVOKED
                       ▼  ▼                              │   │
                   (deleted or EXPIRED)                  │   └ leave by assistant (FR-036) ──► LEFT
                                                         │
                                       account deleted or locked (FR-038) ──► ENDED (status LEFT, endedAt set)
```

- `PENDING → ACTIVE` sets `assistantId`, `acceptedAt`, clears `inviteTokenHash` and `joinCodeLookupHash`, and clears `joinCodeEncrypted`.
- Resend on `PENDING` regenerates `inviteTokenHash`, `joinCodeLookupHash` and `joinCodeEncrypted`, and renews `expiresAt` (FR-005, FR-008).
- An `EXPIRED` status is written by a sweep, or evaluated on read, when `expiresAt < now()`. Both paths refuse acceptance (FR-008).
- Cancelling a `PENDING` invitation deletes the row (no history is needed for an invitation that was never accepted). This is a planner decision; the alternative is `REVOKED`, which keeps an audit trail. Keeping the row as `REVOKED` is preferable for FR-055 logging; the tasks phase should settle this.

---

## AssistantNotificationSetting

Per assistant and principal pair (Key Entities). Holds the chat channel, the encrypted destination, the digest flag and the events that notify.

| Field | Type | Constraints | Purpose |
|-------|------|-------------|---------|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | PK | |
| `delegationId` | `String @unique @db.Uuid` | FK → `AssistantDelegation.id`, `onDelete: Cascade` | One setting per delegation. |
| `channelKind` | `AssistantChatChannelKind?` | | Null if no channel is configured. |
| `webhookEncrypted` | `Json?` | `SecretEnvelopeV1`, AAD = `id` + `"webhook"` (R5) | FR-042. Never returned in full. |
| `webhookHint` | `String?` | Last 6 characters of the URL, for display | Lets the assistant recognise the destination without decrypting (FR-042). |
| `notifyNewRequest` | `Boolean` | default `true` | FR-046. |
| `notifyCancellation` | `Boolean` | default `false` | FR-046. |
| `notifyReschedule` | `Boolean` | default `false` | FR-046. |
| `digestEnabled` | `Boolean` | default `false` | FR-050. |
| `digestLastSentOn` | `DateTime? @db.Date` | Local date in the assistant's time zone | Idempotency for the digest (R12). |
| `createdAt` | `DateTime @default(now())` | | |
| `updatedAt` | `DateTime @updatedAt` | | |

**Rules**

- Setting `channelKind` requires a `webhookEncrypted` value. Enforced in the service and a check constraint in the migration.
- Only the assistant who configured the destination may edit it (Assumptions, FR-042). The service checks the delegation's `assistantId` against the actual user.
- Chat delivery stops for a principal when the delegation is not `ACTIVE` (FR-035). The notifier filters on status, so no separate flag is needed.

---

## AssistantChatDeliveryRecord

One row per delivery attempt, per assistant per event. Visible to the assistant who configured the destination (Key Entities, FR-049, FR-055).

| Field | Type | Constraints | Purpose |
|-------|------|-------------|---------|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | PK | |
| `settingId` | `String @db.Uuid` | FK → `AssistantNotificationSetting.id`, `onDelete: Cascade` | |
| `bookingUid` | `String?` | | Null for sample messages. Plain string, like `BookingAudit.bookingUid`, so it survives booking deletion. |
| `eventKind` | `String` | `NEW_REQUEST`, `CANCELLATION`, `RESCHEDULE`, `SAMPLE` | |
| `attempt` | `Int` | 1 to 3 | FR-049. |
| `result` | `AssistantChatDeliveryResult` | | |
| `httpStatus` | `Int?` | | Null on timeout or network error. FR-043 and FR-055. |
| `latencyMs` | `Int` | | FR-055, SC-006. |
| `responseSnippet` | `String?` | first 500 characters, no secrets | FR-043 shows the response body. Redacted of the webhook URL. |
| `errorMessage` | `String?` | | |
| `createdAt` | `DateTime @default(now())` | | |

**Indexes**: `@@index([settingId, createdAt])` for the assistant's delivery status view, and `@@index([bookingUid])` for the booking-level view.

**Retention**: Not specified by the spec. The plan keeps rows for 90 days, matching the activity window in FR-054, with the cleanup as a scheduled task. This is a planner decision.

---

## Existing models reused (no schema change)

| Model | Use | Spec |
|-------|-----|------|
| `Booking`, `Attendee` | Inbox rows and chat message content. | FR-024, FR-047 |
| `User` | Principal and assistant identity, `timeZone` for display and digest, `avatarUrl`. | FR-024, FR-050 |
| `BookingAudit` and `AuditActor` | Inbox actions (actor = assistant), acting-as actions (actor = principal, impersonator = assistant). The `context` JSON carries `impersonatedBy` (existing) and `onBehalfOf` (new key, R8). | FR-027, FR-052, FR-053, FR-054 |
| `Feature` | Instance flag `assistant-access`, seeded disabled. | FR-013 |
| `Membership` | Not used. Teams are out of scope (Assumptions). | n/a |

**Context key additions** (in `BookingAuditContextSchema`, `packages/features/booking-audit/lib/dto/types.ts`):

- `onBehalfOf: string` (principal user UUID) for inbox actions.
- `assistantDelegationId: string` for both kinds, so the activity view can join back to the delegation without parsing names.

---

## Activity query shape (FR-054, SC-007)

The 90-day activity view for a principal avoids scanning JSON across all of `BookingAudit`:

1. Load the principal's booking UIDs (indexed by `Booking.userId`).
2. Query `BookingAudit` where `bookingUid IN (…)` and `timestamp >= now() - 90 days`, then keep rows where the actor is the assistant or `context.assistantDelegationId` matches.

Step 1 bounds the scan to the principal's bookings, so no JSON-path index is needed in v1. If a principal has many bookings, add an index on `(bookingUid, timestamp)`, which `BookingAudit` already partly has. Measure before adding anything.

---

## Entity relationships

```
User (principal) 1 ──< AssistantDelegation >── 1 User (assistant, nullable while PENDING)
                              │ 1
                              │
                              └── 1 AssistantNotificationSetting 1 ──< AssistantChatDeliveryRecord
```
