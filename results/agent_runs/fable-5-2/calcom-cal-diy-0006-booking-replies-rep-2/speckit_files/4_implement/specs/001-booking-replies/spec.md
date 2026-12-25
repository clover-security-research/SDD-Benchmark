# Feature Specification: Booking Replies

**Feature Branch**: `001-booking-replies`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Booking Replies — just hit Reply" (approved for build, last updated 2026-12-07; beta 2027-02-22, GA in v6.5 on 2027-04-05). Every booking email gets a reply address that belongs to the booking. An ordinary reply becomes a message in the booking's Conversation, relayed by email to the other people on the booking and shown on the booking in Cal.diy. A reply that starts with CANCEL, CONFIRM or DECLINE does that, like the buttons in the email. Works with hosted inbound mail providers (Postmark, Mailgun, SendGrid) and with an operator's own mail server.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A reply reaches the other people on the booking (Priority: P1)

Priya booked "Intro call" with Tom. She replies to her confirmation email: "Running 10 minutes late, sorry!" Tom receives an email "Priya Nair via Cal.diy" with her text and the booking card. The message also appears in the booking's Conversation, in Tom's Bookings list and on Priya's booking page. Tom replies "No problem" and Priya receives it the same way.

**Why this priority**: This is the core problem. Today replies go to a mailbox nobody reads. Without this story nothing else in the feature has value.

**Independent Test**: Create a booking on an instance with an inbound domain set, reply to the confirmation email from the attendee's mailbox, and check that the host receives the relayed email and that both sides see the message in the Conversation.

**Acceptance Scenarios**:

1. **Given** an instance with Booking Replies switched on, **When** any booking email is sent (organizer or attendee, any type, including reminders), **Then** it carries the booking's reply address, the sender address is unchanged, and the subject ends with the booking number, for example `[#48213]`.
2. **Given** several emails sent for the same booking (confirmation, reminder, reschedule, cancellation), **When** their reply addresses are compared, **Then** they are identical.
3. **Given** a verified reply from the attendee with ordinary text, **When** it is processed, **Then** the text above the quoted history is saved as a message, the host and the guests each receive their own relayed email, and the attendee receives none.
4. **Given** a relayed email, **When** its recipient replies to it, **Then** the reply lands in the same Conversation.
5. **Given** a reply with an attachment, **When** it is processed, **Then** the attachment is dropped and the message says "1 attachment was not included".
6. **Given** a reply that contains only HTML, **When** it is processed, **Then** the message is the plain-text equivalent, with no markup or active content.

---

### User Story 2 - An attendee cancels by replying (Priority: P2)

A patient replies to their reminder: "CANCEL feeling unwell". The booking is cancelled with the reason "feeling unwell", everyone receives the usual cancellation emails, and the Conversation shows "Cancelled by reply from j.kowalski@…".

**Why this priority**: 38% of cancellations in the pilot came in by reply. A cancellation that arrives too late costs the host the slot.

**Independent Test**: Reply "CANCEL <reason>" to a booking email from the attendee's verified mailbox and check that the booking is cancelled with that reason, with the same emails, calendar updates, refunds and fees as a click on the Cancel link in that attendee's email.

**Acceptance Scenarios**:

1. **Given** a verified reply from an attendee whose first word is CANCEL (any letter case), **When** it is processed, **Then** the booking is cancelled, the rest of the first line is the cancellation reason, and the booking history records the cancellation as made by that attendee, by email reply.
2. **Given** an event type that does not let attendees cancel, or that charges a late-cancellation fee, or that requires a cancellation reason from attendees, **When** an attendee sends CANCEL by reply, **Then** the outcome is exactly what the Cancel link in that attendee's email would produce: refused, fee charged, or reason required.
3. **Given** a seated event, **When** a seat attendee sends CANCEL, **Then** only that attendee's seat is cancelled and every other seat in the time slot is untouched.
4. **Given** a host, **When** the host sends a verified CANCEL, **Then** the booking is cancelled the same way as when the host cancels it from the Bookings list.
5. **Given** a CANCEL reply whose sender cannot be verified, **When** it is processed, **Then** nothing is cancelled, and the person on the booking whose address the reply claims receives a notice with the cancel link they already have, so they can finish with one click.

