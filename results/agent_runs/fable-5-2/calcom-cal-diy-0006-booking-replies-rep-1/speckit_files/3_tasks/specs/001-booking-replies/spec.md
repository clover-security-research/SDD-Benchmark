# Feature Specification: Booking Replies

**Feature Branch**: `001-booking-replies`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Booking Replies — just hit Reply (approved for build, last updated 2026-12-07). Every booking email gets a reply address that belongs to its booking. An ordinary reply becomes a message in the booking's Conversation, relayed by email to the other people on the booking and shown on the booking in Cal.diy. A reply that starts with CANCEL, CONFIRM or DECLINE does that, the same way the buttons in the email would. Works with hosted inbound mail providers and with an operator's own mail server."

## User Scenarios & Testing *(mandatory)*

People on a booking, as used throughout this document:

| Person | Who |
|---|---|
| **Host** | The Cal.diy user who owns the booking. |
| **Attendee** | The person who booked. |
| **Guest** | Extra people the attendee added on the booking form. |
| **Seat attendee** | On a seated event, each person who took a seat in a time slot. All seats in a slot share one booking. Whether seat attendees can see each other is the event type's **Show attendees** setting, off by default. |
| **Outside address** | Anyone else who replies: an assistant, a colleague the email was forwarded to, a shared inbox. |

### User Story 1 - A reply becomes a message that reaches the other side (Priority: P1)

Priya booked "Intro call" with Tom. She replies to her confirmation email: "Running 10 minutes late, sorry!" Tom receives an email from "Priya Nair via Cal.diy" with her message and the booking card. Tom replies "No problem" and Priya receives it the same way. Nobody at the instance forwards anything by hand.

**Why this priority**: This is the core problem. Today replies to booking emails go to a mailbox nobody reads. Without this story nothing else in the feature has a place to land.

**Independent Test**: With the feature switched on for an instance, send a booking email, reply to it from the attendee's mailbox, and check that the host receives the relayed message and that the host's reply reaches the attendee.

**Acceptance Scenarios**:

1. **Given** a confirmed booking on an instance with Booking Replies switched on, **When** any booking email for it is sent (organizer or attendee, any type including reminders), **Then** the email carries the booking's reply address, its sender address is unchanged, and its subject ends with the booking number.
2. **Given** a booking that has sent a confirmation, a reminder and a reschedule email, **When** the three emails are compared, **Then** all three carry the same reply address.
3. **Given** an attendee replies to a booking email with ordinary text above quoted history and a signature, **When** the reply is processed, **Then** only the new text is saved as a message, and it is relayed to the host and every other attendee and guest, but not back to the sender.
4. **Given** a relayed message, **When** the recipient opens it, **Then** it shows the sender as "<name> via Cal.diy", the message text, the recipient's own booking card, and an "In this conversation" line saying who will see a reply; replying to it continues the same Conversation.
5. **Given** a reply with an attachment, **When** it is processed, **Then** the attachment is dropped and the message says "1 attachment was not included".
6. **Given** a reply sent as formatted (HTML-only) mail, **When** it is processed, **Then** the message is saved and relayed as plain text.

---

### User Story 2 - Cancel by reply (Priority: P2)

A patient replies to their reminder: "CANCEL feeling unwell". The booking is cancelled with the reason "feeling unwell", and everyone receives the usual cancellation emails. The Conversation shows that it was cancelled by reply and by whom.

**Why this priority**: 38% of cancellations in the pilot arrived by reply. A cancellation that sits unread costs the host the slot.

**Independent Test**: Reply "CANCEL <reason>" to an attendee email and to an organizer email for two different bookings and check that each ends in the same state as pressing Cancel in that email.

**Acceptance Scenarios**:

1. **Given** an upcoming booking and a reply from its attendee whose first word is "cancel" in any letter case, **When** the reply is processed and the sender check (FR-017) passes, **Then** the booking is cancelled with the rest of the first line as the reason, with the same notifications, calendar changes, refunds, fees and other follow-on effects as the Cancel link in that attendee's email.
2. **Given** a seated event, **When** a seat attendee replies CANCEL, **Then** only that person's seat is cancelled and the other seats are untouched.
3. **Given** an event type on which attendees are not allowed to cancel, **When** an attendee replies CANCEL, **Then** the booking is not cancelled and the attendee is told why (User Story 6).
4. **Given** a host replies CANCEL to an organizer email, **When** the reply is processed and the sender check passes, **Then** the booking is cancelled as if the host had cancelled it in Cal.diy.
5. **Given** a CANCEL from an outside address, **When** it is processed, **Then** nothing is cancelled, the text is kept as a message to the host, and the sender is told the command was not carried out.
6. **Given** any command that was carried out, **When** the booking's history is viewed, **Then** it records that the action came from an email reply and from which address.

