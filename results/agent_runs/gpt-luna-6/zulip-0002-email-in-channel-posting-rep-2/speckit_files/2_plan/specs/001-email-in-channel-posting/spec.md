# Feature Specification: Email-In Channel Posting

**Feature Branch**: `001-email-in-channel-posting`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Approved product requirements for Email-In Channel Posting (Inbound Mail Gateway), targeting Zulip Server 15.0 / Zulip Cloud Q1 2027.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Post to a Channel by Email (Priority: P1)

A channel member sends an email to that channel's shareable inbound address. The message appears in the channel under the sender's authorized identity, with a topic derived from the subject. A sender explicitly authorized for one channel can participate as a channel-scoped external participant without a full Zulip seat.

**Why this priority**: Attributed channel posting is the core value of the feature and the foundation for email-based participation.

**Independent Test**: Send an authorized email to an enabled channel address and confirm that the channel receives one message, attributed to the authorized sender and placed in the expected topic.

**Acceptance Scenarios**:

1. **Given** email-in is enabled and the sender is authorized to post in the addressed channel, **When** they email its current address with a subject and body, **Then** one message appears in that channel under their authorized identity and in the subject-derived topic.
2. **Given** the addressed channel is private, **When** a current member sends email to its inbound address, **Then** the post follows the same posting rules as an in-app post and the address alone grants no channel access.
3. **Given** an external email address has been explicitly authorized for one channel, **When** its owner emails that channel, **Then** the message is attributed to that channel-scoped external participant and does not grant access to other channels or Zulip content.
4. **Given** the sender's address is unknown, ambiguous, or not authorized for the target, **When** an email is received, **Then** no message is posted as another person and the sender receives an appropriate delivery error when the sender can be verified.
5. **Given** email-in is disabled globally or for the target channel, **When** an email is sent to that channel's address, **Then** no channel message is created and the sender receives a delivery error when possible.
6. **Given** an email claims a verified sender address but fails the organization's sender-authenticity checks, **When** it is received, **Then** it is not attributed to that person and no post is created under that identity.

---

### User Story 2 - Reply to a Channel Message by Email (Priority: P2)

A participant receives a notification email for a channel message and replies to it from their mail client. The reply appears in the original message's topic and is attributed to the participant bound to that reply address.

**Why this priority**: Replies make email participation two-way and keep discussion connected to its channel context.

**Independent Test**: Send a reply to a notification email and confirm it appears once in the original topic under the authorized replying identity.

**Acceptance Scenarios**:

1. **Given** a participant receives a notification email with a reply address, **When** they reply from their authorized email address, **Then** the reply appears in the referenced message's topic as that participant.
2. **Given** the reply references an older message in a long-running topic, **When** the authorized participant replies while the reply address remains valid, **Then** the reply is attached to that message's topic.
3. **Given** a reply is sent from an address that does not match the identity bound to its reply address, **When** it is received, **Then** it is not posted as the bound participant and an appropriate delivery error is sent when possible.
4. **Given** a reply address is invalid, expired, or refers to unavailable content, **When** a reply is received, **Then** no message is posted to an unrelated topic and the sender receives a delivery error when possible.

---

### User Story 3 - Share Email Content Reliably (Priority: P3)

A participant emails text, HTML, attachments, or images to a channel. The resulting Zulip message preserves readable content and makes supported files and images available to channel members.

**Why this priority**: Content fidelity makes email practical for ticket updates and normal work, while building on basic posting and replying.

**Independent Test**: Send a message containing plain text, formatted content, an attachment, an inline image, and an allowed remote image; verify the resulting post preserves readable text and its supported media.

**Acceptance Scenarios**:

1. **Given** an email contains plain text or HTML, **When** it is posted, **Then** the channel message presents the body as readable Zulip-formatted content.
2. **Given** an email contains attachments within the service's size and type limits, **When** it is posted, **Then** those files are available from the channel message.
3. **Given** an email contains inline images or remote images hosted on an administrator-approved host, **When** those images can be retrieved safely, **Then** they render with the message as images.
4. **Given** an image is inaccessible, disallowed, or unsafe to retrieve, **When** the email is posted, **Then** the message remains available with any useful text or image description, and no image is fetched from a disallowed destination.
5. **Given** a message exceeds permitted size or contains malformed content that cannot be safely converted, **When** processing fails, **Then** no partial or misleading post is created and the sender receives a useful delivery error when possible; if the sender is verified, the error may include a bounded text excerpt and the resolved target but no attachment or untrusted HTML.

