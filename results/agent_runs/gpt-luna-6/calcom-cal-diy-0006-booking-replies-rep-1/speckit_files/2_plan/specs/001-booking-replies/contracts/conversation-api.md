# Contract: Booking Conversation and Settings

The exact tRPC procedure names may follow nearby router conventions; the security and payload behavior below is normative.

## Conversation read

**Input**: `bookingUid`, optional opaque cursor, page size (bounded, default 50).

**Access**: Host booking details use the existing booking permission check. Participant booking pages use the same UID/seat-reference/session rules as the existing booking page. Do not broaden those rules or introduce a new access path based only on a message identifier.

**Output**:

```ts
type ConversationPage = {
  messages: Array<{
    id: string;
    body: string;
    senderName?: string;
    senderEmail?: string;
    senderRole: "HOST" | "ATTENDEE" | "GUEST" | "SEAT_ATTENDEE" | "OUTSIDE";
    createdAt: string;
    attachmentCount: number;
    commandOutcome?: "SUCCEEDED" | "UNAUTHORIZED_AS_MESSAGE" | "INCOMPATIBLE_STATE" | "FAILED";
  }>;
  nextCursor?: string;
};
```

Apply `seatsShowAttendees`, organizer email visibility, and existing participant data visibility before including any participant identity/address. The server must not return `providerMessageId`, reply-address token, authentication results, raw email headers, or troubleshooting-only fields.

## Host-authored message

**Input**: `bookingUid`, plain-text body (non-empty, max 10,000 characters).

**Access**: Authenticated user must pass the same host/booking-detail permission check used by the booking UI. Only hosts can create messages from Cal.diy.

**Behavior**: Persist as `HOST_UI`, render the saved message in the conversation, and relay through the same recipient selection, visibility, per-booking daily limit, and email template path as an inbound message. Do not accept client-supplied sender email, sender role, recipient list, or command outcome.

## Host and event-type settings

- Host setting read/update is limited to the authenticated host account.
- Event-type setting read/update uses the existing event-type write permission and accepts `true`, `false`, or `null` (`null` means inherit).
- Effective availability is `inboundConfigured && (eventTypeOverride ?? hostEnabled)`.
- Neither settings response exposes provider secrets or reply tokens.

## Operator status/configuration view

An admin-only query under the existing `admin` tRPC namespace returns:

```ts
type BookingRepliesAdminStatus = {
  configured: boolean;
  provider?: "POSTMARK" | "MAILGUN" | "SENDGRID" | "CUSTOM";
  inboundDomain?: string;
  setupInstructions: string[];
  recent: Array<{
    receivedAt: string;
    provider: string;
    senderAddress: string;
    destinationAddress: string; // token redacted
    subject: string;
    status: string;
    errorSummary?: string;
  }>;
};
```

`recent` is capped at 50 and contains no message body or provider secret. Only an instance administrator can access this query.
