# Feature Specification: Booking Replies

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Booking Replies PRD of 2026-12-07. Beta target 2027-02-22, general availability in v6.5 on 2027-04-05.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reach the people on a booking (Priority: P1)

An attendee running late replies to a reminder. The host can read the update in their inbox or booking details and answer from either place.

**Why this priority**: A time-sensitive message reaches the host without an operator forwarding mail.

**Independent Test**: Exchange “Running ten minutes late” and “See you then” on a booking with one guest. Compare inboxes with both booking views.

**Acceptance Scenarios**:

1. **Given** a shared booking, **when** the attendee replies, **then** the host and guest each receive one individual email, the sender receives none, and the Conversation shows the update once.
2. **Given** that update, **when** the host answers from booking details, **then** the attendee and guest see the answer and can continue by email.
3. **Given** a forwarded invitation, **when** an assistant replies from an outside address, **then** only the host receives and can view that message, identified by the assistant’s address.

### User Story 2 - Act on a booking by reply (Priority: P1)

A patient cancels from a reminder. A bookkeeper accepts or declines an intake request from the organizer email.

**Why this priority**: A reply people reasonably expect to change the booking must produce the same outcome as the corresponding booking action.

**Independent Test**: Exercise each command on a separate booking and compare the result, notifications, calendar and payment effects with the corresponding button.

**Acceptance Scenarios**:

1. **Given** a cancellable appointment, **when** the patient replies “cancel feeling unwell”, **then** the cancellation records the patient and reason, sends the usual notices and appears in the Conversation.
2. **Given** a pending request, **when** its host authorizes “CONFIRM”, **then** the attendee receives confirmation and the calendar event is created. With “DECLINE unavailable”, the request is declined with that reason.
3. **Given** a pending request, **when** a guest replies “CONFIRM”, **then** the request stays pending, the text follows ordinary message delivery and the guest receives an explanation without organizer controls.
4. **Given** a paid seat, **when** its holder cancels by reply, **then** only that seat changes and its existing cancellation and payment terms apply once.

### User Story 3 - Talk to a workshop session (Priority: P2)

A workshop host shares a pre-read link and answers questions with the audience allowed by the event’s Show attendees setting.

**Why this priority**: A host can reach an entire class while honoring how the class was advertised.

**Independent Test**: Repeat an exchange in two 20-seat sessions with opposite visibility settings. Inspect a seat holder’s inbox and booking page in each.

**Acceptance Scenarios**:

1. **Given** a session with visible attendees, **when** a seat holder asks a question, **then** the host and other seat holders in that slot receive it and can see the shared answer.
2. **Given** a session with hidden attendees, **when** the host posts a pre-read, **then** every seat holder receives it individually. When one asks a question, only the host receives it. Other seat holders see neither the question nor its author in mail, roster or history.
3. **Given** another slot for the same workshop, **when** either session exchanges messages, **then** the other session receives none.

### User Story 4 - Receive replies on the instance’s own terms (Priority: P2)

The operator chooses hosted inbound mail or their own server, can diagnose a missing reply and can switch providers during delivery.

**Why this priority**: Self-hosters need predictable delivery, including deployments where client mail must stay on premises.

**Independent Test**: Deliver the same example separately through each supported option. Switch providers with mail in flight and inspect delivery and troubleshooting history.

**Acceptance Scenarios**:

1. **Given** configured inbound mail, **when** the operator selects a new provider, **then** authorized deliveries still in flight through the previous provider complete and the log identifies their actual source.
2. **Given** an event with replies disabled, **when** someone replies to an old email, **then** the sender receives the closed-address notice and the booking stays unchanged.
3. **Given** an installation without an inbound domain, **when** a booking sends a reminder, **then** it retains its existing outbound behavior.

### Edge Cases

