# Feature Specification: Booking Replies

**Feature Branch**: Detached checkout, feature directory `001-booking-replies`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Booking Replies PRD dated 2026-12-07. People can reply to booking emails to exchange messages or take common booking actions without operator forwarding.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reach the people on a booking (Priority: P1)

Priya replies to a reminder that she will be late. Tom reads it in Bookings and replies by email. Priya sees the answer in her inbox and on her booking page.

**Why this priority**: Time-sensitive replies currently go unread.

**Independent Test**: Exchange two replies on a booking with a guest and compare each inbox with the corresponding Conversation.

**Acceptance Scenarios**:

1. **Given** an enabled booking, **When** Priya replies above quoted history, **Then** Tom and the guest each receive just her new text and their own booking card, and Priya receives no copy.
2. **Given** Tom's relay, **When** he replies, **Then** both other participants receive his answer and see the exchange in order without signing in.
3. **Given** a forwarded email, **When** an assistant writes from an outside address, **Then** only Tom receives and sees the message, labeled with the outside address.

### User Story 2 - Act on a booking by reply (Priority: P1)

A patient cancels from a reminder. A bookkeeper decides pending requests from their inbox.

**Why this priority**: Delayed decisions leave requests pending and prevent slots from being reused.

**Independent Test**: Compare equivalent bookings acted on by reply and by the existing buttons, including a paid seat.

**Acceptance Scenarios**:

1. **Given** an eligible patient, **When** they reply “CANCEL feeling unwell”, **Then** the applicable reservation is cancelled with that reason, normal notifications and payment rules apply, and Conversation records the action.
2. **Given** separate pending requests, **When** the authorized owner replies “confirm” or “DECLINE unavailable”, **Then** the first produces the usual calendar event and confirmation and the second records the reason and sends the usual decline notice.
3. **Given** a pending request, **When** a guest replies “CONFIRM”, **Then** the request remains pending, the text follows message rules and the guest gets an explanation without decision controls.
4. **Given** a message claiming the owner's address without proof of authority, **When** it requests a decision, **Then** the request stays pending until the owner approves through an existing authorized action.

### User Story 3 - Discuss a workshop (Priority: P2)

The host posts a reading link from Conversation and answers a seat holder's question once for the whole session.

**Why this priority**: Group communication saves manual forwarding while preserving attendee privacy.

**Independent Test**: Compare two slots with different attendee visibility settings and inspect both page and email views.

**Acceptance Scenarios**:

1. **Given** 20 occupied seats, **When** the host posts, **Then** all 20 receive separate emails and no other slot receives the post.
2. **Given** hidden attendees, **When** one asks a question, **Then** the other 19 see the question without sender identifiers or other seats' links and the host sees the author.
3. **Given** visible attendees, **When** a participant reads a relay, **Then** the roster shows only names and addresses already visible to that participant.

### User Story 4 - Operate and control replies (Priority: P2)

An operator connects inbound mail and diagnoses delivery while hosts control participation.

**Why this priority**: Self-hosters need a choice of mail service and a reliable way to stop replies.

**Independent Test**: Deliver a sample through each supported source, switch providers with mail in flight and disable one event type.

**Acceptance Scenarios**:

1. **Given** a provider switch, **When** queued mail arrives through the previous configured source, **Then** it is processed once and the administrator sees the actual source and outcome.
2. **Given** a disabled event type, **When** a new email is sent and someone replies to an older one, **Then** the new email lacks a reply address and the old reply receives only the inactive-address notice.
3. **Given** more than 50 deliveries, **When** an administrator opens Booking Replies, **Then** the newest 50 appear and ordinary users cannot access the log.

### Edge Cases

