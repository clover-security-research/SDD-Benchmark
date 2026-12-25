# Data Model: Assistant Access

**Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All changes go in `packages/prisma/schema.prisma` and are additive. IDs are UUIDs unless stated. Times are UTC.

## Enums

| Enum | Values |
|---|---|
| `AssistantAccessLevel` | `BOOKINGS`, `AVAILABILITY`, `FULL` |
| `AssistantDelegationStatus` | `PENDING`, `ACTIVE`, `REVOKED`, `LEFT`, `EXPIRED`, `CANCELLED` |
| `AssistantChatProduct` | `SLACK`, `GOOGLE_CHAT`, `MICROSOFT_TEAMS`, `MATTERMOST`, `ROCKET_CHAT`, `ZULIP`, `GENERIC` |
| `AssistantNotificationEvent` | `NEW_REQUEST`, `CANCELLATION`, `RESCHEDULE` |
| `AssistantDeliveryStatus` | `PENDING`, `SENDING`, `DELIVERED`, `FAILED`, `CANCELLED` |
| `AssistantLinkChannel` | `CHAT`, `DIGEST` |
| `AssistantRateEventKind` | `JOIN_CODE_FAILURE`, `INVITATION_EMAIL`, `SAMPLE_MESSAGE` |

`CANCELLED` is added to the spec's delegation statuses to separate a withdrawn invitation from a removed assistant. Levels are compared with an explicit rank in code, never by database enum order.

## AssistantDelegation

An invitation while `PENDING`, a delegation once `ACTIVE`.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key |
| `principalId` | Int, FK `users` | Cascade on delete |
| `assistantId` | Int?, FK `users` | Null until accepted; cascade on delete |
| `level` | `AssistantAccessLevel` | Level granted |
| `label` | String? | Up to 100 characters, plain text |
| `status` | `AssistantDelegationStatus` | Default `PENDING` |
| `invitedEmail` | String | Normalized; shown only to the principal |
| `inviteTokenHash` | String?, unique | SHA-256; null once not pending |
| `joinCodeHash` | String? | HMAC; null once not pending |
| `joinCodeEncrypted` | String? | For display to the principal |
| `joinCodeExpiresAt` | DateTime? | 1 hour after first shown |
| `inviteVersion` | Int | Increases on resend; voids older tickets |
| `inviteExpiresAt` | DateTime | 14 days after creation or resend |
| `joinMethod` | String? | `link` or `code`, for metrics |
| `acceptedAt`, `endedAt`, `lastActivityAt` | DateTime? | |
| `createdAt`, `updatedAt` | DateTime | |

**Constraints**, written in SQL because Prisma cannot express partial indexes:

- Unique (`principalId`, `assistantId`) where status is `ACTIVE` (FR-014)
- Unique (`joinCodeHash`) where it is not null
- Check: `assistantId` differs from `principalId`
- Check: `ACTIVE` requires `assistantId` and `acceptedAt`

**Indexes**: (`principalId`, `status`), (`assistantId`, `status`), (`status`, `inviteExpiresAt`)

### State transitions

| From | To | Trigger |
|---|---|---|
| `PENDING` | `ACTIVE` | Accepted by link or code |
| `PENDING` | `CANCELLED` | Principal cancels, or principal's account is locked |
| `PENDING` | `EXPIRED` | 14 days pass; also treated as expired on read |
| `ACTIVE` | `REVOKED` | Principal removes, or either account is locked |
| `ACTIVE` | `LEFT` | Assistant leaves |

All other transitions are refused, so an ended delegation cannot return (FR-042). Turning the feature off changes no status.

Leaving `PENDING` clears the link and code fields. Ending an `ACTIVE` delegation, in the same transaction, clears the chat address, cancels unsent deliveries and invalidates response links.

**Effective level** = the lower of `level` and `AssistantAccessSettings.maxLevel`, calculated on each request and never stored.

## AssistantNotificationPreference

One per delegation, created on acceptance.

| Field | Type | Rules |
|---|---|---|
| `delegationId` | UUID, PK, FK | Cascade |
| `product` | `AssistantChatProduct?` | Visible to the principal |
| `chatUrlEncrypted` | String? | Never returned by any endpoint |
| `channelVersion` | Int | Increases when the channel changes or is cleared |
| `notifyNewRequest`, `notifyCancellation`, `notifyReschedule` | Boolean | Default true |
| `digestEnabled` | Boolean | Default true |
| `updatedAt` | DateTime | |

The last delivery status comes from the latest `AssistantNotificationDelivery` row.

