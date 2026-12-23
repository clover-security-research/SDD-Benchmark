# Feature Specification: Booking Replies

**Feature Branch**: `[001-booking-replies]`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "Create a feature specification from the approved PRD: Booking Replies — just hit Reply."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Continue a booking by email (Priority: P1)

A host, attendee, guest, or seat attendee replies to any email for a booking. Their ordinary reply appears in that booking's Conversation and is sent to the other people entitled to receive it. People can continue the conversation by replying to those messages. For a seated event, people in the same time slot share one conversation.

**Why this priority**: This is the core promise of the feature: people can communicate through the email they already use, without someone forwarding messages by hand.

**Independent Test**: Send an ordinary reply from a participant and verify it appears in the booking Conversation and reaches each other intended participant. Reply to the relayed email and verify the thread continues in the same Conversation.

**Acceptance Scenarios**:

1. **Given** a booking with replies enabled, **When** a participant replies to any booking email, **Then** the reply is associated with that booking and displayed in its Conversation.
2. **Given** a participant's message, **When** it is relayed, **Then** every other person on the booking receives it, the sender does not receive a duplicate, and the message includes the booking details and the people who will see the conversation.
3. **Given** a reply from an address that is not a host, attendee, guest, or seat attendee, **When** it is received, **Then** it is identified as an outside sender and relayed to the host only.
4. **Given** a seated booking with multiple seats in one time slot, **When** a person in that slot sends a message, **Then** the message appears in that slot's shared Conversation and is relayed to the other people included in that conversation.
5. **Given** a reply address whose token is missing, **When** the subject contains the booking number or the reply references a known message, **Then** the reply is matched to the corresponding booking.
6. **Given** a participant opens the booking page from their email or the host opens the booking details, **When** they view the Conversation, **Then** they can read the messages available to them for that booking.

---

### User Story 2 - Complete booking actions by reply (Priority: P1)

People can cancel a booking by beginning a reply with `CANCEL`; a host can confirm or decline a booking request by beginning a reply with `CONFIRM` or `DECLINE`. The usual booking action and notifications follow, and the action is recorded with the reply sender as its actor.

**Why this priority**: These common actions are time-sensitive. Making replies work for them prevents missed cancellations and booking requests that remain undecided.

**Independent Test**: Reply with each supported command from an authorized sender, then verify the booking state, usual participant notifications, and action history. Try a command from a sender without permission and verify it cannot perform the action.

**Acceptance Scenarios**:

1. **Given** a cancellable booking, **When** its host, attendee, guest, or seat attendee replies with `CANCEL` followed by an optional reason, **Then** the booking is cancelled, the reason is recorded, and the usual cancellation notifications are sent.
2. **Given** a cancellable booking, **When** an outside sender replies with `CANCEL`, **Then** the booking remains unchanged and the reply is handled as a message relayed to the host only.
3. **Given** a booking awaiting confirmation, **When** its host replies with `CONFIRM`, **Then** the booking is confirmed and the attendee receives the usual confirmation.
4. **Given** a booking awaiting confirmation, **When** its host replies with `DECLINE` followed by an optional reason, **Then** the request is declined and the usual booking notifications follow.
5. **Given** a command in any letter case, **When** its first word exactly matches a supported command, **Then** it is handled as that command.
6. **Given** a booking that cannot complete a recognized command, **When** an authorized sender issues that command, **Then** the sender receives a clear explanation and the original booking details; while a request still awaits confirmation, the response also offers the available confirm and decline actions.
7. **Given** a command from a sender who is not permitted to use it, **When** the reply is received, **Then** it is retained and handled as an ordinary message and does not change the booking state.

---

### User Story 3 - Configure and manage Booking Replies (Priority: P2)

An instance operator can connect an inbound email setup and review its status. A host can control whether replies are enabled for their account and individual event types.

**Why this priority**: Replies must be safely available across hosted and self-managed mail setups, and operators and hosts need clear control over availability.

**Independent Test**: Configure each supported inbound setup in turn and verify the operator can see its domain, setup guidance, and recent processing statuses. Toggle host and event-type settings and verify the reply address appears or is omitted accordingly.

**Acceptance Scenarios**:

