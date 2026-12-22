# Contract: tRPC procedures and settings fields

**Covers**: FR-018, FR-024 to FR-026, FR-032 to FR-035, US6.

All handlers are thin. They validate input with zod, check access, call a service from `@calcom/features/booking-replies` through its DI container, and map `ErrorWithCode` to `TRPCError` using the existing `errorConversionMiddleware`. Return types are DTOs, never Prisma types.

## 1. Host Conversation: `viewer.bookings.replies.*` (authed)

Router file: `packages/trpc/server/routers/viewer/bookings/replies/_router.ts`, merged into the bookings router.

### `list` (query)
- **Input**: `{ bookingUid: string }`
- **Access**: `BookingAccessService.doesUserIdHaveAccessToBooking({ userId, bookingId })`, the same check `getBookingDetails` uses. Otherwise `FORBIDDEN`.
- **Output**:
  ```ts
  {
    enabled: boolean;                       // FR-034 for this booking
    bookingNumber: number;                  // booking.id, shown as "Booking #n"
    canPost: boolean;                       // viewer is the organizer (booking.userId)
    participants: ConversationParticipantsDto;   // host view: full list
    messages: ConversationMessageDto[];     // host sees every message, oldest first, max 200 (cursor: `before` id)
  }
  ```

### `post` (mutation)
- **Input**: `{ bookingUid: string; text: string (1..10_000, trimmed) }`
- **Access**: `ctx.user.id === booking.userId` (the host, as the spec's Assumptions define it). Otherwise `FORBIDDEN`. Booking Replies must be enabled for the booking. Otherwise `BAD_REQUEST` `booking_replies_disabled`.
- **Behaviour**: saves a `BookingReplyMessage` with `matchedBy = WEB`, `senderRole = HOST`, `senderVerified = true`, then relays it under the host-message rules (FR-025, and FR-022 is satisfied because the host is signed in). The text is never parsed as a command; commands come only from email.
- **Rate limit**: `checkRateLimitAndThrowError({ rateLimitingType: "core", identifier: "bookingReplies.post:" + userId })`. The 50/day relay cap (FR-030) still applies.
- **Output**: `ConversationMessageDto`.

## 2. Attendee Conversation: `viewer.public.bookingReplies.list` (public)

Router: `packages/trpc/server/routers/publicViewer/bookingReplies.handler.ts`, lazy-imported in `publicViewer/_router.tsx`.

- **Input**: `{ bookingUid: string; seatReferenceUid?: string }`
- **Access model**: the same as the existing booking page (FR-026). Whoever holds the booking UID link, or the seat link, may read what that page already shows.
  - If `seatReferenceUid` is given, it must belong to the booking (otherwise `NOT_FOUND`), and the viewer is that seat.
  - Without it, on a seated event, the viewer is "anonymous slot viewer" and sees host messages only.
  - On a non-seated event, the viewer is the booker side: the attendees and guests of that booking.
  - A signed-in host who opens the page gets the host view, using the same `checkIfUserIsHost` logic as `bookings-single-view.getServerSideProps`.
- **Output**:
  ```ts
  {
    enabled: boolean;
    participants: ConversationParticipantsDto;   // limited per FR-021
    messages: ConversationMessageDto[];          // filtered by ConversationVisibilityService.visibleTo(viewer)
    onlyHostSeesYourMessages: boolean;           // seated + Show attendees off → panel notice (US4-2)
  }
  ```
- **Rate limit**: `core`, per IP hash.
- **Read-only**: there is no public write procedure. Attendees reply by email only.

## 3. Admin: `viewer.admin.bookingReplies.*` (`authedAdminProcedure`)

Router: `packages/trpc/server/routers/viewer/admin/bookingReplies/_router.ts`.

### `getConfig` (query) → output
```ts
{
  inboundDomain: string | null;
  featureFlagEnabled: boolean;
  channels: { channel: "POSTMARK"|"MAILGUN"|"SENDGRID"|"MTA"; configured: boolean; inboundUrl: string }[];
  // sendgrid inboundUrl shows ".../sendgrid/<your BOOKING_REPLIES_SENDGRID_KEY>" placeholder, never the key
  mtaAuthservId: string | null;
}
```
**No secret values are ever returned.**

### `listInboundLog` (query)
- **Input**: `{ status?: "QUEUED"|"PROCESSED"|"IGNORED"|"FAILED" }`
- **Output**: the last 50 rows, newest first:
  ```ts
  { id; receivedAt; channel; fromAddress; toAddresses; subject; status; statusReason; bookingId; bookingUid?; matchedBy; error; authResults }[]
  ```
  No bodies are returned (FR-035, FR-036).

Non-admins get `FORBIDDEN` from the procedure, and the page redirects through the `(admin-layout)` role check (US6-5).

## 4. Settings fields

| Field | Where | Contract change |
|---|---|---|
| `bookingRepliesEnabled: boolean` | `viewer.me.updateProfile` input (`updateProfile.schema.ts`), `viewer.me.get` output | Optional in input, so the change is non-breaking. Default `true`. |
| `bookingRepliesEnabled: boolean` | `viewer.eventTypes.update` input (`eventTypes/types.ts`), event-type form values | Optional in input. Default `true`. Inherited by managed event types. |

API v1 and v2 are unchanged in this release. If v2 is extended later, the new fields will be added as optional (`agents/rules/api-no-breaking-changes.md`).

## 5. i18n keys (all in `packages/i18n/locales/en/common.json`)

`booking_replies`, `booking_replies_setting_title` ("Let people reply to booking emails"), `booking_replies_setting_description`, `booking_replies_event_type_setting`, `booking_replies_event_type_setting_description`, `booking_replies_host_setting_off_hint`, `conversation`, `booking_number` ("Booking #{{number}}"), `booking_reply_post_placeholder`, `booking_reply_send`, `booking_reply_only_host_sees_your_messages`, `booking_reply_in_conversation`, `booking_reply_in_conversation_limited`, `booking_reply_attendee_count`, `booking_reply_sender_not_verified`, `booking_reply_from_outside_address`, `booking_reply_attachments_not_included`, `booking_reply_message_truncated`, `booking_reply_reply_above_line`, `booking_reply_relay_subject`, `booking_reply_cancelled_by_reply`, `booking_reply_confirmed_by_reply`, `booking_reply_declined_by_reply`, `booking_reply_confirmation_requested`, `booking_reply_command_refused`, `booking_reply_refused_*` (one per notice reason), `booking_reply_notice_subject`, `booking_reply_no_longer_accepts_replies`, `booking_reply_keywords_help`, `booking_reply_action_request_subject`, `booking_reply_action_confirm_button`, `booking_reply_action_link_expired`, `booking_reply_host_broadcast_needs_panel`, admin keys `booking_replies_admin_*`.
