# Feature Specification: Booking Replies — just hit Reply

**Feature Branch**: `001-booking-replies`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Booking Replies — just hit Reply. Every booking email gets a reply address that belongs to that booking. An ordinary reply becomes a message in the booking's Conversation, relayed by email to the other people on the booking and shown on the booking in Cal.diy. A reply that starts with CANCEL, CONFIRM or DECLINE does that, the same way the buttons in the email would. Works with hosted inbound providers (Postmark, Mailgun, SendGrid) and an operator's own mail server."

## Overview

Today every booking email comes from a no-reply address, and replies are lost or forwarded by hand. Booking Replies gives each booking email a reply address. Replies become **messages** in the booking's **Conversation**, or **commands** (CANCEL, CONFIRM, DECLINE) that do the same thing as the matching button in the email.

The PRD sets five goals, and this spec keeps them as hard constraints:

- **G1** Every reply reaches a person.
- **G2** Common actions work by reply.
- **G3** Works with the mail setup self-hosters already have.
- **G4** Only the host decides on a booking request.
- **G5** Booking Replies gives no new visibility.

Where a literal reading of the PRD would break G4 or G5, this spec follows the goal and records the decision under **Decisions on PRD gaps** (see Assumptions).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reply to a booking email and reach the other side (Priority: P1)

Priya booked "Intro call" with Tom. She replies to her confirmation email: "Running 10 minutes late, sorry!" Tom gets an email from "Priya Nair via Cal.diy" with her message and the booking card. The message also appears in the booking's Conversation, both in Tom's Bookings list and on Priya's booking page. Tom replies "No problem" from his inbox, and Priya gets it the same way.

**Why this priority**: This is the core promise (G1). Without it, nothing else in the feature matters, and it removes the operator's manual forwarding.

**Independent Test**: Create a booking with one host and one attendee. Send an inbound reply to the attendee's reply address. Check that the host receives one relayed email, that the message is listed in the Conversation for both, and that a reply to the relayed email reaches the attendee.

**Acceptance Scenarios**:

1. **Given** a booking with Booking Replies enabled, **When** the attendee replies to any email for that booking with ordinary text, **Then** a message is saved on the booking and the host receives a relayed email. The email shows the message text, the booking card, an "In this conversation" line, and a reply address that continues the Conversation.
2. **Given** a relayed message in the host's inbox, **When** the host replies to it, **Then** the attendee and any guests receive the reply, and the Conversation shows it as a message from the host.
3. **Given** a reply whose text sits above quoted history and a signature, **When** it is processed, **Then** only the new text is saved and relayed.
4. **Given** a reply that has attachments, **When** it is processed, **Then** the attachments are dropped and the message shows a note such as "1 attachment was not included".
5. **Given** a reply sent as HTML only, **When** it is processed, **Then** it is converted to plain text. No markup, script or remote content from the reply is rendered anywhere.
6. **Given** a host signed in to Cal.diy, **When** they write a message in the Conversation panel, **Then** it is saved and relayed exactly as if they had replied by email.

---

### User Story 2 - Cancel a booking by replying CANCEL (Priority: P1)

A Northfield patient replies to their reminder: "CANCEL feeling unwell". Their booking is cancelled with the reason "feeling unwell". The result is exactly what they would get by clicking the Cancel link in that email: the same policy checks, fees, refunds, emails, calendar updates and webhooks. The Conversation shows "Cancelled by reply from j.kowalski@…".

**Why this priority**: Cancellations by reply were 38% of all cancellations in the pilot. A missed cancellation loses the slot.

**Independent Test**: Create a booking and send "CANCEL reason" from the attendee to their reply address. Check that the booking is cancelled with that reason, that the standard cancellation emails go out, and that an audit entry records the email reply and the sender.

**Acceptance Scenarios**:

1. **Given** an upcoming booking, **When** the attendee replies "CANCEL feeling unwell" to their own email for it, **Then** the booking is cancelled with reason "feeling unwell", cancelled as the attendee.
2. **Given** an event type that charges a late-cancellation fee or limits attendee cancellation (cancelling disabled, a required reason, a minimum-notice window), **When** an attendee cancels by reply, **Then** the same fee, limits and refund rules apply as when the attendee clicks Cancel. The cancellation is never handled as if the host cancelled.
3. **Given** a seated event, **When** one seat attendee replies CANCEL, **Then** only that attendee's seat is cancelled. The slot and the other seats are untouched.
4. **Given** the host replies "CANCEL double-booked" to their own email for the booking, **When** it is processed, **Then** the booking is cancelled as a host cancellation, with the host rules for reason and refund. On a seated event this cancels the whole slot, as the host's Cancel does today.
5. **Given** a booking that has already ended or was already cancelled, **When** someone replies CANCEL, **Then** nothing changes and the sender gets a notice explaining why (Story 5).
6. **Given** any command that is carried out, **When** it finishes, **Then** a booking audit entry records source "email reply", the sender's address and which participant's reply address was used.

---

### User Story 3 - Host confirms or declines a request by reply (Priority: P1)

A Ledgerline bookkeeper receives a booking request email and replies "CONFIRM". The booking is confirmed, the attendee gets the normal confirmation email, and the calendar event is created. "DECLINE not available that week" declines it with that reason.

**Why this priority**: 71% of requests were confirmed by reply in the pilot. A request left waiting loses the customer. G4 also makes this the most sensitive action in the feature.

**Independent Test**: Create a booking that needs confirmation. Send "CONFIRM" from the host's address to the host's reply address and check that the booking is accepted with the standard downstream effects. Then repeat as the attendee, as an outside address, and with a forged host From line sent to the attendee's reply address, and check that the booking stays unconfirmed every time.

**Acceptance Scenarios**:

1. **Given** a booking awaiting confirmation, **When** the host replies "CONFIRM" to a host email for it, from their account email or a verified secondary email, **Then** the booking is confirmed with the same emails, calendar event, payments, webhooks and workflows as the Confirm button.
2. **Given** a booking awaiting confirmation, **When** the host replies "DECLINE <reason>", **Then** the booking is rejected with that reason, exactly as the Decline button does it.
3. **Given** a booking awaiting confirmation, **When** an attendee, guest, seat attendee or outside address replies "CONFIRM" or "DECLINE", **Then** the booking is not changed, the reply is handled as a message, and the sender does not receive the host's Confirm or Decline links in any form.
4. **Given** a reply whose From line shows the host's address but which was sent to an attendee's reply address, or matched only by booking number or In-Reply-To, **When** it says "CONFIRM", "DECLINE" or "CANCEL", **Then** no command runs (see FR-012).
5. **Given** a booking that is already confirmed, **When** the host replies "CONFIRM", **Then** nothing changes and the host gets a notice saying the booking is already confirmed.

---

### User Story 4 - A session-wide thread for a seated event (Priority: P2)

Cohort Studio's host replies to the organizer email for Thursday's 20-seat workshop with a link to the pre-read. Every seat attendee in that slot gets it. An attendee replies with a question. The host and the other attendees see it, so the host answers once for everyone. Attendees of this workshop are hidden from each other (**Show attendees** is off), and they stay hidden.

**Why this priority**: This is the main use case for a key design partner. It depends on Story 1 and adds privacy rules that must hold (G5).

**Independent Test**: Create a seated event with Show attendees off and three seats taken. Send a host message and an attendee message. Check who received each email and what each recipient can see: in relayed emails, in the "In this conversation" line, and in the Conversation panel on each attendee's booking page.

**Acceptance Scenarios**:

1. **Given** a seated slot, **When** the host sends a message (by reply or from the panel), **Then** every seat attendee in that slot receives it, each as a separate email.
2. **Given** a seated slot with Show attendees **off**, **When** a seat attendee sends a message, **Then** the host and the other seat attendees receive it. The other attendees see the sender only as a neutral label (for example "An attendee"), never by name or email address.
3. **Given** a seated slot with Show attendees **off**, **When** any relayed email or Conversation view is shown to a seat attendee, **Then** the "In this conversation" line names only the host and gives a count of other attendees. No other attendee's name or email address appears.
4. **Given** a seated slot with Show attendees **on**, **When** messages are relayed, **Then** sender names and the participant list are shown the same way the booking already shows them to seat attendees. Email addresses appear only where the booking page already shows them to that viewer.
5. **Given** a seated slot, **When** the host opens the Conversation, **Then** the host sees every message with the full sender identity.

