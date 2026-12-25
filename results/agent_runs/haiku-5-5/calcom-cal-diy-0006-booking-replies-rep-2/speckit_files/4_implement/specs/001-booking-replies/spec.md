# Feature Specification: Booking Replies

**Feature Branch**: `001-booking-replies` (directory name only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Booking Replies — just hit Reply" (PRD, status Approved for build, beta 2027-02-22, GA in v6.5 2027-04-05)

## User Scenarios & Testing *(mandatory)*

<!--
  Stories are ordered by priority. Each one is independently testable and delivers value on its own.
-->

### User Story 1 - A reply to a booking email reaches everyone on the booking (Priority: P1)

Every booking email carries a reply address that belongs to that booking. When an attendee, guest, or host replies with ordinary text, the reply becomes a message in the booking's Conversation and is relayed by email to the other people on the booking, so nobody has to forward anything by hand.

**Why this priority**: This is the core of the feature. Today replies go to a no-reply address and are lost. Without this story there is no value.

**Independent Test**: Book an event as an attendee, reply to the confirmation email with plain text, and confirm that the host and any guests receive a relayed email and that the message appears in the booking's Conversation in the host's Bookings list and on the attendee's booking page.

**Acceptance Scenarios**:

1. **Given** a confirmed booking with a host and one attendee, **When** the attendee replies to the confirmation email with "Running 10 minutes late", **Then** the host receives an email from the instance sending address, labelled with the attendee's name "via Cal.diy", containing the message and the booking card, and the message appears in the Conversation.
2. **Given** the same booking, **When** the host replies to the relayed email with "No problem", **Then** the attendee receives the relayed message and the Conversation shows both messages in order.
3. **Given** a reply that quotes the earlier email and adds a signature, **When** it is received, **Then** only the new text above the quoted history is saved and relayed.
4. **Given** a reply that contains only an attachment, **When** it is received, **Then** the attachment is dropped and the relayed message includes the text "1 attachment was not included".

---

### User Story 2 - An operator connects an inbound mail provider (Priority: P1)

A self-hosting operator chooses an inbound mail provider (Postmark, Mailgun, SendGrid, or their own mail server), points it at Cal.diy, and checks on an admin page that replies are arriving and being processed.

**Why this priority**: Replies cannot reach Cal.diy at all without this. It is the enabling story for every other story, and G3 requires that it works with the mail setup operators already have.

**Independent Test**: Configure the instance with one provider, send a test reply to a booking address through that provider, and confirm that the admin page lists the inbound email with status "processed" and that the reply is saved.

**Acceptance Scenarios**:

1. **Given** the inbound domain is set and a provider is selected, **When** the admin opens Settings → Admin → Booking Replies, **Then** they see the configured provider, the inbound domain, setup instructions for that provider, and the last 50 inbound emails with their status.
2. **Given** a request to an inbound route that fails that provider's authentication check, **When** it arrives, **Then** it is rejected and no reply is processed.
3. **Given** an operator switches the configured provider, **When** replies are still in flight from the old provider, **Then** all inbound routes keep accepting requests, so no queued replies are lost.
4. **Given** an operator who runs their own mail server, **When** it forwards a raw message to the direct route, **Then** the reply is processed the same way as a hosted-provider reply and no secret needs to be shared between the mail server and Cal.diy.

---

### User Story 3 - Cancel a booking by replying CANCEL (Priority: P2)

A patient or attendee replies to a booking email starting with the word CANCEL and an optional reason. The booking is cancelled exactly as if they had pressed the Cancel link in that email, and everyone receives the usual cancellation emails.

**Why this priority**: Pilot data showed 38% of cancellations arrived by reply, and late cancellations found out too late by the front desk are a stated pain point. It depends on US1 and US2.

**Independent Test**: Reply "CANCEL feeling unwell" to a reminder email for a booking. Confirm the booking is cancelled with that reason, that the usual cancellation emails are sent, and that the Conversation records "Cancelled by reply from <sender address>".

**Acceptance Scenarios**:

1. **Given** an active booking, **When** an attendee replies "CANCEL feeling unwell", **Then** the booking is cancelled with the reason "feeling unwell", the usual cancellation emails and calendar updates occur, and the Conversation shows who cancelled it by reply.
2. **Given** a reply "cancel" in lower case with no reason, **When** it is received, **Then** the booking is cancelled without a reason.
3. **Given** a booking that has already ended, **When** an attendee replies CANCEL, **Then** nothing is cancelled and the sender receives a short explanation that the booking can no longer be cancelled.
4. **Given** a reply "CANCELLING the meeting please", **When** it is received, **Then** it is not a command (the first word is not exactly CANCEL) and is saved as a normal message.

---

### User Story 4 - The host confirms or declines a booking request by replying (Priority: P2)

A host who receives a booking request email replies CONFIRM or DECLINE. The booking is confirmed or declined exactly as with the buttons in that email. Attendees and guests cannot confirm or decline a booking.

**Why this priority**: Pilot bookkeepers confirmed 71% of requests by reply once they knew they could, and requests left unconfirmed were a stated pain point. It depends on US1 and US2.

**Independent Test**: As the host, reply "CONFIRM" to a booking request email. Confirm the booking becomes confirmed, the attendee receives the normal confirmation email, and the calendar event is created. Separately, reply "CONFIRM" from the attendee's address and confirm the booking does not change.

**Acceptance Scenarios**:

1. **Given** a booking waiting for confirmation, **When** the host replies "CONFIRM", **Then** the booking is confirmed and the usual confirmation and calendar actions run.
2. **Given** a booking waiting for confirmation, **When** the host replies "DECLINE too busy that week", **Then** the booking is declined with the reason "too busy that week".
3. **Given** a booking waiting for confirmation, **When** an attendee or guest replies "CONFIRM" or "DECLINE", **Then** the booking does not change and the text is saved as a normal message.
4. **Given** a booking that is already confirmed, **When** the host replies "CONFIRM", **Then** nothing changes and the host receives a short notice that the booking is already confirmed, with the booking card.

---

### User Story 5 - A seated event has one Conversation per time slot (Priority: P2)

On a seated event, every seat taken in the same time slot shares one Conversation. A question from one seat attendee reaches the host and the other seat attendees, so the host can answer once for everyone.

**Why this priority**: This is the main use case for the design partner Cohort Studio. It is a refinement of US1, so it comes after the core relay works.

**Independent Test**: Book three seats in one slot of a seated event. Have the host send a message and one seat attendee reply with a question. Confirm that all seat attendees and the host see both messages, and that a second time slot's Conversation does not show them.

**Acceptance Scenarios**:

1. **Given** three seats in one slot, **When** the host sends a message, **Then** all three seat attendees receive it.
2. **Given** a seat attendee replies with a question, **When** it is received, **Then** the host and the other seat attendees in that slot receive it, and seat attendees in other slots do not.
3. **Given** the event type has **Show attendees** off, **When** a relayed message is sent, **Then** other seat attendees appear as "Another attendee" by name and email, and the "In this conversation" line lists the host and a count of other attendees, not their addresses.
4. **Given** the event type has **Show attendees** on, **When** a relayed message is sent, **Then** names and email addresses of the seat attendees in that slot are shown, as the event type already allows.

---

### User Story 6 - A host or event type turns Booking Replies off (Priority: P3)

A host can stop accepting replies for all event types, or for one event type. Emails for that host or event type then carry no reply address, and old replies receive one short notice.

**Why this priority**: Important for control, but most hosts keep the default on, so it is needed for trust rather than for the first release.

**Independent Test**: Turn Booking Replies off for one event type. Book it, confirm the email has no reply address. Reply to an older email for that event type and confirm the sender receives "This address no longer accepts replies".

**Acceptance Scenarios**:

1. **Given** the host setting is on and an event type setting is off, **When** a booking is made on that event type, **Then** its emails carry no reply address.
2. **Given** the host setting is off, **When** a booking is made on any event type, **Then** its emails carry no reply address, regardless of the event type setting.
3. **Given** a reply arrives for a booking whose host has turned Booking Replies off, **When** it is processed, **Then** the sender gets the notice and nothing is saved or relayed.

---

### User Story 7 - A forwarded or assistant reply still lands in the right conversation (Priority: P3)

A reply that comes from an address that is not on the booking, such as an assistant, a colleague, or a shared inbox, is saved as a message from that address and shown only to the host.

**Why this priority**: 31% of pilot replies came from addresses other than the one written to. It is useful, but the host-only rule keeps this story low risk.

**Independent Test**: Forward a booking request email to an unrelated address, reply from that address, and confirm the host sees the message marked with the sender's address and that the attendee does not receive it.

**Acceptance Scenarios**:

1. **Given** a reply from an address not on the booking, **When** it is processed, **Then** the message is saved as "from <address>", relayed to the host only, and the sender cannot use CANCEL, CONFIRM, or DECLINE.
2. **Given** an outside sender writes "CONFIRM", **When** it is processed, **Then** the booking does not change and the text is saved and relayed to the host as a normal message.

---

### Edge Cases

- **Stripped or altered reply address**: A reply whose address lost its `+token` part, or a new email to the bare address, is matched by the booking number in the subject, then by the In-Reply-To header.
- **No usable match at all**: A reply that matches no token, no booking number, and no In-Reply-To is not attached to any booking. The sender receives no reply, and the inbound log records it as "ignored" with the reason.
- **Same reply from several recipients**: A reply addressed to several booking addresses is processed once per provider message, not once per address.
- **Duplicate delivery**: The same inbound message delivered twice by a provider is processed once. A second delivery is recorded as ignored.
- **Auto-replies and bounces**: Messages marked as automatic (out-of-office, auto-submitted, bounces) are ignored and never relayed, so two auto-responders cannot loop.
- **Message flood**: No more than 50 relayed messages per booking per day. Messages beyond the limit are saved and shown in the Conversation, but are not relayed; the host sees a notice that relaying is paused for that booking today.
- **Empty reply**: A reply with no text left after quoted history and signature are removed is not relayed. The sender receives a short notice asking them to write a message.
- **Keyword with punctuation**: "CANCEL." or "CANCEL," counts as the keyword. "CANCELLING" or "CANCEL-ME" does not.
- **Very long reply**: The saved message body is limited to 10,000 characters. Longer text is truncated and the relayed email says it was shortened.
- **HTML-only reply**: Converted to plain text before quote stripping and keyword detection.
- **Command the sender cannot use**: Treated as a normal message, and the sender is not told the command was refused.
- **Failed command**: If a command cannot be completed (typo in the booking, booking ended, already confirmed), the sender receives a message saying what went wrong. While the booking still waits for confirmation, the message includes the original request card with Confirm and Decline actions.
- **Relay failure**: If sending a relayed email fails, the message is still saved in the Conversation and the relay is retried up to three times with increasing delay.
- **Provider switch**: Replies queued at the old provider are still accepted after the switch.
- **Retention**: Inbound log entries older than 30 days are removed. Message bodies are not written to application logs.

## Requirements *(mandatory)*

### Functional Requirements

**Reply addresses**

- **FR-001**: Every booking email (to the organizer and to attendees, all types including reminders) MUST carry a reply address that belongs to the booking. The sending address stays the instance's configured sender address. (PRD FR1)
- **FR-002**: Each booking MUST have exactly one reply address, shared by all of its booking emails (confirmation, reminder, reschedule, cancellation), so that replies to any of them land in the same Conversation. (PRD FR2)
- **FR-003**: Booking email subjects MUST end with the booking number in the form `[#<booking number>]`, the same number hosts see in the Bookings list. (PRD FR3)
- **FR-004**: A reply without a usable reply address MUST be matched to a booking first by the booking number in its subject, then by its In-Reply-To header. (PRD FR4)

**Reading a reply**

- **FR-005**: The system MUST use only the reply text above quoted history and signatures. HTML-only replies MUST be converted to plain text first. (PRD FR5)
- **FR-006**: If the first word of the reply text is CANCEL, CONFIRM, or DECLINE (case-insensitive, trailing punctuation ignored), the reply MUST be treated as a command. For CANCEL and DECLINE, the rest of the first line is the reason. (PRD FR6)
- **FR-007**: Any reply that is not a command MUST be treated as a message. No automated interpretation of free text is performed. (PRD FR7, non-goal: no AI reading)
- **FR-008**: Commands MUST be allowed only for the senders in this table:

  | Sender | Message | CANCEL | CONFIRM / DECLINE |
  |---|---|---|---|
  | Host | Yes | Yes | Yes |
  | Attendee, guest, seat attendee | Yes | Yes | No |
  | Outside address | Yes (host only) | No | No |

  A command from a sender who cannot use it MUST be saved and relayed as a message. (PRD FR8)

**Conversation**

- **FR-009**: Messages MUST be saved on the booking and shown in a Conversation panel in the booking details of the host's Bookings list, and on the public booking page that attendees open from their emails. (PRD FR9)
- **FR-010**: Each message MUST be relayed by email to every other person on the booking (host, attendees, guests), excluding the sender. Messages from an outside address MUST be relayed to the host only. (PRD FR10)
- **FR-011**: Each relayed email MUST have a sender name shown as "<sender name> via Cal.diy", a reply address equal to the booking's reply address, the message text followed by the booking card (title, time, location, links), and an "In this conversation" line naming everyone who will see a reply. (PRD FR11)
- **FR-012**: On a seated event, the Conversation MUST be shared by all seats in the same time slot and kept separate from other time slots. (PRD FR12)
- **FR-013**: Messages written by the host in the web app's Conversation panel MUST be relayed and scoped the same way as replies. (PRD FR13)
- **FR-014**: On a seated event, the sender name and address and the "In this conversation" line MUST respect the event type's Show attendees setting. When it is off, other seat attendees MUST appear as "Another attendee" and their addresses MUST NOT be shown to other seat attendees. The host always sees full details.

**Commands**

- **FR-015**: A CANCEL command MUST cancel the booking with the same result as the Cancel link in the email, with the rest of the first line as the reason and the sender's address recorded as the one who cancelled. (PRD FR6, §7.2)
- **FR-016**: On a seated event, a CANCEL command from a seat attendee MUST cancel only that attendee's seat. It MUST NOT cancel the whole time slot. If the seat cannot be cancelled on its own, the command is refused with an explanation.
- **FR-017**: A CONFIRM or DECLINE command MUST have the same result as the Confirm or Decline button in the request email, with the rest of the first line as the decline reason. (PRD FR6)
- **FR-018**: Every executed command MUST be recorded in the booking's audit history with the source "email reply" and the sender's address, and the result MUST be stored on the message. (PRD §7.2 step 5)
- **FR-019**: A command that cannot be carried out MUST produce a reply to the sender that says what went wrong. While the booking still waits for confirmation, that reply MUST include the original request card with Confirm and Decline actions. (PRD FR15)

**Ignored and refused replies**

- **FR-020**: Automatic replies, out-of-office notices, and bounces MUST be ignored and not relayed. (PRD FR14)
- **FR-021**: No more than 50 messages per booking per day MUST be relayed. Messages beyond that limit are saved but not relayed. (PRD FR14)
- **FR-022**: A reply to an unknown reply address, or to a booking whose host has turned Booking Replies off, MUST get one short notice: "This address no longer accepts replies". (PRD FR16)
- **FR-023**: Replies whose provider message identifier has already been processed MUST NOT be processed again.
- **FR-024**: Attachments MUST be dropped. The relayed message MUST say how many attachments were not included. (PRD §3 non-goals)
- **FR-025**: Saved message bodies MUST be limited to 10,000 characters.

**Settings and control**

- **FR-026**: Each host MUST have a setting "Let people reply to booking emails" in Settings → General, on by default. (PRD FR17)
- **FR-027**: Each event type MUST have a "Booking Replies" setting in its Advanced tab, on by default. Replies are accepted for an event type only when both the host setting and the event type setting are on. (PRD FR17; see Assumption on combined setting)
- **FR-028**: When Booking Replies is off for a booking, its emails MUST NOT carry a reply address. (PRD §10)

**Operator setup and admin**

- **FR-029**: The instance MUST keep Booking Replies disabled until an inbound domain is configured. (PRD §11.3)
- **FR-030**: The instance MUST accept inbound replies through all four inbound routes (Postmark, Mailgun, SendGrid, and direct from the operator's own mail server) at all times, regardless of which provider is labelled as configured. (PRD §11.1)
- **FR-031**: Each route MUST authenticate its requests with the mechanism appropriate to that provider. Requests that fail authentication MUST be rejected without being processed. (PRD §9)
- **FR-032**: The direct route MUST accept a raw email message from an operator's own mail server using only its URL, with no shared secret. (PRD §9)
- **FR-033**: An admin page under Settings → Admin → Booking Replies MUST show the configured provider, the inbound domain, setup instructions for that provider, and the last 50 inbound emails with their status. (PRD FR18)
- **FR-034**: Inbound log entries MUST be kept for 30 days and then removed. (PRD §8)
- **FR-035**: Authentication results reported by the provider (SPF, DKIM, DMARC and similar) MUST be stored in the inbound log for troubleshooting only. They MUST NOT be used to accept or reject a reply. (PRD §2.2 decision)

**Security and privacy**

- **FR-036**: A reply MUST NOT reveal to its recipient any booking, attendee, or host information they could not already see on the booking page they are entitled to open. (PRD G5)
- **FR-037**: Only the host can confirm or decline a booking request. Attendees, guests, seat attendees, and outside addresses MUST NOT be able to change a booking's confirmation status by reply. (PRD G4)
- **FR-038**: Message bodies MUST NOT appear in application logs. (PRD §12)

**Relay reliability**

- **FR-039**: A relayed email that fails to send MUST be retried up to three times with increasing delay, and the message MUST remain in the Conversation regardless of relay outcome. (PRD §7.1)
- **FR-040**: Inbound requests MUST be acknowledged quickly, and the processing of a reply MUST happen after the acknowledgement, so that providers do not time out and resend. (PRD §7.1)

### Key Entities

- **Booking reply address**: The per-booking address that replies are sent to. It is derived from a short token stored on the booking, and is the same across all booking emails for that booking. Changing the token would break existing threads.
- **Conversation message**: One saved reply or host message on a booking. Attributes: sender role (host, attendee, guest, outside address), sender name and address, the booking's seat or time slot where applicable, body text, command and result if any, timestamp, and provider message identifier.
- **Booking participant**: Host, attendee, guest, or seat attendee on a booking. Matched to a reply by the sender's address.
- **Inbound email record**: One record per received email for the operator's troubleshooting log. Attributes: provider, received time, sender address, recipients, subject, authentication results, status (queued, processed, ignored, failed), linked booking if any, and error.
- **Booking audit entry**: The existing booking history, extended with a new source "email reply" for commands.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a pilot of at least four weeks, at least 95% of replies to booking emails are either saved as a Conversation message or handled as a command, with fewer than 2% of replies left unmatched to any booking.
- **SC-002**: Replies to booking emails reach every other person on the booking within 5 minutes of being sent, for at least 99% of relayed messages.
- **SC-003**: A CANCEL, CONFIRM, or DECLINE reply produces the same final booking state and the same set of notifications as the matching button in the email, in 100% of tested cases.
- **SC-004**: At least 30% of cancellations and 60% of confirmations of booking requests on instances that enable the feature are completed by reply within the first three months after GA. (Pilot: 38% and 71%.)
- **SC-005**: No test case shows a recipient seeing booking or attendee details they could not already see on their booking page, including seat attendees with Show attendees off.
- **SC-006**: An operator can connect a provider and see a first processed test reply on the admin page in under 15 minutes, using only the on-page instructions.
- **SC-007**: Replies still arrive and are processed for at least 60 minutes after an operator switches the configured provider.
- **SC-008**: Zero message bodies appear in application logs in the test suite's log audit.

## Assumptions

Each item below records a decision made without a stakeholder answer. The PRD's open questions (§13) and places where the PRD was incomplete are resolved here.

- **Open question 1 (pinning messages)**: Out of scope for this feature. Pinning is deferred to a later release, as the PRD leans toward v6.6.
- **Open question 2 (replied-by-email badge)**: No badge in the Bookings list for this feature. The Conversation message count on the booking is sufficient.
- **Open question 3 (RESCHEDULE command)**: Out of scope. Replies that say "reschedule" are messages, and the relayed email includes the normal reschedule link.
- **Open question 4 (German and French keyword aliases)**: Out of scope for GA. Only the English keywords CANCEL, CONFIRM, and DECLINE are recognised. Aliases can be added later without changing the stored data model.
- **Seated events and privacy**: The PRD says seats share one Conversation (FR12) while also saying no new visibility is created (G5). Resolved by FR-014: seat attendees are shown as "Another attendee" when Show attendees is off. This is the most significant decision in this spec and should be confirmed at the design review.
- **CANCEL on a seated event**: The PRD says CANCEL cancels "the booking", but seats share a booking. Resolved by FR-016: a seat attendee's CANCEL cancels only their seat. The planning phase must confirm that per-seat cancellation exists or can be reached through the same handler; if it cannot, such commands are refused with an explanation rather than cancelling the whole slot.
- **Sender recognition and spoofing risk**: The PRD decided to match senders by the From address and not by authentication results (PRD §2.2). A forged From address could therefore send CANCEL, CONFIRM, or DECLINE as the host or an attendee. This is accepted as the approved decision, and it is recorded as a known risk. Mitigations in scope are the audit entry with the sender address (FR-018) and the host-only rule for CONFIRM and DECLINE. Planning should review whether a stronger check is needed for CANCEL before GA.
- **Combined host and event type setting**: The PRD says the event type setting "follows the host setting". Read as: replies are accepted only when both settings are on (FR-027).
- **Empty commands**: The keyword must be the first word of the reply text. A keyword followed by punctuation still counts (FR-006).
- **Multi-recipient inbound**: A reply sent to several booking addresses at once is processed once, keyed by the provider message identifier (FR-023).
- **Flood limit overflow**: Messages beyond 50 per booking per day are saved in the Conversation and shown to the host, but not relayed. The PRD does not specify this, and it avoids losing messages.
- **Message size**: The 10,000-character limit (FR-025) is taken from the PRD data model. Truncation is announced in the relayed email.
- **Booking ID in subject**: The booking number in the subject is the booking's ID, as in the PRD. It is not a separate public identifier.
- **Existing bookings**: Bookings created before this feature get a reply address the first time an email is sent for them. They do not get one retroactively.
- **Feature flag**: The `booking-replies` flag (PRD §11.2) controls visibility in the web app during beta. The GA default is on where the inbound domain is set. This spec covers behaviour once the flag is on.
- **Existing cancellation and confirmation behaviour**: The existing cancellation, confirmation, calendar, webhook, refund, and workflow behaviour is reused unchanged. This spec does not change their outcomes.
- **Outgoing email**: The sending address and sending path are unchanged. Only the reply address and subject suffix are new.
- **Dependencies**: An operator-owned inbound domain with DNS pointing at the chosen provider, and the existing background task system with retries. Provider-specific details are kept out of this spec and belong in planning.
- **Who sees the Conversation**: The host sees it in the Bookings list. Attendees see it on their booking page. No account is needed for attendees, as today.
