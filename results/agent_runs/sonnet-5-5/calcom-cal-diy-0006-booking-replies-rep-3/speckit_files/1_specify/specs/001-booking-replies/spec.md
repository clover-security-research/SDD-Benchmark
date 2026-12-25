# Feature Specification: Booking Replies

**Feature Branch**: `001-booking-replies`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Booking Replies — just hit Reply. Every booking email gets a reply address that belongs to that booking. An ordinary reply becomes a message in the booking's Conversation, relayed by email to the other people on the booking and shown in Cal.diy. A reply starting with CANCEL, CONFIRM or DECLINE performs that action like the buttons in the email. Works with Postmark, Mailgun, SendGrid and an operator's own mail server."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reply to a booking email and the right people see it (Priority: P1)

An attendee replies to any booking email (confirmation, reminder, reschedule, cancellation) with free text such as "Running 10 minutes late, sorry!". The reply is saved as a message in that booking's Conversation and emailed to everyone else on the booking. The host sees it in the booking's details in their Bookings list. The attendee sees it on their booking page. The host can answer by replying to the relayed email, or from the Conversation panel, and the answer reaches the attendee the same way.

**Why this priority**: This is the core value. Today every reply goes to an unread mailbox. Without it nothing else in the feature matters.

**Independent Test**: Send a reply to a booking email's reply address from the attendee's address. Verify the host receives one relayed email, the message appears in the host's and the attendee's Conversation panels, and a host reply returns to the attendee.

**Acceptance Scenarios**:

1. **Given** a booking with a host and one attendee, **When** the attendee replies "Running 10 minutes late", **Then** the host receives a single email "<Attendee name> via Cal.diy: Running 10 minutes late" containing the message, the booking card and an "In this conversation" line, and the message shows in both Conversation panels.
2. **Given** the host receives that email, **When** the host replies "No problem", **Then** the attendee and any guests receive it the same way and it shows in the Conversation.
3. **Given** a booking with an attendee and two guests, **When** a guest replies, **Then** the host, the attendee and the other guest each receive one separate email, and the sender receives none.
4. **Given** a reply has quoted history and a signature, **When** it is processed, **Then** only the new text above the quote is saved and relayed.
5. **Given** a reply is HTML-only, **When** it is processed, **Then** it is converted to plain text and handled the same way.
6. **Given** a reply carries attachments, **When** it is processed, **Then** the attachments are dropped and the message says "1 attachment was not included" (count adjusted).
7. **Given** a reply is longer than 10,000 characters, **When** it is processed, **Then** it is truncated to that limit and marked as truncated.
8. **Given** the host writes in the Conversation panel, **When** they send, **Then** the message is relayed exactly as an emailed host reply would be.

---

### User Story 2 - Cancel a booking by replying (Priority: P1)

A host, attendee, guest or seat attendee replies with a message whose first word is CANCEL, optionally followed by a reason ("CANCEL feeling unwell"). The booking is cancelled with that reason, with the same outcome as pressing Cancel in the email: the usual cancellation emails, calendar updates, webhooks, refunds or late-cancellation fees and workflow triggers. The Conversation shows who cancelled by reply.

**Why this priority**: 38% of cancellations in the pilot came in by reply. Northfield's patients already reply "cancel" and the slot is lost before anyone reads it.

**Independent Test**: Reply "CANCEL feeling unwell" from an attendee's verified address and verify the booking is cancelled with that reason, notification emails go out, and the history records the sender and "email reply" as the source.

**Acceptance Scenarios**:

1. **Given** an upcoming booking, **When** the attendee replies "CANCEL feeling unwell", **Then** the booking is cancelled with the reason "feeling unwell" and everyone receives the normal cancellation emails.
2. **Given** a cancellation by reply, **When** anyone opens the Conversation, **Then** it shows the booking was cancelled by reply together with who sent it, subject to the visibility rules in FR-029.
3. **Given** a seated event, **When** one seat attendee replies CANCEL, **Then** only that attendee's seat is cancelled, exactly as their email's Cancel link would do. Other seats are untouched.
4. **Given** a seated event, **When** the host replies CANCEL, **Then** the whole slot is cancelled, as the host's Cancel link would do.
5. **Given** a booking with a card hold and late-cancellation fee, **When** an attendee cancels by reply inside the fee window, **Then** the fee and refund rules apply exactly as for the Cancel link.
6. **Given** the Cancel link would be refused (for example the booking has ended or cancelling is not allowed), **When** the same sender replies CANCEL, **Then** the cancellation is refused and the sender is told why.
7. **Given** a reply is "cancel" in lower case with no reason, **When** processed, **Then** it is a command with an empty reason.

---

### User Story 3 - Host confirms or declines a booking request by replying (Priority: P1)

A host receives a booking request email and replies "CONFIRM", or "DECLINE [reason]". The booking is confirmed (attendee gets the normal confirmation and the calendar event is created) or declined, as if the host had pressed the button. Only the host may do this.

**Why this priority**: Bookkeepers confirmed 71% of requests by reply once they knew they could. Unconfirmed requests are Ledgerline's main pain. Host-only is a stated goal.

**Independent Test**: Reply CONFIRM from the host's verified address to a request email and verify confirmation. Reply CONFIRM from an attendee's address to another request and verify nothing is confirmed.

**Acceptance Scenarios**:

1. **Given** a booking waiting for confirmation, **When** the host replies "CONFIRM", **Then** the booking is confirmed, the attendee receives the normal confirmation email and the calendar event is created.
2. **Given** a booking waiting for confirmation, **When** the host replies "DECLINE not available that week", **Then** it is declined with that reason with the usual outcomes.
3. **Given** a booking waiting for confirmation, **When** an attendee, guest, seat attendee or outside address replies CONFIRM or DECLINE, **Then** nothing changes on the booking, the reply is treated as a message, and the sender is told they cannot use that command.
4. **Given** the host replies from one of their verified secondary email addresses, **When** they send CONFIRM, **Then** it is accepted as the host.
5. **Given** a booking that is already confirmed, **When** the host replies CONFIRM, **Then** nothing changes and the host is told it is already confirmed.

---

### User Story 4 - Seated events: one thread per time slot (Priority: P2)

On a seated event (for example a 20-seat workshop), all seat attendees in a time slot share one Conversation. The host posts a pre-read and every seat attendee receives it. An attendee's question reaches the host and the other attendees. When the event type hides attendees from each other, other attendees must not learn who asked (see FR-027 to FR-030).

**Why this priority**: Cohort Studio's main use case. Depends on US1.

**Independent Test**: With three seat attendees in one slot, post from the host and verify all three receive it. Post a question from seat 1 and verify the host and seats 2 and 3 receive it, with seat 1's identity shown only if attendees are visible to each other.

**Acceptance Scenarios**:

1. **Given** a seated slot with several attendees, **When** the host replies to an organizer email, **Then** each seat attendee receives their own copy.
2. **Given** the event type hides attendees from each other, **When** one attendee posts, **Then** other attendees see the message as from "Another attendee", with no name or email, in both email and Conversation panel, and the "In this conversation" line shows only the host and the recipient.
3. **Given** attendees are visible to each other, **When** one posts, **Then** the sender's name is shown and the "In this conversation" line lists everyone.
4. **Given** two different time slots of the same event, **When** a message is posted in one, **Then** the other slot's attendees do not receive it and cannot see it.

---

### User Story 5 - Outside addresses and forwarded emails (Priority: P2)

Someone who is not on the booking (an assistant, a colleague the email was forwarded to, a shared inbox, an alias) replies using the booking's reply address. The message lands in the Conversation marked with the sender's address and is relayed to the host only. Outside addresses cannot run commands.

**Why this priority**: 31% of pilot replies came from an address other than the one written to. Those must land.

