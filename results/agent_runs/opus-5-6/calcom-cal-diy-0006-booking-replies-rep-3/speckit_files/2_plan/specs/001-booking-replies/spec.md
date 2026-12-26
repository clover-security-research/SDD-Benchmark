# Feature Specification: Booking Replies

**Feature Branch**: `001-booking-replies`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: PRD "Booking Replies — just hit Reply" (Mireille Dubois, last updated 2026-12-07; beta 2027-02-22, GA in v6.5 on 2027-04-05). Make replies to booking emails work: ordinary replies become messages in the booking's Conversation, and replies starting with CANCEL, CONFIRM or DECLINE carry out that action. References such as "PRD FR8" point to that document.

> **Read first**: some PRD statements conflict with the PRD's own goals (G4 "only the host decides", G5 "no new visibility") or with how bookings already work. This spec resolves them in favour of the goals. Every such change is listed in [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd).

## User Scenarios & Testing *(mandatory)*

**People on a booking**

- **Host**: the Cal.diy user who owns the booking.
- **Attendee**: the person who booked.
- **Guest**: an extra person added by the attendee.
- **Seat attendee**: a person holding a seat on a seated event. All seats in a time slot share one booking.
- **Outside address**: anyone else who replies.

"Participant" means host, attendee, guest or seat attendee.

**How sure we are who sent a reply**

- **Verified participant**: the reply came to a participant's personal reply address *and* its From address is that same participant's.
- **Outside sender**: the reply came to a valid personal reply address, but From is not that participant's address.
- **Unverified sender**: the reply had no reply address we can use and was matched only by booking number or email threading, whatever its From address says.

### User Story 1 - Send a message by replying (Priority: P1)

Priya booked "Intro call" with Tom. She replies to her confirmation, "Running 10 minutes late, sorry!". Tom receives it by email and sees it on the booking. He replies, and Priya receives his answer the same way.

**Why this priority**: Lost replies are the core problem. This story alone delivers value.

**Independent Test**: Create a booking with one attendee and one guest, reply from each participant's mailbox, and check delivery and the saved Conversation.

**Acceptance Scenarios**:

1. **Given** a booking with a host, attendee and guest, **When** the attendee replies to their confirmation with ordinary text, **Then** the host and guest each receive one relayed email with that text and the booking card, the attendee receives no copy, and the message is saved on the booking.
2. **Given** a relayed email, **When** its recipient replies to it, **Then** the reply joins the same Conversation under that recipient's name.
3. **Given** a reply with quoted history and a signature, **When** it is processed, **Then** only the new text above them is saved and relayed.
4. **Given** a reply with one attachment, **When** it is processed, **Then** the attachment is dropped and the message says "1 attachment was not included".
5. **Given** an assistant replies to an email the host forwarded, **When** it is processed, **Then** the message reaches the host only, is marked with the assistant's address, and is not visible to attendees or guests anywhere.
6. **Given** a relayed outside message, **When** the host reads it, **Then** the email says only the host received it and that a reply goes to the people on the booking, not to the outside sender.

---

### User Story 2 - Cancel by replying (Priority: P1)

A Northfield patient replies "CANCEL feeling unwell". The booking is cancelled with that reason, as if the patient had used the Cancel link in their own email.

**Why this priority**: Unread cancellations waste slots. In the pilot, 38% of cancellations came in by reply.

**Independent Test**: Reply CANCEL as each kind of sender on regular, seated, paid and cancellation-disabled bookings, and compare with that person's own Cancel link.

**Acceptance Scenarios**:

1. **Given** an upcoming booking, **When** its attendee replies "CANCEL feeling unwell", **Then** the booking is cancelled with reason "feeling unwell", the usual cancellation emails and follow-on actions happen, and the booking history names the attendee as the person who cancelled.
2. **Given** a seated slot with 20 seats taken, **When** one seat attendee replies CANCEL, **Then** only their seat is cancelled and the other 19 seats and the session are unaffected.
3. **Given** a seated slot, **When** the host replies CANCEL, **Then** the whole session is cancelled.
4. **Given** a card hold where cancelling now would incur a late-cancellation fee, **When** the attendee replies CANCEL, **Then** nothing is cancelled or charged yet, the attendee is told the fee and given their cancel link where they accept it, and the host is told that the attendee asked to cancel.
5. **Given** the same booking outside the fee window, **When** the attendee replies CANCEL, **Then** it is cancelled without a fee.
6. **Given** the same booking inside the fee window, **When** the host replies CANCEL with a reason, **Then** it is cancelled and the attendee is not charged.
7. **Given** an event type that does not allow cancelling, or requires a reason that was not given, **When** a participant replies CANCEL, **Then** the booking is unchanged and they are told why.
8. **Given** an outside or unverified sender, **When** they reply CANCEL, **Then** the booking is unchanged.

