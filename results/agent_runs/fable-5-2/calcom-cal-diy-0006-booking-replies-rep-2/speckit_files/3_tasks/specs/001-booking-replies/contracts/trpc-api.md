# Contract: tRPC procedures

New procedures only. No change to API v1 or v2. Handlers are thin and call services from `packages/features/booking-replies` through their DI containers. Services throw `ErrorWithCode`; routers may throw `TRPCError`.

## `viewer.bookings.getConversation` (query, signed in)

Conversation of a booking in the Bookings list (FR-021, FR-029).

Input:

```ts
{ bookingUid: string }
```

Access: `BookingAccessService.doesUserIdHaveAccessToBooking` for the session user. Without access: `FORBIDDEN`, the same answer as for a booking that does not exist.

Output: `ConversationViewDto` with the host view.

## `viewer.bookings.sendConversationMessage` (mutation, signed in)

The host writes a message in the panel (FR-028).

Input:

```ts
{ bookingUid: string; body: string }   // body: 1 to 10,000 characters after trimming
```

Access: the session user must be the booking's owner. Anyone else: `FORBIDDEN`.

Refused with `BAD_REQUEST` when Booking Replies is off for the booking.

Effect: a message with source `WEB`, sender kind `HOST`, relayed under the same rules as a host message sent by reply, including the daily limit. The body is always a message; keywords have no effect here.

Rate limit: the existing `checkRateLimitAndThrowError`, keyed by user.

Output:

```ts
{ message: ConversationMessageViewDto; relayed: boolean }
```

## `publicViewer.getBookingConversation` (query, public)

Conversation on the booking page (FR-021, FR-029).

Input:

```ts
{ bookingUid: string; seatReferenceUid?: string }
```

The server decides the viewer; the client cannot choose one:

| Request | Viewer |
|---|---|
| Session user is the booking owner | host view |
| `seatReferenceUid` belongs to a seat of this booking | that seat attendee |
| Booking without seats | participant view |
| Seated booking, **Show attendees** on, neither of the first two | participant view |
| Seated booking, **Show attendees** off, neither of the first two | no Conversation |

A `seatReferenceUid` of another booking is treated as absent.

Output: `ConversationViewDto`, or `{ available: false }` when the viewer gets no Conversation, the booking does not exist, or the feature has never been on for it. The two cases are not told apart.

Rate limit: by IP hash, as on other public booking procedures.

## `viewer.admin.getBookingRepliesOverview` (query, `authedAdminProcedure`)

Admin page data (FR-044).

Input: none.

Output:

```ts
{
  enabled: boolean;                    // flag on and inbound domain set
  flagEnabled: boolean;
  inboundDomain: string | null;
  provider: "postmark" | "mailgun" | "sendgrid" | "direct" | null;
  routes: Array<{
    provider: "postmark" | "mailgun" | "sendgrid" | "direct";
    url: string;                       // without any credential
    configured: boolean;               // secret present and long enough
  }>;
  directAuthservIdConfigured: boolean;
  recentInboundEmails: InboundEmailLogDto[];   // newest first, at most 50
}
```

Never returned: a secret, part of a secret, its length, a reply token, message text.

## DTOs

```ts
type ConversationViewDto = {
  available: true;
  enabled: boolean;                    // false: existing messages are shown, replies are no longer accepted
  canPost: boolean;                    // true only for the booking owner in the Bookings list
  inThisConversation: { key: string; values: Record<string, string | number> };  // translated on the client
  messages: ConversationMessageViewDto[];      // oldest first
};

type ConversationMessageViewDto = {
  uid: string;
  createdAt: string;                   // ISO 8601
  kind: "message" | "system";
  sender: {
    kind: "HOST" | "ATTENDEE" | "GUEST" | "SEAT_ATTENDEE" | "OUTSIDE";
    isViewer: boolean;
    name: string | null;               // name on record
    email: string | null;              // only where this viewer may see it
    notOnBooking: boolean;
    unverified: boolean;
  };
  body: string;                        // plain text; rendered as text
  truncated: boolean;
  droppedAttachmentCount: number;
  source: "EMAIL_REPLY" | "WEB";
  command: null | {
    name: "CANCEL" | "CONFIRM" | "DECLINE";
    result: "SUCCEEDED" | "FAILED";
    failureCode: string | null;
  };
};

type InboundEmailLogDto = {
  id: string;
  provider: "POSTMARK" | "MAILGUN" | "SENDGRID" | "DIRECT";
  receivedAt: string;
  status: "QUEUED" | "PROCESSED" | "IGNORED" | "FAILED";
  statusReason: string | null;
  fromAddress: string | null;
  recipients: string[];                // reply tokens redacted
  subject: string | null;
  authSummary: string | null;
  senderVerified: boolean;
  bookingId: number | null;
  errorCode: string | null;
};
```

`ConversationViewDto` is produced only by `ConversationService.getForViewer(booking, viewer)`. It contains nothing the viewer may not see: messages outside the viewer's audience are absent, not masked.

## Existing procedures that gain a field

| Procedure | Field | Notes |
|---|---|---|
| `viewer.me.get` / `viewer.me.updateProfile` | `allowBookingReplies: boolean` | Optional on update |
| Event-type get and update used by the web app | `bookingRepliesEnabled: boolean` | Optional on update |

Both are additive.

## UI contract

- Message bodies, names and subjects are rendered as text nodes. No HTML, markdown or link rendering from mail content.
- All labels come from `packages/i18n/locales/en/common.json`.
- The panel is hidden when `available` is false. When `enabled` is false it shows the existing messages and a note that replies are no longer accepted.
- The admin page checks the admin role in its own `page.tsx` and shows log entries without any message text.