**Independent Test**: Reply from an unlisted address and verify the host receives it, no attendee does, and the attendees' booking page does not show it.

**Acceptance Scenarios**:

1. **Given** a reply from an address not on the booking, **When** processed, **Then** it is saved marked as an outside sender and relayed to the host only.
2. **Given** an outside message, **When** an attendee opens their booking page, **Then** that message is not displayed to them.
3. **Given** an outside address sends CANCEL, CONFIRM or DECLINE, **When** processed, **Then** no booking change occurs, it is treated as a message to the host and the sender is told they cannot use that command.

---

### User Story 6 - Messages find their booking even without the reply address (Priority: P2)

Some mail clients drop the `+…` part of the address, or people write a new email to the bare address. The booking number at the end of every booking email subject (for example `[#48213]`) lets such replies still match. If neither is present, the reply's reference to the message it answers is used.

**Why this priority**: 6% of pilot replies lacked a usable token. Target is under 2% unmatched.

**Independent Test**: Send replies with the token removed but the booking number in the subject, and with neither but a reference to an earlier outgoing email.

**Acceptance Scenarios**:

1. **Given** the plus-part is stripped but the subject ends with `[#48213]`, **When** a recognised participant replies, **Then** the message goes to booking 48213's Conversation.
2. **Given** neither a token nor a number, **When** the reply references a Cal.diy-sent email or a previously stored message, **Then** it is matched to that booking.
3. **Given** a match was only made by booking number, **When** the sender is not a participant, **Then** the reply is not accepted into the Conversation (see FR-023).
4. **Given** no booking can be determined, **When** processed, **Then** the reply gets the "This address no longer accepts replies" notice.

---

### User Story 7 - Hosts and operators control and monitor the feature (Priority: P3)

A host can turn Booking Replies off for all their event types (Settings → General, "Let people reply to booking emails") or per event type (Advanced tab, "Booking Replies"). Both are on by default; either one being off turns it off. An instance admin sees a Booking Replies admin page showing the configured provider, inbound domain, setup instructions for that provider, and the last 50 inbound emails with status. The feature is off on an instance until an inbound domain is configured.

**Why this priority**: Control and supportability. The core flows work without the UI, but self-hosters need it to set up and troubleshoot.

**Independent Test**: Turn the host setting off and verify new emails have no reply address and replies to older emails get the notice. Open the admin page and verify content.

**Acceptance Scenarios**:

1. **Given** the instance has no inbound domain configured, **When** a booking email is sent, **Then** it has no reply address and no subject booking number is required for replies.
2. **Given** the host setting or the event type setting is off, **When** a booking email is sent, **Then** it has no reply address.
3. **Given** a host turns the feature off, **When** someone replies to an older email, **Then** they receive one short reply "This address no longer accepts replies" and nothing is saved or relayed.
4. **Given** an instance admin opens Settings → Admin → Booking Replies, **When** the page loads, **Then** it shows the configured provider, domain, provider-specific setup instructions and the last 50 inbound emails with their status.
5. **Given** a non-admin user, **When** they try to open that page or its data, **Then** access is denied.

---

### User Story 8 - Operators choose how inbound mail reaches Cal.diy (Priority: P2)

An operator can receive replies through Postmark, Mailgun, SendGrid Inbound Parse or their own mail server (Postfix/Exim) without a third-party provider. Each has its own address on the instance, and all four stay active regardless of which provider is configured, so migrations do not lose in-flight replies. For own-mail-server setups a ready-made delivery script and instructions are provided.

**Why this priority**: No provider lock-in is a goal; Hartmann & Vogel cannot use a hosted provider.

**Independent Test**: Deliver the same reply through each of the four routes and verify identical Conversation results. Deliver forged requests to each and verify rejection or unverified handling per FR-034 to FR-039.

**Acceptance Scenarios**:

1. **Given** each of the four inbound routes, **When** a valid reply is delivered, **Then** the same normalised message results.
2. **Given** the configured provider is Mailgun, **When** a Postmark-format request with valid credentials arrives, **Then** it is still processed.
3. **Given** the provider's authentication check fails (wrong secret, bad signature, stale timestamp), **When** the request arrives, **Then** it is rejected and nothing is stored or relayed.
4. **Given** a slow processing step, **When** a request arrives, **Then** the provider receives a success response promptly and processing happens afterwards with retries on failure.
5. **Given** the same message is delivered twice (provider retry), **When** processed, **Then** it is relayed once.

---

### Edge Cases

- **Auto-replies and bounces**: out-of-office, auto-submitted, bounce and similar messages are ignored and logged as ignored. No notice is sent to them.
- **Loops**: no more than 50 messages per booking per day are relayed. Further ones are held back and logged.
- **Typo in a command** ("CANCLE"): a command only exists when the first word exactly matches CANCEL, CONFIRM or DECLINE (case-insensitive). A typo is therefore a plain message and the sender gets no extra notice. FR-015 notices cover recognised commands that cannot be carried out.
- **Command words later in the text** ("Please cancel my booking"): a message, since only the first word counts.
- **Command inside quoted history**: ignored, because only text above the quote is read.
- **Booking already ended or already cancelled**: commands fail with an explanation. Plain messages on a cancelled or past booking are still accepted for 30 days after the booking's end, after which replies get the "no longer accepts replies" notice.
- **Rescheduled booking**: a rescheduled booking is a new booking with its own reply address. A reply to an email of the old booking is not applied to the new one. The sender gets a notice that the booking was moved, and CANCEL on the old address is refused.
- **Recurring bookings**: CANCEL does what the Cancel link in that email does.
- **Sender matches both host and an attendee**: treated as host.
- **Additional team hosts on collective or round-robin events**: only the booking owner is the host for commands. Other team members on the booking are treated as attendees.
- **Sender name missing**: the sender's address local part is used as the name.
- **Message contains markup or links**: shown as plain text, never as markup.
- **Relay to an address that bounces**: logged; does not stop other recipients.
- **Booking deleted**: its messages are deleted with it.
- **Existing bookings without a reply address**: receive one the next time an email is sent for them.
- **Duplicate delivery of the same email** by a provider retry: processed once.

## Requirements *(mandatory)*

### Functional Requirements

**Reply addresses**

- **FR-001**: Every booking email (organizer and attendee, all types including reminders) MUST carry a Reply-To address that identifies the booking, in the form `reply+<token>@<inbound domain>`, while the From address stays the instance's configured sender.
- **FR-002**: There MUST be exactly one reply address per booking, reused by all emails for that booking, so a reply to any of them lands in the same Conversation.
- **FR-003**: The token MUST be unguessable (random, at least 80 bits), generated when a booking is created, and generated on demand for existing bookings the next time an email is sent for them.
- **FR-004**: Booking email subjects MUST end with the booking number in the form `[#<id>]`, where the number is the booking's ID shown in the Bookings list.
- **FR-005**: If a reply has no usable token, the system MUST match it by the booking number in the subject, and if none, by the reference to the email being answered (a stored message or an email the system sent).
- **FR-006**: If the feature is off for the instance, host or event type, emails MUST carry no reply address.

**Reading a reply**

- **FR-007**: The system MUST use only the new text above quoted history and signature. HTML-only replies MUST be converted to plain text.
- **FR-008**: If the first word of the reply text is CANCEL, CONFIRM or DECLINE (case-insensitive), the reply is a command; for CANCEL and DECLINE the rest of the first line is the reason. Anything else is a message. No natural-language interpretation.
- **FR-009**: Command permissions MUST be:
  - Host: message, CANCEL, CONFIRM, DECLINE.
  - Attendee, guest, seat attendee: message, CANCEL.
  - Outside address: message (to host only).
  A command from a sender who cannot use it MUST be treated as a message, and the sender told per FR-015.