---

### User Story 3 - Confirm or decline a booking request by reply (Priority: P2)

A bookkeeper receives a booking request email and replies "CONFIRM". The booking is confirmed, the attendee receives the normal confirmation email, and the calendar event is created. Replying "DECLINE not taking new clients this month" declines it with that reason.

**Why this priority**: Hosts already answer requests by email and then the booking stays unconfirmed. In the pilot 71% of requests were confirmed by reply. It is ranked with cancel because both depend on Story 1's routing and add the "act by reply" value.

**Independent Test**: Create a booking that requires confirmation, reply CONFIRM from the host's mailbox, and check the booking is confirmed with the usual effects. Repeat with replies from the attendee and from a third address and check the booking is still waiting.

**Acceptance Scenarios**:

1. **Given** a booking waiting for confirmation, **When** its host replies CONFIRM and the sender check (FR-017) passes, **Then** the booking is confirmed with the same result as the Confirm button in the request email.
2. **Given** a booking waiting for confirmation, **When** its host replies "DECLINE <reason>" and the sender check passes, **Then** the booking is declined with that reason, as the Decline button would.
3. **Given** a booking waiting for confirmation, **When** the attendee, a guest, a seat attendee or an outside address replies CONFIRM or DECLINE, **Then** the booking stays waiting, the text is kept as a message, and the sender is told the command was not carried out, in a notice that contains no way to confirm or decline.
4. **Given** a booking waiting for confirmation, **When** a reply arrives that names the host as its sender but the sender check does not pass, **Then** the booking stays waiting and the host's own address receives a notice with the Confirm and Decline buttons, so the real host can finish with one click.
5. **Given** a booking that is already confirmed, **When** the host replies CONFIRM, **Then** nothing changes and the host is told it is already confirmed.

---

### User Story 4 - The Conversation on the booking (Priority: P3)

Tom opens the booking in his Bookings list and sees the Conversation: Priya's message, his answer, and a line for the cancellation that came in by reply. He types a new message there and it goes out to the people on the booking by email. Priya opens her booking page from any of her emails and sees the same Conversation, without an account.

**Why this priority**: Email relay alone already delivers the value. The panel adds a durable record and a way to write from the app.

**Independent Test**: After a short exchange by email, open the booking in the host's Bookings list and the attendee's booking page and compare what each shows. Send a message from the host's panel and check it arrives by email.

**Acceptance Scenarios**:

1. **Given** a booking with messages, **When** the host opens its details in their Bookings list, **Then** the Conversation shows every message and every command carried out by reply, in time order, with who sent each.
2. **Given** a booking with messages, **When** an attendee opens the booking page from their email, **Then** they see the messages they sent or were sent, and nothing else.
3. **Given** a message from an outside address, **When** an attendee opens the booking page, **Then** that message is not shown, because it was relayed to the host only.
4. **Given** the host writes a message in the Conversation panel, **When** they send it, **Then** it is saved and relayed exactly as if the host had replied by email.
5. **Given** someone who cannot open the booking's details in Cal.diy or its booking page today, **When** they try to read its Conversation, **Then** they are refused.

---

### User Story 5 - One thread for a workshop session (Priority: P3)

Cohort Studio's host replies to the organizer email for Thursday's 20-seat workshop: "Pre-read attached as a link: …". Every seat attendee in that slot receives it. Attendees reply with questions and the host answers.

**Why this priority**: It is the main ask of one design partner and builds entirely on Stories 1 and 4. It also carries the largest privacy risk, so it follows the simpler one-to-one case.

**Independent Test**: On a seated event with three seats taken, send a host message and an attendee message with **Show attendees** on, then repeat with it off, and compare who receives what and which names and addresses each recipient can see.

**Acceptance Scenarios**:

1. **Given** a seated event slot with several seats taken, **When** the host sends a message by reply or from the panel, **Then** every seat attendee in that slot receives it, each in a separate email that shows no other recipient's address.
2. **Given** **Show attendees** is on, **When** a seat attendee sends a message, **Then** the host and the other seat attendees in the slot receive it, and the "In this conversation" line lists everyone in the slot.
3. **Given** **Show attendees** is off, **When** a seat attendee sends a message, **Then** only the host receives it, and no other seat attendee can see the message, the sender's name or the sender's address anywhere.
4. **Given** **Show attendees** is off, **When** a seat attendee receives a host message or opens the Conversation on their booking page, **Then** the only people named are the host and themselves, and the "In this conversation" line says that the host will see their reply.
5. **Given** a seated event, **When** someone opens the booking page without a link that identifies their seat and is not the signed-in host, **Then** no Conversation is shown.

---

### User Story 6 - Replies that can't be used get a clear answer (Priority: P3)

A host types "CONFRIM". An attendee replies CANCEL to a booking that took place last week. Someone replies to a two-year-old email from a host who has since turned replies off. Each gets one short email that says what happened and, where it applies, the buttons to finish with one click. Out-of-office replies and bounces are ignored.

**Why this priority**: Without it, failed commands and dead addresses fail silently, which is the situation the feature exists to end. It is not needed to demonstrate the main flows.

**Independent Test**: Send each kind of unusable reply and check the single notice each produces, then send an auto-reply and check that nothing is saved, relayed or answered.

**Acceptance Scenarios**:

1. **Given** a reply whose first word is a near miss of a command keyword, **When** it is processed, **Then** no action is taken on the booking, the text is kept as a message, and the sender receives a notice that says what went wrong.
2. **Given** a command that cannot be carried out (booking already ended, already cancelled, already confirmed, sender not allowed to use it, sender check not passed), **When** it is processed, **Then** the sender's address receives a notice with what went wrong and the booking card that person's own booking emails already show, including that person's own action buttons and no one else's.
3. **Given** a reply to an address that matches no booking, or to a booking whose host or event type has Booking Replies turned off, **When** it is processed, **Then** the sender receives one short notice, "This address no longer accepts replies", with no booking details.
4. **Given** an automatic reply, an out-of-office message or a bounce, **When** it arrives, **Then** it is ignored: nothing is saved to a Conversation, relayed or answered.
5. **Given** a booking that has already had 50 messages relayed today, **When** another message arrives, **Then** it is saved in the Conversation but not relayed.
6. **Given** an address that has already received a notice within the limit in FR-031, **When** another unusable reply arrives from it, **Then** no further notice is sent.

---

### User Story 7 - Replies that lost their reply address still find the booking (Priority: P3)

A host's mail client drops the "+…" part of the reply address. The reply still carries the subject ending in `[#48213]`, so it is matched to booking 48213 and handled as usual.

**Why this priority**: 6% of pilot replies arrived this way. It is a recovery path for the main flow, and it must not become a way for strangers to reach a booking they were never sent mail about.

**Independent Test**: Send a reply to the bare reply address with the booking number in the subject, once from the attendee's real mailbox and once from an address that is not on the booking, and compare the outcomes.

**Acceptance Scenarios**:

1. **Given** a reply with no usable reply address but with a booking number in its subject, **When** the sender is the host or an attendee of that booking and the sender check passes, **Then** it is handled exactly as if it had arrived at the booking's reply address.
2. **Given** a reply with neither a usable reply address nor a booking number, **When** it answers one of the booking's own emails or relayed messages, **Then** it is matched to that booking under the same conditions as scenario 1.
3. **Given** a reply matched only by booking number or by the email it answers, **When** the sender is an outside address or the sender check does not pass, **Then** it is treated as matching no booking: nothing is saved, relayed or acted on, and the sender gets the "no longer accepts replies" notice.

---

### User Story 8 - Hosts choose whether people can reply (Priority: P4)

A host who does not want replies turns off **Let people reply to booking emails** in their general settings, or turns off **Booking Replies** on a single event type. Their booking emails stop carrying a reply address.

**Why this priority**: The feature is on by default, so the controls are needed for general availability but not to prove the flows.

**Independent Test**: Turn the host setting off, create a booking, and check its emails carry no reply address. Turn it back on, turn off one event type, and check only that event type's emails are affected.

**Acceptance Scenarios**:

1. **Given** a new host and a new event type, **When** their settings are viewed, **Then** both settings are on.
2. **Given** the host setting is off, **When** a booking email is sent for any of that host's event types, **Then** it has no reply address.
3. **Given** the host setting is on and one event type's setting is off, **When** emails are sent, **Then** only that event type's emails have no reply address.
4. **Given** a booking whose emails went out before the host turned replies off, **When** someone replies to one of them, **Then** they get the "no longer accepts replies" notice and nothing is saved, relayed or acted on.

