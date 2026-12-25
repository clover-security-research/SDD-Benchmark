# Phase 1 Data Model: Assistant Access

**Feature**: `001-assistant-access` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All tables are added to `packages/prisma/schema.prisma` following the conventions of recent models
(`uuid(7)` ids, `createdAt`/`updatedAt`, explicit `@@index`). Field lists describe shape and rules; exact
Prisma syntax is written during implementation. Database access is confined to repository classes in
`packages/features/assistant-access/repositories/`; services receive DTOs.

## Entity overview

```text
User (principal) 1 ──── * AssistantDelegation * ──── 0..1 User (assistant)
                                 │ 1
                                 ├──── 0..1 AssistantNotificationPreference
                                 └──── *    AssistantActivity (delegation reference nullable)

AssistantAccessSettings   single row, instance-wide
AssistantThrottleEvent    append-only counters for attempt limiting
Feature('assistant-access')            existing table, new seeded row
EventType.bookingFields[].includeInAssistantNotifications   existing JSON, new optional key
BookingAudit.context.assistant         existing JSON, new optional key
```

## Enums

| Enum | Values | Notes |
|---|---|---|
| `AssistantAccessLevel` | `BOOKINGS`, `BOOKINGS_AND_AVAILABILITY`, `FULL` | Ordered; each level includes the previous one. Capabilities per level are code constants ([contracts/authorization.md](./contracts/authorization.md)), not data. |
| `AssistantDelegationStatus` | `PENDING`, `ACTIVE`, `REVOKED`, `LEFT`, `EXPIRED`, `CANCELLED` | `CANCELLED` = a pending invitation withdrawn by the principal; the spec's five states plus this distinction for listings. |
| `AssistantDelegationEndReason` | `PRINCIPAL_REMOVED`, `ASSISTANT_LEFT`, `INVITATION_CANCELLED`, `INVITATION_EXPIRED`, `ACCOUNT_LOCKED` | Account deletion removes the row by cascade. |
| `AssistantChatKind` | `SLACK`, `GOOGLE_CHAT`, `MICROSOFT_TEAMS`, `MATTERMOST`, `ROCKET_CHAT`, `ZULIP`, `GENERIC` | |
| `AssistantActivityRoute` | `INBOX`, `ACTING_AS`, `CHAT`, `DIGEST` | |
| `AssistantActivitySubject` | `BOOKING`, `SCHEDULE`, `OUT_OF_OFFICE`, `HOLIDAY`, `TRAVEL_SCHEDULE`, `EVENT_TYPE`, `SELECTED_CALENDAR` | |

DTOs in `packages/lib/dto/` mirror these as string-literal unions (no Prisma enum imports outside repositories).

## AssistantDelegation

The relationship by which one principal grants one assistant access. Also holds the invitation while pending.

| Field | Type | Rules |
|---|---|---|
| `id` | uuid(7) | Primary key. Also the value of the acting-as selector cookie. |
| `principalId` | Int → `User` | Required. `onDelete: Cascade`. |
| `assistantId` | Int? → `User` | Null while pending; set on acceptance. `onDelete: Cascade`. |
| `invitedEmail` | String | Lower-cased, trimmed. Kept after acceptance so the principal can see a mismatch (FR-010). |
| `level` | `AssistantAccessLevel` | Granted level. The *effective* level is `min(level, settings.maxLevel)` computed at use (FR-055). |
| `label` | String? | ≤ 60 characters, plain text. Shown only inside the app, never in e-mails. |
| `status` | `AssistantDelegationStatus` | Default `PENDING`. |
| `endReason` | `AssistantDelegationEndReason?` | Set with any terminal status. |
| `inviteTokenHash` | String? unique | SHA-256 (hex) of the 32-byte link secret. Null unless `PENDING`. |
| `joinCodeHmac` | String? unique | HMAC-SHA256 of the 6-digit code. Null unless `PENDING` and a code is live. |
| `joinCodeExpiresAt` | DateTime? | `issue time + 30 min`. |
| `expiresAt` | DateTime | `createdAt` or last resend `+ 14 days`. Meaningful only while `PENDING`. |
| `acceptedVia` | `LINK` \| `CODE` \| null | For SC-012 reporting. |
| `acceptedAt` | DateTime? | "Assistant since". |
| `endedAt` | DateTime? | |
| `lastActivityAt` | DateTime? | Updated with each recorded action (FR-013 "last activity"). |
| `createdAt`, `updatedAt` | DateTime | |

**Indexes and constraints**

- `@@index([principalId, status])`, `@@index([assistantId, status])`, `@@index([status, expiresAt])`.
- Partial unique index (raw SQL in the migration): `(principalId, assistantId) WHERE status = 'ACTIVE'` — at
  most one active delegation per pair (FR-011).