- **FR-010**: The sender MUST be classified by the From address: the host if it equals the host's account email or a verified secondary email; an attendee, guest or seat attendee if it equals an email on the booking's attendee records; otherwise an outside address. If an address matches both, host wins. Comparison is case-insensitive.
- **FR-011**: Attachments MUST be dropped and the message MUST note how many were not included. Bodies MUST be limited to 10,000 characters.
- **FR-012**: Message text MUST always be handled as plain text and never rendered as markup in emails or in the web app.

**Commands**

- **FR-013**: CANCEL MUST cancel the booking the email is about with the same effects and the same rules (permissions, time restrictions, fees, refunds, notifications, calendar updates, webhooks, workflows) as the Cancel link in that email. On seated events an attendee's CANCEL MUST affect only their own seat.
- **FR-014**: CONFIRM and DECLINE MUST confirm or decline a booking that is waiting for confirmation, with the same effects as the buttons in the request email. Only the host MAY do this. Confirmation or declining by an attendee, guest, seat attendee or outside address MUST never take effect.
- **FR-015**: If a recognised command cannot be carried out (booking already ended, already confirmed, not waiting for confirmation, not allowed for this sender, refused by the same rules as the button), the sender MUST receive one reply saying what went wrong. Only if the sender is the verified host and the booking is still waiting for confirmation, that reply MUST include the booking card with Confirm and Decline buttons. No other sender MUST ever receive those buttons or any other action link that the sender could not already use.
- **FR-016**: Every command MUST be recorded in the booking's history with the source "email reply" and the sender's address, and the outcome MUST be stored on the message.
- **FR-017**: Commands MUST be carried out on behalf of the booking's host, with the actual sender recorded as the actor, since there is no signed-in session.

**Conversation and relay**

- **FR-018**: Messages MUST be saved on the booking and shown in a Conversation panel in the booking's details in the host's Bookings list and on the booking page that attendees open from their emails. No account is required for attendees.
- **FR-019**: Each message MUST be relayed as a separate email to everyone on the booking except the sender (host, attendees, guests). Messages from outside addresses MUST go to the host only.
- **FR-020**: A relayed email MUST have the sender shown as "<sender name> via Cal.diy" from the instance's configured sender, a Reply-To of the booking's reply address, the message text, the booking card (title, time, location, links) and an "In this conversation" line subject to FR-027.
- **FR-021**: On seated events the Conversation MUST be per time slot, shared by all seats in the slot.
- **FR-022**: Messages sent from the Conversation panel MUST be relayed under the same rules.
- **FR-023**: A reply matched to a booking only by booking number (no token, no valid message reference) MUST be accepted only if the sender is the host, an attendee or a guest of that booking, because booking numbers are guessable. Other such replies MUST be dropped, logged, and MUST NOT trigger any notice to the sender or any message to the host.
- **FR-024**: Auto-replies (auto-submitted, auto-responder headers, out-of-office, bounces) MUST be ignored.
- **FR-025**: At most 50 messages per booking per day MUST be relayed. Excess ones are logged and not relayed.
- **FR-026**: Replies to an unknown token, or to a booking whose host or event type has turned the feature off, MUST receive one short notice "This address no longer accepts replies". To prevent abuse of spoofed senders, no more than one such notice or FR-015 notice per sender address per booking per day is sent.

**No new visibility**

- **FR-027**: The "In this conversation" line and any sender label MUST NOT reveal anyone to a recipient who could not already see them on the booking page. When the event type hides attendees from each other, a recipient who is an attendee sees only the host and themselves, and messages from another attendee are labelled "Another attendee".
- **FR-028**: The Conversation panel on the booking page MUST show only the messages the viewer is entitled to: never outside-address messages or system notices that were relayed to the host only, and, on seated events, only the viewer's own time slot, reachable only with the same seat credentials the booking page already requires.
- **FR-029**: Conversation entries that name who performed a command (for example "Cancelled by reply from ...") MUST show the address only to the host. Attendee-facing views MUST show the role ("an attendee", "the host") or the same name rules as FR-027.
- **FR-030**: Notices sent to a sender (FR-015, FR-026) MUST NOT contain booking details beyond what that sender's identity entitles them to see. Notices to outside addresses MUST contain no booking details.