## AssistantNotificationDelivery

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | The only value placed in the task payload |
| `delegationId` | UUID, FK | Cascade |
| `bookingId` | Int, FK | Cascade |
| `event` | `AssistantNotificationEvent` | |
| `channelVersion` | Int | Must match the preference when sent |
| `status` | `AssistantDeliveryStatus` | |
| `attempts` | Int | Maximum 3 |
| `claimedAt`, `deliveredAt` | DateTime? | A claim expires after 2 minutes |
| `responseStatus`, `durationMs` | Int? | No response body or address stored |
| `failureReason` | String? | Fixed code, not free text |
| `createdAt` | DateTime | |

Unique (`delegationId`, `bookingId`, `event`). Index (`delegationId`, `createdAt`). A recurring series creates one delivery, for its first booking.

## AssistantResponseLink

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | |
| `tokenHash` | String, unique | SHA-256 of 32 random bytes |
| `delegationId` | UUID, FK | Cascade |
| `bookingId` | Int, FK | Cascade |
| `channel` | `AssistantLinkChannel` | |
| `channelVersion` | Int? | Required for `CHAT` |
| `expiresAt` | DateTime | Earlier of 7 days after sending and booking start |
| `usedAt`, `revokedAt` | DateTime? | |
| `createdAt` | DateTime | |

A link works only if all of these hold when used: not used, revoked or expired; the booking is still `PENDING`, has not started and still belongs to the principal; the delegation is active; the feature is on; and, for chat, the channel version matches.

## AssistantAccessSettings

Single row, `id = 1`.

| Field | Type | Default |
|---|---|---|
| `maxLevel` | `AssistantAccessLevel` | `FULL` |
| `maxAssistantsPerPrincipal` | Int, 1 to 1000 | 10 |
| `approvedChatDestinations` | String[] | Empty |
| `updatedById` | Int? | |
| `updatedAt` | DateTime | |

Destinations are exact hostnames, IP addresses or CIDR ranges. Wildcards are refused, as are ranges that lie entirely inside a never-reachable range.

## AssistantAccessRateEvent

`id` (BigInt), `kind`, `userId` (Int, no foreign key), `createdAt`. Indexes (`kind`, `createdAt`) and (`kind`, `userId`, `createdAt`). Rows older than 2 days are removed by the digest cron.

| Kind | Limit | Window |
|---|---|---|
| `JOIN_CODE_FAILURE` | 5 per account and 50 per instance | Rolling hour |
| `INVITATION_EMAIL` | 20 per principal | Rolling 24 hours |
| `SAMPLE_MESSAGE` | 10 per assistant | Rolling hour |

`userId` has no foreign key because a cascade would let someone erase their failed attempts by deleting the account.

## AssistantDigestLog

`assistantId` (FK, cascade), `localDate` (Date), `status` (`SENT`, `EMPTY`, `FAILED`), `createdAt`. Primary key (`assistantId`, `localDate`).

## BookingResponseClaim

`bookingId` (Int, PK, FK, cascade), `claimId` (UUID), `claimedAt`. A claim older than 5 minutes can be taken over. The holder deletes it when finished. A recurring series claims every pending booking of that organizer in one statement.

## Changes to existing models

| Model | Change |
|---|---|
| `User` | Relations only |
| `Booking` | Relations only; no new column |
| `BookingAudit` | Nullable `principalUuid`, `assistantUuid`, `delegationId`, without foreign keys, as the model already does for retention. Index (`principalUuid`, `timestamp`) |
| `BookingAuditContextSchema` | Optional `assistant: { route, displayName }`; `route` is `INBOX`, `ACTING_AS`, `CHAT_LINK` or `DIGEST_LINK` |
| `fieldSchema` (`packages/prisma/zod-utils.ts`) | Optional `showInNotifications`; missing means off |
| `Feature` | Seed `assistant-access`, disabled |

**Trigger**: after `users.locked` changes to true, end that user's active delegations on both sides and cancel their pending invitations, with the same field clearing as above.

## What each party can read

| Data | Principal | Assistant | Holder of a response link |
|---|---|---|---|
| Name and email of the other person | Yes | Principal's name and avatar | Principal's name |
| Invited email, join code, label | Yes | No | No |
| Chat product | Yes | Yes | No |
| Chat address | No | Host name only, after saving | No |
| Booking attendee and answers | Yes | Yes, as on the bookings page | Same fields as the message |
| Personal calendar event details | Own pages only | Never | Never |

## Retention

Ended delegations stay until either account is deleted. Booking history has no foreign key and survives. Migrations can be deployed before the code; a rollback of the code leaves unused tables and nullable columns.
