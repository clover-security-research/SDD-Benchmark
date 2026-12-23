# Feature Specification: Booking Replies

**Feature Branch**: `_templates`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "PRD: Booking Replies — just hit Reply. Make replies to booking emails arrive in a shared booking conversation, support cancellation and host confirmation/decline by email, and work with hosted inbound email services or an operator's own mail server."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reply to a booking email (Priority: P1)

An attendee, guest, host, or person receiving a forwarded booking email can reply with an ordinary message. The message appears in the booking's Conversation and is emailed to the other appropriate people on that booking, so people no longer need to forward replies by hand.

**Why this priority**: Making ordinary replies reach people solves the main problem and provides the core value even before email commands are used.

**Independent Test**: Send a non-command reply to an enabled booking email and verify that it appears in the booking's Conversation and reaches each intended recipient by email.

**Acceptance Scenarios**:

1. **Given** an enabled booking email, **When** an attendee replies with ordinary text, **Then** the message appears in the Conversation and is relayed to the host, other attendees, and guests, excluding the sender.
2. **Given** a reply from an address not listed on the booking, **When** it contains ordinary text, **Then** it is marked as from that outside address and relayed to the host only.
3. **Given** a recipient replies to a relayed message, **When** that reply is received, **Then** it appears in the same booking Conversation.
4. **Given** a message containing quoted email history or HTML-only content, **When** it is added to the Conversation, **Then** the readable new reply is shown as plain text without the quoted history.
5. **Given** an email with attachments, **When** its reply is relayed, **Then** the attachments are omitted and the message indicates how many attachments were not included.
6. **Given** a sender who is also a recipient, **When** their message is relayed, **Then** they do not receive a copy of their own message.
7. **Given** an inbound reply whose address identifier is missing, **When** its subject contains the booking number, **Then** it is added to that booking's Conversation; if the subject has no number, a known reply reference is used.
8. **Given** an inbound email is delivered more than once, **When** the duplicate is processed, **Then** it does not create a duplicate message or repeat a booking action.
9. **Given** a message body exceeds 10,000 characters, **When** it is received, **Then** the sender is told it is too long and the message is not partially delivered.
10. **Given** a booking has already reached its daily relay limit, **When** another ordinary reply arrives, **Then** it remains available in the Conversation but is not emailed during that period.

---

### User Story 2 - Manage a booking by replying (Priority: P1)

A host or attendee can cancel by replying with `CANCEL` and an optional reason. A host can confirm or decline a booking request by replying with `CONFIRM` or `DECLINE`. The booking's usual cancellation or confirmation outcome follows.

**Why this priority**: Cancellation and request confirmation are time-sensitive actions that currently get missed when people reply instead of using email buttons.

**Independent Test**: Reply to a pending request as its host with `CONFIRM`, and verify confirmation and the usual attendee notification; separately verify cancellation by an authorized host or attendee.

**Acceptance Scenarios**:

1. **Given** an active booking, **When** its host, attendee, guest, or seat attendee replies with `CANCEL` followed by an optional reason, **Then** the booking is cancelled and the reason is recorded.
2. **Given** a booking waiting for confirmation, **When** its host replies with `CONFIRM`, **Then** it is confirmed and the attendee receives the usual confirmation.
3. **Given** a booking waiting for confirmation, **When** its host replies with `DECLINE` followed by an optional reason, **Then** it is declined and the usual booking outcome is applied.
4. **Given** a sender who is not permitted to perform the requested command, **When** they reply with that command, **Then** no booking action is taken and the text is handled as an ordinary message according to the sender's message delivery rules.
5. **Given** a recognized command that cannot be completed because the booking is no longer in a suitable state, **When** it is received, **Then** the sender receives a clear explanation and the relevant booking information; pending requests include working confirmation and decline actions.
6. **Given** a reply beginning with a word that is not an exact supported command, **When** it is received, **Then** it is handled as an ordinary message.
7. **Given** a command completes successfully, **When** the host reviews the booking history, **Then** the action and the sender's address are recorded.

---

### User Story 3 - Keep a shared booking conversation (Priority: P1)

The host can read and send messages in the booking's Conversation from the booking details in their bookings list. Attendees and guests can read the Conversation from the booking page they open from their email. For a seated event, all seat attendees for one time slot share that slot's Conversation.

**Why this priority**: A visible, persistent conversation lets people understand the booking context and supports workshops where one host needs to communicate with a whole session.

**Independent Test**: Send a message from the host's booking view and verify that it appears to the host and booking participants, then verify the same shared conversation for two seats in one session.

**Acceptance Scenarios**:

1. **Given** a booking with replies enabled, **When** the host opens its booking details, **Then** the host can view the Conversation and send a message to the booking participants.
2. **Given** a participant with access to the booking page, **When** they open it, **Then** they can view the booking's Conversation without needing a Cal.diy account.
3. **Given** a seated event with multiple seats in one time slot, **When** any seat participant sends or views a message, **Then** it is part of the same Conversation for that time slot.
4. **Given** a booking where attendee visibility is restricted, **When** a participant views the Conversation, **Then** the participant list does not reveal names or email addresses hidden by the existing attendee-visibility setting.
5. **Given** any relayed message, **When** a recipient reads its email, **Then** it identifies the sender, includes booking context and a list of people who can see the conversation subject to existing visibility settings, and replying continues that booking's Conversation.

---

### User Story 4 - Set up and manage Booking Replies (Priority: P2)

An instance operator can configure inbound email using a supported hosted service or the operator's own mail server, review setup guidance and recent delivery statuses, and enable or disable replies at the instance, host, or event-type level.

**Why this priority**: Operators need a choice that fits their existing mail setup and enough operational information to keep replies working, including in self-hosted environments.

**Independent Test**: Configure one supported inbound method, verify that a test booking email can receive a reply, then inspect the recent inbound status list and change the host or event-type setting.

**Acceptance Scenarios**:

1. **Given** the instance has configured an inbound email domain, **When** a host or event type has Booking Replies enabled, **Then** booking emails provide a reply address that routes back to that booking.
2. **Given** the instance has not configured an inbound email domain, **When** booking emails are sent, **Then** Booking Replies remain unavailable and those emails do not offer a reply address.
3. **Given** an operator uses a hosted inbound provider or their own mail server, **When** they follow the instance setup guidance, **Then** replies can be accepted without requiring a change to the instance's existing outgoing email setup.
4. **Given** a host disables replies globally or for one event type, **When** future emails for the affected bookings are sent, **Then** they do not offer a reply address; replies to older addresses receive a short notice that the address no longer accepts replies.
5. **Given** an instance administrator, **When** they open the Booking Replies administration page, **Then** they can see the configured inbound method, inbound domain, setup guidance, and the 50 most recent inbound email statuses.
6. **Given** an inbound email is an automatic response, out-of-office notice, or bounce, **When** it is received, **Then** it is ignored and does not create a message or trigger an email loop.
7. **Given** an inbound email has been processed, **When** its troubleshooting record is inspected, **Then** it contains status and routing information but not the message body, and is removed after 30 days.

## Edge Cases

- A reply address may lose its unique reply identifier in transit. The booking is matched using the booking number in the subject, or the email's reply-to reference when the number is absent.
- A reply with no usable identifier, or one referring to a booking that no longer accepts replies, receives one short notice that the address no longer accepts replies.
- A repeated delivery of the same inbound email must not repeat a command or create duplicate Conversation messages.
- An inbound email may come from an attendee's alias, a verified secondary host address, a forwarded address, or an outside address; the sender is recognized using the From address and the permissions for its recognized role.
- A booking may already be cancelled, confirmed, declined, or ended when a command arrives. An unavailable action must not change the booking and the sender must receive an explanation.
- A booking may have many replies in one day. No more than 50 messages per booking per day are relayed by email; additional messages remain available in the Conversation without creating further outbound messages during that period.
- A message may exceed the supported 10,000-character limit. The sender receives a clear explanation and the oversized text is not partially delivered.
- An event type or host may turn replies off after an email was sent. Its old reply address no longer accepts messages and returns the standard unavailable notice.
- In seated events, participants share the slot's Conversation, while attendee names and email addresses remain subject to the event's existing attendee-visibility setting.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Booking emails for enabled bookings MUST include a reply address associated with that booking while preserving the instance's existing sender address.
- **FR-002**: All booking emails for one booking MUST use the same reply address so that replies to confirmations, reminders, cancellations, and other booking notices reach one Conversation.
- **FR-003**: Booking email subjects MUST include the booking number so replies can still be matched when a mail client removes the unique reply identifier.
- **FR-004**: The service MUST associate an incoming reply with a booking using, in order, its reply address identifier, the booking number in the subject, and its reply reference to a known booking email or Conversation message.
- **FR-005**: The service MUST extract the new reply text from quoted email history, convert HTML-only replies into readable plain text, and limit saved message bodies to 10,000 characters.
- **FR-006**: The service MUST recognize only an exact supported command as the first word of the extracted reply text, without regard to letter case: `CANCEL`, `CONFIRM`, or `DECLINE`.
- **FR-007**: `CANCEL` MUST cancel an eligible booking for a host, attendee, guest, or seat attendee, and record the remaining text on the first line as the optional cancellation reason.
- **FR-008**: `CONFIRM` and `DECLINE` MUST be accepted only from the booking's host and only while the booking is awaiting confirmation; `DECLINE` MAY include an optional reason.
- **FR-009**: A recognized command from a sender who lacks permission MUST NOT perform the command and MUST be handled as an ordinary message under that sender's delivery rules.
- **FR-010**: A supported command that is permitted but cannot be completed because the booking is in an incompatible state MUST return a clear explanation to the sender. For a request still awaiting confirmation, the notice MUST provide working confirm and decline actions.
- **FR-011**: Any text that does not begin with an exact supported command MUST be saved as a Conversation message.
- **FR-012**: The Conversation MUST be available to the host in booking details and to booking participants through the booking page they already access from booking emails.
- **FR-013**: Ordinary messages MUST be relayed to all other people on the booking, excluding the sender. Messages from outside addresses MUST be relayed to the host only.
- **FR-014**: Relayed messages MUST identify the sender, include the message and booking context, identify who can see the Conversation subject to existing attendee-visibility rules, and allow recipients to reply into the same Conversation.
- **FR-015**: A host message sent from the Conversation MUST follow the same delivery and visibility rules as a message received by email.
- **FR-016**: Seat attendees for the same time slot MUST share one Conversation. A participant list shown within it MUST respect the existing Show attendees setting.
- **FR-017**: Attachments MUST NOT be relayed or stored as Conversation content; the message MUST indicate the number of attachments omitted.
- **FR-018**: The service MUST ignore automatic replies, out-of-office messages, and bounces, and MUST limit relayed messages to 50 per booking per day.
- **FR-019**: Unknown reply addresses and replies to bookings whose replies have been disabled MUST receive one brief notice that the address no longer accepts replies.
- **FR-020**: Hosts MUST be able to enable or disable Booking Replies globally and per event type. Event-type availability MUST follow the host-level setting.
- **FR-021**: Booking Replies MUST remain unavailable on an instance until its operator configures an inbound email domain. When enabled, the instance MUST support a hosted inbound email service or the operator's own mail server.
- **FR-022**: Instance administrators MUST be able to view inbound setup guidance and the configured method and domain, plus the 50 most recent inbound email statuses.
- **FR-023**: Troubleshooting records MUST retain sender and recipient addresses, subject, authentication results when available, processing status, booking association when known, and failure details, but MUST NOT retain message bodies. These records MUST be removed after 30 days.
- **FR-024**: Every successful email command MUST be recorded in the booking history with the sender's address as the actor.
- **FR-025**: Replies MUST NOT grant access to booking details, participants, or messages to anyone who could not already access the relevant booking page. The Conversation and any participant information shown in it MUST honor existing booking and attendee visibility rules.