- A stripped address with a booking number routes by number. With neither, a known reply reference suffices. Multiple conflicting destinations or an explicit unknown token yield only the inactive-address notice.
- Quoted commands, signatures and subject keywords never trigger actions. An attachment-only reply shows the omission count. Empty replies without attachments are ignored.
- Concurrent decisions, repeated deliveries and retries must never duplicate a message, charge, refund, notification or state transition. A later distinct command sees the current state.
- A missing or invalid seat reference confers no additional access. A cancelled seat cannot cancel another seat or receive future group mail.
- The 51st message stays visible to its permitted audience with a delivery-limit indication. Automatic replies generate no notice even for inactive addresses.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Require an inbound domain, enabled operational flag, host consent and event-type enablement. Default both user controls on. Provide “Let people reply to booking emails” in Settings → General and “Booking Replies” in event-type Advanced. Host off overrides all events. Disable new posts and relays when off.
- **FR-002**: For every enabled organizer, attendee and guest booking email, including requests, confirmations, reminders, reschedules, cancellations and relays, preserve the outgoing sender address and delivery service. Set Reply-To to `reply+<token>@<inbound domain>` and end the subject with the booking number, such as `[#48213]`. Assign one unique, unpredictable 16-character lowercase base32 token per booking at creation or next send for existing bookings. Reuse it across emails and seats.
- **FR-003**: Match a booking by reply address in To or Cc, then subject number when the token is absent, then In-Reply-To referencing an earlier incoming or outgoing message when both are absent. Reject ambiguous matches. For unmatched, unknown-token or disabled destinations send exactly one “This address no longer accepts replies” notice with no booking details.
- **FR-004**: Classify the From address against the owning host's account and verified secondary addresses, then recorded attendees, guests and seats, otherwise outside. Preserve reported mail authentication results solely for troubleshooting. Accept ordinary messages regardless of these results. Treat address matches and routing clues alone as insufficient authority for protected actions or disclosures.
- **FR-005**: Convert HTML-only content to plain text, remove quoted history and signatures, and keep at most 10,000 characters of new text with a truncation indication. Drop attachments and state the count, e.g. “1 attachment was not included”.
- **FR-006**: Interpret only the first whitespace-delimited word of new email text, ignoring case. CANCEL and DECLINE take the remainder of the first line as reason. CONFIRM needs no reason. All other text, including “yes” and “reschedule”, is a message. Web posts are always messages.
- **FR-007**: Allow only the owner to confirm or decline pending requests. Allow the owner, attendees, guests and seat holders to cancel only what their existing Cancel action permits. Outside senders have no command privileges. Require equivalent authority to the existing action, requesting completion through an authorized control if necessary. Never grant organizer privileges to the sender by default.
- **FR-008**: Apply existing eligibility, timing, reason, seat, fee and refund rules. Match button outcomes for notifications, calendars, external event notifications and workflows. Record each matched command's sender, time, result and email-reply origin in booking history. Show successful actions in Conversation with attribution subject to visibility rules.
- **FR-009**: Treat role-forbidden commands as messages and also explain the failure privately. For invalid state, ended bookings or unmet action requirements, explain without executing or relaying the command. Include the original booking card only to the extent authorized, with Confirm and Decline only for an authorized owner while pending. Outside senders receive generic guidance without booking details.
- **FR-010**: Show chronological Conversation and visible entry count in host booking details and on existing participant booking pages without requiring participant accounts. Enforce existing booking and seat access on every read and send. Restrict outside messages to the host in all views and counts.
- **FR-011**: Save email messages and host panel posts. Send one separate relay per distinct current participant except the sender, excluding the host's own aliases when the host writes. Outside messages go only to the host. Never add an outside sender to subsequent distribution.
- **FR-012**: Display the permitted sender name followed by “via Cal.diy”, message text, then title, time, location and recipient-specific links including rescheduling where available. List permitted names and emails including the sender under “In this conversation”. Describe hidden recipients by role. Never expose private links, identities or addresses through headers, cards, notices, history or rosters.
- **FR-013**: Share one Conversation per seated slot. With Show attendees off by default, label peers anonymously and tell writers that their text reaches the group. With it on, respect existing field visibility. Keep other slots separate.
- **FR-014**: Ignore automated submissions, out-of-office messages, auto-reply indicators and bounces before responding. Limit relays to 50 distinct messages per booking per UTC day across email and web, regardless of audience size. Preserve normal booking action notifications.
- **FR-015**: Support Postmark, Mailgun, SendGrid Inbound Parse and direct Postfix or Exim delivery without a third party. Require configured provider credentials or valid provider signatures for hosted delivery. Provide a URL-only forwarding script for direct mail with access restricted to the operator's mail server. Keep all four sources available during migration independently of the selected setup guide.
- **FR-016**: Acknowledge accepted mail within the provider deadline and under ten seconds. Retry transient processing failures up to three times with increasing delays. Record final failures and prevent repeated effects across sources.
- **FR-017**: In Settings → Admin → Booking Replies show the selected provider, domain, provider-specific setup instructions and newest 50 inbound records. Keep troubleshooting records for 30 days. Exclude bodies from operational logs and conceal secrets in setup guidance.
- **FR-018**: Report bookings with replies as a percentage, replies per 100 bookings, shares of cancellations and confirmations by reply, routing shares by each matching method and unmatched, hourly volume by source, processing failures, relay sends and bounces.

