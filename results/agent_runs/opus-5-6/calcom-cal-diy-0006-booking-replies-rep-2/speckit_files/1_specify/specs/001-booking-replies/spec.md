# Feature Specification: Booking Replies

**Feature Branch**: `001-booking-replies`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Booking Replies — just hit Reply" (Mireille Dubois, last updated 2026-12-07). Every booking email gets a working reply address. Ordinary replies become messages in the booking's Conversation and are relayed to the other people on the booking; replies starting with CANCEL, CONFIRM or DECLINE perform that action. Works with Postmark, Mailgun, SendGrid and an operator's own mail server.

References such as "PRD FR4" or "G5" point to the source PRD. Where this specification departs from the PRD's literal text, the departure and its reason are listed under [Departures from the PRD](#departures-from-the-prd).

## Terms

- **Host**: the Cal.diy user who owns the booking.
- **Participant**: the host, attendee, guest or seat attendee on a booking.
- **Outside address**: a sender who is not recognised as a participant.
- **Personal reply address**: the reply address given to one participant for one booking. It is known only to that participant.
- **Verified participant**: a sender whose reply arrived at a participant's personal reply address *and* whose From address is one of that same participant's addresses.
- **Unverified reply**: a reply matched to a booking only by booking number or by reference to an earlier email, without a personal reply address.
- **Hidden-attendee session**: a seated event whose **Show attendees** setting is off (the default).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reply with a message (Priority: P1)

Priya replies to her confirmation email: "Running 10 minutes late, sorry!" Tom, the host, receives it by email and sees it in the booking's Conversation. Tom replies "No problem" and Priya receives it. Neither installs anything or signs in to reply.

**Why this priority**: This is the core problem: replies are lost or hand-forwarded today. It delivers value without any commands.

**Independent Test**: Create a booking, reply to the confirmation from the attendee's mailbox, and check that the host gets the relayed email and both see the message in the Conversation. Reply as the host and check the reverse.

**Acceptance Scenarios**:

1. **Given** a booking between Priya and Tom, **When** Priya replies to her confirmation, **Then** Tom receives an email from "Priya Nair via Cal.diy" with her text and the booking card, and the message appears in the Conversation for both.
2. **Given** that relayed email, **When** Tom replies to it, **Then** Priya receives his text and Tom receives no copy.
3. **Given** a booking with one attendee and two guests, **When** the attendee replies, **Then** the host and both guests each get a separate email.
4. **Given** a reply containing quoted history and a signature, **When** it is processed, **Then** only the new text is kept.
5. **Given** a host who replies below the quoted request email, **When** the message is relayed, **Then** no Confirm, Decline, Cancel or seat link from the quoted email reaches anyone.
6. **Given** a reply with one attachment, **When** it is relayed, **Then** the attachment is absent and the message says "1 attachment was not included".
7. **Given** a booking that has been rescheduled, **When** a participant replies to an email sent before or after the change, **Then** the message lands in the same Conversation, on the current booking.

---

### User Story 2 - Cancel by reply (Priority: P1)

A Northfield patient replies to a reminder: "CANCEL feeling unwell". The booking is cancelled with that reason, everyone gets the usual cancellation emails, and the slot is free immediately.

**Why this priority**: Late-noticed cancellations cost partners bookable slots; 38% of cancellations came by reply in the pilot.

**Independent Test**: Reply CANCEL as an attendee, as a host and as one seat attendee, and compare each result with pressing that person's own Cancel link.

**Acceptance Scenarios**:

1. **Given** an upcoming booking, **When** its attendee replies "CANCEL feeling unwell", **Then** the booking is cancelled with reason "feeling unwell", attributed to the attendee, and the Conversation records it.
2. **Given** a 20-seat session, **When** one seat attendee replies CANCEL, **Then** only that person's seat is cancelled and the other 19 seats are unaffected.
3. **Given** the same session, **When** the host replies "CANCEL venue flooded", **Then** the whole session is cancelled, as with the host's Cancel link.
4. **Given** a card hold with a late-cancellation fee, **When** the patient cancels by reply inside the fee window, **Then** the fee applies exactly as if the patient had pressed Cancel; **When** the host cancels by reply, **Then** it applies exactly as for a host cancellation.
5. **Given** an event type that does not allow cancellation, or requires a reason that was not given, **When** CANCEL arrives, **Then** nothing is cancelled and the sender is told why.
6. **Given** an outside address or an unverified reply, **When** it starts with CANCEL, **Then** nothing is cancelled and the text is passed to the host as a message.

