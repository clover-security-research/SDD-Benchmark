# Feature Specification: Booking Replies

**Feature Branch**: `001-booking-replies`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: PRD "Booking Replies — just hit Reply" (Mireille Dubois, last updated 2026-12-07, approved for build; beta 2027-02-22, GA in v6.5 on 2027-04-05). Every booking email gets a working reply address. Ordinary replies become messages in the booking's Conversation and are relayed to the other people on the booking; replies starting with CANCEL, CONFIRM or DECLINE carry out that action.

> Where this specification departs from the PRD, the departure and its reason are listed under [Decisions that change the PRD](#decisions-that-change-the-prd). Those entries need the product owner's review.

## Terms

| Term | Meaning |
|---|---|
| **Host** | The Cal.diy user who owns the booking. |
| **Participant** | The host, or anyone with an attendee record on the booking: the attendee, a guest, a seat attendee, or a co-host listed as an attendee. |
| **Personal reply address** | The reply address in the booking emails sent to one participant. It identifies both the booking and that participant, stays the same for all their emails about the booking, and cannot be guessed. |
| **Verified sender** | The reply came to a participant's personal reply address **and** its From address belongs to that same participant. |
| **Outside sender** | The reply came to a valid personal reply address, but its From address does not belong to that participant (an assistant, an alias, a shared inbox). |
| **Unverified sender** | The reply had no usable reply address and was matched another way (booking number or email thread), and its From address belongs to a participant. |
| **Hidden-attendee session** | A seated event whose **Show attendees** setting is off (the default). |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reply to a booking email and reach the other person (Priority: P1)

Priya booked "Intro call" with Tom. She replies to her confirmation: "Running 10 minutes late, sorry!" Tom receives it by email with the booking details, and it appears in the booking's Conversation. Tom replies "No problem" and Priya receives it the same way.

**Why this priority**: This is the core promise. Without it, replies are missed or handled by hand, and every other story depends on it.

**Independent Test**: On an instance with one inbound mail route, create a booking, reply as the attendee and then as the host, and check both inboxes and both Conversation views.

**Acceptance Scenarios**:

1. **Given** a booking with one attendee, **When** the attendee replies to any email about it, **Then** the host receives the text by email as "Priya Nair via Cal.diy" with the booking card, and the message appears in the Conversation in the host's Bookings list and on the booking page.
2. **Given** a relayed message, **When** the host replies to it, **Then** the attendee receives the reply and it joins the same Conversation.
3. **Given** a booking with guests, **When** one participant replies, **Then** every other participant receives exactly one individual email and the sender receives none.
4. **Given** a reply containing quoted history, a signature and two attachments, **When** it is processed, **Then** only the new text is kept and the message says "2 attachments were not included".
5. **Given** a booking that was rescheduled, **When** someone replies to an email sent before the reschedule, **Then** the message lands in the same Conversation, on the current booking.
6. **Given** an event type that hides the organizer's email, **When** the host replies, **Then** neither the relayed email nor the attendee's view of the Conversation reveals any of the host's email addresses.

---

### User Story 2 - The host confirms or declines a request by reply (Priority: P1)

A Ledgerline bookkeeper receives a booking request and replies "CONFIRM". The booking is confirmed, the attendee gets the normal confirmation email and the calendar event is created.

**Why this priority**: Unconfirmed requests are Ledgerline's main problem, and bookkeepers confirmed 71% of requests by reply in the pilot. It is also the action where a mistaken identity does the most harm.

**Independent Test**: Create a booking that requires confirmation. Reply CONFIRM as the host, then repeat on fresh bookings as the attendee and with a forged host From address; only the first may confirm.

**Acceptance Scenarios**:

1. **Given** a booking awaiting confirmation, **When** the host replies "confirm" from their account email or a verified secondary email to their own request email, **Then** the booking is confirmed with the same results as the Confirm button.
2. **Given** a booking awaiting confirmation, **When** the host replies "DECLINE fully booked that week", **Then** it is declined with the reason "fully booked that week".
3. **Given** a booking awaiting confirmation, **When** the attendee sends "CONFIRM" to their own reply address with the From address forged to be the host's, **Then** the booking stays unconfirmed, and nobody but the host receives a way to confirm it.
4. **Given** a booking awaiting confirmation, **When** someone sends "CONFIRM" to the bare address with the right booking number and the host's From address, **Then** the booking stays unconfirmed and the host's address on file receives an email with the usual Confirm and Decline buttons.
5. **Given** a booking that is already confirmed, declined, cancelled or over, **When** the host replies "CONFIRM", **Then** its status does not change and the host is told why.

---

### User Story 3 - Cancel by reply (Priority: P1)

A Northfield patient replies "CANCEL feeling unwell". The booking is cancelled with that reason, the usual cancellation emails go out and the slot opens up.

**Why this priority**: 38% of cancellations in the last weeks of the pilot came by reply. Late-seen cancellations cost Northfield its slots.

**Independent Test**: Cancel by reply as attendee, seat attendee and host on ordinary, seated and card-hold bookings, and compare each result with that same person using their Cancel link.

**Acceptance Scenarios**:

1. **Given** an upcoming booking, **When** a verified attendee replies "CANCEL feeling unwell", **Then** it is cancelled with the reason "feeling unwell", recorded as cancelled by that attendee, and the usual cancellation emails are sent.
2. **Given** a workshop with several occupied seats, **When** one seat attendee replies "CANCEL", **Then** only that person's seat is released; the session and all other seats are unaffected.
3. **Given** the same workshop, **When** the host replies "CANCEL speaker is ill", **Then** the whole session is cancelled, as when the host cancels it in Cal.diy.
4. **Given** a booking whose late-cancellation fee would apply now, **When** the attendee replies "CANCEL", **Then** the booking is not cancelled yet, and the attendee is told a fee applies and gets their own Cancel link, where they can accept it.
5. **Given** an event type that does not allow cancelling, or that requires a reason the sender did not give, **When** an attendee replies "CANCEL", **Then** nothing is cancelled and the sender is told why.
6. **Given** a reply from an outside or unverified sender that starts with "CANCEL", **When** it is processed, **Then** the booking is not cancelled and the text reaches the host as a message.

---

### User Story 4 - One conversation for a workshop session (Priority: P2)

Cohort Studio's host replies to the organizer email for Thursday's 20-seat workshop with a link to the pre-read. Every seat attendee gets it. One attendee replies with a question; everyone in the session sees the question and the host's answer, but attendees who are hidden from each other stay hidden.

**Why this priority**: This is Cohort Studio's main use case, and it has the largest audience for a disclosure mistake.

**Independent Test**: On two seated events, one with Show attendees on and one off, exchange messages and inspect every recipient's email and booking page.

**Acceptance Scenarios**:

1. **Given** a session with 20 seats taken, **When** the host sends a message, **Then** each seat attendee receives it individually.
2. **Given** a hidden-attendee session, **When** a seat attendee asks a question, **Then** the host sees who asked, and other seat attendees see the question from "An attendee", with no name or email address of the asker or of any other attendee.
3. **Given** a session with Show attendees on, **When** a seat attendee asks a question, **Then** the others see the asker's name, and the "In this conversation" line lists the attendees.
4. **Given** a seated booking page opened without a valid seat link for that session, and not by the host, **When** it loads, **Then** no Conversation is shown.
5. **Given** a seat attendee who cancelled or moved to another slot, **When** new messages are sent in the original session, **Then** they no longer receive them and can no longer see that Conversation.

---

### User Story 5 - Connect the operator's own mail setup (Priority: P2)

An operator sets the reply domain, picks Postmark, Mailgun, SendGrid or their own mail server, follows the instructions on the admin page and sees test emails arrive in the inbound log.

**Why this priority**: The feature needs at least one inbound route, and Hartmann & Vogel can only use their own server. The first route is needed for Story 1; the other three can follow independently.

**Independent Test**: For each option, follow only the admin page's instructions, send a test reply and see it processed. Then post the same content without valid credentials and see it refused.

**Acceptance Scenarios**:

1. **Given** no reply domain is configured, **When** booking emails are sent, **Then** they are exactly as they are today and inbound mail is not accepted.
2. **Given** a configured provider, **When** it delivers a reply with valid credentials, **Then** the reply is processed and appears in the admin log.
3. **Given** any of the four routes, **When** a delivery arrives with missing or wrong credentials, or no credential is configured for that route, **Then** it is refused and has no effect on any booking.
4. **Given** an operator moving between providers with credentials set for both, **When** the old provider delivers queued replies, **Then** they are processed normally.
5. **Given** an operator who runs their own mail server, **When** they follow the setup instructions, **Then** replies are delivered without any third-party mail provider.

---

### User Story 6 - Replies from someone else, or without the reply address (Priority: P2)

Tom's assistant answers a forwarded request email: "Tom is out Friday, can we move this?" Tom receives it, marked as coming from outside the booking. Separately, a phone client strips the reply address from an attendee's reply, and it still reaches the host through the booking number.

**Why this priority**: 31% of pilot replies came from another address and 6% without a usable reply address. Losing them would break the core promise.

**Independent Test**: Reply from an address not on the booking, and separately to the bare address with only the booking number; check who receives and sees each.

**Acceptance Scenarios**:

1. **Given** a forwarded booking email, **When** an outside sender replies to it, **Then** only the host receives and sees the message, marked with the sender's address and "not on this booking".
2. **Given** a reply to the bare address with a valid booking number, **When** its From address belongs to a participant, **Then** only the host receives and sees it, marked "sender not verified".
3. **Given** an email to the bare address with a guessed booking number, **When** its From address is not on that booking, **Then** nobody on the booking is contacted and the sender gets the same generic notice as for a number that does not exist.

---

### User Story 7 - Hosts and event types can turn replies off (Priority: P3)

A host turns off **Let people reply to booking emails**, or turns off **Booking Replies** for one event type.

**Why this priority**: Needed for control, but the default suits most hosts.

**Independent Test**: Toggle each setting, trigger booking emails and reply to an older one.

**Acceptance Scenarios**:

1. **Given** the host setting is off, **When** booking emails are sent for any of their event types, **Then** they carry no Booking Replies address and behave as today.
2. **Given** the event type setting is off, **When** someone replies to an older email for it, **Then** they get "This address no longer accepts replies" and nothing is saved, relayed or carried out.

---

### User Story 8 - Write from the Conversation panel (Priority: P3)

The host opens a booking in their Bookings list and writes a message there instead of replying by email.

**Why this priority**: Convenient, but email already covers the need.

**Independent Test**: Post from the panel and check that recipients get the same email as for a host reply.

**Acceptance Scenarios**:

1. **Given** the host has a booking open, **When** they send a message from the panel, **Then** it is relayed and shown exactly as their email reply would be.
2. **Given** a signed-in user who is not the booking's host, **When** they try to post to its Conversation, **Then** they are refused.

### Edge Cases

- **Reply with only quoted text, a signature or nothing**: ignored; no message and no command.
- **"Cancel" inside a sentence** ("Please cancel, I'm sick"): a message, because the keyword is not the first word. "Cancel my last note" starts with the keyword and does cancel; the cancellation emails make this visible.
- **Near-miss keyword** ("CANCLE"): relayed as a message, and a verified sender is told which keyword to use.
- **Same email delivered twice**, or a provider retry after a slow response: one message, one relay and one action.
- **Two people act at once** (host confirms while the attendee cancels): the second action is checked against the booking's state at that moment and may fail with a notice.
- **One person holds two seats in a session**: each seat's emails have their own reply address, so CANCEL releases only the seat that email was about.
- **A reply addressed to several bookings' reply addresses**: no command is carried out, no message is saved, and the sender is asked to reply to one booking at a time.
- **The host changes** (booking reassigned): the previous host's reply address stops carrying host rights immediately.
- **Two auto-responders answer each other**: auto-replies are ignored, and daily limits stop anything that is not recognised as one.
- **Participants without a real email address** (phone-only bookings): skipped when relaying.
- **A sender types their own name into a message in a hidden-attendee session**: what they write is relayed as written; the email tells them their words are shared but their name and address are not.
- **A long reply**: text over 10,000 characters is cut, and the message says so.
- **Messages after the booking ended or was cancelled**: still accepted and relayed to the people still on the booking.

## Requirements *(mandatory)*

### Functional Requirements

#### Reply addresses and subjects

- **FR-001**: While Booking Replies is active for a booking, every email about that booking to a participant MUST carry that participant's personal reply address as its only reply address. The From address MUST stay as configured today.
- **FR-002**: A participant's personal reply address MUST be the same in all their emails about a booking and MUST carry over when the whole booking is rescheduled. All participants' addresses for a booking MUST lead to the same Conversation.
- **FR-003**: Personal reply addresses MUST be random and infeasible to guess, and MUST NOT be derivable from the booking number, the booking link or another participant's address.
- **FR-004**: The system MUST treat a personal reply address as a secret of its recipient: never show it to other participants, remove any reply address from message text before saving or relaying, and mask it in logs and on the admin page.
- **FR-005**: A participant's address MUST stop identifying them once they are no longer on the booking. Rights MUST be checked against the booking as it is when the reply is processed. A seat attendee who moves to another slot MUST get a new address for that slot.
- **FR-006**: Booking email subjects MUST end with the booking number, for example `[#48213]`, and the same number MUST be visible to the host in the Bookings list.
- **FR-007**: Existing bookings MUST get reply addresses the next time an email is sent for them.

#### Matching a reply and its sender

- **FR-008**: The system MUST match a reply to a booking by personal reply address first. If there is no usable one, it MUST use the booking number in the subject, then the email thread the reply belongs to.
- **FR-009**: The system MUST compare the From address, ignoring letter case, with the host's account email and verified secondary emails, and with attendee records. An unverified secondary email MUST NOT count.
- **FR-010**: The system MUST classify each reply as from a verified, outside or unverified sender, as defined under Terms. A booking number, an email thread or a From address alone MUST NOT make a sender verified.
- **FR-011**: A reply without a usable reply address whose From address is not on the matched booking MUST NOT be saved to the booking or relayed. The sender MUST get the generic notice (FR-036).
- **FR-012**: Email authentication results MUST be kept in the inbound log for troubleshooting. A failed result MUST NOT cause a reply to be dropped, and a passed result MUST NOT grant any rights.

#### Reading a reply

- **FR-013**: The system MUST use only the new text above quoted history, without the signature, converting HTML-only replies to plain text. Messages MUST be stored and displayed as plain text, never as active content.
- **FR-014**: Attachments MUST be dropped, and the message MUST state how many were not included.
- **FR-015**: A reply MUST be a command only if its first word is exactly CANCEL, CONFIRM or DECLINE, ignoring letter case and trailing punctuation. For CANCEL and DECLINE, the rest of the first line is the reason. Everything else is a message.
- **FR-016**: Auto-replies, out-of-office replies and bounces MUST be ignored and MUST NOT trigger any email.
- **FR-017**: Each inbound email MUST take effect at most once, however often it is delivered or retried.

#### Commands

- **FR-018**: Commands MUST be carried out only as follows:

  | Sender | Message goes to | CANCEL | CONFIRM / DECLINE |
  |---|---|---|---|
  | Verified host | Everyone else on the booking | Whole booking | Yes |
  | Verified attendee or guest | Everyone else on the booking | Whole booking | No |
  | Verified seat attendee | Everyone else in the session | Own seat only | No |
  | Unverified sender | Host only | No | No |
  | Outside sender | Host only | No | No |

- **FR-019**: A command from a sender who may not use it MUST be handled as a message from that sender, and the sender MUST get a notice (FR-033).
- **FR-020**: When an unverified sender uses a command that the participant they claim to be could use, the system MUST NOT carry it out. It MUST email that participant's address on file, not the reply's origin, with the participant's usual buttons or link to finish the action.
- **FR-021**: A command MUST be carried out with the identity and rights of the verified sender, never with the host's rights on someone else's behalf. Its outcome MUST equal that person using the matching button or link in their own booking email, including seats, recurring bookings, refunds, fees, notifications, calendar updates and integrations.
- **FR-022**: CANCEL MUST follow every rule that applies to the Cancel link: cancelling disabled, reason required, booking already cancelled and booking already ended.
- **FR-023**: If cancelling now would charge the attendee a late-cancellation fee, a CANCEL reply MUST NOT cancel or charge. The attendee MUST be told and sent their own Cancel link, where the fee is shown and accepted. Cancellation by the host MUST remain free of this fee.
- **FR-024**: CONFIRM and DECLINE MUST take effect only on a booking that is waiting for confirmation and has not ended. They MUST NOT revive a cancelled or declined booking.
- **FR-025**: Every command attempt, successful or not, MUST be recorded in the booking's audit history with the actual sender, their classification, the source "email reply" and the result. The Conversation MUST show carried-out commands, for example "Cancelled by reply from …", under the visibility rules in FR-029 and FR-030.

#### Conversation and relay

- **FR-026**: Messages MUST be saved on the booking and shown in a Conversation panel in the host's booking details and on the booking page. When a booking is rescheduled as a whole, its Conversation MUST continue on the new booking.
- **FR-027**: Messages from verified senders MUST be relayed to every other participant, one individual email per recipient. Messages from outside and unverified senders MUST be relayed to the host only and shown only to the host, clearly marked. If the unverified sender claims to be the host, the email MUST explain how to send the message on from the panel.
- **FR-028**: A relayed email MUST contain the sender label "<name> via Cal.diy", the recipient's **own** personal reply address, the message text, a booking card with only the recipient's own links, and an "In this conversation" line. Names of participants MUST come from the booking, not from the incoming email.
- **FR-029**: No relayed email, notice, "In this conversation" line or Conversation view may show a person's name, email address or presence to someone who cannot already see it on their own booking page. This includes the host's email when the event type hides it; a host's secondary email MUST never be shown to others.
- **FR-030**: In a hidden-attendee session, seat attendees MUST see messages from other seat attendees as from "An attendee". Their "In this conversation" line MUST name only the host and themselves, and state that other attendees of the session also receive messages but names and addresses are hidden. The host MUST see full names and addresses.
- **FR-031**: On a seated event, the Conversation MUST be per time slot. On the booking page it MUST be visible only to the host or through a valid seat link belonging to that session. On other events it MUST be visible to anyone who can open the booking page, as the booking's details are today. These rules MUST be enforced where messages are supplied, not only in what the page displays.
- **FR-032**: The host MUST be able to send messages from the panel with the same recipients, format and limits as an email reply. Only the booking's host may do so.

#### Notices and limits

- **FR-033**: When a command cannot be carried out, the system MUST tell the sender what went wrong. A verified sender's notice MUST include the booking card as that person is allowed to see it. A notice to an outside sender MUST contain no booking details, action buttons or personal links.
- **FR-034**: Confirm and Decline buttons, and any link that carries the right to confirm or decline, MUST be sent only to the host's address on file and only while the booking is waiting for confirmation.
- **FR-035**: If a reply's first word is one typing mistake away from a keyword (one letter added, missing, changed or swapped), it MUST be handled as a message, and a verified sender MUST also be told the exact keyword.
- **FR-036**: Replies to an unknown address, to a booking with Booking Replies turned off, or covered by FR-011 MUST all get the same short notice, "This address no longer accepts replies", which MUST NOT reveal whether a booking exists.
- **FR-037**: At most 50 messages per booking per day MUST be relayed, of which at most 10 may come from outside and unverified senders together. Messages over the limit MUST still be saved and visible in the panel, and the host MUST be told once that day.
- **FR-038**: Notices, including emails under FR-020, MUST be limited to 5 per recipient address per day and MUST NOT quote the incoming email.

#### Settings and administration

- **FR-039**: Hosts MUST have a general setting **Let people reply to booking emails**, on by default. Event types MUST have a **Booking Replies** setting, on by default, which has no effect while the host setting is off.
- **FR-040**: When Booking Replies is not active for a booking, its emails MUST behave exactly as they do today, including existing reply addresses.
- **FR-041**: An event type with its own custom reply-to address MUST keep that address, and Booking Replies MUST be inactive for it until the custom address is removed. The event type settings MUST explain this.
- **FR-042**: Booking Replies MUST be off on an instance until the operator sets a reply domain, and MUST also be controllable by an instance-wide feature flag that is off until GA.
- **FR-043**: A page available only to instance admins MUST show the selected provider, the reply domain, which routes have credentials configured, setup instructions, and the last 50 inbound emails with their status. It MUST NOT display credentials or message text.

#### Receiving mail

- **FR-044**: The system MUST accept inbound mail through Postmark, Mailgun, SendGrid and the operator's own mail server, with equivalent results.
- **FR-045**: Every inbound route, **including the own-mail-server route**, MUST verify a credential before reading, logging or processing a delivery. A route without a configured credential MUST refuse everything. Refusals MUST be counted for the operator without storing the email's content.
- **FR-046**: Any route with a configured credential MUST keep working regardless of which provider is selected, so operators can migrate without losing replies.
- **FR-047**: Deliveries whose signature carries a time MUST be refused when that time is more than 15 minutes from the present or the signature was already used, except for a provider's genuine retry of a delivery that was not accepted.
- **FR-048**: The delivered script and instructions for own mail servers MUST include setting the credential, and MUST keep it out of command lines and logs. Credentials MUST NOT appear in application logs.
- **FR-049**: Accepted deliveries MUST be acknowledged within 10 seconds, independent of processing. Failed processing MUST be retried up to 3 times with increasing delays and then marked failed in the log. Emails over 25 MB MUST be refused.

#### Data and measurement

- **FR-050**: Inbound log entries MUST be deleted after 30 days. The full incoming email MUST be deleted once processing finishes or finally fails. Message text MUST NOT appear in application logs or the inbound log.
- **FR-051**: Messages MUST be deleted when their booking is deleted.
- **FR-052**: The system MUST make measurable: bookings with a reply, share of cancellations and confirmations made by reply, replies by matching method and sender classification, refused deliveries, processing failures and relay failures.

### Key Entities

- **Conversation**: All messages of one booking (one time slot on a seated event), continuing through a reschedule of the whole booking.
- **Message**: One reply or panel message. Has the sender's kind and classification, name and address, text, time, any command and its result, and who may see it (everyone in the Conversation, or host only).
- **Personal reply address**: Links one participant to one booking. Secret to that participant, and valid while they are on the booking.
- **Inbound log entry**: A troubleshooting record of one accepted inbound email: provider, time, From, masked recipients, subject, authentication results, status, matched booking and error. No message text.
- **Command audit entry**: Who attempted which command on which booking, when, and with what result.
- **Reply settings**: The host's and the event type's on/off choices, and the instance's reply domain, selected provider and route credentials.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 98% of genuine replies to booking emails (excluding auto-replies) are matched to the right booking without operator help.
- **SC-002**: 95% of replies reach their recipients' mail servers within 2 minutes of arriving, and 99% within 10 minutes.
- **SC-003**: In acceptance tests covering forged From addresses, guessed booking numbers, forwarded emails and unauthenticated deliveries, no booking is confirmed, declined or cancelled by anyone but a verified sender with that right.
- **SC-004**: In tests of hidden-attendee sessions and hidden organizer emails, no email or booking page view reveals a name or address that the viewer's booking page does not already show.
- **SC-005**: For every combination of sender, booking type and payment type tested, a command by reply gives the same final result as the matching button used by the same person, and no late-cancellation fee is charged without the attendee accepting it.
- **SC-006**: During beta, at least 30% of cancellations and 60% of confirmations at participating design partners are made by reply (pilot: 38% and 71%).
- **SC-007**: Operators of beta instances forward no booking replies by hand (survey median before: 23 replies per week per instance).
- **SC-008**: An operator can set up any of the four mail options using only the admin page's instructions and see a test reply processed within 30 minutes.
- **SC-009**: Redelivering the same email 10 times yields one message, one relayed email per recipient and one action.

## Assumptions

### Decisions that change the PRD

Each was decided without the PRD's author, because two parts of the PRD conflict or because the literal text would break one of its goals.

1. **One reply address per person per booking, not one per booking** (PRD FR2, §8). A From address is easy to forge. With one shared address, an attendee could write to it as the host and confirm their own request, which breaks G4. A personal address shows that the sender received that person's email, which already contains the same buttons. Everyone still shares one Conversation, each person still sees one unchanging address, and no email is dropped for failing DMARC. It also tells which seat a CANCEL is for.
2. **Commands need a verified sender; the From address alone is enough only for host-only messages** (PRD §2.2, FR4, FR8). Booking numbers are sequential, so matching by number proves nothing. The roughly 6% of replies without a usable address still reach the host, and commands among them can be finished in one click from the address on file. Commands from the 31% who write from another address reach the host as messages, as the PRD intended.
3. **Email to a booking number from a stranger is not delivered** (PRD G1, FR4). Otherwise anyone could write to every host by counting upwards. The sender is told that the address does not accept the reply.
4. **Commands run as the sender, not as the organizer** (PRD §7.2). Today, cancelling with the organizer's identity waives the late-cancellation fee and, on seated events, cancels the whole session instead of one seat.
5. **A CANCEL that would trigger a late fee needs one more click** (PRD Flow B). The cancel page today requires attendees to accept the fee first, and replying should not skip that. Cancelling outside the fee window works by reply alone.
6. **Hidden attendees stay hidden** (PRD FR10–FR12, Flow D, against G5). In sessions with Show attendees off, the shared thread stays, but attendees appear as "An attendee" and the "In this conversation" line names only the host and the recipient.
7. **Confirm and Decline buttons go only to the host** (PRD FR15, against G4). FR15 would send them to whoever sent a failed command, including attendees and outsiders.
8. **Host-only messages are also hidden on the booking page** (PRD FR9, FR10). Outside messages are relayed only to the host, so showing them to attendees in the panel would undo that.
9. **The own-mail-server route needs a credential** (PRD §9). Without one, anyone who can reach the instance could submit forged mail, on every instance, since all routes stay live. It is set once in the mail server's configuration and is separate from Cal.diy's other secrets, so rotating those breaks nothing.
10. **Routes stay live only if they have a credential** (PRD §11.1). This keeps migration working without opening routes the operator never set up.
11. **Off means "as today", not "no reply address"** (PRD §10). Contrary to the PRD's premise, many booking emails already direct replies to the organizer, other attendees or a custom address. Removing that would make things worse for hosts who opt out. For the same reason, a custom reply-to address takes precedence (FR-041).

### Other assumptions

- A command from someone who may not use it is both relayed as a message (PRD FR8) and answered with a notice (PRD FR15).
- Only the booking's owner counts as host for commands and panel messages. Co-hosts on a team booking are treated as attendees.
- Guests may cancel the whole booking, as their Cancel link allows today. On recurring bookings, commands cover the same occurrences as the buttons in the booking emails.
- Seat attendees who join later can read earlier messages of the session, so that late bookers get the pre-read.
- Anyone holding a non-seated booking's link can read its Conversation, as they can see its attendees today.
- Emails to people who are not participants, such as admin notifications, get no reply address.
- **Attendee reminder emails**: this repository was found to send reminders to organizers about unanswered requests, but no reminder email to attendees. Northfield's flow needs one. Building it is outside this feature; if one exists or is added, FR-001 applies to it.
- **Audit history**: the repository has booking audit records, but its cancel and confirm paths were not found to write them. Recording commands (FR-025) is therefore new work, not a side effect of reusing those paths.
- The booking number was not found in the Bookings list today, so showing it there is part of this feature (FR-006).
- The provider or the operator's mail server filters spam before delivery.
- The limits of 10 outside messages per day, 5 notices per day, 15 minutes and 25 MB are chosen defaults that the PRD does not specify.

### Out of scope

- AI interpretation of replies, attachments, a RESCHEDULE command, SMS and WhatsApp replies, and changes to how outgoing email is sent.
- The PRD's open questions, deferred past GA: pinned messages, a "replied by email" badge, RESCHEDULE and German or French keywords. The keywords are English only at GA.

### Dependencies

- A domain or subdomain whose incoming mail the operator can route to a provider or their own server.
- Existing cancellation, confirmation, payment, seat, email, background-task, feature-flag and booking audit capabilities.
- Northfield's payment and seated-event review on 2027-03-15, before GA.