### Key Entities *(include if feature involves data)*

- **Booking reply address**: A stable address associated with one booking and shared by all its booking emails.
- **Conversation message**: A plain-text message associated with a booking, with sender identity, time, and, where relevant, the outcome of a requested command.
- **Conversation participant**: A host, attendee, guest, seat attendee, or outside sender whose address and role determine message delivery and permitted actions.
- **Inbound email record**: A short-lived operational record of a received email's routing and processing status, without the message body.
- **Booking Replies setting**: An instance availability condition and the host and event-type choices that determine whether new booking emails accept replies.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 98% of valid replies that include a booking reply address, booking number, or recognized reply reference are associated with the intended booking.
- **SC-002**: At least 95% of valid ordinary replies appear in the booking Conversation and reach their intended email recipients within two minutes of receipt during normal service operation.
- **SC-003**: At least 95% of eligible `CANCEL`, `CONFIRM`, and `DECLINE` replies produce the same booking outcome as the corresponding booking action in the email, without host or operator re-entry.
- **SC-004**: In usability checks, at least 9 out of 10 hosts can locate the Conversation for a booking and send a message without assistance.
- **SC-005**: At least 9 out of 10 operators can follow the on-page guidance to configure a supported hosted inbound service or their own mail server and verify a test reply without changing the existing outgoing email configuration.
- **SC-006**: No inbound email processing flow exposes message content or attendee details to a person who lacks access to that booking under existing visibility rules.

## Assumptions

- The reply address identifier is a random, non-guessable value unique to a booking; existing bookings receive one when an eligible booking email is sent.
- Sender identity is determined from the email's From address. Host aliases are recognized only when verified; attendee, guest, and seat-attendee identities use the addresses on their booking records. Other senders are outside addresses.
- A sender who is not permitted to use a command has their text treated as an ordinary message, as stated in the sender-permission table; no command-specific failure response is sent for that case.
- Only exact command words are commands. A misspelling or a word such as “reschedule” is ordinary message text; rescheduling continues to use existing booking links.
- Participant emails list only names and addresses visible to the recipient under existing booking visibility settings, resolving the PRD's roster-list request consistently with its no-new-visibility goal.
- After the daily relay limit, further messages remain viewable in the Conversation but are not emailed during that period. This avoids automatic reply loops while preserving the conversation record.
- Provider-specific setup, authentication, and troubleshooting instructions are operator-facing requirements; the existing outgoing email provider and sender configuration remain unchanged.
- Initial command keywords are English `CANCEL`, `CONFIRM`, and `DECLINE`; localized aliases and rescheduling commands are outside this feature.
- Rollout dates and feature-flag timing are release planning concerns and do not change the feature behavior specified here.
