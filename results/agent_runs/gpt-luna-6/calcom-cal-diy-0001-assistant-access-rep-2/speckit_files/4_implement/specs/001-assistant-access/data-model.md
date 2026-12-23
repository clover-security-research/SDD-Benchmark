# Data Model: Assistant Access

This document describes the feature-owned records and their relationships. Names are proposed Prisma model/enum names; implementation should preserve the invariants below and follow the repository's existing naming and migration conventions.

## Enums

### `AssistantAccessLevel`

| Value | Capabilities |
| --- | --- |
| `BOOKINGS` | Read and manage the principal's bookings through allowed booking actions. |
| `BOOKINGS_AND_AVAILABILITY` | `BOOKINGS` plus schedules, date overrides, holidays, travel schedules, and out-of-office entries. |
| `FULL_CALENDAR_MANAGEMENT` | All previous capabilities plus event types and connected calendars used for conflict checking. |

The instance maximum level is compared by an explicit capability rank in the feature policy; enum declaration order is not an authorization rule.

### `AssistantInvitationStatus`

`PENDING`, `ACCEPTED`, `CANCELED`, `EXPIRED`. An invitation is acceptable only while `PENDING` and before `expiresAt`.

### `AssistantChatProvider`

`DISCORD`, `GENERIC_JSON`. Provider formatting is selected by this enum; provider-specific formatting stays behind a notification adapter.

### `AssistantActionCapability`

`CONFIRM`, `DECLINE`. These are the only booking changes exposed through sign-in-free chat action capabilities in v1.

## Entities

### `AssistantAccessSettings`

The singleton instance policy edited by a Cal.diy instance administrator.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | integer | Singleton key, fixed to `1`. |
| `enabled` | boolean | Defaults to `false`. |
| `maximumAccessLevel` | `AssistantAccessLevel` | Defaults to `FULL_CALENDAR_MANAGEMENT`. |
| `maximumAssistantsPerPrincipal` | integer | Defaults to `10`; must be a positive bounded integer. |
| `updatedByUserId` | integer, nullable | Administrator who last changed the record. |
| `createdAt`, `updatedAt` | timestamps | Database-managed. |

There is at most one row. Until it exists, service defaults are disabled, full maximum level, and 10 assistants. All invitation, acceptance, access update, inbox, and acting-as operations fail closed when `enabled` is false.

### `AssistantInvitation`

Represents an invitation before acceptance and preserves its terminal status for principal review.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `principalUserId` | integer | Required relation to the inviting user; delete cascades. |
| `invitedEmail` | string | Normalized for duplicate checks and display; never used to force the accepting user's account identity. |
| `label` | string, nullable | Optional relationship label, length bounded. |
| `accessLevel` | `AssistantAccessLevel` | Must not exceed current instance maximum on create or acceptance. |
| `status` | `AssistantInvitationStatus` | Initially `PENDING`; terminal transitions are one-way. |
| `inviteTokenHash` | string, nullable | Keyed digest of the high-entropy link token; unique while present. |
| `joinCodeCiphertext` | string, nullable | Encrypted with `CALENDSO_ENCRYPTION_KEY`; available only to the principal while pending. |
| `joinCodeLookupHash` | string, nullable | Keyed lookup digest; unique while pending; never return through API. |
| `createdAt`, `expiresAt` | timestamps | `expiresAt` is exactly 14 days after initial creation. |
| `resentAt` | timestamp, nullable | A resend replaces both link token and join code but does not change `expiresAt`. |
| `acceptedAt`, `canceledAt`, `expiredAt` | timestamps, nullable | Exactly one terminal timestamp is set when applicable. |
| `acceptedAssistantUserId` | integer, nullable | User who redeemed the invite; may have an email different from `invitedEmail`. |
| `delegationId` | UUID, nullable | Set to the activated delegation period after acceptance. |

**Relationships and constraints**:

- Many invitations belong to one principal; an accepted invitation references one delegation period.
- Permit at most one pending invitation per normalized `(principalUserId, invitedEmail)` using a partial unique database index or an equivalent transactionally enforced constraint.
- Pending join-code lookup hashes and link-token hashes are unique. Redemption is rate-limited and transitions occur transactionally.
- Resend invalidates the prior link token and code immediately. Resend does not extend the invitation lifetime.
- On acceptance, cancellation, or expiry, clear both code ciphertext and code lookup hash. Preserve the invited address and lifecycle timestamps for review.

### `AssistantDelegation`

