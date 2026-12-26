# Data Model: Assistant Access

**Plan**: [plan.md](./plan.md) | **Decisions**: [research.md](./research.md)

All models go in `packages/prisma/schema.prisma`. Repositories use `select` and are the only code that touches Prisma.

## Enums

| Enum | Values |
|---|---|
| `AssistantAccessLevel` | `BOOKINGS` < `BOOKINGS_AND_AVAILABILITY` < `FULL` (order defined in code) |
| `AssistantDelegationStatus` | `PENDING`, `ACTIVE`, `REVOKED`, `LEFT`, `EXPIRED`, `CANCELLED` |
| `AssistantDelegationEndReason` | `REMOVED`, `LEFT`, `PRINCIPAL_LOCKED`, `ASSISTANT_LOCKED`, `ASSISTANT_DELETED` |
| `AssistantJoinMethod` | `LINK`, `CODE` |
| `AssistantChatProduct` | `SLACK`, `GOOGLE_CHAT`, `MICROSOFT_TEAMS`, `MATTERMOST`, `ROCKET_CHAT`, `ZULIP`, `GENERIC` |
| `AssistantNotificationEvent` | `NEW_REQUEST`, `CANCELLATION`, `RESCHEDULE` |
| `AssistantDeliveryStatus` | `PENDING`, `DELIVERED`, `FAILED`, `SKIPPED` |
| `AssistantRoute` | `INBOX`, `ACTING_AS`, `CHAT`, `DIGEST`, `MANAGE_PAGE` |
| `AssistantActivityOutcome` | `STARTED`, `SUCCEEDED`, `FAILED` |
| `AssistantRateEventKind` | `JOIN_CODE_FAILURE`, `INVITATION_EMAIL`, `SAMPLE_MESSAGE` |

`CANCELLED` is an invitation withdrawn by the principal. The activity view shows `DIGEST` with chat as "notification", and
`MANAGE_PAGE` as "booking page"; the spec's three routes are the main ones.

## AssistantDelegation

Covers both the invitation and the grant.

| Field | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `principalUserId` | int, FK User, `onDelete: Cascade` | |
| `assistantUserId` | int?, FK User, `onDelete: SetNull` | Null while pending, or after the assistant's account is deleted |
| `assistantName` | string? | Copied at acceptance, for history |
| `level` | `AssistantAccessLevel` | Granted level, not the effective one |
| `label` | string?, max 60 | Plain text |
| `status` | `AssistantDelegationStatus` | |
| `invitedEmail` | string | Normalised to lower case |
| `linkTokenHash` | string?, unique | SHA-256; cleared when the invitation ends |
| `joinCodeEncrypted` | string? | Cleared when the invitation ends |
| `joinCodeAttempts` | int, default 0 | Attempts made, counted before comparing. A code is accepted only up to 5, and shown as disabled from 5 failures |
| `expiresAt` | datetime | 14 days from sending |
| `joinMethod` | `AssistantJoinMethod?` | For FR-058 |
| `createdAt`, `acceptedAt`, `endedAt` | datetime | |
| `endReason` | `AssistantDelegationEndReason?` | |
| `lastActivityAt` | datetime? | Updated at most once a minute |

**Indexes**: `(principalUserId, status)`, `(assistantUserId, status)`, and one that Prisma cannot express, added as raw SQL in
the migration:

```sql
CREATE UNIQUE INDEX "AssistantDelegation_one_active_per_pair"
  ON "AssistantDelegation" ("principalUserId", "assistantUserId") WHERE "status" = 'ACTIVE';
```

**Rules**

- A delegation gives access only if `status = ACTIVE`, `assistantUserId` is the caller, neither user is locked, and the flag
  is on. `ACTIVE` with a null assistant counts as ended everywhere, including limits.
- Effective level = the lower of `level` and `AssistantAccessSettings.maxLevel`.
- `principalUserId` and `assistantUserId` must differ.
- Active plus unexpired pending rows may not exceed `maxAssistantsPerPrincipal` when inviting. Inviting and accepting both lock
  the principal's user row first.
- Join codes are unique among one principal's pending invitations.

**States**

```text
            accept (link or code)
 PENDING ───────────────────────────► ACTIVE ──► REVOKED  removed, either account locked, assistant deleted
    │  │                                └──────► LEFT     assistant leaves
    │  └─► EXPIRED    after 14 days
    └────► CANCELLED  by the principal
```

End states are final. Resending keeps the row in `PENDING` with a new token, code, counter and expiry. Regenerating a code
replaces only the code and its counter. Expiry is judged from `expiresAt` at read time, so no job is needed for correctness.

**On every end**: clear the token and code, delete the preferences row, and mark pending deliveries `SKIPPED`, in one transaction.

## AssistantNotificationPreference