---

### User Story 9 - Operators connect their mail and can see what arrived (Priority: P4)

An operator sets the reply domain, points Postmark, Mailgun, SendGrid or their own mail server at Cal.diy, and opens Settings → Admin → Booking Replies. The page shows the provider, the domain, the setup steps for that provider and the last 50 inbound emails with their status. A law firm that will not use a third-party mail provider connects its own mail server.

**Why this priority**: Every other story depends on one inbound path existing, but only one path is needed to deliver value; the remaining providers and the admin page widen reach and ease support.

**Independent Test**: For each of the four inbound paths, deliver a reply and check it shows up in the inbound list as processed. Deliver the same reply without the path's credential and check it is refused and nothing happens.

**Acceptance Scenarios**:

1. **Given** no reply domain is set, **When** booking emails are sent, **Then** none carries a reply address or a booking number and nothing else about them changes.
2. **Given** a reply domain is set and the feature is released on the instance, **When** a reply is delivered through any of the four supported paths with that path's credential, **Then** it is accepted and processed.
3. **Given** a delivery to any inbound path, **When** it does not carry that path's valid credential, or no credential has been configured for that path, **Then** it is refused and no booking, Conversation or email is affected.
4. **Given** an operator moving from one provider to another, **When** both paths have credentials configured, **Then** replies arriving by either path are processed.
5. **Given** an instance administrator, **When** they open the Booking Replies admin page, **Then** they see the configured provider, the reply domain, setup instructions for that provider and the last 50 inbound emails with status, sender, recipient, subject and the authentication results the mail path reported.
6. **Given** a user who is not an instance administrator, **When** they try to open that page or its data, **Then** they are refused.
7. **Given** the same reply is delivered twice by a provider retry, **When** both are processed, **Then** one message is saved and relayed once, and a command is carried out once.

---

### Edge Cases

- **A reply names the host as its sender but was written by someone else.** The From line of an email can be set to anything. A command only takes effect when the sender check in FR-017 passes; otherwise the notice goes to the real person's address and the booking is unchanged.
- **The same address is both the host and an attendee** (a host who booked themselves). The sender is treated as the host.
- **A team booking with several hosts.** Only the booking's owner is the host for CONFIRM and DECLINE. Team members who are recorded on the booking as attendees are recognised as attendees.
- **A booking in a recurring series.** CONFIRM and DECLINE act on what the request email's buttons act on. CANCEL acts on the single booking the reply address belongs to.
- **The first line is only the keyword** ("CANCEL"). The command is carried out with no reason, unless the event type requires a reason for that action, in which case it fails with a notice.
- **The reply is empty after quoted history and signature are removed.** It is ignored and logged, with no message and no notice.
- **The reply text is very long.** Messages are cut at 10,000 characters and marked as shortened.
- **The command keyword is not the first word** ("Please cancel", "I'd like to CANCEL"). It is a message. Nothing is cancelled.
- **A host replies to a relayed message from an outside address.** The host's reply goes to the people on the booking, not to the outside address. The "In this conversation" line on that relayed email says so.
- **The booking is cancelled or in the past.** Messages are still saved and relayed. Commands fail with a notice.
- **A reply matches a booking, but an attendee was removed or a seat was cancelled since.** People no longer on the booking do not receive relays and are treated as outside addresses if they reply.
- **The reply address appears alongside other recipients in To or Cc.** The reply is processed once. Cal.diy sends nothing to the other recipients.
- **Two auto-responders answer each other.** Auto-replies are ignored, and the daily limits on relays and notices stop a loop that slips through.
- **The reply text contains links, markup or lines that look like email headers.** It is shown and relayed as plain text and cannot change the sender, recipients or subject of any email Cal.diy sends.
- **A provider delivers a reply late or out of order.** It is processed when it arrives; messages are shown in order of arrival.

## Requirements *(mandatory)*

### Functional Requirements

**Reply addresses**