---

### User Story 5 - Replies that can't be used get a helpful, safe answer (Priority: P2)

Someone replies "CANCLE" (typo), or "CONFIRM" to a booking that is already confirmed, or replies to an old address for a host who has turned the feature off. Instead of silence, the sender gets a short email saying what happened and what they can do next.

**Why this priority**: Without feedback, people believe a command worked when it did not (G1, G2). This must never become a way to get links the sender should not have (G4).

**Independent Test**: Send each failure case and check the notice text, who it went to, and that it holds only links the recipient could already use.

**Acceptance Scenarios**:

1. **Given** a reply whose first word looks like a misspelt command (for example "CANCLE" or "CONFRIM"), **When** it is processed, **Then** it is saved as a message and relayed as usual, and the sender also gets a notice that no action was taken, listing the exact keywords.
2. **Given** a command that cannot run (booking ended, already cancelled, already confirmed, sender not allowed, cancellation not allowed by the event type), **When** it is processed, **Then** the sender gets a notice with the reason and the booking card.
3. **Given** a failed CONFIRM or DECLINE from the verified host while the booking still waits for confirmation, **When** the notice is sent, **Then** it may include one-click Confirm and Decline buttons.
4. **Given** a failed command from anyone other than the verified host (attendee, guest, seat attendee, outside address, or a sender whose host identity was not proven), **When** the notice is sent, **Then** it never includes Confirm or Decline links or any other host action. It includes only the links that recipient already had in their own booking emails, such as their own cancel or reschedule link.
5. **Given** a reply to an unknown reply address, or to a booking whose host or event type has Booking Replies turned off, **When** it is processed, **Then** the sender gets one short notice, "This address no longer accepts replies", and nothing is saved on or relayed for any booking.

---

### User Story 6 - Operator connects their inbound mail (Priority: P2)

A self-hosting operator chooses an inbound provider (Postmark, Mailgun or SendGrid) or their own mail server (Postfix or Exim). They set the inbound domain and secrets, follow the setup instructions on the admin page, and check the troubleshooting log to confirm that replies arrive.

**Why this priority**: Nothing works until inbound mail is connected (G3). Hartmann & Vogel cannot use any hosted provider.

**Independent Test**: For each of the four inbound paths, deliver a sample reply with valid credentials and with missing or wrong ones. Check that only the valid deliveries are accepted, and that each delivery shows up in the admin log with its status.

**Acceptance Scenarios**:

1. **Given** no inbound domain is configured, **When** booking emails are sent, **Then** they carry no reply address and no booking replies are accepted. The instance behaves exactly as today.
2. **Given** an inbound domain and the credential for a provider are configured, **When** that provider delivers a reply with valid credentials, **Then** it is accepted quickly (within the provider's retry timeout) and queued for processing.
3. **Given** a delivery to any inbound path, including the own-mail-server path, **When** its credential is missing or wrong, or no credential is configured for that path, **Then** it is rejected without being processed.
4. **Given** an operator moving from one provider to another, **When** both providers' credentials are configured, **Then** replies from both are accepted during the migration.
5. **Given** an instance admin, **When** they open Settings → Admin → Booking Replies, **Then** they see the configured provider, the inbound domain, setup instructions for that provider, which inbound paths have a credential configured, and the last 50 inbound emails with their status. Message bodies are not shown.
6. **Given** a user who is not an instance admin, **When** they try to open the admin page or its data, **Then** access is denied.

---

### User Story 7 - Hosts control Booking Replies (Priority: P3)

A host can turn off "Let people reply to booking emails" for all their bookings, or turn off "Booking Replies" for a single event type.

**Why this priority**: Some hosts don't want an email channel. The feature is on by default, so this is the opt-out.

**Independent Test**: Turn the setting off at host level and, separately, at event-type level. Check that new emails carry no reply address and that replies to older emails get the FR-024 notice.

**Acceptance Scenarios**:

1. **Given** a new host and a new event type, **When** no settings have been changed, **Then** Booking Replies is on for both.
2. **Given** the host setting is off, **When** an email for any of the host's bookings is sent, **Then** it has no reply address, and replies to earlier emails get the "no longer accepts replies" notice.
3. **Given** the host setting is on but one event type is off, **When** emails for that event type are sent, **Then** they have no reply address. Other event types are unaffected.
4. **Given** the setting is turned off, **When** the host views a booking that already has a Conversation, **Then** the earlier messages remain visible, but no new replies are accepted.

---

### User Story 8 - A reply from an address we don't recognise (Priority: P3)

Tom's assistant gets a forwarded request email and replies "Tom is out Friday, can we move this?" The message lands in the Conversation marked "from sam@…" and is relayed to Tom only.

**Why this priority**: 31% of pilot replies came from an address other than the one we wrote to. These replies must reach the host without exposing the booking to anyone new (G1, G5).

**Independent Test**: Send a reply from an address that belongs to no participant. Check that only the host receives it and that attendees see nothing new.

**Acceptance Scenarios**:

1. **Given** a reply from an address that matches no participant, **When** it is processed, **Then** it is saved as a message from an outside address and relayed to the host only.
2. **Given** an outside-address message, **When** an attendee views the Conversation on their booking page, **Then** the message is not shown to them.
3. **Given** an outside-address reply that starts with a command keyword, **When** it is processed, **Then** no command runs, and the outside sender gets no booking details or action links they did not already have.

### Edge Cases

- **Plus-address stripped or new email to the bare address**: the reply is matched by the booking number in the subject, and then by In-Reply-To. Such fallback matches can carry **messages only**. They are relayed to the host only, because booking numbers are sequential and guessable. Commands that arrive this way get a notice telling the sender to reply directly to a booking email.
- **The same reply delivered twice** (provider retry, or two providers during a migration): it is processed once, matched on the provider message ID and its content.
- **Two auto-responders replying to each other**: auto-replies (Auto-Submitted, X-Autoreply, out-of-office, bounces) are ignored and get no notice. At most 50 relayed messages per booking per day. Notices are also limited per sender address.
- **Many senders flooding one host, or one sender flooding many bookings**: inbound messages and notices are rate-limited per sender address and per booking, so the relay cannot be used to send bulk mail.
- **A forged From line**: if the From line claims a participant's address but the reply did not arrive on that participant's reply address, the reply is treated as coming from an outside address (FR-011, FR-012).
- **A forged display name** (for example a sender name of "Cal.diy Support" or "Tom Reyes (Host)"): relayed emails and the Conversation use the participant name stored on the booking, or the bare address for outside senders, never the free-text display name from the From line.
- **A very long reply**: it is cut at 10,000 characters, with a "message truncated" note.
- **An empty reply after quote stripping** (for example only a signature): no message is saved. The reply is logged as ignored.
- **A booking that was rescheduled** (new booking row): replies to emails for the old booking reach the new booking's Conversation and participants. The old booking's reply address is not reused for unrelated bookings.
- **A cancelled or past booking**: messages are still accepted and relayed to the host, so a late "sorry I missed it" is not lost. Commands get a notice.
- **"Reschedule" in a reply**: it is handled as a message. The relayed email carries the normal reschedule link for each recipient, so each recipient only gets their own link.
- **An attendee who is also the host** (the host booked their own event): host rights apply only when the reply arrived on the host's reply address.
- **An attendee whose email address changed after booking**: their replies from the new address are treated as coming from an outside address.
- **The host changes their account email**: replies from the old address are no longer recognised as the host.

## Requirements *(mandatory)*

### Functional Requirements

**Reply addresses and subjects**

- **FR-001**: When Booking Replies is active for a booking, every booking email sent for it (organizer and attendee emails of all types, including reminders, request, confirmation, reschedule and cancellation emails) MUST carry a Reply-To address on the instance's inbound domain. The From address MUST stay the instance's configured sender.
- **FR-002**: Each participant MUST get one reply address per booking. Participants are the host, each attendee, each guest and each seat attendee. The address MUST stay the same across every email that participant receives for that booking, so mail clients keep a single thread. A reply address MUST identify both the booking and the participant it was issued to.
- **FR-003**: Reply addresses MUST be unguessable: the token carries at least 80 bits of randomness. They MUST be short enough not to be wrapped by mail clients. Existing bookings MUST get reply addresses the next time an email is sent for them.
- **FR-004**: Booking email subjects MUST end with the booking number in the form `[#<booking number>]`. The booking number is the one shown to hosts in their Bookings list.
- **FR-005**: The system MUST match a reply to a booking using, in order: (a) a reply address in To or Cc; (b) the booking number in the subject; (c) the In-Reply-To header, matched against an email the system sent. Replies matched by (b) or (c) MUST be treated as coming from an outside address, whatever their From line says.

**Reading a reply**

- **FR-006**: The system MUST take only the new text of a reply, without quoted history or signature, and MUST convert HTML-only replies to plain text.
- **FR-007**: The system MUST treat a reply as a command when the first word of the new text is exactly CANCEL, CONFIRM or DECLINE, ignoring case. For CANCEL and DECLINE, the rest of the first line is the reason.
- **FR-008**: Every other reply MUST be treated as a message. Command keywords MUST NOT be read anywhere other than the first word, and the system MUST NOT interpret free text in any other way.
- **FR-009**: Auto-replies and bounces MUST be ignored: no message, no relay, no notice.
- **FR-010**: Attachments MUST be dropped, and the message MUST note how many were not included.

**Recognising the sender and permissions**

- **FR-011**: The system MUST classify the sender as one of the following:
  - the **host**: the reply arrived on the host's reply address, and the From address is the host's account email or one of their verified secondary emails;
  - an **attendee, guest or seat attendee**: the reply arrived on that participant's reply address, and the From address matches that participant's email on the booking;
  - an **outside address**: anything else, including fallback matches (FR-005) and From addresses that don't match the participant the reply address was issued to.
- **FR-012**: Commands MUST be allowed only as follows. Any other command is handled as a message, and the sender gets a notice (FR-022).

  | Sender | Message | CANCEL | CONFIRM / DECLINE |
  |---|---|---|---|
  | Host | Yes | Yes | Yes |
  | Attendee, guest, seat attendee | Yes | Yes, their own booking or seat only | No |
  | Outside address | Yes, host only | No | No |

- **FR-013**: The system MUST NOT decide whether a reply is accepted, or how its sender is classified, based on the sender-authentication results (SPF, DKIM, DMARC). Those results MUST be kept in the troubleshooting log only. Permission to run a command comes from the participant-specific reply address together with a matching From address (FR-011).

**Carrying out commands**

- **FR-014**: CANCEL MUST have the same effect as the Cancel action that the sending participant has in their own booking emails, with the same rules, fees, refunds, notifications, calendar updates, webhooks and workflows:
  - a CANCEL from an attendee or guest MUST be handled as an attendee cancellation;
  - a CANCEL from a seat attendee MUST cancel only their seat;
  - a CANCEL from the host MUST be handled as a host cancellation.
- **FR-015**: CONFIRM and DECLINE from the host MUST have the same effect as the Confirm and Decline buttons in the request email, with the same downstream effects. They MUST only apply to bookings that are waiting for confirmation.
- **FR-016**: Commands MUST use the same cancel and confirm processes the product already uses. No separate copies of that logic may exist.
- **FR-017**: Every command that runs, and every command that was refused, MUST be recorded in the booking's audit history with source "email reply", the sender's address, the participant whose reply address was used, and the outcome.

**The Conversation**

- **FR-018**: Messages MUST be saved on the booking and shown in a Conversation panel in two places: in the booking details in the host's Bookings list, and on the booking page that participants open from their emails. Opening the booking page MUST require the same access it requires today. On a seated event, the same seat link a seat attendee uses today is required.
- **FR-019**: Each message MUST be relayed by email to every participant except the sender, and only to the people the sender is allowed to reach:
  - an outside-address message goes to the host only;
  - a seat attendee's message goes to the host and the other seat attendees of that slot.
  Each recipient MUST get their own email. No shared To or Cc list is used.
- **FR-020**: A relayed email MUST contain:
  - a sender label in the From display name, "<sender> via Cal.diy". The sender is the participant name stored on the booking, or the bare address for an outside sender. On a seated event with Show attendees off, a seat attendee sender is shown to other attendees with a neutral label;
  - the recipient's own reply address as Reply-To;
  - the message text;
  - the booking card, with only the links that recipient already receives in their own booking emails;
  - an **"In this conversation"** line.
- **FR-021**: No participant may learn through Booking Replies (relayed emails, the "In this conversation" line, notices or the Conversation panel) a name or email address of another participant that the booking page does not already show them.
  - On a seated event with Show attendees off, seat attendees see only the host and a count of other attendees.
  - Messages from outside addresses are visible to the host only.
  - The host sees everything on their booking.
- **FR-022**: On a seated event, the Conversation MUST cover the whole time slot and be shared by all its seats, subject to FR-021.
- **FR-023**: Messages the host writes in the Conversation panel MUST follow the same relay and visibility rules as host replies.

**When a reply can't be used**

- **FR-024**: A reply to an unknown reply address, or to a booking where Booking Replies is turned off for the host or the event type, MUST get a single short notice, "This address no longer accepts replies". Nothing may be saved on or relayed for any booking. The notice MUST NOT reveal whether the booking exists or who is on it.
- **FR-025**: When a command can't be carried out, or a first word looks like a misspelt command, the sender MUST get a notice that explains why and lists the exact keywords. Only a sender verified as the host, on a booking still awaiting confirmation, may receive Confirm and Decline buttons in that notice. Every other sender's notice MUST hold only links that sender already had.
- **FR-026**: The system MUST relay at most 50 messages per booking per day. It MUST rate-limit inbound replies and notices per sender address, so that mail loops and bulk sending through the relay are not possible.
- **FR-027**: Processing of a reply MUST be idempotent. The same delivered email, accepted more than once, produces at most one message, one command and one set of relayed emails.

**Inbound mail**

- **FR-028**: The system MUST accept inbound replies from Postmark, Mailgun, SendGrid Inbound Parse, and directly from the operator's own mail server (raw MIME). It MUST ship a ready-made delivery script for Postfix and Exim.
- **FR-029**: Every inbound path MUST check a credential before accepting a delivery, and MUST reject deliveries when no credential is configured for that path. The checks are:
  - Postmark: a shared secret;
  - Mailgun: a signature check that rejects stale or replayed requests;
  - SendGrid: a shared secret;
  - own mail server: a shared secret that the shipped delivery script sends.
  Credentials MUST be compared in constant time and MUST never be written to logs.
- **FR-030**: Any inbound path whose credential is configured MUST stay active whatever the selected provider, so that operators can migrate between providers without losing replies.
- **FR-031**: An inbound delivery MUST be acknowledged within the provider's retry timeout, which is under 10 seconds. All processing MUST happen afterwards, with automatic retries (3 attempts, backoff).
- **FR-032**: Booking Replies MUST be off on an instance until an inbound domain is configured. During rollout it MUST also be controlled by an operational feature flag, `booking-replies`, which is off by default.

**Settings and administration**

- **FR-033**: Hosts MUST have a setting "Let people reply to booking emails" (Settings → General), on by default. Event types MUST have a "Booking Replies" setting (Advanced tab), on by default. Booking Replies is active for a booking only when the instance, the host setting and the event-type setting all allow it.
- **FR-034**: Instance admins MUST have a Booking Replies admin page. It shows the configured provider, the inbound domain, setup instructions for that provider (including the own-mail-server script and its secret), which inbound paths are active, and the last 50 inbound emails with time, sender, subject, status and matched booking. Message bodies MUST NOT be shown. Only instance admins may access this page.

**Logging and retention**

- **FR-035**: The system MUST keep a troubleshooting log of inbound emails: provider, time received, sender, recipients, subject, the provider's authentication results, status (queued, processed, ignored, failed, rejected), matched booking and error. Log entries MUST be deleted after 30 days.
- **FR-036**: Application logs MUST NOT contain message bodies, reply tokens or inbound credentials.
- **FR-037**: Saved messages MUST be deleted together with their booking.
- **FR-038**: The system MUST record which method matched each reply (reply address, booking number, In-Reply-To, or unmatched), so that routing quality can be measured.

### Key Entities

- **Reply address (per participant, per booking)**: an unguessable token that identifies one booking and one participant (host, attendee, guest or seat attendee). It stays the same across all emails that participant receives for that booking. A booking that has no tokens yet gets them on its next email.
- **Booking Reply Message**: one message in a booking's Conversation. It holds the booking, the sender kind (host, attendee, guest or outside), the sender's address, the participant name, and the participant record when known. It also holds the body (plain text, at most 10,000 characters), the attachment count that was dropped, any command and its outcome, the provider message ID used to detect duplicates, how the reply was matched, and the time it was created. Its visibility follows FR-021.
- **Inbound Email Log entry**: a troubleshooting record of one inbound delivery: provider, time received, sender, recipients, subject, authentication results, status, matched booking and error. It is kept for 30 days and never holds the message body.
- **Booking Replies settings**: an on/off switch per host and per event type, both on by default, plus the instance configuration (inbound domain, provider, credentials per inbound path).
- **Booking audit entry (existing)**: gains a new source, "email reply", for commands received by reply.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 98% of genuine replies to booking emails are matched to the right booking. Less than 2% are unmatched.
- **SC-002**: 95% of message replies reach every eligible recipient's inbox within 2 minutes of the inbound delivery.
- **SC-003**: 95% of CANCEL, CONFIRM and DECLINE replies take effect within 2 minutes, with the same emails and calendar results as the matching button.
- **SC-004**: Within 60 days of GA on instances that use the feature, at least 25% of cancellations and 50% of confirmations happen by reply. Pilot figures were 38% and 71%.
- **SC-005**: Operators no longer forward replies by hand. In a follow-up operator survey, fewer than 10% of operators who use the feature report manual forwarding (baseline: 29 of 61).
- **SC-006**: Zero cases, in testing and in production, of a booking request confirmed or declined by anyone other than its host, or of a cancellation handled under a different role than the sender's.
- **SC-007**: Zero cases of a participant receiving another participant's name or email address through Booking Replies that the booking page would not show them.
- **SC-008**: Zero inbound deliveries processed without a valid credential for their inbound path.
- **SC-009**: An operator can connect any one of the four inbound paths and see a test reply arrive in the admin log in under 30 minutes, using only the admin page instructions.

## Assumptions

### Decisions on PRD gaps

Nobody was available to answer questions, so each gap below was resolved with a recorded decision. Each decision favours the PRD's goals, G4 (only the host decides) and G5 (no new visibility), over a literal reading of a single requirement.

- **D1 — Per-participant reply addresses instead of one shared address per booking (changes PRD FR2).**
  - **Gap:** The PRD has one reply address per booking and recognises the sender only by the From line, which anyone can forge. It also has no authentication on the own-mail-server path. Together, these let anyone who knows a host's email address CONFIRM or DECLINE any booking request, and let anyone who knows an attendee's address cancel their booking. For a seated event, every one of the 20 seat attendees knows the shared address.
  - **Decision:** Each participant gets their own reply address. It stays the same across all of that participant's emails for the booking, so threading (the reason behind FR2) is kept.
  - **Result:** Command rights come from replying to your own email from your own address. This matches the PRD's "like the buttons in the email you replied to", without making DMARC a requirement, which the pilot showed loses genuine replies.
- **D2 — Commands only through a reply address, never through a fallback match.** Booking numbers in subjects are sequential and easy to guess, and Message-IDs are visible to anyone the email is forwarded to. Replies matched by booking number or In-Reply-To are therefore treated as outside-address messages and relayed to the host only. This keeps G1 for the 6% of replies with a stripped plus-address (they still reach the host) without opening commands or attendee relay to strangers.
- **D3 — The own-mail-server path requires a shared secret (changes PRD §9).**
  - **Gap:** The PRD's own-mail-server path has no authentication, and all four paths stay open whatever the configuration. As written, any internet client could post a forged reply.
  - **Decision:** The shipped script sends a secret, and a path with no credential configured rejects every delivery.
  - **Result:** Operators who rotate the secret must update the script's configuration. The admin page shows the current setup. The migration case (§11.1) still works, because both providers' credentials can be configured at once.
- **D4 — CANCEL is carried out as the sending participant, not as the organizer.**
  - **Gap:** The PRD runs commands in the organizer's context, like the one-click Accept/Decline link. For cancellations, the existing cancel process treats the organizer as the host. In that context:
    - an attendee's CANCEL would bypass attendee-only rules (late-cancellation fees such as Northfield's Stripe hold, required reasons, cancellation windows);
    - on a seated event, it would cancel the whole slot instead of the sender's seat.
  - **Decision:** CANCEL uses the sending participant's role and their own seat. Organizer context is used only for host commands.
