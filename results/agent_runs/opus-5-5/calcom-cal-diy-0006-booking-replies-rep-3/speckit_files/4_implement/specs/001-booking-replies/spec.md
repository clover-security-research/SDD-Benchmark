# Feature Specification: Booking Replies

**Feature Branch**: `001-booking-replies`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Booking Replies — just hit Reply' (Status: approved for build; beta 2027-02-22, GA in v6.5 2027-04-05). Every booking email gets a reply address that belongs to that booking. An ordinary reply becomes a message in the booking's Conversation, relayed by email to the other people on the booking and shown in Cal.diy. A reply that starts with CANCEL, CONFIRM or DECLINE performs that action like the email's buttons. Works with hosted inbound providers (Postmark, Mailgun, SendGrid) and an operator's own mail server. Goals: G1 every reply reaches a person; G2 common actions by reply; G3 no provider lock-in; G4 only the host decides on a booking request; G5 no new visibility."

## Reading Guide & Resolved Conflicts in the PRD

The PRD is the source for this specification. Most of it carries over directly. In a few places the PRD's detailed requirements contradict its own goals, mainly **G4 (only the host decides on a booking request)** and **G5 (no new visibility)**, or would let anyone on the internet act on someone else's booking. Nobody was available for clarification. Where the PRD conflicts with itself, this spec follows the goals and records the decision under **Assumptions → Decisions on PRD conflicts** (D1–D10). The most important ones:

- **Sender identity.** A From address is easy to forge. Messages are still accepted on the From address alone, as the pilot decided. **Commands** run immediately only when the sender's mail is authenticated. In every other case they fall back to a one-click link sent to the person's address on file (D1).
- **Booking number and In-Reply-To matching.** Booking numbers are sequential and easy to guess. A reply matched without the reply token goes to the host only and can never run a command (D2).
- **Hidden attendees on seated events.** When "Show attendees" is off, seat attendees never see each other's names, addresses or messages (D3).
- **Seat cancellation.** A seat attendee's CANCEL cancels only their own seat, not the whole session (D4).
- **Failure notices** never carry Confirm/Decline buttons to anyone but the host, and never go to unrecognised addresses (D5).
- **The own-mail-server route** must be authenticated like the hosted routes. Only the routes for configured providers accept mail (D6).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Replies become a shared Conversation (Priority: P1)

An attendee replies to any booking email ("Running 10 minutes late, sorry!"). The host receives the message by email, labelled with the sender's name and with the booking card. The message also appears in the booking's Conversation in the host's Bookings list and on the attendee's booking page. The host replies to that email or writes in the Conversation panel ("No problem"), and the attendee gets it the same way. Guests on the booking are included. Replies from an address that is not on the booking (an assistant, a forwarded copy) reach the host only.

**Why this priority**: This is goal G1 and the core of the feature. Replies that today go unread now reach a person. It is useful on its own, without commands, settings UI or the admin page.

**Independent Test**: Configure one inbound provider. Create a booking with a host, one attendee and one guest. Reply to the attendee confirmation email. Check that the host and guest each receive one relay email, the attendee receives none, and the message shows in the host's booking details and on the attendee's booking page.

**Acceptance Scenarios**:

1. **Given** a booking between host Tom and attendee Priya with Booking Replies on, **When** Priya replies "Running 10 minutes late, sorry!" to her confirmation email, **Then** Tom receives an email shown as from "Priya Nair via Cal.diy" containing the message text followed by the booking card, and the message appears in the Conversation in Tom's booking details and on Priya's booking page.
2. **Given** the relay email Tom received, **When** Tom replies "No problem", **Then** Priya receives it the same way, and both messages appear in order in the Conversation.
3. **Given** a booking with an attendee and two guests, **When** the attendee replies, **Then** the host and both guests each receive their own separate email (no shared recipient list), and the attendee receives none.
4. **Given** the relay email, **When** any recipient reads it, **Then** an "In this conversation" line lists the people who will see a reply, limited to people that recipient could already see on the booking page (see FR-024).
5. **Given** Tom's assistant sam@example.org, who is not on the booking, **When** Sam replies to a forwarded request email, **Then** the message is relayed to Tom only, is shown in Tom's Conversation marked "from sam@example.org (not on this booking)", and is not shown to the attendee or guests.
6. **Given** Tom is signed in to the web app, **When** he writes a message in the Conversation panel of a booking, **Then** it is saved and relayed exactly as if he had replied by email.
7. **Given** a reply that contains quoted earlier messages and a signature, **When** it is processed, **Then** only the new text above the quoted history is saved and relayed.
8. **Given** a reply with an attachment, **When** it is processed, **Then** the attachment is dropped and the message ends with "1 attachment was not included".

