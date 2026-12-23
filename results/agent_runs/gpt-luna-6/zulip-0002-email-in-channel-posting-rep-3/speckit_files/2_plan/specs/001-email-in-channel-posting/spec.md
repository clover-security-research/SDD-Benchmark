# Feature Specification: Email-In Channel Posting

**Feature Branch**: `001-email-in-channel-posting`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: Email-In Channel Posting (Inbound Mail Gateway), approved for Zulip Server 15.0 / Zulip Cloud Q1 2027.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Post to a Channel by Email (Priority: P1)

A person who is permitted to post in a channel sends an email to its inbound address. Their email appears in the channel under their own identity, in a topic based on the email subject.

**Why this priority**: Attributed channel posting is the feature’s core value and enables people who work primarily in email to participate in Zulip conversations.

**Independent Test**: Send an email from an authenticated, eligible account to an enabled channel’s address and verify that the resulting message is attributed to that account and appears in the expected topic.

**Acceptance Scenarios**:

1. **Given** a channel has email-in enabled and the sender is authenticated, uniquely identified in the channel’s realm, and permitted to post, **When** the sender emails the channel address with a subject, **Then** the message appears in that channel as the sender and the subject determines its topic.
2. **Given** the destination is a private channel, **When** an authorized member emails its address, **Then** the message is posted only if that member satisfies the channel’s current posting rules.
3. **Given** the sender cannot be authenticated, does not map uniquely to an eligible account, or lacks permission to post, **When** their email is received, **Then** no channel message is created and an error is returned when it is safe to do so.
4. **Given** a new email has no usable subject, **When** it is posted, **Then** it appears in the agreed fallback topic for email-subjectless messages.

---

### User Story 2 - Reply to a Channel Message by Email (Priority: P2)

A person receives a notification email about a channel message and replies from their mail client. Their reply appears under the original message’s topic and is attributed to the intended account.

**Why this priority**: Replies make email participation two-way and preserve the context of existing conversations.

**Independent Test**: Reply to a notification for a channel message and verify that the reply is attributed to the intended sender and appears in the referenced message’s topic.

**Acceptance Scenarios**:

1. **Given** a notification email contains a valid reply address for a message, **When** the intended sender replies, **Then** the reply is posted as that sender in the referenced topic.
2. **Given** a reply address identifies a sender that differs from the authenticated From identity, **When** a reply arrives, **Then** it is rejected and is not posted as either identity.
3. **Given** a reply address refers to an older notification and its message still exists, **When** the eligible sender replies, **Then** the reply is handled using the original message’s topic, subject to current channel permissions.
4. **Given** the referenced message or channel is no longer available, or the sender no longer has permission, **When** a reply arrives, **Then** no message is posted and an appropriate error is returned when safe.

---

### User Story 3 - Manage and Share Channel Email Addresses (Priority: P2)

A channel administrator views the channel’s inbound address, shares it with permitted senders, and enables or disables email posting for that channel.

**Why this priority**: Administrators need clear control over which channels accept email before people can safely rely on the feature.

**Independent Test**: Enable email-in for a channel, view and share its address, then disable it and verify subsequent emails are not posted.

**Acceptance Scenarios**:

1. **Given** email-in is enabled for the organization, **When** an authorized channel member views channel settings, **Then** the channel’s inbound address is available to share, including for a private channel.
2. **Given** an administrator disables email-in for a channel, **When** an email is sent to its address, **Then** no message is posted to that channel and the sender receives an error when safe.
3. **Given** an organization has configured a default catch-all channel, **When** an otherwise unmatched address at the inbound gateway is used, **Then** an eligible sender’s message is routed to that channel and the route is recorded.
4. **Given** no default catch-all channel is configured, **When** an unmatched address at the gateway is used, **Then** the message is not silently discarded and the sender receives an error when safe.

---

### User Story 4 - Send Email Content and Attachments into a Channel (Priority: P3)

A person sends a message containing formatted text, files, or images. Channel participants can read the content and access supported attachments and images from Zulip.

**Why this priority**: Content fidelity makes email-in useful for real work, while the core posting and reply journeys provide value independently.

**Independent Test**: Send representative plain-text and HTML messages with files, inline images, and trusted remote images; verify that the text is readable and supported content is available in the channel.

**Acceptance Scenarios**:

1. **Given** a message contains plain-text or HTML content, **When** it is posted, **Then** its readable content is preserved in Zulip’s supported message formatting.
2. **Given** a message contains supported file attachments or inline images, **When** it is posted, **Then** recipients can access those files and view those images in the channel.
3. **Given** a message references a remote image from an organization-approved image host, including a configured enterprise image service, **When** the message is processed, **Then** the image is retrieved and displayed when the host permits access.
4. **Given** an attachment exceeds the applicable upload limit or the message is malformed, **When** it is received, **Then** it is not partially posted and the sender receives an error when safe.

---

### Edge Cases

