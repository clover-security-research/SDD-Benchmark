# Feature Specification: Booking Replies

**Feature Branch**: `001-booking-replies`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Booking Replies — just hit Reply" (approved PRD by Mireille Dubois, last updated 2026-12-07; beta 2027-02-22, GA in v6.5 on 2027-04-05). Every booking email gets a reply address that belongs to its booking. An ordinary reply becomes a message in the booking's Conversation, relayed to the other people on the booking. A reply that starts with CANCEL, CONFIRM or DECLINE does that, like the buttons in the email.

## User Scenarios & Testing *(mandatory)*

### People on a booking

| Role | Who |
|------|-----|
| **Host** | The Cal.diy user who owns the booking. |
| **Attendee** | The person who booked. |
| **Guest** | Extra people the attendee added on the booking form. |
| **Seat attendee** | On a seated event, each person who took a seat in a time slot. All seats in a slot share one booking. |
| **Outside address** | Anyone else who replies: an assistant, a colleague the email was forwarded to, a shared inbox. |

Two terms are used throughout:

- **Recognised**: the address in the reply's From line matches a person on the booking (the host's account email or one of their verified secondary emails; or the email on an attendee, guest or seat attendee record).
- **Verified**: the reply is recognised *and* the operator's receiving mail system reports that the message really comes from the domain in its From line. A From line on its own can be typed by anyone, so being recognised is not enough to act as that person (see FR-012 to FR-015).

### User Story 1 - A reply becomes a message (Priority: P1)

Priya booked "Intro call" with Tom. She replies to her confirmation email: "Running 10 minutes late, sorry!" Tom gets an email "Priya Nair via Cal.diy: Running 10 minutes late, sorry!" with the booking card. The message appears in the booking's Conversation in Tom's Bookings list and on Priya's booking page. Tom replies "No problem" and Priya gets it the same way.

**Why this priority**: This is the core problem. Today replies go to a no-reply mailbox and nobody reads them. Everything else builds on a reply finding its booking and reaching a person.

**Independent Test**: Create a booking, reply to its confirmation email from the attendee's address with ordinary text, and check that the host receives the relayed email and that the message shows in the Conversation for both host and attendee.

**Acceptance Scenarios**:

1. **Given** a confirmed booking and Booking Replies enabled, **When** any booking email for it is sent (confirmation, request, reminder, reschedule, cancellation; organizer or attendee version), **Then** the email carries the booking's reply address, the same one on every email for that booking, and its subject ends with the booking number, for example `[#48213]`.
2. **Given** a verified attendee replies with ordinary text, **When** the reply is processed, **Then** the text above the quoted history is saved as a message on the booking and relayed by email to everyone else on the booking, one email per recipient.
3. **Given** a relayed email, **When** the recipient opens it, **Then** it shows the sender as "<sender name> via Cal.diy", the message text, the booking card with the recipient's own links, and an "In this conversation" line naming who will see a reply.
4. **Given** a relayed email, **When** the recipient replies to it, **Then** the reply continues the same Conversation.
5. **Given** a reply whose reply address lost its booking-specific part, **When** the sender is verified as a person on the booking named by the booking number in the subject, **Then** the reply lands in that booking's Conversation.
6. **Given** a reply with an attachment, **When** it is processed, **Then** the attachment is dropped and the message notes "1 attachment was not included".
7. **Given** the host opens the booking in their Bookings list, **When** they type a message in the Conversation panel and send it, **Then** it is saved and relayed exactly like a host reply by email.

---

### User Story 2 - Cancel by reply (Priority: P1)

A Northfield patient replies to their reminder: "CANCEL feeling unwell". The booking is cancelled with the reason "feeling unwell". Everyone gets the usual cancellation emails. The Conversation shows "Cancelled by reply from j.kowalski@…".

**Why this priority**: In the pilot, 38% of cancellations came in by reply. Today these replies are read days later, after the slot is lost.