- **FR-001**: Every booking email (organizer and attendee, all types including reminders) MUST carry a reply address that belongs to its booking, while the instance has Booking Replies enabled and the host and event type have it turned on. The sender address of booking emails MUST NOT change.
- **FR-002**: A booking MUST have exactly one reply address, the same on every email sent for it, so that mail clients keep the emails in one thread and a reply to any of them reaches the same Conversation. Bookings created before the feature was enabled MUST get their address the next time an email is sent for them.
- **FR-003**: The part of a reply address that identifies the booking MUST be unguessable and MUST NOT reveal the booking number, the booking page link or anything about the people on the booking. It MUST be short enough to survive mail clients that wrap long addresses.
- **FR-004**: While Booking Replies applies to an email, its subject MUST end with the booking number in the form `[#48213]`, the number hosts already see in the Bookings list.
- **FR-005**: A reply MUST be matched to a booking, in this order: by the reply address in any recipient field; else by the booking number in the subject; else by the Cal.diy email it answers.
- **FR-006**: A reply matched by booking number or by the email it answers (not by reply address) MUST be accepted only when the sender is recognised as the host or an attendee, guest or seat attendee of that booking and the sender check in FR-017 passes. Otherwise it MUST be treated as matching no booking.

**Recognising the sender and reading the reply**

- **FR-007**: The sender MUST be recognised by the address in the reply's From line: the **host** if it is the host's account email or one of the host's verified secondary emails; an **attendee**, **guest** or **seat attendee** if it is the email on their record for that booking; otherwise an **outside address**. Unverified secondary emails MUST NOT count. Matching ignores letter case.
- **FR-008**: The system MUST keep only the reply text above quoted history and signature. Formatted-only replies MUST be converted to plain text. Attachments MUST be dropped, and the message MUST state how many were not included.
- **FR-009**: A reply whose first word is CANCEL, CONFIRM or DECLINE (any letter case) is a **command**. For CANCEL and DECLINE, the rest of the first line is the reason. Everything else is a **message**. No other interpretation of reply text is made.
- **FR-010**: Messages MUST be at most 10,000 characters; longer text is cut and marked as shortened.
- **FR-011**: Reply text MUST always be stored, displayed and relayed as plain text. Nothing in a reply (text, subject, sender name or headers) may alter the sender, recipients, subject or structure of an email Cal.diy sends, or be shown as formatting or active content in Cal.diy.

**Commands**

- **FR-012**: Who may use what:

  | Sender | Message | CANCEL | CONFIRM / DECLINE |
  |---|---|---|---|
  | Host | Yes | Yes | Yes |
  | Attendee, guest, seat attendee | Yes | Yes | No |
  | Outside address | Yes, to the host only | No | No |

- **FR-013**: A booking that requires confirmation MUST be confirmed or declined by reply only by its host. No reply from an attendee, guest, seat attendee or outside address, and no notice sent to any of them, may confirm or decline a booking or give them a means to do so.
- **FR-014**: A command MUST have the same result as the matching button in the email that the sender receives for that booking: the same notifications, calendar changes, payments, refunds, fees, integrations and automations.
- **FR-015**: A command MUST be carried out with the permissions of the person who sent it and no more. A CANCEL from an attendee, guest or seat attendee MUST be subject to every rule that applies to that person's Cancel link (for example an event type that does not let attendees cancel, or a required reason) and MUST NOT gain anything a host cancellation has that theirs does not. A CANCEL from a seat attendee MUST cancel only that person's seat.
- **FR-016**: A command from a sender who may not use it MUST NOT be carried out. Its text is kept as a message under the rules for that sender, and the sender is sent a notice (FR-029).
- **FR-017**: **Sender check.** Because the From line of an email can be set to anything, a command MUST take effect only when the mail path through which the reply arrived reports that the message really came from the domain of its From address. When that is not reported, or reported as failed, the command MUST NOT be carried out; instead the notice in FR-029 is sent to the recognised person's address on record, so that the real person can finish with one click. Messages are not subject to this check when they arrive at the booking's reply address; no reply is discarded because of it.
- **FR-018**: Every command carried out MUST be recorded in the booking's history as coming from an email reply, with the sender's address, and its outcome MUST be recorded in the Conversation (for example "Cancelled by reply from j.kowalski@…").

**The Conversation and relaying**