One active or historical period in which one assistant serves one principal.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `principalUserId` | integer | Required relation to the calendar owner. |
| `assistantUserId` | integer | Required relation to the accepting assistant. |
| `activePairKey` | string, nullable | `${principalUserId}:${assistantUserId}` while active; null after ending; nullable unique index enforces one active period for a pair. |
| `accessLevel` | `AssistantAccessLevel` | Current effective grant; constrained by the instance maximum. |
| `label` | string, nullable | Optional principal-visible relationship label. |
| `startedAt` | timestamp | Set on acceptance. |
| `lastActivityAt` | timestamp, nullable | Updated by authorized assistant use for principal review. |
| `endedAt` | timestamp, nullable | Set for removal, assistant leave, account lock, or other termination. |
| `endReason` | enum/string, nullable | `PRINCIPAL_REMOVED`, `ASSISTANT_LEFT`, `ACCOUNT_LOCKED`, `ACCOUNT_DELETED`, or administrative disablement. |
| `createdAt`, `updatedAt` | timestamps | Database-managed. |

**Relationships and constraints**:

- Both user relations cascade on deletion; lock flows explicitly end delegations. Authorization also checks `User.locked` so a lock immediately denies access even if cleanup is delayed.
- One delegation has one assistant, one principal, and at most one notification preference record.
- Enforce at most one active delegation for a principal/assistant pair through the nullable unique `activePairKey`.
- Access-level changes take effect on the next server request; the principal can update the label independently.
- A terminated delegation cannot be reactivated. A later invitation creates a new period, preserving start/end history.

### `AssistantNotificationPreference`

Stores per-delegation outbound delivery choices. Assistant settings cannot be shared across principals.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `delegationId` | UUID | Unique relation to an active or historical delegation; writes require it to be active. |
| `provider` | `AssistantChatProvider`, nullable | Null means chat delivery is disabled. |
| `webhookUrlCiphertext` | string, nullable | Encrypted with `CALENDSO_ENCRYPTION_KEY`; never returned after save. |
| `chatEnabled` | boolean | Defaults to `false`. |
| `dailyDigestEnabled` | boolean | Defaults to `false`. |
| `notifyNewRequests`, `notifyCancellations`, `notifyReschedules` | boolean | Per-event choices, default false. |
| `createdAt`, `updatedAt` | timestamps | Database-managed. |

Digest delivery uses the assistant user's current `timeZone` at scheduling and execution. The message builder selects only the principal, event type, principal-local date/time, attendee name/email, and answers marked for notification display.

### `AssistantActionToken`

An opaque, single-use capability used by a chat recipient to confirm or decline a pending request without a Cal.diy session.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `tokenHash` | string | Keyed digest only; unique. |
| `delegationId` | UUID | Required; must remain active at use time. |
| `bookingUid` | string | Target booking identifier; never included in the raw token. |
| `action` | `AssistantActionCapability` | Binds the token to exactly one action. |
| `expiresAt` | timestamp | Short-lived; proposed validity is 7 days, matching the maximum expected notification action window while remaining bounded. |
| `consumedAt` | timestamp, nullable | Set atomically with the booking action; prevents replay. |
| `createdAt` | timestamp | Database-managed. |

The endpoint verifies active delegation, account lock state, current booking status, capability action, expiry, and one-time use before invoking existing booking handlers. GET renders a side-effect-free action page; the explicit form POST performs the mutation.

## Existing entities extended or reused

### `User`

Existing user rows supply principal and assistant identity, account lock state, and assistant timezone. Add named Prisma relations for principal delegations, assistant delegations, sent invitations, and accepted invitations. Delete cascades end related access. Lock flows explicitly end related delegations and pending invitations.

### `BookingAudit` / `AuditActor`

Continue to record the authenticated assistant as `AuditActor`. Extend the audit context shape with delegation ID, principal user ID/UUID, and an `onBehalfOf` marker. The principal's 90-day Assistant Activity view queries this existing audit data and only includes events whose delegation context matches that principal.

### `Booking`, schedules, event types, calendars, and availability

Do not duplicate these records. Reads and mutations remain in their existing feature domains and are exposed through an Assistant Access policy. Availability response types return busy interval start/end values with no private event title, description, or attendee details.

## State transitions

```text
Invitation: PENDING -> ACCEPTED
                     -> CANCELED
                     -> EXPIRED

Delegation: ACTIVE -> ENDED

Action token: UNUSED -> CONSUMED
```

Terminal invitation and delegation states are not reopened. Expiry is enforced both by a scheduled cleanup task and synchronously during reads/redemption, so acceptance cannot rely on the cleanup schedule.