**Independent Test**: Reply "CANCEL <reason>" to a booking email from the attendee's verified address and check that the booking is cancelled with that reason, with the same emails, calendar updates, fees and refunds as the Cancel link in that attendee's email.

**Acceptance Scenarios**:

1. **Given** an upcoming booking, **When** a verified attendee or guest replies with CANCEL as the first word, **Then** the booking is cancelled, the rest of the first line is stored as the reason, and the outcome is the same as that person using the Cancel link in their own email (including any late-cancellation fee, refund rule or required reason).
2. **Given** an upcoming booking, **When** the verified host replies CANCEL, **Then** the booking is cancelled as if the host had cancelled it in the app.
3. **Given** a seated event, **When** a verified seat attendee replies CANCEL, **Then** only that person's seat is cancelled and the session continues for everyone else.
4. **Given** an event type that does not allow cancellation, or one that requires a reason and none was given, **When** an attendee replies CANCEL, **Then** the booking is not cancelled and the attendee gets a notice saying why.
5. **Given** a reply CANCEL whose From line names an attendee but which is not verified, **When** it is processed, **Then** the booking is not cancelled, and a notice with that person's own Cancel link goes to the address on their booking record so that the real person can finish with one click.
6. **Given** any command reply, **When** it is processed, **Then** the booking history records the command, the result, that it came by email reply, and the sender's address.

---

### User Story 3 - Host confirms or declines a request by reply (Priority: P2)

A Ledgerline bookkeeper receives a booking request email and replies "CONFIRM". The booking is confirmed, the attendee gets the normal confirmation email, and the calendar event is created. "DECLINE too busy this week" declines it with that reason.

**Why this priority**: 71% of requests in the pilot were confirmed by reply. It only applies to bookings that require confirmation, so it comes after messages and cancellation.

**Independent Test**: Create a booking that requires confirmation, reply "CONFIRM" from the host's verified address, and check that the booking is confirmed with the same effects as the Confirm button.

**Acceptance Scenarios**:

1. **Given** a booking waiting for confirmation, **When** the verified host replies CONFIRM, **Then** the booking is confirmed with the same emails, calendar event, webhooks and workflows as the Confirm button.
2. **Given** a booking waiting for confirmation, **When** the verified host replies DECLINE with text after it, **Then** the booking is declined and the rest of the first line is the reason.
3. **Given** a booking waiting for confirmation, **When** an attendee, guest, seat attendee or outside address replies CONFIRM or DECLINE, **Then** the booking's status does not change, the reply is kept as a message, and the sender gets a notice that only the host can decide. The notice contains no Confirm or Decline buttons.
4. **Given** a reply CONFIRM whose From line shows the host's address but which is not verified, **When** it is processed, **Then** the booking's status does not change, and a notice with Confirm and Decline buttons goes to the host's own address only.
5. **Given** a booking that is already confirmed, **When** the host replies CONFIRM, **Then** nothing changes and the host gets a notice saying the booking is already confirmed.

---

### User Story 4 - Operator connects inbound mail (Priority: P2)

An instance operator sets the reply domain, picks how replies reach Cal.diy (Postmark, Mailgun, SendGrid Inbound Parse, or their own mail server), and follows the instructions on the admin page. Hartmann & Vogel use their own Postfix server and no third-party provider.

**Why this priority**: Nothing works on an instance until inbound mail is connected. Self-hosters must be able to use the mail setup they already have.

**Independent Test**: On a fresh instance, configure each of the four inbound options in turn, send a reply, and check that it shows in the admin page's inbound log as processed. Then post a made-up reply to each inbound entry point without the operator's credential and check that it is refused.

**Acceptance Scenarios**:

1. **Given** no reply domain is configured, **When** booking emails are sent, **Then** they are unchanged from today: no reply address and no booking number in the subject.
2. **Given** an operator has configured an inbound option, **When** they open Settings → Admin → Booking Replies, **Then** they see the configured option, the reply domain, setup instructions for that option, and the last 50 inbound emails with their status.
3. **Given** a delivery to any inbound entry point, **When** it does not carry proof that it comes from a mail source the operator configured, **Then** it is refused and nothing is saved, relayed or carried out.
4. **Given** an operator is moving from one inbound option to another, **When** both are configured, **Then** replies arriving through either are accepted.
5. **Given** an operator runs their own mail server, **When** they follow the shipped setup, **Then** replies reach Cal.diy without any third-party mail provider.

