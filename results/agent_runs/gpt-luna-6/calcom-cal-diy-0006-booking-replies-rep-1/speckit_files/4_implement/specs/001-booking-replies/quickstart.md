# Quickstart: Booking Replies Validation

This guide describes end-to-end validation scenarios for the implementation. It is a run guide, not an implementation recipe. See [data-model.md](data-model.md) and [contracts](contracts/) for payload and data details.

## Prerequisites

- A local Cal.diy checkout with dependencies installed and the normal PostgreSQL test/development database configured.
- The Prisma schema and migration for Booking Replies applied, and generated Prisma types refreshed.
- A configured inbound provider/domain and webhook verification secret, or a local custom-provider secret for self-hosted forwarding.
- Set `BOOKING_REPLIES_PROVIDER` and `BOOKING_REPLIES_INBOUND_DOMAIN` on the server. Configure `BOOKING_REPLIES_POSTMARK_USERNAME` / `BOOKING_REPLIES_POSTMARK_PASSWORD`, `BOOKING_REPLIES_MAILGUN_SIGNING_KEY`, `BOOKING_REPLIES_SENDGRID_WEBHOOK_SECRET`, or `BOOKING_REPLIES_CUSTOM_SHARED_SECRET` for the selected adapter.
- A host with a booking that has an attendee email, plus an event type with replies enabled.
- For provider tests, test webhook payloads from the selected provider or signed fixtures that preserve its raw request encoding.

The SendGrid inbound adapter validates `X-Booking-Replies-Signature` as an HMAC-SHA256 hex digest of the exact raw request body using `BOOKING_REPLIES_SENDGRID_WEBHOOK_SECRET`. The custom adapter expects its shared secret in `X-Booking-Replies-Secret`.

## Validation scenarios

1. **Enabled email reply and host reply**
   - Create or select a booking with replies enabled and an inbound domain configured.
   - Trigger a booking email to the host and attendee.
   - Confirm the configured outgoing `From` address is unchanged, each booking email has the same booking reply address, and the subject contains the booking UID.
   - Submit a normal reply and a host-authored message.
   - Confirm each accepted message appears in the host booking details and authorized participant booking page, then is delivered individually to all permitted recipients except its sender.

2. **Outside sender and seated booking**
   - Send a reply from an address not recorded as a host, attendee, or guest; confirm it is attributed as outside and delivered only to the host.
   - Use a seated event with multiple seats in one time slot. Confirm messages attach to the shared booking conversation. With attendee visibility disabled, confirm sender and recipient views do not reveal other seat identities or addresses.

3. **Booking matching and idempotency**
   - Exercise valid token matching, subject matching after removing the plus-address token, and `In-Reply-To`/`References` matching.
   - Exercise conflicting identifiers and unknown references; confirm no booking receives the message and the generic unavailable-address notice is used when reply delivery is possible.
   - Deliver the same provider message twice; confirm only one Conversation message/action is created.

4. **Commands and action outcomes**
   - Reply `CANCEL` from an attendee/guest/seat attendee and from the host where cancellation is allowed; verify the expected full-booking or seat-specific cancellation, reason, audit actor, and existing follow-up effects.
   - Reply `CONFIRM` and `DECLINE` from the host on a booking awaiting confirmation; verify the normal confirmation or decline behavior and audit outcome.
   - Send a recognized command from an unauthorized role and send commands in incompatible booking states. Confirm no unauthorized state change and verify a clear response; for a still-pending booking, confirm actionable Confirm and Decline controls are included.

5. **Settings, filtering, and operator view**
   - Disable replies globally, then override one event type to disabled and another to enabled. Confirm null inherits, explicit values override, and no address is advertised without inbound domain configuration.
   - Reply to a previously issued address after disabling replies; confirm no message/action is created and an unavailable-address notice is sent.
   - Submit automatic replies, out-of-office messages, bounces, and messages with attachments. Confirm automatic messages are ignored, attachment bytes are omitted, and recipients are told the attachment count.
   - Send a message beyond 10,000 characters and verify stored/relayed text is capped. Send enough messages to reach 50 relays in one UTC day and verify subsequent relays are limited.
   - Confirm the admin-only page shows effective provider/domain, setup guidance, and no more than 50 recent statuses; verify old status rows are removed after 30 days and bodies are absent from the operational record.

## Runnable checks

Run focused tests while implementing, then use the repository's standard checks for changed areas:

```bash
yarn prisma generate
yarn test packages/features/booking-replies packages/emails packages/trpc
yarn biome check <changed-files>
yarn type-check:ci --force
```

Expected outcome: accepted replies are matched once, visible only to authorized booking viewers, relayed according to role and visibility, and all unauthorized or ambiguous command inputs leave booking state unchanged. Provider status records remain body-free and are pruned at 30 days.
