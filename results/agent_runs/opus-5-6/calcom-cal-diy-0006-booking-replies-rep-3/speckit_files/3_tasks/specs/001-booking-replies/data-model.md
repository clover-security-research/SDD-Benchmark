# Data Model: Booking Replies

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All tables are new unless marked. The migration only adds, so it can ship before the code. Email addresses are stored trimmed and in lower case for matching.

## Changes to existing models

| Model | Change |
|---|---|
| `User` | `allowBookingReplies Boolean @default(true)` |
| `EventType` | `bookingRepliesEnabled Boolean @default(true)`; also added to both managed-event-type property lists in `zod-utils.ts` |
| `BookingAuditSource` | add `EMAIL_REPLY` (`email_reply`) |
| `BookingAuditAction` | add `REPLY_COMMAND` (`reply_command`) |
| `Feature` | seed row `booking-replies`, type `RELEASE`, `enabled = false` |

## BookingConversation

One per booking. Created when the first email or message needs it.

| Field | Type | Notes |
|---|---|---|
| `id` | uuid, PK | Also the thread marker in email headers. Not a credential |
| `bookingId` | Int, unique, FK → Booking, cascade | Moves to the new booking on a normal reschedule |
| `leaseId`, `leaseExpiresAt` | String?, DateTime? | Serialises processing (R7) |
| `limitNoticeSentAt` | DateTime? | "Limit reached" is sent once per day |
| `createdAt` | DateTime | |

## BookingReplyAddress

| Field | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `token` | String, unique | 26 characters, `a-z2-7`. Never leaves the server except in that person's `Reply-To` |
| `conversationId` | FK, cascade | |
| `kind` | `HOST` \| `ATTENDEE` | |
| `participantKey` | String | `host:<userId>`, `seat:<referenceUid>`, `attendee:<email>`, or `redirected:<id>` |
| `userId` | Int? | Host only |
| `email` | String | Address it was issued to |
| `name` | String? | Snapshot, used for retained participants |
| `seatReferenceUid` | String? | Plain value; seats are deleted and recreated |
| `retainedAt` | DateTime? | Set when the host cancels a whole seated session |
| `redirectToId` | FK → self, set null | After merging slots |
| `lastFeeRequestAt` | DateTime? | Fee request reaches the host once a day |
| `createdAt` | DateTime | |

Unique: (`conversationId`, `participantKey`). Index: (`conversationId`, `email`), `seatReferenceUid`.

**A row grants nothing by itself.** Current rights are computed as follows:

| Kind | Current when |
|---|---|
| Host | `userId` equals the booking's `userId` |
| Attendee or guest | an attendee row with this email exists on the non-seated booking |
| Seat attendee | the seat exists on this booking, or the session was cancelled and `retainedAt` is set |
| Listed co-host on a seated event | attendee row without a seat; may message, may not cancel by reply |
| Otherwise | former participant: message to host only, no commands |

The attendee is the first attendee row; later ones are guests. This affects labels and links only.

## BookingMessage

| Field | Type | Notes |
|---|---|---|
| `id` | uuid v7, PK | |
| `conversationId` | FK, cascade | |
| `source` | `EMAIL` \| `PANEL` | |
| `senderKind` | `HOST` \| `ATTENDEE` \| `GUEST` \| `SEAT_ATTENDEE` \| `OUTSIDE` \| `FORMER` | |
| `verification` | `VERIFIED` \| `OUTSIDE` \| `UNVERIFIED` | Panel is `VERIFIED` |
| `senderAddressId` | FK → BookingReplyAddress, set null | Basis for name masking |
| `senderEmail`, `senderName` | String, String? | Raw values, host view only. Other viewers get a computed label |
| `body` | Text | Cleaned plain text, at most 10,000 characters |
| `wasTruncated`, `attachmentCount` | Boolean, Int | Shown as notes, translated when displayed |
| `visibility` | `EVERYONE` \| `HOST_AND_SENDER` \| `HOST_ONLY` | |
| `matchMethod` | `REPLY_ADDRESS` \| `SUBJECT_NUMBER` \| `THREAD` \| null | |
| `command` | `CANCEL` \| `CONFIRM` \| `DECLINE` \| null | |
| `commandState` | `PENDING` \| `EXECUTING` \| `SUCCEEDED` \| `FAILED` \| `NOT_ALLOWED` \| `NEEDS_FEE_ACCEPTANCE` \| null | |
| `commandFailure` | String? | Code from [commands.md](./contracts/commands.md) |
| `relayState` | `NOT_RELAYED` \| `RELAYED` \| `LIMITED` | Counted for FR-035 |
| `clientRequestId` | String?, unique | Stops double sends from the panel |
| `inboundEmailId` | FK, unique, set null | One message per email |
| `createdAt` | DateTime | |

Index: (`conversationId`, `createdAt`).

**Command states**

