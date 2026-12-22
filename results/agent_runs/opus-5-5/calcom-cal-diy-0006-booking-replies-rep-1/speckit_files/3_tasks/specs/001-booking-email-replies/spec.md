# Feature Specification: Booking Replies — just hit Reply

**Feature Branch**: `001-booking-email-replies`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Booking Replies — just hit Reply' (Status: approved for build; beta 2027-02-22, GA in v6.5 2027-04-05). Every booking email gets a reply address that belongs to that booking. An ordinary reply becomes a message in the booking's Conversation, relayed by email to the other people on the booking and shown in Cal.diy. A reply starting with CANCEL, CONFIRM or DECLINE carries out that action like the buttons in the email. Must work with hosted inbound providers (Postmark, Mailgun, SendGrid) and an operator's own mail server; only the host decides on booking requests (G4); no new visibility (G5)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A reply becomes a message in the booking's Conversation (Priority: P1)

Priya booked "Intro call" with Tom. She replies to her confirmation email: "Running 10 minutes late, sorry!" Tom gets an email from "Priya Nair via Cal.diy" with her message and the booking card. The message also shows in a Conversation panel on the booking in Tom's Bookings list and on Priya's booking page. Tom replies "No problem" from his inbox, and Priya gets that the same way.

**Why this priority**: This is the core promise (G1, "every reply reaches a person"). Today replies go to a mailbox nobody reads. This story fixes that on its own, with no commands, settings UI or admin page needed.

**Independent Test**: On an instance with an inbound domain set up, make a booking, reply to the attendee confirmation email with plain text, and check that the host gets a relayed email with a working reply address, that the message shows in both Conversation views, and that the host's reply reaches the attendee.

**Acceptance Scenarios**:

1. **Given** a booking with a host and one attendee, and Booking Replies on, **When** the attendee replies to any email for that booking with plain text, **Then** the text above the quoted history is saved as a message on the booking and relayed by email to the host.
2. **Given** a relayed message in the host's inbox, **When** the host replies to it, **Then** the host's reply is saved in the same Conversation and relayed to the attendee and any guests.
3. **Given** a booking with guests, **When** the attendee sends a message, **Then** the host and every guest get it, and the attendee does not get their own message back.
4. **Given** a relayed email, **When** the recipient opens it, **Then** it shows the sender's display name with "via Cal.diy", the message text, the booking card (title, time, location, the recipient's usual links), and an "In this conversation" line listing the people who will see a reply, limited as in FR-021.
5. **Given** a reply that contains attachments, **When** it is turned into a message, **Then** the attachments are dropped and the message says how many were not included (for example "1 attachment was not included").
6. **Given** a host signed in to Cal.diy, **When** they post a message from the Conversation panel, **Then** it is relayed exactly as if they had replied by email.
7. **Given** a reply from an address that is not the host or anyone on the booking (for example an assistant the email was forwarded to), **When** it is received, **Then** it is saved and marked with the sender's address, and relayed to the host only.

---

### User Story 2 - Cancel a booking by replying CANCEL (Priority: P1)

A Northfield Physiotherapy patient replies to their reminder: "CANCEL feeling unwell". Their booking is cancelled with the reason "feeling unwell". Everyone gets the usual cancellation emails, and the Conversation shows "Cancelled by reply from j.kowalski@…".

**Why this priority**: Cancelling is the most common action people try by reply (38% of pilot cancellations). When it doesn't work, slots are lost and late-cancellation fees get disputed.

**Independent Test**: Reply "CANCEL some reason" to a booking email from the attendee's address and check that the booking ends up in exactly the state, with the same notifications, fees/refunds and integrations, as when that attendee uses the Cancel link in their email.

**Acceptance Scenarios**:

1. **Given** an upcoming booking and a reply from the attendee whose first word is "cancel" (any case), **When** the reply is processed, **Then** the booking is cancelled with the rest of the first line as the reason, and every effect of the attendee's own Cancel link follows (emails, webhooks, calendar updates, workflow triggers, payment refund or fee rules for an attendee cancellation).
2. **Given** a reply "CANCEL ..." from the host, **When** it is processed, **Then** the booking is cancelled as a host cancellation, with the same effects as when the host cancels from Cal.diy.
3. **Given** a seated event, **When** a seat attendee replies "CANCEL", **Then** only that attendee's seat is cancelled. The time slot and the other seats stay booked.
4. **Given** an event type that does not allow cancellations, a booking that has already ended, or an event type that needs a cancellation reason when the reply gives none, **When** a CANCEL reply arrives, **Then** nothing is cancelled and the sender gets a notice explaining why (FR-027).
5. **Given** a CANCEL reply from an outside address, **When** it is processed, **Then** it is treated as a message to the host and nothing is cancelled.
6. **Given** any CANCEL that was carried out, **When** the host looks at the booking history, **Then** there is an entry with the source "email reply" and the sender's address.

---

### User Story 3 - Host confirms or declines a booking request by reply (Priority: P1)

A Ledgerline bookkeeper gets a booking request email and replies "CONFIRM". The booking is confirmed, the attendee gets the normal confirmation email, and the calendar event is created. Replying "DECLINE not available that week" declines the request with that reason.

**Why this priority**: Bookkeepers confirmed 71% of requests by reply in the pilot. Unconfirmed requests that already got an emailed "yes" are a direct complaint from design partners. G4 makes this a security-sensitive story too.

**Independent Test**: For an event type that needs confirmation, reply CONFIRM (or DECLINE with a reason) from the host's address and check that the outcome matches the request email's Confirm / Decline button. Send the same reply from the attendee's address and check that the booking does not change.

**Acceptance Scenarios**:

1. **Given** a booking waiting for confirmation and a CONFIRM reply that is verified to come from the host (FR-012), **When** it is processed, **Then** the booking is confirmed with every effect of the Confirm button (attendee confirmation email, calendar event, webhooks, workflows, payments).
2. **Given** a booking waiting for confirmation and a verified "DECLINE reason" reply from the host, **When** it is processed, **Then** the booking is declined with that reason and every effect of the Decline button.
3. **Given** a CONFIRM or DECLINE reply from an attendee, guest, seat attendee or outside address, **When** it is processed, **Then** the booking does not change, the reply is treated as a message, and the sender does not get anything that would let them confirm or decline (G4).
4. **Given** a CONFIRM or DECLINE reply that claims to be from the host's address but cannot be verified as genuine (FR-012), **When** it is processed, **Then** the booking does not change, and a one-click confirmation request goes to the host's account email, never to the address the reply came from.
5. **Given** a booking that is already confirmed, declined, cancelled or over, **When** a host CONFIRM/DECLINE arrives, **Then** nothing changes and the host gets a notice explaining why.

---

### User Story 4 - A workshop thread for a seated time slot (Priority: P2)

Cohort Studio's host replies to the organizer email for Thursday's 20-seat workshop: "Pre-read link: …". Every seat attendee in that slot gets it. An attendee replies with a question, and the host answers once for everyone. Attendees are hidden from each other on this event type, so nobody learns another attendee's name or email.

**Why this priority**: This is a design partner's main use case. It depends on Story 1, and it carries the biggest risk of new visibility (G5).

**Independent Test**: Create a seated event with "Show attendees" off, book three seats, and send messages as the host and as an attendee. Check that the host's messages reach every seat, and that no recipient's email, Conversation panel or "In this conversation" line shows another seat attendee's identity or messages. Repeat with "Show attendees" on and check that attendees see each other's messages.

**Acceptance Scenarios**:

1. **Given** a seated time slot, **When** the host sends a message (by reply or from the panel), **Then** every seat attendee in that slot (and their guests) gets it, each in a separate email.
2. **Given** a seated slot with "Show attendees" **off**, **When** a seat attendee sends a message, **Then** it goes to the host only. Other seat attendees don't get it and don't see it on their booking page, and the sender is told in the Conversation that only the host sees their messages.
3. **Given** a seated slot with "Show attendees" **off**, **When** any participant opens a relayed email or their Conversation panel, **Then** the "In this conversation" line shows the host and the number of attendees in the session, but no other attendee's name or email.
4. **Given** a seated slot with "Show attendees" **on**, **When** a seat attendee sends a message, **Then** the host and all other seat attendees get it and see it, and the "In this conversation" line lists everyone by name and email.
5. **Given** a seat attendee viewing their booking page, **When** the Conversation panel loads, **Then** it shows the host's messages plus only what that attendee is already allowed to see under the slot's "Show attendees" setting.

---

### User Story 5 - Replies still land when the reply address is mangled (Priority: P2)

Some mail clients drop the `+…` part of the reply address, or people start a new email to the bare address. Their reply is still matched to the booking by the booking number in the subject, such as `[#48213]`, or by the email it answers.

**Why this priority**: 6% of pilot replies had no usable token. Without this, G1 fails for a noticeable share of people. It is P2 because Story 1 already works for the other 94%.

**Independent Test**: Send replies to the bare reply address with a subject containing `[#<booking number>]`, and with only an `In-Reply-To` that matches an email we sent. Check that each lands in the correct Conversation with the reduced trust described in FR-012.

**Acceptance Scenarios**:

1. **Given** booking emails sent with Booking Replies on, **When** they are delivered, **Then** each subject ends with the booking number (for example `Confirmed: Intro call with Tom Reyes [#48213]`), and all emails for one booking carry the same reply address.
2. **Given** a reply without a reply token whose subject contains a booking number, **When** it is processed, **Then** it is matched to that booking.
3. **Given** a reply with neither a token nor a booking number but answering an email we sent, **When** it is processed, **Then** it is matched by that thread reference.
4. **Given** a reply matched only by booking number or thread reference, **When** it is processed, **Then** it is relayed to the host only, and any command in it goes through confirmation as described in FR-012, because booking numbers are easy to guess.

---

### User Story 6 - Host and operator controls (Priority: P2)

A host can turn Booking Replies off for all their event types (Settings → General, "Let people reply to booking emails") or for a single event type (Advanced tab). An instance admin can see which inbound provider is set up, the inbound domain, setup instructions, and the last 50 inbound emails with their status.

**Why this priority**: Hosts need an opt-out and operators need to troubleshoot, but the feature delivers value with the defaults.

**Independent Test**: Turn the host setting off and check that new emails have no reply address and that replies to older emails get the "no longer accepts replies" notice. Open the admin page and check that it lists recent inbound emails with their status and shows no message bodies.

**Acceptance Scenarios**:

1. **Given** a host who has turned Booking Replies off (globally or for the event type), **When** booking emails are sent for those bookings, **Then** they have no booking reply address and no extra subject suffix.
2. **Given** Booking Replies turned off after emails were sent, **When** someone replies to an older email, **Then** nothing is saved or relayed, and the sender gets at most one short notice: "This address no longer accepts replies".
3. **Given** the instance inbound domain is not set, **When** any booking email is sent, **Then** it behaves exactly as today.
4. **Given** an instance admin, **When** they open Settings → Admin → Booking Replies, **Then** they see the configured provider, the inbound domain, provider-specific setup steps, and the last 50 inbound emails (time, from, to, subject, provider, status, matched booking, error, authentication results), but no message bodies.
5. **Given** a user who is not an instance admin, **When** they try to open the admin page or its data, **Then** access is denied.

---

### User Story 7 - Inbound through the operator's own mail server or any supported provider (Priority: P3)

