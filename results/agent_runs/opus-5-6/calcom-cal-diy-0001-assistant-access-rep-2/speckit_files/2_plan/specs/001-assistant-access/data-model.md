# Data Model: Assistant Access

All changes are additive, in `packages/prisma/schema.prisma`. Rationale: [research.md](./research.md).

## Enums

| Enum | Values |
|---|---|
| `AssistantAccessLevel` | `BOOKINGS`, `BOOKINGS_AND_AVAILABILITY`, `FULL` (ordered by an explicit rank in code) |
| `AssistantDelegationStatus` | `PENDING`, `ACTIVE`, `REVOKED`, `LEFT`, `EXPIRED` |
| `AssistantDelegationEndReason` | `REMOVED`, `INVITE_CANCELLED`, `LEFT`, `EXPIRED`, `ACCOUNT_LOCKED`, `ACCOUNT_DELETED` |
| `AssistantChatProduct` | `SLACK`, `GOOGLE_CHAT`, `MICROSOFT_TEAMS`, `MATTERMOST`, `ROCKET_CHAT`, `ZULIP`, `GENERIC` |
| `AssistantChatEvent` | `NEW_REQUEST`, `CANCELLATION`, `RESCHEDULE` |
| `AssistantDeliveryStatus` | `PENDING`, `SENT`, `ABANDONED`, `CANCELLED` |

## AssistantDelegation

Covers both the invitation and the delegation.

| Field | Type | Rules |
|---|---|---|
| `id` | uuid | Primary key |
| `principalId` | User FK | Cascade on delete |
| `assistantId` | User FK, nullable | Null while pending; set null on delete |
| `assistantName` | string, nullable | Copied at acceptance; used in history only if the account is deleted |
| `level` | `AssistantAccessLevel` | Granted level; the effective level is computed |
| `label` | string, nullable | Trimmed, up to 50 characters |
| `status`, `endReason` | enums | See transitions |
| `invitedEmail` | string | Normalized to lower case |
| `inviteTokenHash` | string, nullable, unique | SHA-256; null once no longer pending |
| `inviteExpiresAt` | datetime, nullable | 14 days from creation or last resend |
| `joinCodeHash` | string, nullable, unique | Keyed HMAC; uniqueness gives FR-006 |
| `joinCodeEncrypted`, `joinCodeExpiresAt` | nullable | 60 minutes; null once no longer pending |
| `createdAt`, `lastSentAt`, `acceptedAt`, `endedAt`, `lastActivityAt` | datetime | `lastActivityAt` is written at most once a minute |
| `acceptedVia` | `LINK` or `CODE`, nullable | For metrics |

**Indexes**: `(principalId, status)`, `(assistantId, status)`, and in SQL a partial unique index on
`(principalId, assistantId) WHERE status = 'ACTIVE'`, noted in the schema with `@@partial_index` as elsewhere.

**Transitions**

```text
PENDING --accept (link or code)--> ACTIVE
PENDING --cancel-----------------> REVOKED (INVITE_CANCELLED)
PENDING --14 days----------------> EXPIRED
PENDING --principal locked-------> REVOKED (ACCOUNT_LOCKED)
PENDING --resend-----------------> PENDING (new link, code and expiry)
ACTIVE  --principal removes------> REVOKED (REMOVED)
ACTIVE  --assistant leaves-------> LEFT
ACTIVE  --either locked/deleted--> REVOKED (ACCOUNT_LOCKED / ACCOUNT_DELETED)
```

Ended states are final. An invitation past `inviteExpiresAt` is invalid at once, even before a job marks it
`EXPIRED`. Principal and assistant must differ. The limit counts `ACTIVE` plus unexpired `PENDING`, checked while
holding a lock on the principal's row. Turning the feature off changes no rows.

**Retention**: ended rows remain while the principal's account exists, because history refers to them.

## AssistantNotificationPreference

One row per delegation (`delegationId` primary key, cascade).