- Partial unique index: `(principalId, invitedEmail) WHERE status = 'PENDING'` — one pending invitation per
  address per principal (FR-011).
- Check constraint: `principalId <> assistantId`.

**Validation rules (service layer)**

- Invite: e-mail syntactically valid; not the principal's own address (primary or secondary); level ≤
  `settings.maxLevel`; `count(ACTIVE or PENDING for principal) < settings.maxAssistantsPerPrincipal`;
  no pending invitation to that address; the address does not belong to an already-active assistant of this
  principal — refused with the same wording as a duplicate pending invitation, so the response does not
  disclose account existence beyond what the principal's own list already shows (FR-012).
- Accept: caller is signed in, is not the principal, is not already an active assistant of the principal;
  principal exists and is not locked; assistant count for the principal ≤ limit; level is not raised by the
  caller.
- Level change: only by the principal, only on `ACTIVE`, new level ≤ `settings.maxLevel`.

**State transitions**

```text
                 resend (new token, new expiresAt, code cleared)
                      ┌────┐
                      ▼    │
   invite ──────► PENDING ─┴─ accept (link or code) ──────► ACTIVE
                      │                                       │
          cancel ─────┼──► CANCELLED        principal removes ├──► REVOKED
          14 days ────┴──► EXPIRED          assistant leaves  ├──► LEFT
                                            either locked     └──► REVOKED (endReason ACCOUNT_LOCKED)
   either account deleted at any time ──► row removed (cascade)
```

Terminal states are final. Re-inviting creates a new row (User Story 3, scenario 6). Every transition is a
conditional update on the expected current status, so concurrent attempts cannot both succeed. Leaving
`PENDING` always nulls `inviteTokenHash`, `joinCodeHmac` and `joinCodeExpiresAt` (FR-005).

## AssistantNotificationPreference

Per delegation, owned by the assistant. Created with defaults when the delegation becomes active.

| Field | Type | Rules |
|---|---|---|
| `id` | uuid(7) | |
| `delegationId` | uuid → `AssistantDelegation`, unique | `onDelete: Cascade`. |
| `chatKind` | `AssistantChatKind?` | Null = no chat destination. |
| `chatUrlEncrypted` | String? | `symmetricEncrypt` of the normalised URL. Decrypted only by the delivery code. Never selected by list/read queries. |
| `chatUrlHmac` | String? | HMAC-SHA256 of the normalised URL; groups identical destinations (FR-046). Indexed. |
| `chatUrlMasked` | String? | Display string: host plus the last four characters, e.g. `hooks.slack.com/…k3Qz` (FR-042). |
| `digestEnabled` | Boolean | Default `true`. |
| `notifyNewRequest`, `notifyCancellation`, `notifyReschedule` | Boolean | Default `true` each. |
| `lastDeliveryAt` | DateTime? | |
| `lastDeliveryStatus` | `OK` \| `FAILED` \| null | |
| `lastDeliveryDurationMs` | Int? | |
| `consecutiveFailures` | Int | Default 0; shown to the assistant when > 0 after retries are exhausted (FR-049). |
| `lastDigestLocalDate` | String? | `YYYY-MM-DD` in the assistant's time zone; prevents a second digest the same day. |
| `createdAt`, `updatedAt` | DateTime | |

**Rules**: only the delegation's assistant may read or write it; the principal never sees any column. Saving a
destination runs the destination policy (research § 7) before storing. Clearing the destination nulls the
three `chatUrl*` columns together. The row is unreachable once the delegation is not `ACTIVE` (queries always
join on status).

## AssistantActivity

An attributable record of one action an assistant took for a principal (FR-035, FR-037, FR-038).

| Field | Type | Rules |
|---|---|---|
| `id` | uuid(7) | |
| `principalId` | Int → `User` | `onDelete: Cascade`. |
| `assistantId` | Int? → `User` | `onDelete: SetNull`. |
| `assistantName` | String | Snapshot at action time, so the record survives account deletion. |
| `delegationId` | uuid? → `AssistantDelegation` | `onDelete: SetNull`. |
| `route` | `AssistantActivityRoute` | |
| `action` | String | Stable key, e.g. `booking.confirmed`, `booking.declined`, `booking.cancelled`, `booking.rescheduled`, `booking.reschedule_requested`, `booking.guests_added`, `booking.location_changed`, `booking.no_show_marked`, `schedule.created|updated|deleted`, `ooo.saved|deleted`, `holiday.settings_updated|toggled`, `travel_schedule.updated`, `event_type.created|updated|reordered`, `selected_calendar.added|removed`. Translated for display. |
| `subjectType` | `AssistantActivitySubject` | |
| `subjectId` | String | Booking uid, schedule id, event-type id, … |
| `subjectLabel` | String? | Short snapshot (booking title, schedule name) ≤ 120 characters. No attendee e-mail addresses. |
| `createdAt` | DateTime | |

