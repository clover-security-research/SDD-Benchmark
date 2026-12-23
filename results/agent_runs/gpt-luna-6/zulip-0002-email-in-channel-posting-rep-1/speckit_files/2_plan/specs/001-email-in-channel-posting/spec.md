# Feature Specification: Email-In Channel Posting

**Feature Branch**: `001-email-in-channel-posting`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: "Email-In Channel Posting (Inbound Mail Gateway)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Post to a channel by email (Priority: P1)

An eligible Zulip user sends an email to a channel's inbound address. The message appears in that channel under the user's identity, and its subject determines the topic for a new conversation. Members can use this for routine channel participation without opening Zulip.

**Why this priority**: Sender-attributed channel posting is the core value of the feature and enables every other email participation workflow.

**Independent Test**: Send a plain-text email from an eligible user's verified address to an enabled channel address; confirm that it appears once in the intended channel, under that user, with the expected topic. Repeat with a user who lacks permission to post and confirm that no message is created.

**Acceptance Scenarios**:

1. **Given** an enabled channel and an eligible sender who may post to it, **When** the sender emails its address with a subject and body, **Then** one message appears under that sender in the intended channel and a topic based on the subject.
2. **Given** a private channel, **When** a member emails its address, **Then** the message is posted only if that member is permitted to post there.
3. **Given** a sender whose identity is unknown, unverified, ambiguous, or outside the addressed realm, **When** they email a channel address, **Then** the message is not attributed to another person or posted.
4. **Given** a sender who is not permitted to post in the addressed channel, **When** they email its address, **Then** the message is rejected and the channel's posting policy remains unchanged.

---

### User Story 2 - Reply to a channel message by email (Priority: P1)

A user replies to a channel message from its notification email. The reply appears in the original message's channel and topic, even if the notification is old.

**Why this priority**: Email replies provide the second half of two-way participation and prevent conversations from splitting across email and Zulip.

**Independent Test**: Reply to a notification for an older channel message; confirm the reply appears under the eligible replying user's identity in the original channel and topic. Try a reply address with invalid or mismatched identity and confirm it is rejected.

**Acceptance Scenarios**:

1. **Given** a notification for a channel message, **When** its eligible recipient replies to the notification, **Then** the reply appears in the original message's channel and topic as that recipient.
2. **Given** a reply to an older notification in a long-running topic, **When** the reply arrives, **Then** it remains attached to the original topic and does not create a new topic from the reply subject.
3. **Given** an expired, invalid, or identity-mismatched reply address, **When** an email is sent to it, **Then** no message is posted and a safe delivery error is returned when the sender can be trusted.

---

### User Story 3 - Include email content and files (Priority: P2)

A user or ticketing system emails a message containing text, HTML, attachments, or images. Zulip recipients can read the body and access supported files and images from the resulting channel message.

**Why this priority**: Content fidelity makes email-in useful for real work updates, rather than only short plain-text notes.

**Independent Test**: Send messages with plain text, formatted text, supported attachments, inline images, and an administrator-approved remote image; confirm readable message content and accessible media. Confirm disallowed remote images are not retrieved.

**Acceptance Scenarios**:

1. **Given** an email with plain-text and HTML body parts, **When** it is accepted, **Then** its readable content is represented in the Zulip message without duplicating the body.
2. **Given** an email with supported attachments or inline images, **When** it is accepted, **Then** recipients can open or view those items from the posted message.
3. **Given** an email referencing a remote image from an administrator-approved host, **When** it is accepted, **Then** the image is available in the message.
4. **Given** an email referencing a remote image from a host that is not approved, **When** it is accepted, **Then** the image is omitted without fetching it.
5. **Given** content that exceeds supported size or format limits, **When** it is received, **Then** it is rejected with an understandable delivery error when the sender can be trusted.

---

### User Story 4 - Manage channel addresses and catch-all delivery (Priority: P2)

An administrator or channel manager can find and share an inbound address for each channel, enable or disable email posting for a channel, and configure where unmatched mail is delivered for review.

**Why this priority**: Clear addresses and controls let organizations roll out the feature safely and correct misaddressed messages.

**Independent Test**: View channel settings for public and private channels, copy their addresses as an authorized viewer, disable one channel, and send mail to an unmatched recipient with catch-all configured. Confirm that permissions still apply to catch-all delivery.

**Acceptance Scenarios**:

1. **Given** an authorized channel member or administrator, **When** they view channel settings, **Then** they can find and copy that channel's inbound address.
2. **Given** a private channel, **When** a non-member views channel settings, **Then** the private channel's address is not disclosed to them.
3. **Given** email-in is disabled globally or for a channel, **When** mail is sent to its address, **Then** it is not posted to that channel.
4. **Given** catch-all routing is configured and an eligible sender emails an unmatched recipient at the gateway host, **When** the message is processed, **Then** it is delivered to the configured review channel only if the sender may post there, and the route is identifiable as a catch-all delivery.
5. **Given** no catch-all channel is configured, **When** mail is sent to an unmatched recipient, **Then** it is rejected with a delivery error when the sender can be trusted.
6. **Given** email-in is being piloted, **When** the pilot is active, **Then** only the designated design partners can use the feature until it is enabled for general availability.

---

### User Story 5 - Understand delivery failures and activity (Priority: P3)

An email sender receives actionable feedback when a trusted message cannot be delivered, and administrators can review email-in activity to investigate delivery outcomes.

**Why this priority**: Useful feedback and operational visibility help organizations correct setup errors and monitor the feature without weakening channel permissions.

**Independent Test**: Submit messages that fail for unknown recipient, denied posting, malformed content, or size limits; verify safe, relevant feedback. Review activity records for accepted, rejected, and catch-all-routed messages.

**Acceptance Scenarios**:

1. **Given** a trusted sender and a message that cannot be posted, **When** processing fails, **Then** the sender receives an error that identifies the reason and intended destination where known, and includes a safely rendered, bounded excerpt of the original content.
2. **Given** an untrusted or unauthenticated sender, **When** processing fails, **Then** no content is sent to an unverified return address; the failure is still available to administrators for review.
3. **Given** an inbound post, bounce, or catch-all route, **When** administrators review email-in activity, **Then** they can determine the sender identity when known, destination, outcome, and time.
4. **Given** a sender has reached the configured inbound volume limit, **When** they send another email, **Then** it is not silently dropped and they receive an actionable outcome when their identity is trusted.
5. **Given** raw inbound email content is retained for troubleshooting, **When** seven days have passed since receipt, **Then** that raw content is no longer retained.

### Edge Cases

- A sender address matches more than one account across realms. Resolve identity only in the realm identified by the recipient address; reject if the identity is not unique within that realm.
- The visible `From` address does not match a verified account address or cannot be authenticated. Do not post as that address or send message content to it in a bounce.
- A reply address is forwarded to a different sender, is expired, or refers to a message that is no longer available. Do not post under the token owner's identity unless the inbound sender also matches that identity; return a safe error when possible.
- An address has a valid channel identifier but an invalid, stale, or revoked routing token. Treat it as unmatched; any catch-all delivery must still pass the sender's ordinary posting permissions.
- A channel is private, archived, disabled for email-in, or the sender's posting permissions change after an address is shared. Apply current channel visibility and posting policy at delivery time.
- The subject is empty or contains reply prefixes. Use the original topic for token-based replies; for a new post with no usable subject, use the channel's default topic.
- The email has multiple body alternatives, malformed MIME, unsupported attachments, or exceeds message or file size limits. Avoid duplicate body content, reject unsupported or oversized content clearly, and do not create a partial message.
- An email references images on a non-approved or unavailable host. Omit the image while preserving the rest of the message where possible.
- The sender exceeds the configured rate limit. Reject or defer delivery with actionable feedback and do not silently drop the message.
- A bounce would be sent to an unverified or forged return address. Do not send the bounce; record the failure for administrators.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Administrators MUST be able to enable or disable email-in globally and configure the gateway host.
- **FR-002**: Every channel MUST have a distinct inbound address in the form `channel+<channel_id>+<token>@<gateway_host>`, containing a channel reference and an unguessable, channel-specific routing secret. Addresses MUST be available in channel settings to authorized users, including for private channels, and MUST be hidden from people who cannot view that channel.
- **FR-003**: Administrators or authorized channel managers MUST be able to disable email-in for an individual channel without changing its ordinary posting permissions.
- **FR-004**: The system MUST identify the target realm and channel from a valid inbound address and MUST reject a message when its address or routing secret is invalid, revoked, or disabled.
- **FR-005**: The system MUST attribute an inbound post only to one active, eligible account in the recipient realm whose verified email matches an authenticated sender identity. A visible `From` field alone MUST NOT establish identity.
- **FR-006**: The system MUST apply the same channel membership, visibility, and posting restrictions to email-originated messages as to messages sent through Zulip.
- **FR-007**: For a new channel message, the system MUST use the email subject as its topic when usable and the channel's default topic otherwise. It MUST create no more than one message for a single accepted email.
- **FR-008**: Each notification email for a channel message MUST provide a reply address in the form `reply+<reply_token>@<gateway_host>` that identifies the replying account and original message context. A valid reply MUST post in the original channel and topic, including when the notification is old.
- **FR-009**: The system MUST accept a reply only when the authenticated sender matches the account identified by its reply address and that account is currently permitted to post in the destination channel.
- **FR-010**: The system MUST convert readable plain-text and HTML email bodies into a single Zulip message while preserving meaningful text and formatting.
- **FR-011**: The system MUST make supported email attachments and inline images accessible from the posted message, subject to the same applicable content and size limits as other uploads.
- **FR-012**: Remote images MUST be retrieved only from hosts explicitly approved by an administrator. Images that are unavailable or not approved MUST be omitted without preventing delivery of otherwise valid message content.
- **FR-013**: Administrators MUST be able to configure a default review channel for messages sent to unmatched recipients at the gateway host. Catch-all routing MUST be identifiable and MUST apply the sender's ordinary posting permissions to the review channel.
- **FR-014**: When a trusted sender's message cannot be posted, the system MUST send an error to the authenticated sender that explains the failure and identifies the resolved destination when known. Any included original content MUST be safely rendered and bounded in size.
- **FR-015**: The system MUST NOT send a bounce containing message content to an unverified return address. It MUST record failures for administrator review when safe sender feedback is unavailable.
- **FR-016**: The system MUST limit inbound volume per sender and provide an actionable delivery outcome when the limit is reached.
- **FR-017**: The system MUST record the sender address, resolved account when known, destination, outcome, and time for inbound posts, bounces, and catch-all routes.
- **FR-018**: Raw inbound email content retained for troubleshooting MUST be deleted after seven days.
- **FR-019**: The feature MUST support staged rollout with global and per-channel enablement, beginning with a limited set of design partners before general availability.
- **FR-020**: Direct-message delivery by email and changes to outbound notification behavior are outside this feature.