---

### User Story 3 - Host confirms or declines by replying (Priority: P1)

A Ledgerline bookkeeper receives a booking request and replies "CONFIRM". The booking is confirmed, the attendee receives the normal confirmation and the calendar event is created.

**Why this priority**: Requests that nobody acts on are Ledgerline's main problem. In the pilot, 71% of requests were confirmed by reply.

**Independent Test**: Request a booking that needs confirmation, reply as each kind of sender, and check that only the host can decide.

**Acceptance Scenarios**:

1. **Given** a booking waiting for confirmation, **When** the host replies "CONFIRM" from an account email or verified secondary email, **Then** it is confirmed with the same result as the Confirm button.
2. **Given** a booking waiting for confirmation, **When** the host replies "DECLINE fully booked", **Then** it is declined with reason "fully booked".
3. **Given** a booking waiting for confirmation, **When** an attendee or guest replies CONFIRM or DECLINE, **Then** it stays unconfirmed, the text is handled as a message, and the notice they receive contains no way to confirm or decline.
4. **Given** the attendee sends "CONFIRM" to their own reply address with the host's address forged as From, **When** it is processed, **Then** the booking stays unconfirmed.
5. **Given** anyone sends "CONFIRM" to the bare reply address with the booking number in the subject and the host's address as From, **When** it is processed, **Then** the booking stays unconfirmed and the host is told at their address on file.
6. **Given** a booking already confirmed, declined, cancelled or ended, **When** the host replies CONFIRM or DECLINE, **Then** its status does not change and the host is told why.

---

### User Story 4 - One conversation per workshop session (Priority: P2)

Cohort Studio's host replies to the organizer email with a link to the pre-read. Every seat attendee gets it. One asks a question, and the host answers once for everyone, without attendees learning each other's names or addresses.

**Why this priority**: This is Cohort Studio's main use case. It builds on User Story 1 and must respect the attendee visibility setting.

**Independent Test**: Fill several seats with **Show attendees** off, exchange messages, and inspect every email and page attendees can reach. Repeat with it on.

**Acceptance Scenarios**:

1. **Given** a seated slot, **When** the host sends a message, **Then** every current seat attendee receives it in a separate email.
2. **Given** **Show attendees** is off, **When** a seat attendee sends a question, **Then** the host sees who asked, while other seat attendees see the question from "An attendee" with no name, address or other identifying detail.
3. **Given** **Show attendees** is off, **When** a seat attendee reads "In this conversation", **Then** it lists the host and themselves, and says that other attendees of the session also receive messages.
4. **Given** **Show attendees** is on, **When** a seat attendee reads a relayed email, **Then** they see the names and addresses their booking page would show them.
5. **Given** a person cancels their seat or moves to another slot, **When** a new message is sent in the original slot, **Then** they do not receive it and can no longer open that slot's Conversation.

---

### User Story 5 - Read the Conversation on the booking (Priority: P2)

The host reads and writes messages in the booking's details. Attendees read them on the booking page they open from their emails, without an account.

**Why this priority**: It gives everyone a record, but email alone already carries the messages.

**Independent Test**: Exchange messages, then open the booking as host, attendee, seat attendee and stranger, and compare what each sees.

**Acceptance Scenarios**:

1. **Given** a booking with messages, **When** the host opens its details in the Bookings list, **Then** all messages and command results appear in time order.
2. **Given** the host writes in the panel, **When** they send, **Then** the message is relayed under the same rules as a host email reply.
3. **Given** an attendee opens their booking page, **When** the panel loads, **Then** they see messages addressed to everyone on the booking, but no outside or unverified messages.
4. **Given** a seated booking page opened without a current seat's link and without the host signed in, **When** it loads, **Then** no Conversation content is available from the page or from the data behind it.
5. **Given** a signed-in Cal.diy user with no access to a booking, **When** they request its Conversation, **Then** they are refused.