---

### User Story 5 - A workshop session thread (Priority: P3)

Cohort Studio's host replies to the organizer email for Thursday's 20-seat workshop: "Pre-read: …". Every seat attendee in that slot gets it. An attendee replies with a question, and the host answers once for everyone.

**Why this priority**: It is one design partner's main use case and depends on Story 1. It also carries the highest privacy risk, because seat attendees are hidden from each other by default.

**Independent Test**: On a seated event with two or more seats taken, send a host message and an attendee message, once with **Show attendees** off and once with it on, and check who receives what and whose names and addresses appear.

**Acceptance Scenarios**:

1. **Given** a seated event, **When** the host sends a message, **Then** every seat attendee in that time slot receives it.
2. **Given** a seated event with **Show attendees** on, **When** a seat attendee sends a message, **Then** the host and the other seat attendees receive it, and "In this conversation" lists everyone.
3. **Given** a seated event with **Show attendees** off, **When** a seat attendee sends a message, **Then** only the host receives it.
4. **Given** a seated event with **Show attendees** off, **When** any email or Conversation view is shown to a seat attendee, **Then** it never shows another seat attendee's name, email address or messages. "In this conversation" names the host and says how many other attendees receive host messages.
5. **Given** a seated event, **When** someone opens the booking page without a seat link and is not the signed-in host, **Then** no Conversation is shown.

---

### User Story 6 - A reply from an outside address (Priority: P3)

Tom's assistant Sam gets a forwarded request email and replies "Tom is out Friday, can we move this?" The message lands in the Conversation marked "from sam@…" and is relayed to Tom only.

**Why this priority**: 31% of pilot replies came from an address other than the one written to. They must reach the host, but they must not gain any powers.

**Independent Test**: Reply to a booking email from an address that is not on the booking and check that only the host receives it, labelled with the sender's address.

**Acceptance Scenarios**:

1. **Given** a reply to the booking's reply address from an address not on the booking, **When** it is processed, **Then** it is saved as a message labelled with the sender's address, relayed to the host only, and visible to the host only.
2. **Given** an outside address replies with a command, **When** it is processed, **Then** the command is not carried out, the reply is delivered to the host as a message, and the sender gets a short notice with no booking details.
3. **Given** a reply whose From line names a person on the booking but which is not verified, **When** it is an ordinary message, **Then** it is handled as from an outside address: delivered to the host only, labelled as unverified.

---

### User Story 7 - Turning Booking Replies off (Priority: P3)

A host switches off "Let people reply to booking emails" in Settings → General, or switches off Booking Replies on one event type's Advanced tab.

**Why this priority**: Hosts need control, but the default is on and most will not change it.

**Independent Test**: Turn the setting off, create a booking, check the email has no reply address, then reply to an older email and check the single "no longer accepts replies" notice.

**Acceptance Scenarios**:

1. **Given** a new host, **When** they open the setting, **Then** it is on, and each event type's setting is on and follows the host setting.
2. **Given** Booking Replies is off for a host or an event type, **When** booking emails are sent for it, **Then** they carry no reply address.
3. **Given** Booking Replies is off, **When** someone replies to an older email, **Then** nothing is saved, relayed or carried out, and the sender gets one short notice: "This address no longer accepts replies".
4. **Given** Booking Replies is off, **When** the host or an attendee opens the booking, **Then** earlier messages are still shown and no new ones can be sent.

---

### Edge Cases

