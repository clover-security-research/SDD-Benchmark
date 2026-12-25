# Feature Specification: Booking Replies

**Feature Branch**: Existing checkout, no feature branch created  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved “Booking Replies — just hit Reply” PRD dated 2026-12-07, targeting beta on 2027-02-22 and v6.5 on 2027-04-05.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reach people by replying (Priority: P1)

Priya replies to her reminder to tell Tom she is running late. Tom answers from his inbox or Bookings list.

**Why this priority**: Time-sensitive messages currently depend on manual forwarding.

**Independent Test**: Exchange messages on a booking with a guest and compare all three inboxes and booking views.

**Acceptance Scenarios**:

1. **Given** an enabled booking, **when** Priya replies, **then** Tom and the guest each receive one separate email and all three see her message in Conversation.
2. **Given** that thread, **when** Tom answers from either channel, **then** Priya and the guest receive his answer and Tom receives no echo.
3. **Given** a forwarded request, **when** an assistant replies from an outside address, **then** only Tom receives and sees the message, labelled with the assistant's address.

### User Story 2 - Act on a booking (Priority: P1)

Patients cancel from reminders and hosts decide pending requests from their inboxes.

**Why this priority**: Missed decisions block slots and can affect payments.

**Independent Test**: Compare reply outcomes with equivalent button actions on separate bookings with identical policies.

**Acceptance Scenarios**:

1. **Given** an eligible appointment, **when** the patient replies “CANCEL feeling unwell”, **then** the reason is “feeling unwell”, normal cancellation notices and financial rules apply once, and Conversation records who cancelled by reply.
2. **Given** separate pending requests, **when** the verified owner replies “confirm” or “DECLINE unavailable”, **then** the former creates the usual calendar event and confirmation email and the latter sends the usual decline with reason.
3. **Given** a pending request, **when** an attendee replies “CONFIRM”, **then** the request remains pending, the text follows message rules and the sender receives guidance without host controls.
4. **Given** a reply claiming the host's address without proof of authority, **when** it requests a decision, **then** no decision occurs until the host verifies it through an authorized channel.

### User Story 3 - Discuss a workshop privately (Priority: P1)

A host shares a pre-read link and answers a seat holder's question once for the session.

**Why this priority**: A shared discussion must respect hidden attendee lists.

**Independent Test**: Compare two time slots with separate participants, repeating with Show attendees off and on.

**Acceptance Scenarios**:

1. **Given** 20 seats with hidden attendees, **when** the host posts and one participant replies, **then** all 20 get the post, the host and 19 peers get the question, and peers see no identifying sender details or other seat links.
2. **Given** visible attendees, **when** a participant replies, **then** permitted names and addresses appear in the audience list and the other slot receives nothing.
3. **Given** a seat holder's cancellation, **when** it succeeds, **then** other seats and their payments remain unchanged.

### User Story 4 - Operate and control replies (Priority: P2)

Operators connect existing mail delivery and hosts choose which bookings accept replies.

**Why this priority**: Self-hosters need deployment choices and a way to diagnose missing replies.

**Independent Test**: Deliver a sample through each supported source, switch providers with mail in flight and disable one event type.

**Acceptance Scenarios**:

1. **Given** a provider switch, **when** old and new sources deliver the same email, **then** the administrator sees both deliveries and participants see one message.
2. **Given** a disabled event type, **when** a new reminder goes out and someone replies to an older one, **then** the reminder lacks a reply address and the old address returns only the unavailable notice.
3. **Given** 51 recent deliveries, **when** an administrator opens Booking Replies, **then** only the newest 50 appear with outcomes and setup guidance. Ordinary hosts cannot access this view.

### Edge Cases