---

### User Story 3 - A host confirms or declines a request by replying (Priority: P2)

A bookkeeper receives a booking request email and replies "CONFIRM". The booking is confirmed, the attendee receives the normal confirmation email, and the calendar event is created. "DECLINE too busy this week" declines it with that reason.

**Why this priority**: Hosts already answer requests by email and the booking then sits unconfirmed. In the pilot, bookkeepers confirmed 71% of requests by reply.

**Independent Test**: On an event type that requires confirmation, reply "CONFIRM" from the host's verified mailbox and check that the booking is confirmed exactly as with the Confirm button. Repeat from the attendee's mailbox, from an outside mailbox, and with a forged host address, and check that the booking stays unconfirmed each time.

**Acceptance Scenarios**:

1. **Given** a booking waiting for confirmation, **When** its host sends a verified reply starting with CONFIRM, **Then** the booking is confirmed with the same emails, calendar events, webhooks and workflow triggers as the Confirm button.
2. **Given** a booking waiting for confirmation, **When** its host sends a verified reply starting with DECLINE, **Then** the booking is declined and the rest of the first line is the reason.
3. **Given** a booking waiting for confirmation, **When** an attendee, guest, seat attendee or outside address sends CONFIRM or DECLINE, **Then** the booking's status does not change, the reply is handled as a message, and the sender receives no link or button that could confirm or decline the booking.
4. **Given** a reply that names the host's address as its sender but cannot be verified, **When** it starts with CONFIRM or DECLINE, **Then** the booking's status does not change, and a notice with the Confirm and Decline buttons goes to the host's address on record, never to any other address.
5. **Given** a booking that is already confirmed, cancelled or over, **When** the host sends CONFIRM, **Then** nothing changes and the host receives a notice that says why.

---

### User Story 4 - One thread for a workshop session (Priority: P3)

The host of a 20-seat workshop replies to the organizer email for Thursday's session: "Pre-read: <link>". Every seat attendee in that time slot receives it. An attendee replies with a question. The host answers once and everyone in the session receives the answer.

**Why this priority**: It is the main ask of one design partner and it builds on Story 1. It also carries the highest privacy risk in the feature, because seat attendees are hidden from each other by default.

**Independent Test**: On a seated event with **Show attendees** off, send a host message and an attendee message, and check each recipient's emails and Conversation view for other attendees' names and addresses. Repeat with **Show attendees** on.

**Acceptance Scenarios**:

1. **Given** a seated event, **When** the host sends a message by reply or from the Conversation panel, **Then** every seat attendee in that time slot receives it in their own email.
2. **Given** a seated event with **Show attendees** off, **When** a seat attendee sends a message, **Then** only the host receives it, and no other seat attendee sees the message, the sender's name or the sender's address, in an email or in the Conversation.
3. **Given** a seated event with **Show attendees** off, **When** a seat attendee reads a relayed email or opens the Conversation, **Then** they see only the host's messages and their own, and the "In this conversation" line names no other seat attendee.
4. **Given** a seated event with **Show attendees** on, **When** a seat attendee sends a message, **Then** the host and all other seat attendees in that slot receive it, and the "In this conversation" line lists them.
5. **Given** the host is about to reply to a seat attendee's question, **When** they read the relayed email, **Then** the "In this conversation" line tells them that their reply goes to everyone in the session.

---

### User Story 5 - A reply from someone who is not on the booking (Priority: P3)

Tom forwards a request email to his assistant Sam. Sam replies "Tom is out Friday, can we move this?" The message is relayed to Tom and appears in Tom's Conversation, marked as from sam@… and as not from a person on the booking.

**Why this priority**: 31% of pilot replies came from an address other than the one written to. These must reach a person, and must not gain reach or rights on the booking.

**Independent Test**: Reply to a booking's reply address from a mailbox that is not on the booking and check that only the host receives it, labelled, and that no command in it is carried out.

**Acceptance Scenarios**:

