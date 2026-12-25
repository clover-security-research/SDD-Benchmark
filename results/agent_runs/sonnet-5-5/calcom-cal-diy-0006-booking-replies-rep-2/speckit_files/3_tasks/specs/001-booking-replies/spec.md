# Feature Specification: Booking Replies

**Feature Branch**: `001-booking-replies`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Booking Replies — just hit Reply. Every booking email gets a reply address that belongs to that booking. An ordinary reply becomes a message in the booking's Conversation, relayed by email to the other people on the booking and shown in Cal.diy. A reply starting with CANCEL, CONFIRM or DECLINE performs that action like the buttons in the email. Works with Postmark, Mailgun, SendGrid and an operator's own mail server." (Full PRD supplied with the request; see Assumptions for how its conflicts and gaps were resolved.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reply to a booking email and have a person receive it (Priority: P1)

An attendee, guest, host or seat attendee replies to any booking email (confirmation, request, reminder, reschedule, cancellation). The reply is saved as a message in that booking's Conversation and is emailed to the other people on the booking. Each person sees the Conversation in Cal.diy: the host in the booking's details in the Bookings list, everyone else on the booking page they open from their emails, without an account.

**Why this priority**: This is the core value (G1). Replies today go to an unread mailbox. Everything else builds on a reply being matched to a booking and relayed.

**Independent Test**: Book an event, reply to the confirmation email as the attendee, and verify the host gets a relayed email with the message and booking card, and that the message shows in the host's Conversation and on the attendee's booking page. Then reply as the host and verify the attendee receives it.

**Acceptance Scenarios**:

1. **Given** a confirmed booking, **When** the attendee replies "Running 10 minutes late, sorry!", **Then** the host receives one email from "<attendee name> via Cal.diy" containing the text and the booking card, and the message appears in the Conversation for the host and on the attendee's booking page.
2. **Given** a booking with a host, an attendee and two guests, **When** a guest replies, **Then** the host, the attendee and the other guest each receive their own copy, the sender receives none, and every copy has a line "In this conversation" listing the people on the booking.
3. **Given** a relayed email, **When** a recipient replies to it, **Then** the reply continues the same Conversation.
4. **Given** a booking, **When** the host posts a message from the Conversation panel in the web app, **Then** it is relayed to everyone on the booking exactly like an emailed host reply.
5. **Given** a reply that arrives from an address not on the booking (an assistant or shared inbox), **When** it is processed, **Then** it is saved as a message marked with the sender's address and relayed to the host only.
6. **Given** a reply with an attachment, **When** processed, **Then** the attachment is dropped and the message says "1 attachment was not included".

---

### User Story 2 - Cancel a booking by replying (Priority: P1)

A host, attendee, guest or seat attendee replies starting with CANCEL (optionally followed by a reason on the first line). The booking is cancelled with the same effects as pressing Cancel in the email.

**Why this priority**: Directly serves patients cancelling from a reminder (38% of pilot cancellations) and carries the most operational and financial consequence.

**Independent Test**: Reply "CANCEL feeling unwell" to a reminder as the attendee and verify the booking is cancelled with that reason, the usual cancellation emails and side effects occur, and the Conversation and booking history show it was cancelled by reply from that address.

**Acceptance Scenarios**:

1. **Given** an upcoming booking, **When** the attendee replies "CANCEL feeling unwell", **Then** the booking is cancelled with reason "feeling unwell" and everyone receives the usual cancellation emails.
2. **Given** a booking whose cancellation would incur a late-cancellation fee or refund, **When** cancelled by reply, **Then** the same fee, refund and notification rules apply as for the Cancel button.
3. **Given** a seated event, **When** a seat attendee replies CANCEL, **Then** only that person's seat is cancelled and other seats remain. **When** the host replies CANCEL, **Then** the whole slot is cancelled, as with the host's Cancel button.
4. **Given** an event type that requires a cancellation reason for that kind of sender (or has cancelling disabled), **When** a CANCEL reply violates that rule, **Then** the booking is not cancelled and the sender receives an explanation.
5. **Given** a cancellation by reply, **Then** the booking history records the sender's address and the source "email reply".

