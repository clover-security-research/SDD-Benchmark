# Data Model: Booking Replies

This design adds booking-scoped conversation and inbound-processing records to PostgreSQL through Prisma. Names below are proposed model/field names for the implementation phase.

## Booking reply address

**Purpose**: Stable routing address for replies to every booking email.

| Field | Type | Rules |
|---|---|---|
| `id` | String / UUID | Primary key |
| `bookingUid` | String | Unique; relation to `Booking.uid`; indexed; cascade with booking deletion |
| `token` | String | Unique opaque value; generated once; never exposed by booking read APIs |
| `createdAt` | DateTime | Creation timestamp |

The local part contains the opaque token. The active inbound domain is supplied by server configuration. The token is retained when replies are temporarily disabled so a later reply can receive the unavailable-address response. If booking deletion cascades the address away, the endpoint responds with the standard unknown-address notice without exposing whether a booking existed.

## Conversation message

**Purpose**: Visible, plain-text conversation item associated with one booking. A seated time slot is one Booking, so seats share this relation.

| Field | Type | Rules |
|---|---|---|
| `id` | String / UUID | Primary key |
| `bookingUid` | String | Required relation to `Booking.uid`; indexed with creation time |
| `senderEmail` | String | Normalized mailbox used for attribution and sender exclusion |
| `senderName` | String? | Display only when existing visibility rules permit |
| `senderRole` | Enum | `HOST`, `ATTENDEE`, `GUEST`, `SEAT_ATTENDEE`, `OUTSIDE` |
| `body` | String | Plain text; maximum 10,000 characters after extraction |
| `source` | Enum | `EMAIL`, `HOST_UI` |
| `provider` | Enum? | Provider for inbound email; null for host UI |
| `providerMessageId` | String? | Inbound provider identity, for support/audit |
| `command` | Enum? | `CANCEL`, `CONFIRM`, `DECLINE`; null for ordinary messages |
| `commandOutcome` | Enum? | `SUCCEEDED`, `UNAUTHORIZED_AS_MESSAGE`, `INCOMPATIBLE_STATE`, `FAILED` |
| `attachmentCount` | Int | Default 0; non-negative; only count, never attachment content |
| `createdAt` | DateTime | Default now; indexed for conversation pagination |

**Validation and state rules**:

- A message must reference an existing booking and is visible only through that booking's existing permission rules.
- An inbound message's provider/message ID must be idempotent; enforce uniqueness with the inbound record's provider and provider message ID rather than allowing a retry to execute a second command.
- All accepted email replies, including recognized command attempts, are represented so participants can understand the action. An unauthorized recognized command is stored as an ordinary conversation message and has no state-changing effect.
- `body` contains extracted new text, not quoted history; HTML is reduced to readable plain text. Truncate after extraction to the 10,000-character maximum.
- Message list/read APIs apply seated-event and organizer email visibility before returning sender name/address or any participant metadata.

## Booking reply thread reference

**Purpose**: Resolve the spec's third matching path when a reply has no usable address token or subject UID but includes a recognized reference to an outbound booking email.

| Field | Type | Rules |
|---|---|---|
| `id` | String / UUID | Primary key |
| `bookingUid` | String | Required relation to `Booking.uid`; indexed |
| `messageId` | String | Normalized outbound RFC Message-ID; unique |
| `createdAt` | DateTime | Creation timestamp |

Booking email rendering/sending assigns a stable Message-ID and records it against the booking. Inbound `In-Reply-To` and `References` values are normalized before lookup. References that resolve to different bookings produce an ambiguous match and are not attached.

## Inbound email record

**Purpose**: Body-free operational record for recent delivery outcomes and troubleshooting.

| Field | Type | Rules |
|---|---|---|
| `id` | String / UUID | Primary key |
| `provider` | Enum | `POSTMARK`, `MAILGUN`, `SENDGRID`, `CUSTOM` |
| `providerMessageId` | String | Provider ID or deterministic digest fallback |
| `senderAddress` | String | Sender mailbox from the normalized envelope |
| `destinationAddress` | String | Matched inbound alias; redact token in operator display |
| `subject` | String | Subject only; limit stored length to prevent oversized metadata |
| `receivedAt` | DateTime | Provider/receipt time; indexed descending |
| `status` | Enum | `RECEIVED`, `PROCESSED`, `IGNORED`, `UNMATCHED`, `DISABLED`, `FAILED`, `RELAY_LIMITED` |
| `bookingUid` | String? | Matched booking UID; non-FK is acceptable for diagnostics after booking deletion |
| `errorSummary` | String? | Sanitized bounded error code/summary; no body or raw headers |
| `createdAt` | DateTime | Record creation timestamp; used by cleanup |

**Retention**: Delete records after 30 days. The operator page shows the 50 newest records. Never persist raw MIME, text/HTML content, attachment bytes, or complete provider payload in this model. Accepted conversation text remains only as the Conversation's content under existing booking access controls.

**Idempotency**: Unique composite key on `(provider, providerMessageId)`. If a provider omits its message ID, derive a stable digest from normalized message identity fields. Do not use message bodies as an operational display or diagnostic field.

## Daily relay counter

**Purpose**: Enforce FR-014 under concurrent receives.

| Field | Type | Rules |
|---|---|---|
| `bookingUid` | String | Relation to booking; part of primary/unique key |
| `utcDate` | Date | UTC calendar day; part of primary/unique key |
| `relayedCount` | Int | Non-negative; atomically increment only while below 50 |
| `updatedAt` | DateTime | Updated on reservation |

A transactionally guarded increment reserves one relay slot per conversation message (not per recipient email) before fan-out. Exhausted attempts are recorded as `RELAY_LIMITED`; no later message is relayed once 50 is reserved for the booking/day. Host UI messages count toward the same limit.

## Settings

| Owner | Field | Default / meaning |
|---|---|---|
| User (booking host/owner) | `bookingRepliesEnabled: Boolean` | `true`; global host control |
| EventType | `bookingRepliesEnabled: Boolean?` | `null` inherits User value; `true` or `false` explicitly overrides |

Effective availability requires a configured instance inbound domain/provider and the resolved setting (`event-type override ?? host value`). Disabled addresses remain resolvable to the unavailable-address response, but do not create messages or execute commands.

## Relationships and lifecycle

```text
User 1 ─── * EventType
Booking 1 ─── 0..1 BookingReplyAddress
Booking 1 ─── * ConversationMessage
Booking 1 ─── * BookingReplyThreadReference
Booking 1 ─── * BookingDailyRelayCounter
InboundEmailRecord 0..1 ─── Booking (diagnostic UID; may be retained after booking deletion)
Booking 1 ─── * BookingSeat ─── 1 Attendee
```

Booking action outcomes should also be recorded using the existing booking audit service, with an actor derived from the recognized user/attendee/guest identity and the inbound address retained as the action context. The conversation message records the raw replying mailbox for its own attribution and duplicate-command audit trail.
