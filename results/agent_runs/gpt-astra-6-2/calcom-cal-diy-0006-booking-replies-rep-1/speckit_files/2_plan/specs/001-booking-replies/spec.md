# Feature Specification: Booking Replies

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Booking Replies PRD, 2026-12-07. Beta target 2027-02-22, GA target 2027-04-05 in v6.5.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reach the people on a booking (Priority: P1)

Priya replies to her reminder to tell Tom she is ten minutes late. Tom can answer from his inbox or the booking details.

**Why this priority**: A time-sensitive update reaches its audience without an operator forwarding mail.  
**Independent Test**: Exchange two replies on a booking with a guest and compare the three inboxes with their booking views.

**Acceptance Scenarios**:

1. **Given** a confirmation followed by a reminder, **when** Priya replies to either, **then** Tom and the guest each receive her new text once, Priya receives no copy, and the same entry appears in their Conversation.
2. **Given** Tom answers in the Conversation panel, **when** Priya replies to the relay, **then** both turns appear in order on the original booking.
3. **Given** Tom's assistant replies from an outside address to forwarded mail, **when** Tom opens the booking, **then** he sees the assistant's address and message. Only Tom receives the relay and only his view contains that entry.

### User Story 2 - Act on a booking from the inbox (Priority: P1)

A patient cancels from a reminder. A bookkeeper confirms or declines an intake request.

**Why this priority**: The reply must change the actual appointment and trigger its usual downstream effects.  
**Independent Test**: Compare each allowed command with using the corresponding booking action on an equivalent booking.

**Acceptance Scenarios**:

1. **Given** a cancellable appointment, **when** its attendee sends “cancel feeling unwell”, **then** the appointment is cancelled with that reason, usual cancellation notices are sent, and the Conversation identifies who cancelled by reply.
2. **Given** a pending request, **when** the verified host replies “CONFIRM”, **then** the attendee receives the usual confirmation and the calendar event is created. On an equivalent pending request, “DECLINE unavailable Friday” records the decline and its reason.
3. **Given** an attendee replies “CONFIRM”, **when** the reply is read, **then** the request stays pending, the text follows ordinary message delivery, and the sender receives an explanation without host controls.

### User Story 3 - Communicate within a workshop slot (Priority: P2)

A host sends a pre-read link once. Each participant can reply within the audience permitted for their seat.

**Why this priority**: A group announcement saves repeated work while respecting the workshop's attendee visibility setting.  
**Independent Test**: Book two seats in each of two slots and repeat the exchange with Show attendees on and off.

**Acceptance Scenarios**:

1. **Given** attendees are visible, **when** a seat holder asks a question, **then** the host and other seat holders in that slot receive it. The other slot sees nothing.
2. **Given** attendees are hidden, **when** the host posts a pre-read, **then** each seat receives it privately. A seat holder's question reaches the host and appears to its author, while other seats see neither the question nor the author's identity.

### User Story 4 - Operate replies on an existing mail setup (Priority: P2)

An operator connects inbound mail, inspects a missed reply and switches providers while deliveries are in flight.

**Why this priority**: Self-hosters need local delivery and a way to explain failures.  
**Independent Test**: Receive one booking reply through each supported source and inspect its outcome as an admin.

**Acceptance Scenarios**:

1. **Given** an operator changes the preferred provider, **when** an authorized delivery arrives through the previous provider, **then** the booking receives it once and the log identifies the actual source.
2. **Given** the host disables replies, **when** an attendee replies to an old reminder, **then** the sender receives the generic closure notice and the booking receives no entry.

### Edge Cases

