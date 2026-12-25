# Contract: tRPC procedures

**Feature**: `001-booking-replies` | Requirements: FR-019, FR-025 to FR-027, FR-033, FR-040

Each procedure follows the router convention: `<name>.schema.ts`, `<name>.handler.ts`, lazy import in `_router.tsx`. Handlers throw `TRPCError`; the services they call throw `ErrorWithCode`. No handler uses Prisma directly; they call services from `packages/features/booking-replies` through its DI containers. Return values are the DTOs below, validated with Zod, never Prisma rows.

## Shared DTOs (`packages/lib/dto/BookingConversationDto.ts`)

```ts
type BookingMessageSenderRoleDto = "HOST" | "ATTENDEE" | "GUEST" | "OUTSIDE";
type BookingReplyCommandDto = "CANCEL" | "CONFIRM" | "DECLINE";
type BookingReplyCommandOutcomeDto =
  | "CARRIED_OUT" | "NOT_ALLOWED" | "SENDER_NOT_VERIFIED" | "ALREADY_CANCELLED"
  | "ALREADY_CONFIRMED" | "NOT_AWAITING_CONFIRMATION" | "BOOKING_ENDED" | "EVENT_TYPE_RULE" | "FAILED";

// Signed-in view: everything.
type BookingMessageDto = {
  id: string;
  kind: "MESSAGE" | "COMMAND";
  source: "EMAIL" | "APP";
  sender: { role: BookingMessageSenderRoleDto; name: string | null; email: string };
  text: string;
  truncated: boolean;
  attachmentsDropped: number;
  command: BookingReplyCommandDto | null;
  commandOutcome: BookingReplyCommandOutcomeDto | null;
  relayStatus: "NOT_APPLICABLE" | "RELAYED" | "LIMIT_REACHED";
  recipients: { role: BookingMessageSenderRoleDto; name: string | null }[];
  createdAt: string; // ISO 8601
};

// Booking page view: no email addresses, no relay details.
type BookingMessagePublicDto = {
  id: string;
  kind: "MESSAGE" | "COMMAND";
  sender: { role: "HOST" | "ATTENDEE" | "GUEST"; name: string; isViewer: boolean };
  text: string;
  truncated: boolean;
  attachmentsDropped: number;
  command: BookingReplyCommandDto | null;
  commandOutcome: "CARRIED_OUT" | null;
  createdAt: string;
};
```

## `viewer.bookings.getConversation` (query, `authedProcedure`)

| | |
|---|---|
| Input | `{ bookingUid: string }` |
| Access | `BookingAccessService.doesUserIdHaveAccessToBooking({ userId, bookingUid })`, the check `getBookingDetails` uses. Otherwise `FORBIDDEN`. |
| Output | `{ messages: BookingMessageDto[]; repliesEnabled: boolean; canSend: boolean }` |

`messages` holds every entry of the booking in arrival order, including those from outside addresses and failed commands. `repliesEnabled` is whether Booking Replies applies to the booking now. `canSend` is `repliesEnabled && booking.userId === ctx.user.id`.

## `viewer.bookings.sendMessage` (mutation, `authedProcedure`)

| | |
|---|---|
| Input | `{ bookingUid: string; text: string }`; `text` trimmed, 1 to 10,000 characters |
| Access | `booking.userId === ctx.user.id`, otherwise `FORBIDDEN`. Access to the booking's details is not enough. |
| Preconditions | Booking Replies applies to the booking, otherwise `BAD_REQUEST`. |
| Rate limit | `checkRateLimitAndThrowError({ rateLimitingType: "core", identifier: "bookingReplies:send:<userId>" })` |
| Effect | Saves a `BookingMessage` (`source = APP`, `senderRole = HOST`, `senderVerified = true`) and relays it under the same plan as a host reply by email, including the 50-per-day limit. |
| Output | `{ message: BookingMessageDto }` |

## `viewer.public.bookingConversation` (query, `publicProcedure`)

| | |
|---|---|
| Input | `{ bookingUid: string; seatReferenceUid?: string }` |
| Rate limit | `common`, by hashed IP |
| Output | `{ messages: BookingMessagePublicDto[] }` |

The server decides who the viewer is; the client sends no role or email.

| Booking | Viewer | `messages` |
|---|---|---|
| Not seated | anyone holding the booking uid | entries with a recipient row, sender not `OUTSIDE` |
| Seated | `seatReferenceUid` is a seat of this booking | entries where that seat's attendee is the sender or has a recipient row |
| Seated | signed-in user who is host by the booking page's own test | entries with a recipient row, sender not `OUTSIDE` |
| Seated | anyone else | `[]` |
| Unknown `bookingUid` | | `[]` |

Never returned here: entries from outside addresses, failed commands, any email address, the relay list. Every name returned belongs to the host, to the viewer, or to someone the viewer can already see on the same page.

## `viewer.admin.bookingReplies.overview` (query, `authedAdminProcedure`)

| | |
|---|---|
| Input | none |
| Output | see below |

```ts
type BookingRepliesAdminOverviewDto = {
  replyDomain: string | null;
  replyLocalPart: string;
  provider: "postmark" | "mailgun" | "sendgrid" | "smtp" | null;
  featureFlagEnabled: boolean;
  paths: { provider: "postmark" | "mailgun" | "sendgrid" | "smtp"; credentialConfigured: boolean; endpointUrl: string }[];
  inbound: {
    id: string;
    provider: string;
    receivedAt: string;
    status: "QUEUED" | "PROCESSED" | "IGNORED" | "FAILED";
    statusReason: string | null;
    from: string | null;
    recipients: string[]; // reply-address tokens cut to 4 characters
    subject: string | null;
    authResults: { verifiedFromDomain: boolean; spf?: string; dkim?: { domain: string; result: string }[]; dmarc?: string };
    matchedBy: "REPLY_ADDRESS" | "BOOKING_NUMBER" | "ANSWERED_EMAIL" | "NONE" | null;
    bookingId: number | null;
    error: string | null;
  }[]; // newest 50
  last30Days: {
    inboundByProvider: Record<string, number>;
    byStatus: Record<string, number>;
    byMatch: Record<string, number>;
    commandsCarriedOut: Record<"CANCEL" | "CONFIRM" | "DECLINE", number>;
    relaysSent: number;
    bouncesReceived: number;
  };
};
```

No credential value is ever part of this output. `endpointUrl` contains no secret.

## Changed procedures

| Procedure | Change |
|---|---|
| `viewer.me.updateProfile` | accepts `allowBookingReplies?: boolean` |
| `viewer.me.get` | returns `allowBookingReplies` |
| `viewer.eventTypes.update` (`ZUpdateInputSchema`) | accepts `bookingRepliesEnabled?: boolean` |
| event type by id (edit form data) | returns `bookingRepliesEnabled` |

API v1 and v2 inputs and outputs are not changed.
