# Feature Specification: Booking Replies

**Feature Branch** — Detached checkout

**Created** — 2026-12-09

**Status** — Draft

**Input** — Approved Booking Replies PRD, updated 2026-12-07

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Exchange messages by replying (Priority: P1)

As an attendee or host, I can reply to a booking email and continue the conversation through my inbox or the booking page.

**Why this priority** — Time-sensitive messages reach the people who can act on them.

**Independent Test** — Reply to a confirmation, check the host's inbox and both booking views, then reply from the relay.

**Acceptance Scenarios**

1. **Given** an enabled booking, **when** an attendee replies to a confirmation or reminder, **then** the new text appears in Conversation and each eligible participant other than the sender receives one relay.
2. **Given** a forwarded email, **when** an assistant replies from an outside address, **then** the host receives the message and sees its sender in Conversation.
3. **Given** a legacy booking receives its first enabled email, **when** later reminders or updates arrive, **then** the emails share the same reply address and booking-number suffix. Replies with the address stripped can still route by a valid booking number or known parent message.

### User Story 2 - Act on a booking by replying (Priority: P1)

As a host, I can confirm or decline a pending request. As an eligible participant, I can cancel using the same booking or seat scope as my existing cancellation controls.

**Why this priority** — Email actions free up slots and resolve pending requests without manual forwarding.

**Independent Test** — Send each command for an eligible booking and compare the outcome with the corresponding booking control.

**Acceptance Scenarios**

1. **Given** an eligible attendee with verified authority, **when** they reply with `CANCEL feeling unwell`, **then** the applicable booking or seat is cancelled with that reason and normal cancellation effects occur.
2. **Given** a pending request and verified host authority, **when** the host replies `CONFIRM` or `DECLINE`, **then** the corresponding normal action runs and Conversation records the outcome.
3. **Given** an attendee attempts `CONFIRM`, or a reply lacks verified authority for the requested action, **when** it is processed, **then** booking state stays intact. Any action feedback respects the sender's existing booking visibility.

### User Story 3 - Share a workshop conversation (Priority: P2)

As a workshop host, I can send a pre-read from Conversation or by email, and attendees can ask questions under the event's existing sharing rules.

**Why this priority** — One shared time-slot conversation supports group coordination and private attendee exchanges.

**Independent Test** — Repeat a host announcement and an attendee reply on two seated events with opposite Show attendees settings.

**Acceptance Scenarios**

1. **Given** attendees are visible, **when** the host posts a pre-read and one seat attendee replies, **then** eligible participants receive both messages in the same time-slot conversation, excluding their own sends.
2. **Given** attendees are hidden, **when** a seat attendee replies, **then** other seats receive no copy and see no trace of that exchange in their booking view or participant list.

### User Story 4 - Operate Booking Replies on an existing mail setup (Priority: P2)

As an instance administrator, I can onboard or migrate inbound providers and diagnose delivery. As a host, I can disable replies across my bookings or for one event type.

**Why this priority** — Self-hosted instances need provider choice and control over rollout.

**Independent Test** — Deliver a test message with each supported setup, switch the displayed provider, then disable replies on one event type and reply to an older email.

**Acceptance Scenarios**

1. **Given** inbound mail is enabled, **when** the administrator switches the configured provider, **then** valid deliveries in flight from the previous provider still process and the admin page shows current setup guidance and recent statuses.
2. **Given** an event type is disabled, **when** a new email goes out and someone replies to an older email, **then** the new email has no booking reply address and the older reply may receive only the safe unavailable notice.

### Edge Cases

