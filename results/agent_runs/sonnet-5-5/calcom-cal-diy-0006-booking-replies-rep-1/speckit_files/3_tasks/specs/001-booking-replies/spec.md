# Feature Specification: Booking Replies

**Feature Branch**: `001-booking-replies`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Booking Replies — just hit Reply. Every booking email gets a reply address that belongs to that booking. An ordinary reply becomes a message in the booking's Conversation, relayed by email to the other people on the booking and shown in Cal.diy. A reply that starts with CANCEL, CONFIRM or DECLINE does that, like the buttons in the email. Works with Postmark, Mailgun, SendGrid and an operator's own mail server."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reply to a booking email and reach the other side (Priority: P1)

An attendee (or host) replies to any booking email in their normal mail client. Instead of vanishing into an unread no-reply mailbox, the reply becomes a message in the booking's Conversation and is emailed to the other people on the booking. The recipient can reply back the same way.

**Why this priority**: This is the core value ("every reply reaches a person") and the most-asked email question from the community. Everything else builds on it.

**Independent Test**: Send a booking confirmation, reply as the attendee with "Running 10 minutes late", and verify the host receives a relayed email and sees the message in the booking; reply as the host and verify the attendee receives it.

**Acceptance Scenarios**:

1. **Given** a confirmed booking and an attendee replying to the confirmation email, **When** the reply says "Running 10 minutes late, sorry!", **Then** the host receives one email titled "Priya Nair via Cal.diy: Running 10 minutes late, sorry!" with the booking details, and the message appears in the booking's Conversation.
2. **Given** that relayed email, **When** the host replies "No problem", **Then** the attendee receives it the same way and it is added to the Conversation.
3. **Given** a booking with an attendee and two guests, **When** the attendee replies, **Then** the host and both guests each receive their own copy and the attendee does not receive a copy of their own message.
4. **Given** any booking email (confirmation, reminder, reschedule, cancellation, organizer or attendee), **When** the recipient hits Reply, **Then** the reply is addressed to the same single per-booking reply address, and the subject ends with the booking number (e.g. `[#48213]`).
5. **Given** a reply whose reply-address tag was stripped by the sender's mail client, **When** the subject still contains a booking number, **Then** the reply is still attached to that booking (see User Story 6 for the conditions).
6. **Given** a reply with quoted history and a signature, **When** it is processed, **Then** only the new text is saved and relayed; HTML-only replies are converted to plain text; attachments are dropped and the message states "1 attachment was not included".

---

### User Story 2 - Cancel a booking by replying (Priority: P1)

A host, attendee, guest or seat attendee replies "CANCEL" (optionally followed by a reason) and the booking is cancelled with exactly the same consequences as pressing Cancel in the email.

**Why this priority**: 38% of pilot cancellations arrived this way; the Northfield use case (patients cancel by replying to a reminder) depends on it.

**Independent Test**: Reply "CANCEL feeling unwell" to a reminder from the attendee's own address and verify the booking is cancelled with reason "feeling unwell", normal cancellation emails go out, and the booking history shows it was cancelled by email reply from that address.

**Acceptance Scenarios**:

1. **Given** an upcoming booking, **When** the attendee replies "CANCEL feeling unwell", **Then** the booking is cancelled with reason "feeling unwell", everyone receives the usual cancellation emails, and the Conversation/booking history shows "Cancelled by reply from <address>".
2. **Given** a paid or card-hold booking with a late-cancellation fee, **When** it is cancelled by reply, **Then** the same fee, refund, webhook, calendar and workflow behaviour applies as when the Cancel button is used.
3. **Given** an event type that requires a cancellation reason from the sender's role, **When** the sender replies "CANCEL" with no reason, **Then** the booking is not cancelled and the sender is told a reason is required (User Story 5).
4. **Given** an event type where cancelling is disabled, or a booking that already ended, **When** someone replies "CANCEL", **Then** nothing is cancelled and the sender is told why.
5. **Given** a seated event, **When** a seat attendee replies "CANCEL", **Then** only that person's seat is cancelled, not the whole time slot; **When** the host replies "CANCEL", **Then** the whole slot is cancelled as the host's Cancel link would do.