---

### User Story 4 - Manage Channel Addresses and Misaddressed Mail (Priority: P4)

An administrator or channel manager views and shares an enabled channel's inbound address, disables email-in for a channel, and can find mail sent to an address that does not match an active channel address.

**Why this priority**: Manageable addresses and recoverable routing errors make the feature operable across organizations and reduce silent message loss.

**Independent Test**: View a channel's address, disable its email-in setting, then send mail to a non-matching address and confirm the configured fallback behavior.

**Acceptance Scenarios**:

1. **Given** a channel is eligible for email-in, **When** an authorized manager opens its settings, **Then** they can view and copy its current shareable inbound address and disable email-in for that channel.
2. **Given** email-in is enabled and a default catch-all channel is configured, **When** mail reaches the gateway host at an address that does not match an active channel address, **Then** the message is routed to the configured catch-all channel and identified as catch-all mail.
3. **Given** no catch-all channel is configured or the catch-all route cannot accept the message, **When** mail reaches a non-matching address, **Then** the sender receives a delivery error when their address can be verified.
4. **Given** inbound mail is posted, bounced, or routed through the catch-all, **When** an authorized administrator reviews the audit record, **Then** it identifies the sender address, resolved identity when available, target channel when available, outcome, and time.
5. **Given** a sender exceeds the per-address rate limit, **When** additional email arrives during the restricted period, **Then** it is not posted and a delivery error is sent when the sender can be verified.
6. **Given** raw inbound email is retained for troubleshooting, **When** it reaches seven days of age, **Then** it is no longer available in retained records.

### Edge Cases

- A channel is deleted, disabled, or has its address rotated after an email or reply address was issued; stale addresses must not route to a different channel.
- Multiple realm accounts share the same sender email address; the message must not be attributed ambiguously.
- A user is removed from a private channel or loses posting permission after receiving an address or reply token; current permissions apply when the email arrives.
- A message has multiple recipients, an automated sender, a delivery loop, or an auto-response; processing must avoid unintended duplicate posts and mail loops.
- A message contains only an attachment or image, or has an unsupported or oversized attachment; the sender receives a clear outcome and no partial post is mistaken for a complete one.
- A remote image points to a private network, redirects to a disallowed host, or is unavailable; it must not be retrieved unless explicitly permitted by safe administrator policy.
- The sender address cannot be verified; the system must not disclose original message content in a bounce to an unverified address.
- The configured catch-all channel is private, deleted, or unavailable; mail must not be silently delivered to an unrelated destination.
- A sender exceeds the per-address rate limit; excess mail is rejected with a useful response when possible.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Administrators MUST be able to enable or disable email-in globally, and authorized channel managers MUST be able to enable or disable it for an individual channel.
- **FR-002**: Every channel, including private channels, MUST have a distinct shareable inbound address in the form `channel+<channel_id>+<token>@<gateway_host>`. The address MUST identify the channel and include a non-guessable routing secret. Authorized managers MUST be able to view and copy the address in channel settings.
- **FR-003**: The system MUST accept a channel post only when the inbound address is current, email-in is enabled, and the sender is authorized under the channel's current posting policy.
- **FR-004**: The system MUST attribute a post to the Zulip account matching the sender's verified email identity. A sender without a full Zulip seat MUST be explicitly authorized for the target channel and represented only as a channel-scoped external participant.
- **FR-005**: The system MUST NOT treat the visible `From` address by itself as proof of identity. A sender MUST have a confirmed email address linked to their Zulip account or have channel-manager authorization and confirmed ownership of their external address. The inbound message MUST pass the organization's configured sender-authenticity checks before attribution, before a bounce includes original content, or before a reply identity is used.
- **FR-006**: If an email identity maps to multiple accounts or cannot be resolved unambiguously, the system MUST NOT guess which person sent the message.
- **FR-007**: The system MUST apply the same channel posting permissions to email posts as to in-app posts. A channel's inbound address MUST NOT grant channel membership or posting permission by itself.
- **FR-008**: A new channel post MUST derive its topic from the email subject using the product's existing subject-to-topic behavior. A reply MUST use the topic of the message it references.
- **FR-009**: Notification emails for channel messages MUST provide a reply address in the form `reply+<reply_token>@<gateway_host>` that identifies the intended reply context and authorized participant. Replies MUST be accepted only while their address is valid and when sender identity and current posting permissions are confirmed.
- **FR-010**: Reply addresses MUST remain usable for replies to older notifications until the referenced message or topic is unavailable, the address is revoked, or the participant loses permission to post.
- **FR-011**: The system MUST convert supported plain-text and HTML email bodies into readable Zulip message content.
- **FR-012**: The system MUST make supported email attachments available from the resulting message, subject to the same stated size and type limits applied to other uploads.
- **FR-013**: The system MUST support inline images and remote images hosted on administrator-approved destinations. It MUST reject retrieval from disallowed or unsafe destinations and retain useful message text when image retrieval fails.
- **FR-014**: When a post cannot be accepted because of an invalid route, permission denial, size limit, or malformed content, the system MUST provide a bounce or delivery error explaining the reason when the sender can be verified. A bounce that quotes original content MUST be limited to a safe, useful text excerpt and the resolved target, and MUST be sent only to a verified sender.
- **FR-015**: Mail sent to the gateway host that does not match an active channel address MUST be delivered to the configured default catch-all channel when one is enabled and available. Catch-all delivery MUST be identifiable as such. If no usable catch-all is configured, the sender MUST receive a delivery error when verifiable.
- **FR-016**: The system MUST apply a per-sender-address rate limit and provide a delivery error for rejected excess mail when possible.
- **FR-017**: The system MUST record an audit entry for each accepted inbound post, bounce, and catch-all delivery, including sender address, resolved identity when available, target channel when available, outcome, and time. Access to these records MUST be restricted to authorized administrators.
- **FR-018**: Raw inbound email retained for troubleshooting MUST be access-restricted and automatically deleted within seven days.

