# Booking Replies research

## Ingress and provider migration

**Decision.** Use dedicated Next.js ingress routes with independent provider credentials and an accepted-provider allowlist. Advertise one primary setup in admin while accepting configured old and new providers during cutover. Authenticate before routing, bound request size, normalize trusted envelopes, and acknowledge after durable acceptance.

**Rationale.** Postmark uses HTTPS Basic Auth and expects 200. Use Mailgun signed form deliveries, checking timestamps and binding replay tokens to the accepted delivery. Use SendGrid Inbound Parse signature verification on the raw request before multipart parsing. Direct delivery uses a private mTLS-authenticated gateway with an operator-managed client certificate, trusted SMTP envelope metadata and upstream authentication verdicts. The gateway must strip caller-supplied identity metadata and prevent bypass. [Postmark](https://postmarkapp.com/developer/user-guide/inbound/configure-an-inbound-server) · [Mailgun](https://documentation.mailgun.com/docs/mailgun/user-manual/webhooks/securing-webhooks) · [SendGrid](https://static1.twilio.com/docs/sendgrid/for-developers/parsing-email/securing-your-parse-webhooks)

**Alternatives considered.** One active credential would interrupt provider transitions. A public direct endpoint with a secret passed in the forwarding command would miss the operator trust requirement.

## Routing and authority

**Decision.** Use the trusted envelope token first, then a unique subject booking number, then indexed RFC message references. Use the existing integer Booking ID as the display number. For a seated slot use its canonical Booking ID. Record recipient-bound outbound Message-IDs and require verified current participant identity for fallback. Require either operator-attested mailbox identity or an applicable recipient-bound, unguessable outbound reference plus trusted aligned sender authentication for a command, subject to the existing action's equivalent credential check and current permission. If evidence falls short, leave the state untouched and use the existing action link in a failure notice only when the return mailbox and its entitlement are independently established.

**Rationale.** From matching establishes a claimed role. An inbound provider credential authenticates transport. Domain-level authentication alone cannot prove mailbox control. A recipient-bound reference supplies possession evidence comparable to an existing scoped email action link where that flow permits it. Unavailable or insufficient provider evidence therefore reduces which messages can act. Route tokens are shared within a booking and can travel in forwarded copies.

**Alternatives considered.** Granting authority based on From, booking number, or shared token would expose existing booking actions. Requiring login for every command would prevent eligible authenticated email replies from taking action.

## Booking actions and visibility

**Decision.** Reuse cancellation and seat removal policy from `packages/features/bookings/lib/handleCancelBooking.ts`. Extract shared confirm/decline orchestration from `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` for use by email and existing callers. Track attempt outcomes through booking audit. Produce a single recipient-specific projection for web history, relay cards, rosters and notices using current booking-page access plus the entry's original visibility restriction.

**Rationale.** Existing cancellation handles required reasons, permissions and downstream payment, calendar and notification behavior. The current request handler owns request decisions and decline side effects. Visibility can narrow when seat membership or Show attendees changes. Private history remains private after settings broaden.

**Alternatives considered.** Direct Prisma status writes would omit actions' side effects. A separate policy for each surface would make seat privacy inconsistent.

## Delivery durability and mail

**Decision.** Reuse the PostgreSQL tasker pattern with delivery IDs only, atomic durable scheduling, short polling, leases, and initial attempt plus retries after 5, 20 and 60 seconds. Use a transactional outbox, per-recipient delivery keys and stable Message-IDs, and persist action operation checkpoints. Adapt the existing Nodemailer transport to expose submission outcomes while preserving configured From and SMTP.

**Rationale.** Task payload logging in `packages/features/tasker/task-processor.ts` makes IDs appropriate. Default minute polling is too slow for the normal-path 60-second objective. The SMTP submit/commit boundary is ambiguous after a crash. Retry definite pre-submit failures and reconcile unknown submissions without automatic resend. Payment and other effects without replay-safe adapters require the same conservative reconciliation. Measure these cases as failures requiring operator attention.

**Alternatives considered.** In-request processing risks missing webhook deadlines. Retrying the whole action or relay fanout can duplicate irreversible effects. A separate broker would add deployment requirements.

## Parsing and preferences

**Decision.** Normalize provider-specific stripped text where available and use bounded plain/HTML cleanup with quote/signature fixtures and text-only output. Discard attachment bytes after counting. Configure instance rollout and ingress through server configuration plus the existing feature gate pattern. Use explicit default-on host and event preferences and apply owner override, instance domain and rollout during actual sends, processing, and reads.

**Rationale.** Shared normalization keeps provider behavior consistent, and worker-time checks handle permissions and switches changed after enqueue. Use established dependency and environment validation patterns. Direct raw MIME parsing may require an approved parser if the installed packages lack a suitable supported parser.

**Alternatives considered.** Persisting HTML or attachment payloads adds storage and rendering exposure. Evaluating settings solely at acceptance misses queued deliveries after disablement.