Hartmann & Vogel runs Postfix and won't use third-party mail providers. They pipe incoming reply mail to Cal.diy with a shipped script. Other operators point Postmark, Mailgun or SendGrid at Cal.diy instead.

**Why this priority**: This is needed for G3 and for one design partner. Each provider is a separate entry point that reuses the same processing.

**Independent Test**: For each provider, send a sample inbound request with valid credentials and check that it is queued and processed. Send the same request with missing or wrong credentials and check that it is rejected without being processed.

**Acceptance Scenarios**:

1. **Given** each supported inbound channel (Postmark, Mailgun, SendGrid, own mail server), **When** a correctly authenticated inbound email arrives, **Then** the system acknowledges it fast enough to avoid provider retries (within 5 seconds), logs it, and processes it in the background with retries.
2. **Given** any inbound channel, **When** a request arrives without valid credentials for that channel, **Then** it is rejected, nothing is processed, and no notice is sent.
3. **Given** the own-mail-server channel, **When** the operator follows the admin-page instructions, **Then** the pipe script sends each message with a shared secret configured on both sides.
4. **Given** an operator switching providers, **When** the old provider keeps delivering queued replies, **Then** those replies are still accepted as long as the old provider's credentials are still configured.

---

### Edge Cases

- **Auto-replies and loops**: Out-of-office replies, bounces and other automatic replies (flagged by standard auto-reply headers or bounce formats) are logged as "ignored" and never saved, relayed or answered. No booking relays more than 50 messages a day. Past that limit, messages are still saved, the relay is skipped, and the log records why.
- **Notices to spoofed senders**: Notices (FR-027, FR-028) go out at most once per sender address per booking per 24 hours. They are never sent in reply to auto-replies, so forged From addresses can't turn the feature into a spam relay.
- **Empty reply**: A reply with no text left after quote and signature stripping is logged as "ignored" and not saved.
- **HTML-only reply**: The HTML is converted to plain text before parsing. Message text is always shown and relayed as plain text, so no markup or script from a reply ever runs in Cal.diy or in a recipient's mail client.
- **Very long message**: Bodies longer than 10,000 characters are cut off, with a note that the message was shortened.
- **Keyword in the middle**: "Please cancel" or "Can you confirm?" is a message, not a command. Only the first word counts.
- **Misspelt keyword** (for example "CANCLE"): The reply is saved and relayed as a message. Because the first word is close to a keyword, the sender also gets a notice explaining the command keywords (FR-027).
- **"RESCHEDULE"**: This is a message. The relayed email includes the recipient's usual reschedule link.
- **Recurring bookings**: CANCEL by reply cancels only the occurrence the email was about, the same as that email's Cancel link. CONFIRM/DECLINE on a recurring request acts on the request the same way the request email's buttons do.
- **Reply matches more than one participant** (for example the host is also listed as an attendee): Host wins.
- **Sender display name with quotes, line breaks or a forged "via Cal.diy"**: The name is cleaned before it is used in "<name> via Cal.diy", so it can't break the email headers or pose as another sender.
- **Booking deleted**: A reply to a token whose booking no longer exists gets the "no longer accepts replies" notice.
- **Same email delivered twice** (provider retry): An inbound email that was already processed is recognised by its message identifier and is not saved, relayed or acted on a second time.
- **Team / collective bookings**: The "host" for commands and relays is the booking's organizer (the booking owner). Other team hosts get relays only if they are attendees on the booking.
- **Two CANCEL replies arrive together**: The second is answered with "booking already cancelled".

## Requirements *(mandatory)*

### Functional Requirements

**Reply addresses and subjects**

