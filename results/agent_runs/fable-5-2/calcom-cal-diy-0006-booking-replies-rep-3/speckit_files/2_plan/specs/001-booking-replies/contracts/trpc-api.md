# Contract: Application API (tRPC, server props, cron)

No public REST API and no API v2 endpoint is added or changed in this release. All additions are optional or new, so nothing existing breaks.

## New procedures

### `viewer.bookings.getConversation` (query, `authedProcedure`)

| | |
|---|---|
| Input | `{ bookingUid: string }` |
| Output | `BookingConversationDto` ([data-model.md](../data-model.md#dtos-packageslibdto)) |
| Access | Caller's user id must equal `Booking.userId`. Otherwise `FORBIDDEN`. Unknown uid: `NOT_FOUND` |
| Used by | `BookingDetailsSheet.tsx` |

Returns an empty `entries` list and `canSend: false` when the booking has no conversation and Booking Replies is off for it.

### `viewer.bookings.sendConversationMessage` (mutation, `authedProcedure`)

| | |
|---|---|
| Input | `{ bookingUid: string; text: string }`, `text` trimmed, 1 to 10,000 characters |
| Output | `{ entry: BookingConversationEntryDto; relayState: "RELAYED" \| "CAPPED" }` |
| Access | As above |
| Errors | `FORBIDDEN` (not the owner); `BAD_REQUEST` with code `booking_replies_off` when Booking Replies is not enabled for the booking; `TOO_MANY_REQUESTS` from the rate limiter |
| Effect | Same as a verified host reply by email: saved with audience `EVERYONE`, relayed one email per recipient, subject to the daily cap |

### `viewer.admin.bookingReplies.getStatus` (query, `authedAdminProcedure`)

Output:

```ts
{
  flagEnabled: boolean;
  replyDomain: string | null;
  providers: Array<{
    provider: "postmark" | "mailgun" | "sendgrid" | "smtp";
    configured: boolean;            // secret present and long enough; the secret is never returned
    webhookUrl: string;             // WEBAPP_URL + route; no credential in it
    senderVerification: "on" | "off_until_fixtures" | "needs_authserv_id";
  }>;
  taskerHealthy: boolean;           // false if a QUEUED row is older than 5 minutes
  stats30d: {
    bookingsWithMessages: number;
    messagesPerBooking: number;
    cancellationsByReplyShare: number | null;
    confirmationsByReplyShare: number | null;
    unmatchedShare: number | null;
  };
}
```

### `viewer.admin.bookingReplies.listInboundEmails` (query, `authedAdminProcedure`)

| | |
|---|---|
| Input | none |
| Output | `InboundEmailLogDto[]`, newest first, at most 50 |

## Changed inputs and outputs (additive)

| Procedure | Change |
|-----------|--------|
| `viewer.me.updateProfile` | optional input `bookingRepliesEnabled: boolean` |
| `viewer.me.get` | output gains `bookingRepliesEnabled: boolean` |
| `viewer.eventTypes.update` (`EventTypeUpdateInput`) | optional input `bookingRepliesEnabled: boolean \| null` |
| Event type by-id query used by the editor | output gains `bookingRepliesEnabled: boolean \| null` and `ownerBookingRepliesEnabled: boolean` (to show the effective value) |
| `viewer.features.map` | gains key `booking-replies` |

## Server-side props of the public booking page

`bookings-single-view.getServerSideProps.tsx` adds one prop:

```ts
conversation: BookingConversationDto | null
```

- Built by `ConversationViewService.getForViewer` from values the function already computes: whether the signed-in user is the owner, the `seatReferenceUid`, the event type's `seatsPerTimeSlot` and `seatsShowAttendees`.
- `null` when the feature is off for the instance, when the booking has no conversation, or when the viewer is on a seated event with no seat reference and is not the owner.
- `canSend` is always `false` here.
- No new public tRPC procedure exists. Message text reaches a browser only through this prop and through `getConversation`.

## Cron routes

| Route | Schedule | Authorisation | Effect |
|-------|----------|---------------|--------|
| `GET /api/tasks/cron` (existing) | every minute | existing | runs `processBookingReply` tasks |
| `GET /api/cron/booking-replies-cleanup` (new) | daily | `CRON_API_KEY` or `Bearer CRON_SECRET`, as `calendar-subscriptions-cleanup` | deletes `InboundEmail` and `BookingReplyNotice` rows older than 30 days; returns `{ deletedInboundEmails, deletedNotices }` |

## Tasker

| Task type | Payload | Handler |
|-----------|---------|---------|
| `processBookingReply` | `{ inboundEmailId: string }` | `packages/features/tasker/tasks/processBookingReply.ts` → `getInboundEmailProcessingService().process(id)`; `maxAttempts: 5`, `minRetryIntervalMins: 1` |

The payload carries no address, subject or text.

## UI contract

`BookingConversation` (`apps/web/modules/bookings/components/BookingConversation.tsx`) takes `{ conversation: BookingConversationDto; onSend?: (text: string) => void }`.

- Renders `text` as a text node inside an element with `white-space: pre-wrap`. It never uses `dangerouslySetInnerHTML`, Markdown rendering or automatic link creation.
- Shows the composer only when `onSend` is given and `conversation.canSend` is true.
- When `repliesEnabled` is false and there are entries, shows them with a line saying new replies are not accepted (US7.4).
- All labels come from translation keys.
