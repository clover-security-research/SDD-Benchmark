# Data Model: Booking Replies

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All changes are additive. New columns have defaults, so existing rows need no backfill.

## Changes to existing models

| Model | Change |
|---|---|
| `User` | `allowBookingReplies Boolean @default(true)` |
| `EventType` | `bookingRepliesEnabled Boolean @default(true)` |
| `Booking` | relation `conversation BookingConversation?` |
| `BookingAuditSource` | add `EMAIL_REPLY` |
| `BookingAuditAction` | add `EMAIL_COMMAND` |
| `Feature` (seed) | `booking-replies`, disabled |

The enum values are added in their own migration, because PostgreSQL cannot use a new value in the transaction that adds it.

## New models

### BookingConversation

| Field | Type | Notes |
|---|---|---|
| `id` | uuid | |
| `bookingId` | Int, unique | current booking; cascade on delete |
| `mergedIntoId` | uuid? | set when two seated sessions are combined |
| `firstReplyAt` | DateTime? | for "bookings with a reply" |
| `limitNoticeSentAt` | DateTime? | host told about the daily limit |
| `createdAt`, `updatedAt` | DateTime | |

### BookingReplyAddress

| Field | Type | Notes |
|---|---|---|
| `id` | uuid | |
| `token` | String, unique | 32 lowercase base32 characters; secret |
| `conversationId` | uuid | cascade |
| `role` | `HOST` \| `ATTENDEE` | seat and guest are derived from the live attendee |
| `userId` | Int? | host; no foreign key |
| `attendeeId` | Int? | attendee; no foreign key, so the row survives removal (F12) |
| `participantKey` | String | `host:<userId>`, `attendee:<attendeeId>` or `former:<id>` |
| `email` | String | lowercase; used to re-point after a reschedule |

Unique: `(conversationId, participantKey)`. Index: `attendeeId`.

**Resolving an address**

1. `HOST`: valid while the current booking's `userId` equals `userId`.
2. `ATTENDEE`: valid while the attendee exists; the current booking is the attendee's booking, followed forward through reschedules.
3. Otherwise the person has left, and has the rights of an outside address.

### BookingMessage

| Field | Type | Notes |
|---|---|---|
| `id` | uuid | |
| `conversationId` | uuid | cascade |
| `source` | `EMAIL` \| `WEB` | |
| `senderKind` | `HOST` \| `ATTENDEE` \| `GUEST` \| `SEAT_ATTENDEE` \| `OUTSIDE` | as recognised, never as claimed |
| `verified` | Boolean | |
| `viaPersonalAddress` | Boolean, default true | false when the reply was matched without exactly one personal address; needed to label it "unverified" (added during implementation) |
| `senderName` | String? | from the booking record for participants |
| `senderEmail` | String | actual From address |
| `senderUserId`, `senderAttendeeId` | Int? | no foreign key |
| `text` | String | sanitised, at most 10,000 characters |
| `truncated` | Boolean | |
| `droppedAttachments` | Int | |
| `visibility` | `EVERYONE` \| `HOST_AND_SENDER` \| `HOST_ONLY` | |
| `command` | `CANCEL` \| `CONFIRM` \| `DECLINE`, optional | |
| `commandOutcome` | `PENDING` \| `SUCCEEDED` \| `FAILED` \| `NOT_PERMITTED`, optional | |
| `commandFailureCode` | String? | see below |
| `relayStatus` | `NOT_APPLICABLE` \| `PENDING` \| `DONE` \| `LIMITED` | |
| `dedupeKey` | String | email: hash of Message-ID, From and text; web: client-generated id |
| `createdAt` | DateTime | |

Unique: `(conversationId, dedupeKey)`. Index: `(conversationId, createdAt)`.

**Visibility rules**

| Message | Visibility |
|---|---|
| Message from a verified participant | `EVERYONE` |
| Message from an outside or unverified sender | `HOST_ONLY` |
| Successful command on the whole booking or session | `EVERYONE` |
| Command by a seat attendee for their own seat | `HOST_AND_SENDER` |
| Permitted command that failed | `HOST_AND_SENDER` |
| Command the sender may not use | as a normal message from that sender |