---

### User Story 3 - Confirm or decline by reply (Priority: P1)

A Ledgerline bookkeeper receives a booking request and replies "CONFIRM". The booking is confirmed, the attendee gets the normal confirmation, and the calendar event is created.

**Why this priority**: Bookkeepers confirmed 71% of requests by reply in the pilot. It is also the most sensitive action: only the host may decide (G4).

**Independent Test**: Reply CONFIRM and DECLINE as the host; then attempt the same as an attendee, as an outside address, and as an attendee whose email claims to be from the host.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** the host replies CONFIRM to their own request email, **Then** the result is the same as pressing Confirm.
2. **Given** a pending request, **When** the host replies "DECLINE fully booked", **Then** it is declined with reason "fully booked".
3. **Given** a pending request, **When** the attendee writes to the attendee's reply address with the host's address in the From line and the text CONFIRM, **Then** the booking stays pending and the message is not shown as coming from the host.
4. **Given** a pending request, **When** anyone emails the bare address with the correct booking number and the host's address in the From line, **Then** the booking stays pending.
5. **Given** a booking that is confirmed, cancelled, declined or already over, **When** the host replies CONFIRM or DECLINE, **Then** its status does not change and the host is told why.

---

### User Story 4 - One thread per workshop session (Priority: P2)

Cohort Studio's host replies to the organizer email for a 20-seat session with a pre-read link. Every seat attendee gets it. One asks a question; the host and the other attendees see the question, and the host answers once. Attendees who are hidden from each other stay hidden.

**Why this priority**: It is the main ask of one design partner and builds on Story 1. It must not reveal attendees to each other.

**Independent Test**: Run a thread on a session with Show attendees off, then on. Inspect every email and Conversation view for names and addresses.

**Acceptance Scenarios**:

1. **Given** a session with 20 seats taken, **When** the host sends a message by reply or from the Conversation panel, **Then** each seat attendee gets their own email.
2. **Given** a hidden-attendee session, **When** a seat attendee sends a question, **Then** other seat attendees receive the text from "An attendee via Cal.diy", with no name, address or other identifying detail, while the host sees who asked.
3. **Given** a hidden-attendee session, **When** a seat attendee reads the "In this conversation" line, **Then** it names the host and themselves and says that other attendees of the session also receive messages, with no names, addresses or count.
4. **Given** a session with Show attendees on, **When** a seat attendee sends a question, **Then** other seat attendees see the sender's name.
5. **Given** a seated booking page opened without a valid seat link for that booking, and not by its host, **When** it loads, **Then** no Conversation content is shown.
6. **Given** a relayed email, **When** a seat attendee uses its links, **Then** the links act only on their own seat.

---

### User Story 5 - Replies from other addresses (Priority: P2)

Tom's assistant replies from their own address: "Tom is out Friday, can we move this?" The message reaches Tom, marked "from sam@…", and nobody else.

**Why this priority**: 31% of pilot replies came from an unexpected address and 6% had no usable reply address. These must reach a person without gaining a participant's powers.

**Independent Test**: Send replies from an unknown address, to the bare address with a booking number, and with neither; check recipients and labels.

**Acceptance Scenarios**:

1. **Given** a participant's personal reply address, **When** an unknown address writes to it, **Then** only the host receives the message, labelled with the actual sender address.
2. **Given** that message, **When** an attendee opens the booking page, **Then** it is not shown there.
3. **Given** a reply to the bare address with a valid booking number, **When** the From line matches a participant, **Then** the host alone receives it, marked as unverified, and it is not relayed under that participant's name.
4. **Given** a reply that matches no booking, **When** it is processed, **Then** the response is the same whether or not a guessed booking number exists.

---

### User Story 6 - Clear help when a reply cannot be used (Priority: P2)

A host mistypes "CONFRIM". They get a short email saying what went wrong, with the booking card and one-click buttons to finish.

**Why this priority**: Without feedback, people believe an action happened when it did not.

**Independent Test**: Trigger each failure as host, attendee and outside address, and compare the notices.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** the verified host's command fails, **Then** the notice goes to the host's address on file with the booking card and Confirm and Decline buttons.
2. **Given** a pending request, **When** an attendee replies CONFIRM, **Then** the text is treated as a message and the attendee's notice explains that only the host can confirm, with no Confirm or Decline button or link.
3. **Given** a failed command from an outside address, **When** the notice is sent, **Then** it contains no booking details and no action links.
4. **Given** an automatic reply or bounce, **When** it arrives, **Then** nothing is relayed, executed or answered.
5. **Given** Booking Replies is off for the booking, **When** someone replies to an older email, **Then** they get "This address no longer accepts replies" and nothing is saved or executed.