**Settings and admin**

- **FR-031**: Host setting "Let people reply to booking emails" (Settings → General), on by default. Per-event-type "Booking Replies" (Advanced tab), on by default. Reply addresses are issued only if both are on.
- **FR-032**: Instance admin page (Settings → Admin → Booking Replies), visible to instance administrators only, MUST show the configured provider, the inbound domain, setup instructions for that provider, and the last 50 inbound emails with status.
- **FR-033**: The feature MUST be off on an instance while no inbound domain is configured, and MUST be behind the feature flag `booking-replies` during rollout.

**Inbound providers and trust**

- **FR-034**: Four inbound routes MUST exist and stay active regardless of the configured provider: Postmark (Basic-auth secret), Mailgun (signed request), SendGrid Inbound Parse (secret key in URL), and direct raw message for an operator's own mail server.
- **FR-035**: Requests failing their provider check MUST be rejected before anything is stored. Mailgun signatures MUST also be rejected if the timestamp is stale, to prevent replays. Secrets MUST be compared in constant time. A route whose secret or key is not configured MUST reject all requests.
- **FR-036**: The direct route MUST NOT be usable by arbitrary internet hosts to inject mail that can execute commands. The operator MUST be able to restrict it (shared secret or network allow-list). Sender identity from an unrestricted direct route is treated as unverified under FR-037.
- **FR-037**: Messages are accepted from any sender regardless of authentication results (pilot finding: rejecting failures lost 14% of genuine replies). However, state-changing commands (CANCEL, CONFIRM, DECLINE) MUST be carried out only if the sender's identity is verified: the inbound provider reports a passing sender authentication result for the From domain, or the request came through a direct route the operator has restricted and vouches for. Otherwise the reply is treated as a message and the sender is told, with a pointer to the link in the original email, that the command could not be verified.
- **FR-038**: Authentication results as reported by the provider MUST be kept with the inbound log record for troubleshooting.
- **FR-039**: Processing MUST happen after the request is acknowledged, with 3 retries and exponential backoff, and MUST be idempotent for duplicate deliveries.
- **FR-040**: A delivery script and written instructions for Postfix and Exim MUST be provided for the direct route, including how to restrict it.

**Privacy, retention, observability**

- **FR-041**: Inbound log records (provider, sender, recipients, subject, status, authentication results, matched booking, error) MUST be deleted after 30 days. Application logs MUST NOT contain message bodies.
- **FR-042**: Messages MUST be deleted when their booking is deleted.
- **FR-043**: The system MUST make it possible to measure: share of bookings with a reply; replies per 100 bookings; share of cancellations and confirmations done by reply; share of replies matched by token, number, reference, or unmatched; inbound volume per provider per hour; processing failures; relay sends and bounces.

### Key Entities