- A token referring to an unknown booking, conflicting booking identifiers or ambiguous matches produce the generic closure notice. No booking details appear in it.
- An attachment-only reply produces an omission notice. A reply empty after stripping with no attachments is ignored.
- Repeat deliveries, including retries after partial relay, produce at most one message, action, audit outcome and delivery per intended recipient.
- A cancellation for one seat affects only that seat and its applicable charges. If the sender's seat or cancellation scope is ambiguous, the booking stays unchanged.
- A repeated confirmation or an action after the booking ends produces an explanation. A quoted command beneath a new message never changes the booking.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Every enabled organizer, attendee, guest and seat email, including requests, reminders, reschedules and cancellations, must use the same booking-specific Reply-To address of the form `reply+<token>@<inbound domain>`. Distinct bookings have distinct addresses. New bookings receive a token at creation and existing bookings receive one by their next enabled email. Subjects end in the host-visible booking number, e.g. `[#48213]`. Existing outgoing sender address and delivery configuration continue to apply.
- **FR-002** Match a token in a recipient or copied address at the configured domain first. For mail lacking a token, use the subject booking number, then the parent message reference if the number is absent. Recognize both earlier inbound messages and outgoing booking mail. An unmatched, ambiguous or disabled destination receives only “This address no longer accepts replies”.
- **FR-003** Use the new plain text above quoted history and signatures, converting HTML-only mail to text. Keep up to 10,000 characters. Discard attachments and indicate their count in the message, e.g. “1 attachment was not included”.
- **FR-004** Classify the From address as host (account or verified secondary address), attendee, guest, seat holder (matching booking record), or outside address. Provider-reported mail authentication results are troubleshooting data. A routing match or claimed From address alone confers no private viewing or action rights.
- **FR-005** Interpret only the first whitespace-delimited word, case-insensitively, as CANCEL, CONFIRM or DECLINE. For CANCEL and DECLINE, use the remainder of that first line as the reason. All other text, including “yes”, spelling errors and “reschedule”, is a message. Relays retain the recipient's usual reschedule link where available.
- **FR-006** Hosts may cancel and may confirm or decline pending requests. Attendees, guests and seat holders may cancel only within the scope available through their own cancellation link. Outside senders may only message the host. Before acting, establish that the command came from the entitled participant. If identity is uncertain, request confirmation through their recorded mailbox or existing authorized booking action. Apply existing reason requirements, deadlines and status checks.
- **FR-007** Successful actions must have the same notifications, calendar changes, webhooks, refunds, fees and workflow effects as the corresponding existing booking action. Record each command's result, sender address and EMAIL_REPLY source in booking history. Show successful actions in the Conversation within the viewer's audience.
- **FR-008** A disallowed command remains a message within its permitted audience. Explain failed commands to the sender. Include only the booking details and links the recipient can already access, including Confirm and Decline only for the verified host of a pending request. Outside addresses receive no booking card or controls.
- **FR-009** Show the chronological Conversation in the host's Bookings details and on each participant's existing booking page, without requiring attendees to create accounts. Enforce existing booking and seat access for each entry, including history. An outside sender's message is visible only to the host.
- **FR-010** Relay a participant's message separately to each other eligible person on that booking, excluding the sender and duplicate destinations. Host posts from the panel follow the same rules. Use “<sender name> via Cal.diy” with the configured sender address and booking Reply-To. Include new message text, then the recipient's booking card with title, time, location and applicable links. The “In this conversation” line names the sender and participants by name and email only as visible to that recipient.
- **FR-011** Keep one Conversation per seated time slot. With Show attendees enabled, allow slot-wide questions and answers. With it disabled, deliver host announcements to every seat individually and restrict each seat's contributions to that seat and the host. Recipient lists, cards, links, quoted content supplied by Cal.diy and historical entries must respect the same visibility rule.
- **FR-012** Ignore automated responses, out-of-office mail and bounces, including mail marked Auto-Submitted or X-Autoreply. Relay at most 50 distinct messages per booking per UTC day. Save subsequent messages for authorized Conversation viewers and indicate the relay limit in their delivery outcome.
- **FR-013** Support Postmark, Mailgun, SendGrid Inbound Parse and direct raw email from the operator's Postfix or Exim server. Check each hosted provider's configured delivery credential. Direct delivery must work with only a URL on the operator's mail server, over an operator-restricted connection. Support concurrent authorized sources during migration.
- **FR-014** Acknowledge accepted delivery within the source's timeout (under 10 seconds for Mailgun). Retry transient processing failures up to three times at increasing intervals and expose the final outcome to the administrator.
- **FR-015** Enable replies only when the operational booking-replies flag is on, an inbound domain is set, and both host and event settings allow it. Settings → General offers “Let people reply to booking emails”; each event type's Advanced tab offers “Booking Replies”. Both default on. When disabled, omit the booking Reply-To and apply the closure notice to old addresses.
- **FR-016** Settings → Admin → Booking Replies must show the selected provider, inbound domain, provider-specific setup instructions (including direct mail forwarding) and the 50 most recent inbound deliveries with status. Restrict this view to instance admins. Retain troubleshooting records for 30 days and omit message bodies from standard logs.
- **FR-017** Report bookings with a reply as a share of bookings, replies per 100 bookings, and shares of cancellations and confirmations completed by reply. Report routing by token, number, parent reference or unmatched, inbound volume per provider per hour, processing failures, relays and bounces.