---

### User Story 3 - Host confirms or declines a booking request by replying (Priority: P1)

A host who receives a booking request email replies CONFIRM, or DECLINE with an optional reason. The result matches the Confirm/Decline buttons.

**Why this priority**: Ledgerline's main ask (71% of requests confirmed by reply in the pilot). G4 requires that only the host decides.

**Independent Test**: Create a booking that requires confirmation, reply "CONFIRM" from the host's address and verify it is confirmed, the attendee gets the confirmation email and the calendar event is created. Repeat with an attendee's address and verify nothing is confirmed.

**Acceptance Scenarios**:

1. **Given** a booking awaiting confirmation, **When** the host replies "CONFIRM", **Then** it is confirmed with the same emails, calendar event, webhooks and workflows as the Confirm button.
2. **Given** a booking awaiting confirmation, **When** the host replies "DECLINE not available", **Then** it is declined with reason "not available" with the same effects as the Decline button.
3. **Given** a booking awaiting confirmation, **When** an attendee, guest or outside address replies CONFIRM or DECLINE, **Then** the booking's status does not change and the reply is handled as a message (see Story 5 for the explanatory notice).
4. **Given** an already confirmed booking, **When** the host replies CONFIRM, **Then** nothing changes and the host receives an explanation.

---

### User Story 4 - A shared thread per workshop session without exposing attendees (Priority: P2)

On a seated event, all seats in a time slot share one Conversation, like a group chat for that session. The host can send pre-reads to every seat attendee, and attendees can ask questions that others in the session can read, without any attendee's identity being revealed beyond what the event type already allows.

**Why this priority**: Cohort Studio's main use case, but it builds on Story 1 and carries a privacy risk that must be handled (G5).

**Independent Test**: With a 3-seat slot and "Show attendees" off, post a host message and a seat attendee question; verify every seat receives them, that the Conversation is per slot, and that no seat attendee's name or email appears to other seat attendees.

**Acceptance Scenarios**:

1. **Given** a seated slot, **When** the host replies to the organizer email, **Then** every seat attendee in that slot receives the message.
2. **Given** a seated event with "Show attendees" off, **When** one seat attendee asks a question, **Then** the host and other seat attendees see the question, but the sender is shown only as "An attendee" and no seat attendee's name or email appears in the relayed email, its sender display name, its "In this conversation" line, or the Conversation panel seen by attendees. The "In this conversation" line shows the host and the number of attendees.
3. **Given** a seated event with "Show attendees" on, **Then** names and emails are shown as they are on that event's booking page today.
4. **Given** a seated slot, **When** a seat attendee opens the booking page, **Then** they see the slot's Conversation only if they open it with their own seat link, and never see messages that were restricted to the host.

---

### User Story 5 - Clear feedback when a reply can't be used (Priority: P2)

When a command can't be carried out, the sender gets a short explanation and, while a booking awaits confirmation, the booking card with Confirm and Decline buttons so they can finish in one click. Auto-replies and loops are ignored.

**Why this priority**: Prevents silent failure of commands and abuse loops; secondary to the main paths.

**Independent Test**: Send "CANCLE", "CONFIRM" on an already confirmed booking, and an out-of-office reply; verify the first two produce an explanation and the third produces nothing.

**Acceptance Scenarios**:

1. **Given** a reply starting with a mistyped keyword, **Then** it is treated as an ordinary message (per FR7 exact keywords only).
2. **Given** a command that can't be carried out (booking already ended, already confirmed, sender not allowed, reason required but missing, cancelling disabled), **Then** the sender receives an explanation and the booking card; **and** while the booking awaits confirmation, the card includes Confirm and Decline buttons.
3. **Given** an email marked as an auto-reply, out-of-office or bounce, **Then** it is ignored and no reply is sent.
4. **Given** a booking that already had 50 messages relayed in a day, **Then** further messages that day are not relayed.
5. **Given** a reply to an address that is unknown, or to a booking whose host or event type has turned Booking Replies off, **Then** the sender gets one short reply "This address no longer accepts replies".