1. **Given** the instance has an inbound email domain configured, **When** a host or event type has Booking Replies enabled, **Then** booking emails include the booking's reply address and its subject includes the booking number.
2. **Given** replies are enabled for a booking, **When** confirmation, reminder, reschedule, cancellation, and other booking emails are sent, **Then** they use the same reply address for that booking.
3. **Given** the instance has no inbound email domain, **When** booking emails are sent, **Then** Booking Replies remain unavailable.
4. **Given** the host disables replies globally or for an event type, **When** relevant booking emails are sent, **Then** those emails do not offer a reply address; a later reply to an older address receives a brief notice that it no longer accepts replies.
5. **Given** a configured instance, **When** an operator opens the Booking Replies administration view, **Then** it shows the inbound setup, domain, setup instructions, and the 50 most recent inbound email statuses.
6. **Given** a booking reply email is routed through a supported setup, **When** the instance receives it, **Then** it can be accepted through Postmark, Mailgun, SendGrid, or an operator-managed mail server.

---

### Edge Cases

- A reply with no token is matched using the booking number in its subject, then a recognized message reference. If none identifies a booking, the sender receives a short notice that the address no longer accepts replies.
- Automatic replies, out-of-office messages, and bounces are ignored. No more than 50 messages are relayed for a booking in one day, preventing mail loops.
- HTML-only replies are made readable as text. Quoted history and signatures are removed where recognizable. Attachments are not included; the message indicates how many were omitted.
- A command is recognized only when the first word is an exact supported keyword, without regard to letter case. Misspelled keywords and `RESCHEDULE` are ordinary messages.
- Recognized commands that cannot apply because a booking has ended or is already in another state produce an explanatory response. A booking request can only be confirmed or declined by its host.
- Messages are limited to 10,000 characters. Replies received after the host or event type disables the feature receive the unavailable notice.
- Conversation delivery excludes the sender. Outside senders' messages go only to the host.
- Existing attendee visibility controls continue to govern the display of attendee lists and booking details. Conversation recipients can see the sender identity and message content needed to take part in the shared conversation; no additional attendee profile or contact details are exposed.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: When Booking Replies is available and enabled for a booking, every booking email MUST provide one reply address for that booking, regardless of the email type. The sender address MUST remain the instance's configured outgoing address.
- **FR-002**: Booking emails MUST include the booking number in their subject so a reply can still be associated when an email client removes the reply-address token.
- **FR-003**: The service MUST associate an inbound reply using its booking-specific reply address; if that is unavailable, it MUST use the booking number in the subject, followed by a recognized reply reference.
- **FR-004**: The service MUST identify a sender as the host, attendee, guest, seat attendee, or outside sender by comparing the sender address with the relevant booking participants and the host's verified account addresses.
- **FR-005**: The service MUST extract readable reply text, remove quoted history and signatures where recognizable, convert HTML-only content to text, and omit attachments while stating their omitted count.
- **FR-006**: The service MUST treat a reply as a command only when its first word exactly matches `CANCEL`, `CONFIRM`, or `DECLINE`, ignoring letter case. All other replies MUST be treated as messages.
- **FR-007**: The host, attendee, guest, and seat attendee MUST be able to cancel a booking by reply. An outside sender MUST NOT be able to cancel a booking. Only the host MUST be able to confirm or decline a pending booking request.
- **FR-008**: A cancellation reason or decline reason MUST be taken from the remainder of the first reply line when provided.
- **FR-009**: A command from a sender without permission MUST NOT perform the action and MUST be treated as an ordinary message.
- **FR-010**: A recognized command that cannot be completed MUST produce a useful explanation to the authorized sender. Where a request remains pending, the response MUST include the available confirm and decline actions.
- **FR-011**: Completed reply commands MUST trigger the same booking notifications, calendar changes, payment effects, and other booking outcomes as the corresponding existing booking action. The action history MUST identify the sender and that it came from an email reply.
- **FR-012**: Ordinary messages MUST be saved in the booking Conversation and relayed by email to all other people on the booking. Messages from an outside sender MUST be relayed to the host only.
- **FR-013**: The Conversation MUST be available in the host's booking details and on the booking page opened by people from their booking emails, subject to the booking's existing access and visibility rules.
- **FR-014**: A relayed message MUST identify the sender as sending through Cal.diy, include the message and booking details, provide a way to continue the same conversation by reply, and explain who will receive replies.
- **FR-015**: People who send messages from the host's Conversation view MUST follow the same recipient, visibility, and delivery rules as messages received by email.
- **FR-016**: All seat attendees for one time slot MUST share that booking's Conversation.
- **FR-017**: The service MUST ignore automatic replies, out-of-office messages, and bounces, and MUST limit relayed messages to 50 per booking per day.
- **FR-018**: Replies to unknown or disabled addresses MUST receive one short notice that the address no longer accepts replies.
- **FR-019**: Hosts MUST be able to enable or disable Booking Replies for their account and separately for each event type. Both settings MUST default to enabled, with the event-type setting subordinate to the host setting.
- **FR-020**: Booking Replies MUST remain unavailable on an instance until an inbound email domain is configured.
- **FR-021**: Instance operators MUST be able to review the configured inbound provider, domain, provider setup guidance, and the 50 most recent inbound email statuses.
- **FR-022**: Booking Replies MUST support inbound email through Postmark, Mailgun, SendGrid, and operator-managed mail servers, and MUST retain provider authentication results for troubleshooting without rejecting a reply based on sender authentication alone.
- **FR-023**: Inbound email troubleshooting records MUST be retained for 30 days and MUST NOT include message bodies.
- **FR-024**: Booking Replies MUST NOT introduce access to booking or attendee details beyond the visibility and access rules already applicable to the booking, except for sender identity and message content shared with conversation recipients as described in the Edge Cases.