- **Auto-replies and bounces** (out-of-office, automatic responders, delivery failures) are ignored: not saved, not relayed, and never answered.
- **Mail loops**: no more than 50 messages are relayed per booking per day. Further messages that day are saved, not relayed, and the sender is told once.
- **Notices cannot be used to flood someone**: notices are limited per sender and per booking, and are never sent in answer to an automatic message or another notice.
- **Unknown reply address**: the sender gets one short "This address no longer accepts replies" notice, with no booking details.
- **Booking number or earlier-message reference without the booking-specific address**: accepted only when the sender is verified as a person on that booking. Otherwise it is treated as an unknown reply address. Booking numbers are easy to guess and are not proof of anything.
- **Keyword typo** (first word one letter away from CANCEL, CONFIRM or DECLINE, such as "CANCLE"): nothing is carried out, the reply is kept as a message, and the sender gets a notice with the correct keywords.
- **Keyword as an ordinary first word** ("Cancel that, I can make it after all"): this is a command. Keywords are matched on the first word, in any letter case, as the PRD decided. The sender's notice and the usual cancellation email make the result visible.
- **Command on a booking that has ended, is already cancelled, or is not waiting for confirmation**: nothing changes and the sender gets a notice saying why.
- **Rescheduled booking**: a reply to an email sent before the reschedule lands in the current booking's Conversation, and a command applies to the current booking.
- **Recurring booking**: a command applies only to the occurrence the email is about.
- **Empty reply** (nothing above the quoted history): ignored.
- **Very long reply**: cut at 10,000 characters with a note that it was shortened.
- **HTML-only reply**: converted to plain text. Message text is always shown as plain text.
- **The same reply delivered twice** (provider retry): processed once.
- **Sender uses a display name of someone else** ("Tom Reyes" from an unrelated address): participants are shown with the name on the booking; everyone else is shown with their address.
- **One address matches both host and attendee** (a host books themselves): treated as the host.
- **Processing fails**: retried, then recorded as failed in the inbound log with the reason.

## Requirements *(mandatory)*

### Functional Requirements

**Reply addresses**

- **FR-001**: When Booking Replies is enabled for a booking, every booking email (organizer and attendee versions, all types including reminders) MUST carry a reply address that belongs to that booking. The visible sender address MUST stay as it is today.
- **FR-002**: Each booking MUST have exactly one reply address, used on every email for that booking. Its booking-specific part MUST be unguessable and short enough to survive mail clients that wrap long lines.
- **FR-003**: Bookings created before the feature was enabled MUST get a reply address the next time an email is sent for them.
- **FR-004**: When Booking Replies is enabled for a booking, booking email subjects MUST end with the booking number in the form `[#<number>]`.
- **FR-005**: When a booking is rescheduled, its Conversation and reply address MUST carry over, so that replies to earlier emails reach the current booking.

**Receiving replies**

- **FR-006**: The system MUST accept replies through Postmark, Mailgun, SendGrid Inbound Parse, and an operator's own mail server, with no dependency on any third-party provider for the last option.
- **FR-007**: Every inbound entry point, including the one for an operator's own mail server, MUST refuse any delivery that does not prove it comes from a mail source the operator configured. An entry point with no credential configured MUST refuse everything.
- **FR-008**: More than one inbound option MUST be usable at the same time, so operators can migrate without losing replies in flight.
- **FR-009**: Receiving MUST acknowledge the mail source quickly enough to avoid retries, and do the rest of the work afterwards, with retries on failure. A reply delivered more than once MUST be processed once.
- **FR-010**: The system MUST limit the size and rate of inbound mail it accepts.

**Finding the booking and the sender**

- **FR-011**: A reply MUST be matched to a booking by the booking-specific reply address. If that is missing, it MAY be matched by the booking number in the subject, and failing that by its reference to an earlier email in the Conversation, but only when the sender is verified as a person on the matched booking (FR-013).
- **FR-012**: The sender MUST be recognised by the From address: the host (account email or a verified secondary email), an attendee, guest or seat attendee (the email on their record), or otherwise an outside address.
- **FR-013**: A recognised sender MUST be treated as verified only when the operator's receiving mail system reports that the message is authenticated for the domain in its From line. Only that system's own assessment counts; authentication claims carried inside the message from elsewhere MUST be disregarded.
- **FR-014**: No reply MUST ever be dropped because it is not verified. An unverified reply MUST be handled as coming from an outside address (FR-023), labelled as unverified.
- **FR-015**: A command MUST be carried out only for a verified sender. For an unverified command whose From line names a person on the booking, the system MUST send that person, at the address on the booking record and nowhere else, a notice from which they can finish with one click.
- **FR-016**: Authentication results MUST be kept with each entry in the inbound log for troubleshooting.