### Key Entities

- **Channel inbound address**: A channel's shareable email destination, its routing secret, and whether email-in is enabled.
- **Authorized sender identity**: A verified email address associated with a Zulip account or a channel-scoped external participant, together with its permitted channel scope.
- **Reply address**: A time-valid email destination bound to an authorized participant and a specific message/topic context.
- **Inbound email**: The sender, recipients, subject, body, attachments, and image references submitted for delivery to a channel.
- **Catch-all destination**: The administrator-configured channel for messages that do not match an active channel address.
- **Delivery audit record**: The sender, resolved identity and destination when known, result, and time of an inbound delivery action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 98% of valid inbound messages from authorized senders to enabled channels are posted successfully, excluding messages rejected by current channel permissions, configured size/type limits, or rate limits.
- **SC-002**: At least 95% of authorized users who attempt to post or reply by email see their message appear in the intended channel and topic on the first attempt.
- **SC-003**: In a representative evaluation of supported email content, at least 95% of valid text, attachment, and permitted image content is available and readable from the resulting channel message.
- **SC-004**: 100% of tested unauthorized sender, stale-address, and permission-denied cases avoid creating a post attributed to an unauthorized person or in an unauthorized channel.
- **SC-005**: Administrators can locate and identify 100% of tested catch-all deliveries and failed delivery events from audit records.
- **SC-006**: At least three design partners have email-in active within the first month of rollout.

## Assumptions

- The existing organization mail gateway remains the delivery entry point; this feature changes the user-visible behavior of inbound channel mail and does not change outbound notifications except for adding reply addresses.
- A visible email `From` header is not independently trustworthy. The service will use an approved verification policy before treating an address as a person's identity.
- The PRD's seatless external-partner use case is supported through explicit, channel-scoped authorization, confirmed email ownership, and attribution as an external participant. It does not confer membership or access to other Zulip content.
- Private-channel addresses may be generated and shared, but the address is a routing aid rather than an access credential; current membership and posting permissions are checked at delivery time.
- Remote images are fetched only from hosts explicitly allowed by an administrator and only when retrieval meets the service's safety policy. A failed or disallowed image fetch does not prevent delivery of otherwise valid text.
- Bounces may include a bounded excerpt of original text and the resolved target only when the sender is verified. Attachments and untrusted HTML are not echoed in the bounce.
- Raw inbound email is retained for troubleshooting for no more than seven days, following the PRD's stated default, then automatically deleted.
- The configured catch-all destination is an administrator-selected channel. A message that does not match an active channel address is routed there only when that destination is enabled and available.
- Zulip's existing channel posting behavior, supported upload limits, and subject-to-topic conventions define the corresponding behavior for email posts.