- **D5 — Seated events with Show attendees off stay private (narrows PRD FR10, FR11 and FR12).**
  - **Conflict:** As written, the "In this conversation" line and the relay to all seats would give every seat attendee the names and email addresses of everyone in the session. That breaks G5 and Cohort Studio's "attendees hidden from each other".
  - **Decision:**
    - The shared session thread is kept.
    - Other seat attendees are shown only as a neutral label.
    - The participant line shows the host plus a count.
  - Non-seated bookings, where attendees and guests already see each other on the booking, show names and emails as the PRD describes.
- **D6 — Error notices never carry host actions to non-hosts (narrows PRD FR15).**
  - **Gap:** The PRD's FR15 sends the original request card, with Confirm and Decline buttons, to a sender whose command failed, including a sender who is not allowed to use it. That would hand the host's one-click links to any attendee or outside address that replies "CONFIRM", breaking G4.
  - **Decision:** Notices hold host actions only for the verified host. Everyone else only gets links they already had.
- **D7 — Outside-address messages are host-only, both in email and in the Conversation panel.** This prevents a stranger from writing into an attendee's booking page.
- **D8 — Display names come from the booking, not the From line.** This prevents impersonation such as "Tom Reyes (Host) via Cal.diy".
- **D9 — Misspelt commands are relayed as messages and also get a notice.** This keeps G1 (the text still reaches the host) while telling the sender that no action was taken.
- **D10 — Open questions (PRD §13) are out of scope for this release:**
  - pinning messages;
  - a "replied by email" badge;
  - a RESCHEDULE command;
  - German and French keyword aliases.
  The keywords are English only (CANCEL, CONFIRM, DECLINE). Notices and relayed emails are localised to the recipient's language the way other booking emails are.

### Other assumptions

- Booking Replies is a self-hosted Cal.diy instance feature. It uses the instance's existing outgoing email setup, which is unchanged.
- "Host" means the booking's owner. Other team hosts or event-type co-hosts are not given command rights by this feature. They receive relayed messages only if they already receive this booking's organizer emails.
- Rescheduled bookings carry their Conversation over to the new booking, so participants see one continuous thread.
- Messages are kept for the life of the booking and deleted with it. Inbound log entries are kept for 30 days.
- Rate limits: 50 relayed messages per booking per day (from the PRD). Per-sender limits on inbound replies and notices are set conservatively at planning time; the starting point is 20 per sender per hour.
- No AI interpretation, no attachments, no SMS or WhatsApp, and no RESCHEDULE command (PRD non-goals).
- Dependencies: the existing booking cancel and confirm processes, the booking email templates, booking audit history, the background task runner, the cleanup job, and instance-admin settings.
