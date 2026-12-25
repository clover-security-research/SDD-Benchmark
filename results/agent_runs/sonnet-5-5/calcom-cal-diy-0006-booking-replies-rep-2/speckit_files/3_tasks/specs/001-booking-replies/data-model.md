# Data Model: Booking Replies

Schema changes go in `packages/prisma/schema.prisma` plus one migration (needs approval per CLAUDE.md "ask first"; recorded as a plan decision). All queries use `select`.

## BookingReplyAddress
| Field | Type | Notes |
|---|---|---|
| id | Int PK | |
| bookingId | Int, unique, FK Booking (cascade) | re-pointed on reschedule |
| token | String, unique | 128-bit base32, never logged |
| createdAt | DateTime | |

## BookingReplyMessage
| Field | Type | Notes |
|---|---|---|
| id | String uuid PK | |
| bookingId | Int FK (cascade), index (bookingId, createdAt) | seats share one booking, so one slot thread |
| senderKind | enum `HOST, ATTENDEE, GUEST, SEAT_ATTENDEE, OUTSIDE` | |
| senderEmail | String | |
| senderName | String? | sanitised |
| seatReferenceUid | String? | set for seat attendees |
| body | String (max 10,000, plain text) | |
| visibility | enum `EVERYONE, HOST_ONLY` | outside senders are HOST_ONLY |
| command | enum `CANCEL, CONFIRM, DECLINE`? | |
| commandResult | enum `DONE, REFUSED, UNVERIFIED, FAILED`? | |
| attachmentsDropped | Int default 0 | |
| inboundEmailId | String? FK | |
| createdAt | DateTime | |

## BookingReplyInboundEmail (troubleshooting log, 30-day life, no bodies)
| Field | Type | Notes |
|---|---|---|
| id | String uuid PK | |
| provider | enum `POSTMARK, MAILGUN, SENDGRID, RAW` | |
| messageIdHash | String, unique | dedupe (FR-025) |
| fromAddress, toAddresses[], subject | | |
| authResults | Json (`spf, dkim, dmarc`, source) | |
| trustedSource | Boolean | raw route (FR-021) |
| status | enum `QUEUED, PROCESSED, IGNORED, FAILED` | |
| matchedBy | enum `TOKEN, BOOKING_NUMBER, MESSAGE_REFERENCE, NONE` | |
| bookingId | Int? (no FK) | |
| error | String? | |
| receivedAt | DateTime, index | cleanup and last-50 |

## BookingReplyNotice
`id`, `bookingId`, `recipientEmail`, `kind`, `sentAt`; index `(bookingId, recipientEmail, sentAt)` for the one-per-hour limit.

## Relay message references
`BookingReplyOutboundMessage(messageId unique, bookingId)` stores Message-IDs of relayed/booking emails so `In-Reply-To`/`References` can match (FR-004).

## Enum changes
- `BookingAuditSource` gains `EMAIL_REPLY` (`@map("email_reply")`).
- `AppFlags` gains `booking-replies`; seed migration inserts the `Feature` row, disabled.

## Settings (no columns)
- `User.metadata.bookingRepliesEnabled` (default true)
- `EventType.metadata.bookingRepliesEnabled` (default: follow host)

## State rules
- Message: immutable once created.
- Command result is set once after the action runs.
- Reschedule: `BookingReplyAddress.bookingId` and message `bookingId`s move to the new booking.
