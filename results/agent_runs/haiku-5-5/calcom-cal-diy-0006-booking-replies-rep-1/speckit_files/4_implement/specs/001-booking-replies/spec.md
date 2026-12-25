# Feature Specification: Booking Replies

**Feature Branch**: `001-booking-replies` (name reserved; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Booking Replies — just hit Reply" (PRD, approved for build; beta 2027-02-22, GA in v6.5 on 2027-04-05)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Replies to a booking email reach everyone on the booking (Priority: P1)

A host or an attendee replies to any booking email. The reply is saved to the booking's Conversation and relayed by email to the other people on that booking, so nobody has to forward anything by hand.

**Why this priority**: This is the core promise of the feature (every reply reaches a person). Today these replies are lost in a no-reply mailbox. Every other story depends on messages being captured and relayed.

**Independent Test**: Create a booking between a host and one attendee. The attendee replies to the confirmation email. Check that the message appears in the booking's Conversation for the host and on the attendee's booking page, that the host receives one relayed email containing the message text, the booking card and the "In this conversation" list, and that the attendee does not receive a copy of their own message.

**Acceptance Scenarios**:

1. **Given** a booking between host Tom and attendee Priya, **When** Priya replies "Running 10 minutes late, sorry!" to the confirmation email, **Then** the message is saved to the booking's Conversation and Tom receives one email from "Priya Nair via Cal.diy" that contains her text, the booking card and the list of people on the booking.
2. **Given** Tom has received that relayed email, **When** he replies "No problem", **Then** his reply is saved as a new message in the same Conversation and relayed to Priya.
3. **Given** a reply arrives from an address that is not the attendee's address (for example, an assistant) but still carries the booking's reply address, **When** it is processed, **Then** it is saved as a message from an outside address and relayed to the host only.
4. **Given** a reply contains quoted earlier emails and a signature, **When** it is saved, **Then** only the reply text above the quoted history is stored and relayed.
5. **Given** a reply contains attachments, **When** it is saved, **Then** the attachments are dropped and the message notes how many were not included (for one attachment: "1 attachment was not included").

---

### User Story 2 - Cancel a booking by replying CANCEL (Priority: P2)

An attendee or host replies to a booking email with a message that starts with CANCEL. The booking is cancelled exactly as if the person had pressed the Cancel link in that email. The text after CANCEL on the first line is the cancellation reason.

**Why this priority**: Cancellations by reply are the most-used command in the pilot (38% of cancellations). They reduce no-shows and late discoveries at the front desk.

**Independent Test**: Create a booking, have the attendee reply "CANCEL feeling unwell" to the reminder email, and verify that the booking is cancelled with that reason, that the usual cancellation emails go to everyone, and that the Conversation shows "Cancelled by reply from <sender address>".

**Acceptance Scenarios**:

1. **Given** an active booking, **When** the attendee replies "CANCEL feeling unwell", **Then** the booking is cancelled with the reason "feeling unwell", the usual cancellation emails are sent, and the Conversation records the cancellation and the sender's address.
2. **Given** an active booking, **When** the host replies "CANCEL", **Then** the whole booking is cancelled, the same as the host's Cancel link.
3. **Given** a seated event with several seat attendees in one time slot, **When** one seat attendee replies "CANCEL", **Then** only that person's seat is cancelled and the other seats stay booked.
4. **Given** a booking that has already ended or is already cancelled, **When** an attendee replies "CANCEL", **Then** nothing changes and the sender receives a notice explaining the command could not be carried out.
5. **Given** a reply that begins "Cancellation please" or "CANCLE", **When** it is processed, **Then** it is treated as a message, not a command.
6. **Given** a reply from an outside address that begins "CANCEL", **When** it is processed, **Then** the booking is not cancelled and the text is relayed to the host as a message.

---

### User Story 3 - Host confirms or declines a booking request by reply (Priority: P2)

The host replies to a booking request email with CONFIRM or DECLINE. The booking is confirmed or declined exactly as if the host had pressed the Confirm or Decline button in that email. Nobody else can do this.

**Why this priority**: Pilot bookkeepers confirmed 71% of requests by reply once they knew they could. Requests that sit unconfirmed lose the client.

**Independent Test**: Create a booking request that needs confirmation. The host replies "CONFIRM" to the request email. Verify that the booking is confirmed, the attendee gets the normal confirmation email, the calendar event is created, and the booking history records the reply as the source. Repeat with DECLINE and a reason.

**Acceptance Scenarios**:

1. **Given** a booking request waiting for the host's confirmation, **When** the host replies "CONFIRM", **Then** the booking is confirmed and all the emails, calendar updates and other effects of pressing Confirm happen.
2. **Given** a booking request waiting for confirmation, **When** the host replies "DECLINE too busy that week", **Then** the booking is declined with the reason "too busy that week" and the usual decline emails are sent.
3. **Given** a booking request, **When** the attendee replies "CONFIRM", **Then** the booking stays unconfirmed, the reply is saved and relayed as a message, and the attendee receives a notice that the command was not carried out.
4. **Given** a booking that is already confirmed, **When** the host replies "CONFIRM", **Then** nothing changes and the host receives a notice with the booking card.
5. **Given** a booking request that still needs confirmation and a command that cannot be carried out, **When** the notice is sent, **Then** it includes Confirm and Decline controls so the host can finish with one click.

---

### User Story 4 - Seated event: one conversation per time slot (Priority: P3)

On a seated event, everyone who took a seat in the same time slot shares one Conversation. A host's message reaches every seat in the slot. Whether seat attendees can see each other's messages and identities follows the event type's **Show attendees** setting.

**Why this priority**: This is the main use case for the workshop operator (Cohort Studio), but it is a narrower group than the basic reply flow and has the most privacy questions.

**Independent Test**: Create a seated event with three seats in one slot and Show attendees on. The host replies to the organizer email with a pre-read link. All three seat attendees receive it. One attendee replies with a question and the host and other attendees receive it. Repeat with Show attendees off and verify that seat attendees do not learn each other's identities.

**Acceptance Scenarios**:

1. **Given** a seated slot with Show attendees on, **When** the host replies "Pre-read attached as a link: ...", **Then** every seat attendee in that slot receives the message.
2. **Given** the same slot, **When** one seat attendee asks a question, **Then** the host and the other seat attendees receive it, and it appears in the shared Conversation.
3. **Given** a seated slot with Show attendees off, **When** a seat attendee replies, **Then** the message goes to the host only and other seat attendees do not see it or the sender's address.
4. **Given** a seated slot with Show attendees off, **When** the host sends a message, **Then** every seat attendee receives it, and the "In this conversation" list shows only the host and the sender, never the other seat attendees.

---

### User Story 5 - A forwarded or assistant reply reaches the host (Priority: P3)

Someone who is not on the booking, such as an assistant, a colleague or a shared inbox, replies to a forwarded booking email. The message reaches the host, and the host can see who sent it.

**Why this priority**: The pilot found 31% of replies came from addresses the system did not email. Dropping them loses information, but these messages do not change the booking.

**Independent Test**: Forward a booking email to an address that is not on the booking. From that address, reply to the forwarded message with a sentence. Verify that the host receives it, labelled with the sender's address, and that attendees do not receive it.

**Acceptance Scenarios**:

1. **Given** a forwarded booking email, **When** an outside address replies with "Tom is out Friday, can we move this?", **Then** the message is saved in the Conversation marked "from <address>" and relayed to the host only.
2. **Given** an outside address replies "CONFIRM" or "CANCEL", **When** it is processed, **Then** no action is taken on the booking and the text is treated as a message.

---

### User Story 6 - Hosts control whether booking emails accept replies (Priority: P3)

A host can turn Booking Replies off for all of their booking emails, or for one event type. When it is off, new booking emails do not invite replies, and replies to older emails get a short notice.

**Why this priority**: Some hosts will not want replies in their workflow, and this must be a clean opt-out.

**Independent Test**: Turn off the host setting, create a booking and confirm its email has no reply address. Then reply to an email sent before the change and verify the sender receives "This address no longer accepts replies" and nothing is relayed.

**Acceptance Scenarios**:

1. **Given** a new host account, **When** the host opens Settings → General, **Then** "Let people reply to booking emails" is on.
2. **Given** an event type where Booking Replies is on but the host setting is off, **When** a booking is made, **Then** its emails carry no reply address.
3. **Given** a reply to an email sent while Booking Replies was on, **When** the host has since turned it off, **Then** the sender receives "This address no longer accepts replies" and nothing is saved or relayed.
4. **Given** an instance where the inbound domain is not configured, **When** booking emails are sent, **Then** they carry no reply address and behave as they do today.

---

### User Story 7 - Operator sets up and troubleshoots inbound email (Priority: P4)

An instance operator connects one of the supported inbound channels, then uses the admin page to confirm mail is arriving and to see what happened to recent replies.

**Why this priority**: Required for self-hosted operators to adopt the feature, but it does not change what a booking does for end users.

**Independent Test**: Configure one hosted provider and send a test reply. Open the admin page and check the inbound domain, the setup instructions, and that the reply appears in the last-50 list with status. Send a request with a wrong secret and verify it is rejected and does not appear as processed.

**Acceptance Scenarios**:

1. **Given** an operator on the admin page, **When** they open Booking Replies, **Then** they see the configured provider, the inbound domain, setup instructions for that provider and the last 50 inbound emails with status.
2. **Given** an inbound request that fails the provider's verification, **When** it is received, **Then** it is rejected and not processed.
3. **Given** a provider migration in progress, **When** replies arrive through either the old or the new channel, **Then** both are processed.
4. **Given** an operator who runs their own mail server, **When** the mail server passes each incoming message to the inbound channel for raw messages, **Then** the message is processed like a hosted-provider message.

---

### Edge Cases

- A reply has no reply address, no booking number in the subject and no matching earlier message reference: it is logged as ignored and no notice is sent, to avoid replies to replies.
- A reply carries a reply address whose booking has been deleted: the sender gets "This address no longer accepts replies".
- An auto-reply, out-of-office message or bounce arrives: it is logged as ignored and is neither saved nor relayed, and no notice is sent.
- The same reply is delivered twice by a provider retry: it is saved and relayed once.
- A reply has no text left after quoted history and signature are removed (only attachments): it is logged as ignored.
- A reply is HTML only: it is converted to plain text before anything else happens.
- A reply body is longer than 10,000 characters: it is stored truncated with a note that it was shortened.
- A booking receives more than 50 relayed messages in one day: further messages are stored and shown to the host but not relayed.
- A spoofed or forwarded sender claims to be the host and replies "CONFIRM" without the booking's reply address: the command is not carried out and the message is treated as a message.
- The sender's address matches both the host and an attendee: the sender is treated as the host.
- The sender's address matches more than one seat in the same seated event: messages are allowed, but commands are refused and the sender is asked to use their seat's own link.
- A reply's first word is "reschedule", a language alias such as "ABSAGEN", or "Confirmed, thanks": all are treated as messages.
- The host confirms the booking in the web app at the same moment a CONFIRM reply arrives: the second action finds the booking already confirmed and gets the "already confirmed" notice; no duplicate effects occur.
- A CANCEL reason longer than 500 characters: the stored reason is truncated to 500 characters.
- A command arrives for a booking that is in the past but not cancelled: the command is refused with a notice; the message is still accepted.
- A message arrives for a cancelled booking: it is saved and relayed so people can say why, and no command is carried out.

## Requirements *(mandatory)*

### Functional Requirements

**Reply addresses**

- **FR-001**: Every booking email sent to the host or an attendee (including confirmations, requests, reminders, reschedules and cancellations) MUST carry a reply address for that booking whenever Booking Replies is effectively on for it. Sending address behaviour is unchanged.
- **FR-002**: Each booking MUST have exactly one reply address, shared by all of its emails and by all seats of a seated time slot, so that replies to any of them land in the same Conversation.
- **FR-003**: Booking email subjects MUST end with the booking number in brackets, for example "Confirmed: Intro call with Tom Reyes [#48213]".
- **FR-004**: When a reply does not arrive at a booking's reply address, the system MUST try to match it first by the booking number in the subject, then by the reference to an earlier message the system sent. A reply matched this way MUST be treated as a message only and MUST never run a command.
- **FR-005**: Bookings that existed before this feature MUST receive a reply address the next time an email is sent for them.

**Reading a reply**

- **FR-006**: The system MUST use only the reply text above quoted history and signatures. HTML-only replies MUST be converted to plain text first.
- **FR-007**: A reply is a command only when its first word is CANCEL, CONFIRM or DECLINE, compared case-insensitively and ignoring trailing punctuation. For CANCEL and DECLINE, the rest of the first line is the reason, stored up to 500 characters.
- **FR-008**: Every reply that is not a command MUST be treated as a message.
- **FR-009**: The system MUST identify the sender by the From address: as the host if it matches the host's account email or a verified secondary email; otherwise as an attendee, guest or seat attendee if it matches that person's email on the booking; otherwise as an outside address. When an address matches both the host and an attendee, the host applies.
- **FR-010**: A command MUST run only when the reply arrived at the booking's own reply address (FR-004 fallbacks never run commands).
- **FR-011**: Commands are limited by sender: the host may CANCEL, CONFIRM and DECLINE; an attendee, guest or seat attendee may CANCEL only; an outside address may run no commands.
- **FR-012**: A command from a sender who is not allowed to run it MUST be saved and relayed as a message, and the sender MUST receive a notice that the command was not carried out.

**Actions**

- **FR-013**: CANCEL MUST do what the Cancel link in the email being replied to does. For a host or a non-seated attendee, that cancels the booking. For a seat attendee, it cancels only that seat.
- **FR-014**: CONFIRM and DECLINE MUST do what the Confirm and Decline buttons do, and only for a booking waiting for confirmation. They MUST trigger the same emails, calendar changes, webhooks, refunds and workflow triggers as the buttons.
- **FR-015**: Every command MUST be recorded in the booking's history with the source "reply" and the sender's address, and its result MUST be stored on the saved message.
- **FR-016**: When a command cannot be carried out (booking already ended, already confirmed or cancelled, not waiting for confirmation, sender not permitted, ambiguous seat), the sender MUST receive a notice stating why, with the booking card. While the booking still waits for confirmation, the notice MUST include Confirm and Decline controls.
- **FR-017**: A reply to a reply address the system does not recognise, or to a booking whose host has turned Booking Replies off, MUST receive one short notice: "This address no longer accepts replies". A reply with no usable reference at all MUST be logged as ignored and receive no notice.

**Conversation**

- **FR-018**: Every accepted message MUST be saved to the booking's Conversation with: sender name and address, sender type (host, attendee, guest, seat attendee or outside address), time, text, and any command outcome.
- **FR-019**: The Conversation MUST be visible in the host's booking details in the Bookings list and on the booking page that attendees open from their emails. Attendees MUST NOT need an account to read or reply.
- **FR-020**: Each message MUST be relayed by email to everyone on the booking except the sender, including the host, attendees and guests. Messages from an outside address MUST be relayed to the host only.
- **FR-021**: Each relayed email MUST show the sender as "<sender name> via Cal.diy" from the platform's sending address, with a reply address that continues the same Conversation. It MUST contain the message text, the booking card (title, time, location, links) and an "In this conversation" line listing the name and email of everyone who receives it.
- **FR-022**: Each relayed email MUST be sent to one recipient only; no recipient list may be shared between recipients.
- **FR-023**: Messages the host sends from the Conversation panel in the web app MUST follow FR-020 to FR-022 in the same way.
- **FR-024**: On a seated event, all seats in a time slot share one Conversation. When Show attendees is on, every message reaches all of that slot's seat attendees and the host. When Show attendees is off, host messages reach every seat attendee but seat attendee messages reach the host only, and seat attendees MUST NOT see other seat attendees' names, addresses or messages.
- **FR-025**: Attachments MUST be dropped and the stored message MUST state how many were not included.
- **FR-026**: Stored message text MUST be limited to 10,000 characters, with a note when it was shortened.
- **FR-027**: No more than 50 messages per booking per day MAY be relayed. Further messages MUST still be saved and shown to the host, flagged as not relayed.
- **FR-028**: Auto-replies, out-of-office messages and bounce messages MUST be logged as ignored and MUST NOT be saved, relayed or answered.
- **FR-029**: A message delivered more than once by a provider MUST be saved and relayed once.

**Settings and availability**

- **FR-030**: The host setting "Let people reply to booking emails" MUST exist in Settings → General and be on by default.
- **FR-031**: The event-type setting "Booking Replies" MUST exist on the Advanced tab and be on by default. It takes effect only when the host setting is also on.
- **FR-032**: Booking Replies MUST be active on an instance only when the inbound domain is configured and the feature flag for the feature is enabled.
- **FR-033**: When Booking Replies is off for a booking, its new emails MUST carry no reply address.

**Inbound email and administration**

- **FR-034**: The system MUST accept inbound email from the hosted providers Postmark, Mailgun and SendGrid, and from an operator's own mail server that passes raw messages to a dedicated inbound channel.
- **FR-035**: An inbound request that fails its provider's verification MUST be rejected and not processed.
- **FR-036**: All four inbound channels MUST accept mail whichever provider the operator has labelled as configured, so that migrations do not lose replies in flight.
- **FR-037**: Inbound requests MUST be acknowledged quickly, and the work that follows MUST run in the background with retries and exponential backoff.
- **FR-038**: The instance admin page MUST show the configured provider, the inbound domain, setup instructions for that provider, and the last 50 inbound emails with their status and reason.
- **FR-039**: Inbound email log entries MUST be kept for 30 days and then deleted. They MUST record sender, recipients, subject, status, linked booking, error and provider authentication results, and MUST NOT record message bodies.
- **FR-040**: Provider authentication results (SPF, DKIM, DMARC) MUST be recorded in the log only. They MUST NOT decide whether a reply is accepted.
- **FR-041**: Standard application logs MUST NOT include message bodies.

**Privacy and permissions**

- **FR-042**: Booking Replies MUST NOT reveal to any person information they could not already see on the booking page. The "In this conversation" list and Conversation visibility MUST follow FR-024.
- **FR-043**: Attendees, guests, seat attendees and outside addresses MUST NOT be able to confirm or decline a booking request.
- **FR-044**: The feature MUST NOT parse replies with AI or any other interpretation beyond the exact keywords in FR-007.

### Key Entities

- **Booking** (existing): The unit everything attaches to. It has one reply address, one Conversation, and a history of its changes. On a seated event, all seats in a time slot share one booking.
- **Booking Reply Address**: The unique address that belongs to a booking, shown in its emails. It stays the same for the booking's life and is the only way a reply is matched with certainty.
- **Conversation Message**: One accepted reply or host message on a booking. Holds the sender's name, address and type, a link to the attendee record where there is one, the text, the time, any command and its outcome, and a reference to the original email.
- **Inbound Email Record**: One inbound email as received, with provider, sender, recipients, subject, authentication results, status, linked booking and any error. Kept for 30 days.
- **Booking History Entry** (existing, with a new source "reply"): Records each command, the sender's address and the result.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 95% of genuine replies to booking emails are saved to the booking's Conversation, or acted on, within 2 minutes of arriving at the operator's mail system.
- **SC-002**: Fewer than 2% of replies to booking emails fail to match a booking (the pilot baseline was 6% lacking a usable reply address).
- **SC-003**: In acceptance tests, every relayed message reaches every intended recipient except its sender, and no recipient receives a copy of their own message.
- **SC-004**: In acceptance tests, a booking request is confirmed or declined by reply in under 1 minute from the host's reply, with the same emails and results as pressing the button.
- **SC-005**: In acceptance tests, zero commands are carried out for a sender who is not allowed to run them, and zero commands are carried out from a reply that lacks the booking's reply address.
- **SC-006**: In acceptance tests with Show attendees off, no seat attendee can see another seat attendee's name, address or message.
- **SC-007**: Operators running a supported inbound channel report that replies arrive without manual forwarding; the share of operators who forward replies by hand falls from the October 2026 baseline (29 of 61) within two release cycles after GA.
- **SC-008**: Test runs with two automated responders replying to each other stop being relayed at 50 messages per booking per day.

## Assumptions

- Users reach booking emails through their normal mail clients and reply to them as they do today; no app or extra step is needed.
- The existing cancellation, confirmation, decline, calendar, webhook, refund and workflow behaviours are correct and are reused as they are, through the same actions the buttons use.
- The existing background-task and scheduled-cleanup mechanisms are available for background processing and the 30-day log retention.
- Operators can configure a mail domain and provider secrets for their instance. Operators who do not set an inbound domain keep today's behaviour.
- Message text is plain text; no rich formatting is kept.
- Outgoing email, including the sending address, is unchanged.
- Only the English keywords CANCEL, CONFIRM and DECLINE are recognised.

### Out of Scope

- A RESCHEDULE command. Replies that say "reschedule" are messages, and the relayed email includes the usual reschedule link.
- SMS, WhatsApp or any channel other than email.
- Attachments in relayed messages.
- Pinning a message to the top of a seated Conversation (PRD open question 1, targeted for v6.6).
- A "replied by email" badge in the Bookings list. The Conversation count is the only indicator (PRD open question 2).
- Localised keyword aliases such as ABSAGEN or ANNULER (PRD open question 4).

### Decisions Taken Without Clarification

Each decision below resolves a point the PRD leaves open, conflicts with another PRD requirement, or carries a security or privacy risk. Each is recorded so a reviewer can reverse it.

1. **Sender recognition is by From address (PRD §2.2), and commands also need the reply address.** A From address can be forged, and booking numbers are sequential and guessable. Commands therefore run only when the reply arrives at the booking's own reply address (FR-010). Fallback matches (FR-004) can only create messages. Cost: a reply that lost its reply address (about 6% in the pilot) cannot run a command and gets a notice. Revisit after the beta using the routing-quality metric.
2. **Known residual risk: forged sender with a known reply address.** The reply address is effectively a secret. Anyone who has it (for example from a forwarded email) and can forge a host's From address could run CONFIRM or CANCEL. The PRD's decision not to check DMARC stays in place (FR-040). The mitigations are the booking history entry for every command (FR-015), the notice to the booking's host and attendees on every cancellation or confirmation, and the daily relay cap. Flagged for the security review before GA.
3. **Seated events and the "no new visibility" rule (G5) conflict with Flow D.** Flow D shares a seat-attendee thread across the slot, while Appendix A says Cohort Studio hides attendees from each other. This spec follows G5: with Show attendees off, seat attendees do not see each other (FR-024). Flow D is available only when Show attendees is on. **Needs PM confirmation before the design partner call on 2027-03-15**, because Cohort Studio may need to turn Show attendees on.
4. **Seat-attendee CANCEL cancels only that seat**, because that is what the Cancel link in a seat email does. The host's CANCEL cancels the whole booking, as the host's link does.
5. **FR-008 and FR-015 overlap.** A command from a sender who cannot run it is saved and relayed as a message (FR-008) and also gets a notice (FR-012). Both apply.
6. **Replies that match no reference at all get no notice** (ignored and logged), to prevent reply loops. Replies to a known but disabled or deleted booking get the FR-017 notice, as the PRD requires.
7. **Booking Replies is effectively on only when the feature flag is on, the inbound domain is set, the host setting is on and the event-type setting is on** (FR-030 to FR-032). The PRD names both a feature flag and an environment setting; both are required.
8. **Cancelled and past bookings:** messages are still saved and relayed (so people can say why); commands are refused with a notice.
9. **Reply cap:** over the 50-per-day relay cap, messages are saved and flagged but not relayed. The PRD did not say what happens to the overflow.
10. **Maximum CANCEL reason length is 500 characters.** The PRD does not set a limit; this matches the length used for other notes.
11. **Mixed matches:** an address that matches more than one seat in the same seated event can send messages but cannot run commands.
12. **Retention:** messages are kept for as long as their booking is kept, and removed with it. Inbound log entries follow the PRD's 30-day rule.
13. **Provider verification still applies.** Only sender checks are relaxed; the webhook authentication listed in the PRD (basic auth, signature or key) is enforced (FR-035).

### Dependencies

- The existing booking cancellation and confirmation flows, including their emails, calendar updates and webhooks.
- The existing booking history.
- Background task processing and the existing scheduled cleanup.
- A feature flag for the rollout, as defined in the PRD (`booking-replies`).