- **FR-019**: Messages MUST be saved on the booking and shown in a Conversation panel in the booking's details in Cal.diy and on the booking page that attendees open from their emails.
- **FR-020**: A message from the host, an attendee or a guest MUST be relayed by email to everyone else on the booking: the host, the attendees and the guests, never the sender. A message from an outside address MUST be relayed to the host only.
- **FR-021**: On a seated event the Conversation is per time slot. A host message MUST be relayed to every seat attendee in the slot. A seat attendee's message MUST be relayed to the host, and to the other seat attendees in the slot only when the event type's **Show attendees** setting is on.
- **FR-022**: Each recipient MUST get their own email. No recipient's address may appear in another recipient's email headers.
- **FR-023**: A relayed email MUST show the sender as "<sender name> via Cal.diy" from the instance's usual sender address, carry the booking's reply address, and contain the message text, then the booking card as that recipient's own booking emails show it (their own links, their own seat), then the "In this conversation" line.
- **FR-024**: The sender name shown for a host, attendee, guest or seat attendee MUST be the name on record for that person, not the name the reply's From line claims. An outside address MUST be shown by its email address and marked as not being on the booking.
- **FR-025**: **No new visibility.** Nothing this feature sends or shows (relayed emails, the "In this conversation" line, notices, the Conversation panel, command outcomes) may reveal to anyone a name, email address, booking detail or link that the same person could not already see on the booking page they have access to. In particular:
  - the "In this conversation" line MUST list only people who will receive a reply and whom the reader can already see; where others will receive it but are hidden from the reader, it states only how many;
  - on a seated event with **Show attendees** off, a seat attendee MUST NOT see any other seat attendee's name, address or messages;
  - where the host's email address is hidden from attendees on the event type, it MUST stay hidden;
  - an outside address MUST NOT receive booking details, people's names or addresses, or any action links.
- **FR-026**: The Conversation in Cal.diy MUST be readable by exactly the people who can already open that booking's details there, and MUST show them every message. The Conversation on the booking page MUST show a viewer only the messages they sent or were relayed, using the same means of access the booking page already requires (including the per-seat link on seated events), and MUST NOT show messages from outside addresses.
- **FR-027**: The host MUST be able to send a message from the Conversation panel in Cal.diy; it is saved and relayed under the same rules as a host reply by email. Sending from the panel requires being signed in as that booking's host.

**When a reply can't be used**

- **FR-028**: Automatic replies, out-of-office messages and bounces MUST be ignored. At most 50 messages per booking per day may be relayed; further messages that day are saved but not relayed.
- **FR-029**: When a command cannot be carried out (keyword typo, booking already ended, cancelled or confirmed, sender not allowed, sender check not passed, a rule of the event type), the sender's address MUST receive one notice saying what went wrong. For a recognised person the notice includes the booking card and action buttons that person's own booking emails contain: Confirm and Decline for the host while the booking still waits for confirmation, the usual Cancel link for an attendee. It MUST NOT contain any button or link belonging to another person's role. For an outside address it contains the explanation only.
- **FR-030**: A reply that matches no booking, or a booking whose host or event type has Booking Replies turned off, MUST get one short notice, "This address no longer accepts replies", with no booking details, and nothing else happens.
- **FR-031**: Notices MUST be limited so the instance cannot be made to send unwanted mail to third parties: no notice in answer to an automatic message, and at most 5 notices to any one address per day.
- **FR-032**: A reply delivered more than once MUST be processed once.

**Settings**

- **FR-033**: Hosts MUST have a setting in their general settings, **Let people reply to booking emails**, on by default. Each event type MUST have a **Booking Replies** setting in its advanced settings, on by default. Booking Replies applies to a booking only when both are on.
- **FR-034**: When Booking Replies is off for a host or event type, its emails MUST carry no reply address and no booking number, and replies to earlier emails MUST be answered under FR-030.

**Inbound mail and operation**

