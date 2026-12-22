# Feature Specification: Booking Replies

**Feature Branch**: Detached checkout

**Created**: 2026-12-09

**Status**: Draft

**Input**: Approved Booking Replies PRD, updated 2026-12-07.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Continue a booking conversation by email (Priority: P1)

As an attendee or host, I can reply to a booking email and see the exchange on the booking.

**Why this priority**: Time-sensitive messages reach participants without manual forwarding.

**Independent Test**: Reply to an enabled booking reminder, then respond from the relay email.

**Acceptance Scenarios**

1. **Given** an enabled booking, **when** an attendee replies with a late arrival update, **then** the host receives the update and both can read it in their existing booking views.
2. **Given** a forwarded email, **when** an outside address replies, **then** the host alone receives and can read the message and the outside sender receives no booking details.
3. **Given** an email with a stripped reply address, **when** an authorized participant replies with the booking number or a known parent email reference, **then** the reply reaches the same Conversation.

### User Story 2 - Take booking actions by reply (Priority: P1)

As a participant with booking action permission, I can act by replying with an exact command.

**Why this priority**: Timely decisions free slots and keep booking state accurate.

**Independent Test**: Cancel an eligible paid booking and confirm or decline separate pending requests by email.

**Acceptance Scenarios**

1. **Given** an eligible attendee with a cancellable booking, **when** they send an authorized `CANCEL feeling unwell` reply, **then** its reason and effects match the existing cancellation flow, including applicable payment effects.
2. **Given** a pending request, **when** the verified host sends an authorized `CONFIRM` or `DECLINE`, **then** the corresponding existing action completes and the Conversation shows the outcome.
3. **Given** a pending request, **when** an attendee or forwarded-email recipient writes `CONFIRM`, **then** the request stays pending, the text follows normal message visibility, and no host action link is disclosed.

### User Story 3 - Converse in a seated session (Priority: P1)

As a workshop host, I can send information to every seat and hear back within the event's existing sharing rules.

**Why this priority**: Hosts can reach a full session with one message while preserving seat privacy.

**Independent Test**: Repeat a host announcement and seat attendee reply with Show attendees on and off.

**Acceptance Scenarios**

1. **Given** a slot with Show attendees on, **when** the host posts a pre-read or an attendee replies, **then** eligible participants other than the sender receive individual emails and can read the exchange in the slot Conversation.
2. **Given** a slot with Show attendees off, **when** the host posts an announcement and one seat attendee replies, **then** each seat receives the announcement privately and only the host and replying seat see the reply.
3. **Given** an eligible seat cancellation reply, **when** the action succeeds, **then** only that seat is cancelled and other seats remain booked.

### User Story 4 - Enable and troubleshoot inbound mail (Priority: P2)

As an operator, I can use my existing mail setup and diagnose delivery problems. As a host, I can control replies globally or per event type.

**Why this priority**: Self-hosted instances need a provider choice and predictable controls.

**Independent Test**: Configure each supported mail source, deliver a reply, check its status, then disable the event and reply to an older email.

**Acceptance Scenarios**

1. **Given** a configured instance, **when** the operator changes providers, **then** authorized deliveries still in flight from the previous provider are processed and the admin view identifies the actual provider.
2. **Given** disabled host or event settings, **when** a new booking email is sent and a participant replies to an older email, **then** the new email carries no booking reply address and the older address returns only the generic notice where safe.
3. **Given** an enabled instance, **when** an untrusted source submits email, **then** it cannot enter a Conversation or trigger an action.

### Edge Cases