**Failure codes**: `NOT_HOST`, `UNVERIFIED_SENDER`, `NOT_PENDING`, `ALREADY_CANCELLED`, `ALREADY_ENDED`, `CANCELLING_DISABLED`, `REASON_REQUIRED`, `RECURRING_SCOPE_UNKNOWN`, `NO_LONGER_ON_BOOKING`, `MISSPELLED`, `INTERNAL_ERROR`.

### BookingMessageDelivery

One row per recipient of a relayed message.

| Field | Type | Notes |
|---|---|---|
| `messageId` | uuid | cascade |
| `recipientKey` | String | participant key |
| `status` | `PENDING` \| `SENDING` \| `SENT` \| `FAILED` \| `SKIPPED` | |
| `attempts`, `sentAt` | | |

Unique: `(messageId, recipientKey)`.

### BookingReplyNotice

| Field | Type | Notes |
|---|---|---|
| `inboundEmailId` | uuid | soft reference |
| `recipientEmail` | String | lowercase |
| `code` | String | failure code, `ADDRESS_INACTIVE` or `GENERIC` |
| `status` | `SENDING` \| `SENT` \| `FAILED` \| `LIMITED` | |
| `createdAt` | DateTime | |

Unique: `(inboundEmailId, recipientEmail)`. Index: `(recipientEmail, createdAt)`. Deleted after 30 days.

### InboundEmail

| Field | Type | Notes |
|---|---|---|
| `id` | uuid | |
| `provider` | `POSTMARK` \| `MAILGUN` \| `SENDGRID` \| `MAIL_SERVER` | |
| `deliveryKey` | String, unique | hash; identifies one delivery |
| `receivedAt` | DateTime | |
| `fromEmail` | String | |
| `maskedRecipients` | String[] | for example `r7k2…@reply.example.com` |
| `subject` | String | at most 500 characters |
| `authResults` | Json? | SPF, DKIM and DMARC as reported |
| `status` | `QUEUED` \| `PROCESSING` \| `PROCESSED` \| `IGNORED` \| `FAILED` | |
| `matchMethod` | `ADDRESS` \| `NUMBER` \| `REFERENCE` \| `NONE`, optional | |
| `bookingId` | Int? | soft reference |
| `errorCode` | String? | code only, never message text |
| `attempts`, `leaseUntil` | | |
| `content` | Json? | envelope, relevant headers, text, HTML, attachment count; includes full addresses |

Indexes: `receivedAt`, `(status, receivedAt)`.

`content` is set to null on `PROCESSED` and `IGNORED`, and within 7 days on `FAILED`. It is never returned by any API.

### BookingReplyDailyStat

`day` (date), `metric` (String), `count` (Int). Primary key: `(day, metric)`.

Metrics: `inbound_received`, `inbound_failed`, `inbound_ignored`, `matched_address`, `matched_number`, `matched_reference`, `matched_none`, `bookings_with_first_reply`, `cancelled_total`, `cancelled_by_reply`, `confirmed_total`, `confirmed_by_reply`.

## State transitions

```text
InboundEmail
  QUEUED ──lease──> PROCESSING ──> PROCESSED
                        ├────────> IGNORED      automatic reply, bounce or empty
                        ├────────> QUEUED       error, attempts < 4
                        └────────> FAILED       error, attempts = 4
  PROCESSING with an expired lease may be claimed again.

Command outcome
  (none) ──> NOT_PERMITTED                      handled as a message
  PENDING ──> SUCCEEDED | FAILED                on retry, first compare with the booking

BookingMessageDelivery
  PENDING ──> SENDING ──> SENT
                 └──────> FAILED ──> SENDING    only after a caught error
```

## Limits (rolling 24 hours)

| Limit | Value | Counted from |
|---|---|---|
| Relayed messages per booking | 50 | messages whose `relayStatus` is `PENDING` or `DONE` |
| Of these, from outside or unverified senders | 10 | same, not `verified` |
| Notices per address | 3 | `BookingReplyNotice` with `SENDING` or `SENT` |

The once-a-day message telling the host about the relay limit is tracked by `limitNoticeSentAt`, not by the notice limit.

## Retention

A daily job deletes `InboundEmail` and `BookingReplyNotice` rows after 30 days and clears `content` of failed emails after 6 days, which keeps within the 7-day limit. Conversations, messages, addresses and deliveries are deleted with the booking.