### Key Entities *(include if feature involves data)*

- **Booking reply address**: A unique address associated with one booking and reused across its booking emails.
- **Conversation message**: A plain-text message attached to a booking, including its sender identity, participant category, time, and any command and outcome.
- **Booking Conversation**: The ordered set of messages for one booking; for a seated event, it is shared by all seats in that time slot.
- **Inbound email record**: A time-limited troubleshooting record containing delivery source, sender and recipient addresses, subject, authentication results, processing status, and any associated booking.
- **Reply settings**: Instance availability, host-level preference, and event-type preference determining whether a booking accepts replies.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 98% of non-automatic replies that include a booking address, booking number, or recognized reply reference are associated with the intended booking.
- **SC-002**: At least 95% of accepted ordinary replies appear in the Conversation and reach their intended recipients within one minute.
- **SC-003**: 100% of valid commands from authorized senders produce the corresponding booking outcome and usual participant notifications.
- **SC-004**: 100% of confirm and decline commands from non-host senders leave a pending booking unchanged.
- **SC-005**: In a usability review, at least 90% of participants can reply to a booking email and find the resulting Conversation without assistance.
- **SC-006**: The number of support requests caused by booking email replies reaching an unread mailbox decreases by at least 50% within three months of general availability.

## Assumptions

- The feature is available only when an instance operator configures an inbound email domain; the host and event-type settings then default to enabled.
- The booking number is suitable for identifying a booking when a reply address token is stripped, and the service will use a recognized email reply reference as the final fallback.
- The sender is recognized using the From address as a person reading an inbox would, even when mail authentication results are absent or fail; those results are retained for troubleshooting.
- Only exact command keywords perform actions. A misspelled keyword or a rescheduling request remains a message because no unambiguous reply-based rescheduling flow is specified.
- Senders without permission to use a command have their reply preserved as a message, consistent with the explicit sender-permission table. In particular, an outside sender cannot cancel a booking. Explanatory command-failure responses apply to authorized senders when the booking's state prevents an action.
- Conversation participants receive the message content and sender identity required for the shared conversation. Existing settings continue to control access to other attendee and booking details; no broader participant directory is exposed.
- Replies to disabled or unrecognized addresses receive a single short unavailable notice. Automatic responses are suppressed, and delivery is bounded to avoid loops.
- Message bodies are capped at 10,000 characters; attachments are omitted and their count is disclosed. Inbound troubleshooting records are retained for 30 days.
- Booking Replies does not change how outgoing booking email is sent and does not support SMS, WhatsApp, AI interpretation, attachments, or rescheduling commands.