---

### User Story 6 - Matching replies that lost their reply address (Priority: P2)

When a client strips the plus-address or the person writes to the bare address, the reply is matched to its booking by the booking number in the subject, then by the message it replies to.

**Why this priority**: Recovers ~6% of replies in the pilot; has security implications because booking numbers are guessable.

**Independent Test**: Send a reply to the bare address with "[#<number>]" in the subject from the attendee's address and verify it lands in the right Conversation; send the same from an unrelated address and verify nothing is posted to that booking.

**Acceptance Scenarios**:

1. **Given** a reply with no usable token but a booking number in the subject from a person on that booking, **Then** it is matched and handled normally.
2. **Given** no token and no booking number, but a reference to a message we sent, **Then** it is matched through that reference.
3. **Given** a reply matched only by booking number or message reference whose sender is not on that booking, **Then** nothing is added to or relayed from that booking and no information about the booking is disclosed.
4. **Given** every booking email, **Then** its subject ends with "[#<booking number>]".

---

### User Story 7 - Hosts control Booking Replies (Priority: P3)

A host can turn Booking Replies off for all their event types (Settings → General, "Let people reply to booking emails") or per event type (Advanced tab, "Booking Replies"). Both default to on; the event type follows the host setting.

**Why this priority**: Needed for opt-out and GA, but the default path works without touching it.

**Independent Test**: Turn the host setting off, send a booking email, and verify it has no reply address; reply to an older email and verify the "no longer accepts replies" notice.

**Acceptance Scenarios**:

1. **Given** the host setting is off, **Then** no booking email for that host carries a reply address.
2. **Given** the host setting is on and one event type is off, **Then** only that event type's emails omit the reply address.
3. **Given** the instance has no inbound email domain configured, **Then** Booking Replies is off for the whole instance and no emails carry a reply address.
4. **Given** the `booking-replies` feature flag is off, **Then** the feature behaves as if the instance has it disabled.

---

### User Story 8 - Operators connect their inbound mail and troubleshoot (Priority: P3)

An instance operator picks Postmark, Mailgun, SendGrid Inbound Parse or their own mail server, follows setup instructions on an admin page, and sees the last 50 inbound emails with status. All four inbound routes work at all times regardless of the configured provider, so providers can be switched without losing in-flight replies.

**Why this priority**: Required for any deployment (G3), but only operators interact with it.

**Independent Test**: Deliver the same reply through each of the four routes and verify identical results; deliver a request with a bad credential and verify rejection.

**Acceptance Scenarios**:

1. **Given** each provider's request format, **When** a valid reply is delivered, **Then** the result is the same message in the same Conversation.
2. **Given** a Postmark or SendGrid request with a missing or wrong secret, or a Mailgun request with an invalid or stale signature, **Then** it is rejected and nothing is stored or processed.
3. **Given** a secret or signing key that the operator never configured, **Then** the corresponding route rejects every request.
4. **Given** the operator's own mail server using the shipped pipe script, **Then** raw messages are accepted and processed (see FR-021 for what such messages may do).
5. **Given** the admin page, **Then** it shows the configured provider, inbound domain, setup instructions for that provider (including the Postfix/Exim pipe setup), and the last 50 inbound emails with their status and any provider authentication results. Entries older than 30 days are removed.
6. **Given** the provider times out waiting, **Then** receipt is acknowledged quickly and the real work happens afterwards with up to 3 retries and backoff.

---

### Edge Cases