| Field | Rules |
|---|---|
| `chatProduct` | Nullable |
| `chatUrlEncrypted` | `symmetricEncrypt`; erased when the delegation ends |
| `chatUrlMasked` | Scheme and host only; the only form ever returned |
| `notifyNewRequest`, `notifyCancellation`, `notifyReschedule`, `digestEnabled` | Default true |

## AssistantChatDelivery

`id`, `delegationId` (cascade), `bookingUid`, `event`, `status`, `attemptCount` (0 to 3), `lastStatusCode`,
`lastLatencyMs`, `createdAt`, `sentAt`. Unique on `(delegationId, bookingUid, event)`. Holds no address or content.
Attempt *n* is claimed by an update conditional on `status = PENDING` and `attemptCount = n - 1`.

## AssistantActionLink

`id`, `tokenHash` (unique), `delegationId` (cascade), `bookingUid`, `action` (`ACCEPT` or `DECLINE`),
`channel` (`CHAT` or `DIGEST`), `expiresAt` (booking start), `usedAt`, `createdAt`. Indexed on `delegationId` and
`bookingUid`. Valid only while the booking is pending, its start is in the future, and the delegation resolves.

## AssistantDigestDelivery

`assistantId` (cascade) and `localDate`, together the primary key; `status`, `attemptCount`, `sentAt`.

## AssistantThrottle

`key` (primary key), `failures` (datetime array, trimmed to the last hour), `blockedUntil`.

| Key | Limit |
|---|---|
| `join:user:{id}` | 5 wrong codes in an hour, then blocked for one hour |
| `join:instance` | 50 wrong codes in an hour, then blocked for one hour |
| `sample:user:{id}` | 10 samples an hour |
| `invite:user:{id}` | 20 invitation emails an hour |

Rows are locked for the whole attempt. Attempts refused because of a block are not evaluated or counted.

## AssistantAccessSettings

Single row (`id = 1`, like `Deployment`): `maxLevel` (default `FULL`), `maxAssistantsPerPrincipal` (default 10,
minimum 1), `approvedChatHosts` (string array, default empty; entries are `host` or `host:port`, normalized, and
rejected if they can never be allowed).

## AssistantAccessEvent

`id`, `type`, `delegationId`, `principalId`, `assistantId`, `actorUserId`, `route`, `operation`, `outcome`,
`statusCode`, `latencyMs`, `bookingUid`, `createdAt`. No foreign keys, so records outlive accounts. Indexed on
`(type, createdAt)` and `(delegationId, createdAt)`. Kept for 12 months.

Types: `INVITED`, `INVITE_RESENT`, `INVITE_CANCELLED`, `JOINED`, `CODE_FAILED`, `CODE_BLOCKED`, `SWITCHED`,
`SWITCHED_BACK`, `LEVEL_CHANGED`, `ENDED`, `ACTING_CHANGE`, `INBOX_ACTION`, `REQUEST_DECIDED`, `CHAT_DELIVERY`,
`DIGEST_DELIVERY`. `REQUEST_DECIDED` is recorded for everyone, to give SC-004 a baseline.

Only the columns above can be written: no free text, so no secret, address, code or message content.

## BookingDecisionLock

`key` (primary key: recurring series id or booking uid), `token`, `expiresAt` (5 minutes). Released in `finally`
only by the holder of `token`.

## Changes to existing models

| Model | Change |
|---|---|
| `BookingAudit` | Nullable `delegationId`, no foreign key; index on `(delegationId, timestamp)` |
| `BookingAudit.context` | Optional `assistant: { delegationId, route, assistantUserUuid, principalUserUuid }` |
| `User` | Relations for delegations as principal and as assistant, and digest deliveries |
| `Feature` | Seed `assistant-access`, disabled |
| Booking field JSON | Optional `showInNotifications`; absent means false. No migration |

`route` is `INBOX`, `ACTING`, `CHAT_LINK`, `DIGEST_LINK` or `MANAGE_PAGE`.

**Assistant activity** selects `BookingAudit` rows from the last 90 days whose `delegationId` belongs to the
principal, newest first, with a cursor. Ownership through the delegation keeps principals separate.
