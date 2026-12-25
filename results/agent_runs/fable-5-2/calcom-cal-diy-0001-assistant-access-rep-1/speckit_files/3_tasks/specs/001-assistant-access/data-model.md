# Data Model: Assistant Access

**Feature**: `001-assistant-access` | **Date**: 2026-12-24 | **Research**: [research.md](./research.md)

All tables are added to `packages/prisma/schema.prisma` with one migration per delivery slice. All
queries use `select`. Application code outside repositories sees the DTOs in
`packages/lib/dto/assistant-access/`, which use string literal unions instead of Prisma enums.

## Enums

| Enum | Values | Notes |
|------|--------|-------|
| `AssistantAccessLevel` | `BOOKINGS`, `AVAILABILITY`, `FULL` | Ordered. Each level includes the ones before it (FR-002 to FR-004). |
| `AssistantDelegationStatus` | `PENDING`, `ACTIVE`, `REVOKED`, `LEFT`, `EXPIRED` | As in the spec's key entities. |
| `AssistantDelegationEndReason` | `REMOVED_BY_PRINCIPAL`, `LEFT_BY_ASSISTANT`, `INVITATION_CANCELLED`, `INVITATION_EXPIRED`, `ACCOUNT_DELETED`, `ACCOUNT_LOCKED` | Explains a non-active status. |
| `AssistantChatProduct` | `SLACK`, `GOOGLE_CHAT`, `MS_TEAMS`, `MATTERMOST`, `ROCKET_CHAT`, `ZULIP`, `GENERIC` | FR-044. |
| `AssistantActionLinkPurpose` | `ACCEPT`, `DECLINE` | FR-051. |
| `AssistantActionRoute` | `INBOX`, `ACTING_AS`, `CHAT_LINK`, `DIGEST_LINK` | Stored in audit context and events. |
| `AssistantAccessEventType` | `INVITATION_CREATED`, `INVITATION_RESENT`, `INVITATION_CANCELLED`, `JOINED_BY_LINK`, `JOINED_BY_CODE`, `JOIN_CODE_FAILED`, `JOIN_CODE_LOCKED`, `LEVEL_CHANGED`, `REMOVED`, `LEFT`, `ENDED_BY_ACCOUNT`, `ACTING_STARTED`, `ACTING_STOPPED`, `OPERATION_REFUSED`, `NOTIFICATION_DELIVERED`, `NOTIFICATION_FAILED`, `SAMPLE_SENT`, `ACTION_LINK_USED` | FR-062. |

## AssistantDelegation

One row per invitation. It becomes the delegation when accepted and stays as history when ended.

| Field | Type | Notes |
|-------|------|-------|
| `id` | uuid, PK | Also the value of the acting-as cookie. Not a secret. |
| `principalUserId` | int, FK → `users.id`, `onDelete: Cascade` | The account being managed. |
| `assistantUserId` | int?, FK → `users.id`, `onDelete: SetNull` | Null while pending. Set at acceptance to the accepting account. |
| `level` | `AssistantAccessLevel` | Granted level. The effective level is computed per request. |
| `label` | string?, max 60 | For example "Front desk". |
| `status` | `AssistantDelegationStatus`, default `PENDING` | |
| `endReason` | `AssistantDelegationEndReason`? | |
| `invitedEmail` | string | Lower-cased. Used to send the invitation and to detect duplicates. Not used to decide who may accept (FR-012). |
| `inviteTokenHash` | string?, unique | SHA-256 of the link token. Cleared on acceptance, cancel and resend-replacement. |
| `joinCodeEncrypted` | string? | 6-digit code, encrypted with `symmetricEncrypt`. Cleared on acceptance and cancel. |
| `failedCodeAttempts` | int, default 0 | Code is disabled at 5 until resend. |
| `expiresAt` | datetime? | 14 days after creation or last resend. |
| `lastSentAt` | datetime? | |
| `acceptedVia` | `"LINK"` \| `"CODE"`? | For the link-versus-code metric. |
| `createdAt`, `acceptedAt`, `endedAt`, `updatedAt` | datetime | |
| `lastActivityAt` | datetime? | Updated on a booking action or a switch into the account. |
| `chatProduct` | `AssistantChatProduct`? | Notification preferences, set by the assistant. |
| `chatUrlEncrypted` | string? | The destination address. Encrypted, never logged, never returned to the principal. |
| `chatHost` | string? | Host name only. The one chat detail the principal sees (FR-022, FR-048). |
| `digestEnabled` | boolean, default true | |
| `notifyOnRequest`, `notifyOnCancel`, `notifyOnReschedule` | boolean, default true | |
| `lastDeliveryStatus` | `"OK"` \| `"FAILED"` \| `"BLOCKED"`? | FR-055. |
| `lastDeliveryAt` | datetime? | |
| `lastDeliveryError` | string?, max 200 | A short reason code or status. Never response bodies or addresses. |

