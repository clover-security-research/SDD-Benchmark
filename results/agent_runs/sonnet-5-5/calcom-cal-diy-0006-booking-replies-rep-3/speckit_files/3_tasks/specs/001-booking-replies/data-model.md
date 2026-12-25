# Data Model: Booking Replies

All changes are additive (no breaking schema changes). Names follow Prisma conventions of the repo.

## Changes to existing models

| Model | Field | Type | Notes |
|-------|-------|------|-------|
| `Booking` | `replyToken` | `String? @unique` | 128-bit base32; created at booking creation or lazily (FR-003). |
| `Booking` | `emailMessageIds` | `String[] @default([])` | Outbound Message-IDs for reference matching (FR-005), capped to last 50. |
| `Booking` | `messages` | `BookingMessage[]` | Relation. |
| `User` | `bookingRepliesEnabled` | `Boolean @default(true)` | Host setting (FR-031). |
| `EventType` | `bookingRepliesEnabled` | `Boolean @default(true)` | Event-type setting (FR-031). |
| `BookingAuditSource` | `EMAIL_REPLY @map("email_reply")` | enum value | FR-016. |
| `Feature` | row `booking-replies` | seeded in migration | `enabled=false`, `OPERATIONAL`. |

## BookingMessage (new)

| Field | Type | Rules |
|-------|------|-------|
| `id` | `String @id @default(uuid())` | |
| `bookingId` | `Int` | FK → Booking, `onDelete: Cascade` (FR-042); `@@index([bookingId, createdAt])` |
| `senderKind` | enum `BookingMessageSenderKind` = `HOST \| ATTENDEE \| GUEST \| OUTSIDE \| SYSTEM` | Seat attendees are `ATTENDEE` with `attendeeId` set. `SYSTEM` for command-outcome entries. |
| `senderEmail` | `String` | Lowercased. Visible only per FR-027/029. |
| `senderName` | `String` | Fallback: local part (spec edge case). |
| `attendeeId` | `Int?` | Soft reference (no FK) so deleting an attendee keeps the thread. |
| `body` | `String` | Plain text, ≤10,000 chars. Never rendered as markup (FR-012). |
| `truncated` | `Boolean @default(false)` | |
| `attachmentsDropped` | `Int @default(0)` | |
| `command` | enum `BookingReplyCommand?` = `CANCEL \| CONFIRM \| DECLINE` | Set only when recognised AND executed or attempted. |
| `commandOutcome` | enum `BookingReplyCommandOutcome?` = `EXECUTED \| REFUSED \| NOT_PERMITTED \| UNVERIFIED \| NOT_APPLICABLE` | FR-016. |
| `commandOutcomeDetail` | `String?` | Short reason; no secrets. |
| `visibility` | enum `BookingMessageVisibility` = `ALL_PARTICIPANTS \| HOST_ONLY` | OUTSIDE ⇒ `HOST_ONLY` (FR-019, FR-028). |
| `source` | enum `BookingMessageSource` = `EMAIL \| PANEL \| SYSTEM` | |
| `providerMessageId` | `String?` | Inbound Message-ID; `@@unique([bookingId, providerMessageId])` for idempotency. |
| `relayMessageId` | `String?` | Message-ID we use on relays (reference matching). |
| `relayStatus` | enum `QUEUED \| SENT \| PARTIAL \| FAILED \| HELD \| NONE` | `HELD` when daily cap reached (FR-025). |
| `relayedAt` | `DateTime?` | Used by the 50/day count. |
| `matchedBy` | enum `TOKEN \| NUMBER \| REFERENCE \| PANEL` | Metrics (FR-043). |
| `createdAt` | `DateTime @default(now())` | |

Validation: body non-empty unless command-only; `senderKind=OUTSIDE ⇒ visibility=HOST_ONLY`; `command != null ⇒ senderKind ∈ {HOST, ATTENDEE, GUEST}` for CANCEL, `HOST` for CONFIRM/DECLINE when `commandOutcome=EXECUTED`.

## InboundEmailRecord (new)

| Field | Type | Rules |
|-------|------|-------|
| `id` | `String @id @default(uuid())` | |
| `provider` | enum `POSTMARK \| MAILGUN \| SENDGRID \| DIRECT` | |
| `providerMessageId` | `String` | Provider id or SHA-256 of Message-ID+recipients; `@@unique([provider, providerMessageId])` (idempotency, FR-039). |
| `fromEmail` | `String` | |
| `toEmails` | `String[]` | |
| `subject` | `String` | Truncated to 500 chars. |
| `authResults` | `Json` | SPF/DKIM/DMARC as reported + route-level trust flags (FR-038). |
| `senderVerified` | `Boolean` | Decision from `verifiedSender`. |
| `status` | enum `QUEUED \| PROCESSED \| IGNORED \| FAILED` | |
| `statusReason` | `String?` | e.g. `auto_reply`, `no_match`, `rate_limited`, `number_match_non_participant`. |
| `matchedBookingId` | `Int?` | Soft reference (log survives booking delete until purge). |
| `matchedBy` | `String?` | token / number / reference / none. |
| `error` | `String?` | No bodies. |
| `noticeKey` | `String?` | `sha256(bookingKey + senderEmail + yyyy-mm-dd)`; `@@unique([noticeKey])` enforces 1 notice/sender/booking/day (FR-026). |
| `createdAt` | `DateTime @default(now())` | `@@index([createdAt])` for the 30-day purge and last-50 admin view. |

Raw bodies are **not** stored here; the task payload holds the normalised email until processed (Task rows are already purged by Tasker cleanup).

## Normalised inbound email (in-memory DTO, not persisted)

See `contracts/normalized-inbound-email.md`.

## State transitions

- **InboundEmailRecord.status**: `QUEUED → PROCESSED | IGNORED | FAILED`; `FAILED` is only final after the last Tasker attempt, earlier attempts keep `QUEUED`.
- **BookingMessage.relayStatus**: `QUEUED → SENT | PARTIAL | FAILED`, or `HELD` at creation if capped.
- **Booking (via existing flows)**: `PENDING → ACCEPTED | REJECTED` (CONFIRM/DECLINE), `* → CANCELLED` (CANCEL). No new booking states.