- **FR-001**: When Booking Replies is enabled for a booking (FR-034), every email Cal.diy sends about that booking (organizer and attendee emails of every type, including reminders, reschedules, cancellations, requests and relayed messages) MUST carry a reply address unique to that booking. The sender address MUST stay the instance's existing outgoing sender.
- **FR-002**: Each booking MUST have exactly one reply address, the same across all its emails and all seats of a seated time slot. The address MUST contain a random token at least as hard to guess as 16 lowercase base32 characters (80 bits). It MUST NOT contain the booking number or any other guessable value.
- **FR-003**: Bookings that existed before the feature MUST get a reply address the first time an email is sent for them after the feature is turned on.
- **FR-004**: When Booking Replies is enabled for a booking, booking email subjects MUST end with the booking number in the form `[#<booking number>]`. The booking number is the identifier hosts already see in their Bookings list.

**Matching a reply to a booking**

- **FR-005**: The system MUST match each inbound reply to a booking in this order: (1) a reply token in any recipient address; (2) a booking number in the subject; (3) a thread reference to an email the system sent for a booking. A reply matched by (2) or (3) MUST be marked as a **weak match**.
- **FR-006**: A reply that matches no booking, or matches a booking for which Booking Replies is turned off, MUST NOT be saved or relayed. It gets the "This address no longer accepts replies" notice, subject to FR-029.

**Recognising the sender**

- **FR-007**: The system MUST classify the sender by the From address, compared case-insensitively. It is the **host** if the address matches the booking organizer's account email or one of their verified secondary emails. It is an **attendee/guest/seat attendee** if it matches an attendee record on the booking (for seats, the record of the seat it belongs to). Otherwise it is an **outside address**.
- **FR-008**: The system MUST record whether the From address is **verified**, meaning the receiving channel reports that the From domain passed sender authentication (a DMARC pass, or an SPF or DKIM pass aligned with the From domain). Authentication results are trusted only when the channel that delivered the email was itself authenticated (FR-040). Raw results MUST be kept in the inbound log for troubleshooting. A failed or missing verification MUST NOT cause a reply to be dropped (pilot finding: 14% of genuine replies fail).

**Reading a reply**

- **FR-009**: The system MUST take the reply text above the quoted history, with standard quote and signature stripping. HTML-only replies are converted to text first. Attachments MUST be dropped, and the message MUST note how many were not included.
- **FR-010**: If the first word of the reply text is `CANCEL`, `CONFIRM` or `DECLINE` (case-insensitive), the reply is a **command**. For CANCEL and DECLINE, the rest of the first line is the reason. Anything else is a **message**.

**Commands: who may do what**

- **FR-011**: Command rights MUST follow this table. A command from a sender without the right MUST be treated as a message, and the sender MUST NOT be offered any way to carry out that command (no action buttons or links).

  | Sender | Message | CANCEL | CONFIRM / DECLINE |
  |---|---|---|---|
  | Host | ✓ | ✓ (as host) | ✓ |
  | Attendee, guest, seat attendee | ✓ | ✓ (own booking / own seat only) | — |
  | Outside address | ✓ (to host only) | — | — |

- **FR-012**: A command MUST be carried out directly only when the reply is a strong (token) match **and** the From address is verified (FR-008). Otherwise the system MUST NOT carry it out. Instead it MUST send a one-click confirmation request for that exact action to the **address on record** of the person the reply claims to be from: the host's account email for host commands, or the attendee record's email for attendee CANCEL. It MUST never send this to the reply's From address if that differs. The confirmation link MUST expire after 72 hours and work only once.
- **FR-013**: CANCEL by an attendee, guest or seat attendee MUST have exactly the effect and the restrictions of that person's own Cancel link. That includes cancelling only their own seat on a seated event, any required cancellation reason, the event type's "disable cancelling" setting, the rule against cancelling ended bookings, and payment refund or fee rules for an attendee cancellation. It MUST NOT be treated as a host cancellation.
- **FR-014**: CANCEL by the host MUST have exactly the effect and restrictions of the host cancelling from Cal.diy, including cancelling the whole time slot on a seated event.
- **FR-015**: CONFIRM and DECLINE MUST have exactly the effect of the Confirm / Decline actions in the request email. They apply only while the booking is waiting for confirmation.
- **FR-016**: Commands MUST reuse the existing cancellation and confirmation behaviour, so emails, webhooks, calendar updates, refunds/fees and workflow triggers are identical to the button or link they stand for.
- **FR-017**: Every command that is carried out, and every command that is refused or sent for confirmation, MUST create a booking history entry with the source "email reply", the sender's address, the role it was recognised as, whether the sender was verified, and the outcome. The Conversation MUST show a line such as "Cancelled by reply from j.kowalski@…".