| Field | Type | Notes |
|---|---|---|
| `delegationId` | uuid, PK, FK, `onDelete: Cascade` | One per delegation, created at acceptance |
| `assistantUserId` | int, FK User, `onDelete: Cascade` | Lets the database delete the chat address with the account |
| `chatProduct` | `AssistantChatProduct?` | |
| `chatUrlEncrypted` | string? | Never selected except by the delivery path |
| `chatServer` | string? | Host and port only; shown to both people |
| `digestEnabled` | bool, default true | |
| `events` | `AssistantNotificationEvent[]` | Default all three |
| `lastDeliveryAt`, `lastDeliveryStatus`, `lastDeliveryError` | | Error is a fixed code, never response text |

## AssistantNotificationDelivery

| Field | Type | Notes |
|---|---|---|
| `id` | uuid, PK | The only value in the tasker payload |
| `delegationId` | uuid, FK, `onDelete: Cascade` | |
| `bookingUid` | string | |
| `event` | `AssistantNotificationEvent` | |
| `dedupeKey` | string | Series id for a recurring request, otherwise the booking uid |
| `status`, `attempts`, `claimedUntil` | | Claimed by a conditional update |
| `httpStatus`, `errorCode`, `durationMs` | | No bodies or addresses |
| `createdAt`, `deliveredAt` | datetime | |

Unique: `(delegationId, event, dedupeKey)`.

## AssistantDigestRun

`id`, `assistantUserId` (FK, Cascade), `localDate` (`YYYY-MM-DD`), `startedAt`, `sentAt?`. Unique `(assistantUserId, localDate)`.
"Since the last digest" starts at the latest earlier `startedAt`, or 24 hours ago for the first one.

## AssistantActivity

| Field | Type | Notes |
|---|---|---|
| `id` | uuid v7, PK | |
| `principalUserId` | int, FK User, `onDelete: Cascade` | |
| `delegationId` | uuid | No FK, so the row outlives the delegation |
| `assistantUserUuid`, `assistantName` | uuid, string | Copies; kept after deletion |
| `action` | string | From a fixed list in code, such as `BOOKING_CONFIRMED` or `EVENT_TYPE_UPDATED` |
| `itemType`, `itemId`, `itemLabel` | string | Label copied at the time |
| `route` | `AssistantRoute` | |
| `outcome` | `AssistantActivityOutcome` | |
| `createdAt` | datetime | |

Indexes: `(principalUserId, createdAt)`, `(delegationId, createdAt)`. There is no update or delete procedure. The view covers 90 days
and shows `SUCCEEDED`, plus `STARTED` older than 5 minutes marked "result unknown".

## AssistantAccessRateEvent

`id`, `userId` (FK, Cascade), `kind`, `createdAt`. Index `(userId, kind, createdAt)`. Rows older than 48 hours are deleted by the digest job.

## AssistantAccessSettings

One row, `id = 1`, like `Deployment`: `maxLevel` (default `FULL`), `maxAssistantsPerPrincipal` (default 10, 1 to 100),
`allowedChatHosts` (string array, default empty, each `host` or `host:port`), `updatedAt`, `updatedByUserId?`. Defaults apply if
the row is missing.

## BookingActionClaim

`key` (PK: `booking:<uid>` or `series:<recurringEventId>`), `token` (uuid), `expiresAt`. Taken by inserting, or by a conditional update if
expired. Released only by the holder of `token`.

## Changes to existing models

| Model or schema | Change |
|---|---|
| `Feature` | Migration adds `assistant-access`, disabled; also added to `AppFlags` |
| `BookingAuditContextSchema` | Optional `onBehalfOf: { delegationId, principalUuid, route }`; existing rows stay valid |
| `baseFieldSchema` (booking questions) | Optional `showInNotifications: boolean`; absent means off |
| `CalendarEvent` type | Optional server-only `actedBy` |
| `User` | Back-relations only |

## Measurements (FR-058)

No analytics service is needed.

| Measure | Source |
|---|---|
| Delegations created per week | `AssistantDelegation.createdAt` |
| Joins by link and code | `joinMethod` where `acceptedAt` is set |
| Inbox actions per assistant per day | `AssistantActivity` with route `INBOX` |
| Requests confirmed from chat | `BOOKING_CONFIRMED` by route |
| Time to confirm | `AssistantActivity.createdAt` minus `Booking.createdAt` |

**Gap for SC-010**: bookings do not record when they were confirmed, so there is no exact figure for the month before a partner
starts. Use `Booking.updatedAt` for accepted requests as an estimate, captured **before** each partner's beta begins.

## Migrations

1. `add_assistant_access`: enums, tables, indexes and the partial unique index. Only adds; no existing rows are changed.
2. `seed_assistant_access_feature`: inserts the flag with `ON CONFLICT DO NOTHING`.
