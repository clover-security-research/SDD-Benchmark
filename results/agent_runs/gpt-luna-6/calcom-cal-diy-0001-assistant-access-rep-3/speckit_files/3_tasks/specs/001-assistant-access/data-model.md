# Data Model: Assistant Access

This model is a design proposal for the implementation phase. Names are descriptive; the migration should follow the repository's Prisma naming and migration conventions. IDs and timestamps should use existing project defaults.

## AssistantAccessSettings

Singleton instance-wide configuration record.

| Field | Type | Rules |
|---|---|---|
| `id` | integer/singleton key | Exactly one active settings record per instance |
| `enabled` | boolean | Defaults to `false`; when false, all invitation, joining, acting-as, inbox, and notification entry points deny access |
| `maxAccessLevel` | access-level enum | Defaults to `FULL_CALENDAR_MANAGEMENT`; bounds new grants and upgrades |
| `maxAssistantsPerPrincipal` | positive integer | Defaults to 10; counts active assistants when creating/accepting a grant |
| `updatedAt` | datetime | Updated with each admin change |
| `updatedByUserId` | nullable user reference | Instance administrator who last changed the settings |

Validation: admin updates must use supported access-level values and a positive assistant limit. Settings updates and invitation acceptance must serialize or otherwise guard count checks so two concurrent acceptances cannot exceed the configured limit.

## AssistantDelegation

Represents an invitation and, after acceptance, the active or ended relationship. Keeping the invitation lifecycle and grant in one row makes acceptance atomic and allows the invitation to become the delegation without a gap.

| Field | Type | Rules |
|---|---|---|
| `id` | integer/UUID | Primary key |
| `principalUserId` | user reference | Calendar owner; cannot equal assistant after acceptance |
| `assistantUserId` | nullable user reference | Null while pending; set to authenticated accepting user |
| `invitedEmail` | normalized email string | Used to deliver invitation; does not constrain which authenticated account may accept |
| `status` | enum | `PENDING`, `ACTIVE`, `REVOKED`, `LEFT`, `EXPIRED` |
| `accessLevel` | enum | `BOOKINGS`, `BOOKINGS_AND_AVAILABILITY`, `FULL_CALENDAR_MANAGEMENT`; cannot exceed instance maximum |
| `label` | nullable string | Optional principal-defined role label; bounded length and plain text |
| `invitationTokenHash` | nullable string | Verification hash for link bearer token; removed/invalidated after acceptance, cancellation, expiry, or resend rotation |
| `joinCodeHash` | nullable string | Verification hash for six-digit numeric code; rotated on resend and invalidated on state transition |
| `joinCodeEncrypted` | nullable encrypted string | Allows the principal settings UI to display the current code; clear on acceptance, cancellation, expiry, or rotation |
| `expiresAt` | nullable datetime | Pending invitations expire 14 days after creation/resend |
| `createdAt` | datetime | Invitation/grant creation time |
| `acceptedAt` | nullable datetime | Set atomically on successful acceptance |
| `endedAt` | nullable datetime | Set on revoke, leave, lock, or account deletion |
| `endedByUserId` | nullable user reference | User or system action that ended the delegation |

Constraints and indexes:

- At most one active delegation per `(principalUserId, assistantUserId)` pair; prevent duplicate pending invitations for the same normalized email/principal. Use database uniqueness constraints/indexes, including partial unique indexes where historical ended rows must remain.
- Index `(principalUserId, status)`, `(assistantUserId, status)`, `(status, expiresAt)`, and unique invitation/code hashes while present.
- Acceptance requires `PENDING`, unexpired invitation, enabled feature, unlocked/non-deleted users, current instance limits, and no existing active pair. All checks and transition to `ACTIVE` occur atomically.
- Resend rotates both bearer values and expiry; prior values cannot be accepted.
- Revoke/leave and account lock/delete end access immediately and invalidate outstanding tokens/preferences for future dispatch.

## AssistantNotificationPreference

Per-delegation delivery configuration. A unique row per delegation keeps notification settings scoped to the principal the assistant serves.

| Field | Type | Rules |
|---|---|---|
| `delegationId` | delegation reference | Unique; only meaningful while delegation is active |
| `channel` | enum | Supported chat adapter: Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip, or generic JSON |
| `destinationEncrypted` | encrypted string | Server-only destination and any adapter secret; never included in API responses or logs |
| `notifyRequests` | boolean | User-controlled subscription |
| `notifyCancellations` | boolean | User-controlled subscription |
| `notifyReschedules` | boolean | User-controlled subscription |
| `dailyDigestEnabled` | boolean | User-controlled subscription; scheduled at 07:00 in assistant's time zone |
| `createdAt`, `updatedAt` | datetime | Audit preference changes |

Validation: destination must conform to the selected adapter's expected URL/configuration shape. Delivery is server-side and subject to deployment egress policy. Inactive delegations do not deliver notifications, regardless of stored preference values.

## AssistantDigestDelivery

Persisted idempotency/delivery record for daily digest sends.

| Field | Type | Rules |
|---|---|---|
| `id` | integer/UUID | Primary key |
| `delegationId` | delegation reference | Grant being summarized |
| `localDeliveryDate` | date | Assistant-local date for the 07:00 run |
| `scheduledFor` | datetime | UTC due instant corresponding to 07:00 in the assistant's time zone |
| `status` | enum | `PENDING`, `SENT`, `FAILED` |
| `attemptedAt` | nullable datetime | Last attempt time |
| `sentAt` | nullable datetime | Successful delivery time |
| `failureCode` | nullable string | Bounded, non-sensitive diagnostic category; no raw destination response |

Constraint: unique `(delegationId, localDeliveryDate)` prevents duplicate daily sends; index `(status, scheduledFor)` for due work. Recompute the next UTC due instant when the assistant time zone or daylight-saving offset changes. Before sending, recheck active grant, enabled feature, digest preference, and destination. Retry policy is bounded and delivery remains best-effort.

## Booking activity attribution

Extend the existing booking-audit context so each delegated action records:

- `actorUserId`: authenticated assistant who performed the action.
- `onBehalfOfUserId`: principal whose booking/calendar was affected.
- Existing action, source, operation, and booking identifiers.

The effective principal is not recorded as the sole actor. Booking history renders both identities, and attendee communication identifies delegated action according to the existing booking message conventions.

## Relationships

```text
AssistantAccessSettings (instance singleton)

User (principal) 1 ─── * AssistantDelegation * ─── 0..1 User (assistant until accepted)
                              │
                              ├── 0..1 AssistantNotificationPreference
                              ├── * AssistantDigestDelivery
                              └── * BookingAudit attribution references (actor + principal)
```