- A stripped address with a valid subject number routes to that booking. Without a number, a known parent email suffices. Conflicting booking references never cause a relay or action.
- Quoted “CANCEL” beneath “Thanks” remains history. An attachment-only reply produces an omission notice. Empty replies without attachments are ignored.
- A repeated confirmation after success receives state guidance. Redelivery of the original confirmation causes no second action or notice.
- An out-of-office reply at the daily limit produces no response. A 51st human message remains visible to its permitted audience in Conversation.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Every enabled organizer and attendee booking email, including requests, confirmations, reminders, reschedules, cancellations and relays, MUST retain the configured sending address, use one stable unique Reply-To of the form `reply+<token>@<inbound domain>` per booking and end its subject with the existing booking number, e.g. `[#48213]`. Existing bookings acquire an address on their next enabled email.
- **FR-002** Match a reply by its configured-domain address in To or Cc, then by subject number if the token is missing or stripped, then by the referenced prior incoming or outgoing email if the number is absent. Reject ambiguous matches. An explicit unknown token, unresolved destination or disabled booking MUST receive only “This address no longer accepts replies” once per human email.
- **FR-003** Identify the claimed sender by From address against the owner's account or verified secondary addresses, then attendee, guest and seat records, otherwise outside. Accept aliases and forwarded messages. Keep mail authentication reports solely for diagnostics. A claimed address, thread reference or booking number alone MUST confer no action or viewing rights.
- **FR-004** Extract up to 10,000 characters of new plain text, converting HTML-only mail and stripping signatures and quoted history. Drop all attachments and append a count, e.g. “1 attachment was not included”.
- **FR-005** Only an exact case-insensitive first word CANCEL, CONFIRM or DECLINE requests an action. CANCEL and DECLINE take the remainder of the first line as optional reason. All other text, including “yes” and “reschedule”, is a message.
- **FR-006** Only the verified booking owner may confirm or decline a pending request. Owners, attendees, guests and seat holders may cancel only within their existing Cancel link's scope and policies. Outside senders may never act. Require independent evidence of authority for changes, requesting confirmation through the recorded authorized address when necessary. Never grant organizer privileges based on routing.
- **FR-007** Apply the same eligibility, deadlines, required reasons, notices, calendar changes, fees, refunds, webhooks and workflows as the equivalent button exactly once. Record every matched command attempt, sender address, time, result and EMAIL_REPLY origin in booking history. Show successful actions in Conversation with attribution subject to visibility rules.
- **FR-008** Unauthorized commands also follow ordinary message distribution. Failed commands, including expired or already completed actions, MUST explain the failure privately. Include only the sender's permitted booking card and currently authorized actions, including Confirm and Decline only for a verified owner while pending. Unverified and outside senders receive generic guidance without booking details or privileged links.
- **FR-009** Save messages chronologically in Conversation in the host's Bookings details and on existing attendee and guest booking pages without requiring a new account. Enforce existing booking and seat access for every view. Outside messages appear only to the host and confer no access.
- **FR-010** Relay each participant message, including host web posts, separately to every current participant except the sender, counting host aliases as one person. Relay outside messages only to the host. Never add outsiders to the audience.
- **FR-011** Relay emails MUST show “<sender name> via Cal.diy” where visible, new text, then a recipient-specific booking card with title, time, location and permitted links including rescheduling. “In this conversation” lists permitted participant names and addresses including the sender. Describe hidden participants by role. Never disclose additional identities through headers, content generated by Cal.diy, notices, history or links.
- **FR-012** Share one Conversation across seats in the same slot only. With Show attendees off by default, substitute “Workshop participant” for peer identities in all views and emails. Explain the group audience before inviting replies.
- **FR-013** Ignore automatic submissions, auto-replies, vacation mail and bounces without responding. Limit relays to 50 distinct messages per booking per UTC day across channels. Save excess messages and inform the author of skipped delivery.
- **FR-014** Default “Let people reply to booking emails” in Settings → General and “Booking Replies” in event type Advanced to on. Require both, an inbound domain and active instance rollout. Recheck at processing time. When disabled omit Reply-To, prevent new posts and preserve permitted history.
- **FR-015** Support Postmark, Mailgun, SendGrid Inbound Parse and direct Postfix or Exim delivery without third-party dependence. Verify hosted deliveries using each configured provider's credentials or signature. Accept direct mail only from the operator's trusted mail transport without requiring a shared application secret. Reject untrusted deliveries before processing. Keep all four sources available during migration regardless of the selected setup guide.
- **FR-016** Acknowledge accepted deliveries within 10 seconds. Retry temporary processing failures up to three times at increasing intervals. Prevent duplicate messages, recipient deliveries and action effects across retries and providers.
- **FR-017** Settings → Admin → Booking Replies MUST show administrators the configured provider, domain, provider-specific setup instructions and latest 50 deliveries with actual source, time, addresses, subject, authentication reports, matched booking where available, queued/processed/ignored/failed status and failure explanation. Delete troubleshooting records after 30 days. Exclude bodies from operational logs.
- **FR-018** Report bookings with replies as a percentage, replies per 100 bookings, reply shares of cancellations and confirmations, match shares by address, number, parent email and unmatched, hourly inbound volumes by source, processing failures, relay sends and bounces.

### Key Entities *(include if feature involves data)*

- **Booking** owns the reply address, number, host, participants, policies and one Conversation. Seat references determine individual access and cancellation scope.
- **Conversation entry** belongs to one booking and records sender role, address, available name and participant association, text, time, original mail identifier and any command and outcome.
- **Command history** preserves the actor, origin and outcome independently of the participant-visible account of the action.
- **Delivery record** describes one inbound attempt and its troubleshooting outcome. Its expiry does not erase Conversation history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Fewer than 2% of genuine beta replies to enabled bookings remain unmatched across all four sources.
- **SC-002** At least 95% of eligible beta messages appear in Conversation and reach test recipient inboxes within two minutes of receipt under normal mail delivery conditions.
- **SC-003** In acceptance trials, every authorized command matches the equivalent button outcome. No unauthorized decision, cross-seat cancellation, duplicate charge or unintended disclosure occurs.
- **SC-004** In a 20-seat trial, all intended recipients receive exactly one copy per eligible message and no participant in another slot receives one.
- **SC-005** At least 9 of 10 beta participants can identify who will receive their reply and complete a message or permitted action without operator help.

## Assumptions

- The PRD's host-only decisions and existing visibility rules take precedence over unrestricted sender recognition, audience lists and recovery buttons. From identifies a claimed author only. Additional verification may require a second step. Direct delivery assumes the operator can isolate trusted mail transport.
- Hidden seats share message text, including information authors voluntarily type. Cal.diy masks peer attribution and strips signatures. Outside correspondence stays private even on the booking page.
- Explicit unknown tokens take precedence over fallback matching. Conflicting references get the unavailable notice. The daily cap counts original messages across channels, independent of audience size. UTC defines the reset.
- Exact keywords take precedence over guessing intent. Misspellings remain messages. Show keyword guidance in the booking card so users can correct mistakes without automatic typo detection.
- Existing booking permissions, payment policies, outgoing mail and calendar services remain dependencies. The operational rollout starts off on the demo instance January 25, enables the four design partners February 22, and defaults on for configured instances April 5, 2027. Timing and usability thresholds are proposed beta acceptance targets.
- Use a visible Conversation count without a separate badge. Defer pinning, translated keywords and reply-driven rescheduling. Attachment delivery, AI interpretation, SMS, WhatsApp and outgoing transport changes are excluded.