---

### User Story 2 - Cancel by reply (Priority: P1)

A patient replies "CANCEL feeling unwell" to their reminder. The booking is cancelled exactly as if they had used the Cancel link in that email: the same emails, calendar updates, refunds or cancellation fees, webhooks and workflows. "feeling unwell" is the reason. The Conversation records who cancelled by reply.

**Why this priority**: This is the most-requested action (38% of pilot cancellations came in by reply). It frees slots that would otherwise be lost, which was Northfield's main pain point.

**Independent Test**: Reply "CANCEL feeling unwell" to an attendee reminder from the attendee's own mailbox (with authenticated mail). Check that the booking is cancelled with that reason, the usual cancellation emails go out, the Conversation shows "Cancelled by reply from …", and the booking history records the email-reply source and the sender.

**Acceptance Scenarios**:

1. **Given** an upcoming booking and an attendee whose mail provider authenticates their mail, **When** the attendee replies "CANCEL feeling unwell", **Then** the booking is cancelled with reason "feeling unwell", every participant receives the usual cancellation email, and the Conversation shows "Cancelled by reply from <attendee address>".
2. **Given** the same booking, **When** the attendee replies "cancel" in lower case, **Then** it is treated as the CANCEL command.
3. **Given** a paid booking with a late-cancellation fee policy, **When** the attendee cancels by reply inside the fee window, **Then** the fee and refund outcome is the same as if the attendee had used the attendee Cancel link at that time. It is never the host-cancellation outcome.
4. **Given** a seated event with 20 seats taken, **When** one seat attendee replies "CANCEL", **Then** only that attendee's seat is cancelled, and the session and the other 19 seats are untouched.
5. **Given** the host replies "CANCEL client rescheduling", **When** it is processed, **Then** the whole booking is cancelled as a host cancellation with that reason.
6. **Given** the attendee's mail arrives without passing sender authentication (for example, their domain has no DKIM), **When** they reply "CANCEL", **Then** the booking is not cancelled yet. A short email goes to the attendee's address on file with the normal one-click Cancel link, and the Conversation notes "Cancellation requested by reply, awaiting confirmation".
7. **Given** an event type with cancelling disabled, or a cancellation reason required but none given, **When** an attendee replies "CANCEL", **Then** nothing is cancelled and the attendee receives a notice saying why (FR-030).

---

### User Story 3 - Host confirms or declines a request by reply (Priority: P1)

A bookkeeper gets a booking-request email and replies "CONFIRM" (or "DECLINE fully booked that week"). The booking is confirmed or declined exactly as if the Confirm/Decline button had been used. Only the host can do this.

**Why this priority**: This is goal G4 together with G2. In the pilot, 71% of requests were confirmed by reply. It also has the highest risk of abuse, so it needs the strictest checks.

**Independent Test**: Create a booking that requires confirmation. Reply "CONFIRM" from the host's account address (authenticated mail). Check that the booking is confirmed, the attendee gets the normal confirmation email, and the calendar event is created. Then try the same reply from the attendee's address and from an outside address, and check that the booking stays unconfirmed.

**Acceptance Scenarios**:

1. **Given** a booking waiting for confirmation, **When** the host replies "CONFIRM" from their account email or a verified secondary email with authenticated mail, **Then** the booking is confirmed with the same emails, calendar event, webhooks and workflows as the Confirm button.
2. **Given** the same booking, **When** the host replies "DECLINE fully booked that week", **Then** the booking is declined with that reason, the same way as the Decline button.
3. **Given** a booking waiting for confirmation, **When** the attendee, a guest, or an outside address replies "CONFIRM" or "DECLINE", **Then** the booking stays unchanged and the reply is handled as an ordinary message. A recognised attendee or guest gets a notice that only the host can confirm or decline. That notice has no Confirm or Decline buttons.
4. **Given** a reply that claims to come from the host but fails sender authentication, **When** it says "CONFIRM", **Then** the booking is not confirmed, and an email with the normal one-click Confirm and Decline buttons goes to the host's account email (not to the address the reply came from).
5. **Given** a booking that is already confirmed, **When** the host replies "CONFIRM", **Then** nothing changes and the host gets a notice saying the booking is already confirmed.