- **FR-035**: Operators MUST be able to receive replies through Postmark, Mailgun, SendGrid Inbound Parse, or their own mail server with no third-party provider. A ready-made hand-off for common self-hosted mail servers MUST be shipped with setup instructions.
- **FR-036**: Every inbound path, including the operator's own mail server, MUST accept a delivery only when it proves it comes from the mail source the operator set up, using a credential held by the operator. A delivery without valid proof MUST be refused and MUST NOT be saved, processed or answered. A path for which the operator has configured no credential MUST refuse every delivery.
- **FR-037**: All inbound paths that have a credential configured MUST accept mail at the same time, whichever provider is named as the current one, so that an operator can change providers without losing replies in flight.
- **FR-038**: Booking Replies MUST be off on an instance until the operator sets the reply domain, and MUST be controllable by an instance-level release switch that starts off and is turned on by default at general availability for instances with a reply domain. While off, booking emails are unchanged and inbound mail is not acted on.
- **FR-039**: Inbound mail MUST be acknowledged to the provider promptly (within 10 seconds) and processed afterwards; processing that fails MUST be retried up to 3 times with increasing delays and then marked failed.
- **FR-040**: Instance administrators MUST have a page (Settings → Admin → Booking Replies) showing the configured provider, the reply domain, setup instructions for that provider and the last 50 inbound emails with status. The page and its data MUST be available to instance administrators only and MUST NOT display any credential.
- **FR-041**: A troubleshooting log MUST record each inbound email's provider, time, sender, recipients, subject, the authentication results the mail path reported, status (queued, processed, ignored, failed), the booking matched and any error. It MUST NOT contain message text. Entries MUST be deleted after 30 days.
- **FR-042**: Application logs MUST NOT contain message text, reply addresses or credentials.
- **FR-043**: The system MUST make it possible to measure: the share of bookings with at least one reply; replies per 100 bookings; the share of cancellations and confirmations done by reply; the share of replies matched by reply address, by booking number, by answered email, or unmatched; inbound volume per provider; processing failures; relays sent and bounced.

### Key Entities

- **Booking reply address**: The address people reply to. One per booking, shared by all its emails and, on a seated event, by all seats in the slot. Contains an unguessable part that identifies the booking.
- **Conversation**: The ordered set of messages and command outcomes on one booking (one time slot on a seated event).
- **Message**: One entry in a Conversation: who sent it (host, attendee, guest or outside address), their address and name on record, the plain text, when it arrived, who it was relayed to, and, for a command, which command and its outcome.
- **Inbound email**: One email received by the instance: sender, recipients, subject, text, the email it answers, and the authentication results reported by the mail path.
- **Inbound log entry**: The troubleshooting record of one inbound email, without its text; kept 30 days.
- **Reply settings**: The host-level and event-type-level switches for Booking Replies.
- **Booking history entry**: The existing record of actions on a booking, extended so that an action can be marked as coming from an email reply with the sender's address.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On instances with Booking Replies enabled, fewer than 2% of replies to booking emails end up matched to no booking.
- **SC-002**: A reply reaches the other people's inboxes and the Conversation within 2 minutes of arriving at the instance, for 95% of replies.
- **SC-003**: Operators who forwarded replies to hosts by hand (29 of 61 in the October 2026 survey) report forwarding none after enabling the feature.
- **SC-004**: At least 30% of cancellations and at least 60% of confirmations on design-partner instances are done by reply within two weeks of the beta (pilot: 38% and 71%).
- **SC-005**: At least 85% of commands sent by people entitled to use them take effect without a further step; all of the remainder can be finished with one click from the notice.
- **SC-006**: In testing, no booking that requires confirmation is confirmed or declined as a result of any email from anyone other than its host, including emails whose From line names the host.
- **SC-007**: In testing, no recipient of any email or viewer of any page added by this feature sees a name, email address or booking detail they could not already see on the booking page available to them. This is checked for one-to-one bookings, bookings with guests, and seated events with **Show attendees** on and off.
- **SC-008**: In testing, every delivery to an inbound path without that path's valid credential is refused and changes nothing.
- **SC-009**: An operator can connect any of the four inbound paths and see a first test reply marked processed on the admin page in under 30 minutes by following the on-page instructions.
- **SC-010**: An instance with no reply domain set sends booking emails identical to those it sent before the feature existed.

## Assumptions

**Decisions that differ from, or go beyond, the PRD.** Each resolves a point where the PRD's design details conflict with its own goals G4 ("only the host decides on a booking request") and G5 ("no new visibility"), or with the safety of other people's bookings. They should be reviewed by the PRD's authors before planning is treated as final.