---

### User Story 3 - Confirm or decline a booking request by replying (Priority: P1)

The host of a booking that requires confirmation replies "CONFIRM", or "DECLINE [reason]", to the request email. The booking is confirmed or declined exactly as the Confirm/Decline buttons would.

**Why this priority**: Ledgerline's bookkeepers confirmed 71% of requests by reply; unconfirmed requests otherwise sit idle.

**Independent Test**: As the host, reply "CONFIRM" to a booking request email; verify the booking is confirmed, the attendee receives the normal confirmation, and the calendar event is created. Then verify an attendee replying "CONFIRM" to their own pending request does not confirm it.

**Acceptance Scenarios**:

1. **Given** a booking awaiting confirmation, **When** the host replies "CONFIRM", **Then** it is confirmed, the attendee gets the normal confirmation email and the calendar event is created.
2. **Given** the same booking, **When** the host replies "DECLINE not available that day", **Then** it is declined with that reason and the usual decline emails go out.
3. **Given** a booking awaiting confirmation, **When** the attendee, a guest, a seat attendee or an outside address replies "CONFIRM" or "DECLINE", **Then** nothing changes and the booking stays pending (the host alone decides).
4. **Given** a booking that is already confirmed, **When** the host replies "CONFIRM", **Then** the host is told it is already confirmed.

---

### User Story 4 - Shared Conversation on the booking, including seated sessions (Priority: P2)

Messages are visible in a Conversation panel: in the booking's details for the host, and on the booking page that attendees open from their emails. The host can also write from the panel. On a seated event, all seats in a time slot share one Conversation, like a group chat for that session, without revealing attendees to each other when the event type hides them.

**Why this priority**: Gives replies a durable home and supports Cohort Studio's workshop use case, but the email relay (Story 1) already delivers value without it.

**Independent Test**: On a 3-seat event with "Show attendees" off, have the host post a pre-read and one seat attendee ask a question; verify all seat attendees and the host receive both, the panel shows both on the slot's booking page for each seat, and no attendee can learn another attendee's name or email from the emails or panel.

**Acceptance Scenarios**:

1. **Given** a booking with messages, **When** the host opens its details in the Bookings list, **Then** the Conversation shows all messages in order with sender and result of any command (e.g. "Cancelled by reply from j.kowalski@…").
2. **Given** the attendee opens the booking page from an email link, **Then** they see the same Conversation without needing an account.
3. **Given** the host types a message in the panel, **Then** it is saved and relayed by email under the same rules as a reply.
4. **Given** a seated event, **When** the host replies to the organizer email, **Then** every seat attendee in that slot receives the message; **When** one seat attendee asks a question, **Then** the host and the other seat attendees receive it.
5. **Given** a seated event with "Show attendees" off, **When** a message from a seat attendee is relayed or shown in the panel, **Then** the sender appears only as "An attendee" (never name or email), and the "In this conversation" line names the host and gives only a count of attendees.
6. **Given** a seated event, **When** someone opens the booking page of the slot without a valid seat reference and without being the host, **Then** the Conversation is not shown.
7. **Given** a relayed email, **Then** it is sent from `"<sender name> via Cal.diy"` at the instance's normal sender address, contains the message then the booking details, includes an "In this conversation" line listing who is on the booking so people know who will see their reply, and its Reply-To is the booking's reply address.

---

### User Story 5 - Clear feedback when a reply cannot be acted on (Priority: P2)

When a command cannot be carried out, the sender is told what went wrong. When a reply is addressed to an unknown or disabled address, they get a short notice. Auto-replies and loops are suppressed.

**Why this priority**: Prevents silent failure and runaway mail loops; important but secondary to the main flows.

**Independent Test**: Send "CANCLE" (typo), "CONFIRM" on an already-confirmed booking, a reply to an unknown token, an out-of-office auto-reply, and 51 relayed messages in a day; verify each yields the specified outcome.

**Acceptance Scenarios**:

1. **Given** a command that cannot be carried out (typo, ended booking, already confirmed, sender lacks permission, reason required), **Then** the sender receives an email explaining what went wrong.
2. **Given** the failed command is a host's CONFIRM/DECLINE on a booking still awaiting confirmation, **Then** that email also contains Confirm and Decline buttons so the host can finish in one click.
3. **Given** a reply to a token we do not know, or to a booking whose host or event type has Booking Replies turned off, **Then** the sender gets one short reply "This address no longer accepts replies".
4. **Given** an auto-reply, out-of-office or bounce (marked by standard auto-response headers), **Then** it is ignored and nothing is relayed or sent in response.
5. **Given** a booking that already had 50 relayed messages today, **Then** further messages are saved but not relayed until the next day, so two auto-responders cannot loop.

---

### User Story 6 - Replies from any address and trusted matching (Priority: P2)

Replies that come from an address other than the one written to (aliases, assistants, shared inboxes, forwarded mail) and replies whose reply-address tag was stripped still land, with the guardrails below so that landing a reply never grants power over a booking.

**Why this priority**: 31% of pilot replies came from unexpected addresses and 6% lacked a usable tag; ignoring them would break "every reply reaches a person".

**Independent Test**: Reply from an unrelated address, then from the attendee's address with the tag removed and the booking number in the subject; verify the first reaches only the host and the second joins the Conversation, and that neither can run a command.

**Acceptance Scenarios**:

1. **Given** a reply from an address not on the booking, **Then** it is recorded as from an outside address, shown as "from sam@…", and relayed to the host only.
2. **Given** the From address equals the host's account email or a verified secondary email, **Then** the sender is the host; if it equals an attendee/guest/seat attendee email, that person; otherwise outside address.
3. **Given** a reply matched only by booking number or by the reference to an earlier message (no valid reply-address tag), **When** the sender is not recognised as a person on that booking, **Then** the message is not added to the Conversation or relayed to anyone else (booking numbers are guessable, so they must not let strangers write into bookings); it is logged and ignored.
4. **Given** a reply matched only by booking number or earlier-message reference, **When** it contains a command, **Then** the command is not executed (see FR-020).
5. **Given** a reply failing SPF/DKIM/DMARC checks, **Then** a plain message is still accepted (identity is read from the From address) and the authentication results are kept only in the troubleshooting log.

---

### User Story 7 - Hosts and operators control and troubleshoot the feature (Priority: P3)

A host can turn Booking Replies off for all their event types or per event type. An instance admin configures one of four inbound options, sees setup instructions, and inspects the last 50 inbound emails with status.

**Why this priority**: Needed for GA and for self-hosters like Hartmann & Vogel, but the feature can be exercised with a single provider first.

**Independent Test**: Set the inbound domain and provider, send test mail through each of the four inbound options, and verify each is accepted only from its legitimate source and appears in the admin log; switch the host setting off and verify new emails carry no reply address and old replies get the "no longer accepts replies" notice.

**Acceptance Scenarios**:

1. **Given** the instance inbound domain is not set, **Then** Booking Replies is off for the whole instance: emails carry no reply address and inbound posts are not processed.
2. **Given** a host switches "Let people reply to booking emails" off, **Then** subsequent emails for all their event types have no reply address, and replies to older emails get the unavailable notice.
3. **Given** an event type's Booking Replies setting, **Then** it defaults to on and follows the host setting; turning it off affects only that event type.
4. **Given** the instance admin page, **Then** it shows the configured inbound provider, the inbound domain, setup instructions for that provider (including the three-line mail-server setup for operators with their own mail server) and the last 50 inbound emails with their status.
5. **Given** the operator changes the configured provider, **Then** inbound posts from the other providers continue to be accepted if they pass that provider's own check, so replies in flight are not lost.
6. **Given** an inbound post that does not pass its provider's source check, **Then** it is rejected and not queued.

---

### Edge Cases

