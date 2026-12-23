# Feature Specification: Booking Replies

**Feature Branch**: `not created (spec-only)`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "Booking Replies — just hit Reply (approved PRD provided in the request)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Continue a booking conversation by email (Priority: P1)

An attendee, guest, host, or other person who receives a booking email can reply with ordinary text. The reply appears in the booking's Conversation and is relayed to the appropriate people, so participants can coordinate without forwarding messages themselves. A host can also send a message from the Conversation in Cal.diy.

**Why this priority**: This is the core value of the feature: people who already reply to booking emails can reach the people involved in the booking.

**Independent Test**: Send an ordinary reply to a booking email and verify that it appears in the booking's Conversation and reaches the intended recipients; reply from the host's Conversation and verify the same behavior.

**Acceptance Scenarios**:

1. **Given** replies are enabled for a booking, **When** an attendee replies with ordinary text to any booking email, **Then** the message appears in the host's booking details and on the attendee's booking page, and the other people on the booking receive it by email.
2. **Given** a recipient is an outside address rather than a booking participant, **When** that person replies with ordinary text, **Then** the message is recorded as from that address and relayed to the host only.
3. **Given** a host sends a message from the booking's Conversation, **When** the message is submitted, **Then** it is recorded and relayed using the same recipient and visibility rules as an email reply.
4. **Given** a seated event with multiple seats in one time slot, **When** a participant replies, **Then** the message belongs to that time slot's shared Conversation and reaches the other people in that slot.

---

### User Story 2 - Complete booking actions by replying (Priority: P1)

A person can cancel a booking by starting a reply with CANCEL. A host can confirm or decline a booking request by starting a reply with CONFIRM or DECLINE. These actions have the same booking effects and follow-up communications as the corresponding booking controls.

**Why this priority**: Attendees can promptly communicate cancellations and hosts can process booking requests without opening a separate page.

**Independent Test**: Reply to a pending booking with each supported command from an authorized address and verify the booking state, audit history, and normal follow-up communications.

**Acceptance Scenarios**:

1. **Given** a booking can be cancelled, **When** an attendee, guest, seat attendee, or host replies with CANCEL followed by an optional reason, **Then** the booking is cancelled and the reason is retained.
2. **Given** a booking is awaiting host confirmation, **When** the host replies with CONFIRM, **Then** the booking is confirmed and the attendee receives the normal confirmation.
3. **Given** a booking is awaiting host confirmation, **When** the host replies with DECLINE followed by an optional reason, **Then** the booking is declined and the normal decline outcome is applied.
4. **Given** a sender is not authorized to perform a recognized command, **When** they send it, **Then** the reply is handled as a message and does not change the booking.
5. **Given** a command cannot be completed because the booking is in an incompatible state, **When** the command is processed, **Then** the sender receives a clear explanation and, while the booking is awaiting confirmation, working Confirm and Decline controls.

---

### User Story 3 - Find a reply on the correct booking (Priority: P1)

A reply to a booking email reaches the booking it concerns even when the email client removes the unique part of the reply address or the sender replies from an alternate address. If the booking cannot be identified safely, the system does not attach the message to a different booking.

**Why this priority**: Replies must reliably reach the intended people across common mail clients and forwarding behavior.

**Independent Test**: Reply with a valid address token, with a booking number in the subject, and with a recognized reply-thread reference; verify correct matching. Submit an unmatchable or conflicting reply and verify it is not assigned to an unrelated booking.

**Acceptance Scenarios**:

1. **Given** a reply contains a valid booking reply address, **When** it is received, **Then** it is associated with that booking.
2. **Given** the address token is missing but the subject contains a booking number, **When** it is received, **Then** it is associated with the booking identified by that number.
3. **Given** neither a usable token nor a booking number is available, **When** the reply references a known booking email, **Then** it is associated with the booking identified by that reference.
4. **Given** a reply cannot be matched unambiguously, **When** it is received, **Then** it is not added to any booking's Conversation and the sender receives the standard unavailable-address notice where a reply can be sent.

---

### User Story 4 - Control and understand booking replies (Priority: P2)

A host can turn replies off globally or for an event type. An instance operator can configure a supported inbound mail setup and review recent delivery outcomes so the feature works with hosted providers or the operator's own mail server.