**Indexes**: `@@index([principalId, createdAt])`, `@@index([delegationId])`.

**Rules**: insert-only. Visible only to the principal, filtered to the last 90 days; rows older than 90 days
are purged by the scheduled sweep. Booking actions are *also* written to `BookingAudit` (below) so they appear
in booking history.

## AssistantAccessSettings

Single-row instance configuration (pattern: `Deployment`).

| Field | Type | Default | Rules |
|---|---|---|---|
| `id` | Int | `1` | Fixed. |
| `maxLevel` | `AssistantAccessLevel` | `FULL` | Applied when granting, changing and using access (FR-055). |
| `maxAssistantsPerPrincipal` | Int | `10` | 1–100. Counts `ACTIVE` + `PENDING`. |
| `allowedInternalChatHosts` | String[] | `[]` | Lower-cased hostnames or IP literals; ≤ 50 entries; no scheme, port, path or wildcard; the instance's own host, loopback names and metadata hosts are rejected on save. |
| `updatedAt`, `updatedById` | | | |

A missing row means defaults. On/off is **not** stored here; it is the `assistant-access` row in `Feature`.

## AssistantThrottleEvent

Append-only rows counted over a sliding window. Used because the shared rate limiter is a no-op without Unkey
(research § 1.6).

| Field | Type | Rules |
|---|---|---|
| `id` | uuid(7) | |
| `kind` | `JOIN_CODE_FAILED` \| `INVITE_RESENT` \| `SAMPLE_SENT` | |
| `subjectKey` | String | `user:<id>`, `ip:<salted hash>`, `delegation:<id>` or `global`. Never a raw IP address, code or URL. |
| `createdAt` | DateTime | |

**Index**: `@@index([kind, subjectKey, createdAt])`.

| Limit | Window | Subjects |
|---|---|---|
| 5 failed code attempts | 15 min | per account, and per network origin |
| 50 failed code attempts | 15 min | instance-wide breaker |
| 3 resends | 60 min | per invitation |
| 5 sample messages | 10 min | per user |

When a limit is reached, further attempts are refused before the code is evaluated and are not counted, so the
ceiling is exact (≤ 20 code attempts per hour per subject, SC-008). Rows older than 24 hours are purged by the
sweep.

## Changes to existing data

| Where | Change | Migration |
|---|---|---|
| `Feature` | Seed row `('assistant-access', false, 'OPERATIONAL', …)` with `ON CONFLICT DO NOTHING`. Add the key to `AppFlags` and to `useFlags` initial data. | Yes (data) |
| `User` | Back-relations for delegations (as principal, as assistant) and activity. No new columns. | Schema only |
| `EventType.bookingFields` (JSON) | Optional `includeInAssistantNotifications: boolean` per field, default absent = false (FR-056). | None |
| `BookingAudit.context` (JSON) | Optional `assistant: { delegationId, principalUserUuid, route }` added to `BookingAuditContextSchema`. | None |
| `CalendarEvent` (type, not stored) | Optional `assistantAttribution: { assistantName, principalName, action, via: "app" \| "chat" \| "digest" }`. | None |
| `Task` | New task type `assistantChatNotification`; payload `{ kind, bookingUid, principalId, destinationHmac, attempt }` — ids only. | None |

No existing column is altered or removed. `Booking.cancelledBy` / `rescheduledBy` keep their meaning and, for
assistant actions, hold the principal's address (research § 6).

## Values that are never stored or returned

| Value | Stored as | Returned to |
|---|---|---|
| Invitation link secret | SHA-256 | Nobody after the e-mail is sent |
| Join code | HMAC | The principal, once, at issue |
| Chat destination URL | Encrypted + HMAC + mask | Mask only, to its owner |
| Accept/Decline token | Not stored (signed) | Only inside the message it was issued for |
| Network origin | Salted hash | Nobody |

## Derived values

- **Effective level** = `min(delegation.level, settings.maxLevel)`.
- **Assistant count** for a principal = rows with status `ACTIVE` or `PENDING` (and `expiresAt > now`).
- **Inbox "Needs action"** = principal-owned bookings with status `PENDING` and `endTime ≥ now`.
- **Inbox "Recent cancellations"** = principal-owned bookings with status `CANCELLED` or `REJECTED` updated in
  the last 7 days.
- **Accept/Decline link validity** = signature valid ∧ feature on ∧ delegation `ACTIVE` with effective level ≥
  `BOOKINGS` ∧ booking owned by the delegation's principal ∧ booking `PENDING` ∧
  `now < min(booking.startTime, issuedAt + 7 days)`.
