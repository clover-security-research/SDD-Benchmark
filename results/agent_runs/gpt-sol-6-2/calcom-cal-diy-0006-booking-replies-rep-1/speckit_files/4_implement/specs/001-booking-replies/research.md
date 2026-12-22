# Research — Booking Replies

## Booking identity and outbound coverage

- **Decision** — Use the existing positive decimal `Booking.id` as the booking number. The checkout has a numeric ID and a public UID but no dedicated booking-number field or email suffix. Issue a separate opaque, high-entropy reply address using a unique token and an atomic create-or-read on booking ID. Keep the minted domain in the address and retain inbound handling for previously issued domains during a domain migration.
- **Rationale** — `BookingSeat.bookingId` already groups seats. A single address per booking keeps organizer, attendee and workshop mail consistent, including delayed mail and legacy bookings. Neither routing identifier is an authorization credential.
- **Alternatives considered** — A per-seat mailbox would fragment a workshop. A new booking-number sequence duplicates the existing numeric key. Using the public booking UID as the mailbox token would couple two access surfaces.
- **Integration** — Trace senders from `packages/emails/email-manager.ts`, booking templates, booking notification taskers and workflow/custom reminder senders. Resolve decorations from the explicit booking identity at actual send time, preserve SMTP and envelope configuration, and assign/register an outgoing Message-ID before send. Keep the existing Reply-To when the feature is disabled. Apply the suffix to booking subjects, including disabled booking mail, per FR-002. Historical emails with no recorded parent ID can still use other available routing methods.

## Transport and sender evidence

- **Decision** — Use separate authenticated adapters behind one canonical intake service. Accept all configured adapters concurrently. Keep selected provider as an admin display preference. Treat provider verification, claimed From, verified sender evidence and booking permission as separate checks.
- **Rationale** — An authenticated provider reports a delivery, including forwarded and spoofed From addresses. A bare reported SPF/DKIM result or an Authentication-Results header supplied by the sender cannot grant action permission. Persist bounded authentication diagnostics separately from trusted evidence.
- **Alternatives considered** — A single active route interrupts migrations. Address matching, routing tokens and parent IDs provide insufficient proof for commands. Keep safe web action fallbacks for participants whose mail lacks authoritative identity evidence.

## Processing, retries and delivery

- **Decision** — Use the PostgreSQL-backed InternalTasker pattern and durable state. Commit the normalized intake record and work reference before acknowledgement. Use a frequent worker drain with a 10-second target, concurrent claims with expiring leases, and three delayed retries after the initial attempt (15 seconds, 60 seconds and 5 minutes). Keep the cron path for recovery. Use transactionally recorded relay work with per-recipient keys and a separate operation key for each command.
- **Rationale** — The existing Tasker README documents a one-minute cron and three total attempts by default. Those defaults alone cannot meet the normal 60-second target or the required retry count. An asynchronous worker can recover from restarts and bound intake latency. Persist IDs rather than bodies in task payloads.
- **Alternatives considered** — Inline processing risks provider timeouts. A managed-only queue would add a self-hosting dependency. A unique Message-ID constraint alone cannot prevent duplicate relays or side effects.
- **Delivery trade-off** — Configured SMTP may have no idempotency or reliable lookup after a timeout following submission. Keep a stable outbound Message-ID and persist an uncertain outcome for reconciliation. Retry definite pre-acceptance failures and effects with proven idempotency. Do not blindly resubmit an uncertain SMTP delivery. Apply the same principle to payment, calendars and other external booking effects.

## Visibility, rollout and telemetry

- **Decision** — Use one server-side audience policy for reads, relay fanout, participant lines, cards and action feedback. Compute entitlement at read and dispatch time and preserve ingestion scope as a maximum audience. Treat ambiguous seat membership conservatively. Use default-on absent preferences and an instance feature flag plus server-side inbound configuration.
- **Rationale** — Participant identity and links are sensitive even when the message body is hidden. Live checks let disablement and revoked access take effect. The same policy covers authenticated organizers and existing attendee access.
- **Alternatives considered** — UI-only hiding exposes payloads and leaves email unprotected. A separate thread per seat conflicts with shared workshop coordination. Storing secret credentials alongside editable preferences would unnecessarily widen access.
- **Instrumentation** — Reuse existing structured logging and task diagnostics. Retain bounded delivery records for 30 days and keep aggregate counters separately from message content. Use manual beta labels for unmatched legitimate mail, since unmatched traffic cannot be classified from routing alone.

## Action and access integration

- **Decision** — Extract reusable confirmation and decline orchestration from `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` into the booking service layer, preserving existing callers and `handleConfirmation.ts`. Delegate cancellation through `handleCancelBooking.ts` with the canonical actor and resolved booking or seat reference. Apply an explicit organizer and pending-state guard for confirm/decline. Require trusted exact-mailbox evidence from the direct authenticated submission path, or equivalent trusted provider evidence if the deployment can supply it. Domain alignment alone is insufficient. Other deliveries use the existing authorized web flow.
- **Rationale** — Existing entry points own effects for refunds, calendars, workflows, notifications and webhooks. Generic booking access and email attribution are too broad for reply commands. On seated bookings, the public page can render a generic summary using only the shared UID, so Conversation needs independently validated booking-bound seat access or a verified organizer session.
- **Alternatives considered** — Calling public action endpoints as a service or copying status writes would bypass authorization or omit effects. Using a durable command operation with a state guard and effect checkpoints supports recovery even after booking state changes.

## Provider verification

- **Decision** — Use provider-supported HTTPS Basic authentication for Postmark, signed route requests for Mailgun, signed Inbound Parse security policy for SendGrid, and a private mutually authenticated endpoint for Postfix/Exim. Define the direct endpoint as a normalized handoff from the operator's trusted mail gateway. The pipe uses a URL as its only per-route setting, while transport trust and normalization are configured centrally on the mail server.
- **Rationale** — Postmark supports embedded HTTP credentials. Mailgun route forms provide timestamp, token and signature. SendGrid supports an ECDSA signature over the original request. Direct deployments need a transport trust boundary independent of headers in the message.
- **Alternatives considered** — A secret in a URL risks leaking into logs. A generic unauthenticated mail endpoint makes provider and sender assertions unverifiable.
- **References** — [Postmark inbound setup](https://postmarkapp.com/developer/user-guide/inbound/configure-an-inbound-server), [Mailgun route delivery](https://documentation.mailgun.com/docs/mailgun/user-manual/receive-forward-store/receive-http), [Mailgun signatures](https://documentation.mailgun.com/docs/mailgun/user-manual/webhooks/securing-webhooks), [SendGrid Parse security policy](https://www.twilio.com/docs/sendgrid/for-developers/parsing-email/securing-your-parse-webhooks).
