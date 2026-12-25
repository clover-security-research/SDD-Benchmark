# Feature Specification: Booking Replies

**Feature Branch**: `001-booking-replies` (name only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Booking Replies: make replies to booking emails work. Each booking gets its own reply address. Ordinary replies become messages in a per-booking Conversation relayed to the other people on the booking. Replies starting with CANCEL, CONFIRM or DECLINE perform the same action as the buttons in the email. Works with hosted inbound providers (Postmark, Mailgun, SendGrid) and with an operator's own mail server." Source: product requirements document "Booking Replies — just hit Reply" (approved for build; beta 2027-02-22, GA in v6.5 on 2027-04-05).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A reply to a booking email reaches everyone on the booking (Priority: P1)

Today, replies to booking emails go to a no-reply mailbox and nobody reads them. When an attendee replies to a booking email, the reply becomes a message in that booking's Conversation and is relayed by email to the other people on the booking. The host sees the message on the booking in their Bookings list, and attendees see it on the booking page they already open from their emails. Nobody needs an account or an app.

**Why this priority**: This is the core value. Without it, no reply reaches a person, and every other story depends on it.

**Independent Test**: Book an event, reply to the confirmation email with a plain sentence, and verify that the host and every other person on the booking receive a relayed email and that the message appears in the Conversation on the host's Bookings list and on the booking page.

**Acceptance Scenarios**:

1. **Given** an attendee who booked a host's event, **When** the attendee replies to the confirmation email with "Running 10 minutes late, sorry!", **Then** the host receives an email whose sender name reads "<attendee name> via Cal.diy", containing the message text and the booking details, and the message appears in the booking's Conversation.
2. **Given** a relayed message from the attendee, **When** the host replies to the relayed email, **Then** the reply is saved to the same booking's Conversation and relayed to the attendee and any guests, and not back to the host.
3. **Given** a reply whose text is only quoted history from the original email, **When** the reply is processed, **Then** nothing is relayed and the inbound record is marked "ignored".
4. **Given** a reply that includes an attachment, **When** it is processed, **Then** the attachment is dropped and the relayed message states "1 attachment was not included".
5. **Given** an HTML-only reply, **When** it is processed, **Then** the reply is converted to plain text before it is saved and relayed.

---

### User Story 2 - Cancel, confirm or decline by replying (Priority: P1)

A person can reply to a booking email with a command word instead of clicking a button. A reply starting with CANCEL cancels the booking, CONFIRM confirms a booking that is waiting for confirmation, and DECLINE declines one. The result is the same as clicking the matching button in the email. Only the host can confirm or decline a booking.

**Why this priority**: Pilot data shows people already use replies for these actions (38% of cancellations and 71% of confirmations in the pilot), and a booking waiting for confirmation stays unconfirmed when the host answers by email and nobody clicks the button.

**Independent Test**: Create a booking that requires confirmation, reply "CONFIRM" to the request email as the host, and verify the booking is confirmed, the attendee gets the normal confirmation email, and the calendar event is created. Repeat with an attendee's reply "CANCEL feeling unwell" on a confirmed booking and verify the cancellation and its reason.

**Acceptance Scenarios**:

1. **Given** a booking waiting for confirmation, **When** the host replies "CONFIRM", **Then** the booking is confirmed, the attendee receives the normal confirmation email, and the calendar event is created.
2. **Given** a booking waiting for confirmation, **When** the host replies "DECLINE too busy that day", **Then** the booking is declined with the reason "too busy that day", as with the Decline button.
3. **Given** a booking waiting for confirmation, **When** an attendee, guest or seat attendee replies "CONFIRM" or "DECLINE", **Then** the booking does not change and the reply is handled as a message.
4. **Given** a confirmed booking, **When** an attendee replies "CANCEL feeling unwell", **Then** the booking is cancelled with the reason "feeling unwell", everyone receives the usual cancellation emails, and the Conversation shows that the booking was cancelled by reply from the sender's address.
5. **Given** a reply "Please cancel, I'm sick", **When** it is processed, **Then** it is a message, not a cancellation, because the first word is not the command.
6. **Given** a reply starting with "CANCELLED I am sick", **When** it is processed, **Then** it is a message, because the first word is not exactly a command keyword.
7. **Given** a command keyword typed in lower case, **When** it is processed, **Then** it is recognised exactly as it would be in upper case.

---

### User Story 3 - A seated event has one conversation per time slot (Priority: P2)

On a seated event, everyone who took a seat in the same time slot shares one Conversation, like a group thread for that session. A host can send a pre-read to every seat attendee in the slot, and a question from one attendee reaches the host and the other attendees, so the host answers once. Whether seat attendees can see each other's identities follows the event type's existing "Show attendees" setting.

**Why this priority**: This is the main use case of one design partner (a 20-seat workshop host). It is valuable but builds on the core relay in User Story 1.

**Independent Test**: Set up a seated event with several seat attendees in one slot, send a message from the host's email reply, and verify every seat attendee receives it. Then have one attendee reply and verify the host and the other attendees receive that reply, subject to the Show attendees rule.

**Acceptance Scenarios**:

1. **Given** a seated slot with 20 seat attendees and "Show attendees" on, **When** the host replies "Pre-read attached as a link: ...", **Then** all 20 seat attendees receive the message, and the Conversation for that slot contains it.
2. **Given** the same slot, **When** one seat attendee replies with a question, **Then** the host and the other seat attendees receive it, and the email lists who is in the conversation.
3. **Given** a seated event with "Show attendees" off, **When** a seat attendee replies, **Then** the reply is relayed to the host only, and no other seat attendee sees it or learns that person's name or address.
4. **Given** a seated event with "Show attendees" off, **When** the host replies, **Then** every seat attendee in the slot receives the message, and the "In this conversation" list shows only the host and the recipient.

---

### User Story 4 - Forwarded and third-party replies are heard (Priority: P2)

Replies do not always come from the address the email was sent to. An assistant, a colleague the email was forwarded to, or a shared inbox may reply. A reply from an address that is not on the booking is treated as an outside address: it is relayed to the host only and cannot run commands. The host sees who it came from.

**Why this priority**: 31% of pilot replies came from an address that was not the one written to. Without this, those replies are lost or wrongly handled.

**Independent Test**: Forward a booking email to an address that is not on the booking, have that address reply "Tom is out Friday, can we move this?", and verify the host receives it marked with that address and that the other participants receive nothing.

**Acceptance Scenarios**:

1. **Given** a forwarded booking email, **When** an address not on the booking replies, **Then** the message is saved in the Conversation marked "from <that address>" and relayed to the host only.
2. **Given** a reply from an outside address beginning with "CANCEL", **When** it is processed, **Then** the booking is not cancelled and the reply is handled as a message to the host.
3. **Given** a reply whose address was stripped of its reply token by the sender's mail client, **When** the booking number is in the subject, **Then** the reply is matched to the booking by that booking number.
4. **Given** a reply with no usable token and no booking number in the subject, **When** the reply refers to a Cal.diy booking email in its thread, **Then** the reply is matched to that booking.

---

### User Story 5 - Operators connect the mail setup they already use (Priority: P2)

An instance operator sets up Booking Replies with whichever inbound mail path they already have: Postmark, Mailgun, SendGrid, or their own mail server. The admin page shows which provider is configured, the reply domain, setup instructions for that provider, and the last 50 inbound emails with their status. Changing the configured provider does not lose replies already in flight: every supported inbound path stays live.

**Why this priority**: Operators need this to make the feature work at all, and it is the basis of the "no provider lock-in" goal. It can be delivered after the core relay works for at least one provider.

**Independent Test**: Configure the reply domain and one provider, send a reply, and verify it appears in the admin page's inbound list with status "processed". Then switch the configured provider and verify replies sent through the previous provider are still processed.

**Acceptance Scenarios**:

1. **Given** an instance with no reply domain configured, **When** any booking email is sent, **Then** it carries no reply address and replies are not accepted; the admin page says the feature is off.
2. **Given** an operator who has set the reply domain and chosen a provider, **When** they open the admin page, **Then** they see the provider, the domain, setup steps for that provider, and the last 50 inbound emails with status.
3. **Given** replies arriving through Postmark, Mailgun, SendGrid or the operator's own mail server, **When** each arrives with valid authentication for its path, **Then** each is processed the same way.
4. **Given** a request to an inbound path with missing or wrong authentication, **When** it arrives, **Then** it is rejected and nothing is saved or relayed.

---

### User Story 6 - Hosts control whether booking emails accept replies (Priority: P3)

A host can turn Booking Replies off for all of their event types in general settings, or per event type in the event type's advanced settings. When it is off, new booking emails carry no reply address, and replies to older booking emails get a short notice that the address no longer accepts replies.

**Why this priority**: Important for control and trust, but the defaults are "on", so the core flows work without it.

**Independent Test**: Turn Booking Replies off for one event type, create a booking for it, and verify its emails carry no reply address. Reply to an earlier email for that booking and verify the sender gets the notice and nothing is relayed.

**Acceptance Scenarios**:

1. **Given** a host who has turned off "Let people reply to booking emails", **When** a booking is made for any of their event types, **Then** its emails carry no reply address.
2. **Given** an event type with "Booking Replies" on and the host setting on, **When** the host turns the host setting off, **Then** that event type follows the host setting and also stops accepting replies.
3. **Given** a reply to a booking whose host has turned Booking Replies off, **When** it is processed, **Then** the sender gets one short reply: "This address no longer accepts replies", and nothing is saved or relayed.

---

### Edge Cases

- **Reply to a token that does not exist**: the sender gets the "This address no longer accepts replies" notice; nothing is saved.
- **Command that cannot be carried out** (typo in the keyword, booking already ended, CONFIRM on a booking already confirmed, command from a sender not allowed to use it): the sender is told what went wrong, with the booking card from the original request. When the sender is the host and the booking still waits for confirmation, the notice includes Confirm and Decline actions so that one click finishes it.
- **Duplicate delivery**: inbound providers retry. The same reply delivered twice must not relay two messages or run a command twice.
- **Auto-replies and bounces** (out-of-office, auto-submitted, bounce notices): ignored, so two auto-responders cannot loop.
- **Message flood**: more than 50 relayed messages to one booking in a day stop being relayed; the excess is saved and visible in the Conversation, and the host is told.
- **Long reply**: messages longer than 10,000 characters are truncated to that length and the relayed email says so.
- **Reply sent after the booking ended**: CANCEL is refused with an explanation; a message is still saved and relayed.
- **Reply that quotes a command**: only the first word of the new text is checked. Commands inside quoted history are ignored.
- **Reply with a booking number for a different booking than the token**: the reply token wins, and the mismatch is recorded in the inbound log.
- **Booking deleted**: its Conversation and reply messages are removed with it.
- **Reply to a booking created before this feature**: the booking receives a reply address the next time a booking email is sent for it.

## Requirements *(mandatory)*

### Functional Requirements

**Reply addresses**

- **FR-001**: Every booking email Cal.diy sends to the host or to attendees (new booking, request, confirmation, reminder, reschedule, cancellation) MUST carry a reply address that belongs to that booking. The sender of the email remains the instance's configured sending address.
- **FR-002**: Each booking MUST have exactly one reply address. All booking emails for the same booking MUST carry the same address, so replies to any of them reach the same Conversation.
- **FR-003**: Booking email subjects MUST end with the booking number in the form `[#48213]`, the same number the host sees in the Bookings list.
- **FR-004**: When a reply's reply address is missing or altered, the system MUST match it to a booking, in this order: by the booking number in the subject; then by the reply's thread reference to a booking email Cal.diy sent. A reply that matches neither is recorded as unmatched and is not relayed.

**Reading a reply**

- **FR-005**: The system MUST use only the new text of a reply, excluding quoted history and standard signatures. A reply with only HTML content MUST be converted to plain text.
- **FR-006**: A reply whose first word, compared case-insensitively, is CANCEL, CONFIRM or DECLINE MUST be treated as a command. For CANCEL and DECLINE, the rest of the first line is the reason.
- **FR-007**: Every other reply MUST be treated as a message.
- **FR-008**: The sender MUST be recognised by the From address only, as one of: the host (the host's account email or one of their verified secondary emails); an attendee, guest or seat attendee (the email address on that person's record on the booking); or an outside address (anyone else). Authentication results MUST be kept for troubleshooting but MUST NOT by themselves reject a reply.

**Who can do what**

- **FR-009**: Commands MUST be permitted by sender as follows:

  | Sender | Message | CANCEL | CONFIRM / DECLINE |
  |---|---|---|---|
  | Host | Yes | Yes | Yes |
  | Attendee, guest, seat attendee | Yes | Yes | No |
  | Outside address | Yes (host only) | No | No |

- **FR-010**: A command from a sender not permitted to use it MUST be handled as a message.
- **FR-011**: Only the host may confirm or decline a booking that requires confirmation. No attendee, guest or outside address may do so.

**The Conversation**

- **FR-012**: Every message MUST be saved on the booking and shown in a Conversation panel: in the booking's details in the host's Bookings list, and on the booking page that attendees open from their emails.
- **FR-013**: Each message MUST be relayed by email to everyone on the booking except the sender. Messages from an outside address MUST be relayed to the host only.
- **FR-014**: A relayed email MUST show the sender's name followed by "via Cal.diy" as the sender name, the reply address of the booking as its reply destination, the message text, the booking details (title, time, location, links), and an "In this conversation" line naming the people who will see a reply.
- **FR-015**: The "In this conversation" line MUST list only people the recipient could already see on the booking page. It MUST NOT reveal anyone the recipient could not already see.
- **FR-016**: On a seated event, one Conversation MUST be shared by all seats in the same time slot. Whether seat attendees see each other's messages and identities MUST follow the event type's "Show attendees" setting (see Assumptions).
- **FR-017**: Messages the host sends from the Conversation panel in the web app MUST follow the same rules as FR-013 to FR-016.
- **FR-018**: Attachments MUST be dropped. The relayed message MUST state how many attachments were not included.
- **FR-019**: Message text longer than 10,000 characters MUST be truncated to that length, and the relayed email MUST say so.

**Command outcomes**

- **FR-020**: CANCEL MUST cancel the booking the email is about, with the same effects as the Cancel action in that email, including the same cancellation rules and emails. The reason MUST be the rest of the first line of the reply. The cancellation MUST record the sender's address as the person who cancelled.
- **FR-021**: CONFIRM and DECLINE MUST have the same effects as the Confirm and Decline actions in the request email, including confirmation emails, calendar updates, and webhooks.
- **FR-022**: Every command MUST be recorded in the booking's history with the source "email reply" and the sender's address, and its result MUST be stored with the message.
- **FR-023**: When a command cannot be carried out, the sender MUST receive a reply saying what went wrong, along with the booking details. When the sender is the host and the booking still waits for confirmation, the reply MUST include Confirm and Decline actions.
- **FR-024**: A reply to a reply address that is unknown, or to a booking whose host has turned Booking Replies off, MUST receive one short notice: "This address no longer accepts replies". Nothing is saved or relayed.

**Loop protection and duplicates**

- **FR-025**: Auto-replies, out-of-office replies and bounce notices MUST be ignored.
- **FR-026**: No more than 50 messages per booking per day MUST be relayed. Messages above that limit MUST still be saved and visible in the Conversation, and the host MUST be told that relaying was paused.
- **FR-027**: A reply delivered more than once MUST NOT relay a second message or run a command a second time.
- **FR-028**: A reply that contains no new text MUST NOT be relayed.

**Settings**

- **FR-029**: Hosts MUST have a general setting "Let people reply to booking emails", on by default.
- **FR-030**: Each event type MUST have a "Booking Replies" setting, on by default, that follows the host setting. When it is off, booking emails for that event type MUST carry no reply address.
- **FR-031**: The feature MUST be off across the instance until the operator configures the reply domain.

**Operator administration and inbound mail**

- **FR-032**: The admin page MUST show the configured inbound provider, the reply domain, setup instructions for that provider, and the last 50 inbound emails with their status.
- **FR-033**: The system MUST accept inbound replies through Postmark, Mailgun, SendGrid, and the operator's own mail server. Each path MUST verify its requests with its own authentication, and all paths MUST stay live regardless of which provider is configured.
- **FR-034**: Each inbound email MUST be logged with its provider, sender, recipients, subject, status (queued, processed, ignored or failed) and authentication results. Log entries MUST be kept for 30 days.
- **FR-035**: Message bodies MUST NOT appear in standard application logs.
- **FR-036**: Inbound requests MUST be acknowledged promptly, with processing done in the background and retried up to three times with increasing delays on failure.

**Privacy and permissions**

- **FR-037**: Booking Replies MUST NOT show anyone any information about a booking that they could not already see on the booking page. Attendees and guests need no account to read the Conversation.
- **FR-038**: Outgoing email sending (sender address, SMTP and the existing email provider) MUST NOT change.

### Key Entities

- **Booking Reply Address**: a reply address unique to one booking, used in every booking email for that booking. Characteristics: short and unguessable; created when the booking's first email is sent; shared by all seats of a seated time slot.
- **Conversation Message**: one reply saved on a booking. Characteristics: sender kind (host, attendee, guest, seat attendee, outside address); sender address and display name; the message text; the command, if any, and its result; link to the attendee record when the sender is one; creation time.
- **Inbound Email Record**: a log entry for one inbound email. Characteristics: provider; received time; sender and recipients; subject; authentication results; status; the booking matched, if any; an error note, if any. Kept for 30 days.
- **Booking Replies Setting**: a host-level on/off setting and a per-event-type on/off setting that follows it.
- **Inbound Provider Configuration**: instance-level settings: reply domain, provider label, and the shared secrets for the authenticated inbound paths.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 95% of genuine replies to booking emails are saved to the right booking's Conversation and relayed to the other participants within 5 minutes of arriving.
- **SC-002**: No more than 2% of genuine replies are left unmatched to a booking.
- **SC-003**: For every valid CONFIRM, DECLINE or CANCEL reply from a permitted sender, the booking ends in the same state as if the matching button in the email had been clicked, in 100% of acceptance tests.
- **SC-004**: In 100% of acceptance tests, a CONFIRM or DECLINE from anyone other than the host has no effect on the booking.
- **SC-005**: In 100% of acceptance tests, a relayed email never names or shows the address of a person the recipient could not already see on the booking page.
- **SC-006**: Auto-replies and duplicate deliveries cause zero extra relayed messages and zero repeated commands in acceptance tests.
- **SC-007**: In the first quarter after general availability, at least 38% of cancellations and at least 70% of booking confirmations made for bookings that required confirmation are done by reply, matching the pilot results.
- **SC-008**: An operator can set up any one of the four inbound paths by following the admin page instructions in under 30 minutes, without contacting the Cal.diy team.
- **SC-009**: Operators stop forwarding replies to hosts by hand: the share of operators who report forwarding replies manually falls from 29 of 61 in the October 2026 survey to fewer than 1 in 10 six months after general availability.

## Assumptions

Decisions below were made without a clarification round, because no one was available to answer. Each is a reasonable default taken from the PRD. The first group resolves the PRD's open questions and the second resolves places where the PRD's requirements pull against each other.

**Resolutions of the PRD's open questions**

- **Pinned messages (PRD open question 1)**: out of scope for this feature. Messages are not pinnable. Revisit in a later release.
- **"Replied by email" badge (PRD open question 2)**: out of scope. The Conversation message count on the booking is the only indicator at general availability.
- **RESCHEDULE command (PRD open question 3)**: out of scope, as the PRD's non-goals already say. A reply that says "reschedule" is a message, and the relayed email includes the reschedule link.
- **German and French command aliases (PRD open question 4)**: out of scope for general availability. Only the English keywords CANCEL, CONFIRM and DECLINE are recognised.

**Resolutions of conflicting requirements**

- **Seated events and "Show attendees" (conflict with PRD User Flow D and Goal G5)**: Flow D needs every seat attendee to see the host's pre-read and each other's questions, but Appendix A records that one design partner keeps attendees hidden from each other, and the event type's Show attendees setting is off by default. Decision: when Show attendees is on, the slot Conversation is shared fully, as Flow D describes. When it is off, host messages still reach every seat in the slot, but a seat attendee's reply goes to the host only, and the "In this conversation" line shows only the host and the recipient. This keeps Goal G5 intact. Cohort Studio can enable Show attendees for its workshops to get the full thread. The PM should confirm this before beta.
- **Who can see roster lines (FR-015)**: the "In this conversation" line lists only people the recipient could already see on the booking page. For non-seated bookings that means the host and the attendees and guests the booking page already shows.

**Other defaults**

- **Outside addresses and the From header**: the From address is trusted for recognising senders, as the PRD decided after the pilot, because it is how a person reading the inbox recognises the sender. Consequence the PM and security review should know about: a spoofed From address that matches an attendee could send CANCEL for that booking. The reply address itself is only sent to people on the booking, which limits but does not remove this risk. Authentication results are logged so that suspicious cases can be investigated.
- **Cancelling a seat**: on a seated event, a CANCEL from a seat attendee cancels only that person's seat, as their Cancel link in the email does, not the whole time slot. The host can still cancel the whole slot.
- **Cancellation rules**: CANCEL by reply follows the same rules as the Cancel link, including any cancellation deadline or policy the event type has. If the link would be refused, the reply is refused with the explanation in FR-023.
- **Failed-command buttons**: Confirm and Decline buttons are included in the failure notice only for the host. Attendees do not get them, because they cannot use them.
- **Reply address for existing bookings**: created the first time a booking email is sent after this feature is released. No backfill.
- **Message retention**: Conversation messages live as long as their booking and are removed when the booking is deleted. Inbound email records follow the 30-day rule in FR-034.
- **Reply address format**: short and unguessable, so that it survives mail clients that wrap long lines. The exact format is a planning decision.
- **Rollout**: the feature is off by default on every instance until the operator configures the reply domain. Per-event-type and host settings default to on. Beta and general-availability dates come from the PRD and are not part of this specification.
- **Trust in the sender of an inbound email**: the operator's inbound path is the only trusted entry point. Each path authenticates its own requests, as described in FR-033.
- **Scope boundary**: no AI reading of replies, no SMS or WhatsApp replies, no attachments, no change to outgoing email sending, and no changes to how bookings are scheduled or priced.
- **Payments**: a cancellation by reply goes through the same refund and fee logic as the Cancel action. The PRD does not ask for any new payment behaviour.