---

### User Story 7 - Host controls (Priority: P2)

A host turns **Let people reply to booking emails** off for everything, or **Booking Replies** off for one event type.

**Why this priority**: The feature is on by default, so hosts need a way out.

**Independent Test**: Toggle each setting and inspect new emails and replies to old ones.

**Acceptance Scenarios**:

1. **Given** the host setting is off, **When** a booking email is sent, **Then** it has the reply behaviour it has today, without Booking Replies.
2. **Given** the host setting is on and one event type is off, **When** emails are sent, **Then** only that event type is excluded.
3. **Given** an event type with a custom reply-to address, **When** booking emails are sent, **Then** the custom address is kept, and the event type setting explains that Booking Replies is inactive because of it.

---

### User Story 8 - Set up and troubleshoot inbound email (Priority: P2)

An operator connects Postmark, Mailgun, SendGrid or their own mail server, follows the instructions on the admin page, and sees recent inbound emails with their status.

**Why this priority**: Nothing works until inbound email does, and Hartmann & Vogel cannot use a hosted provider.

**Independent Test**: Configure each provider in turn, send genuine and forged deliveries, and inspect the admin page.

**Acceptance Scenarios**:

1. **Given** a configured provider, **When** it delivers a genuine email, **Then** the email is accepted and listed with its status.
2. **Given** any inbound method, including the operator's own mail server, **When** a delivery lacks valid proof that it comes from the configured source, **Then** it is rejected and has no effect.
3. **Given** an inbound method whose credentials are not configured, **When** anything is delivered to it, **Then** it is rejected.
4. **Given** a migration with credentials for both old and new methods configured, **When** queued replies arrive through the old one, **Then** they are processed.
5. **Given** a user who is not an instance admin, **When** they request the page or its data, **Then** access is refused.
6. **Given** the inbound domain is not set, **When** booking emails are sent, **Then** they are unchanged from today.

### Edge Cases

