# Feature Specification: Booking Replies

**Feature Branch**: Unassigned (detached checkout)  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Approved Booking Replies PRD targeting beta on 2027-02-22 and GA in v6.5 on 2027-04-05.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reply to a booking email (Priority: P1)

An attendee can tell the host they are running late by replying to their confirmation. The host can respond from email or the Conversation panel.

**Why this priority**: Participants can coordinate without operator forwarding.  
**Independent Test**: Reply to an enabled booking confirmation and answer from the host panel.

1. **Given** an attendee confirmation, **when** the attendee replies with a message, **then** permitted recipients receive the message once and can see it on their existing booking views.
2. **Given** a forwarded booking email, **when** an outside address replies, **then** the host alone receives and sees the message, attributed to that address.
3. **Given** a relay, **when** its recipient replies, **then** the reply lands in the same Conversation.

### User Story 2 - Act on a booking by email (Priority: P1)

An eligible recipient can cancel by email, and a host can confirm or decline a pending request.

**Why this priority**: Timely replies free slots and resolve pending requests.  
**Independent Test**: Send each command against a booking in the appropriate state and compare with the corresponding booking action.

1. **Given** a cancellable booking with a required reason, **when** an eligible attendee replies “CANCEL feeling unwell”, **then** the existing cancellation rules and effects apply and the Conversation records the action for authorized viewers.
2. **Given** a pending request, **when** the host replies “CONFIRM” or “DECLINE unavailable”, **then** the respective action takes effect once with its normal notifications and booking history.
3. **Given** a pending request and a sender without host authority, **when** they reply “CONFIRM”, **then** the request stays pending, the email follows ordinary message visibility, and any notice contains only information the sender is entitled to see.

### User Story 3 - Coordinate a seated session (Priority: P1)

A workshop host can send a pre-read to all seats and answer questions within the session's visibility rules.

**Why this priority**: The host can coordinate a workshop without collecting addresses.  
**Independent Test**: Compare two otherwise identical sessions with Show attendees enabled and disabled.

1. **Given** that participants may see one another, **when** one seat attendee asks a question, **then** the host and other permitted participants can see it and receive individual copies.
2. **Given** hidden seats, **when** the host sends a pre-read to the session, **then** each seat receives an individual copy that exposes no other seat's identity. A question from a seat stays within that seat's permitted audience and the host.

### User Story 4 - Enable and troubleshoot inbound mail (Priority: P2)

An operator can connect a supported inbound service or their own mail server and inspect recent delivery outcomes. A host can disable replies globally or for one event type.

**Why this priority**: Operators can choose their mail setup and hosts control participation.  
**Independent Test**: Deliver test messages using each supported setup, check the admin log, and disable one event type.

1. **Given** an enabled instance receiving mail from two configured sources during migration, **when** each source submits a valid reply, **then** both are accepted and the admin view shows their actual sources and outcomes.
2. **Given** an event type with replies disabled, **when** new email is sent or an old email is answered, **then** the new email has no booking reply address and the old reply receives the generic closed-address notice.

### Edge Cases