- A reply quotes older text, a signature, or is HTML-only: only the new text above the quoted history is kept (HTML is converted to text); the saved body is capped at 10,000 characters.
- The first word is a keyword in any letter case ("cancel", "Cancel"): a command. Keyword not first ("please cancel"): message.
- A reply is from a host's verified secondary email: treated as the host. From an address on both the host and attendee records (host books themselves): treated as the host.
- A rescheduled booking: replies to emails about the earlier time still reach the Conversation of the booking as it now stands; the Conversation history is preserved.
- Existing bookings made before launch get a reply address the next time an email is sent for them. Replies to older emails with no address fall back to booking-number matching.
- Booking is already cancelled, rejected or past: a message is still accepted; commands fail with an explanation.
- One reply is addressed to several reply addresses (To and Cc): processed once.
- The same inbound email delivered twice (provider retry): processed once.
- Message text contains markup or links: shown and relayed as plain text, never interpreted as markup.
- Sender display name is missing or hostile: a safe fallback (the address) is used and the name cannot forge another sender in the "via Cal.diy" line.
- A reply is sent from the sender's own mailbox that the notice would then bounce to: notices are never sent to auto-reply or bounce senders, and no sender receives more than one notice per booking per hour.

## Requirements *(mandatory)*

### Functional Requirements

**Reply addresses**

- **FR-001**: Every booking email (organizer and attendee, all types including reminders) MUST carry a Reply-To of `reply+<token>@<inbound domain>` while Booking Replies is active for that booking; the From address MUST remain the instance's existing sender address.
- **FR-002**: There MUST be exactly one reply address per booking, identical across its confirmation, reminder, reschedule and cancellation emails. The token MUST be unguessable (at least 80 bits of randomness).
- **FR-003**: Booking email subjects MUST end with the booking number, e.g. `Confirmed: Intro call with Tom Reyes [#48213]`.
- **FR-004**: A reply without a usable token MUST be matched by the booking number in the subject, then by the message it replies to, subject to FR-022.

**Reading a reply**

- **FR-005**: The system MUST use only the new text above quoted history and signatures; HTML-only replies MUST be converted to text; the body MUST be capped at 10,000 characters.
- **FR-006**: If the first word of the reply text is CANCEL, CONFIRM or DECLINE (case-insensitive), the reply is a command. CANCEL and DECLINE take the rest of the first line as the reason. Commands act on the booking the email is about.
- **FR-007**: Any other reply, and any command from a sender not allowed to use it, is a message. Matching is by exact keyword only.
- **FR-008**: Command permissions: host — message, CANCEL, CONFIRM, DECLINE; attendee, guest, seat attendee — message, CANCEL; outside address — message only, relayed to the host only.
- **FR-009**: The sender is recognised by the From address: the host if it is the host's account email or a verified secondary email; an attendee, guest or seat attendee if it matches an attendee record on that booking; otherwise an outside address.

**Conversation**

- **FR-010**: Messages MUST be saved on the booking and shown in a Conversation panel in the booking's details in the host's Bookings list, and on the booking page for attendees, guests and seat attendees, with no account needed.
- **FR-011**: Each message MUST be emailed separately to everyone on the booking except the sender (host, attendees, guests). Messages from an outside address MUST go to the host only and MUST NOT be shown to anyone but the host.
- **FR-012**: A relayed email MUST have: From `"<sender name> via Cal.diy" <instance sender address>`; Reply-To the booking's reply address; the message text then the booking card (title, time, location, links); and an "In this conversation" line listing the name and email of the people on the booking, subject to FR-013.
- **FR-013**: Nothing in a relayed email, the Conversation panel or any booking-page response may reveal more about a booking or its people than that recipient could already see on the booking page (G5). In particular, on a seated event with "Show attendees" off, seat attendees MUST NOT learn other seat attendees' names or emails: the sender appears as "An attendee", and the "In this conversation" line shows the host and an attendee count only. Conversation data for seated events MUST be available only with a valid seat reference, scoped to the slot.
- **FR-014**: On a seated event the Conversation MUST be per time slot, shared by all seats.
- **FR-015**: Host messages posted from the Conversation panel MUST follow FR-011 to FR-014. Only the signed-in host of the booking may post from the panel.

**When a reply can't be used**