- A recognized reply address takes precedence over subject and parent email references. An explicit unknown token receives the generic notice where safe. Ambiguous or unmatched references produce no booking disclosure.
- Blank replies, automatic responses and bounces produce no message, action or outbound reply. The 51st ordinary relay in a UTC day is saved and visible to its permitted audience without an email relay.
- A duplicate delivery or processing retry produces one Conversation entry and at most one set of command effects and relay emails.
- An exact command that fails because of state, timing or permission leaves booking state intact. A misspelling or `RESCHEDULE` follows normal message handling.
- Changing participant permissions or turning the feature off between receipt and processing applies the current rules. Booking page access and seat scope also apply when viewing history.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** The system MUST give all enabled booking emails, including organizer and participant reminders, confirmations, requests, reschedules and cancellations, a stable booking-specific reply address and a subject ending with the visible booking number (such as `[#48213]`). The outgoing sender address stays the configured address. Existing bookings receive an address on their next eligible email.
- **FR-002** The system MUST match inbound mail using the booking reply address first, then the subject number if no token was supplied, then the parent email reference if the subject has no number. Fallback identifies a candidate booking only. The system MUST verify the participant's connection before surfacing a fallback reply or taking an action.
- **FR-003** The system MUST extract new text from plain or HTML replies, remove quoted history and signatures, display plain text capped at 10,000 characters, and show the number of omitted attachments. Attachment-only human replies may display that notice alone.
- **FR-004** The system MUST interpret only the first standalone word, ignoring case, as one of `CANCEL`, `CONFIRM` or `DECLINE`. The remainder of the first line supplies an optional cancellation or decline reason subject to existing rules. All other text is a message.
- **FR-005** The system MUST recognize the claimed sender using the From address matched to the host's account or verified secondary emails or the attendee records, including guests and seats. Unmatched addresses are outside senders. Provider-reported mail authentication results are available to admins for troubleshooting. The system MUST independently verify action authority at the level of the corresponding existing booking action before changing state.
- **FR-006** The eligible host, attendee, guest or seat attendee MUST be able to cancel within existing cancellation permissions, with the same booking or seat scope, notifications, calendar changes, payments, workflows and webhooks as the existing action. Only the authorized host can confirm or decline a pending request, with the same effects as the existing actions. Every recognized command attempt against a resolved booking MUST record its actual outcome, claimed sender and email-reply source in the booking audit.
- **FR-007** The system MUST save messages and command outcomes in the booking Conversation. The owning host sees them in booking details. Attendees and guests use their existing booking-page access, including seat scope where applicable, without signing in. The host can post from the panel under the same visibility and relay rules.
- **FR-008** The system MUST relay each message individually to eligible participants other than its sender. Outside messages go only to the host and are visible only to the host. Seated events share a Conversation per slot. With Show attendees off, hosts can send to all seats, and messages from a seat remain between that seat's permitted audience and the host. Command outcomes follow the same visibility rules.
- **FR-009** Each relay MUST show the sender name or address with “via Cal.diy,” continue the booking reply thread, and include the message, a recipient-appropriate booking card and an “In this conversation” roster limited to names and addresses that recipient may see. Booking links, including the usual reschedule link where applicable, MUST respect the recipient's existing action permissions.
- **FR-010** The system MUST ignore automatic replies and bounces, cap ordinary relays at 50 messages per booking per UTC day and process a single inbound delivery without duplicating actions or emails. It MUST acknowledge accepted provider deliveries within the provider deadline and retry transient processing failures up to three times with increasing delays.
- **FR-011** The system MUST give verified participants a failure notice for exact commands that cannot complete, with only the booking details and existing actions they may access. A pending booking's Confirm and Decline actions appear only for the authorized host. Unauthorized command text follows ordinary message rules. For unknown tokens or disabled bookings, send at most one “This address no longer accepts replies” notice per delivery with a verified return path and no booking details.
- **FR-012** The instance MUST default to off until an inbound domain is configured and rollout is enabled. Host and event settings default to on, with host off overriding every event. When disabled, the Conversation and new reply addresses are unavailable, and historical replies follow FR-011. Rollout targets beta on 2027-02-22 and GA in v6.5 on 2027-04-05.
- **FR-013** Operators MUST be able to receive authorized deliveries from Postmark, Mailgun, SendGrid Inbound Parse and their own Postfix or Exim mail server, including overlapping deliveries during migration. Direct delivery MUST support an operator-controlled trusted connection without requiring a shared application secret in the mail forwarding command.
- **FR-014** The admin Booking Replies page MUST show the configured inbound provider and domain, setup instructions and the 50 most recent deliveries, with actual provider, time, sender, recipients, subject, reported authentication results and queued, processed, ignored or failed status. The system MUST remove troubleshooting records after 30 days and omit message bodies from standard app logs.
- **FR-015** The system MUST make it possible to measure bookings with a reply, replies per 100 bookings, cancellations and confirmations by reply, routing method and unmatched rate, hourly inbound volume per provider, processing failures, relay sends and bounces.

### Key Entities *(include if feature involves data)*

- **Booking reply address** — Stable address linked to one booking or shared seated slot.
- **Conversation entry** — Booking, sender role and address, applicable attendee or seat, text, time, email reference, visibility and command outcome.
- **Inbound delivery** — Provider, envelope and subject, authentication results, matching outcome and processing status with 30-day troubleshooting retention.
- **Booking action audit** — Email-reply attempt with claimed sender, command and result.
- **Reply preferences** — Instance configuration, host default and event setting, evaluated together when sending and receiving.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Fewer than 2% of legitimate pilot replies are unmatched, with token, subject and parent-reference matches counted separately.
- **SC-002** At least 95% of eligible test replies appear in the Conversation and are sent to their eligible email recipients within 60 seconds under normal mail delivery conditions.
- **SC-003** In all acceptance cases, successful commands produce the same booking effects as existing actions, and unauthorized or duplicate deliveries cause zero unauthorized or duplicate booking changes.
- **SC-004** The seated-event acceptance tests disclose zero hidden attendee identities or seat-specific details across booking pages, relays, rosters and notices.
- **SC-005** At least 90% of design-partner testers can send a message and find its Conversation entry on their first attempt without operator assistance. Each of the four supported inbound setups can complete the independent operator test.

## Assumptions

- Existing booking visibility and command authority take precedence over broad relay, roster and failure-card language. Show attendees off permits private host-to-seat announcements and seat-to-host replies within a shared slot Conversation. Outside messages are host-only in both channels.
- Sender recognition and action authority are separate. A From match, forwarded reply address or fallback reference alone does not grant action authority. If authority cannot be established by email, a verified eligible sender can use the existing booking action through the failure notice. Direct mail-server delivery uses an operator-controlled trust boundary.
- An explicit unknown token does not fall back. Subject and parent references may recover routing for verified participants, while outside messages require a valid reply address. Ambiguous references stay unmatched.
- Exact keywords take precedence over the typo notice in the PRD. Unauthorized commands become ordinary messages, and a failure notice is sent only to a verified participant using their own permitted links. The delivery cap counts one ordinary message regardless of recipient count.
- GA supports English keywords only. Pinning, a Bookings list badge, translated aliases, rescheduling commands, attachment delivery, AI interpretation and SMS or WhatsApp replies are outside this release. The existing outbound mail setup is retained.
- Existing booking pages, cancellation and request decisions, participant visibility and payment policies are dependencies. The 60-second turnaround and 90% first-attempt outcomes are proposed acceptance targets. Pilot adoption rates are baselines.