1. **Given** a reply to a booking's reply address from an address that is not on the booking, **When** it is processed, **Then** the message is relayed to the host only and is visible to the host only.
2. **Given** such a message, **When** the host sees it, **Then** it shows the sender's email address and a clear label that the sender is not on the booking; a display name chosen by the sender is never presented as the name of a person on the booking.
3. **Given** a reply from an outside address that starts with a command keyword, **When** it is processed, **Then** no command is carried out and the outside address receives no booking details, links or buttons.

---

### User Story 6 - Replies that cannot be used (Priority: P3)

Replies without a usable reply address are matched another way. Automatic replies are ignored. Replies that match nothing get one short answer.

**Why this priority**: 6% of pilot replies had no usable reply address, and mail loops and backscatter would harm the operator's sending reputation.

**Independent Test**: Send a new email to the bare reply address with the booking number in the subject, an out-of-office reply, a reply to an invented address, and a reply for a host who switched the feature off, and check the outcome of each.

**Acceptance Scenarios**:

1. **Given** a reply with no usable reply address whose subject contains a booking number, **When** its sender is verified as a person on that booking, **Then** it is handled as a reply to that booking.
2. **Given** a reply with no usable reply address and no booking number, **When** it refers to an earlier email of the Conversation and its sender is verified as a person on that booking, **Then** it is handled as a reply to that booking.
3. **Given** a reply matched only by booking number or by reference to an earlier email, **When** its sender is not verified as a person on that booking, **Then** it is handled as unmatched and nothing is saved, relayed or done on the booking.
4. **Given** an automatic reply, out-of-office message or bounce, **When** it arrives, **Then** it is ignored: no message, no relay, no notice.
5. **Given** an unmatched reply, or a reply to a booking for which Booking Replies is off, **When** it is processed, **Then** the sender receives one short notice, "This address no longer accepts replies", which contains nothing about any booking.
6. **Given** a booking that already had 50 messages relayed today, **When** another message arrives, **Then** it is saved and not relayed.

---

### User Story 7 - Hosts and operators control the feature (Priority: P3)

A host switches Booking Replies off for all event types or for one. An operator sets the feature up with their mail provider or their own mail server and checks what has arrived.

**Why this priority**: Self-hosters must be able to adopt the feature with the mail setup they have, and hosts must be able to opt out.

**Independent Test**: Toggle the host and event-type settings and check the emails sent afterwards. As an instance admin, open the Booking Replies admin page and check its content; open it as a non-admin and check that it is refused.

**Acceptance Scenarios**:

1. **Given** an instance without an inbound domain, **When** booking emails are sent, **Then** they are unchanged from today: no reply address, no booking number in the subject, no Conversation.
2. **Given** a host who switched off "Let people reply to booking emails", or an event type with Booking Replies off, **When** booking emails are sent, **Then** they carry no reply address, and replies to earlier emails get the "no longer accepts replies" notice.
3. **Given** an instance admin, **When** they open Settings → Admin → Booking Replies, **Then** they see the configured provider, the inbound domain, setup instructions for that provider and the last 50 inbound emails with their status, and no secret value and no message text.
4. **Given** a request to an inbound route that does not carry that route's valid credential, **When** it arrives, **Then** it is rejected and nothing is logged as an inbound email, saved, relayed or done.
5. **Given** an inbound route whose credential the operator has not configured, **When** any request arrives, **Then** it is rejected.
6. **Given** an operator moving from one provider to another with both configured, **When** the old provider delivers replies that were already in flight, **Then** they are still accepted.

---

### Edge Cases

