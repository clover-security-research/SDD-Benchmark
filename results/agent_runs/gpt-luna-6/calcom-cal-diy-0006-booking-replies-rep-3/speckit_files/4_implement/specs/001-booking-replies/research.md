# Research: Booking Replies

## Decisions

### 1. Keep inbound delivery separate from outgoing email

**Decision**: Add a versioned inbound HTTP endpoint and a provider-neutral normalization/service boundary. The endpoint accepts a signed canonical message envelope containing the original RFC822 message; provider adapters and operator-managed mail servers forward accepted messages to that contract. Configure inbound method, domain, and shared signing secret independently from outgoing mail settings. The current Nodemailer transport and sender remain unchanged.

**Rationale**: The current outbound configuration is centralized in `packages/lib/serverConfig.ts`, and booking templates use the email manager plus Reply-To helpers. There is no inbound mail endpoint or mail receiving service in the repository. The requested hosted and self-hosted modes therefore need a new inbound boundary that does not depend on how outgoing email is delivered. A single canonical contract lets supported hosted ingress and an operator's MTA share parsing and processing behavior.

**Alternatives considered**:

- Receive SMTP or poll IMAP in the web application: rejected because it couples inbound credentials, availability, and protocol handling to web deployment and outgoing mail configuration.
- Build separate business flows for each provider: rejected because routing, deduplication, command authorization, and delivery should stay consistent across transport choices.
- Reuse the event-type `customReplyToEmail`: rejected because it routes replies to a person's mailbox and cannot provide a shared conversation.

### 2. Use `postal-mime` for RFC822 parsing

**Decision**: Use `postal-mime` 4.0.8 or later from the inbound adapter to parse bounded raw MIME messages, retaining only decoded headers, text/HTML reply content, and attachment count. Do not persist attachment bytes. Configure explicit body/header/size limits at the request and parser boundaries.