- **Spoofed From address.** Anyone who has received a booking email knows the reply address and can forge the host's From. Commands therefore require corroborated sender identity (FR-020); plain messages do not.
- **Hidden attendees on seated events.** The Conversation, relayed emails, sender display name and "In this conversation" line must not leak attendee identities when "Show attendees" is off.
- **Command words inside ordinary prose.** Only the first word of the new reply text is a command keyword; "Please cancel" is a message. A reply that does begin with CANCEL from a verified person on the booking does cancel.
- **Command from a sender who cannot use it** (e.g. attendee CONFIRM) is not executed and is not published as an ordinary message to the others.
- **Booking ended, already cancelled, already confirmed, cancelling disabled, reason required.** Same restrictions as the buttons; sender is told.
- **Very long reply.** Text beyond 10,000 characters is truncated and flagged.
- **Message from sender to themselves**, or a booking with no other recipient: saved without error.
- **Booking whose existing emails predate the feature.** Gets its reply address the next time an email is sent for it; replies to older emails without any address still resolve via booking number or message reference.
- **Body content is untrusted.** Message text is shown and emailed as plain text, never interpreted as markup, and cannot alter email headers.
- **Duplicate delivery** of the same inbound email (provider retries) must not create duplicate messages, relays or commands.
- **Notices to unverified senders** are rate-limited so forged From addresses cannot be used to flood a third party.

## Requirements *(mandatory)*

### Functional Requirements

**Reply addresses and matching**

- **FR-001**: Every booking email sent for a booking whose host and event type have Booking Replies enabled (organizer and attendee, all types including reminders) MUST carry a Reply-To of the form `reply+<token>@<inbound domain>`; the visible From stays the instance's normal sender.
- **FR-002**: Each booking MUST have exactly one reply address, shared by all its emails and all its seats, so a reply to any email lands in the same Conversation. Existing bookings MUST acquire a token the next time an email is sent for them. Tokens MUST be unguessable (at least 80 bits of randomness).
- **FR-003**: Booking email subjects MUST end with the booking number, e.g. `Confirmed: Intro call with Tom Reyes [#48213]`, matching the number shown in the Bookings list.
- **FR-004**: An inbound reply MUST be matched to a booking, in order, by (a) the reply-address token in any To/Cc address, (b) the booking number in the subject, (c) the reference to an earlier message (ours or an earlier Conversation message). The method used MUST be recorded.
- **FR-005**: A reply matched by (b) or (c) MUST be accepted only when the From address is recognised as a person on that booking (host, attendee, guest, seat attendee); otherwise it MUST be logged and ignored.

**Reading a reply**

- **FR-006**: The system MUST extract only the new text above quoted history and signatures; HTML-only replies MUST be converted to plain text; attachments MUST be dropped and the message MUST state "N attachment(s) was/were not included".
- **FR-007**: If the first word of the extracted text is CANCEL, CONFIRM or DECLINE (case-insensitive, tolerating trailing punctuation), the reply is a command; the rest of the first line is the reason for CANCEL and DECLINE. Anything else is a message. No other keywords or aliases exist at GA.
- **FR-008**: Sender recognition MUST follow the From address: Host if it equals the booking owner's account email or a verified secondary email; Attendee/Guest/Seat attendee if it equals an email on the booking's attendee records; otherwise Outside address. The booking owner alone is "Host" for command purposes; other team members on the booking are treated as outside addresses.
- **FR-009**: Permissions: Host may send messages, CANCEL, CONFIRM, DECLINE. Attendee, guest and seat attendee may send messages and CANCEL. Outside addresses may send messages (relayed to the host only). A command from a sender who may not use it MUST NOT be executed; the sender is told (FR-017).

**Commands behave exactly like the buttons**