---

### User Story 6 - Operator connects inbound mail (Priority: P1)

An operator chooses Postmark, Mailgun, SendGrid or their own mail server, follows the instructions on the admin page, and checks the recent inbound log to confirm it works.

**Why this priority**: No reply can arrive without it. Hartmann & Vogel can only use their own mail server.

**Independent Test**: For each option, send a genuine email and see it logged. Then submit the same content without valid credentials and see it refused.

**Acceptance Scenarios**:

1. **Given** no inbound domain is configured, **When** booking emails are sent, **Then** they are the same as today and inbound mail is not accepted.
2. **Given** any of the four options is configured, **When** a reply arrives through it, **Then** it is accepted and appears in the log with its status.
3. **Given** any of the four options, including the operator's own mail server, **When** a submission has missing or wrong credentials, **Then** it is refused and no reply is processed.
4. **Given** an option has no credential configured, **When** anything is submitted to it, **Then** it is refused.
5. **Given** the operator changes provider and leaves the old credentials in place, **When** the old provider delivers queued replies, **Then** they are still processed.
6. **Given** a user who is not an instance admin, **When** they open the admin page or request its data, **Then** they are refused.

---

### User Story 7 - Turn Booking Replies off (Priority: P2)

A host turns replies off for all their event types, or for one.

**Why this priority**: Hosts need control over a feature that is on by default.

**Independent Test**: Toggle each setting and check new emails and replies to older ones.

**Acceptance Scenarios**:

1. **Given** the host setting is off, **When** a booking email is sent for any of their event types, **Then** it carries no Booking Replies address and its reply behaviour is what it was before this feature.
2. **Given** the host setting is on and one event type's setting is off, **When** emails are sent, **Then** only that event type is excluded.
3. **Given** the setting was turned off after an email was sent, **When** someone replies to that email, **Then** nothing is saved, relayed or carried out, and they get "This address no longer accepts replies".

---

### User Story 8 - Know when a reply did not work (Priority: P2)

Someone whose reply cannot be used is told what happened and what to do next.

**Why this priority**: A silent failure would recreate the problem this feature solves.

**Independent Test**: Trigger each failure as each kind of sender and check the notice's wording, recipient and links.

**Acceptance Scenarios**:

1. **Given** a booking waiting for confirmation, **When** the host's command cannot be carried out, **Then** the notice goes to the host's address on file with the booking card and Confirm and Decline buttons.
2. **Given** a verified attendee's command fails, **When** the notice is sent, **Then** it has the reason, their own view of the booking card and their own links, and no Confirm or Decline.
3. **Given** a reply starts with "CANCLE", **When** it is processed, **Then** it is handled as a message and the sender is told that nothing was cancelled and how to cancel.
4. **Given** an out-of-office reply or a bounce, **When** it arrives, **Then** it is not saved as a message, relayed or answered.

### Edge Cases

**Matching**

- The reply address is present but unknown: send the FR-041 notice. Do not fall back to the booking number.
- The reply address and the subject's booking number disagree: the reply address wins.
- Several valid reply addresses are present: use the one whose owner matches From. If none matches, use the first and treat the sender as outside.
- The booking number exists but the person writing has nothing to do with the booking: treated as unverified (FR-012). Nothing reveals whether the number exists.
- The host replies from an unregistered alias: treated as outside, so the host gets it back marked as delivered only to them.

**Booking lifecycle**

- The booking was rescheduled: older emails lead to the current booking, and its Conversation continues. A command applies to the current booking.
- A seat attendee moved to another slot: their address follows their seat to the new slot. The old Conversation does not follow them.
- The booking was reassigned: the new host gets their own reply address. The previous host's stops carrying host rights at once.
- The booking was cancelled or has ended: messages still work for its participants. Commands get a notice.
- A former participant replies: the message goes to the host only, and commands are not carried out.
- The booking is part of a recurring series: CANCEL, CONFIRM and DECLINE cover the same occurrences as the links in that person's email.
- The booking was deleted: treated as an unknown address.

**Content**

