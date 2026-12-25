# Data Model: Booking Replies

Phase 1 output for [plan.md](./plan.md). Reasons are in [research.md](./research.md). All changes are additive. Names are proposals for `packages/prisma/schema.prisma`.

## Changes to existing models

| Model | Change |
|---|---|
| `User` | `bookingRepliesEnabled Boolean @default(true)` |
| `EventType` | `bookingRepliesEnabled Boolean @default(true)` |
| `Booking` | back-relation `replyConversation BookingConversation?` |
| `Attendee` | back-relations to `BookingReplyAddress` and `BookingMessage` |
| `BookingAuditAction` | new value `EMAIL_COMMAND_ATTEMPTED` |
| `BookingAuditSource` | new value `EMAIL_REPLY` |
| `Feature` (data) | row `booking-replies`, `enabled = false` |

`bookingRepliesEnabled` on `EventType` must also be added wherever `customReplyToEmail` is listed by hand: `eventTypeRepository.ts`, `eventTypeSelect.ts`, `zod-utils.ts` (managed event types), `types.ts`, `defaultEvents.ts`, `useEventTypeForm.ts` and `duplicate.handler.ts`.

## BookingConversation

One per booking; one per time slot on a seated event. Created when first needed (first outgoing email or first message).

| Field | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `bookingId` | Int, unique, FK Booking, cascade | The **current** booking. Moves on a whole-booking reschedule (R4). The cascade implements FR-051. |
| `threadKey` | String, unique | Random; used in the `References` header (R14). |
| `createdAt` | DateTime | |

## BookingReplyAddress

| Field | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `token` | String, unique | 26 base32 characters (R3). Never logged, never returned by an API. |
| `conversationId` | FK BookingConversation, cascade | |
| `kind` | `HOST` or `ATTENDEE` | |
| `userId` | Int?, FK User, cascade | Set only for `HOST`. |
| `attendeeId` | Int?, FK Attendee, cascade | Set only for `ATTENDEE`. |
| `isCurrent` | Boolean, default true | False for aliases left by a session merge. Aliases still resolve but are not printed. |
| `createdAt` | DateTime | |

- Check constraint: exactly one of `userId` and `attendeeId` is set, matching `kind`.
- Partial unique indexes (raw SQL) on `(conversationId, userId)` and `(conversationId, attendeeId)` where `isCurrent`. Concurrent emails insert, ignore the conflict and re-read.

**Validity, checked at processing time, never stored:**

| Kind | Identifies its owner only while |
|---|---|
| `HOST` | `booking.userId = address.userId` |
| `ATTENDEE` | `attendee.bookingId = conversation.bookingId` |

An invalid address is treated as an unknown address: generic notice, nothing saved.

## BookingMessage

| Field | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `conversationId` | FK, cascade | |
| `inboundEmailId` | uuid?, unique | No FK, since log entries are deleted after 30 days. |
| `clientRequestId` | uuid?, unique | Makes panel posts safe to repeat. |
| `origin` | `EMAIL` or `PANEL` | |
| `senderKind` | `HOST`, `ATTENDEE`, `OUTSIDE` | |
| `classification` | `VERIFIED`, `OUTSIDE`, `UNVERIFIED` | Panel posts are `VERIFIED`. |
| `senderUserId`, `senderAttendeeId` | Int?, set null on delete | For an unverified sender: the participant they claim to be. |
| `senderName`, `senderEmail` | String | Participants: from the booking. Outside senders: from the email. Only the host ever receives `senderEmail`. |
| `visibility` | `EVERYONE` or `HOST_ONLY` | See table below. |
| `text` | String | Plain text, at most 10,000 characters, reply addresses removed. |
| `truncated` | Boolean | |
| `droppedAttachmentCount` | Int | |
| `command` | `CANCEL`, `CONFIRM`, `DECLINE` or null | |
| `commandState` | `STARTED`, `DONE`, `FAILED`, `NOT_ALLOWED`, `UNKNOWN` or null | |
| `commandResultCode` | String? | See Command outcomes. |
| `relayState` | `NOT_NEEDED`, `PENDING`, `DONE`, `OVER_LIMIT` | |
| `createdAt` | DateTime | Index on `(conversationId, createdAt)`. |

**Visibility**

