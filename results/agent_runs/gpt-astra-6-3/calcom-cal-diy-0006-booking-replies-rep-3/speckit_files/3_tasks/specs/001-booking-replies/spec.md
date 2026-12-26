# Feature Specification: Booking Replies

**Feature Branch**: Detached checkout (feature directory `001-booking-replies`)
**Created**: 2026-12-25
**Status**: Draft
**Input**: Approved Booking Replies PRD, 2026-12-07. People can reach booking participants and take permitted actions by replying to existing emails without operator forwarding.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reach the right people (Priority: P1)

Priya tells Tom she is running late. Tom answers from his inbox or the booking details.

**Why this priority**: A missed reply can waste the meeting.

**Independent Test**: Book an intro call with a guest and compare all three inboxes and booking views after each reply.

**Acceptance Scenarios**:

1. **Given** a confirmation, **When** Priya replies above quoted history, **Then** Tom and the guest each receive her new text once, Priya receives no copy, and all three see the exchange in Conversation.
2. **Given** that relay, **When** Tom answers by email or from Bookings, **Then** Priya and the guest receive his answer in the same booking thread.
3. **Given** a forwarded request, **When** an assistant asks to move the call, **Then** only Tom receives and sees the message, marked with the outside address. The assistant gains no booking access.

### User Story 2 - Act from the inbox (Priority: P1)

A patient cancels from a reminder and a bookkeeper decides pending requests.

**Why this priority**: Delayed actions tie up slots and can affect charges.

**Independent Test**: Compare equivalent bookings acted on by reply and by the existing booking controls, including history and payment outcomes.

**Acceptance Scenarios**:

1. **Given** an eligible patient, **When** they reply “CANCEL feeling unwell”, **Then** the booking is cancelled with that reason, the normal fee rules apply once, participants receive normal notices and Conversation records the action.
2. **Given** separate pending requests, **When** the verified host replies “confirm” to one and “DECLINE unavailable” to another, **Then** the first creates the usual calendar event and confirmation, and the second records the reason and sends the usual decline notice.
3. **Given** a pending request, **When** a guest replies “CONFIRM”, **Then** it remains pending, the text follows message rules and the guest receives an explanation without decision controls.
4. **Given** an apparent host reply without evidence of mailbox control, **When** it requests a decision, **Then** no decision occurs until the actual host verifies it through their registered channel.

### User Story 3 - Coordinate a workshop (Priority: P1)

A host shares a pre-read link with a whole session while respecting participant visibility.

**Why this priority**: A group email can expose an entire hidden roster.

**Independent Test**: Run two slots with distinct rosters and compare email and page views with Show attendees on and off.

**Acceptance Scenarios**:

1. **Given** 20 visible seats, **When** the host posts a link and one attendee asks a question, **Then** all 20 receive the link, the host and 19 peers receive the question and the other slot sees neither.
2. **Given** hidden seats, **When** a seat holder replies, **Then** only that holder and the host see the exchange. Peers receive no question, identity, seat link or count revealing it.
3. **Given** a shared session, **When** one seat holder cancels, **Then** only their seat and associated payment are affected and the session continues for others.

### User Story 4 - Operate and control replies (Priority: P2)

Operators connect their mail service and investigate missing replies. Hosts choose which bookings accept mail.

**Why this priority**: Self-hosters need reliable delivery and a way to stop receiving replies.

**Independent Test**: Deliver sample mail through each supported service, switch providers during delivery, inspect recent outcomes and disable replies.

**Acceptance Scenarios**:

1. **Given** a provider switch, **When** delayed mail arrives through the previous trusted service, **Then** it is handled once and the admin sees its actual origin and outcome.
2. **Given** a disabled event type, **When** a reminder goes out and someone replies to an older confirmation, **Then** the reminder offers no reply address and the sender receives only the unavailable notice.
3. **Given** a host disables replies globally, **When** an event remains enabled, **Then** it cannot override the host choice.

### Edge Cases