- The reply is empty after stripping: ignored and logged, unless attachments were dropped.
- "Cancel?" is a question, so it is a message.
- "CONFIRM see you then" confirms. The whole reply text is kept in the Conversation.
- The text or sender name contains markup, scripts or line breaks: shown as plain text, never interpreted.
- The reply is over 10,000 characters: cut at the limit, with a note that it was shortened.

**Delivery**

- The same email arrives twice, or processing is retried after a partial failure: it takes effect once.
- The host and attendee both send a command at nearly the same time: the first to complete wins and the other sender gets a notice.
- A participant has only a phone number: they are skipped in relays and no placeholder address is shown.
- One recipient's address bounces: others still receive the message.

## Requirements *(mandatory)*

### Functional Requirements

**Reply addresses and matching**

- **FR-001**: While Booking Replies is active for a booking, every booking email to its participants (organizer and attendee, all types including reminders) MUST carry a Booking Replies reply address. The visible sending address MUST stay unchanged.
- **FR-002**: The reply address MUST be personal: unique to one participant on one booking (one seat, on a seated event) and the same in all emails to them about that booking. All reply addresses of a booking MUST lead to its one Conversation.
- **FR-003**: Reply addresses MUST be impractical to guess and MUST NOT be derivable from the booking number, booking link or a person's details.
- **FR-004**: A person's reply address MUST NOT be shown to anyone else, including in relayed emails, booking pages, webhooks, integrations, logs and the admin page.
- **FR-005**: Booking email subjects MUST end with the booking number, for example `[#48213]`.
- **FR-006**: A reply MUST be matched to a booking by, in order: reply address, booking number in the subject, then the earlier email it answers.
- **FR-007**: After a reschedule, existing reply addresses MUST lead to the current booking and its Conversation MUST include the earlier messages. When only one seat moves, only that person's address follows it, without the old slot's messages.
- **FR-008**: Where an event type has a custom reply-to address, its emails MUST keep using that address.

**Recognising the sender**

- **FR-009**: A sender MUST be treated as a verified participant only when the reply came to that participant's personal reply address and From matches them: account email or verified secondary email for the host, attendee-record address for others. Matching MUST ignore letter case.
- **FR-010**: Any other sender using a valid reply address MUST be treated as outside, even if From is another participant's address.
- **FR-011**: A reply matched only by booking number or email threading MUST be treated as unverified, even if From is a participant's address, and MUST NOT carry out any command.
- **FR-012**: Outside and unverified messages MUST go to the host only, clearly marked with the sender's address and whether they are outside or unverified. They MUST be visible only to people with host access.
- **FR-013**: When an unverified reply's From is a participant's address, the system MUST send a notice to that participant's address on file, saying the reply was not sent to everyone or carried out, and how to do so from that email. If that participant is the host, this notice replaces the relay.
- **FR-014**: Mail authentication results MUST be kept for troubleshooting only and MUST NOT cause a reply to be dropped.

**Reading a reply**

- **FR-015**: The system MUST use only the text above quoted history and the signature, converting HTML-only replies to plain text.
- **FR-016**: A reply is a command when its first word, ignoring case and any trailing `.`, `,`, `:`, `;` or `!`, is exactly CANCEL, CONFIRM or DECLINE. For CANCEL and DECLINE, the rest of the first line is the reason. Everything else is a message.
- **FR-017**: Attachments MUST be dropped and their number stated in the message.

**Commands**

- **FR-018**: Commands MUST be allowed as follows:

  | Sender | Message | CANCEL | CONFIRM / DECLINE |
  |---|---|---|---|
  | Host (verified) | Everyone on the booking | Whole booking or session | Yes |
  | Attendee or guest (verified) | Everyone on the booking | Whole booking | No |
  | Seat attendee (verified) | Everyone in the slot | Own seat only | No |
  | Outside or unverified sender | Host only | No | No |

