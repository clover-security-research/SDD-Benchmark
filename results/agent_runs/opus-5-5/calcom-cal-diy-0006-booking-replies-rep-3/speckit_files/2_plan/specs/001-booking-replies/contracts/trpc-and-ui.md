# Contract: tRPC procedures, page data and UI surfaces

**Covers**: FR-016, FR-021, FR-022, FR-034, FR-035, FR-036 · **Research**: R14, R15, R18

All handlers are thin. They call services in `packages/features/booking-replies/services/` through DI containers and map `ErrorWithCode` to TRPCError through the existing middleware.

## tRPC

### `viewer.bookings.getConversation` (query, `authedProcedure`)

- **Input**: `{ bookingUid: string }` (zod).
- **Auth**: `BookingAccessService.doesUserIdHaveAccessToBooking`. Otherwise `FORBIDDEN`.
- **Output**:
  ```ts
  {
    enabled: boolean;                          // Booking Replies active for this booking
    canWrite: boolean;                         // viewer is the booking owner ∧ enabled
    relayPausedToday: boolean;                 // owner only
    messages: BookingReplyMessageDto[];        // time-ordered ascending
  }
  ```
- **Visibility**: the owner sees all messages. Other users with access see everything except `HOST_ONLY` and other seats' `SEAT_GROUP` (R15).
- At most 500 messages, newest last. Older messages are paged with `cursor` (`{ cursor?: string }`, uuid7).

### `viewer.bookings.sendConversationMessage` (mutation, `authedProcedure`)

- **Input**: `{ bookingUid: string; body: string /* 1..10000, trimmed */ }`.
- **Auth**: viewer id === `booking.userId`, otherwise `FORBIDDEN`. Booking Replies is active for the booking, otherwise `BAD_REQUEST booking_replies_disabled`.
- **Effect**: creates a `BookingReplyMessage` (`source=WEB_APP, senderKind=HOST, matchMethod=WEB_APP, senderAuth=NOT_APPLICABLE`) and enqueues relaying through the same processor path (R10/R16). The text is never parsed for commands (FR-022: "exactly like a host reply", minus commands, so the panel never cancels by accident).
- **Output**: `BookingReplyMessageDto`.
- Rate limit: 30 per minute per user (`checkRateLimitAndThrowError`).

### `viewer.admin.bookingReplies.getStatus` (query, `authedAdminProcedure`)

- **Output**: `{ status: BookingReplyStatusDto; recent: BookingReplyInboundEmailLogDto[] /* last 50, receivedAt desc */ }`.
- Never returns secrets, message bodies or pending payloads (FR-035).

### `viewer.me.updateProfile` (existing)

- Accepts the new optional field `bookingRepliesEnabled: boolean`. It is added to `updateProfile.schema.ts`, `get.handler.ts` and the `UserRepository` selects.

### `viewer.eventTypes.heavy.update` (existing)

- Accepts the new optional field `bookingRepliesEnabled: boolean` (`eventTypes/types.ts`). It is added to the event-type selects and `useEventTypeForm` defaults.

## Public booking page data (`/booking/[uid]`)

`bookings-single-view.getServerSideProps.tsx` adds a prop:

```ts
conversation: { enabled: boolean; messages: BookingReplyMessageDto[] } | null
```

It is resolved through `BookingReplyConversationService.listForViewer({ bookingId, viewer: { userId | null, isOwner, seatReferenceUid | null } })`. It is `null` when Booking Replies was never active for the booking (no thread and no messages). The reply token is never included.

## UI surfaces

| Surface | File | Behaviour |
|---|---|---|
| Conversation panel (host) | new `apps/web/modules/bookings/components/BookingConversation.tsx`, mounted as a `Section` in `BookingDetailsSheet.tsx` | Lists messages with sender name, kind badge, email (when visible), time, "not verified" badge, command/system lines ([notices.md](./notices.md)). A textarea + Send when `canWrite`. Uses `trpc.viewer.bookings.getConversation` / `sendConversationMessage` |
| Conversation panel (attendee) | new `apps/web/modules/bookings/components/BookingConversationReadOnly.tsx`, rendered in `bookings-single-view.tsx` | Read-only. Hint text: "Reply to any email about this booking to add a message" |
| Account toggle | `apps/web/modules/settings/my-account/general-view.tsx` | `SettingsToggle` "Let people reply to booking emails" (`booking_replies_user_setting_title` / `_description`). Default on |
| Event-type toggle | `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx` | `Controller name="bookingRepliesEnabled"` + `SettingsToggle` (pattern of `hideOrganizerEmail`). Disabled + "follows your account setting" when the user setting is off. Hidden when the instance is not configured |
| Admin page | `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx` + `apps/web/modules/settings/admin/booking-replies-view.tsx` | Instance status, providers, route URLs, per-provider setup steps, pipe-script snippets (Postfix, Exim), and a table of the last 50 inbound emails (time, provider, sender, subject, status, match method, booking number, auth result, error). The admin role is checked in `page.tsx` |
| Admin nav | `SettingsLayoutAppDirClient.tsx` | `{ name: "booking_replies", href: "/settings/admin/booking-replies" }` |

All visible strings use `t()` with `booking_replies_*` keys (FR-036). Message bodies are rendered as text with `whitespace-pre-wrap`. Only `http(s)` URLs become links (FR-023).
