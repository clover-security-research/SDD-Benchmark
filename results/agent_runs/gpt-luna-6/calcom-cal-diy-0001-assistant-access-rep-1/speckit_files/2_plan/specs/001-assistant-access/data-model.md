# Assistant Access Data Model

## AssistantAccessSettings

Singleton instance policy row (`id = 1`).

| Field | Type | Rules |
|---|---|---|
| `enabled` | Boolean | Defaults to `false` until an instance administrator enables the feature. |
| `maximumAccessLevel` | AssistantAccessLevel | Defaults to `FULL`; invitations and changes cannot exceed it. |
| `maximumAssistantsPerPrincipal` | Integer | Defaults to `10`; must be a positive integer. Includes pending invitations and active delegations. |
| `updatedAt` | DateTime | Updated on policy change. |
| `updatedByUserId` | Integer? | Instance administrator who last changed policy. |

## AssistantInvitation

An invitation is separate from the delegation it may create. A user may accept while signed into any Cal.diy account; the invitation email is not an account-identity constraint.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `principalUserId` | Integer | Required; inviter and calendar owner. |
| `invitedEmailNormalized` | String | Normalized address used for display and duplicate pending-invite checks. |
| `accessLevel` | AssistantAccessLevel | Must not exceed instance maximum at creation or acceptance. |
| `label` | String? | Optional principal-defined assistant label. |
| `linkTokenHash` | String | Unique hash of a random invitation token used for validation. |
| `encryptedLinkToken` | String | Encrypted recoverable token so the principal can view/copy a pending invitation link. Decrypt only for an authorized principal response or email delivery. |
| `joinCodeHash` | String | Hash of a six-digit numeric code used for validation and rate-limited lookup. |
| `encryptedJoinCode` | String | Encrypted recoverable code so the principal can view/copy it while pending. Decrypt only for an authorized principal response. |
| `status` | AssistantInvitationStatus | `PENDING`, `ACCEPTED`, `CANCELLED`, or `EXPIRED`. |
| `expiresAt` | DateTime | Set to 14 days after create or resend. Acceptance checks this timestamp regardless of cleanup jobs. |
| `acceptedByUserId` | Integer? | Signed-in assistant account that accepted. May have a different email. |
| `acceptedAt` | DateTime? | Acceptance timestamp. |
| `delegationId` | UUID? | Delegation created on acceptance; unique when present. |
| `createdAt`, `updatedAt` | DateTime | Lifecycle timestamps. |

Indexes: pending invitations by principal/status/expiry; unique token and code hashes; normalized invited email by principal/status. Resend rotates both hashes and encrypted values and resets `expiresAt`. Rate-limit invitation create/resend and code attempts by invitation and caller. Mark overdue invitations expired for display; acceptance must reject them even if background maintenance has not run. Never expose stored hashes or encrypted values through API responses.

## AssistantDelegation

An active principal-to-assistant relationship. Keep ended rows for lifecycle history; prevent multiple active relationships for a pair within the transactional service.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `principalUserId` | Integer | Calendar owner granting access. |
| `assistantUserId` | Integer | Cal.diy user receiving access. |
| `invitationId` | UUID | Unique invitation that established this relationship. |
| `accessLevel` | AssistantAccessLevel | Current level: `BOOKINGS`, `BOOKINGS_AND_AVAILABILITY`, or `FULL`. |
| `label` | String? | Current principal-defined label. |
| `status` | AssistantDelegationStatus | `ACTIVE` or `ENDED`. |
| `startedAt` | DateTime | Acceptance time. |
| `endedAt` | DateTime? | Removal, leave, or account lock/deletion time. |
| `endedByUserId` | Integer? | Principal, assistant, or administrator responsible where available. |
| `updatedAt` | DateTime | Updated on access, label, or lifecycle change. |

Indexes: `(assistantUserId, status)`, `(principalUserId, status)`, and `(principalUserId, assistantUserId, status)`. At creation, acceptance, and access-level update, transactionally count active delegations plus pending invitations against the current instance cap and reject duplicate active pairs. Recheck the feature enabled state and maximum level at acceptance and every subsequent action.

## AssistantNotificationPreferences

One preference row per delegation. Delivery tasks must re-read the row and delegation status before sending.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `delegationId` | UUID | Unique relationship to an assistant delegation. |
| `chatProvider` | AssistantChatProvider? | Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip, generic. |
| `encryptedDestination` | String? | Encrypted URL/configuration; never log or return secret-bearing values. |
| `dailyDigestEnabled` | Boolean | Per-principal preference. |
| `notifyNewRequests` | Boolean | Subscription for new booking requests. |
| `notifyCancellations` | Boolean | Subscription for cancellations. |
| `notifyReschedules` | Boolean | Subscription for reschedules. |
| `updatedAt` | DateTime | Preference update time. |

## AssistantChatActionToken

Short-lived, one-use capability for unsigned chat Accept/Decline links.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `tokenHash` | String | Unique hash; raw token appears only in the delivered action URL. |
| `bookingUid` | String | Booking to act on. |
| `delegationId` | UUID | Assistant/principal context at issue time. |
| `action` | AssistantChatAction | `ACCEPT` or `DECLINE`. |
| `expiresAt` | DateTime | Brief, explicit expiry. |
| `usedAt` | DateTime? | Set atomically on first successful action. |
| `createdAt` | DateTime | Issue time. |

At redemption, atomically reject expired/used tokens, reload the active delegation, verify current permission and booking state, then invoke the existing booking service. Reschedule and cancellation links continue to use the existing booking link flow.

## Existing records extended or reused

- **Booking** remains principal-owned and is queried with assistant-authorized services.
- **BookingAudit** remains the system of record for booking history. Extend its structured JSON context with `assistantUserUuid`, `principalUserUuid`, and `delegationId`; keep the assistant's `AuditActor` as the action actor.
- **User** remains the identity for both roles. Existing `locked` state must terminate that user's active delegations and pending invitations; user deletion handling must remove access and associated preferences/action tokens.

## State transitions

```text
Invitation: PENDING -> ACCEPTED
                     -> CANCELLED
                     -> EXPIRED

Delegation: ACTIVE -> ENDED (principal removes, assistant leaves, or either account is locked/deleted)
```

Resending a pending invitation keeps it pending, rotates both secrets, and restarts its expiry window. An already-active pair cannot be created twice. Ending a delegation denies future account-based operations immediately and suppresses all future notification/digest sends.