- **FR-010**: CANCEL, CONFIRM and DECLINE MUST produce the same outcome as the corresponding buttons in the emails, including all emails, webhooks, calendar changes, refunds/fees and workflow triggers, and MUST obey the same restrictions (booking already ended, already cancelled/confirmed, cancelling disabled for the event type, cancellation reason requirement for the sender's role).
- **FR-011**: CANCEL on a seated event by a seat attendee MUST cancel only that person's seat; by the host it MUST cancel the whole slot.
- **FR-012**: Every executed command MUST be recorded in the booking history with the source "email reply" and the sender's address, and the outcome shown on the message in the Conversation.
- **FR-013**: CONFIRM and DECLINE MUST be executable only by the Host, and only for bookings awaiting confirmation. No other sender, by any route (including notices sent after a failed command), may be given a means to confirm or decline.

**Conversation and relay**

- **FR-014**: Messages MUST be saved on the booking (max 10,000 characters, longer text truncated and flagged) and shown in a Conversation panel in the host's booking details and on the booking page, without requiring an account. On a seated event the Conversation is per time slot and shared by all seats.
- **FR-015**: Each message MUST be emailed individually to everyone on the booking except the sender (host, attendees, guests, and on seated events every seat in the slot); messages from outside addresses go to the host only. Host messages written in the panel follow the same rules.
- **FR-016**: A relayed email MUST show "<sender name> via Cal.diy" as sender, the message, the booking details, and an "In this conversation" line naming everyone on the booking, with the booking's reply address as Reply-To. Where the event type hides attendees from each other (seated "Show attendees" off), other attendees MUST appear only as "An attendee" and the line MUST list the host and a count of attendees; the same applies in the panel. Visibility MUST never exceed what the viewer could already see on the booking page (no new visibility).

**Failures and loop protection**

- **FR-017**: When a command cannot be carried out, the sender MUST get an email explaining why. Booking details MUST be included only for recognised people on the booking, and only the Host's notice may contain Confirm/Decline buttons while the booking awaits confirmation. Outside addresses get a plain explanation with no booking details.
- **FR-018**: Replies to an unknown token, or to a booking whose host or event type has the feature off, MUST get one short "This address no longer accepts replies" notice. Notices to a given address MUST be rate-limited.
- **FR-019**: Auto-replies, out-of-office messages and bounces (standard auto-response markers) MUST be ignored. No more than 50 messages per booking per day are relayed. Duplicate deliveries of the same inbound email MUST be processed once.

**Sender verification**

- **FR-020**: Because the reply address is known to everyone on a booking and the From line can be forged, a command (CANCEL, CONFIRM, DECLINE) MUST be executed only when (a) the booking was matched by the reply-address token, and (b) the sender's identity is corroborated by passing email authentication (SPF/DKIM/DMARC alignment for the From domain, as reported by the provider or the operator's mail server). A command that does not meet this is not executed and not published as a message; instead a notice is sent to the address already on file for that person (the host's account email, or the attendee's booking email — never merely the From address) explaining that the command could not be verified and pointing to the normal link for the action. Plain messages are NOT gated on authentication; authentication results are kept in the troubleshooting log only for them.

**Inbound sources and configuration**

- **FR-021**: The system MUST accept inbound mail from four options: Postmark (shared secret in the webhook address), Mailgun (signed request, rejecting stale timestamps), SendGrid Inbound Parse (secret key in the URL) and Direct from the operator's own mail server (raw message), each verified before anything is processed. A source whose secret/key is not configured MUST reject all posts (fail closed). The Direct option MUST accept posts only from sources the operator has explicitly trusted and MUST NOT be open to the public internet. A script and setup instructions for Postfix/Exim MUST be provided.
- **FR-022**: All four inbound options MUST remain active regardless of the configured provider so replies in flight survive a provider switch; the configured provider only selects the instructions and log label.
- **FR-023**: Booking Replies MUST be off for the instance while the inbound domain is unset, and gated by the feature flag `booking-replies` (off by default until GA).
- **FR-024**: Receipt MUST be acknowledged quickly and all processing MUST be asynchronous with retries (3 attempts, exponential backoff).
- **FR-025**: Hosts MUST have a setting "Let people reply to booking emails" (Settings → General, on by default) and each event type a "Booking Replies" setting (Advanced tab, on by default, follows the host setting). Disabling suppresses the reply address on new emails.
- **FR-026**: An instance admin page MUST show the configured provider, inbound domain, setup instructions, and the last 50 inbound emails with status (queued / processed / ignored / failed), who from/to, and matching method; only instance admins can see it. Log entries are deleted after 30 days; logs MUST NOT contain message bodies.
- **FR-027**: All new user-facing text MUST be translatable.