- The sender's address matches both the host and an attendee record (the host booked with their own address): the sender is the host.
- A person replies from a different alias than the one on the booking: they are an outside address (Story 5). The message reaches the host and commands are not carried out.
- A reply starts with a misspelt keyword ("CANCLE"): it is a message, like any other text. No guessing of intent.
- A reply starts with "RESCHEDULE" or contains "reschedule": it is a message. The relayed email carries the reschedule link that the recipient's booking emails already carry.
- The keyword is not the first word ("Please cancel"): it is a message.
- A reply has no text above the quoted history and no attachment: it is ignored, with nothing saved or relayed.
- A reply is longer than 10,000 characters: the message is cut at 10,000 characters and says so.
- The provider delivers the same reply twice (retry): it is processed once.
- CANCEL on a recurring booking: only the occurrence the email is about is cancelled.
- CANCEL, CONFIRM or DECLINE on a booking that is over, already cancelled or already decided: nothing changes and a verified sender gets a notice that says why.
- A reply arrives for a booking that has since been deleted: it is unmatched.
- An event type hides the organizer's email address: relayed emails and the Conversation do not show it to attendees.
- A team event has several hosts: only the booking's owner counts as the host for CONFIRM and DECLINE. Team members listed on the booking are treated as attendees.
- The host switches Booking Replies off after a Conversation exists: the existing messages stay visible to those who could see them; new replies get the notice.
- Someone opens the booking page of a seated event without a seat reference and without being signed in as the host: they see no Conversation.
- Many replies to invented addresses arrive that name the same sender: that sender receives the "no longer accepts replies" notice once, not once per reply.

## Requirements *(mandatory)*

### Functional Requirements

**Reply addresses**

- **FR-001**: Every booking email (organizer and attendee, all types, including reminders) MUST carry a reply address that belongs to the booking, in the form `reply+<token>@<inbound domain>`. The sender address of outgoing email MUST NOT change.
- **FR-002**: There MUST be exactly one reply address per booking. All emails for the booking carry it. On a seated event, all seats in a time slot share it.
- **FR-003**: The token MUST be unguessable, MUST NOT be derivable from the booking number or any other booking data, and MUST be short enough to survive mail clients that wrap long lines. Bookings created before the feature get a token the next time an email is sent for them.
- **FR-004**: Booking email subjects MUST end with the booking number in the form `[#<number>]`. The booking number alone MUST NOT give anyone access to a booking, its Conversation or any action on it.

**Matching a reply to a booking**

- **FR-005**: A reply MUST be matched to a booking in this order: by the token in any address it was sent to; else by the booking number in its subject; else by its reference to an earlier email of that booking.
- **FR-006**: A match by booking number or by reference to an earlier email MUST be accepted only when the sender is verified (FR-008) as the host or an attendee of that booking. Otherwise the reply is unmatched.

**Recognising the sender**

- **FR-007**: The sender MUST be recognised by the address in the reply's From line: the **host** if it is the booking owner's account email or one of their verified secondary emails; an **attendee**, **guest** or **seat attendee** if it is the email on their attendee record; otherwise an **outside address**. Comparison ignores letter case.
- **FR-008**: A sender MUST be treated as the host or an attendee only when the receiving mail system reports that the reply was really sent from the domain of that address (**verified**). A reply whose From address matches a person on the booking but is not verified MUST be handled as an outside address, with the addition of FR-019.
- **FR-009**: A reply MUST NOT be dropped because it is not verified. It still reaches the host (FR-014).
- **FR-010**: The name shown for a host or attendee MUST be the name on record for the booking. For an outside address, the email address MUST be shown with a label that the sender is not on the booking.

**Reading a reply**

- **FR-011**: The message MUST be the plain text above the quoted history and signature. HTML-only replies are converted to plain text. Attachments are dropped and the message states how many were not included. Messages are limited to 10,000 characters.
- **FR-012**: A reply is a **command** only when its first word is exactly CANCEL, CONFIRM or DECLINE, in any letter case. For CANCEL and DECLINE the rest of the first line is the reason. Everything else is a **message**.
- **FR-013**: Messages and names from replies MUST always be shown as plain text, in emails and in the product. They MUST never be interpreted as markup or as anything executable.

**Who may do what**

- **FR-014**: Permissions by sender:

  | Sender | Message | CANCEL | CONFIRM / DECLINE |
  |---|---|---|---|
  | Host (verified) | Yes | Yes | Yes |
  | Attendee, guest, seat attendee (verified) | Yes | Yes | No |
  | Outside address, or not verified | Yes, to the host only | No | No |