**Why this priority**: Hosts and operators need control over availability and a clear way to configure and troubleshoot inbound replies.

**Independent Test**: Turn replies off at each level and confirm new messages cannot be used; review the operator setup and recent inbound status information for a configured instance.

**Acceptance Scenarios**:

1. **Given** the instance has an inbound domain configured, **When** a host reviews reply settings, **Then** the host can enable or disable replies globally and for individual event types.
2. **Given** an event type inherits the host's setting, **When** the host changes the global setting, **Then** the event type follows that setting unless explicitly configured otherwise.
3. **Given** an instance operator opens the Booking Replies administration page, **When** an inbound setup is configured, **Then** the page identifies the configured provider, shows the inbound domain and setup instructions, and lists the 50 most recent inbound email statuses.
4. **Given** replies are disabled or the instance has no inbound domain, **When** a new booking email is sent, **Then** it does not advertise a working reply address; a reply to a previously issued address receives a short notice that the address no longer accepts replies.

### Edge Cases

- A mail client strips the plus-address token; matching falls back to the booking number and then to the referenced booking email.
- A reply contains conflicting booking identifiers or no unambiguous match; it must not be assigned to the wrong booking.
- A sender uses an address not present on the host or attendee records; the reply is treated as from an outside address and reaches the host only.
- A sender uses a recognized command while the booking has ended, is already confirmed, or is otherwise in a state where that action cannot be completed; the sender receives an explanatory response.
- A sender uses a spelling that is not an exact supported command keyword; the text is treated as a message.
- An automatic response, out-of-office reply, or bounce is received; it is ignored. Relaying is limited to 50 messages per booking per day to prevent response loops.
- A reply includes one or more attachments; attachment content is omitted and the recipient is told how many attachments were not included.
- A reply body exceeds the supported 10,000-character limit; the saved and relayed message is limited to that size.
- A booking is a seated event and attendee visibility is disabled; the Conversation must not expose attendee identities or email addresses beyond what the event's existing visibility setting permits.
- A command arrives from a sender who is not allowed to use it; the booking remains unchanged and the reply is handled as a message.
- The host or event type has replies disabled after an address was issued; later replies receive the unavailable-address notice and do not create a message or perform a command.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: When booking replies are enabled and the instance has an inbound domain, every booking-related email to the host, attendee, guest, or seat attendee MUST include a reply address for that booking. The sender address MUST remain the instance's configured outgoing address.
- **FR-002**: All booking emails for the same booking MUST use the same reply address, and their subjects MUST include the booking number so a reply remains matchable when a mail client removes the address token.
- **FR-003**: An incoming reply MUST be matched by its valid booking reply address first, by the booking number in its subject second, and by a known referenced booking email third. Conflicting or ambiguous identifiers MUST NOT cause the reply to be attached to a booking.
- **FR-004**: The system MUST identify a sender as the host, attendee, guest, seat attendee, or outside address by comparing the sender's address with the host's recognized account addresses and the participant addresses recorded for the booking. Authentication results MUST NOT by themselves cause a genuine reply to be discarded.
- **FR-005**: The system MUST extract the new reply text without quoted history and convert HTML-only replies to readable text. It MUST omit attachments, tell recipients how many were omitted, and limit the retained message body to 10,000 characters.
- **FR-006**: A reply whose first word is exactly CANCEL, CONFIRM, or DECLINE, without regard to letter case, MUST be treated as a command. CANCEL MAY include a reason on its first line. DECLINE MAY include a reason. CONFIRM has no reason. All other text MUST be treated as a message.
- **FR-007**: A host MUST be able to cancel, confirm, or decline by reply when the booking state permits the action. An attendee, guest, or seat attendee MUST be able to cancel, but MUST NOT be able to confirm or decline. An outside address MUST NOT be able to change booking state. A recognized command from a sender who is not allowed to use it MUST be handled as a message.
- **FR-008**: Authorized commands MUST produce the same booking state changes and normal follow-up communications as the corresponding booking controls. Each command and its outcome MUST be recorded with the replying address as the actor.
- **FR-009**: When a valid command cannot be completed, the sender MUST receive a clear explanation and a booking summary. If the booking is still awaiting confirmation, the response MUST include usable Confirm and Decline actions.
- **FR-010**: Every accepted message MUST be saved in the booking's Conversation and shown in the host's booking details and on the booking page available to its participants.
- **FR-011**: A saved message MUST be relayed individually to every person on the booking except its sender. Messages from outside addresses MUST be relayed only to the host. On seated events, the Conversation and recipient group MUST be shared by the seats in the same time slot.
- **FR-012**: A relayed message MUST identify that it came through Cal.diy, include the message text and booking summary, provide a reply path back to the same Conversation, and explain who can see the conversation. Participant names and addresses MUST only be shown where existing booking visibility settings allow them to be shown.
- **FR-013**: A host MUST be able to send a message from the booking's Conversation, and it MUST follow the same delivery, visibility, and seated-event rules as a message received by email.
- **FR-014**: Automatic replies, out-of-office messages, and bounces MUST be ignored. No booking may cause more than 50 relayed messages in one day.
- **FR-015**: Replies to an unknown address or a booking with replies disabled MUST receive a short notice that the address no longer accepts replies. Such replies MUST NOT create a Conversation message or change a booking.
- **FR-016**: A host MUST be able to enable or disable booking replies globally and for each event type. Both settings MUST be enabled by default, with the event type following the host setting. Replies MUST remain unavailable for an instance until its operator configures an inbound domain.
- **FR-017**: The feature MUST support inbound email through Postmark, Mailgun, SendGrid, and an operator's own mail server. The existing outgoing email setup MUST continue to be used.
- **FR-018**: An instance operator MUST be able to view the configured inbound provider, inbound domain, provider-specific setup instructions, and the 50 most recent inbound email statuses. Inbound troubleshooting records MUST be retained for 30 days and MUST NOT include message bodies.
- **FR-019**: When participant visibility is restricted for an event type, the Conversation and relayed messages MUST preserve that restriction and MUST NOT disclose participant information that was hidden before Booking Replies was enabled.