- **FR-019**: A command from a sender who may not use it MUST be handled as a message, together with the notice in FR-037 or FR-013.
- **FR-020**: A command MUST have the same effect as the matching link or button in that person's own email, including emails, calendar changes, webhooks, refunds and the occurrences covered in a recurring series.
- **FR-021**: The system MUST apply the rules for the person who sent the command, not the host's rules. This covers late-cancellation fees, required reasons, disabled cancelling and which seats are affected.
- **FR-022**: If cancelling would charge the sender a fee, the system MUST NOT cancel or charge on the reply alone. It MUST send them the fee and their cancel link, and tell the host about the request.
- **FR-023**: CONFIRM and DECLINE MUST only act on a booking that is waiting for confirmation and has not ended. CANCEL MUST only act on a booking that is neither cancelled, declined nor ended.
- **FR-024**: Every attempted command MUST be recorded in the booking history with the actual sender's address, the "email reply" source and the result. It MUST NOT be recorded as done by the host unless the host sent it.
- **FR-025**: Command results MUST appear in the Conversation, for example "Cancelled by reply from …", with the full reply text and subject to FR-030.

**Conversation**

- **FR-026**: Messages MUST be saved on the booking and shown in a Conversation panel in the host's booking details and on the booking page. Only the host can write from the panel. Others write by email.
- **FR-027**: Verified participants' messages MUST be relayed to every other current participant, one separate email each.
- **FR-028**: A relayed email MUST show "<sender name> via Cal.diy" as sender, use the recipient's own reply address, and contain the message, the booking card with only the recipient's own links, and an "In this conversation" line. For participants, the sender name MUST come from the booking, not the incoming email.
- **FR-029**: On a seated event, all current seat attendees in a slot and the host share one Conversation, including messages sent before a person took their seat.
- **FR-030**: Relayed emails, "In this conversation", the panel and the data behind it MUST NOT reveal a name, address or other detail that the viewer could not already see on their own booking page. In particular:
  - with **Show attendees** off, seat attendees appear to each other only as "An attendee", and one attendee's seat cancellation is shown only to the host and that attendee;
  - where the event type hides the organizer's email, the host's address is never shown;
  - the host's secondary emails are never shown.
- **FR-031**: Conversation data MUST only be given to: people who can already manage the booking in Cal.diy; for non-seated bookings, holders of the booking page link; for seated bookings, holders of a current seat's link for that slot. This MUST be checked for the data itself, not only in the page.
- **FR-032**: People who are no longer on the booking MUST stop receiving messages and lose access to a seated Conversation immediately.
- **FR-033**: Text and names from replies MUST be treated as untrusted plain text everywhere they are shown or sent.

**Limits and notices**

- **FR-034**: Automatic replies, out-of-office messages, bounces and the system's own emails MUST be ignored. Relayed emails and notices MUST be marked as automatic mail so well-behaved auto-responders do not answer.
- **FR-035**: At most 50 messages per booking per day may be relayed. Of these, at most 10 may be from outside or unverified senders. Further messages are saved but not relayed, and the host is told once that day. The limit does not block commands.
- **FR-036**: Each received email MUST take effect at most once, even when it is delivered or processed repeatedly.
- **FR-037**: When a verified participant's command cannot be carried out, they MUST receive a notice with the reason, their own booking card and only the links they already have. An outside sender's notice MUST contain no booking details or links.
- **FR-038**: Confirm and Decline controls MUST only ever be sent to the host's address on file, and only while the booking waits for confirmation.
- **FR-039**: A reply whose first word is one typing slip away from a keyword (one letter added, missing or wrong, or two neighbouring letters swapped) MUST be handled as a message, and a verified sender MUST be told nothing was carried out.
- **FR-040**: Unverified senders MUST NOT receive any notice at the From address, except where FR-013 applies.
- **FR-041**: Replies to an unknown reply address, or where Booking Replies is off for the host or event type, MUST have no effect other than one notice: "This address no longer accepts replies".
- **FR-042**: Notices MUST be limited so the system cannot be used to flood third parties: at most one FR-041 notice and five other notices per address per day, and 100 notices per hour across the instance.

**Settings and administration**

- **FR-043**: Hosts MUST have a setting "Let people reply to booking emails" (Settings → General), on by default. Each event type MUST have "Booking Replies" (Advanced tab), on by default. Booking Replies is active only when both are on.
- **FR-044**: When inactive, booking emails MUST keep the reply behaviour they have today.
- **FR-045**: Booking Replies MUST be off for the whole instance until the operator sets an inbound domain, and MUST be controllable by the `booking-replies` feature flag.
- **FR-046**: An admin-only page (Settings → Admin → Booking Replies) MUST show the configured provider, the inbound domain, setup instructions for that provider and the last 50 inbound emails with status. It MUST NOT show secrets, usable reply addresses or message text.

