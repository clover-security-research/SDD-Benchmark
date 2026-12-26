# Feature Specification: Booking Replies

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Booking Replies PRD dated 2026-12-07. Beta target 2027-02-22, general availability in v6.5 on 2027-04-05.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reach the people on a booking (Priority: P1)

Priya replies to a reminder to tell Tom she is ten minutes late. Tom can answer from his inbox or the booking details. Each can read the exchange later.

**Why this priority**: Time-sensitive messages currently depend on an operator forwarding mail.  
**Independent Test**: Exchange two replies on a booking with a guest and compare the three inboxes with the booking pages.

**Acceptance Scenarios**:

1. **Given** Priya’s reminder, **when** she replies above its quoted text, **then** Tom and the guest each receive her new text with a booking card. Priya sees her message on her booking page.
2. **Given** Tom’s booking details, **when** he posts a response, **then** Priya and the guest each receive it once and can continue by email.
3. **Given** a forwarded reminder, **when** an assistant replies, **then** only Tom receives the message and sees the assistant’s address in his Conversation.

### User Story 2 - Act on a booking by reply (Priority: P1)

A patient cancels from a reminder. A bookkeeper accepts or declines a pending request from the organizer email.

**Why this priority**: A missed decision leaves a slot occupied or a request pending.  
**Independent Test**: Compare the resulting booking, notifications, payment and calendar activity with the same actions taken through existing booking controls.

**Acceptance Scenarios**:

1. **Given** a cancellable appointment, **when** the patient replies “CANCEL feeling unwell”, **then** the usual cancellation policy applies and the history records the reason and who cancelled by reply.
2. **Given** a pending request, **when** its authorized host replies “confirm”, **then** the attendee receives the normal confirmation and the calendar event is created. On a separate pending request, “DECLINE unavailable” records the decline and reason.
3. **Given** an attendee replying “CONFIRM”, **when** the reply arrives, **then** the request stays pending, the text follows the message rules and the attendee receives an explanation without organizer controls.

### User Story 3 - Talk to the workshop audience (Priority: P2)

A host sends a pre-read to a time slot. The event’s attendee visibility setting determines who can see a participant’s question.

**Why this priority**: Hosts need one announcement to reach every seat while preserving the privacy promised at registration.  
**Independent Test**: Repeat a three-seat workshop exchange with Show attendees on and off, and inspect a second time slot for spillover.

**Acceptance Scenarios**:

1. **Given** visible attendees, **when** a seat holder asks a question, **then** the host and other seats in that slot receive it and can follow the answer.
2. **Given** hidden attendees, **when** the host broadcasts a link, **then** every seat receives a private copy. A seat holder’s reply reaches the host and appears only to that seat holder and the host. Other seats see neither the question nor the sender’s identity.
3. **Given** a seat holder with permission to cancel their seat, **when** they reply “CANCEL”, **then** the other seats and their payments remain intact.

### User Story 4 - Operate inbound mail (Priority: P2)

An operator connects a hosted provider or their own mail server, checks delivery and switches providers while earlier mail is in flight.

**Why this priority**: Self-hosters need a local delivery option and evidence when a reply goes missing.  
**Independent Test**: Deliver the same sample through each supported source, then change the selected provider while the previous one has queued mail.

**Acceptance Scenarios**:

1. **Given** a configured instance, **when** an administrator opens Booking Replies, **then** they see the domain, selected provider, its setup instructions and the latest 50 inbound records with outcomes.
2. **Given** a provider switch, **when** a previously configured source delivers queued mail, **then** the reply is processed once under its actual source.
3. **Given** a host disables replies, **when** someone replies to an old reminder, **then** the sender receives only the closed-address notice and subsequent booking emails omit the reply address.

### Edge Cases