### Key Entities

- **Booking reply address**: the single per-booking address (token) that all of a booking's emails use; unguessable and unique to the booking.
- **Conversation message**: a message on a booking; has sender identity (host, attendee, guest, outside), sender address/name, the related seat attendee if any, text (≤10,000 chars), optional command and its outcome, and time.
- **Inbound email record**: a log entry per received email with provider, received time, from, to, subject, authentication results as reported, status, matched booking and matching method, error.
- **Booking-level settings**: host-wide "Let people reply" and per-event-type "Booking Replies" switches; instance-level inbound domain, provider and secrets; feature flag.
- **Booking history entry**: records each command with source "email reply" and the sender's address.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 98% of genuine replies to booking emails are matched to the correct booking (under 2% unmatched), with no operator forwarding.
- **SC-002**: A relayed message reaches all intended recipients within 2 minutes of the original reply in 95% of cases under normal load.
- **SC-003**: At least 30% of cancellations and 60% of confirmations on pilot instances are done by reply within one month of GA (pilot: 38% / 71%), with the same emails/refunds/fees as the buttons in 100% of tested cases.
- **SC-004**: In security tests, 0 attempts by an attendee, guest, outside address, or forged-From sender result in a booking being confirmed, declined or cancelled on someone else's behalf, or in a Confirm/Decline option being handed to a non-host.
- **SC-005**: In tests on seated events with attendees hidden, 0 relayed emails or panels expose another attendee's name or email.
- **SC-006**: Hosts of the four design partners (Ledgerline/Mailgun, Northfield/Postmark, Cohort Studio/SendGrid, Hartmann & Vogel/own Postfix) each complete their primary scenario end to end without forwarding mail by hand.
- **SC-007**: No mail loop: with two auto-responders on one booking, relayed messages stop at the daily cap of 50.
- **SC-008**: Support questions of the "where do replies go?" kind about booking emails drop by at least 50% within a quarter of GA.

## Assumptions

- **Command trust (decision).** The PRD reads sender identity from the From address only and keeps authentication results just in the log, but also requires (G4) that only the host can confirm/decline. These conflict because every party on a booking knows the shared reply address and can forge the host's From. Decision: keep From-based identity and no authentication gating for plain messages (preserves the pilot finding), but require token match plus corroborated authentication for commands (FR-020), with a fall-back notice to the address on file. The cost is that commands from domains with no authentication need one click through the normal link.
- **Direct route trust (decision).** The PRD lists no check on the direct route, which would let anyone post forged mail. Decision: it must be restricted to operator-trusted sources (e.g. the local mail server), configuration to be settled in planning; the shipped script stays free of a shared key.
- **Booking number matching (decision).** Booking numbers are sequential and guessable, so number/reference matching is limited to messages from recognised participants and never executes commands.
- **Hidden attendees (decision).** The PRD's "In this conversation" line and sender display would reveal attendees on seated events; hiding wins over the line (G5).
- **Notices (decision).** The PRD's failed-command reply with Confirm/Decline buttons is restricted to the Host; others get plain explanations (G4, G5).
- Only the booking owner is the Host for commands; other team members on a booking are outside addresses for now.
- Keyword aliases in other languages, message pinning, a "replied by email" badge, and a RESCHEDULE command are out of scope for GA (the PRD's open questions).
- No AI interpretation, no attachments, no SMS/WhatsApp, and no change to how outgoing email is sent.
- Plain-message relay and Conversation work for all event types; command behaviour inherits the existing cancel/confirm rules of each event type.
- Dates: design review 2026-12-14, flag on demo 2027-01-25, beta 2027-02-22, GA in v6.5 on 2027-04-05 with the flag on wherever the inbound domain is set.
- Existing outgoing-email infrastructure, the asynchronous task runner, the cleanup job and the booking history are reused.