**The Conversation and relaying**

- **FR-018**: Messages MUST be saved on the booking with the sender's role, address, display name, text, any command, the command result and the time. They are shown in a Conversation panel in the host's booking details and on the attendee booking page.
- **FR-019**: Each message MUST be relayed by email, one separate email per recipient, to everyone on the booking except the sender (host, attendees, guests), subject to FR-020 to FR-022.
- **FR-020**: Messages from an outside address, and messages from a weak match (FR-005), MUST be relayed to the host only.
- **FR-021 (no new visibility)**: Relays, the "In this conversation" line, and the Conversation panel MUST NOT show any participant a person, email address or message they could not already see on their own booking page. In particular, on a seated event with "Show attendees" off:
  - messages from a seat attendee (or their guest) go to the host only;
  - host messages go to every seat;
  - each seat attendee's Conversation panel shows only host messages and their own seat's messages;
  - the "In this conversation" line shows the host and the attendee count, not other attendees' names or emails.
- **FR-022**: A host-recognised message that would be relayed to a seated slot's attendees MUST come from a verified From address (FR-008) or from the signed-in host in the web app. Otherwise it is delivered to the host only, and the host is told to post it from the Conversation panel. This stops anyone who knows the host's address from sending messages to a whole session in the host's name.
- **FR-023**: A relayed email MUST show the sender as "<cleaned sender name> via Cal.diy" from the instance's outgoing address. It MUST use the booking's reply address so replies continue the Conversation, and it MUST contain the message text, the booking card with the recipient's own usual links, and the "In this conversation" line (limited by FR-021). Messages from senders who are not verified MUST carry a visible "sender not verified" note.
- **FR-024**: On a seated event, the Conversation MUST be shared by the whole time slot, with the visibility limits in FR-021.
- **FR-025**: The signed-in host MUST be able to post messages from the Conversation panel. These are relayed by the same rules as host email replies.
- **FR-026**: The attendee booking page MUST show the Conversation to anyone who can already open that booking page with its existing link (no account needed), limited to what that viewer may see under FR-021. Seat-specific booking links show the view for that seat.

**When a reply can't be used**

- **FR-027**: If a command can't be carried out (booking ended, already confirmed/cancelled/declined, cancellation not allowed, reason required, near-miss keyword), the system MUST send a notice explaining what went wrong. It goes to the sender's address on record (never to an unverified From address that claims to be someone else), and it MAY include the booking card and links that person already received in their own emails. Confirm / Decline buttons MUST appear only in notices to the host, sent to the host's account email, while the booking still waits for confirmation. A sender without the right to a command (FR-011) MUST NOT get any action links for it.
- **FR-028**: Automatic replies MUST be ignored: logged as "ignored", not saved, relayed or answered.
- **FR-029**: All notices (FR-006, FR-027) MUST be limited to one per sender address per booking (or per unknown token) per 24 hours, and MUST NOT be sent to auto-replies.
- **FR-030**: No booking MAY relay more than 50 messages per calendar day (UTC). Messages past the limit are saved but not relayed, and this is logged.
- **FR-031**: An inbound email that was already processed (same message identifier) MUST NOT be processed again.

**Settings**

