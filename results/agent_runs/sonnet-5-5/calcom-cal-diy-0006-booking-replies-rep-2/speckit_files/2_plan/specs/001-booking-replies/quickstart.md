# Quickstart: validating Booking Replies

## Prerequisites
- `yarn`, a local Postgres, `.env` from `.env.example`.
- Set `BOOKING_REPLIES_INBOUND_DOMAIN=replies.localtest.me`, `BOOKING_REPLIES_PROVIDER=postmark`, `BOOKING_REPLIES_POSTMARK_USER=u`, `BOOKING_REPLIES_POSTMARK_PASSWORD=p`.
- `yarn prisma generate && yarn workspace @calcom/prisma db-migrate`; enable the `booking-replies` flag.
- `yarn dev` (emails are captured by the local mail catcher in `packages/emails/docker-compose.yml`).

## Scenarios
1. **Relay (Story 1)**: create a booking, confirm its email carries `Reply-To: reply+...` and a `[#id]` subject. POST a Postmark-shaped payload to `/api/inbound-email/postmark` with Basic `u:p` replying as the attendee; expect a relayed email to the host and the message in the booking details Conversation.
2. **Commands (Stories 2, 3)**: reply `CANCEL feeling unwell` with passing DMARC in the payload; expect cancellation with reason and audit source "email reply". Repeat with failing DMARC; expect no change and a notice to the host. Reply `CONFIRM` as an attendee; expect no status change.
3. **Seats (Story 4)**: 3-seat slot with Show attendees off; confirm no attendee name or email appears in other seats' emails or page.
4. **Fallback matching (Story 6)**: send to the bare address with `[#id]` from an on-booking address (posted) and from an outside address (dropped, no notice).
5. **Auth (Story 8)**: wrong Basic, stale Mailgun timestamp, unset SendGrid secret -> all rejected, nothing stored.
6. **Settings (Story 7)**: turn the host toggle off; new emails have no Reply-To; replying to an old one yields the "no longer accepts replies" notice.

## Automated checks
```bash
yarn prisma generate
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/booking-replies packages/trpc/server/routers/viewer/bookings/confirm.handler.test.ts packages/features/bookings/lib/handleCancelBooking
```