### Key Entities *(include if feature involves data)*

- **Booking**: A scheduled meeting or event with a host, one or more attendees, its current status, a booking number, and a shared reply address. For a seated event, one booking represents the seats in one time slot.
- **Conversation message**: A plain-text message associated with one booking, including the sender's address and recognized role, its time, and any command outcome.
- **Booking participant**: The host, attendee, guest, or seat attendee associated with a booking, with the visibility rules that govern which participant information others may see.
- **Inbound email record**: A troubleshooting record for a received email, including its provider, sender and destination addresses, subject, processing status, and any error summary, retained for a limited period.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Fewer than 2% of legitimate replies to enabled booking addresses remain unmatched over a rolling 30-day period.
- **SC-002**: At least 95% of accepted ordinary replies appear in the Conversation and reach their intended recipients within two minutes of receipt.
- **SC-003**: 100% of authorized, valid reply commands produce the same booking outcome and follow-up communications as the corresponding booking controls.
- **SC-004**: In usability review, at least 90% of participants can identify who will receive a reply before sending it.
- **SC-005**: No unauthorized reply command changes a booking, and no participant identity hidden by existing event visibility settings is exposed through a Conversation or relayed email.
- **SC-006**: Hosts can enable or disable replies globally or by event type, and operators can identify the inbound provider and inspect recent delivery statuses without forwarding an email manually.

## Assumptions

- Existing booking-page access rules remain the basis for who can view a Conversation; a participant does not gain broader booking access merely by replying.
- The PRD's requirement not to change booking visibility takes precedence over showing every participant's name and email in all cases. The conversation recipient explanation is still provided, but identities and addresses are shown only when the existing event visibility setting allows them.
- Only the exact supported keywords are commands. A misspelling or a word such as “reschedule” is an ordinary message, consistent with the PRD's exact-keyword rule; no approximate command matching is performed.
- When an email contains multiple or conflicting booking references, the system does not guess. It uses the stated matching order only when the selected reference identifies one booking unambiguously.
- The two-minute delivery target in SC-002 is an initial service expectation because the PRD defines no end-user delivery target.
- Host and event-type reply settings default to enabled, but the feature remains inactive until the instance operator configures the inbound domain.
- Existing booking cancellation, confirmation, decline, payment, calendar, and notification behavior is reused, including any applicable fees or refunds.