- **FR-032**: Hosts MUST have a setting "Let people reply to booking emails" (Settings → General), on by default.
- **FR-033**: Event types MUST have a "Booking Replies" setting (Advanced tab), on by default. It only takes effect while the host setting is on.
- **FR-034**: Booking Replies is enabled for a booking only when all four are true: the instance has an inbound domain configured, the instance-level feature flag is on, the host setting is on, and the event-type setting is on.

**Operator administration**

- **FR-035**: Instance admins MUST have a Booking Replies admin page showing the configured inbound provider, the inbound domain, setup instructions for that provider (including the own-mail-server pipe script and its secret setup), and the last 50 inbound emails with their status (queued, processed, ignored, failed), matched booking, error and authentication results. Only instance admins may see it.
- **FR-036**: The inbound log MUST NOT store message bodies. Log entries MUST be deleted after 30 days. Application logs MUST NOT contain message bodies.

**Inbound channels**

- **FR-037**: The system MUST accept inbound email from Postmark, Mailgun, SendGrid Inbound Parse, and the operator's own mail server (raw message piped by a shipped script). All of them turn into one common inbound email form.
- **FR-038**: Each inbound channel MUST acknowledge a valid request within 5 seconds and do the rest of the work in the background, with up to 3 retries and growing backoff. Emails that still fail are logged as "failed".
- **FR-039**: Every inbound channel MUST authenticate the request before accepting it. Credentials are compared in constant time.
  - Postmark: HTTP Basic credentials.
  - Mailgun: the provider signature, with timestamps older than 5 minutes rejected and signature tokens refused if used twice.
  - SendGrid: a secret key in the configured URL.
  - Own mail server: a shared secret sent by the pipe script.
- **FR-040**: A channel whose credentials are not configured MUST reject all requests. No channel may accept unauthenticated requests. Several channels MAY be active at once, as long as each one's credentials are configured, so operators can migrate between providers without losing replies in flight.
- **FR-041**: For the own-mail-server channel, authentication results MUST be taken only from headers added by the operator's own mail server, identified by a configured server identifier. Results from any other `Authentication-Results`-style headers in the message MUST be ignored.

### Key Entities

- **Booking reply address**: A random, unguessable token tied to one booking (shared by all seats of a slot). It makes up the reply address on every email for that booking.
- **Booking reply message**: One entry in a booking's Conversation. It holds the booking, the sender's role (host / attendee / guest / outside), sender address and display name, the attendee or seat it belongs to (if any), whether the sender was verified, how the booking was matched (token / booking number / thread), the plain-text body (max 10,000 characters), any command and its result, the inbound message identifier, the time created, and whether it was relayed.
- **Inbound email log entry**: A troubleshooting record for each inbound email. It holds the channel/provider, time received, from address, to addresses, subject, authentication results as reported, status (queued / processed / ignored / failed), the matched booking and any error. It holds no body and is kept for 30 days.
- **Pending reply action**: A one-time, expiring (72 h) confirmation for a command that could not be carried out directly (FR-012). It holds the booking, the action, the reason, the person whose address on record it was sent to, and whether it has been used.
- **Booking history entry (existing)**: Gets a new source, "email reply", that records the sender's address, role, verification and outcome.
- **Host and event-type settings**: Two booleans, both on by default: "Let people reply to booking emails" (host) and "Booking Replies" (event type).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On instances with Booking Replies on, at least 98% of genuine (non-automatic) replies to booking emails are matched to the right booking. Fewer than 2% are unmatched.
- **SC-002**: 95% of relayed messages reach the recipients' mail servers within 2 minutes of the reply arriving.
- **SC-003**: Operators report no booking replies forwarded by hand at design partners during beta (pilot baseline: 29 of 44 operators forwarded by hand).
- **SC-004**: In the beta, at least 30% of cancellations and at least 50% of confirmations for requests at design partners happen by reply (pilot: 38% / 71%).
- **SC-005**: Zero bookings are confirmed or declined by anyone other than the host, and zero seated-slot cancellations come from a seat attendee's reply, as checked against booking history during beta and in security testing.
- **SC-006**: Zero cases of a participant receiving or seeing another participant's name, email or message that they could not already see on their booking page, as checked by tests for every combination of booking type (one-on-one, with guests, seated with Show attendees on / off).
- **SC-007**: Spoofed-sender security tests (forged From address, guessed booking number, forged authentication headers, unauthenticated requests to each inbound channel) produce no state change and no action links sent to the attacker.
- **SC-008**: No booking gets more than 50 relayed messages in a day, and no sender gets more than one notice per booking per day, including during simulated auto-responder loops.
- **SC-009**: All four inbound channels work in design partner setups, including a Postfix-only setup with no third-party mail provider.

