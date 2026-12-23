# Research: Booking Replies

## Decisions

### Inbound provider boundary

- **Decision**: Add provider-specific request verifiers and normalizers for Postmark, Mailgun, and SendGrid, plus a generic authenticated adapter for operator-managed mail servers. Each adapter produces one normalized inbound envelope and delegates all business logic to a Booking Replies service.
- **Rationale**: Repository review found no inbound email parsing integration for these providers. Existing webhook routes establish Next.js route handlers with request validation/authentication, while Cal.diy domain features keep business behavior in feature services.
- **Alternatives considered**: Reusing `packages/app-store/sendgrid` was rejected because its SendGrid integration is outbound/contact sync, not inbound email. Provider logic embedded in route handlers was rejected because it mixes transport details with booking access and state rules.

### Provider authentication and sender identity

- **Decision**: Verify provider webhook signatures/secrets at the transport edge. Preserve provider-reported sender authentication results (SPF/DKIM/DMARC) in troubleshooting metadata, but identify the participant from the normalized From address and booking records, as required by the spec.
- **Rationale**: Webhook authenticity protects the endpoint from forged provider requests; the feature specification explicitly says sender authentication results alone must not reject an email or determine its participant role.
- **Alternatives considered**: Requiring sender SPF/DKIM/DMARC success was rejected because forwarding and email service behavior can cause legitimate replies to fail those checks.

### Reply address and booking resolution

- **Decision**: Derive a stable opaque routing token from the booking UID using a versioned HMAC key held in server configuration; combine it with the configured inbound domain. Verify the token and load the referenced booking on receipt. Resolve in order: valid token, booking UID/number in subject, then recognized RFC Message-ID references mapped to conversation messages.
- **Rationale**: The existing booking UID is a random unique identifier, not a sequential database ID. A keyed signature prevents token forgery without storing a bearer token in the database, while deterministic generation lets every booking email reuse the same address. Keep prior key versions configured during key rotation so already-sent addresses continue to work.
- **Alternatives considered**: Storing plaintext tokens was rejected because the token is a routing secret. Storing random tokens only as hashes was rejected because the service could not recreate the same reply address for later booking emails without also storing a recoverable value. Subject-only resolution was rejected because subjects may be edited or collide.

### Booking commands and side effects

- **Decision**: Parse only the first word of the first non-empty reply line, case-insensitively, and dispatch authorized commands to existing booking action services. Reuse cancellation handling in `packages/features/bookings/lib/handleCancelBooking.ts`; move confirmation/decline logic toward a shared service boundary because the current confirmation/decline orchestration is partly bound to the viewer tRPC handler. Record an email-origin actor and source in booking audit history.
- **Rationale**: Existing cancellation code handles lifecycle effects such as payment, calendar, notification, webhook, and task behavior. Confirmation delegates substantial work to `handleConfirmation`; the tRPC handler currently owns logged-in authorization and decline handling, which email processing must not bypass by impersonating a session.
- **Alternatives considered**: Reimplementing status updates inside the inbound service was rejected because it would miss existing booking side effects. Calling the tRPC handler with a fabricated user/session was rejected because it conflates transport authorization with domain behavior.

### Conversation persistence, visibility, and delivery

- **Decision**: Persist ordered plain-text conversation messages with sender category, normalized sender address, origin, optional command/outcome, omitted-attachment count, and a message reference for threading. Use the existing booking access/participant checks for both Conversation display and host UI sends. Resolve recipients from booking participants, omit the sender, and send outside-sender messages to the host only.
- **Rationale**: A single `Booking` is already the shared slot for a seated event, with individual seat attendees related through `BookingSeat`; booking-scoped messages therefore naturally give all seats in that slot one conversation. Existing booking details and participant pages already enforce separate visibility rules.
- **Alternatives considered**: Creating a conversation per seat was rejected because it violates FR-016. Reusing booking audit rows for message content was rejected because audit records have different access, retention, and purpose.

### Troubleshooting records and retention

- **Decision**: Store provider, provider event ID, sender/recipient addresses, subject, authentication results, processing status, optional booking relation, and timestamps in a dedicated inbound status model. Never persist the MIME/body or attachment payload. Delete records older than 30 days with a scheduled cleanup task; expose only the latest 50 rows to operators.
- **Rationale**: Dedicated records make operational status review possible while enforcing the explicit body-exclusion and retention requirements. Provider event IDs support webhook retry idempotency.
- **Alternatives considered**: Logging full webhook payloads was rejected because it retains message bodies and may leak sensitive booking information. Keeping unbounded status history was rejected because the spec sets a 30-day retention period.

### Settings and instance availability

- **Decision**: Store host and event-type `bookingRepliesEnabled` flags as default-true fields on their existing records; event type remains subordinate to host preference. Read the inbound domain/provider and webhook credentials from instance server configuration. The feature is unavailable when no inbound domain is configured. An admin-only page reports configured provider/domain, setup guidance, and recent statuses.
- **Rationale**: This follows established user/event-type setting and server configuration boundaries while separating deployment secrets from browser-visible settings. The spec asks for an operator status/configuration view and setup guidance, not browser access to provider credentials.
- **Alternatives considered**: Storing provider secrets in a generally queryable settings row was rejected because it creates unnecessary credential exposure risk. Putting preferences only in JSON metadata was rejected in favor of explicit, indexed, typed settings with straightforward default behavior.

## Repository Findings

- Current stack and source layout: TypeScript monorepo; Next.js app in `apps/web`; tRPC under `packages/trpc`; Prisma/PostgreSQL under `packages/prisma`; shared business features under `packages/features`.
- Inbound webhook examples: `apps/web/app/api/webhook/app-credential/route.ts` and `apps/web/app/api/webhooks/calendar-subscription/[provider]/route.ts`.
- Outbound booking email behavior: `packages/features/bookings/lib/BookingEmailSmsHandler.ts` and email-manager services.
- Cancellation: `packages/features/bookings/lib/handleCancelBooking.ts`.
- Confirmation and decline: `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` and `packages/features/bookings/lib/handleConfirmation.ts`.
- Booking access and host details: `packages/features/bookings/services/BookingAccessService.ts`, `BookingDetailsService.ts`, and the `viewer/bookings` tRPC handlers.
- Participant booking page: `apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx` with legacy server-side view data in `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx`.
- Booking audit attribution: `packages/features/booking-audit` and `BookingAudit`/`AuditActor` models in `packages/prisma/schema.prisma`.
- Event-type editor: `apps/web/app/(use-page-wrapper)/event-types/[type]/page.tsx` and tabs under `packages/features/eventtypes/components/tabs/`.
- Admin settings routes are protected by the `(admin-layout)` route group under `apps/web/app/(use-page-wrapper)/settings/`.
- `.specify/memory/constitution.md` is the unfilled template. The repository's supplied Cal.diy Development Guide is used as the operative engineering guidance for this design.

## Clarifications Resolved

No unresolved `NEEDS CLARIFICATION` items remain. The explicit decisions above resolve integration, provider configuration, sender identity, token storage, audit attribution, and retention details using the feature spec and current repository architecture.