### Key Entities

- **Booking** owns the stable reply address, booking number, owner, participants, seats, visibility rules and Conversation. Removing the booking removes its messages.
- **Conversation entry** belongs to one booking and records time, sender role, name if available, address, associated attendee if applicable, cleaned text, audience, mail reference and any command and outcome.
- **Inbound record** captures source, receipt time, sender, destinations, subject, authentication reports, matched booking if any, queued, processed, ignored or failed status and error if applicable.
- **Booking history entry** preserves the command actor, source and result independently of short-lived troubleshooting records.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Fewer than 2% of genuine beta replies to enabled bookings go unmatched, measured weekly across partners.
- **SC-002**: In a controlled delivery trial across all four sources, 95% of eligible messages appear in Conversation and reach all intended test inboxes within one minute of receipt. Every accepted delivery meets the acknowledgment deadline.
- **SC-003**: All tested paid, unpaid, pending and seated actions match the equivalent button outcomes, with zero duplicate effects or unauthorized decisions.
- **SC-004**: Across the visibility scenarios, zero restricted identities, private messages or other participants' action links appear. All 20 workshop participants receive the host's post exactly once.
- **SC-005**: At least 9 of 10 beta participants can identify who will receive their message and complete a two-way exchange without operator help.

## Assumptions

- The PRD's host-only decisions and existing visibility rules take precedence over unconditional From-based actions, full rosters and unrestricted failure cards. Existing booking permissions and trusted evidence of sender authority are dependencies. When authority is uncertain, use an existing authorized completion step. Direct delivery assumes a private or access-restricted mail connection without a shared application secret.
- Hidden seats share voluntarily submitted text anonymously. Authors can identify themselves in their own words. Outside correspondence stays host-only. Disabling replies retains previously authorized read access.
- Explicit unknown tokens take precedence over fallback matching. A missing plus suffix counts as absent. The daily limit counts messages, resets at midnight UTC and does not defer excess sends.
- To reconcile typo feedback with exact commands, give a private spelling hint for a first word one insertion, deletion, substitution or adjacent swap from a keyword. Preserve it as a message and never infer an action.
- Use Conversation count alone. Defer pinning, a separate email badge, localized keywords and reply-based rescheduling beyond v6.5. Exclude attachment delivery, AI interpretation, SMS, WhatsApp and outgoing mail changes.
- Target demo flag off January 25, 2027, four-partner beta February 22, seated and payment review March 15 and v6.5 general availability April 5 with the flag defaulting on where a domain is configured. Delivery and usability thresholds are proposed beta targets. Pilot cancellation and confirmation shares of 38% and 71% are comparison baselines.