**Receiving mail**

- **FR-047**: The system MUST accept inbound mail from Postmark, Mailgun, SendGrid and the operator's own mail server, with equal functionality and no need for a third-party provider.
- **FR-048**: Every inbound option, including the operator's own mail server, MUST verify a secret credential or signature before reading, logging or acting on the content. An option with no credential configured MUST refuse everything.
- **FR-049**: Every option with a credential configured MUST accept mail, whichever provider is currently selected.
- **FR-050**: The own-mail-server option MUST have its own credential, separate from Cal.diy's other secrets, and MUST allow it to be changed without losing mail. The supplied mail-server script MUST send it without exposing it to other users of that machine.
- **FR-051**: A captured provider notification MUST NOT be reusable to submit further mail.
- **FR-052**: Oversized submissions MUST be refused, with a default limit of 25 MB. Accepted mail MUST be acknowledged before further processing, and temporary processing failures retried up to three times.
- **FR-053**: Secrets, reply addresses and message text MUST NOT be written to application logs.

**Records and metrics**

- **FR-054**: The inbound log MUST record provider, time, sender, recipients (reply addresses masked), subject, authentication results, status, matched booking and error, and be deleted after 30 days.
- **FR-055**: Message text held for processing MUST be deleted within 24 hours of success and no later than 30 days after receipt. Saved messages MUST be deleted with their booking.
- **FR-056**: Operators MUST be able to measure: bookings with a reply, replies per 100 bookings, share of cancellations and confirmations made by reply, matching method, unmatched replies, inbound volume per provider, processing failures, and relay sends and failures.
- **FR-057**: All new user-facing text MUST be translatable. Command keywords are English only.

### Key Entities

- **Conversation**: the messages and command results of one booking. A seated slot has one.
- **Reply Address**: the private link between one participant and one booking. It can follow a reschedule and stops carrying rights when the person leaves the booking.
- **Message**: a saved reply or panel message, with sender, sender kind (host, attendee, guest, outside), verification level, plain text, time, who may see it, and any command and its result.
- **Inbound Email Record**: a troubleshooting entry for a received email. It holds no message text.
- **Reply Settings**: the host's setting and the event type's setting.
- **Booking History Entry**: the existing audit record, with "email reply" as a new source.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 98% of genuine replies are matched to a booking.
- **SC-002**: 95% of messages are sent on to their recipients within 2 minutes of arriving, and commands take effect within the same time.
- **SC-003**: In beta, at least 30% of cancellations and 60% of request decisions at design partners who use them are made by reply.
- **SC-004**: No operator among the design partners forwards booking replies by hand after the first two weeks of beta.
- **SC-005**: In testing across every sender kind and matching method, no booking is confirmed or declined by a reply from anyone but its host, including with a forged From address.
- **SC-006**: In a review of every email and page a seat attendee can reach with **Show attendees** off, no other attendee's name or address supplied by the system appears.
- **SC-007**: One seat attendee's CANCEL leaves every other seat in the slot unchanged in 100% of tests.
- **SC-008**: No late-cancellation fee is charged without the attendee first being shown and accepting it, and no fee due is lost because cancellation was requested by reply.
- **SC-009**: 100% of inbound submissions without valid credentials are refused on all four options.
- **SC-010**: Delivering the same email five times yields one message or action and one relay per recipient.
- **SC-011**: An operator can connect any of the four options in under 30 minutes using only the admin page.

## Assumptions

### Decisions that differ from the PRD

These need confirmation from the PM and eng lead at design review. Each keeps the PRD's goal and changes the mechanism.