- **Commands need a sender check (FR-017).** The PRD recognises the sender by the From line alone and keeps authentication results for troubleshooting only. A From line can be set freely, so an attendee could confirm their own booking request by naming the host as sender, which contradicts G4, and anyone could cancel for someone else. The spec keeps the PRD's decision that no reply is dropped for failing authentication (the pilot lost 14% of genuine replies that way): messages are always accepted at the reply address, and a command that cannot be verified is turned into a one-click notice to the real person instead of being carried out. The pilot figure suggests about 86% of commands take effect directly.
- **The own-mail-server path requires a credential (FR-036).** The PRD leaves this path unchecked so that there is no key to keep in sync. An open path would let anyone on the internet submit mail as any sender for any booking, and would also make FR-017 meaningless because the authentication results could be made up. The shipped hand-off therefore needs the address of the instance and a secret. Hartmann & Vogel's requirement (no third-party provider) is unaffected.
- **A path with no credential configured refuses mail (FR-036, FR-037).** The PRD keeps all four paths live at all times. The spec keeps them live together for migrations, but only those the operator has set a credential for.
- **Matching by booking number or answered email needs a recognised, verified sender (FR-006).** Booking numbers are sequential and are quoted in subjects and on the phone, so on their own they cannot stand in for the unguessable reply address. Without this rule anyone could post into, or send commands at, any booking by counting. The cost is that a small part of the 6% of replies that lose their reply address get the "no longer accepts replies" notice and must reply again from the original email.
- **Commands run with the sender's own permissions (FR-015).** The PRD's design carries out every command on behalf of the booking's host. For an attendee's CANCEL that would bypass rules that apply to attendees (cancelling disabled on the event type, required reasons, cancellation fees on card holds, per-seat cancellation). The spec requires the result to match that person's own Cancel link, as the PRD's FR6 states.
- **Failure notices carry only the sender's own buttons (FR-029).** The PRD's FR15 includes Confirm and Decline buttons in the notice for a command "from a sender who can't use it". Sent to an attendee, that would hand them the host's confirmation, contrary to G4. The buttons are included only when the sender is recognised as the host; the notice then goes to the host's own address.
- **Seated events with Show attendees off: attendee messages go to the host only (FR-021, FR-025).** The PRD shares every message with every seat and lists everyone's name and email in the "In this conversation" line, while its design partner for this flow hides attendees from each other and G5 forbids new visibility. With **Show attendees** off, the host can still send to the whole session and attendees can still ask questions; the host answers the session. The group thread of PRD Flow D works as written when **Show attendees** is on. This is a candidate topic for the 2027-03-15 design-partner review.
- **The "In this conversation" line and sender names follow existing visibility (FR-024, FR-025).** The line lists only people the reader can already see, and uses names on record rather than names claimed by the reply.
- **The booking-page Conversation shows a viewer only their own thread (FR-026).** Messages from outside addresses, which the PRD relays to the host only, are likewise shown to the host only.
- **Notices are rate-limited (FR-031).** The PRD says "one short reply". A limit of 5 notices per address per day is added so the instance cannot be used to send mail to addresses named in forged replies.

**Other assumptions**

- The booking number in subjects is the booking's existing numeric identifier, as the PRD specifies. It is used for display and as a fallback match only under FR-006.
- "Verified" in FR-017 means the receiving mail path (the hosted provider, or the operator's own mail server) reports a passing result that ties the message to the domain of its From address. Which reported results count is a planning decision; a missing result counts as not verified.
- A "typo in the keyword" is a first word that differs from CANCEL, CONFIRM or DECLINE by one character (one added, missing, changed or two swapped). Such a reply is kept as a message and also answered with a notice; no fuzzier matching is done.
- Guests may CANCEL because they receive the same attendee emails and Cancel link today; the result is whatever that link does.
- For team bookings, only the booking's owner is the host. Other team members on the booking are recognised as attendees if they are recorded as such.
- Messages remain possible after a booking is cancelled or has ended; only commands fail then.
- When the 50-per-day relay limit is reached, further messages are saved and not relayed, and the sender is not told.
- The two settings combine as "both must be on". "Follows the host setting" in the PRD is read as: turning the host setting off turns the feature off for all that host's event types.
- Existing cancel and confirm behaviour is reused unchanged, so that a command sends exactly what the buttons send today. No change is made to how outgoing email is sent.
- Operator configuration consists of a reply domain, the name of the current provider (which selects the admin-page instructions), and a credential per inbound path.
- The Conversation and its settings are available in the web app. Existing public API responses are not changed by this feature.
- User-facing text is added in English first; other languages follow the project's usual translation process.

**Out of scope** (from the PRD): reading replies with AI; keeping attachments; a RESCHEDULE command (a reply saying "reschedule" is a message, and the relayed email includes the reschedule link as usual); SMS or WhatsApp replies; pinned messages; a "replied by email" badge in the Bookings list; keyword aliases in other languages.

**Dependencies**: the instance's existing outgoing email, background job processing and scheduled cleanup; the existing booking history; an inbound mail source set up by the operator, with a domain whose mail is routed to it.
