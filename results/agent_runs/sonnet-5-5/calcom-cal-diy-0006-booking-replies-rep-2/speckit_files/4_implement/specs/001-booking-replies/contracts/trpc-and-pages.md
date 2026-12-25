# Contract: Conversation and settings surfaces

## tRPC (`packages/trpc/server/routers/viewer/bookings/`)
- `replies.list({ bookingUid })` -> `{ messages: ConversationMessageDto[], participantsLine }`. Signed-in host only.
- `replies.post({ bookingUid, body })` (body 1..10,000, plain text) -> `{ id }`. Signed-in host only; relayed per FR-011 to FR-014.
- Admin (`viewer.admin.bookingReplies.get`): `{ provider, inboundDomain, instructions, recentEmails[50] }`. Instance admins only.

## Booking page (attendees, no account)
`apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx` loads the conversation server-side via the same viewer function. For seated events it needs `?seatReferenceUid=` matching a seat on the booking; otherwise no conversation data is returned. Messages with `HOST_ONLY` visibility are never returned.

## ConversationMessageDto
`{ id, senderLabel, senderKind, body, createdAt, command?, commandResult? }`. `senderLabel` is "An attendee" for seat attendees on events with `seatsShowAttendees` off. Emails are never included for those viewers.

## Settings
- Settings -> General: "Let people reply to booking emails" (`user.updateProfile` metadata).
- Event type Advanced tab: "Booking Replies" (event type metadata).
- New i18n keys in `packages/i18n/locales/en/common.json`.

## Outbound email contract
Booking emails: `Reply-To: reply+<token>@<domain>`, `From` unchanged, subject ends with ` [#<booking id>]`.
Relay email: `From: "<name> via <EMAIL_FROM_NAME>" <EMAIL_FROM>`, `Reply-To` as above, text, booking card, "In this conversation" line (FR-013 filtered).