- A stripped reply address can be recovered from an unambiguous subject number or reply reference. Conflicting fallback identifiers do not route a message. Unrecognized explicit tokens receive the generic notice.
- Quoted commands, signatures, punctuation attached to a keyword, misspellings and “reschedule” do not trigger actions. An attachment-only reply is represented by its attachment omission notice.
- Automatic responses and bounces produce neither Conversation entries nor notices. A duplicate inbound delivery does not repeat an action, notice or relay.
- An ended booking or a request already resolved yields a failure notice for an otherwise authorized command. Existing cancellation deadlines, payment policies and seat scope still apply.
- The first 50 eligible Conversation messages in a UTC day may be relayed per booking. Further messages remain visible to permitted viewers without email fan-out.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**. When enabled, all organizer and participant booking emails, including reminders, reschedules and cancellations, MUST use one stable booking-specific reply address on the configured inbound domain. Subjects MUST end with the booking number in the format `[#48213]`. The configured outbound address and transport remain in use. Existing bookings receive an address on their next eligible email.
- **FR-002**. Routing MUST prefer a valid booking-specific reply address, then an unambiguous subject booking number, then a reply reference to a known original or relayed booking email when the subject has no number. A fallback match locates a booking without granting booking access or command authority.
- **FR-003**. The Conversation MUST store the new plain-text reply, including text extracted from HTML-only mail, after stripping quotes and signatures. Limit the body to 10,000 characters and show how many attachments were omitted.
- **FR-004**. Recognize CANCEL, CONFIRM and DECLINE as exact, case-insensitive first words. CANCEL and DECLINE take the remainder of the first line as the reason. All other text becomes a message. RESCHEDULE remains a message and the relay retains the existing reschedule link where permitted.
- **FR-005**. Recognize the host by their account email or verified secondary address and participants by the email on their booking record. The displayed From address can attribute a message. State-changing commands MUST also have verifiable authority for the acting address and booking action. Without that authority, handle the reply as a message. Mail authentication diagnostics alone do not decide ordinary message delivery.
- **FR-006**. The host may cancel, confirm or decline as allowed by existing booking rules. Attendees, guests and seat attendees may cancel only within the scope of their existing cancellation rights. Outside addresses may send a host-only message. Confirmation and decline require a pending request and host authority.
- **FR-007**. Successful commands MUST have the same effects as the equivalent existing booking actions, including notifications, calendar changes, webhooks, refunds and workflow triggers as applicable. Record every recognized command attempt and outcome in booking audit history with email reply as the source and the claimed sender address, distinguishing rejected attempts from completed actions.
- **FR-008**. Show the Conversation to authorized hosts in booking details and to attendees and guests through their existing booking page access, including seat access where applicable. Each seated slot has one Conversation with visibility enforced for each viewer. Host messages from the panel use the same visibility and relay rules as email replies.
- **FR-009**. Relay eligible messages individually to each permitted booking participant other than the sender. Outside messages are visible and relayed only to the host. Sender attribution, booking details and links, and the “In this conversation” roster MUST be limited to what the recipient may see on the booking page. Each relay shows the permitted sender display name via Cal.diy and uses the same booking reply address. Hidden seats MUST remain private in email and on the booking page.
- **FR-010**. When an exact command is unauthorized, apply ordinary message delivery rules and send a generic notice to a verified return address where safe. When an authorized command fails, explain the failure and include the permitted booking card. Include Confirm and Decline controls only for an authorized host while the booking is pending. Unknown tokens and disabled bookings receive at most one generic “This address no longer accepts replies” notice per eligible inbound message, without booking details. Suppress notices when the return address cannot safely receive them.
- **FR-011**. Ignore automated replies, out-of-office messages and bounces. Relay at most 50 distinct Conversation messages per booking per UTC day. Repeated deliveries and processing retries MUST avoid duplicate messages, commands and recipient deliveries.
- **FR-012**. Operators MUST be able to receive replies from Postmark, Mailgun, SendGrid Inbound Parse and their own Postfix or Exim server. Each source MUST have a verified submission path or trusted access boundary. Multiple trusted sources can operate concurrently regardless of the provider selected for setup guidance. A self-hosted operator can set up direct mail delivery without a third-party service.
- **FR-013**. The instance requires an inbound domain and feature enablement. Host and event-type settings default to on, and the host setting takes precedence. Disabling any applicable control stops new reply addresses and closes old ones. Beta is limited to the four design partners from 2027-02-22. GA defaults to enabled on configured instances in v6.5 on 2027-04-05.
- **FR-014**. The admin view MUST show configuration, provider-specific setup guidance and the most recent 50 submissions with actual provider, received time, sender, destination, subject, authentication diagnostics and status. Retain inbound troubleshooting records for 30 days and exclude message bodies from application logs.
- **FR-015**. Measure bookings with replies, replies per 100 bookings, the share of cancellations and confirmations performed by reply, match outcomes by routing method, inbound volume by source and hour, processing failures, relay sends and bounces. Acknowledge valid submissions within the provider deadline, including 10 seconds for Mailgun. Retry transient processing failures up to three times with increasing delays and expose final failures to admins.
- **FR-016**. Scope excludes attachment delivery, inferred intent, additional command keywords, SMS or WhatsApp replies, message pinning and a Bookings-list reply badge. Existing outbound mail settings remain in effect.

### Key Entities

- **Booking reply address** — Stable address tied to a booking or seated slot, with an active state inherited from instance, host and event-type preferences.
- **Conversation entry** — Booking, sender and participant attribution, visibility, cleaned body, time, originating email reference and any command outcome.
- **Inbound delivery record** — Source, envelope details, subject, authentication diagnostics, processing state and optional booking association.
- **Booking audit entry** — Command attempt, claimed actor, email reply source and outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**. Fewer than 2% of legitimate replies intended for enabled bookings are unmatched during beta, including replies with stripped addresses.
- **SC-002**. In a controlled trial, at least 95% of eligible replies appear in the intended Conversation and reach permitted inboxes within two minutes of acceptance under normal delivery conditions.
- **SC-003**. All eligible command scenarios produce the corresponding booking outcome and side effects. Zero unauthorized attempts change booking state or reveal restricted booking details in permission tests.
- **SC-004**. A 20-seat trial delivers to all eligible seats and exposes zero hidden-seat identities to other seats. Replaying a delivery yields zero duplicate actions or recipient copies. The 51st message in a day produces zero relays.
- **SC-005**. At least 90% of beta test participants complete their assigned message or eligible command task on the first attempt without operator intervention. Each of the four inbound setups passes an end-to-end reply test.

## Assumptions

- The PRD's no-new-visibility goal governs thread membership, roster contents, outside replies and failure notices. The shared workshop discussion in Flow D assumes that Show attendees and existing booking-page permissions allow the audience to see one another.
- Provider submission trust and a claimed From address serve different purposes. Direct delivery requires a trusted boundary. Commands require verified authority linked to the sender and intended booking action, including where multiple seats share an address. If email cannot establish that authority, participants can use existing booking controls.
- Subject and reply-reference recovery are routing aids. An explicitly unrecognized token receives the closed-address response. Ambiguous fallback destinations are left unmatched. Email threads depend on the recipient's mail client.
- The exact-keyword rule governs typos and unsupported keywords, which become messages. Unauthorized recognized commands become messages with a safe generic notice when possible. Booking cards and action controls follow existing authorization.
- The relay cap counts messages, not recipient copies. UTC is the reporting boundary. The two-minute and first-attempt targets are proposed beta acceptance thresholds.
- Existing booking-page access, cancellation and payment rules, and outbound delivery are dependencies. Pinning, a reply badge, rescheduling by command and German or French keyword aliases are deferred beyond GA.