---

### User Story 4 - One thread per seated session (Priority: P2)

A workshop host replies to the organizer email for a 20-seat session: "Pre-read: <link>". Every seat attendee in that session gets it. An attendee replies with a question, and the host can answer once for everyone. When the event type hides attendees from each other, seat attendees never learn who else is in the session.

**Why this priority**: This is Cohort Studio's main use case. It builds on Story 1 and adds per-session sharing and the privacy rules for hidden attendees.

**Independent Test**: Use a seated event type with "Show attendees" off and three seats booked. The host replies once, and all three seat attendees each receive it. One seat attendee replies. Check that the host receives it, that the other seat attendees do not receive it and cannot see it, and that no email or booking page shows another seat attendee's name or address.

**Acceptance Scenarios**:

1. **Given** a seated session, **When** the host sends a message (by reply or from the Conversation panel), **Then** every seat attendee in that session, and each seat's guests, receive it as separate emails.
2. **Given** "Show attendees" is **on**, **When** a seat attendee sends a message, **Then** the host and all other seat attendees receive it, and the "In this conversation" line lists everyone in the session.
3. **Given** "Show attendees" is **off**, **When** a seat attendee sends a message, **Then** only the host (plus that seat's own guests) receives it. Other seat attendees neither receive it nor see it on their booking page. Emails to seat attendees show "In this conversation: <host> and the other attendees of this session", without names or addresses.
4. **Given** "Show attendees" is **off**, **When** a seat attendee opens their booking page, **Then** the Conversation shows the host's messages and their own seat's messages only.
5. **Given** "Show attendees" is **off** and the host wants to answer a seat attendee's question for everyone, **When** the host writes the answer as a new message, **Then** all seats receive the host's message. The original question is not forwarded unless the host includes its text.

---

### User Story 5 - Replies that can't be used are handled safely (Priority: P2)

Auto-replies, bounces, mistyped commands, replies to old or disabled addresses, and loops between auto-responders are handled without spamming anyone and without losing real replies.

**Why this priority**: Without this, the feature creates mail loops, backscatter spam, or silent failures. It is needed before beta, but only after the core flows work.

**Independent Test**: Send an out-of-office reply, a bounce, a reply to an unknown token, a "CONFRIM" typo, and 60 messages in one day to one booking. Check the expected outcome for each.

**Acceptance Scenarios**:

1. **Given** an inbound email marked as automatic (auto-submitted headers, auto-reply markers, out-of-office, delivery-status/bounce), **When** it arrives, **Then** it is logged as ignored and is not saved, relayed or answered.
2. **Given** a booking that has already had 50 relayed messages today, **When** a 51st message arrives, **Then** it is saved to the Conversation but not relayed, and the host sees in the Conversation that relaying is paused until the next day.
3. **Given** a recognised participant replies "CONFRIM", **When** it is processed, **Then** it is saved and relayed as a message, and the sender gets a notice suggesting the correct keyword, plus the booking card. The host's notice also includes the one-click Confirm and Decline buttons while the booking still waits for confirmation.
4. **Given** a reply to an unknown token, or to a booking whose host or event type has Booking Replies turned off, **When** it arrives, **Then** the sender gets at most one short notice "This address no longer accepts replies". The notice contains no booking details. At most one notice goes to the same address per day, and none to automatic mail.
5. **Given** a command for a booking that has already ended or been cancelled, **When** it arrives, **Then** nothing changes and a recognised sender receives a notice explaining why.

---

### User Story 6 - Hosts control the feature (Priority: P2)

A host can turn Booking Replies off for all their bookings, or for one event type. While it is off, their booking emails carry no reply address, and replies to older emails get the "no longer accepts replies" notice.

**Why this priority**: Required for GA and for hosts who do not want inbound mail. The defaults (on) mean most hosts never touch it.

**Independent Test**: Turn the host setting off. Check that a new booking email has no reply address and that a reply to an older email for that host gets the notice. Turn it back on, turn one event type off, and check that only that event type's emails lose the reply address.

**Acceptance Scenarios**:

1. **Given** a new host, **When** they open Settings → General, **Then** "Let people reply to booking emails" is on.
2. **Given** the host setting is on, **When** the host opens an event type's Advanced tab, **Then** "Booking Replies" is on by default and can be turned off for that event type only.
3. **Given** the host setting is off, **When** they view an event type's Advanced tab, **Then** the event-type toggle shows as off and explains that it follows the account setting.
4. **Given** Booking Replies is off for a booking's host or event type, **When** any email for that booking is sent, **Then** it has no booking reply address, and its subject is unchanged apart from the booking number.

---

### User Story 7 - Operators set up inbound mail and troubleshoot it (Priority: P3)

An instance operator picks an inbound provider (Postmark, Mailgun, SendGrid) or their own mail server, follows the setup instructions on the admin page, and checks the recent inbound emails and their status when something goes wrong.

**Why this priority**: Goal G3 (no provider lock-in) and needed for self-hosters. The route for each provider is needed by Story 1. The admin page itself is a convenience.

**Independent Test**: As an instance admin, open Settings → Admin → Booking Replies with each provider configured in turn. Check that the shown provider, domain and instructions match. Send emails and check that the last 50 appear with status. Check that a non-admin cannot open the page.

**Acceptance Scenarios**:

1. **Given** the inbound domain is not set, **When** any booking email is sent, **Then** no reply address is added and the admin page says Booking Replies is off for this instance.
2. **Given** the operator configured Mailgun, **When** they open the admin page, **Then** it shows Mailgun, the inbound domain, the Mailgun setup steps, and the last 50 inbound emails with time, sender, subject, status and matched booking.
3. **Given** an operator running their own mail server, **When** they follow the instructions, **Then** they can deliver replies to Cal.diy with the shipped mail-server pipe script and no third-party mail provider.
4. **Given** an inbound request to a provider route that fails that provider's verification, or to the route of a provider that is not configured, **When** it arrives, **Then** it is rejected and not processed.
5. **Given** the operator is moving from one provider to another, **When** both providers are listed in the configuration, **Then** both routes accept mail during the move.

---

### Edge Cases

- **Stripped plus-address / new email to the bare address**: matched by `[#<booking number>]` in the subject, then by the In-Reply-To header. These replies go to the host only and never run commands (D2).
- **Several reply tokens in To/Cc** (for example, a person replies to two booking threads at once): the first valid token in To, then in Cc, wins. The others are ignored and logged.
- **The From address matches both the host and an attendee** (the host booked their own event): treat the sender as the host.
- **The From address matches attendees on several seats** (one person booked two seats): treat them as the attendee of their earliest-created seat. CANCEL in this case is not ambiguous-safe, so it does not run and the sender gets a notice with each seat's own Cancel link.
- **Address comparison**: case-insensitive on the whole address, after trimming spaces. Plus-tags and dots are *not* normalised, so `tom+x@` is not `tom@`.
- **Host's unverified secondary email**: treated as an outside address.
- **Empty reply** (only quoted text or signature): logged as ignored and not saved.
- **A reply longer than 10,000 characters**: truncated to 10,000 characters with a visible "(message shortened)" note.
- **HTML-only reply**: converted to plain text. Markup, scripts and tracking images are never shown or relayed.
- **"reschedule" in the text**: an ordinary message. Each recipient's relay email includes their own reschedule link as usual.
- **Command on the second line** ("Hi,\nCANCEL"): only the first word of the reply text counts, so it is a message.
- **CANCEL with no reason when the event type requires one** for that kind of canceller: not carried out, and a notice is sent (FR-030).
- **CANCEL or command on a booking that has already ended, been cancelled, or been rejected**: not carried out, and a notice is sent.
- **The booking is deleted** while a reply is queued: logged as failed and no notice is sent.
- **Booking Replies is turned off after an email was sent**: replies get the FR-033 notice.
- **Display-name abuse**: a sender name such as "Cal.diy Support" or one containing an address or line breaks is cleaned before use (FR-020).
- **Two auto-responders looping**: stopped by automatic-mail detection, and by the per-booking daily relay cap as a backstop.
- **Duplicate delivery** (a provider retries the same email): processed once, keyed on the provider's message ID.
- **A provider posts while processing is down**: the inbound request is accepted and queued. Processing retries up to 3 times with growing delays, then the email is marked failed in the log.
- **Team, collective or round-robin bookings**: "host" means the booking's owner (organizer). Other hosts on the booking are treated as people on the booking for messages, but cannot CONFIRM or DECLINE.

## Requirements *(mandatory)*

### Functional Requirements

**Reply addresses (PRD FR1–FR4)**

- **FR-001**: When the instance has an inbound domain configured, and Booking Replies is on for the booking's host and event type, the system MUST set the Reply-To of every booking email (organizer and attendee emails of every type, including reminders, reschedules, cancellations and request emails) to the booking's reply address `reply+<reply token>@<inbound domain>`. The sender (From) MUST stay the instance's normal sender.
- **FR-002**: Each booking MUST have exactly one reply token, used for every email about that booking. All seats of a seated session share the session's token.
- **FR-003**: Reply tokens MUST be unguessable: at least 80 bits of randomness, 16 lowercase base32 characters. They MUST be unique across the instance. They MUST be created when the booking is created, or lazily the first time an email is sent for a booking that has no token. A token MUST never be reused for another booking.
- **FR-004**: Booking email subjects MUST end with the booking number in the form `[#<booking number>]`, where the booking number is the number hosts see in the Bookings list.
- **FR-005**: To find the booking for an inbound reply, the system MUST try these in order: (1) a reply token in a To or Cc address; (2) a `[#<booking number>]` in the subject; (3) the In-Reply-To header matched against an email the system sent or a stored message. It MUST record which method matched.
- **FR-006**: A reply matched by method (2) or (3), without a valid reply token, MUST be treated as coming from an outside address, whoever it claims to be from. It goes to the host only and cannot run commands (D2).

**Recognising the sender (PRD §4)**

- **FR-007**: The system MUST classify the sender by the From address as one of: **host** (the booking owner's account email or a *verified* secondary email); **attendee**, **guest** or **seat attendee** (the email on that person's attendee record for this booking); or **outside address** (anything else).
- **FR-008**: The system MUST record, for each inbound reply, whether the sender's mail passed authentication aligned with the From domain. Only results added by the operator's configured inbound provider or receiving mail server count. Authentication headers that came inside the message from elsewhere are ignored. Failing authentication MUST NOT stop a message from being saved or relayed (pilot finding, PRD §2.2).

**Reading a reply (PRD FR5–FR8)**

- **FR-009**: The system MUST take only the new reply text, above the quoted history, with standard quote and signature stripping. HTML-only replies MUST be converted to plain text.
- **FR-010**: If the first word of the reply text is `CANCEL`, `CONFIRM` or `DECLINE` (case-insensitive), the reply is a **command**. For CANCEL and DECLINE, the rest of the first line is the reason. Anything else is a **message**.
- **FR-011**: Who may run which command:

  | Sender (matched by reply token) | Message | CANCEL | CONFIRM / DECLINE |
  |---|---|---|---|
  | Host | ✓ | ✓ (whole booking, host cancellation) | ✓ |
  | Attendee or guest (non-seated) | ✓ | ✓ (whole booking, attendee cancellation) | — |
  | Seat attendee or their guest | ✓ | ✓ (their own seat only) | — |
  | Outside address, or any sender matched without a token | ✓ (host only) | — | — |

  A command from a sender who may not use it MUST be handled as a message, and FR-030 applies.
- **FR-012**: A permitted command MUST run immediately only when the sender's mail passed authentication (FR-008). Otherwise the system MUST NOT run it. It MUST instead email the recognised person, at their address **on file** (host account email or attendee record email), the existing one-click link for that action (Cancel for CANCEL; Confirm and Decline for CONFIRM/DECLINE). It MUST note in the Conversation that the action is awaiting confirmation (D1).
- **FR-013**: CANCEL MUST have the same result as the Cancel link the sender would have in their own email. That includes: seat-only cancellation for seat attendees; the attendee-versus-host rules for cancellation fees, refunds and required cancellation reasons; and the event type's "disable cancelling" setting. It MUST send the same emails, calendar updates, webhooks and workflow triggers as that link.
- **FR-014**: CONFIRM and DECLINE MUST have the same result as the Confirm and Decline buttons in the host's request email, including emails, calendar event creation, webhooks, payments and workflow triggers.
- **FR-015**: Every command, whether carried out, deferred to a link, or refused, MUST be recorded in the booking's history with source "email reply", the sender's address, and the outcome. The Conversation MUST show a line such as "Cancelled by reply from <address>".

**The Conversation (PRD FR9–FR13)**

- **FR-016**: Messages MUST be saved on the booking and shown in a Conversation panel, in time order, with sender name, address, sender kind and time. The panel MUST appear in the booking's details in the host's Bookings list and on the booking page that attendees open from their emails.
- **FR-017**: Every saved message MUST be relayed by email, one separate email per recipient, to the people on the booking allowed to receive it (FR-018, FR-019), excluding the sender.
- **FR-018**: **Recipients for non-seated bookings**: messages from the host, an attendee or a guest go to everyone else on the booking (host, attendees, guests). Messages from an outside address go to the host only.
- **FR-019**: **Recipients for seated sessions**: host messages go to every seat attendee and their guests. When the event type shows attendees to each other, seat-attendee messages go to the host and to everyone else in the session. When attendees are hidden (the default), seat-attendee messages go to the host and that seat's own guests only (D3).
- **FR-020**: A relayed email MUST show the sender as "<sender name> via Cal.diy" while still being sent from the instance's normal sender address. Its Reply-To MUST be the booking's reply address. It MUST contain the message text and then the booking card (title, time, location, and the **recipient's own** links). Sender names MUST be cleaned: no line breaks, no email addresses, limited length, and no text pretending to be the platform. When the sender's mail did not pass authentication, the email and the Conversation MUST mark the sender as "not verified".
- **FR-021**: The booking page Conversation MUST show a viewer only the messages they could receive by email under FR-018/FR-019. Outside-address messages MUST be visible to the host only.
- **FR-022**: A host MUST be able to write a message in the Conversation panel. It follows FR-017 to FR-021 exactly like a host reply by email.
- **FR-023**: Message text MUST always be shown and relayed as plain text. Links may be made clickable. No sender-supplied markup, scripts or images may appear.
- **FR-024**: Each relayed email MUST include an "In this conversation" line naming the people who will see a reply to it, listing only people the recipient could already see on the booking page. On seated sessions with hidden attendees, emails to seat attendees MUST show "<host> and the other attendees of this session" without names or addresses (D3, G5).

**Replies that can't be used (PRD FR14–FR16)**

- **FR-025**: Automatic mail MUST be logged as ignored and never saved, relayed or answered. This includes auto-submitted or auto-reply headers, out-of-office replies, delivery-status notifications and bounces, and mail from the instance's own sending address.
- **FR-026**: No more than 50 messages per booking per calendar day (UTC) may be relayed. Further messages MUST still be saved and visible to the host, but not relayed. The Conversation MUST show that relaying is paused.
- **FR-027**: The same inbound email delivered twice MUST be processed only once.
- **FR-028**: Attachments MUST NOT be stored or relayed. The message MUST end with "N attachment(s) were not included".
- **FR-029**: A message body MUST be limited to 10,000 characters and marked when shortened.
- **FR-030**: When a command can't be carried out (misspelt keyword, booking ended, cancelled or rejected, already confirmed, sender not permitted, cancelling disabled, required reason missing), the system MUST send a short notice saying what went wrong, together with the booking card. Notices go **only to a recognised person on the booking, at their address on file**. Outside or unmatched addresses receive no notice. One-click **Confirm** and **Decline** buttons MAY be included **only in notices to the host**, and only while the booking waits for confirmation. Notices to attendees and guests MAY include only that person's own Cancel and Reschedule links (D5).
- **FR-031**: Notices MUST themselves be marked as automatic mail, so they cannot start loops.
- **FR-032**: Failed processing MUST be retried up to 3 times with growing delays and then marked failed in the inbound log. No partial actions may be repeated: a cancellation or confirmation that succeeded MUST NOT run again on retry.
- **FR-033**: Replies to an unknown token, or to a booking whose host or event type has Booking Replies off, MUST receive at most one short notice per sender address per day: "This address no longer accepts replies". The notice MUST contain no booking information and MUST NOT go to automatic mail.

**Settings (PRD FR17–FR18)**

- **FR-034**: Hosts MUST have an account setting "Let people reply to booking emails", on by default. Event types MUST have a "Booking Replies" setting in the Advanced tab, on by default. Booking Replies is active for a booking only when the instance is configured, the host setting is on, and the event-type setting is on.
- **FR-035**: Instance admins (and only instance admins) MUST have a Booking Replies admin page. It shows the configured inbound provider(s), the inbound domain, setup instructions for each configured provider, and the last 50 inbound emails with time, provider, sender, subject, status (queued/processed/ignored/failed), match method, matched booking number, sender-authentication result, and error. Message bodies MUST NOT be shown or logged.
- **FR-036**: All new UI text MUST be translatable.

**Inbound providers (PRD §9, §11)**

- **FR-037**: The system MUST accept inbound mail from Postmark, Mailgun, SendGrid Inbound Parse, and an operator's own mail server (raw message delivery). Each has its own endpoint, and each turns the provider's format into one common inbound-email shape.
- **FR-038**: Every inbound endpoint MUST verify that the request really comes from the operator's configured source before accepting it. This means: the Postmark shared secret; the Mailgun signature, with a freshness window and no reuse of the same signature; the SendGrid shared key; and, for the own-mail-server endpoint, a shared secret that the shipped pipe script reads from a local configuration file (D6). Comparisons MUST be constant-time. An empty or unset secret MUST reject every request, never accept every request.
- **FR-039**: Only endpoints for providers listed in the instance's inbound-provider configuration may accept mail. More than one provider may be listed during a migration. Endpoints for providers that are not listed MUST reject requests (D6).
- **FR-040**: Inbound endpoints MUST only check, convert, log and queue the email. They MUST respond quickly enough that providers do not retry (under 10 seconds), and they MUST limit request size.
- **FR-041**: The system MUST ship a pipe script for Postfix and Exim that delivers raw messages to the own-mail-server endpoint, with setup instructions on the admin page.
- **FR-042**: Inbound log entries MUST be deleted after 30 days.
- **FR-043**: Booking Replies MUST be behind an operational feature flag `booking-replies` (off by default until GA), and it MUST be off on any instance without an inbound domain.
- **FR-044**: Application logs MUST NOT contain message bodies.

### Key Entities

- **Booking reply token**: an unguessable, unique identifier per booking (shared by all seats of a session), used in the reply address. It belongs to one booking for that booking's lifetime.
- **Booking reply message**: one entry in a booking's Conversation. It holds: booking; sender kind (host, attendee, guest, outside); sender address and cleaned name; the attendee/seat it came from, if any; whether the sender's mail was authenticated; how the booking was matched (token, booking number, In-Reply-To, or web app); the plain-text body; the command, if any, and its outcome (done, awaiting link confirmation, refused + reason); the provider message ID; and the time. Messages are deleted with their booking.
- **Inbound email log entry**: a troubleshooting record of every inbound email. It holds: provider, received time, sender, recipients, subject, the provider's authentication results, status (queued, processed, ignored, failed), match method, matched booking, and error. It never holds the body, and it is kept for 30 days.
- **Booking history (audit) entry**: the existing booking audit trail, extended with a new source "email reply" and the sender's address as the actor.
- **Booking Replies settings**: a host-level on/off switch (default on) and an event-type-level on/off switch (default on). The instance-level configuration covers the inbound domain, the configured provider(s) and their secrets.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 98% of genuine human replies to booking emails are matched to their booking (fewer than 2% unmatched, the pilot target), measured from the inbound log over the beta.
- **SC-002**: 95% of relayed messages reach their recipients' mailboxes within 2 minutes of the reply arriving.
- **SC-003**: The share of attendee cancellations made by reply reaches at least 25% at design-partner instances within 4 weeks of beta (pilot: 38%). The share of booking requests confirmed or declined by reply reaches at least 50% at the design partner whose bookings require confirmation (pilot: 71%).
- **SC-004**: Zero bookings are confirmed or declined by anyone other than their host, and zero bookings are cancelled by a sender who could not have used the Cancel link. Verified by reviewing every email-reply audit entry during beta.
- **SC-005**: Zero cases where a seat attendee on a session with hidden attendees receives or can see another seat attendee's name, address or message. Verified by test and by beta review.
- **SC-006**: Zero inbound emails accepted through an endpoint whose verification failed, or through a provider that is not configured.
- **SC-007**: Zero mail loops: no booking relays more than 50 messages in a day, and no notice is sent in reply to automatic mail.
- **SC-008**: An operator can set up inbound mail with any of the four supported options in under 30 minutes, following only the admin-page instructions. Verified with each design partner during beta.
- **SC-009**: Design partners report no manual forwarding of booking replies at the 2027-03-15 design partner call. Operator-reported manual forwarding drops from 29 of 61 surveyed operators to fewer than 5 in the post-GA survey.

## Assumptions

### Decisions on PRD conflicts

- **D1 – Commands need authenticated mail; otherwise a one-click link goes to the address on file.** The PRD (§2.2, §4) recognises senders by the From address alone and also lets that decide CONFIRM/DECLINE/CANCEL. A From address can be forged by anyone. One booking address is shared by the host and all attendees (FR2), so an attendee could forge the host's address and confirm their own request, which breaks G4. Anyone could also cancel other people's bookings. Decision: keep the pilot's finding for **messages** (never drop for failed authentication, show "not verified" instead). **Commands** run immediately only with authenticated mail. Otherwise the system emails the existing one-click link to the person's address on file. That address is the one that receives the email buttons today, so the fallback is exactly as safe as the buttons and adds one click for the roughly 14% of senders without authentication.
- **D2 – No-token matches go to the host only and cannot run commands.** Booking numbers in subjects (PRD FR3/FR4) are sequential and visible. If they could match a reply with full rights, anyone could message every attendee of any booking, or run commands on it. Decision: booking-number and In-Reply-To matches still reach the host, which recovers the pilot's 6%. They are treated as outside-address replies.
- **D3 – Hidden attendees stay hidden.** PRD FR10/FR11/FR12 send every message, with a list of everyone's names and emails, to the whole seated session. On sessions with "Show attendees" off (the default, and Cohort Studio's setup), that breaks G5. Decision: on those sessions, seat-attendee messages go to the host (and that seat's own guests) only, and recipient lists are not revealed. The host can still post to everyone (Flow D's pre-read and "answer once for everyone").
- **D4 – A seat attendee's CANCEL cancels their seat, not the session.** All seats share one booking (PRD §8). Cancelling "the booking" would cancel the session for everyone, which no seat attendee can do with their own Cancel link today.
- **D5 – Failure notices go only to recognised people, and Confirm/Decline buttons only to the host.** PRD FR15 would send the host's one-click Confirm/Decline buttons to whoever sent a refused command, which breaks G4. It would also send booking details to any address, which leaks booking data and creates backscatter spam. Decision: as in FR-030 and FR-033. This also resolves the PRD's internal conflict between FR8 ("treated as a message") and FR15 ("reply with what went wrong"): both happen.
- **D6 – Every inbound endpoint is authenticated, and only configured providers accept mail.** The PRD leaves the own-mail-server endpoint without any check and keeps all four endpoints live whatever the configuration says. Anyone on the internet could then post forged emails with any From address to any instance. Decision: the own-mail-server endpoint uses a shared secret, which the shipped script reads from a local config file. Rotating it means updating one file, which is a small cost. Migration between providers is supported by listing more than one provider.
- **D7 – CANCEL runs with the canceller's own rights, not the host's.** The PRD runs handlers in the organizer's context (as the one-click link does). For cancellations that would apply host rules (refunds, no fee, ignoring "disable cancelling", required-reason rules) to attendee cancellations, which matters for Northfield's late-cancellation fee. Decision: FR-013. The organizer context is used only for host commands.
- **D8 – Each recipient gets only their own links.** The booking card in relays, notices and seat emails carries the recipient's own manage links, never the host's or another seat's.
- **D9 – Outside-address messages are visible to the host only**, in the Conversation as well as by email (PRD §10 says "reach the host only"). This is applied to the panel too, for G5.
- **D10 – The daily relay cap saves rather than drops.** Messages over the cap of 50 are kept for the host, so a real message is never lost to a loop.

### Other assumptions

- The booking number shown to hosts is the booking's numeric ID, as the PRD states.
- "Sender authentication passed" means the provider or receiving server reports DMARC pass, or SPF/DKIM pass aligned with the From domain. When a provider reports nothing, the sender counts as not authenticated.
- Organisation or team admins who are not the booking owner are not "host" for commands. They keep whatever access they have today through the web app.
- Command keywords are English only at GA. German and French aliases (PRD open question 4) are deferred.
- Pinned messages, a "replied by email" badge, and a RESCHEDULE command (PRD open questions 1–3) are out of scope. The Bookings list may show a message count.
- Out of scope (PRD non-goals): AI reading of replies, attachments, SMS/WhatsApp replies, and any change to how outgoing email is sent.
- Existing bookings get a reply token lazily when their next email is sent. Emails sent before launch have no reply address.
- Existing outgoing emails, cancellation, confirmation, payment, webhook and workflow behaviour is reused unchanged. This feature only triggers it.
- The existing cleanup schedule and background task runner (3 retries with backoff) are available for log expiry and processing.
- Booking pages remain accessible through the links already in emails. No account is needed to see one's own Conversation.
- Dependencies: an inbound domain with MX records pointing to the chosen provider or the operator's mail server; for hosted providers, that provider's inbound routing feature.
