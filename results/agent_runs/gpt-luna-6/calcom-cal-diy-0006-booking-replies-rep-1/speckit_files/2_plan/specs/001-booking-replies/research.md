# Research: Booking Replies

## Existing repository patterns

### Booking email delivery

- **Decision**: Add the booking reply address and booking UID subject prefix through existing booking email templates and the central email manager. Keep the configured outgoing sender and Nodemailer transport unchanged.
- **Rationale**: `packages/lib/serverConfig.ts` owns outgoing transport and sender configuration; `packages/emails/templates/_base-email.ts` builds and sends Nodemailer payloads. Booking templates already set `replyTo` through `packages/lib/getReplyToHeader.ts`, which currently routes replies directly to event participants. Booking Replies should replace that route only when replies are enabled and an inbound domain is configured.
- **Alternatives considered**: Changing global `EMAIL_FROM` or the SMTP transport was rejected because inbound routing is booking-specific and the spec explicitly preserves the outgoing sender.

### Inbound request architecture

- **Decision**: Add an App Router webhook endpoint at `apps/web/app/api/webhooks/booking-replies/[provider]/route.ts`; parse each provider's raw request with an adapter and produce one canonical inbound envelope. Require provider-specific request authentication and a shared secret for the operator mail-server adapter. Match and persist accepted messages before acknowledging; enqueue follow-up command/relay work by persisted message ID only.
- **Rationale**: Existing App Router webhook handlers are under `apps/web/app/api/webhooks/`; `apps/web/app/api/webhooks/calendar-subscription/[provider]/route.ts` demonstrates provider routing and request handling. The feature's two-minute delivery target and provider retry behavior favor durable idempotent receipt and asynchronous relay using the existing tasker architecture.
- **Alternatives considered**: Supporting only a single vendor payload was rejected because the feature must support Postmark, Mailgun, SendGrid, and a self-hosted mail server. Direct SMTP delivery into the Next.js application was rejected; a mail server should forward normalized mail to the authenticated webhook contract.

### Provider normalization and request verification

- **Decision**: Normalize provider payloads to sender, destination, subject, message identifier, threading headers, text/HTML bodies, attachment count, and provider authentication signals. Verify the request before parsing or trusting these fields. Preserve the original raw body only in request memory for signature validation.
- **Rationale**: The providers use different formats: Postmark posts parsed JSON and supports Basic Authentication for inbound hooks; Mailgun routes post parsed form or JSON content and provide HMAC request signatures; SendGrid Inbound Parse posts multipart form data and supports request signature or OAuth validation. Provider documentation also describes their retry-on-failure behavior. A shared adapter boundary avoids provider rules leaking into matching and authorization.
- **Alternatives considered**: Storing or forwarding full MIME/raw email was rejected because attachments are omitted and troubleshooting records must not retain message bodies.
- **References**: [Postmark inbound processing](https://postmarkapp.com/developer/user-guide/inbound), [Postmark inbound webhook security](https://postmarkapp.com/developer/user-guide/inbound/configure-an-inbound-server), [Mailgun inbound HTTP routes](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/receive-http), [Mailgun webhook security](https://documentation.mailgun.com/docs/mailgun/user-manual/webhooks/securing-webhooks), [SendGrid Inbound Parse](https://www.twilio.com/docs/sendgrid/for-developers/parsing-email/inbound-email), [SendGrid Parse webhook security](https://www.twilio.com/docs/sendgrid/for-developers/parsing-email/securing-your-parse-webhooks).

### Booking action reuse

- **Decision**: Email commands call a shared application service that delegates cancellation to `packages/features/bookings/lib/handleCancelBooking.ts` and confirmation/decline to logic currently in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`, extracting a reusable service where needed. Keep authorization in the booking-replies service before lifecycle invocation.
- **Rationale**: The cancellation handler owns payment, calendar, recurring and seated-event behavior. The confirmation handler already invokes the normal acceptance/decline side effects and identifies itself as a shared entry point still needing service extraction. Raw status updates would omit required behavior.
- **Alternatives considered**: Direct Prisma status changes were rejected because they bypass normal follow-up communications, refunds, calendar behavior, and audit events.

### Message persistence and visibility

- **Decision**: Introduce a booking-linked conversation message model and service, separate from internal notes. Reuse existing booking access checks and event visibility values for host and participant reads, including `EventType.seatsShowAttendees` and `EventType.hideOrganizerEmail`.
- **Rationale**: `BookingInternalNote` is explicitly host-only. `BookingSeat` joins attendee seats to a booking and represents the shared time slot, while booking read paths already filter attendee identity. Conversation access must preserve those boundaries independently of inbound sender identity.
- **Alternatives considered**: Reusing internal notes or adding messages to booking metadata was rejected because both weaken clear access controls, indexing, and auditing.

### Host/event settings and operator configuration

- **Decision**: Store the host-wide setting as a typed User boolean defaulting true and event-type override as a nullable boolean where null inherits the host setting. Keep provider/domain/secrets in server-only deployment configuration; present effective provider/domain and setup instructions in an admin-only page, alongside statuses.
- **Rationale**: `EventType` uses typed booleans for event behavior and supports nullable settings; User has first-class account settings. Admin pages live under the `(admin-layout)` route and use `authedAdminProcedure` for data. Avoiding persisted provider secrets keeps inbound configuration out of ordinary user tables and API payloads.
- **Alternatives considered**: Storing configuration secrets in general settings or returning secret values in the admin UI was rejected. Making both booleans non-null was rejected because an event override must distinguish inheritance from an explicit enabled value.

### Durable work and operational records

- **Decision**: Persist provider message identity/status and any accepted Conversation message before acknowledging receipt, schedule command/relay work by message ID through the repository tasker pattern, and keep a body-free 30-day inbound log. Clean old rows using the existing authenticated cron/cleanup route convention. Build the operator table from the 50 newest rows.
- **Rationale**: `packages/lib/tasker/Tasker.ts` and booking/webhook taskers support synchronous test mode and async production processing. `apps/web/app/api/cron/` provides established authenticated maintenance routes. Persisted idempotency prevents provider retries from duplicating messages or commands.
- **Alternatives considered**: Running all provider retries without a durable receipt record risks duplicate or lost work; keeping complete provider payloads for diagnosis conflicts with the body-retention requirement.

## Resolved assumptions

- The existing stable `Booking.uid` is the booking number included in subjects and used for the subject fallback.
- Operator setup is deployment/provider-console configuration rather than an application form for storing credentials. The admin page guides setup and reports effective settings.
- Relays may run asynchronously after the accepted message is durably stored; the service target is for appearance and delivery within two minutes, not synchronous completion of a provider request.
- The booking's current recorded participant addresses determine recognized sender roles. An incoming provider's authentication signals do not replace this role mapping.
- The feature reuses current booking page permissions and does not grant a participant new access solely because they replied.