- A recognized reply address takes precedence over fallback references. Ambiguous references at the selected routing step are ignored. Routing references identify the booking only.
- Quoted history and signatures do not trigger commands. HTML-only messages are read as plain text. Attachment-only replies show the omission count. Empty replies with no omissions are ignored.
- A typo or `RESCHEDULE` remains a message. A valid keyword in a later word or quoted line remains message text.
- Provider retries and concurrent delivery of the same identifiable email produce one logical result. A repeated command in a new email is evaluated against current booking state.
- An unresolvable or disabled destination may receive at most one generic unavailable notice per inbound message when it is safe to send. Automated mail and unverified return destinations receive no notice.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — When enabled, every organizer and attendee booking email, including reminders, cancellations and reschedules, MUST use the booking's stable reply address at the inbound domain and retain the configured outgoing sender and delivery setup. Existing bookings acquire an address at their next eligible send.
- **FR-002** — Booking email subjects MUST end in the existing booking number in `[#number]` form. Routing MUST prefer a recognized address in To or Cc, then a usable subject booking number, then a known parent email reference from an original or relayed email.
- **FR-003** — The system MUST extract new reply text above quoted history, strip signatures, convert HTML-only mail to text, and store at most 10,000 characters of new text. It MUST drop attachments and show the count omitted.
- **FR-004** — Only the exact first word of the new text, matched case-insensitively, MUST select `CANCEL`, `CONFIRM` or `DECLINE`. CANCEL and DECLINE use the remainder of the first line as their optional reason. Ordinary messages mentioning rescheduling MUST retain the normal reschedule link where the recipient is authorized to use it.
- **FR-005** — The From address MUST determine the claimed sender role by matching the host account or a verified secondary address, then an attendee or guest record, with all other senders classified as outside addresses. Claimed identity alone MUST confer zero command privileges or booking access. Direct action requires verified authority equivalent to the existing booking control. The host alone may confirm or decline pending bookings. Authorized hosts, attendees, guests and seat attendees may cancel within their existing action scope.
- **FR-006** — Successful commands MUST produce the same state and applicable notifications, calendar updates, payment and refund effects, webhooks and workflow triggers as the existing action. Every recognized command attempt MUST record its sender, result and email-reply source in booking audit history when the booking is resolved. Successful actions appear in Conversation under the existing visibility rules.
- **FR-007** — A recognized command that fails because of permissions, missing verification or booking state MUST leave the booking unchanged. Unauthorized or unverified commands MUST follow message rules, with unverified senders routed privately to the host. When safe, send failure feedback. Booking details and action links MUST be restricted to verified recipients already entitled to them. Confirm and Decline links may appear only for the authorized host while pending and MUST enforce existing action permissions.
- **FR-008** — The system MUST save messages in chronological Conversation history and show them in host booking details and on the existing attendee booking page. Attendees and guests may use their existing booking-page access without an account. A seated booking has one time-slot Conversation with seat-specific visibility enforced in both web views and email.
- **FR-009** — Email and web-posted host messages MUST relay individually to eligible participants other than the sender. Outside messages MUST be visible and relayed only to the host. Where seat attendees are hidden, host broadcasts reach eligible seats individually and seat-originated exchanges are private to that seat's eligible participants and the host. Visibility rules apply equally to message bodies, sender identities, participant names and emails, and booking cards and links.
- **FR-010** — Relay emails MUST display the sender name or address followed by “via Cal.diy,” retain the configured outgoing address and use the stable reply address. They MUST include the new text, the recipient's permitted booking card and an “In this conversation” line restricted to identities that recipient may see.
- **FR-011** — The system MUST suppress auto-replies, bounces and out-of-office messages and cap relaying at 50 conversation messages per booking per UTC day across email and web. Eligible messages over the cap remain visible in Conversation with relay suppressed and observable in diagnostics.
- **FR-012** — The system MUST support Postmark, Mailgun, SendGrid Inbound Parse and a direct Postfix or Exim setup. Each inbound source MUST be verified at intake. Direct mail MUST work with a trusted transport and URL-only handoff from the operator's mail server. All four delivery options MUST remain available during provider transitions while the instance is enabled. Reported email authentication results MUST be retained in diagnostics and a failed or missing result alone MUST allow otherwise eligible ordinary messages to reach the host.
- **FR-013** — Intake MUST acknowledge accepted delivery within the provider deadline, including under 10 seconds for Mailgun, and process accepted mail asynchronously. Transient processing failures MUST receive up to three retries with increasing delays. Retries MUST avoid duplicate messages, relays and booking actions.
- **FR-014** — Booking Replies MUST require an inbound domain and the rollout flag. Once enabled at instance level, the host setting in General and event type setting in Advanced default on, with the host setting overriding event type settings when off. Disabled bookings MUST omit the feature reply address and use the safe unavailable behavior for replies to earlier emails.
- **FR-015** — Instance administrators MUST see provider, inbound domain, provider setup guidance and the latest 50 inbound records with status and failure context. Diagnostics MUST retain provider, receipt time, routing and sender metadata, reported authentication results and outcome for 30 days. Standard application logs MUST omit message bodies.
- **FR-016** — Operators MUST be able to measure bookings with replies, replies per 100 bookings, cancellation and confirmation shares by reply, routing method and unmatched rate, hourly volume by provider, processing failures, relay sends and bounces.

### Key Entities *(include if feature involves data)*

- **Booking reply address** — Stable destination tied to one booking, including all seats sharing a time slot.
- **Conversation message** — Booking, sender identity and role, seat scope, text, source email reference, creation time and any command result.
- **Inbound delivery record** — Provider, receipt time, routing metadata, reported authentication, processing status and safe failure details.
- **Booking audit entry** — Attempted action, email-reply source, sender address and result.
- **Reply settings** — Instance enablement and provider configuration, host preference and event type preference.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Fewer than 2% of legitimate replies to enabled bookings are unmatched during beta, measured across all four onboarding setups.
- **SC-002** — At least 95% of eligible replies appear in Conversation and are sent to their permitted recipients within 60 seconds under normal operating conditions.
- **SC-003** — All release acceptance cases for valid cancel, confirm and decline produce the same applicable effects as the corresponding existing action. No unauthorized action or hidden-attendee disclosure occurs in the permission acceptance cases.
- **SC-004** — A 20-seat visible workshop can deliver a host announcement and a seat attendee follow-up to every eligible recipient. In the hidden configuration, cross-seat disclosure is zero. A booking receiving 51 eligible messages in one UTC day relays at most 50.
- **SC-005** — At least 90% of design-partner participants in beta usability checks can send an ordinary reply and determine who can see it on their first attempt, without operator help.

## Assumptions

- The PRD's existing-visibility goal governs the group relay, participant list and booking-card examples. Hidden seats share storage for the time slot and have private participant views. Outside messages stay host-private even in the web view.
- From matching is attribution. Verified action authority and trusted direct intake are required to preserve the host-only and existing booking permissions. Where email alone cannot establish authority, the existing authorized booking flow is the fallback. An unknown sender receives at most generic feedback, with zero booking details.
- FR8 governs forbidden commands and FR6–FR7 govern typos. An unauthorized recognized command is also treated as a message. A misspelled keyword is ordinary text and triggers no command-specific feedback.
- Cancellation follows current booking or seat permission, reason and payment rules. If the applicable seat cannot be resolved, the command cannot run and follows the safe failure path.
- A shared relay allowance counts messages once, regardless of recipient count, and resets at UTC midnight. The 60-second delivery and first-attempt usability targets are acceptance assumptions.
- Launch scope includes exact English command keywords and the Conversation panel. Pinning, a Bookings-list reply badge, localized aliases, automatic rescheduling, AI interpretation, attachment delivery, SMS and WhatsApp are deferred or excluded. Preserve the PRD rollout targets of 2027-02-22 for design-partner beta and 2027-04-05 for v6.5 GA where an inbound domain is configured.