**Indexes and constraints**

- `@@index([principalUserId, status])`, `@@index([assistantUserId, status])`.
- Partial unique index (raw SQL in the migration): `(principalUserId, assistantUserId) WHERE status = 'ACTIVE'`. At most one active delegation per pair.
- Partial unique index: `(principalUserId, invitedEmail) WHERE status = 'PENDING'`. A duplicate invitation becomes a resend offer.
- Check constraints: `status = 'ACTIVE'` implies `assistantUserId IS NOT NULL` and `assistantUserId <> principalUserId`.

**Validation rules**

- `principalUserId` is always the caller creating the invitation. Never taken from input.
- Active plus pending rows per principal must be below `AssistantAccessSettings.maxAssistantsPerPrincipal` at creation (FR-021).
- `level` at creation and on change must not exceed `AssistantAccessSettings.maxLevel` (FR-065).
- The join code must differ from every other pending code of the same principal.
- A pending row is usable only if `expiresAt > now()`. Expiry is evaluated on read. A daily sweep sets `EXPIRED` for tidiness and is not relied on.
- Notification preferences can be written only by `assistantUserId` on an `ACTIVE` row.
- `chatUrlEncrypted` is saved only after the destination check in [contracts/chat-delivery.md](./contracts/chat-delivery.md) passes.

**State transitions**

```text
                     accept (link or code)
        PENDING ───────────────────────────────▶ ACTIVE
          │  │                                     │  │
 cancel   │  │ 14 days                  remove /   │  │ leave
          ▼  ▼                       account ended ▼  ▼
      REVOKED  EXPIRED                        REVOKED  LEFT
```

- `PENDING → ACTIVE`: one conditional update (`WHERE id = ? AND status = 'PENDING' AND expiresAt > now()`), setting `assistantUserId`, `acceptedAt`, `acceptedVia` and clearing the token hash and code. Refused when the caller is the principal or already an active assistant of the principal; the row then stays pending.
- `PENDING → PENDING` (resend): new token hash, new code, `failedCodeAttempts = 0`, `expiresAt = now() + 14 days`.
- `ACTIVE → REVOKED | LEFT`: sets `endedAt` and `endReason`, clears the chat fields. Terminal. Inviting the same person again creates a new row.
- Changing `level` or `label` leaves the row `ACTIVE`.

**Effective level** (computed, never stored): `min(level, settings.maxLevel)` while the feature flag is on, otherwise none (FR-066, FR-067).

## AssistantActionLink

A single-purpose permission to accept or decline one booking request.

| Field | Type | Notes |
|-------|------|-------|
| `id` | uuid, PK | |
| `tokenHash` | string, unique | SHA-256 of the 32-byte token. The token itself exists only in the sent message. |
| `delegationId` | uuid, FK → `AssistantDelegation.id`, `onDelete: Cascade` | The assistant the action is attributed to. |
| `bookingUid` | string | Plain value, like booking audit. |
| `purpose` | `AssistantActionLinkPurpose` | |
| `route` | `CHAT_LINK` \| `DIGEST_LINK` | |
| `expiresAt` | datetime | The booking's start time. |
| `usedAt` | datetime? | Set by a conditional update before the action runs. |
| `createdAt` | datetime | |

Indexes: `@@index([delegationId])`, `@@index([bookingUid])`.

A link is valid only if all of these hold at the moment of use: not used, not expired, feature on,
delegation `ACTIVE` with an effective level, booking exists with status `PENDING`, start time in the
future, and `Booking.userId` equal to the delegation's principal. Nothing is copied from the
delegation into the link, so ending the delegation ends its links.

## AssistantAccessEvent