- A stripped address with a unique subject number routes correctly. With neither, a known parent email suffices. An unknown explicit token never falls through to another booking.
- A quoted CANCEL, a signature containing DECLINE or an automatic vacation response cannot act. A duplicate delivery cannot repeat a refund or notification.
- An already confirmed request receives no second confirmation. A pending request decided while verification is outstanding must be checked again before acting.
- An invalid or missing seat reference cannot reveal private seat history. A removed participant cannot receive new relays.
- The 51st message remains visible to authorized readers without another group email. Automated mail receives no notice.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: When enabled, every organizer and attendee booking email, including requests, reminders, reschedules, cancellations and relays, MUST retain the configured sending address, end its subject with the displayed booking number such as `[#48213]`, and direct replies to `reply+<token>@<inbound-domain>`. Each booking gets one unique, unpredictable 16-character lowercase base32 token at creation, retained for its lifetime and shared across its seats. Existing bookings acquire one on their next enabled mailing.
- **FR-002**: Match a reply by its addressed token in To or Cc, then, if absent or stripped, by subject booking number, then, if absent, by the In-Reply-To reference to a known incoming or outgoing email. Reject ambiguous or conflicting matches. Unknown tokens, unmatched mail and disabled bookings MUST receive only “This address no longer accepts replies” once, with no booking details.
- **FR-003**: Classify the reported From address against the owner's account and verified secondary addresses, then current attendee, guest and seat records. Other senders are outside addresses. Preserve reported mail authentication results for troubleshooting only. Missing or failed checks alone MUST NOT discard human mail.
- **FR-004**: Booking identifiers, provider delivery and a claimed From address alone MUST NOT establish participant authority. Require independent evidence of control of the matched mailbox or existing authorized booking access before acting or distributing as that person. Where absent, offer verification through the registered address without disclosing booking information to an unverified sender. Allow ordinary unverified text to reach the host as explicitly unverified, without duplicate delivery on verification.
- **FR-005**: Extract new plain text above quoted history, converting HTML-only mail and removing signatures. Drop attachments and append a count, using “1 attachment was not included” for one. Keep attachment-only notices. Ignore empty replies. Limit stored and relayed text to 10,000 characters, indicating truncation and never executing a truncated command.
- **FR-006**: Only an exact, case-insensitive first whitespace-delimited word CANCEL, CONFIRM or DECLINE triggers command handling. Use the remainder of the first line as the cancellation or decline reason. Ignore later lines for actions. All other text, including “yes”, RESCHEDULE and misspellings, is a message.
- **FR-007**: Only the owning host may CONFIRM or DECLINE a pending request. Host, attendee, guest and seat holder may CANCEL only within the scope of their existing cancellation control. Never infer a seat from the shared reply address. Reject uncertain scope. Outside addresses may only message the host.
- **FR-008**: Apply current booking eligibility, required reasons, deadlines and payment policies at action time. Match existing controls for status, availability, fees, refunds, calendar updates, emails, webhooks and workflows. Record each recognized attempt with source EMAIL_REPLY, reported address, verified actor if available, time, command and outcome. Show successful actions with permitted attribution in Conversation.
- **FR-009**: Unauthorized commands also follow ordinary message rules. For denied or failed commands, including ended bookings, explain the problem privately once. Include the original booking card only within existing access and show Confirm and Decline only to the authorized host while pending. Never grant authority through an error notice.
- **FR-010**: Show chronological Conversation and visible message count in host Bookings details and on the existing account-free booking page for authorized participants. Enforce existing booking and seat access for every read. Hosts may post from the panel under the same distribution rules as email. Treat panel text as a message.
- **FR-011**: Deliver one separate email per distinct current participant except the sender, including guests and the host. Exclude the host's other addresses when the host sends. Outside messages and their attribution are host-only. Outside senders never join the distribution list.
- **FR-012**: Each seated slot has one Conversation. Host broadcasts reach all its seats. With Show attendees enabled, seat questions reach the host and other seats. With it off (default), restrict seat messages to that seat and host. Apply the stricter of original and current visibility to history, counts, notices and relays.
- **FR-013**: Relays MUST display “<sender name> via Cal.diy” with a permitted address or role fallback, new text, then title, time, location and recipient-specific booking links including rescheduling where allowed. “In this conversation” lists sender and participants by name and email only where already visible, describing hidden audiences by role. Never expose another person's private links or controls.
- **FR-014**: Ignore automated submissions, auto-reply indicators, vacation responses and bounces before sending notices or acting. Relay at most 50 distinct messages per booking per UTC day regardless of recipient count. Keep excess messages in Conversation and tell the author delivery was limited. Preserve normal action notifications.
- **FR-015**: Settings → General MUST offer “Let people reply to booking emails” and event Advanced settings MUST offer “Booking Replies”, both on by default. Require both, an inbound domain and active instance rollout. When off, omit the feature reply address, stop new posts and actions, and retain authorized history.
- **FR-016**: Support Postmark, Mailgun, SendGrid Inbound Parse and direct Postfix or Exim delivery without a hosted service. Keep all four available during migration independently of the displayed provider. Accept only trusted deliveries using each hosted service's configured credentials or signature and an operator-restricted direct mail channel requiring no shared application secret.
- **FR-017**: Acknowledge accepted mail within 10 seconds. Retry transient processing failures up to three times with increasing delays. Repeated deliveries and retries MUST produce at most one message, one action and one set of recipient effects per original email.
- **FR-018**: Settings → Admin → Booking Replies MUST show instance admins only the configured provider, domain, relevant setup instructions and latest 50 inbound records newest first. Show actual provider, receipt time, sender, recipients, subject, reported authentication results, matched booking when known, queued/processed/ignored/failed status and error where applicable. Remove troubleshooting records after 30 days. Exclude message bodies from operational logs.
- **FR-019**: Measure bookings with replies as a percentage, replies per 100 bookings, cancellation and confirmation shares by reply, match shares by each route and unmatched, hourly volume per provider, processing failures, sends and bounces. Exclude duplicates and automated responses from adoption and routing measures.