- A supplied unknown token, conflicting booking references or an unresolved thread produce a single generic notice without disclosing whether a booking number exists.
- Quoted CANCEL in a signature or original email has no effect. An attachment-only reply can carry the omission notice. Empty mail after stripping with no attachments is ignored.
- A repeated delivery or two competing decisions produce at most one transition and one set of downstream effects. An already ended booking or an already decided request returns an explanation.
- An ambiguous sender with multiple seats must choose through their existing seat-specific booking flow before any seat is cancelled.
- When the daily relay allowance is exhausted, an eligible message remains visible to its permitted audience in the Conversation. The sender is informed that email distribution was limited.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Every enabled organizer, attendee and guest booking email, including requests, confirmations, reminders, reschedules and cancellations, must retain the configured From address, use one stable reply+token address at the inbound domain per booking, and end its subject with the existing booking number, e.g. [#48213]. An existing booking acquires its address with its next enabled email.
- **FR-002** Match replies addressed or copied to the inbound domain by booking token first. For mail missing a token, use the subject booking number, then the referenced original message if the number is absent. Recognize references to both prior replies and outgoing booking mail. A routing match alone grants no booking access.
- **FR-003** Use the visible From address to classify the owner (account or verified secondary address), attendee, guest, seat holder or outside correspondent. Missing or failed mail authentication results alone must not discard correspondence. Retain reported authentication results for operator diagnosis.
- **FR-004** Extract new plain text above quoted history, removing signatures and converting HTML-only replies to text. Retain up to 10,000 characters. Drop attachments and include an accurate count, e.g. “1 attachment was not included”.
- **FR-005** Only an exact, case-insensitive first word CANCEL, CONFIRM or DECLINE requests an action. The rest of the first line supplies the optional cancellation or decline reason. Treat “yes”, misspellings, “reschedule” and all other free text as messages.
- **FR-006** Apply existing button permissions, booking state, required reasons, deadlines and seat scope. Host, attendee, guest and seat holder may cancel within their existing authority. Only the owner may confirm or decline a pending request. Outside correspondents may only message the host. Before changing state, establish authority independently of a claimed From address or shared booking reference. If additional verification is needed, let the authorized person finish through their existing booking action.
- **FR-007** Successful actions must have the usual calendar, notification, webhook, workflow, availability and payment outcomes, including applicable refunds or fees. Record every recognized command, actor address, outcome and email-reply origin (EMAIL_REPLY) in booking audit history. Show the action and outcome in the Conversation subject to its audience rules.
- **FR-008** Treat unauthorized commands as messages within the sender’s permitted audience. Explain unsuccessful commands privately. Include the booking card and pending Confirm and Decline actions only to the extent already authorized for that recipient. Outside senders receive a generic explanation without private details or action links.
- **FR-009** Show chronological Conversation history in the host’s booking details and on each participant’s existing booking page without requiring a new account. Enforce the viewer’s existing booking and seat access for each message, sender identity and action. Hosts can compose messages in booking details with the same delivery rules as email.
- **FR-010** Deliver one separate relay to each permitted participant except the sender. Ordinarily this includes the host, attendees and guests. Outside messages are private to the host. Each slot has one Conversation with audience-filtered history. For hidden seats, host broadcasts reach each seat privately, seat replies reach the host privately, and responses to private questions retain that audience.
- **FR-011** Relay mail shows the sender name “via Cal.diy” at the configured From address and uses the booking reply address. Follow the text with the booking title, time, location and recipient’s permitted links, including rescheduling where available. “In this conversation” lists visible participants’ names and addresses and describes any hidden audience by role without identifying individuals.
- **FR-012** Ignore automated replies, out-of-office notices and bounces, including messages marked Auto-Submitted as automated or marked X-Autoreply. Limit relays to 50 distinct messages per booking per UTC day. Retries and multiple recipients do not consume extra message allowances.
- **FR-013** Return “This address no longer accepts replies” once for an unknown, unresolved or disabled address. Automated messages receive no response.
- **FR-014** Provide “Let people reply to booking emails” in Settings → General and “Booking Replies” in the event type’s Advanced tab, both initially on. Delivery requires the instance rollout flag, configured inbound domain and both settings. Disabling either setting removes the booking Reply-To from subsequent mail and closes older addresses.
- **FR-015** Support Postmark, Mailgun, SendGrid Inbound Parse and direct delivery from Postfix or Exim without a third-party mail service. Accept deliveries from each configured, trusted source during migration regardless of the selected provider label. Direct delivery must support an operator-controlled private handoff without a shared application password. Acknowledge accepted mail within the provider deadline (under ten seconds for Mailgun), then allow three retries with increasing delays for transient processing failures.
- **FR-016** In Settings → Admin → Booking Replies, show the selected provider, inbound domain, provider-specific setup instructions and latest 50 inbound items, newest first. Show actual provider, receipt time, addressing, subject, reported authentication results, matched booking when known, and queued, processed, ignored or failed outcome with diagnostic reason as applicable. Restrict access to instance administrators, remove troubleshooting entries after 30 days and omit message bodies from standard application logs.
- **FR-017** Report adoption (share of bookings with replies, replies per 100 bookings, share of cancellations and confirmations by reply), routing outcomes (token, number, original message or unmatched), and delivery health (hourly inbound volume by provider, processing failures, relay sends and bounces).

### Key Entities

- **Booking and seat** — The booking owns its number, reply address and Conversation. The seat identifies one participant’s place and bounds their actions within a shared slot.
- **Conversation entry** — A dated message or action linked to a booking, its sender and role, participant or seat if applicable, permitted audience, cleaned text, original mail reference and command outcome where relevant. Entries follow the booking’s lifetime.
- **Inbound troubleshooting entry** — A short-lived record of receipt and disposition for the operator. The booking audit separately attributes decisions to their sender.
- **Reply settings** — Instance availability, host preference and event-type preference jointly determine whether a booking accepts replies.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Fewer than 2% of genuine replies to enabled bookings remain unmatched during beta. Report the share resolved by each matching method.
- **SC-002** In acceptance exchanges across all four delivery options, every intended recipient receives exactly one relay per allowed message below the cap. No outside correspondent or hidden seat holder receives another participant’s restricted details.
- **SC-003** In the command scenarios, every authorized action matches the corresponding button’s booking, calendar and financial outcome. Unauthorized and duplicate attempts cause zero additional state changes or charges.
- **SC-004** At beta review, a host and an attendee can each complete a two-way exchange unaided, and partner operators can identify the disposition of a test reply using the admin page alone. Record completion for each exercise.
- **SC-005** Report adoption and command shares for beta alongside the pilot’s 38% cancellation and 71% confirmation shares. These figures are comparison baselines.

## Assumptions

- The host-only decision and existing-visibility goals govern conflicting examples. From identifies a correspondent for routing. Sensitive actions need existing evidence of the actor’s authority or verification through a trusted channel. Provider acceptance alone identifies the mail source, not the individual author.
- “Show attendees” governs shared workshop participation. Cohort Studio can broadcast with attendees hidden. Its group-question example requires visible attendees. An outside message stays host-only on every surface. Private answers require a way to distinguish a response from a new host broadcast.
- The same privacy boundary applies to error notices and rosters. A booking number supports routing only. An explicit unrecognized token never falls back to a booking number. Conflicting references fail closed.
- Exact keywords take precedence over the typo example. A typo is ordinary correspondence. An authorized but inapplicable exact command gets a private explanation. Body text beyond the limit is truncated after parsing. Daily limits count messages, and the day begins at midnight UTC.
- Direct delivery assumes the operator can restrict the receiving connection to its own mail server. Existing booking access, notification, cancellation, payment and calendar behavior are dependencies. Outbound mail transport and sender configuration stay as configured.
- Release scope covers email and host web composition. Pinning, a separate Bookings-list badge, localized command aliases, attachment delivery, automated interpretation, rescheduling by command, SMS and WhatsApp are deferred. Use a Conversation count for the list.
- Rollout follows the operational booking-replies flag: demo off January 25, four design partners enabled February 22, seated and payment review March 15, and GA April 5, 2027, enabled by default on instances with an inbound domain.