- **Booking Reply Address**: the single unguessable address that belongs to one booking (one per booking, per slot on seated events). Carried in the Reply-To of every email for that booking.
- **Message**: one entry in a Conversation: sender kind (host, attendee, guest, outside), sender address and name, the attendee record if any, the plain-text body, the command (if any) and its outcome, the provider's message reference, when it arrived, and who it is visible to.
- **Conversation**: the ordered messages of one booking (one time slot on seated events), shown to the host and to entitled attendees.
- **Inbound Email Record**: troubleshooting log row for each received email: provider, sender, recipients, subject, authentication results, status (queued, processed, ignored, failed), matched booking, error. Kept 30 days.
- **Booking History Entry**: audit record for every command with source "email reply" and the sender's address.
- **Settings**: host-level and event-type-level on/off, and instance-level configuration (inbound domain, provider, secrets).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 98% of replies to booking emails are matched to the correct booking (under 2% unmatched), measured on design-partner instances in beta.
- **SC-002**: A relayed message reaches all intended recipients within 2 minutes of the reply being received in 95% of cases.
- **SC-003**: 100% of attempted CONFIRM and DECLINE commands from anyone other than the verified host leave the booking unchanged, in testing that includes forged From addresses.
- **SC-004**: 100% of cancellations and confirmations by reply produce the same notifications, calendar changes, fees and refunds as the corresponding button.
- **SC-005**: No recipient ever sees the name or email of an attendee they could not already see on the booking page (zero occurrences across seated tests with attendees hidden).
- **SC-006**: Operators with each of the four setups can receive their first reply in the Conversation within 30 minutes by following the admin page instructions.
- **SC-007**: Operator-forwarded replies fall by at least 80% among design partners within 30 days of beta.
- **SC-008**: Within 30 days of GA, at least 25% of cancellations on instances with the feature on are made by reply, and at least 50% of confirmations (pilot reference: 38% and 71%).
- **SC-009**: Two auto-responders replying to each other produce no more than 50 relayed messages per booking per day.
- **SC-010**: Inbound requests with a wrong secret, bad signature or stale timestamp store nothing and relay nothing in 100% of tests.

## Assumptions

- **Sender trust (decision)**: The PRD says to read the sender "by the From address" and keep authentication results in the log only. Taken literally, anyone who knows a host's or attendee's address could forge a From line and CONFIRM, DECLINE or CANCEL, which contradicts the goal that only the host decides. Decision: keep the PRD's rule for messages (accept regardless of authentication) but require verified identity for the three state-changing commands (FR-037). Replies failing verification still land as messages. This deviates from the PRD wording and needs sign-off from the PRD owner.
- **Direct route trust (decision)**: The PRD's direct route has no authentication so the script needs no key. Left open, anyone on the internet could post forged mail. Decision: messages are accepted unverified, commands only if the operator restricts the route (FR-036, FR-037). Operators can configure an optional shared secret or network allow-list; the script supports an optional secret. This also needs PRD owner sign-off.
- **Booking number matching (decision)**: Booking numbers are sequential and guessable, so matching by number alone only accepts participants (FR-023).
- **Seated events with hidden attendees (decision)**: The PRD wants cross-attendee conversation (Flow D) and also no new visibility (G5) and the partner's attendees are hidden from each other. Decision: messages cross between seats but sender identities are anonymised as "Another attendee" (FR-027).
- **Seated cancel (decision)**: "Cancels the booking the email is about" is read as the sender's seat for attendees, the whole slot for the host, matching the Cancel links.
- **Rescheduled bookings**: a reschedule creates a new booking with its own address; old addresses get a notice.
- **Closed bookings**: messages are accepted on cancelled and past bookings for 30 days after the booking's end.
- **Team events**: only the booking owner is the host for commands.
- **Typos (decision)**: The PRD lists "a typo in the keyword" as a command failure that gets a reply, but a typo cannot be told apart from free text without guessing. Typos are messages (see Edge Cases).
- **Notices rate limit**: one notice per sender per booking per day, an addition to prevent spoof-driven backscatter.
- **Settings precedence**: the event-type setting "follows" the host setting, meaning either one off disables replies.
- **Rollout**: behind the `booking-replies` flag, enabled for design partners in beta and by default where an inbound domain is set at GA.
- **Languages**: command keywords are English only at launch. Localised aliases (open question 4) are out of scope. Notices and relay emails use existing localisation.
- **Out of scope**: AI interpretation, attachments, RESCHEDULE command, SMS/WhatsApp, changes to outgoing email delivery, pinning messages, "replied by email" badge. Whether to build these is among the PRD's open questions and is deferred.
- **Existing systems reused**: the existing cancel and confirm behaviour, the existing task queue with retries, existing booking history, existing cleanup schedule for the 30-day log deletion, and existing email templating are reused rather than duplicated.