### Key Entities *(include if feature involves data)*

- **Channel inbound address**: A shareable address tied to one channel and realm, with an enablement state and a routing secret. Its visibility follows the channel's privacy rules.
- **Verified sender identity**: An authenticated email address associated with one active, eligible account in the addressed realm.
- **Reply reference**: A protected reference associating a reply address with an eligible account and a specific channel message and topic.
- **Inbound email**: A received email with sender, recipient, subject, body, and optional attachments or image references.
- **Delivery outcome**: The result of processing an inbound email, such as posted, rejected, bounced, or routed to the review channel, with destination and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 98% of valid, authenticated, authorized inbound messages are posted successfully during the design-partner pilot.
- **SC-002**: 100% of accepted replies with valid reply references appear in the referenced channel and topic under the matching eligible sender identity.
- **SC-003**: At least 95% of supported attachments and approved images in pilot messages are accessible to channel recipients after delivery.
- **SC-004**: At least three design partners have email-in enabled within the first month of the pilot.
- **SC-005**: An authorized channel member can locate and copy the channel's inbound address in under two minutes during usability validation.
- **SC-006**: All tested unauthorized, ambiguous, or unauthenticated sender cases result in no message being posted as another user.

## Assumptions

- Sender attribution is limited to active accounts in the realm identified by the inbound channel address. An external partner must have an eligible Zulip account in that realm; an email address alone does not create an account or grant channel access. An existing guest account type may qualify if it has the needed permissions.
- Sender verification must establish that the sender controls the matching verified account address. The visible `From` field alone is not proof of control. If a sender cannot be authenticated, the message is not posted as that user and a bounce containing private content is not sent to the unverified address.
- When an email address could match accounts in multiple realms, only the account in the recipient address's realm is considered. Missing or multiple eligible matches in that realm are rejected.
- Email-originated posts use current channel permissions at delivery time. Sharing an inbound address does not grant membership or posting access.
- Remote images from internal or enterprise image services are supported only when an administrator explicitly approves their host. Other remote hosts are not fetched.
- Catch-all delivery is enabled only when an administrator configures a review channel. It applies only to mail addressed to the gateway host and does not bypass sender authentication or channel permissions.
- Raw inbound message content is retained for troubleshooting for seven days, resolving the PRD's retention question.
- A new post with an empty or unusable subject uses the channel's default topic. Replies always use their referenced message's topic.
- Supported attachments and images are subject to the existing product's size and content limits. Unsupported or oversized content causes a clear rejection rather than a partial post.
- Rollout starts disabled by default and is enabled for the design-partner pilot before general availability.
