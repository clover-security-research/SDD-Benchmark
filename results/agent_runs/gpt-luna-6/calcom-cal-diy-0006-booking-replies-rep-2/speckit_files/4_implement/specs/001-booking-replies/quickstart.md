# Quickstart: Booking Replies Validation

This guide describes validation after implementation is available. It assumes a development Cal.diy checkout with PostgreSQL, Prisma client generation, and the normal Yarn workspace dependencies configured.

## Prerequisites

1. Apply the feature migration and regenerate Prisma using the repository's normal schema workflow.
2. Configure these server-only variables: `BOOKING_REPLIES_INBOUND_DOMAIN`, `BOOKING_REPLIES_PROVIDER` (`POSTMARK`, `MAILGUN`, `SENDGRID`, or `OPERATOR`), the matching `BOOKING_REPLIES_{PROVIDER}_SECRET`, `BOOKING_REPLIES_HMAC_KEYS` as a JSON object keyed by version, and `BOOKING_REPLIES_HMAC_CURRENT_VERSION`. Each HMAC key must contain at least 32 characters. Keep prior key versions while issued addresses remain in use and keep the instance outbound email sender configured as usual.
3. Point the selected provider's inbound webhook to `/api/webhooks/booking-replies/{provider}`. The endpoint accepts requests up to 5 MiB. Postmark uses its server token, Mailgun uses timestamp/token HMAC-SHA256 verification, and SendGrid/operator deliveries use the configured shared secret in a bearer token or `x-booking-replies-secret` header. For local work, use provider test deliveries or the operator adapter.
4. Use a development booking with an enabled event type and host preference. For command validation, create one booking that requires confirmation and one cancellable accepted booking.

Configuration is server-only. Use repository environment/secret management; do not put provider credentials or HMAC secrets in UI settings. See [the interface contract](contracts/booking-replies.md) and [the data model](data-model.md).

## Automated checks

Run the feature package tests after implementation:

```bash
yarn test packages/features/booking-replies
```

Run the affected web/tRPC tests by their test file paths, then check repository types:

```bash
yarn test packages/trpc/server/routers/viewer/bookings
yarn type-check:ci --force
```

Expected result: provider adapter, token resolution, message extraction, idempotency, sender policy, action integration, persistence, and API tests pass; type checking succeeds for all changed workspaces.

Inbound status rows are removed by the existing authenticated `/api/tasks/cleanup` scheduled task after their `expiresAt` time (30 days after receipt).

## End-to-end scenarios

### Ordinary participant reply

1. Enable replies for a host and event type and create a booking.
2. Inspect each generated booking email: `From` stays the configured outgoing address, `Reply-To` uses the same booking-specific inbound address, and the subject contains the booking UID/number.
3. Reply as a booking attendee with plain text, then reply again to the relayed message.
4. Open the host booking details and participant booking page.

Expected: both messages appear in chronological order in one Conversation; each reaches the other eligible participants once; the sender receives no duplicate; reply threading remains on the same booking; hidden attendee details remain hidden.

### Command authorization and existing effects

1. Send `CANCEL` with an optional first-line reason from an attendee on a cancellable booking.
2. Send `CONFIRM` from the host on a pending booking; repeat with an attendee.
3. Send `DECLINE` with a reason from the host on another pending booking.

Expected: authorized actions use the normal booking lifecycle effects and notifications and create audit attribution for the email sender. Unauthorized `CONFIRM`/`DECLINE` leaves state unchanged and is retained as an ordinary message. A recognized command that cannot apply gives its authorized sender a useful explanation.

### Outside sender, seated event, and inbound safety

1. Reply from an address not attached to a booking.
2. Send from one seat attendee on a booking with multiple seats in one slot.
3. Deliver the same provider event twice, an automatic response, an invalidly signed webhook, and a reply containing an attachment.

Expected: outside sender content is relayed to the host only; all seat attendees in a slot use the same Conversation; duplicate and automatic messages do not create duplicate relays; invalid webhook authentication is rejected; attachment bytes are omitted and the count is stated. Processing status retains authentication diagnostics but no body content.

### Settings, fallback matching, and retention

1. Disable replies at the host level, then at the event-type level; deliver to a previously issued address.
2. Configure an instance without an inbound domain.
3. Remove the reply token from a test message and try subject UID matching, then a known RFC reply reference.
4. Review the admin status page with more than 50 generated records and records older than 30 days.

Expected: no new reply address is emitted when disabled or unavailable; old addresses receive one unavailable notice; fallback resolution follows token, subject, then recognized message reference; the admin view shows at most 50 recent rows and excludes expired records and all message bodies.