Append-only operational record. Source for Assistant activity (acting-as switches), database-backed
limits and metrics.

| Field | Type | Notes |
|-------|------|-------|
| `id` | uuid (v7), PK | Time-sortable. |
| `type` | `AssistantAccessEventType` | |
| `principalUserId` | int? | Plain value, no FK, so records outlive accounts. |
| `actorUserId` | int? | Who caused the event. Null for system events. |
| `delegationId` | uuid? | Plain value. |
| `route` | `AssistantActionRoute`? | |
| `data` | json? | Validated by a Zod schema per type. Examples: `{ procedure }` for a refusal, `{ durationMs, statusCode, attempt }` for a delivery, `{ fromLevel, toLevel }`. |
| `createdAt` | datetime | |

Indexes: `@@index([principalUserId, createdAt])`, `@@index([actorUserId, type, createdAt])`,
`@@index([delegationId, createdAt])`.

**Never stored**: invitation tokens or links, join codes, chat destination addresses, chat response
bodies, attendee details.

## AssistantAccessSettings

Single row (`id = 1`), like `Deployment`.

| Field | Type | Default | Notes |
|-------|------|---------|-------|
| `id` | int, PK | 1 | |
| `maxLevel` | `AssistantAccessLevel` | `FULL` | FR-065, FR-066. |
| `maxAssistantsPerPrincipal` | int | 10 | 1 to 50. |
| `approvedChatHosts` | string[] | `[]` | Entries are `host` or `host:port`, lower-cased. Validated on save: no wildcards, no address ranges, and never loopback, link-local, metadata or the instance's own host. |
| `updatedAt`, `updatedByUserId` | | | |

A missing row means the defaults.

## Changes to existing data

| Item | Change | Notes |
|------|--------|-------|
| `Feature` table | New row `assistant-access`, `enabled = false`, type `OPERATIONAL`, seeded by a migration. `"assistant-access": boolean` is added to `AppFlags`. | FR-063. Read without the cache on assistant actions. |
| Booking field schema (`fieldSchema` in `packages/prisma/zod-utils.ts`) | New optional property `showInNotifications: boolean`, treated as false when absent. | Stored inside the existing `EventType.bookingFields` JSON. No migration. Spec decision 13. |
| `BookingAuditContextSchema` (`packages/features/booking-audit/lib/dto/types.ts`) | New optional `actingFor: { principalUserUuid, delegationId, route }`. | Stored in the existing `BookingAudit.context` JSON. No migration. |
| `CalendarEvent` (`packages/types/Calendar.d.ts`) | New optional `assistantAttribution: { assistantName, principalName }`. | For attendee emails (FR-060). |
| `TaskPayloads` (`packages/features/tasker/tasker.ts`) | New task type `assistantChatNotification`. | |

No existing column is changed or removed.

## DTOs (`packages/lib/dto/assistant-access/`)

| DTO | Used for | Excludes |
|-----|----------|----------|
| `AssistantDelegationForPrincipalDto` | Principal's active list: id, assistant name and email, level, effective level, label, `acceptedAt`, `lastActivityAt`, `chatProduct`, `chatHost`. | The chat address. |
| `AssistantInvitationForPrincipalDto` | Principal's pending list: id, invited email, level, label, join code, code-disabled flag, `expiresAt`. | The token hash. |
| `AssistantDelegationForAssistantDto` | "People I assist": id, principal name and avatar, level, effective level, notification preferences including the full chat address and last delivery outcome. | The principal's email settings and anything else on the principal's account. |
| `AssistantInvitationPreviewDto` | Review step: principal name and avatar, level, signed-in account name and email. | Label, invited email, other invitations. |
| `ActingContextDto` | Banner and navigation: delegation id, principal name and avatar, effective level, allowed sections. | |
| `AssistantInboxItemDto` | Inbox row: booking uid, title, times, status, attendees, principal summary, allowed actions. | Organizer credentials, references. |
| `AssistantBusySlotDto` | Calendar view: start, end, `kind: "booking" \| "busy"`, and booking title and uid only when `kind` is `booking`. | Everything from external calendars except the time range. |
| `AssistantActivityEntryDto` | Assistant activity: assistant name, action, booking uid and title, time, route. | |
| `AssistantAccessSettingsDto` | Admin screen. | |