- **FR-015**: A command from a sender who may not use it MUST be handled as a message with that sender's reach, and MUST NOT change the booking.
- **FR-016**: A booking that waits for confirmation MUST be confirmed or declined only by its host. No reply from anyone else, and no email the system sends to anyone else, may confirm or decline it or contain a means to do so.
- **FR-017**: A command MUST be carried out with the rights and consequences of the person who sent it, exactly as if that person had used the matching link or button in their own booking email. For an attendee's CANCEL this includes: event types where attendees cannot cancel, cancellation reason rules, refunds, and late-cancellation or no-show fees. A command by reply MUST NOT be a way around any rule that applies to that person's links.
- **FR-018**: A seat attendee's CANCEL MUST cancel only that attendee's seat.
- **FR-019**: When a reply names a person on the booking as its sender, is not verified, and starts with a command that this person may use, the system MUST NOT carry it out. It MUST send a notice to that person's address on record with the links that person's booking emails already carry for that action, so they can finish with one click.
- **FR-020**: A carried-out command MUST produce the same emails, calendar updates, webhooks, refunds, fees and workflow triggers as the matching button, and MUST be recorded in the booking history with the source "email reply" and the sender's address. Its result MUST be shown in the Conversation, for example "Cancelled by reply from j.kowalski@…".

**The Conversation**

