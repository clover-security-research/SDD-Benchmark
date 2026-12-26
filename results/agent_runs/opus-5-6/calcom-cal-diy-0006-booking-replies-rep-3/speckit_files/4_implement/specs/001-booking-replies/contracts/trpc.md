# Contract: tRPC and settings

Responses are explicit DTOs in `packages/lib/dto/`, checked with Zod. They never contain tokens, address IDs or other participants' seat references.

## `viewer.bookings.getConversation` (signed in)

Input: `{ bookingUid, cursor? }`

Access: people who can manage the booking (research R13), otherwise `FORBIDDEN`. Same answer for a booking that does not exist.

```ts
type ConversationDto = {
  isActive: boolean;            // replies currently on for this booking
  canWrite: boolean;            // booking owner only
  participants: { label: string; email: string | null; isViewer: boolean }[];
  hasHiddenParticipants: boolean;
  messages: ConversationMessageDto[];   // oldest first within a page of 50
  nextCursor: string | null;
};

type ConversationMessageDto = {
  id: string;
  createdAt: string;
  sender: { label: string; email: string | null; kind: "HOST" | "ATTENDEE" | "GUEST" | "OUTSIDE" };
  verification: "VERIFIED" | "OUTSIDE" | "UNVERIFIED";
  audience: "EVERYONE" | "HOST_AND_SENDER" | "HOST_ONLY";
  body: string;
  attachmentCount: number;
  wasTruncated: boolean;
  command: { name: "CANCEL" | "CONFIRM" | "DECLINE"; state: string; failure: string | null } | null;
  notRelayedBecauseOfLimit: boolean;   // host view only, otherwise false
};
```

For non-host viewers `email` is null unless their booking page shows it. A sender no longer on the booking is labelled "An attendee".

## `viewer.bookings.sendConversationMessage` (signed in)

Input: `{ bookingUid, body, clientRequestId }`. Booking owner only, and only while replies are active.

Always treated as a message, even if it starts with a keyword. Uses the same scrubbing, limits and relay as an email reply. Repeating a `clientRequestId` returns the first result. Errors: `FORBIDDEN`, `BAD_REQUEST`, `PRECONDITION_FAILED` (off).

## `publicViewer.bookingConversation` (no sign-in)

Input: `{ bookingUid, seatReferenceUid?, cursor? }`. Same DTO, `canWrite` false.

| Booking | Needs | Returns |
|---|---|---|
| Not seated | booking UID | `EVERYONE` messages |
| Seated | reference of a seat that is currently on that booking | `EVERYONE`, plus own `HOST_AND_SENDER` |
| Anything else | – | `NOT_FOUND`, same for every reason |

Checked in the service, so calling the endpoint directly gives nothing more than the page. If a host is signed in, the page uses the signed-in procedure instead. A rescheduled booking's old UID returns `NOT_FOUND`; the page already links to the new booking.

## `viewer.admin.bookingReplies.get` (instance admin)

```ts
{
  domain: string | null; provider: string | null; flagEnabled: boolean;
  options: { name: string; credentialConfigured: boolean; url: string }[];   // no secrets
  health: { waitingOverTwoMinutes: number; failedLast24h: number };
  recent: { receivedAt; provider; from; recipientsMasked; subject; status;
            matchMethod; bookingId; authResults; errorCode }[];              // last 50
  stats30d: { bookingsWithReply; repliesPer100Bookings; cancelsByReplyShare;
              confirmsByReplyShare; byMatchMethod; unmatched; perProvider;
              failures; relaysSent; relaysFailed };
}
```

Uses `authedAdminProcedure`. The page `/settings/admin/booking-replies` also checks the role in `page.tsx`, as the repository rules require.

## Settings

| Setting | Where | Written by |
|---|---|---|
| "Let people reply to booking emails" | Settings → General | `viewer.me.updateProfile`, field `allowBookingReplies` |
| "Booking Replies" | event type, Advanced tab | event type update, field `bookingRepliesEnabled` |

Both optional on input. API v2 is unchanged. If a custom reply-to is set, the event type toggle explains that replies to it do not reach the Conversation.

## Metrics

Prefix `booking_replies.`: `inbound.received`, `inbound.refused`, `inbound.duplicate`, `inbound.processed` (tags status, match method, provider), `command` (tags name, state, sender kind), `relay.sent`, `relay.failed`, `notice.sent`, `notice.limited`, `address.resolve_failed`. Tags never contain addresses, tokens or booking numbers.