```text
PENDING ──▶ EXECUTING ──▶ SUCCEEDED | FAILED | NEEDS_FEE_ACCEPTANCE
NOT_ALLOWED (set on creation, never executed)
```

**Visibility at creation**

| Case | Visibility |
|---|---|
| Message from a verified current participant, including a command they may not use | `EVERYONE` |
| Successful CANCEL of the whole booking, CONFIRM, DECLINE | `EVERYONE` |
| Successful CANCEL of one seat | `HOST_AND_SENDER` |
| Allowed command that failed or needs fee acceptance | `HOST_AND_SENDER` |
| Outside, unverified or former participant | `HOST_ONLY` |

## BookingMessageDelivery

| Field | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `messageId` | FK, cascade | |
| `replyAddressId` | FK, cascade | Unique with `messageId` |
| `state` | `PENDING` \| `SENDING` \| `SENT` \| `FAILED` \| `UNKNOWN` | `UNKNOWN` = stopped mid-send, not resent |
| `attempts`, `sentAt`, `lastErrorCode` | Int, DateTime?, String? | Error code only |

## InboundEmail

Troubleshooting log. Contains no message text.

| Field | Type | Notes |
|---|---|---|
| `id` | uuid v7, PK | |
| `provider` | `POSTMARK` \| `MAILGUN` \| `SENDGRID` \| `RAW` | |
| `dedupeKey` | String, unique | See R7. For `MISCONFIGURED`, a random value |
| `receivedAt`, `processedAt` | DateTime, DateTime? | |
| `fromAddress` | String | |
| `recipients` | String[] | Masked: `reply+…@domain` |
| `subject` | String | Reply addresses masked, at most 300 characters |
| `authResults` | Json? | SPF, DKIM, DMARC as reported. Informational (FR-014) |
| `status` | enum below | |
| `matchMethod` | as above | |
| `bookingId` | FK → Booking, set null | |
| `errorCode` | String? | Code, never raw error text |
| `attempts`, `leaseExpiresAt` | Int, DateTime? | |
| `sizeBytes` | Int | |

Indexes: `receivedAt`, (`status`, `receivedAt`).

```text
RECEIVED ──▶ PROCESSING ──▶ PROCESSED | IGNORED_AUTOMATIC | IGNORED_EMPTY
                 │          | UNMATCHED | UNKNOWN_ADDRESS | INACTIVE
                 ├──▶ RECEIVED   (temporary failure, attempts left)
                 └──▶ FAILED     (no attempts left)
MISCONFIGURED (credential fine, raw content missing; never processed)
```

## InboundEmailContent

Separate from the log so it can be deleted earlier (FR-055).

| Field | Type | Notes |
|---|---|---|
| `inboundEmailId` | PK, FK, cascade | |
| `recipients` | String[] | Unmasked; needed for matching |
| `fromName`, `messageId`, `inReplyTo`, `references` | String?, …, String[] | |
| `headers` | Json | Only those used to detect automatic mail |
| `text` | Text | At most 1 MB, HTML already converted |
| `attachmentCount` | Int | |
| `deleteAfter` | DateTime, indexed | Received + 30 days, then success + 24 hours |

## InboundWebhookToken

Mailgun replay protection (R2): `tokenHash` (PK), `contentHash`, `expiresAt` (indexed).

## BookingReplyNotice

For FR-042: `id`, `recipientHash`, `kind` (`ADDRESS_NOT_ACCEPTED` \| `OTHER`), `inboundEmailId` (unique with `kind` and `recipientHash`, so a retry does not send twice), `createdAt`. Index: (`recipientHash`, `kind`, `createdAt`), `createdAt`. Kept 48 hours.

## Changes in existing booking writes

| Where | Change | Transaction |
|---|---|---|
| `createBooking` (non-seated reschedule) | move conversation to the new booking | existing one |
| `attendeeRescheduleSeatedBooking`, slot exists | point address to the target conversation | existing one |
| `RegularBookingService`, new seat created from an old one | point address to the new conversation and seat reference | with the seat creation |
| `combineTwoSeatedBookings` | repoint moved seats, redirect duplicates and the host | existing one |
| `handleCancelBooking`, whole seated session, no seat reference | set `retainedAt` before attendees are deleted | with the deletion |

When there is no conversation yet, each of these does nothing.

## Validation

| Rule | Source |
|---|---|
| Panel message 1–10,000 characters after trimming | FR-033, edge cases |
| Reply text over 10,000 characters is cut and flagged | edge cases |
| Reason = rest of the first line, trimmed | FR-016 |
| 50 relayed messages per conversation per rolling day, of which 10 `OUTSIDE`, `UNVERIFIED` or former | FR-035 |
| Notices: 1 `ADDRESS_NOT_ACCEPTED` and 5 `OTHER` per address per day, 100 per hour in total | FR-042 |