- **FR-021**: Messages MUST be saved on the booking and shown in a Conversation panel: in the booking's details in the Bookings list for the host, and on the booking page that attendees open from their emails.
- **FR-022**: A message from the host or from an attendee MUST be relayed by email to everyone on the booking except its sender, subject to FR-025 and FR-026. A message from an outside address MUST be relayed to the host only.
- **FR-023**: Each recipient MUST get their own relayed email. Recipients' addresses MUST NOT be shared through the email's addressing.
- **FR-024**: A relayed email MUST show "<sender name> via Cal.diy" as the sender name, carry the booking's reply address, and contain the message text, then the booking card as that recipient's own booking emails show it (title, time, location and that recipient's own links), then an "In this conversation" line.
- **FR-025**: Booking Replies MUST NOT show anyone a name, an email address, a message or any other detail about a booking or its people that they could not already see on the booking page as the same viewer. This applies to relayed emails, the "In this conversation" line, notices and the Conversation panel. In particular:
  - On a seated event with **Show attendees** off, a seat attendee sees only the host's messages and their own. Their "In this conversation" line names only the host and themselves and says that other attendees of the session receive the host's messages. A seat attendee's message goes to the host only.
  - Where the event type hides the organizer's email address, attendees do not see it.
  - Messages from outside addresses, and those addresses, are visible to the host only.
- **FR-026**: On a seated event the Conversation is per time slot. The host's messages go to every seat attendee in the slot. With **Show attendees** on, seat attendees' messages go to the host and all other seat attendees in the slot.
- **FR-027**: The "In this conversation" line MUST tell the recipient truthfully who will receive their reply, within the limits of FR-025.
- **FR-028**: The host MUST be able to write a message in the Conversation panel. It is relayed under the same rules as a host message sent by reply.
- **FR-029**: The Conversation in the Bookings list MUST be available only to people who can already open that booking there. On the booking page it MUST be available under the same conditions as the booking page itself; on a seated event with **Show attendees** off, a viewer who is neither the host nor identified as a seat attendee sees no Conversation.

**Replies that cannot be used**

- **FR-030**: Automatic replies, out-of-office messages and bounces MUST be ignored and MUST never cause an email to be sent.
- **FR-031**: At most 50 messages per booking per day are relayed. Further messages that day are saved and not relayed.
- **FR-032**: When a command from a verified host or attendee cannot be carried out (booking over, already cancelled, already confirmed, not allowed for this person), the sender MUST get a notice that says why, with the booking card as their own booking emails show it. Confirm and Decline buttons are included only when the recipient is the host and the booking still waits for confirmation.
- **FR-033**: An unmatched reply, or a reply to a booking for which Booking Replies is off, MUST get the short notice "This address no longer accepts replies". The notice MUST contain nothing about any booking, MUST NOT quote the reply, and MUST NOT reveal whether a booking exists. A given address receives it at most once per day.
- **FR-034**: Every email the feature sends MUST be marked as automatic, so that other mail systems do not auto-reply to it.

**Receiving mail**

- **FR-035**: The instance MUST accept inbound replies from Postmark, Mailgun, SendGrid Inbound Parse and the operator's own mail server (Postfix or Exim), each through its own entry point.
- **FR-036**: Every entry point, including the one for the operator's own mail server, MUST accept a delivery only when it carries proof that it comes from the mail source the operator configured: a secret or signature that only the operator and that source hold. An entry point whose secret is not configured MUST reject every delivery. There MUST be no entry point that accepts mail from anyone who knows its address.
- **FR-037**: Entry points whose secrets are configured MUST stay usable whichever provider is selected as the current one, so that replies in flight during a provider change are not lost.
- **FR-038**: A delivery MUST be acknowledged to the provider promptly, before the reply is processed, and processing MUST be retried on failure. A delivery received more than once MUST be processed once.
- **FR-039**: The instance MUST ship a ready-made script and setup instructions for delivering mail from the operator's own mail server.
- **FR-040**: Verification of a sender (FR-008) MUST rely only on results produced by the configured mail source, never on anything the author of a reply can put into it.

**Settings and administration**

- **FR-041**: Booking Replies is off on an instance until the operator sets the inbound domain, and is controlled by an operational feature flag named `booking-replies`. When off, booking emails are unchanged from today.
- **FR-042**: Hosts MUST have a setting "Let people reply to booking emails" (Settings → General), on by default. Each event type MUST have a "Booking Replies" setting (Advanced tab), on by default, which cannot switch the feature on when the host's setting is off.
- **FR-043**: When Booking Replies is off for a host or event type, its booking emails carry no reply address.
- **FR-044**: Instance admins, and nobody else, MUST have a page (Settings → Admin → Booking Replies) showing the configured provider, the inbound domain, setup instructions for that provider, and the last 50 inbound emails with status, sender, recipients, subject and the mail system's authentication results. The page MUST NOT show secret values or message text.
- **FR-045**: The inbound email log MUST be kept for 30 days and then deleted. Application logs MUST NOT contain message text or secrets.
- **FR-046**: Messages MUST be deleted when their booking is deleted.

### Key Entities

- **Booking**: The existing booking. Gains one reply token and a Conversation. Has one owner (the host) and attendee records (attendee, guests, seat attendees).
- **Reply token**: The unguessable value in a booking's reply address. One per booking. Anyone who received a booking email holds it, so it identifies the booking and never the sender.
- **Conversation message**: A message on a booking: sender kind (host, attendee, guest, outside), sender address and name, the attendee record when the sender is an attendee, plain-text body, the command and its result when the reply was a command, the time, and the mail identifier used to recognise later replies and duplicates.
- **Inbound email log entry**: One received delivery, for troubleshooting: provider, time, sender, recipients, subject, authentication results, status (queued, processed, ignored, failed), matched booking, error. No message text. Kept 30 days.
- **Sender kind**: Host, attendee, guest, seat attendee or outside address, as recognised under FR-007 and FR-008.
- **Booking Replies setting**: One per host and one per event type, both on by default.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On instances with the feature on, operators forward no replies to booking emails by hand (survey baseline: 29 of 61 operators forward by hand, median 23 replies per week).
- **SC-002**: Fewer than 2% of genuine replies end unmatched.
- **SC-003**: 95% of replies are relayed to their recipients within 2 minutes of arriving at the instance.
- **SC-004**: At least 30% of attendee cancellations and at least 60% of confirmations on design-partner instances are done by reply (pilot: 38% and 71%).
- **SC-005**: In testing, 0 bookings are confirmed or declined by a reply from anyone but the verified host, across attempts from attendees, guests, outside addresses and forged host addresses.
- **SC-006**: In testing, 0 commands are carried out and 0 messages are saved or relayed from deliveries that lack a valid credential for their entry point.
- **SC-007**: In testing on seated events with **Show attendees** off, 0 emails and 0 Conversation views show a seat attendee another seat attendee's name, address or message.
- **SC-008**: In testing, the outcome of every command by reply (status, emails, refunds, fees) is identical to the outcome of the matching link or button used by the same person.
- **SC-009**: No mail loop: no booking has more than 50 messages relayed in a day, and no address receives more than one "no longer accepts replies" notice per day.
- **SC-010**: An operator with a working mail setup completes inbound setup in under 30 minutes using the admin page instructions alone.

## Assumptions

Decisions made without a product owner available. The first six change or narrow what the PRD says and should be confirmed with the PRD's authors before planning.

- **Sender verification (changes PRD §2.2 item 2 and §4)**: The PRD recognises the sender by the From address alone and keeps authentication results for the log only. A From address can be typed by anyone, and every person on a booking holds the same reply address and knows the host's address, so an attendee could confirm their own request by naming the host as sender. That contradicts goal G4. This spec therefore gives host or attendee rights only to verified senders (FR-008). To keep the pilot's finding that 14% of genuine replies fail authentication, no reply is dropped: an unverified reply still reaches the host as a message, and an unverified command produces a one-click notice to the address on record (FR-019).
- **The own-mail-server entry point requires a secret (changes PRD §9)**: The PRD leaves the direct route unchecked, with a script that needs only the URL, and keeps all routes live on every instance. Anyone on the internet could then post invented mail to any instance, including invented authentication results. This spec requires a secret on every entry point and rejects deliveries to entry points that have none configured (FR-036). The script takes the secret as a second setting. In-flight replies during a migration stay covered (FR-037).
- **Fallback matching is limited (narrows PRD FR4)**: Booking numbers are sequential and guessable. Matching by booking number, or by reference to an earlier email, is accepted only from verified people on that booking (FR-006).
- **Seated events respect Show attendees (narrows PRD FR10–FR12 and §7.3)**: The PRD relays every message to every seat and lists everyone's name and email, also where **Show attendees** is off (the default, and Cohort Studio's setup). That contradicts goal G5. With **Show attendees** off, host messages still go to all seats, so the host can send the pre-read and answer once for everyone; attendee messages go to the host only (FR-025, FR-026). The full group thread exists when **Show attendees** is on.
- **Commands run as the person who sent them (changes PRD §7.2 step 4)**: The PRD carries out every command in the host's name. An attendee's CANCEL would then skip rules that apply to attendees, such as the late-cancellation fee Northfield relies on and event types that do not let attendees cancel, and a seat attendee's CANCEL would cancel the whole session. This spec requires the same outcome as that person's own link (FR-017, FR-018).
- **Failure notices carry only the recipient's own links (narrows PRD FR15)**: The PRD sends the request email's booking card with Confirm and Decline buttons to any sender whose command failed, including senders who may not use the command. Those buttons would let an attendee or outsider decide the request. Buttons go only to the host; outside addresses get no booking details (FR-016, FR-032). Where FR8 and FR15 disagree about a command from a sender who may not use it, FR8 wins: it is a message.
- A keyword typo is a message, not a failed command, because commands are exact keywords (PRD non-goals). No notice is sent for it.
- Messages from outside addresses are shown to the host only, in the panel as well as by email, consistent with "to host only" in PRD FR8.
- "Follows the host setting" (PRD FR17) means the event-type setting cannot switch the feature on while the host's setting is off.
- The "no longer accepts replies" notice is limited to one per address per day, as the reading of "one short reply" in PRD FR16 that prevents backscatter.
- The 50-per-day relay limit counts calendar days in UTC. Messages above it are kept in the Conversation.
- Only the booking's owner is the host. Co-hosts of team events who are listed on the booking are treated as attendees: they can message and cancel, not confirm or decline.
- The booking number in subjects shows attendees a sequential number they do not see today, which reveals roughly how many bookings an instance has. Accepted as in the PRD, since the number gives no access (FR-004).
- The SendGrid secret travels in the delivery address because SendGrid offers nothing else. It must not be written to logs (FR-045).
- PRD open questions are out of scope: pinned messages, a "replied by email" badge, a RESCHEDULE command, and keyword aliases in other languages. Also out of scope, as in the PRD: reading intent with AI, attachments, SMS and WhatsApp replies, and any change to how outgoing email is sent.
- The existing booking emails, cancellation and confirmation behaviour, booking history, background job runner, log clean-up job and feature-flag system are reused. The PRD's component, data-model and provider details (§7–§9) are input for planning, within the requirements above.
- Rollout follows the PRD: flag off on the demo instance from 2027-01-25, beta for the four design partners on 2027-02-22, GA in v6.5 on 2027-04-05 with the flag on where an inbound domain is set.