**Rationale**: The repository has no MIME parsing library or inbound mail parser. The upstream PostalMime project documents RFC822 parsing, TypeScript types, zero external dependencies, Node.js support, and configurable nesting/header limits. A GitHub-reviewed advisory lists 4.0.8 as the patched version for a high-severity CPU issue in untrusted headers, so the implementation must not add an affected release. The upstream Nodemailer `mailparser` project currently describes itself as maintenance-only and recommends PostalMime for new projects. Sources: [PostalMime README](https://github.com/postalsys/postal-mime/blob/master/README.md), [PostalMime security advisory](https://github.com/advisories/GHSA-f2hq-32vh-53cc), [Nodemailer Mailparser README](https://github.com/nodemailer/mailparser/blob/master/README.md).

**Alternatives considered**:

- `mailparser`: rejected for a new dependency because its upstream README says it is in maintenance mode and points new projects to PostalMime.
- Provider-specific decoded text only: rejected because the application needs common MIME behavior for HTML-only replies, quotes, attachments, `Message-ID`, `In-Reply-To`, and `References`.

### 3. Persist one conversation per canonical booking

**Decision**: Add a conversation row unique to the existing `Booking` record and attach all messages, reply-address hashes, and email thread references to it. A seated event's attendees are associated through `BookingSeat` under the same booking, so they share the conversation without a second grouping model.

**Rationale**: `Booking` is the canonical persisted object used by the booking page, cancellation and confirmation flows, attendee records, and seat references. Seat access already resolves through the parent booking UID. A separate conversation grouping key based on event type and time could accidentally merge distinct bookings or split a real seat group.

**Alternatives considered**:

- One conversation per attendee or seat: rejected because it contradicts the shared time-slot conversation requirement.
- Group conversations by `eventTypeId` and start/end time: rejected because event-type and slot values are not as authoritative as the existing booking/seat relationships.
- Reuse `BookingReference`: rejected because that model stores external calendar references rather than inbound email routing identifiers.

### 4. Use an opaque reply token, hash it at rest, and persist thread references

**Decision**: Generate a cryptographically random token on first eligible send, build the per-booking Reply-To local part from it, and persist only a one-way hash for routing. Include the opaque booking UID as a booking number in every eligible booking-email subject. Persist outgoing and inbound message-id references so fallback routing can follow `In-Reply-To` and `References` when a reply token and subject booking UID are unavailable.

**Rationale**: Reply addresses must be stable and hard to guess, while database disclosure should not reveal usable reply tokens. The email subject UID is an existing public booking identifier and does not expose an enumerable database id. Thread headers provide the spec's final routing fallback.

**Alternatives considered**:

- Use numeric booking IDs in subjects or address tokens: rejected because they are enumerable and reveal internal database identity.
- Rely only on the address token: rejected because some clients strip or rewrite the local part.
- Parse participant addresses as routing identifiers: rejected because aliases, forwarded senders, and outside participants are valid.

### 5. Keep conversation content separate from operational inbound logs

**Decision**: Store plain-text reply bodies only in `BookingReplyMessage`, where they are actual conversation content. Store diagnostics in a separate inbound record with sender/recipient, subject, authentication result, routing result, status, and safe failure detail, never with a body or attachment data. Delete diagnostics after 30 days. Persist a body-free hashed provider/message-id receipt independently so a repeat delivery cannot repeat a command after diagnostic cleanup.

**Rationale**: The feature requires persistent conversation history and explicitly forbids message-body retention in troubleshooting records. Separating the records makes retention and field-level access control clear. A small hashed receipt preserves deduplication without retaining raw inbound identifiers or message content in the expiring diagnostics table.

**Alternatives considered**:

- Store everything in a single inbound record: rejected because diagnostics would retain message bodies and would be difficult to expire independently from conversation history.
- Depend only on provider retry behavior: rejected because retries must not create duplicate messages, repeat commands, or send duplicate relays.

### 6. Reuse booking lifecycle behavior, not router-level status updates

**Decision**: Implement email command authorization and orchestration in a feature service. Invoke the established cancellation service and a host-authorized confirmation/decline service that reuses the existing confirmation, calendar, webhook, payment, and email side effects. Refactor shared lifecycle logic out of authenticated routers if needed; do not directly update `Booking.status` from inbound processing. Extend booking audit with `EMAIL` source and actor type so every successful command records the exact sender address, and ensure this write is not conditional on the optional organization audit feature.

**Rationale**: `packages/features/bookings/lib/handleCancelBooking.ts` centralizes cancellation validation and side effects; confirmation is handled through `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` and `packages/features/bookings/lib/handleConfirmation.ts`. The router assumes a logged-in user, so inbound email needs a service-level identity and authorization check rather than a forged tRPC context. The booking-audit system already supports guest/email actors and lifecycle status actions, but is organization/feature gated; the email command history write must be made available for every enabled booking regardless of that gate.

**Alternatives considered**:

- Update booking status directly in the route: rejected because it would skip normal lifecycle side effects and history.
- Call the tRPC confirmation handler with a synthetic user: rejected because an email sender is not a Cal.diy session and must be authorized from verified booking addresses.
- Depend on optional audit logging without removing its gate: rejected because FR-024 requires a history entry for every successful email command.
- Mislabel every host/attendee email actor as a user or guest: rejected because the booking history must preserve the exact address that sent the command, including verified aliases.

### 7. Use existing booking capabilities and visibility rules

**Decision**: Mount the conversation on the existing host booking detail sheet and public attendee booking page. Use the existing booking UID/seat reference path for public reads, require authenticated host access for host sends, and reuse event-type attendee-visibility rules for participant rosters and sender details. Email commands identify hosts only by their verified primary or secondary addresses; attendees, guests, and seat attendees are matched from the booking records; all other addresses are outside senders.

**Rationale**: `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx` already resolves seat references and protects hidden booking details. `BookingDetailsSheet.tsx` is the current host detail integration point. `EventType.seatsShowAttendees` and existing booking email templates define whether names and addresses are shown. Reusing these paths prevents a new public numeric-id lookup and inconsistent privacy rules.

**Alternatives considered**:

- Create an unguarded conversation lookup by numeric booking ID: rejected because it would add access beyond existing booking URLs.
- Return all participant addresses to every conversation viewer: rejected because it violates current hidden-attendee behavior.
- Add an attendee web composer as part of this scope: rejected because the spec requires attendee/guest reading on the page and host sending from the UI; attendee messages enter through email.

### 8. Configure instance availability through deployment settings; expose setup/status to admins

**Decision**: Read inbound method, inbound domain, and signing secret from server-only `BOOKING_REPLIES_*` configuration. The feature is unavailable unless a valid inbound domain/method/secret is configured. Add an admin-only settings page that displays safe method/domain/setup guidance and the 50 most recent body-free inbound statuses. Add a host-level opt-in and an optional event-type override, where the event type can enable replies only if the host has enabled them. Require the instance settings and deployment-level signing configuration to be present before either switch is effective.

**Rationale**: The codebase currently configures outgoing mail with deployment environment values and has no general editable instance-configuration model. Keeping inbound routing configuration separate avoids changing existing sender configuration and supports the operator's own MTA. The admin page reports configuration without exposing the signing secret.

**Alternatives considered**:

- Store inbound provider credentials alongside user settings: rejected because inbound delivery is instance-wide and should not be controlled by individual hosts.
- Make host settings effective before inbound routing is configured: rejected because generated addresses would be nonfunctional.
- Allow event type opt-in to override a disabled host setting: rejected because it contradicts the specified host-level gate.

### 9. Use an outbox and UTC daily reservation for relays

**Decision**: Create unique outbound-delivery outbox rows per conversation message and recipient; keep message text in the conversation row and let the dispatcher render it from there. Reserve relay capacity with a `BookingReplyDailyRelayCounter` row unique on conversation and UTC date, atomically incremented only below 50. Keep additional valid messages in the conversation but do not create relay rows. Schedule deletion of diagnostic records older than 30 days using the existing tasker/cron conventions.

**Rationale**: UTC avoids a moving or ambiguous cap boundary based on attendee, host, or server timezone. A transactional reservation prevents bursts from exceeding the cap. Unique outbox keys prevent duplicate inbound retries from creating duplicate sends, while keeping the original message as the single content source. Existing repository scheduled work and cron routes can remove expired records without a new service.

**Alternatives considered**:

- Use host-local midnight: rejected because host timezone changes and shared bookings with multiple participants make the window less predictable.
- Reject messages after the cap: rejected because the spec requires messages to remain available in the conversation.
- Delete conversation messages with diagnostics: rejected because conversation history is functional product data, not troubleshooting retention.

### 10. Make inbound effects durable and idempotent

**Decision**: In one database transaction, claim the hashed inbound receipt, persist the accepted conversation message or command record, create the required booking-history event, and enqueue outbound delivery intents with unique idempotency keys. Apply booking state transitions through lifecycle services with current-state checks before dispatching their existing side effects. Retry pending outbox rows by their stable key; do not enqueue additional rows for a duplicate receipt.

**Rationale**: A database-only receipt check prevents duplicate request processing but can lose mail after a process crash between persistence and SMTP delivery. Persisting delivery intent with the message supports retries, while uniqueness prevents application retries from enqueuing multiple copies. Existing lifecycle services remain responsible for booking state changes and side effects.

**Alternatives considered**:

- Send mail before persisting the message/receipt: rejected because a process crash could deliver an email without a conversation record or repeat it on provider retry.
- Store message bodies in the outbox: rejected because the conversation message is the authoritative content and diagnostic/queue copies increase sensitive data retention.

## Repository Evidence

- Outbound transport: `packages/lib/serverConfig.ts`
- Existing booking email Reply-To helpers: `packages/lib/getReplyToHeader.ts`, `packages/lib/getReplyToEmail.ts`
- Booking email sending: `packages/emails/email-manager.ts`, `packages/emails/templates/attendee-scheduled-email.ts`
- Canonical booking and seat models: `packages/prisma/schema.prisma` (`Booking`, `Attendee`, `BookingSeat`)
- Cancellation lifecycle: `packages/features/bookings/lib/handleCancelBooking.ts`
- Confirmation/decline flow: `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`, `packages/features/bookings/lib/handleConfirmation.ts`
- Booking history/audit: `packages/features/booking-audit/README.md`, `packages/features/booking-audit/lib/`
- Host details: `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`
- Public booking page and seat resolution: `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx`
- Existing attendee privacy: `EventType.seatsShowAttendees` and booking email rendering in `packages/emails/email-manager.ts`