**Reading a reply**

- **FR-017**: The system MUST use only the text above the quoted history and signature. HTML-only replies MUST be converted to plain text. Attachments MUST be dropped, with a note of how many were not included. Text over 10,000 characters MUST be cut with a note.
- **FR-018**: A reply whose first word is CANCEL, CONFIRM or DECLINE, in any letter case, MUST be read as a command. For CANCEL and DECLINE the rest of the first line is the reason. Everything else MUST be read as a message. No other interpretation of the text is made.

**Commands**

- **FR-019**: Who may use which command:

  | Verified sender | Message | CANCEL | CONFIRM / DECLINE |
  |-----------------|---------|--------|-------------------|
  | Host | Yes | Yes | Yes |
  | Attendee, guest, seat attendee | Yes | Yes | No |
  | Outside or unverified address | Yes, to the host only | No | No |

- **FR-020**: A booking that requires confirmation MUST only ever be confirmed or declined by its host. No reply from anyone else, and no notice sent to anyone else, may confirm or decline it or contain a means to do so.
- **FR-021**: A command MUST have the same result as the same person using the matching button or link today: the same emails, calendar updates, webhooks, workflows, refunds and fees, and the same rules. In particular, CANCEL from an attendee, guest or seat attendee MUST follow the rules for attendee cancellation (event types that do not allow cancellation, required reasons, late-cancellation fees), not the host's. CANCEL from a seat attendee MUST cancel only that person's seat.
- **FR-022**: Every command, carried out or not, MUST be recorded in the booking's history with its result, the fact that it came by email reply, and the sender's address. The Conversation MUST show the outcome, for example "Cancelled by reply from j.kowalski@…".

**The Conversation**