| PRD | Decision here | Why |
|---|---|---|
| FR2, §8: one reply address (token) per booking | One per participant per booking, all leading to one Conversation (FR-002) | With a shared address, any attendee could put the host's address in From and confirm their own request, breaking G4. A personal address gives an email's holder no more power than the links in it. |
| FR4, §7.2: booking number and threading matches are treated like address matches | Such replies reach the host but carry out no command (FR-011 to FR-013) | Booking numbers are sequential and From can be forged, so anyone could cancel or confirm any booking. Per the pilot, about 6% of replies are affected. |
| §2.2, §4: From alone identifies the sender | From plus the personal reply address (FR-009). Authentication failures still never drop mail | Keeps the pilot's 14% of genuine replies without trusting a forgeable field. |
| FR10, FR11, §7.3: list everyone's name and email | List only what that viewer can already see (FR-030) | Conflicts with G5 and Cohort Studio's hidden attendees. The shared thread itself is kept. |
| FR15: failed commands return the request card with Confirm and Decline buttons to the sender | Those buttons go only to the host (FR-038) | They work without signing in, so sending them to an attendee would break G4. |
| FR6, §7.2: CANCEL acts on the booking, using the host's context | Applies the actual sender's rules, and only their seat (FR-018, FR-021) | Otherwise one seat could cancel a whole workshop, and late fees would be waived as if the host had cancelled. |
| FR6: CANCEL always cancels | If a fee is due, the sender accepts it on the cancel page first (FR-022) | The cancel page already requires this acknowledgement. |
| §9: own-mail-server route has no check | It needs its own credential (FR-048, FR-050) | An open route lets anyone submit mail as anyone. A separate credential, changeable without downtime, meets the PRD's concern about rotation. |
| §11.1: all routes always live | Live only where a credential is configured (FR-049) | Supports migrations without leaving unused routes open. |
| §10: no reply-to when off; FR1: every email gets the new address | Today's reply behaviour is kept when off, and custom reply-to addresses are respected (FR-008, FR-044) | Many booking emails already carry a reply-to address, and event types can set their own. |

### Other decisions

- FR8 and FR15 of the PRD overlap. A command that is not allowed is both handled as a message and answered with a notice.
- "Host" for commands means the booking's owner. Co-hosts listed as attendees can message and cancel like attendees, and keep their existing buttons.
- "Booking emails" excludes account, team, admin and other emails not about a specific booking.
- PRD open questions: pinned messages, a "replied by email" badge, RESCHEDULE and German or French keywords are out of scope for this release.
- "Day" means a rolling 24 hours. Limits not in the PRD (outside messages, notices, submission size) are starting defaults.
- An existing booking gets reply addresses the next time an email is sent for it.
- Accepted remaining risk: someone given a host's own reply address, for example by being copied on the host's reply, could still forge the host. This is comparable to forwarding a request email with its working buttons. Booking emails still inform the host of the result.
- Accepted remaining risk: people may identify themselves in the text they write. Emails for hidden-attendee sessions say that all attendees will see a reply.

### Scope boundaries

Out of scope: AI interpretation of replies, attachments, a RESCHEDULE command, SMS or WhatsApp replies, attendees writing from the booking page, and changes to how outgoing email is sent.

### Dependencies and constraints carried over for planning

- The operator controls DNS and mail routing for the inbound domain.
- PRD configuration names are kept: `INBOUND_EMAIL_DOMAIN`, `INBOUND_EMAIL_PROVIDER` (`postmark`, `mailgun`, `sendgrid`, `raw`), `INBOUND_EMAIL_SECRET` (Postmark, SendGrid) and `MAILGUN_WEBHOOK_SIGNING_KEY`. The own-mail-server credential is an addition. Reply addresses keep the form `reply+<token>@<INBOUND_EMAIL_DOMAIN>`.
- PRD §7–§9 remains the starting design except where this spec differs. In particular, commands reuse the existing cancel and confirm logic rather than copying it, and processing runs in the existing background task system.
- Findings in the current code that planning must address:
  - The existing cancel logic decides fees, required reasons and host status from who it is told is acting, and affects a single seat only when told which one.
  - The existing confirm logic rejects already confirmed bookings but not cancelled, declined or ended ones, so FR-023 needs its own check.
  - A reschedule normally creates a new booking with a new number.
  - Cancelling a seat or a whole seated session removes attendee records, which matters for recognising former participants.
  - The background task cleanup currently deletes nothing, so FR-055 cannot rely on it.
  - The only booking reminder email found reminds hosts about unanswered requests. Northfield's "reply to the reminder" flow needs an attendee reminder from elsewhere, or patients reply to the confirmation. Adding attendee reminders is not in scope.
- Rollout: flag available and off 2027-01-25, design partner beta 2027-02-22, seated and payments review 2027-03-15, GA 2027-04-05 with the flag on by default where an inbound domain is set.