- Emails with repeated `Re:` or `Fwd:` prefixes use the normalized subject to avoid creating a separate topic for each reply or forward; a missing subject uses the fallback topic described in the assumptions.
- A sender address matching more than one account in the destination realm is treated as ambiguous and cannot be used for posting until an administrator resolves the identity.
- An address for a private channel does not grant channel membership, message history access, or permission to post.
- A reply token used with a different sender identity is rejected; an invalid or revoked token does not create a message.
- When an inbound address is not recognized, a configured catch-all channel is used; otherwise the sender is given an error when safe. A known but disabled channel address is not rerouted to the catch-all.
- A bounce is not sent when the sender cannot be authenticated, the From address is unsafe to reply to, or the inbound message is itself a bounce, to prevent delivery loops and backscatter.
- Oversized content, malformed MIME, unsupported attachments, inaccessible remote images, and remote images from unapproved hosts do not prevent otherwise valid text from being posted unless the message itself violates an applicable limit.
- A deleted channel, revoked sender permission, or unavailable referenced message prevents a reply from being posted.
- Repeated delivery of the same inbound email must not create duplicate channel messages.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: When organization-wide email-in is enabled, the system MUST provide each channel with a distinct inbound email address in the form `channel+<channel_id>+<token>@<gateway_host>`, where the token is specific to that channel.
- **FR-002**: The system MUST make a channel’s inbound address available in channel settings to authorized channel members, including for private channels.
- **FR-003**: An authorized administrator MUST be able to enable or disable email-in separately for each channel.
- **FR-004**: The system MUST identify an inbound sender from an authenticated email identity that maps uniquely to an eligible account in the destination realm; the sender MUST meet the channel’s current posting permissions before a message is created.
- **FR-005**: The system MUST place direct inbound messages in the addressed channel and derive their topic from the normalized email subject, using the specified fallback when no usable subject exists.
- **FR-006**: Notification emails for channel messages MUST provide a per-notification reply address in the form `reply+<reply_token>@<gateway_host>` that identifies the intended sender and referenced message context.
- **FR-007**: The system MUST post an eligible reply in the referenced message’s topic only when the replying sender matches the identity in the reply context and still has permission to post.
- **FR-008**: The system MUST preserve readable plain-text and HTML email content in the posted message.
- **FR-009**: The system MUST make supported attachments available through the normal channel message experience and display supported inline images.
- **FR-010**: The system MUST retrieve and display remote images only from image hosts explicitly trusted by the organization; organizations MUST be able to trust designated enterprise image services.
- **FR-011**: When an inbound address does not match a channel address, the system MUST route an eligible message to the administrator-configured default catch-all channel, if one exists; otherwise it MUST report an error when safe. A known but disabled channel MUST NOT be treated as an unmatched address.
- **FR-012**: When a message cannot be posted because of an invalid destination, permission failure, size limit, or malformed content, the system MUST provide a useful error to a safely authenticated sender. The error MUST identify the resolved target when one exists and quote the original message content within applicable size limits.
- **FR-013**: The system MUST apply a per-sender rate limit and MUST reject over-limit messages without creating channel posts.
- **FR-014**: The system MUST record inbound posts, failed deliveries, and catch-all routes with the sender identity, resolved account when available, target channel when available, outcome, and time.
- **FR-015**: The system MUST avoid duplicate posts when the same inbound email is delivered more than once.

### Key Entities *(include if feature involves data)*

- **Channel Inbound Address**: A shareable address associated with one channel, its routing secret, and whether email posting is enabled.
- **Sender Identity**: An authenticated email address associated with an eligible account in a realm and subject to that account’s channel permissions.
- **Inbound Email**: A received message with sender, recipient, subject, readable body, attachments, and delivery outcome.
- **Reply Context**: The intended sender and channel-message context associated with a notification’s reply address.
- **Email Content Item**: A file attachment or inline or remote image associated with an inbound message and made available to channel participants when supported.
- **Delivery Record**: An audit entry describing an inbound post, rejected delivery, bounce, or catch-all route and its relevant sender, target, outcome, and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 98% of valid inbound emails from eligible senders to enabled channels are successfully posted, excluding messages rejected by channel permissions, configured limits, or invalid sender identity.
- **SC-002**: At least 99% of valid replies to available channel messages appear in the referenced topic and are attributed to the intended eligible sender.
- **SC-003**: At least 95% of supported attachments and images in the agreed representative email-content set are available and viewable to channel participants after posting.
- **SC-004**: At least 90% of administrators in usability review can find, share, enable, and disable a channel’s inbound address without assistance.
- **SC-005**: At least three design-partner organizations actively use email-in during the first month of rollout.

## Assumptions

- A sender must have an authenticated, unique email identity mapped to an eligible account in the destination realm. External participants without a regular interactive Zulip seat can participate only if the organization provisions an appropriately restricted account identity for them; email-in does not create accounts or grant channel membership.
- The channel identifier and routing secret select the destination but do not grant channel access. Existing channel membership and posting rules always apply.
- Reply addresses are unguessable and remain usable for older notifications while the referenced message, sender identity, and channel remain valid; administrators can revoke a channel’s email-in access.
- Email subject prefixes such as `Re:` and `Fwd:` are normalized before selecting a topic. Messages without a usable subject go to a topic named `Email`.
- An administrator must configure a default catch-all channel for unmatched recipients to be routed; it is named `#email` by default and may be changed. The channel must be available to the sender under the same posting rules as other channel destinations.
- Error emails quoting original content are sent only when the sender identity is safely authenticated, and quoted content is bounded to the applicable message size limit.
- Remote images may be fetched from public sources and from enterprise image hosts explicitly approved by the organization. Email-in does not fetch images from arbitrary or unapproved hosts.
- Existing channel message size and upload limits govern inbound content. Content exceeding them is rejected with a useful error when safe.
- Raw inbound email content is retained for no more than seven days for troubleshooting, consistent with the PRD’s stated default; longer retention requires an explicit organizational decision.
- Delivery logging is available to authorized operational administrators and is not exposed to ordinary channel participants.