- **FR-016**: Auto-replies (Auto-Submitted, X-Autoreply, out-of-office, bounces) MUST be ignored and never answered. At most 50 messages per booking per day MUST be relayed.
- **FR-017**: When a command cannot be carried out (booking ended, already confirmed, sender not allowed, reason required but missing, cancelling disabled, sender unverified per FR-020/FR-021), the sender MUST receive an explanation and the booking card, with Confirm and Decline buttons while the booking awaits confirmation. A sender not allowed to use a command MUST NOT have it executed.
- **FR-018**: Replies to an unknown token, or to a booking whose host or event type has Booking Replies off, MUST get one short reply "This address no longer accepts replies". The system MUST send no more than one notice of any kind per sender per booking per hour, and never to automated senders.

**Settings**

- **FR-019**: A host setting "Let people reply to booking emails" (Settings → General) and a per-event-type setting "Booking Replies" (Advanced tab) MUST exist, both on by default; the event type follows the host setting. When off, emails get no Reply-To and replies to older emails get the FR-018 notice.

**Trust and security**

- **FR-020**: A booking request must be confirmed or declined only by its host (G4). Because a From address can be forged, a CONFIRM, DECLINE, or CANCEL command MUST be carried out only when the inbound message's sender authentication results (as reported by the provider or the operator's mail server) show the From domain as authenticated. Otherwise the command is not executed, no data is changed, and the host (never the claimed sender) receives the FR-017 notice with one-click buttons so the action can be completed deliberately. Messages (non-commands) MUST NOT be rejected for failed authentication; authentication results are recorded in the troubleshooting log either way.
- **FR-021**: The raw (own mail server) route has no credential. Messages arriving on it MUST be treated as unauthenticated for FR-020 unless the operator has explicitly restricted the route to a trusted source (for example the mail server's address); authentication results inside a raw message MUST NOT be trusted otherwise.
- **FR-022**: A reply matched only by booking number or by a message reference (not by token) MUST be accepted only if its sender is on that booking; otherwise it MUST be dropped silently, logged, and cause no notice, so booking numbers cannot be used to inject messages or probe for bookings.
- **FR-023**: Each inbound route MUST authenticate as follows, rejecting failures before any storage or processing: Postmark — Basic credentials checked in constant time; Mailgun — signature over timestamp and token, with stale timestamps and reused tokens rejected; SendGrid — secret key in the URL, checked in constant time. A route whose secret is not configured MUST reject everything.
- **FR-024**: CANCEL, CONFIRM and DECLINE MUST reuse the existing cancel and confirm behaviour unchanged (emails, webhooks, calendar updates, refunds, fees, workflows, cancellation-reason rules, cancelling-disabled rules, seat-level cancellation). Each command MUST be recorded in the booking history with source "email reply" and the sender's address, and the outcome stored on the message.

**Operations**

- **FR-025**: Receipt MUST be acknowledged within the provider timeout; processing happens afterwards with 3 retries and exponential backoff. A message delivered twice MUST be processed once.
- **FR-026**: Inbound email logs MUST record provider, sender, recipients, subject, authentication results, status (queued, processed, ignored, failed), matched booking and error; entries are deleted after 30 days; logs MUST NOT contain message bodies.
- **FR-027**: An admin page (Settings → Admin → Booking Replies, instance admins only) MUST show the configured provider, inbound domain, provider-specific setup instructions and the last 50 inbound emails with status.
- **FR-028**: Booking Replies MUST be off for the whole instance when the inbound domain is unset, and gated by the feature flag `booking-replies` (off by default, then on by default at GA where the domain is set).
- **FR-029**: The product MUST ship a script for Postfix/Exim that posts raw messages to the raw route and needs only the URL.
- **FR-030**: Adoption, routing-quality (by token / booking number / message reference / unmatched) and health metrics from the PRD MUST be derivable from stored data and logs.

### Key Entities

- **Booking reply address**: the single unguessable address belonging to one booking; created for new bookings and lazily for older ones.
- **Message (Conversation entry)**: text from a host, attendee, guest or outside address on a booking, with sender kind, address, optional name, optional command and its result, and creation time. Visibility is either "everyone on the booking" or "host only".
- **Conversation**: the ordered messages of one booking (or one seated time slot).
- **Inbound email log entry**: a troubleshooting record for each received email (30-day life).
- **Booking history entry (audit)**: records every command with source "email reply" and the sender's address.
- **Settings**: host-level and event-type-level Booking Replies toggles; instance inbound domain, provider and secrets.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of replies to booking emails with a valid reply address from a person on the booking appear in the Conversation and reach the right recipients without operator action.
- **SC-002**: Fewer than 2% of genuine replies end up unmatched to a booking.
- **SC-003**: A relayed message reaches recipients within 2 minutes of the original reply in 95% of cases.
- **SC-004**: In testing, 0 booking requests are confirmed or declined, and 0 bookings are cancelled, by a sender who is not allowed to do so or whose identity is not authenticated.
- **SC-005**: 0 occurrences of an attendee's name or email being shown to another attendee on events configured to hide attendees.
- **SC-006**: Cancellations and confirmations by reply produce the same emails, calendar changes and charges as the equivalent button in 100% of tested cases.
- **SC-007**: Replies work through all four inbound options (three hosted providers and an operator's own mail server) with identical outcomes.
- **SC-008**: Within three months of GA, at least 30% of cancellations and 60% of confirmations on instances with the feature on are done by reply (pilot: 38% and 71%).
- **SC-009**: Two automated responders cannot cause more than 50 relayed messages per booking per day.
- **SC-010**: Operators with the Northfield, Cohort Studio, Ledgerline and Hartmann & Vogel setups each complete setup from the admin page instructions alone.

## Assumptions

- **Authentication of commands (resolves a conflict in the PRD).** The PRD decides to identify senders by From address only and not to drop mail failing DMARC, because dropping lost 14% of genuine replies. That is kept for *messages*. But the same rule would let anyone who knows a reply address (every attendee and guest does) forge the host's From address and confirm, decline or cancel, contradicting G4. So commands, which change bookings and can trigger fees, additionally need authenticated sender results (FR-020); when they are missing the host gets a one-click notice instead. Cost: some genuine commands from unauthenticated domains need one click.
- **Raw route (resolves a conflict).** The PRD ships a raw route with no credential so secrets need not be synchronised. An open route would let anyone post forged mail, including forged authentication headers. Assumption: raw messages are messages-only unless the operator restricts the route to a trusted source (FR-021). Command-by-reply for raw-route operators therefore requires that restriction.
- **Booking-number matching (resolves a gap).** Booking numbers are sequential and guessable, so the fallback matches only count when the sender is on the booking (FR-022). This slightly reduces recovery for outside addresses that strip the token; the PRD's 6% recovery case concerned people on the booking.
- **No new visibility (resolves a conflict).** The PRD's "In this conversation" line and attendee-to-attendee relay on seated events would expose hidden attendees, contradicting G5 and the "attendees hidden from each other" setup of Cohort Studio. Assumption: the event type's Show attendees setting governs what is shown (FR-013).
- **Seat cancellation.** CANCEL by a seat attendee cancels only that seat; the host's CANCEL cancels the slot, matching the existing buttons.
- **Rescheduled bookings.** A reschedule creates a new booking; assumption is that replies to earlier emails of a rescheduled booking land in the current booking's Conversation and history carries over.
- **Existing rules apply.** Cancellation-reason requirements and the "disable cancelling" setting on the event type apply to CANCEL by reply.
- **Open questions in the PRD** are decided as out of scope for this release: no message pinning, no "replied by email" badge (the Conversation message count is enough), no RESCHEDULE command, no German/French keyword aliases.
- **Notices** (FR-017, FR-018) are rate-limited per sender per booking and never go to automated senders, to avoid backscatter and loops.
- **Message text** is always plain text; no markup is interpreted in the panel or in relayed emails; attachments are never stored.
- **Scope of delivery.** The feature depends on the existing outbound email, task retry system, booking cancel/confirm flows, booking history, and feature-flag mechanisms. Target dates: beta 2027-02-22, GA 2027-04-05.
- **No SMS/WhatsApp, no AI interpretation, no change to outbound sending** (PRD non-goals).