- **Same delivery twice** (provider retry or processing retry): one message, one action, one set of emails.
- **Reply to two booking addresses at once**, or an address that conflicts with the subject's booking number: the personal reply address wins over the number; two different personal addresses make the reply unverified, and it goes only to the host of a booking that can be determined unambiguously.
- **Reply address belongs to a different person than the From line** (for example an attendee's assistant, or a spoofed host): treated as an outside address, even if the From line matches another participant.
- **One email address holds several roles or seats**: the personal reply address decides which role or seat is meant.
- **Host changed, attendee removed, or seat cancelled**: that person's reply address loses its powers on the booking immediately, and they receive no further relays. A new host gets their own.
- **One seat is rescheduled to another session**: that person moves to the other session's Conversation and stops receiving the first.
- **Host replies "yes" to a request**: this is a message, not a command. The relayed card still shows the booking as awaiting confirmation.
- **"Cancel" as the start of a sentence** ("Cancel my last note, I'll be there"): it is a command, because the first word is an exact keyword.
- **Recurring bookings**: a command covers what the matching button in that email covers; if that cannot be determined, nothing is done and the sender receives the links.
- **CONFIRM on an unpaid booking**: behaves like the Confirm button.
- **Empty reply** (only quote, signature or attachment): no command runs. If there was an attachment the note is relayed; otherwise the reply is ignored.
- **Very long reply**: cut at 10,000 characters with a visible note.
- **Hostile content** (markup, scripts, line breaks in names or subjects): shown as plain text and unable to change an email's headers or layout.
- **Address without a real mailbox** (phone-only attendee): skipped when relaying.
- **More than 50 messages in a day**: further messages are saved in the Conversation but not emailed; the host is told once that day.

## Requirements *(mandatory)*

### Functional Requirements

#### Reply addresses and matching

- **FR-001**: While Booking Replies is active for a booking, every organizer and attendee email about it, including reminders, MUST carry a reply address on the instance's inbound domain. The From address MUST remain as it is today.
- **FR-002**: Each participant MUST get their own personal reply address per booking, the same in every email they receive about that booking, including after a reschedule. All of a booking's addresses MUST lead to one Conversation.
- **FR-003**: Personal reply addresses MUST be infeasible to guess, and MUST NOT be shown to anyone but their owner: not to other participants, in the Conversation, or readable in the admin log.
- **FR-004**: Booking email subjects MUST end with the booking number, for example `[#48213]`. The number identifies a booking but MUST NOT grant any permission.
- **FR-005**: A reply MUST be matched by personal reply address first, then by booking number in the subject, then by reference to an earlier email. Replies matched by the last two are unverified replies.
- **FR-006**: Bookings that exist when the feature is enabled MUST get reply addresses the next time an email is sent for them.

#### Recognising the sender

- **FR-007**: A sender MUST be treated as a participant only if they are a verified participant. The host's addresses are the account email and verified secondary emails; other participants' address is the one on their booking record.
- **FR-008**: Every other sender MUST be treated as an outside address or unverified reply. A From line, booking number or mail authentication result alone MUST NOT confer a participant's identity or permissions.
- **FR-009**: Failed or missing mail authentication results MUST NOT cause a reply to be dropped; they are recorded for troubleshooting only.

#### Reading a reply

- **FR-010**: The system MUST use only the new text of the reply, excluding quoted history and signatures, and MUST convert HTML-only replies to text.
- **FR-011**: Before a message is saved or shown, the system MUST remove any booking action links (confirm, decline, cancel, reschedule, seat links) that remain in it.
- **FR-012**: If the first word is CANCEL, CONFIRM or DECLINE, ignoring case and trailing punctuation, the reply MUST be read as a command. For CANCEL and DECLINE the rest of the first line is the reason. Everything else is a message.
- **FR-013**: Attachments MUST be dropped, with a note stating how many were not included.

#### Commands

- **FR-014**: Permissions MUST be:

  | Sender | Message reaches | CANCEL | CONFIRM / DECLINE |
  |---|---|---|---|
  | Verified host | Everyone on the booking | Yes, whole booking or session | Yes |
  | Verified attendee or guest | Everyone on the booking | Yes, the booking | No |
  | Verified seat attendee | Everyone in the session | Yes, own seat only | No |
  | Outside address | Host only | No | No |
  | Unverified reply, whoever it claims to be from | Host only | No | No |

- **FR-015**: A command from a sender who may not use it MUST be handled as a message under FR-014, and the sender MUST be told it was not carried out (FR-029).
- **FR-016**: A command MUST have the same effects as the same person using the matching button: notifications, webhooks, calendar changes, refunds, fees and automations. It MUST be carried out and evaluated as the sender, not as the host, when deciding fees, required reasons and attribution.
- **FR-017**: All existing rules for the action MUST apply, including event types that disallow cancellation, required cancellation reasons, and bookings already ended.
- **FR-018**: CONFIRM and DECLINE MUST take effect only while the booking is awaiting confirmation.
- **FR-019**: Every attempted command MUST be recorded in the booking's history with its source (email reply), the sender's address and the outcome.

#### Conversation and relay

- **FR-020**: Messages MUST be saved on the booking and shown in a Conversation panel in the host's booking details and on the booking page. No account is needed to view it on the booking page.
- **FR-021**: Each message MUST be relayed according to FR-014, one separate email per recipient, never to the sender.
- **FR-022**: A relayed email MUST show "<sender name> via Cal.diy" as sender name, carry the *recipient's own* reply address, and contain the message, the booking card (title, time, location, links) and an "In this conversation" line. For outside and unverified senders, the actual address MUST be shown and labelled.
- **FR-023**: The booking card and its links MUST be those the recipient would get in their own booking emails. Confirm and Decline links MUST only ever go to the host's address on file.
- **FR-024**: No relayed email, notice or Conversation view may reveal a name, address or detail that its viewer could not already see on their booking page. In particular:
  - in a hidden-attendee session, seat attendees MUST NOT learn other attendees' names, addresses or number, including from command entries;
  - where the event type hides the host's email, only the host's name is shown;
  - messages from outside and unverified senders are visible to the host only.
- **FR-025**: The booking page MUST show the Conversation only to those entitled to it: for seated events, the host or the holder of a valid seat link belonging to that booking.
- **FR-026**: On a seated event, all seats in a time slot MUST share one Conversation.
- **FR-027**: The host MUST be able to send a message from the Conversation panel, relayed under the same rules. The panel MUST state who will receive it.

#### Replies that cannot be used

- **FR-028**: Automatic replies, out-of-office messages and bounces MUST be ignored and MUST NOT trigger any email. Relay emails and notices MUST themselves be marked as automatic so other systems do not auto-answer them.
- **FR-029**: When a command cannot be carried out, the sender MUST get a notice saying why:
  - a participant's notice goes to their address on file and includes their own booking card;
  - only the host's notice includes Confirm and Decline buttons, and only while the booking awaits confirmation;
  - if a reply came from any other address, that address gets a generic notice without booking details or links. An unverified reply claiming to be from a participant is answered only at that participant's address on file.
- **FR-030**: A one-line reply whose first word is a near miss of a keyword (one letter added, missing, wrong or swapped) MUST be handled as a message and also trigger the FR-029 notice.
- **FR-031**: Replies to an unknown address, or for a booking where Booking Replies is off, MUST get the single notice "This address no longer accepts replies". Notices to outside senders MUST NOT reveal whether a booking exists.
- **FR-032**: At most 50 messages per booking per day are relayed, of which at most 10 may come from outside or unverified senders, so that outsiders cannot use up the participants' allowance.
- **FR-033**: At most 3 notices per address per day MUST be sent, so the system cannot be used to flood a third party.

#### Settings and administration

- **FR-034**: Hosts MUST have a **Let people reply to booking emails** setting (Settings → General), on by default, and a **Booking Replies** setting per event type (Advanced tab), on by default. The feature is active only if both are on.
- **FR-035**: When the feature is inactive for a booking, its emails MUST keep today's reply behaviour. An event type's custom reply-to address MUST take precedence over Booking Replies.
- **FR-036**: Booking Replies MUST be off for the instance until an inbound domain is configured, and MUST be controllable by a feature flag for the phased rollout.
- **FR-037**: An admin-only page MUST show the configured provider, the inbound domain, setup instructions, whether each method's credentials are present (never their values), and the last 50 inbound emails with status.

#### Inbound email

- **FR-038**: The system MUST accept inbound email from Postmark, Mailgun, SendGrid and an operator's own mail server (Postfix and Exim), with a ready-made delivery script for the last.
- **FR-039**: Every inbound method, including the operator's own mail server, MUST require proof that the delivery comes from the configured source. Missing, wrong, expired or replayed proof MUST be rejected before anything is stored or processed.
- **FR-040**: Each method MUST be open only while its credentials are configured. Several may be open at once, regardless of the selected provider, to support migrations.
- **FR-041**: Operators MUST be able to rotate inbound credentials without losing replies during the changeover. Credentials MUST NOT appear in logs or be readable by other users of the mail server.
- **FR-042**: Accepted deliveries MUST be acknowledged promptly and processed afterwards, with up to 3 retries. Reprocessing or redelivery MUST NOT repeat a command, message or email.
- **FR-043**: Oversized deliveries MUST be rejected; the limit MUST be at least 25 MB so that normal replies with attachments are accepted.

#### Privacy, retention and measurement

- **FR-044**: Message text MUST NOT appear in application logs or the inbound email log. Raw inbound content MUST be deleted once processed, and within 7 days if processing fails.
- **FR-045**: Inbound log entries MUST be deleted after 30 days. Messages MUST be deleted with their booking.
- **FR-046**: The system MUST make these measurable: bookings with a reply, share of cancellations and confirmations by reply, replies matched by each method or unmatched, inbound volume and processing failures.
- **FR-047**: All new interface and email text MUST be translatable, and emails MUST use the recipient's language. Command keywords are English only.

### Key Entities

- **Booking**: gains a Conversation and one reply address per participant. Seats in one time slot share one booking.
- **Personal reply address**: links one participant (host, attendee, guest or seat) to one booking; carries over a reschedule and ends when the person leaves the booking.
- **Conversation message**: belongs to a booking; sender kind (host, attendee, guest, outside), sender name and address, whether verified, text, who may see it, optional command and outcome, time.
- **Inbound email log entry**: provider, time, sender, recipients (reply addresses masked), subject, authentication results, status (queued, processed, ignored, failed), matched booking, error. Contains no message text.
- **Reply settings**: one per host and one per event type.
- **Booking history entry**: gains "email reply" as a source, with the replying person as actor.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 98% of genuine replies to booking emails are matched to the right booking and reach at least the host.
- **SC-002**: 95% of replies reach their recipients or take effect within 2 minutes of arriving at the instance.
- **SC-003**: In testing, 100% of confirm, decline and cancel attempts using a forged From line, a guessed booking number or another participant's reply address leave the booking unchanged.
- **SC-004**: In testing, no email or page view in a hidden-attendee session reveals another attendee's identity.
- **SC-005**: For every command, the resulting status, notifications, calendar entry, refund and fee are identical to those of the matching button used by the same person.
- **SC-006**: 100% of deliveries without valid proof of source are rejected, for all four inbound methods.
- **SC-007**: Repeating any delivery produces no additional message, action or email.
- **SC-008**: Among design partners, at least 30% of cancellations and 60% of confirmations are made by reply within the beta (pilot: 38% and 71%).
- **SC-009**: Operators at design partners report no longer forwarding booking replies by hand by GA.
- **SC-010**: An operator can set up any supported inbound method in under 30 minutes using only the admin page instructions.

## Assumptions

### Departures from the PRD

These replace PRD text that conflicts with the PRD's own goals or with how the product works today. The PM and eng lead should review them before planning.

1. **One address per person, not one per booking** (PRD FR2, §8). With a shared address, every attendee holds the same address as the host, and a From line can be forged by anyone. An attendee could confirm their own request, breaking G4. A personal address carries the same trust as the one-click buttons already in that person's email, and avoids the DMARC filtering that lost 14% of pilot replies. The intent of FR2 is kept: the address is stable per person and there is one Conversation. The cost is that a host replying from an unregistered alias cannot confirm by reply.
2. **Booking numbers locate but never authorise** (PRD FR4). Numbers are sequential and guessable. The 6% of replies without a usable address still reach the host, but are not relayed to others and cannot run commands.
3. **The operator's own mail server must authenticate** (PRD §9 says no check). Otherwise anyone who can reach the instance could inject replies on any instance, whichever provider it uses. Rotation concerns are met by FR-041.
4. **Inbound methods are open only when configured** (PRD §11.1 says all four always). Migrations still work, by keeping both sets of credentials for the overlap.
5. **Hidden attendees stay hidden** (PRD FR10–FR12 list names and emails of everyone). G5 and the Show attendees setting win. Cohort Studio still gets one shared thread, with attendee messages anonymous to other attendees.
6. **A seat attendee's CANCEL cancels only their seat** (PRD §7.2 passes only the booking). Without identifying the seat, one person would cancel the session for all.
7. **Commands run as the sender, not the host** (PRD §7.2 builds the context from the organizer). Late-cancellation fees and required reasons depend on who cancels, so acting as the host could waive Northfield's fee.
8. **Confirm and Decline buttons go only to the host** (PRD FR15 sends them to "the sender"). Those buttons work for whoever holds them.
9. **Turning the feature off restores today's reply behaviour** (PRD §10 says no reply address). The PRD assumes replies currently go to a no-reply mailbox, but many booking emails already direct replies to the host, the attendees or a custom address. Removing that would be a regression. For the same reason a custom reply-to address takes precedence.

### Decisions on unspecified points

- A misspelled keyword is both a message (PRD FR7) and grounds for a notice (PRD FR15); FR-030 defines "misspelled" narrowly.
- "Host" means the booking's owner only. Co-hosts on team events may take part in the Conversation as attendees do, but cannot confirm or decline by reply.
- A guest's CANCEL cancels the whole non-seated booking, as the Cancel link in their email does today.
- When a host answers a message from an outside address, the answer goes to the people on the booking, not to the outside address; the relayed email says so.
- People who join a session later can read its earlier Conversation messages.
- Messages can still be sent after a booking has ended or been cancelled, by people still on it; commands cannot.
- The limits of 10 outside messages and 3 notices per day, the 7-day limit on failed raw content and the 2-minute target are chosen defaults.
- A "day" for limits is a rolling 24 hours.

### Scope boundaries

- Out of scope: AI interpretation, attachments, a RESCHEDULE command, SMS or WhatsApp replies, and changes to how outgoing email is delivered.
- PRD open questions are deferred beyond GA: pinned messages, a "replied by email" badge, RESCHEDULE, and German or French keywords.

### Dependencies

- The operator controls a domain or subdomain that can receive mail, and either a supported provider account or their own mail server.
- Existing cancellation, confirmation, booking history, background processing, translation and feature flag capabilities are reused.
- Milestones: demo instance 2027-01-25, beta 2027-02-22, GA in v6.5 on 2027-04-05.