| Case | Visibility | Relayed to |
|---|---|---|
| Message, verified sender | `EVERYONE` | Everyone else on the booking |
| Message, outside or unverified sender | `HOST_ONLY` | Host |
| Command carried out on the whole booking | `EVERYONE` | Nobody; the usual booking emails go out |
| Seat cancelled | `HOST_ONLY` | Nobody |
| Command not allowed for this sender | As a message | As a message |
| Allowed command that failed (fee, reason missing, wrong status) | `HOST_ONLY` | Nobody; the sender gets a notice |

For a carried-out command, `text` holds any lines after the first and is shown to the host only.

## BookingMessageDelivery

| Field | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `messageId` | FK, cascade | |
| `recipientKey` | String | `host:<userId>` or `attendee:<attendeeId>`; unique with `messageId`. |
| `status` | `PENDING`, `SENDING`, `SENT`, `FAILED`, `SKIPPED` | |
| `attempts` | Int | At most 4. |
| `updatedAt` | DateTime | |

Rows are created in one transaction with `relayState = PENDING`. Just before each send, check again that the recipient is still on the booking, else `SKIPPED`. Also skipped: `@sms.cal.com` addresses and addresses at the reply domain.

## InboundEmail (log entry)

| Field | Type | Notes |
|---|---|---|
| `id` | uuid, PK | |
| `dedupeKey` | String, unique | R9 |
| `provider` | `POSTMARK`, `MAILGUN`, `SENDGRID`, `MAIL_SERVER` | |
| `receivedAt` | DateTime, indexed | |
| `fromAddress` | String | |
| `maskedRecipients` | String[] | For example `reply+ab…@replies.example.com` |
| `subject` | String | Reply addresses removed; at most 255 characters. |
| `authResults` | Json? | SPF, DKIM and DMARC as reported. Display only. |
| `status` | enum, below | |
| `matchMethod` | `ADDRESS`, `NUMBER`, `THREAD` or null | |
| `classification` | as above, or null | |
| `bookingId` | Int?, FK, set null | |
| `errorCode` | String? | A code, never content. |
| `attempts`, `leaseUntil` | Int, DateTime? | R10 |

**States**

```text
RECEIVED ──claim──> PROCESSING ──> PROCESSED
   ^                    ├────────> IGNORED_AUTO | IGNORED_EMPTY
   │                    ├────────> REJECTED_UNKNOWN | REJECTED_MULTIPLE
   └──retry (max 3)─────┤
                        └────────> FAILED
```

## InboundEmailContent

`inboundEmailId` (PK, FK, cascade) and `content` (Json): normalized headers, text, HTML, attachment count and full recipients. Attachments are never stored. Deleted in the same transaction that sets a final status. The daily cleanup also removes any content older than one day.

## BookingReplyCounter

Primary key `(scope, key, day)`, with `count Int`.

| Scope | Key | Limit |
|---|---|---|
| `relay` | conversation id | 50 per day |
| `relay-untrusted` | conversation id | 10 per day, also counted in `relay` |
| `limit-notice` | conversation id | 1 per day |
| `notice` | hash of recipient address | 5 per day |
| `refused` | provider and reason | none, counts only |
| `metric` | metric name | none, counts only |

Conversation-based counts are per conversation, so a reschedule does not reset them. Rows for limits are deleted after 7 days; `refused` and `metric` rows are kept.

## Retention

| Data | Removed |
|---|---|
| `InboundEmailContent` | When processing ends; at the latest after one day |
| `InboundEmail` | 30 days after `receivedAt` |
| Conversation, addresses, messages, deliveries | With the booking |
| Audit entries | Kept, as existing audit entries are |

The cleanup runs daily by cron and also, in small batches, during processing, for operators without cron.

## Command outcomes

`commandResultCode` drives the notice text and the audit entry.

| Code | Meaning |
|---|---|
| `OK` | Carried out |
| `NOT_ALLOWED` | This sender may not use the command; handled as a message |
| `CONFIRMATION_LINK_SENT` | Unverified sender; buttons or link sent to the address on file |
| `FEE_APPLIES` | Cancelling now costs a fee; Cancel link sent |
| `REASON_REQUIRED`, `CANCELLING_DISABLED` | Event type rules |
| `ALREADY_CANCELLED`, `ALREADY_CONFIRMED`, `ALREADY_DECLINED`, `ENDED` | Booking state |
| `INTERNAL_ERROR`, `UNKNOWN` | Failed, or could not be determined after a crash |
