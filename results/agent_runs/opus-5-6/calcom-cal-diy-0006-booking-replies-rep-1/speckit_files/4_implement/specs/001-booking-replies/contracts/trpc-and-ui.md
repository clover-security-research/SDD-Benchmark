# Contract: tRPC procedures and screens

## tRPC

| Procedure | Access | Input | Output |
|---|---|---|---|
| `viewer.bookings.getConversation` (query) | `booking.userId = ctx.user.id`, else `FORBIDDEN` | `{ bookingUid }` | `HostConversationDto` |
| `viewer.bookings.sendConversationMessage` (mutation) | Same | `{ bookingUid, text (1–10,000), clientRequestId (uuid) }` | `{ messageId, relayState }` |
| `viewer.admin.bookingReplies.getOverview` (query) | Instance admin | none | `BookingRepliesOverviewDto` |

`sendConversationMessage` also uses `checkRateLimitAndThrowError`, and fails with `BAD_REQUEST` when Booking Replies is not active. Panel text is never read as a command. A repeated `clientRequestId` returns the first result; it must belong to the same conversation.

Settings use existing mutations: `viewer.me.updateProfile` and the event type update both gain optional `bookingRepliesEnabled`.

There is no public query. The booking page receives `ParticipantConversationDto | null` from its server-side props.

## DTOs (`packages/lib/dto/`)

```ts
type ConversationMessageBase = {
  id: string;
  createdAt: string;
  senderLabel: string;
  isFromViewer: boolean;
  text: string;
  truncated: boolean;
  droppedAttachmentCount: number;
  command: { type: "CANCEL" | "CONFIRM" | "DECLINE"; succeeded: boolean } | null;
};

type HostConversationDto = {
  active: boolean;
  bookingNumber: number;
  messages: (ConversationMessageBase & {
    senderEmail: string | null;
    classification: "VERIFIED" | "OUTSIDE" | "UNVERIFIED";
    hostOnly: boolean;
    overLimit: boolean;
  })[];
};

type ParticipantConversationDto = {
  messages: ConversationMessageBase[]; // no address or classification field, by design
  participantNames: string[];
  otherAttendeesHidden: boolean;
};

type BookingRepliesOverviewDto = {
  domain: string | null;
  flagEnabled: boolean;
  selectedProvider: string | null;
  routes: { provider: string; url: string; credentialConfigured: boolean; refusedLast7Days: number }[];
  recent: {
    receivedAt: string;
    provider: string;
    from: string;
    maskedRecipients: string[];
    subject: string;
    authResults: Record<string, string> | null;
    status: string;
    bookingId: number | null;
    errorCode: string | null;
  }[]; // at most 50
};
```

## Who gets a Conversation on the booking page

| Event | Viewer | Result |
|---|---|---|
| Any | Signed-in booking owner | `ParticipantConversationDto` built for the host, without host-only messages; full view is in the panel |
| Not seated | Anyone with the link | Conversation |
| Seated | Seat link whose seat belongs to this booking | Conversation for that seat |
| Seated | Anyone else, including co-hosts | `null` |

## Screens

| Screen | Change |
|---|---|
| Booking details sheet (`BookingDetailsSheet.tsx`) | Conversation section with message box, for the booking's host |
| Booking page (`bookings-single-view.tsx`) | Read-only Conversation |
| Bookings list | Booking number `#48213`, for the host |
| Settings, General | Toggle **Let people reply to booking emails** |
| Event type, Advanced | Toggle **Booking Replies**; disabled with an explanation when a custom reply-to address is set or the host setting is off |
| Settings, Admin, Booking Replies | Overview, setup steps for the four options, last 50 inbound emails |

Messages render as React text nodes with preserved line breaks; never `dangerouslySetInnerHTML`. All strings go to `packages/i18n/locales/en/common.json`.

## Environment variables

`BOOKING_REPLIES_DOMAIN`, `BOOKING_REPLIES_PROVIDER` (`postmark`, `mailgun`, `sendgrid`, `mail-server`; only selects which instructions are shown first), and the four credentials in [inbound-http.md](./inbound-http.md). Add all to `.env.example` and `turbo.json`. None is `NEXT_PUBLIC_`.