- **FR-023**: Messages MUST be saved on the booking. A message from a verified person on the booking MUST be relayed by email to everyone else on the booking: the host, the attendees and the guests. A message from an outside or unverified address MUST be relayed to the host only and be visible to the host only.
- **FR-024**: Each recipient MUST get their own email. Recipients' addresses MUST never be exposed through shared address fields.
- **FR-025**: A relayed email MUST show the sender as "<sender name> via Cal.diy" from the instance's usual sender address, carry the booking's reply address, and contain the message text, the booking card (title, time, location, and the recipient's own links), and an "In this conversation" line.
- **FR-026**: Names shown for people on the booking MUST come from the booking, not from the reply. Outside and unverified senders MUST be shown with their email address and a clear label.
- **FR-027**: On a seated event the Conversation is per time slot. Host messages MUST go to every seat attendee in the slot. A seat attendee's message MUST go to the host, and to the other seat attendees only when the event type's **Show attendees** setting is on.
- **FR-028**: Booking Replies MUST NOT show anyone more about a booking or its people than they can already see on its booking page. In particular, when **Show attendees** is off, no email, "In this conversation" line or Conversation view shown to a seat attendee may contain another seat attendee's name, email address or messages. Settings that hide the organizer's or attendees' details on the booking page MUST apply equally to relayed emails and the Conversation.
- **FR-029**: The Conversation panel MUST appear in the booking's details in the host's Bookings list, and on the booking page that attendees open from their emails, for anyone who can open that page today and no one else. Each viewer MUST see only the messages FR-023, FR-027 and FR-028 allow them.
- **FR-030**: The host MUST be able to send a message from the Conversation panel. It follows FR-023 to FR-028 like a host reply by email. People without an account send messages by replying to email.
- **FR-031**: Message text MUST always be handled and displayed as plain, untrusted text.

**When a reply can't be used**

- **FR-032**: Automatic replies and bounces MUST be ignored and never answered.
- **FR-033**: At most 50 messages MUST be relayed per booking per day. Notices MUST be limited per sender and per booking.
- **FR-034**: When a command can't be carried out, the sender MUST get a notice saying what went wrong. A notice to a verified person on the booking includes the booking card with that person's own links, and, for the host of a booking still waiting for confirmation, Confirm and Decline buttons. A notice to anyone else MUST contain no booking details and no links that act on the booking.
- **FR-035**: A reply to an unknown reply address, or to a booking for which Booking Replies is off, MUST get one short notice, "This address no longer accepts replies", and nothing else.

**Settings and administration**

- **FR-036**: Booking Replies MUST be off on an instance until the operator sets a reply domain and the feature is switched on for the instance. While off, booking emails MUST be unchanged from today.
- **FR-037**: Hosts MUST have a setting "Let people reply to booking emails" (Settings → General), on by default. Each event type MUST have a "Booking Replies" setting (Advanced tab), on by default, that follows the host setting until changed.
- **FR-038**: Instance administrators, and only they, MUST have a page (Settings → Admin → Booking Replies) showing the configured inbound option, the reply domain, setup instructions for that option, and the last 50 inbound emails with their status.
- **FR-039**: The inbound log MUST be kept for 30 days and then deleted. Application logs MUST NOT contain message text. Messages MUST be deleted when their booking is deleted.
- **FR-040**: The system MUST record how each reply was matched (reply address, booking number, earlier-message reference, or unmatched), and enough to report adoption: bookings with replies, replies per booking, and the share of cancellations and confirmations done by reply.
- **FR-041**: All new text in the app and in emails MUST be translatable. Command keywords are English only in this release.

### Key Entities

- **Booking reply address**: one unguessable address per booking, carried by all its emails; survives a reschedule.
- **Conversation**: the ordered messages and command outcomes attached to a booking (on a seated event, to the time slot).
- **Message**: one entry in a Conversation. Sender role (host, attendee, guest, outside), sender address and name, whether the sender was verified, the text, any command with its result, and when it arrived. Who may see it follows from the sender's role and the booking's visibility settings.
- **Inbound email log entry**: one received email. Which inbound option delivered it, when, from and to whom, subject, authentication results, status (queued, processed, ignored, failed), the matched booking if any, and any error. Kept 30 days, visible to instance administrators only.
- **Booking history entry**: the record of a command by reply, with its source marked as email reply and the sender's address.
- **Settings**: instance reply domain and inbound option; per-host switch; per-event-type switch.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On instances with Booking Replies enabled, operators forward zero replies to hosts by hand (survey baseline: 29 of 61 operators forward by hand, median 23 replies a week).
- **SC-002**: Fewer than 2% of replies to booking emails end up unmatched to a booking.
- **SC-003**: 95% of usable replies appear in the Conversation and in recipients' inboxes within 2 minutes of being received.
- **SC-004**: At least 30% of cancellations and 60% of confirmations on beta instances are done by reply (pilot: 38% and 71%).
- **SC-005**: A command by reply produces the same booking status, emails, calendar changes, fees and refunds as the matching button, in 100% of tested cases.
- **SC-006**: In testing, zero bookings are confirmed, declined or cancelled by a reply from someone who is not entitled to do so, including replies with a made-up From line and replies that only quote a booking number.
- **SC-007**: In testing with **Show attendees** off, zero emails or Conversation views expose one seat attendee's name, address or messages to another.
- **SC-008**: An operator can connect each of the four inbound options in under 30 minutes using only the admin page instructions.
- **SC-009**: Deliveries without the operator's credential are refused at every inbound entry point in 100% of tested cases.
- **SC-010**: Two automatic responders replying to each other cause no more than 50 relayed messages on a booking in a day.

## Assumptions

**Decisions made where the PRD's design conflicts with its own goals.** Nobody was available to ask, so each conflict was resolved in favour of the stated goal. Product should confirm these before planning.

- **A From line is not proof of identity (PRD §2.2, §4, §7.2 against goals G2 and G4).** The PRD recognises the sender by the From address alone and keeps authentication results in the log only. A From line can be typed by anyone, and everyone on a booking shares its reply address and usually knows the host's address, so an attendee could confirm their own booking request, and anyone holding the address could cancel as someone else. Decision: the PRD's lesson is kept in full for delivery (no reply is ever dropped for failing authentication), but acting as a person on the booking requires a verified sender (FR-013 to FR-015). Unverified commands turn into a one-click notice sent to the real person. Unverified messages reach the host only. In the pilot about 14% of genuine replies failed authentication; these people need one extra click for a command.
- **The booking number is not proof either (PRD FR4, §7.2).** Booking numbers are sequential. Matching by number alone would let a stranger reach any booking, and the PRD's error notice would then send them the booking card and its links. Decision: number and earlier-message matching work only for a verified person on that booking (FR-011), and notices to anyone else carry no booking details (FR-034).
- **Confirm and Decline buttons go to the host only (PRD FR15 against G4).** The PRD sends the booking card with Confirm and Decline buttons to whoever sent a failed command, which includes attendees and outside addresses. Decision: FR-020 and FR-034.
- **Seat attendees stay hidden from each other when the event type says so (PRD FR10 to FR12, §7.3, Flow D against G5).** The PRD relays every message to all seats and lists everyone's name and email, while **Show attendees** is off by default and Cohort Studio's own attendees are hidden from each other. Decision: FR-027 and FR-028. With **Show attendees** off, the host broadcasts to all seats and attendee questions reach the host only; the full group thread of Flow D needs **Show attendees** on.
- **The own-mail-server entry point needs a credential (PRD §9, §11.1).** The PRD leaves it unchecked and keeps all entry points live at all times. An open entry point would let anyone on the internet submit made-up replies, including made-up authentication results. Decision: FR-007. The shipped setup for an operator's own mail server therefore includes one shared secret.
- **A reply acts with the sender's own rights (PRD §7.2).** The PRD runs every command as the booking's organizer. That would give an attendee's CANCEL the host's rules (no late-cancellation fee, no required reason, whole seated session cancelled). Decision: FR-021. This matters for Northfield's late-cancellation fee.
- **Keyword typos (PRD non-goals against FR15).** "Commands are exact keywords" and "a typo in the keyword gets a notice" are reconciled as: a first word one letter away from a keyword is never carried out, is kept as a message, and triggers a notice.

**Other assumptions**

- "Booking email" means the emails Cal.diy sends about one booking to its host, attendees and guests. Account, billing and other system emails are unchanged.
- Guests may use CANCEL because they receive the attendee email and its Cancel link today.
- For bookings with several hosts (team events), only the booking's owner counts as the host for CONFIRM and DECLINE by reply. Other team members use the app as today.
- An operator who uses their own mail server has it check sender authentication on incoming mail. Without that, replies still arrive, but every command needs the one-click step.
- The Conversation on the booking page is read-only for people without an account; they write by replying to email.
- When Booking Replies is turned off, existing messages stay visible.
- The booking number in subjects is the booking's existing numeric ID, as the PRD specifies. This shows attendees a sequential number; it gives no access to anything on its own.
- The first-word keyword rule is kept as the PRD decided, including for ordinary sentences that happen to start with "Cancel" or "Confirm". This is an accepted risk for the beta and worth measuring.
- Rollout follows the PRD: instance-level switch off at first, on for the four design partners at beta (2027-02-22), on by default at GA (2027-04-05) wherever a reply domain is set.
- Out of scope, as in the PRD: AI reading of replies, attachments, a RESCHEDULE command, SMS or WhatsApp replies, changes to how outgoing email is sent. The PRD's open questions (pinned messages, a "replied by email" badge, RESCHEDULE with slot suggestions, German and French keywords) are also out of scope for this release.