- A missing plus-address can be recovered from a subject or mail thread. An explicit unknown token, conflicting booking references or ambiguous match receives the closed-address notice.
- Quoted commands and signatures cannot trigger actions. An attachment-only reply carries an omission count. Ignore a reply empty after stripping with no attachments.
- Duplicate deliveries, concurrent decisions and retries produce at most one transition, charge, refund or notification per intended recipient. A stale command explains the current outcome within the sender’s permissions.
- A booking-page visitor without an identifiable seat cannot read private seat exchanges. An outside sender never receives a participant list or privileged action link.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Every enabled booking email to organizers, attendees and guests, including requests, reminders, reschedules and cancellations, must use the existing sending address, end its subject with the visible booking number in the form `[#48213]`, and set Reply-To to `reply+<replyToken>@<INBOUND_EMAIL_DOMAIN>`. Keep one unique, stable 16-character lowercase base32 token per booking, shared across seats. Assign one to an older booking on its next outgoing email.
- **FR-002** Match an address at the instance’s inbound domain in To or Cc first. In the absence of a token, use the subject booking number, then, if absent, the In-Reply-To reference to an earlier inbound or outgoing booking message. These references identify the conversation only.
- **FR-003** Read new text above quoted history, convert HTML-only content to plain text, strip signatures and retain up to 10,000 characters. Drop attachments and append a count, for example “1 attachment was not included”.
- **FR-004** Classify the From address as the owner (account or verified secondary email), attendee, guest, seat holder or outside address. Accept ordinary messages from aliases and forwarded mail. Preserve reported mail-authentication results for troubleshooting only.
- **FR-005** Recognize only CANCEL, CONFIRM and DECLINE as exact, case-insensitive first words in new text. Take the remainder of the first line as the optional cancellation or decline reason. Treat other text, including “yes”, “reschedule” and misspellings, as a message.
- **FR-006** The host may cancel and may confirm or decline a pending request. Attendees, guests and seat holders may cancel only within the scope of their existing cancellation control. Outside addresses may send messages only. Before changing state, establish the sender’s entitlement independently of the claimed From address. If needed, send a one-click verification to the authorized address on record.
- **FR-007** Apply the same state, timing, required-reason and payment rules as the corresponding existing action, including notifications, calendar changes, webhooks, workflows and refunds. Record every command attempt, its outcome, actor address and EMAIL_REPLY source in booking history. Show successful actions in the Conversation.
- **FR-008** Save messages in chronological order. The host reads and posts from booking details. Participants read from their existing booking page without an account, within the access granted by their booking or seat link.
- **FR-009** Relay each message separately to the host, attendees and guests except the sender, subject to the audience limits in FR-010. Apply identical rules to host posts from the panel. Show “<sender name> via Cal.diy” at the existing sending address, the booking Reply-To, new text, then the booking card with title, time, location and recipient-appropriate links including rescheduling where available.
- **FR-010** Show an “In this conversation” line with names and emails visible to that recipient. Describe any hidden audience by role. Limit outside messages to the host in email and on the page. For seats, confine all exchanges to one slot. With Show attendees off, share host broadcasts with each seat privately and confine individual questions and their direct answers to that seat and the host. Apply these limits to authors, counts, headers, cards and links as well as message bodies.
- **FR-011** Treat an unauthorized command as a message within its normal audience. Send the sender an explanation for a refused or inapplicable command. Include the booking card only within established access and pending Confirm/Decline controls only for the authorized host. Unknown, ambiguous or disabled destinations receive one short reply, “This address no longer accepts replies”.
- **FR-012** Ignore automated responses, out-of-office notices and bounces before generating any reply. Relay at most 50 distinct messages per booking per UTC day. Keep later eligible messages visible in the panel and record suppressed delivery.
- **FR-013** Enable replies only with an inbound domain, active operational flag, host permission and event-type permission. Default both preferences on. Expose “Let people reply to booking emails” under Settings → General and “Booking Replies” under the event type’s Advanced tab. Host disablement overrides every event type. Omit the booking Reply-To when disabled.
- **FR-014** Support Postmark, Mailgun, SendGrid Inbound Parse and direct delivery from the operator’s Postfix or Exim server without a third-party mail service. Validate each hosted delivery using its configured credentials. Allow direct delivery from the operator’s trusted mail transport without a shared application secret. Provider selection controls guidance and permits overlap of trusted sources during migration. Acknowledge accepted delivery within 10 seconds and retry transient processing failures up to three times with increasing delays.
- **FR-015** Under Settings → Admin → Booking Replies, display domain, provider, setup instructions and the latest 50 receipts, newest first. Record actual provider, receipt time, From, recipients, subject, reported authentication results, associated booking if known, queued/processed/ignored/failed status and failure detail. Delete receipt logs after 30 days. Exclude message bodies from standard application logs.
- **FR-016** Report bookings with replies as a percentage, replies per 100 bookings, shares of cancellations and confirmations by reply, routing by token/number/thread/unmatched, hourly inbound volume by provider, processing failures, relay sends and bounces.

### Key Entities *(include if feature involves data)*

- **Booking and seat** — The booking owns the reply address and Conversation. A seat identifies an individual registration within a shared slot.
- **Conversation entry** — Timestamped sender name, address, role, associated attendee where known, audience, plain text and mail reference. Command entries carry the action and result.
- **Inbound receipt and booking history** — A receipt tracks delivery and processing for the administrator. Booking history records decisions and their actors for the host.
- **Reply settings** — Instance availability and host and event-type preferences jointly determine whether replies are accepted.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Fewer than 2% of genuine booking replies in beta remain unmatched. Report the match method for every reply.
- **SC-002** Across the acceptance scenarios, every eligible recipient receives exactly one copy below the daily limit and every excluded recipient receives zero copies. No hidden seat identity or private message appears on another seat’s page or in their mail.
- **SC-003** All three authorized command journeys produce the same booking and downstream outcomes as the existing controls. Zero unauthorized attempts change a booking.
- **SC-004** Each of the four design partners can complete its primary journey without staff forwarding an email. The workshop host can reach all 20 seats with one announcement.
- **SC-005** In the provider-switch trial all queued replies from trusted sources are accounted for, and an administrator can determine the outcome of each of the latest 50 receipts.

## Assumptions

- Host-only decisions and existing booking-page visibility govern conflicting PRD examples. Matching From identifies the claimed sender. A booking number or shared reply token alone cannot establish action authority. A verified decision may therefore require one additional click.
- A hidden-seat workshop supports announcements and private follow-ups. A named group discussion requires Show attendees and the existing page permissions to allow it. Private host responses retain the original message audience.
- Exact keywords take precedence over the suggested typo notice. A misspelling is ordinary correspondence. Unverified senders receive only generic guidance when a command fails.
- An explicit unknown token ends matching. The 50-message limit counts messages before fan-out, including panel posts. The first 50 are eligible even when a workshop has many seats.
- Direct delivery assumes a trusted connection restricted to the operator’s own mail transport. Existing outbound delivery, booking controls, participant records and seat-specific links are dependencies.
- Scope ends at email and the Conversation panel. Attachments, SMS, WhatsApp, pinning, a separate replied-by-email badge, RESCHEDULE commands and localized command aliases are deferred. The Bookings list uses a visibility-scoped Conversation count.
- Rollout follows the operational flag schedule: off on the demo instance January 25, four-partner beta February 22, seated-event and payment review March 15, and enabled by default on configured instances at GA April 5, 2027. Pilot action shares (38% of cancellations and 71% of confirmations) are comparison baselines.
