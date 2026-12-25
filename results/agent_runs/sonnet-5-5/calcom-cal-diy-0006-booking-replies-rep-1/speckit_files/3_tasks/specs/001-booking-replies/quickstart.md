# Quickstart: validating Booking Replies

Prerequisites: `yarn`, local Postgres, `yarn prisma generate`, `yarn workspace @calcom/prisma db-migrate`; enable the `booking-replies` flag in the `Feature` table; set `.env` per [contracts/configuration.md](./contracts/configuration.md) (e.g. `BOOKING_REPLIES_INBOUND_DOMAIN=replies.localhost`, `BOOKING_REPLIES_DIRECT_TRUSTED_CIDRS=127.0.0.0/8,::1`).

## Automated
```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/booking-replies packages/trpc/server/routers/viewer/bookingReplies packages/emails
```
Expected: all pass, including provider-verification tests, parser tests, command-permission matrix, hidden-attendee redaction and loop-cap tests.

## Manual end-to-end (local)
1. `yarn dev`; create a booking as an attendee; open the confirmation email (MailHog/`yarn dx` mail UI). Check `Reply-To: reply+…@replies.localhost` and subject ending `[#<id>]`. (US1.4)
2. Simulate a reply through the Direct route:
   `curl -X POST localhost:3000/api/inbound-email/direct -H 'content-type: message/rfc822' --data-binary @sample-reply.eml` — expect `200`, an `InboundEmail` row `QUEUED → PROCESSED`, the message in the host's booking details and a relayed email to the host. (US1.1)
3. Reply `CANCEL feeling unwell` from the attendee address with a passing `Authentication-Results` (matching `BOOKING_REPLIES_DIRECT_AUTHSERV_ID`): booking cancelled, usual emails, history shows source email reply. Repeat without the header: not cancelled, notice goes to the address on file. (US2, FR-020)
4. On a booking awaiting confirmation: host `CONFIRM` confirms; attendee `CONFIRM` does not. (US3)
5. Seated event with "Show attendees" off: confirm no relayed email or panel reveals another attendee. (US4, SC-005)
6. Post the same message twice, send an `Auto-Submitted: auto-replied` message, and 51 relays: one message, ignored, and capped respectively. (US5, SC-007)
7. Post to each route from an untrusted source (wrong secret, bad HMAC, stale timestamp, IP outside CIDRs): rejected, nothing queued. (US7.6)
8. Admin page `/settings/admin/booking-replies` as admin shows provider, domain, instructions and the last 50 rows without bodies. Switch the host setting off: new emails have no Reply-To address and old replies get the "no longer accepts replies" notice. (US7)