### Key Entities *(include if feature involves data)*

- **Booking and seat** — A booking owns a reply address and a Conversation. A seat identifies the holder's scope within a shared slot.
- **Conversation entry** — Booking, author name and address, role, associated attendee where known, time, audience, stripped text, mail reference and any command and outcome. Entries follow the booking when it is deleted.
- **Inbound delivery record** — Source, receipt time, sender, destinations, subject, original authentication results, matched booking if any, and queued, processed, ignored or failed status with any error.
- **Booking audit entry** — The attempted command, booking, actor, email origin and outcome, distinguishable from a web action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Fewer than 2% of non-automated beta booking replies remain unmatched. Operators can account for all replies by matching method or unmatched outcome.
- **SC-002** In acceptance tests across all four inbound sources, every eligible recipient receives exactly one relay per ordinary message below the cap. No outside sender, hidden peer or other slot receives private booking information.
- **SC-003** All three permitted commands produce the same booking, calendar, notification and applicable financial outcomes as their corresponding web actions. No unauthorized or duplicate command changes booking state.
- **SC-004** At beta review, each design partner can complete its primary journey without operator forwarding: Ledgerline decides a request, Northfield cancels a paid booking, Cohort Studio shares a pre-read privately across its slot, and Hartmann & Vogel receives a reply through its own mail server.

## Assumptions

- G4 (host-only decisions) and G5 (existing visibility) govern conflicts in the PRD. The From line identifies a claimed participant. Private actions or disclosures require established entitlement. Normal messages from aliases and forwarded addresses still reach the host even when mail authentication is missing or fails.
- For hidden seats, the host can answer a private question directly or publish a separate announcement. Hiding attendees also hides their names and emails in rosters. Outside-origin messages remain host-only across both email and web.
- A missing or stripped token permits fallback. An explicitly unknown token gets the FR-002 notice. Recovery notices use the recipient's own authorized card. Exact keywords take precedence over the PRD's typo example, so misspellings cause ordinary delivery without speculative command detection.
- The daily limit counts original relayed messages, independent of recipient count. Attachment notices survive text stripping. Direct mail assumes the operator can restrict access to their own mail server without a shared application secret.
- Dependencies are the existing booking permissions, cancellation and confirmation rules, seat visibility, outgoing mail and payment handling. The rollout assumes the demo flag starts off on 2027-01-25, four-partner beta begins 2027-02-22, seated events and payments receive partner review on 2027-03-15, and GA defaults on where the domain is configured.
- For v6.5 use a Conversation count in the Bookings list. Defer pinning, a separate email badge, rescheduling by reply and translated command aliases. English keywords apply in every locale. SMS, WhatsApp, attachment delivery and AI interpretation are outside scope.