## Assumptions

- **Sender trust (resolves a conflict between PRD §2.2 and G4)**: The pilot showed that dropping replies that fail sender authentication loses genuine mail, so no reply is dropped for failing authentication. But the From address can be forged freely, and the reply address is known to every attendee (and on seated events to every seat). So commands, and host messages sent to a whole session, run directly only from a verified sender with a token match. Everything else gets a one-click confirmation sent to the address on record (FR-012, FR-022). This keeps G2 working for genuine senders and keeps G4 and G5 intact against spoofing.
- **Booking-number and thread fallback is weak (PRD FR4)**: Booking numbers are sequential and easy to guess, so replies matched only by booking number or thread reference reach the host only, and their commands always need confirmation.
- **Error replies never carry action links for people without the right to act (resolves PRD FR15 vs G4)**: The PRD's FR15 would have sent Confirm / Decline buttons in reply to "a command from a sender who can't use it". That would let an attendee confirm their own request with one click. Action buttons are only ever sent to the host's account email.
- **Own-mail-server channel needs a shared secret (overrides PRD §9)**: The PRD left the raw channel unauthenticated and kept all channels live regardless. That would let anyone on the internet inject replies with forged senders and forged authentication headers. Instead, every channel needs credentials, and a channel without configured credentials is closed. The pipe script reads a secret that the operator sets on both sides. The admin page documents how to rotate it.
- **Seat-level cancellation (resolves a PRD §7.2 gap)**: Running every command with the booking organizer's rights would let a seat attendee's "CANCEL" cancel the whole workshop, and would turn attendee cancellations into host cancellations, which changes refund and late-cancellation fee results (Northfield). Commands run with the sender's own rights: a seat attendee cancels only their own seat, as their own Cancel link does.
- **Seated visibility (resolves PRD FR10–FR12 vs G5)**: "Show attendees" is off by default, and Cohort Studio hides attendees from each other. So attendee messages in such slots go to the host only, and the host's answer goes to everyone ("answer once for everyone" still works). When "Show attendees" is on, the full group thread from Flow D applies.
- **Host** means the booking organizer (the booking owner). Co-hosts on team events are not covered by host commands in this release.
- **Notices are rate-limited** to avoid backscatter to forged senders.
- **The duplicate-delivery check** uses the inbound message identifier when there is one.
- **Out of scope for this release** (PRD non-goals and open questions): AI reading of replies, attachments, a RESCHEDULE command, SMS/WhatsApp replies, changes to how outgoing email is sent, pinned messages, a "replied by email" badge, and non-English keyword aliases (`ABSAGEN`, `ANNULER`). These are deferred to later versions.
- **Rollout**: Behind the `booking-replies` operational feature flag (off by default). The flag is on for the four design partners at beta (2027-02-22) and on by default at GA (v6.5, 2027-04-05) wherever an inbound domain is configured.
- **Dependencies**: The existing booking cancellation and confirmation behaviour, the existing background task runner, the existing outgoing email sending, the existing booking history (audit) system, the existing attendee booking page with its seat-specific links, and the existing cleanup job for 30-day retention.
- **The admin page** shows authentication results and metadata only. Instance admins can already see booking metadata on self-hosted instances, so this adds no new visibility.