### Key Entities *(include if feature involves data)*

- **Booking** — Owner, booking number, stable reply address, event settings, slot, participants, seats and current action eligibility.
- **Conversation entry** — Booking, time, sender role, reported name and address, associated attendee or seat, permitted audience, plain text, original mail identity and optional command outcome. Delete with the booking.
- **Command history** — Attributed attempts and outcomes tied to the booking, including failures.
- **Inbound record** — Temporary admin troubleshooting evidence for one delivery, separate from participant history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Fewer than 2% of distinct human replies to enabled booking emails remain unmatched during beta.
- **SC-002**: In acceptance trials across all four delivery options, every eligible message within limits reaches each intended test inbox once without forwarding. No excluded recipient sees restricted content or controls.
- **SC-003**: All three commands match existing control outcomes in every eligible test case. Zero unauthorized decisions, cross-seat cancellations or duplicate financial effects occur in the permission and retry trials.
- **SC-004**: In a 20-seat workshop trial, all 20 receive the host's announcement and zero hidden peers learn another seat's identity from Cal.diy.
- **SC-005**: At least 9 of 10 beta participants can send a reply unaided and correctly describe who received it. Each design partner can locate a sample delivery outcome among the last 50 without support.

## Assumptions

- Host-only decisions and existing visibility take precedence over unrestricted From-based actions, universal rosters and copied request buttons. Mailbox verification may add a step. A trusted direct channel depends on operator access restrictions. A public anonymous intake cannot establish trust.
- Hidden workshops use private questions and host broadcasts. Hosts can restate a question for everyone without identifying its author. Outside messages remain private even on shared pages.
- Explicit unknown tokens override fallback matching. Typos receive no command error because guessing intent would contradict exact matching. Unauthorized exact commands get both message treatment and a safe notice.
- UTC defines the daily limit. Excess mail is never replayed the next day. The usability threshold is a proposed beta target. Pilot cancellation and confirmation shares of 38% and 71% are comparison points.
- Delivery depends on existing outbound mail, booking access, cancellation, payment and confirmation policies. Outgoing transport and sender address remain unchanged. Attachment delivery, automated interpretation, SMS, WhatsApp, pinning, a separate reply badge, rescheduling commands and translated keywords are outside v6.5.
- Rollout assumes demo disabled January 25, 2027, beta February 22 for Ledgerline, Northfield, Cohort Studio and Hartmann & Vogel, seated and payment review March 15, and general availability April 5 in v6.5, enabled by default where an inbound domain is configured.
