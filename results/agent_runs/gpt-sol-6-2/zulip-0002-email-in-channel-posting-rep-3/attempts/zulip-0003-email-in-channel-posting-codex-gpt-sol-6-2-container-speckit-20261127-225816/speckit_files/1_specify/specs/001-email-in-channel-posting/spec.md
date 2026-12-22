# Feature Specification: Email-In Channel Posting

**Feature Branch**: Detached checkout

**Created**: 2026-11-27

**Status**: Draft

**Input**: Approved Email-In Channel Posting PRD (ZS-5120), targeting Zulip Cloud pilot in Q1 2027 and self-hosted Zulip Server 15.0.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Post as yourself by email (Priority: P1)

A member can email a channel and have the message appear under their Zulip identity in a topic based on the subject.

**Why this priority**: Attribution and permission parity make email a viable way to participate.

**Independent Test**: Send a plain-text email from a verified member identity to an enabled channel and inspect the resulting post.

**Acceptance Scenarios**

1. **Given** an active member with posting permission, **when** their verified email reaches a valid channel address, **then** the channel shows their post under their own identity in the subject-derived topic.
2. **Given** a private or posting-restricted channel, **when** an email claims a member identity without verification or its verified sender lacks posting permission, **then** no post appears.

### User Story 2 - Reply to a channel message by email (Priority: P1)

A recipient can reply from their mail client and continue the discussion in the original message's topic.

**Why this priority**: Participants can follow up from their inbox even after the original discussion has moved on.

**Independent Test**: Reply to an older channel-message notification and verify the author and destination.

**Acceptance Scenarios**

1. **Given** an older notification for a channel message, **when** its verified recipient replies while still eligible to post, **then** the reply appears in the referenced message's current topic under that recipient's identity.
2. **Given** a forwarded notification or revoked posting access, **when** someone attempts to use the reply address without satisfying its identity and permission checks, **then** no post appears.

### User Story 3 - Preserve email content (Priority: P2)

A support engineer can send ticket updates with readable formatting, downloadable files, and visible images.

**Why this priority**: Files and images often contain the context needed to act on a ticket.

**Independent Test**: Email an HTML ticket update containing a file, an embedded image, and a permitted externally hosted image.

**Acceptance Scenarios**

1. **Given** supported content within upload limits, **when** the message is posted, **then** the body is readable, the file downloads intact, and both images render with normal upload access controls.
2. **Given** a remote image that is inaccessible or ineligible, **when** the rest of the message is accepted, **then** the available content appears with a visible indication that the image was omitted.

### User Story 4 - Manage email delivery (Priority: P2)

A channel administrator can share an inbound address, disable delivery, and review eligible misaddressed mail for their organization.

**Why this priority**: Administrators control where email creates posts and need a way to recover routing mistakes.

**Independent Test**: Enable and disable a private channel address, then send verified mail to an unmatched address on the organization's gateway.

**Acceptance Scenarios**

1. **Given** an enabled organization gateway, **when** an authorized administrator opens channel settings, **then** they can copy the channel address and manage enablement.
2. **Given** a configured fallback channel, **when** verified mail for that organization arrives at an unmatched address and the sender can post to the fallback, **then** it appears there for review.
3. **Given** a disabled channel or a rejected reply, **when** mail is sent to its address, **then** it produces no fallback post and authorized delivery feedback identifies the failure category.

### Edge Cases

- An empty or whitespace-only subject uses the channel's default topic for email. Reply subjects never override the resolved topic.
- Unknown, ambiguous, inactive, and unverified senders cannot post as a Zulip user. A verified address matching accounts in several organizations is resolved only within the destination organization.
- Deleted messages or channels, invalid routing credentials, and replies whose destination becomes inaccessible fail without a fallback post.
- Oversize attachments and malformed emails fail with an appropriate delivery status. An unavailable remote image alone does not fail delivery.
- An organization without a usable fallback rejects unmatched mail. Duplicate delivery of the same inbound submission produces at most one post.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Provide a unique inbound address in the form `channel+<channel_id>+<token>@<gateway_host>` for every channel, including private channels. Show a copyable address in settings to users authorized to manage the channel. Each routing token must be valid only for its assigned channel and organization.
- **FR-002**: Gate posting and replies on both deployment enablement (`EMAIL_IN_ENABLED`) and per-channel enablement. Recheck current authorization before creating a post.
- **FR-003**: Post under the active account whose email matches the verified From address within the destination organization. Require independent verification of the sending identity before attributing a post. Apply the same channel access and posting rules that apply to that account in the app.
- **FR-004**: Derive new post topics from the normalized subject. Provide channel-message notification replies through `reply+<reply_token>@<gateway_host>` in Reply-To, with a distinct address for each notification bound to its intended recipient and message. Verify the sender against that recipient and check current access before posting in the message's current topic. Notification age alone must not invalidate a reply.
- **FR-005**: Convert plain-text and HTML email bodies to readable Zulip Markdown, preserving supported formatting and links. Store supported attachments and embedded images as standard uploads and link them in the post. Enforce the same upload limits and visibility rules as for in-app uploads.
- **FR-006**: Retrieve and thumbnail permitted remote images, including those on approved enterprise hosts available through isolated, administrator-authorized access. Restrict retrieval to approved image destinations, verify destination eligibility throughout retrieval, and prevent access to unrelated private networks, host services, and credentials. Render retrieved images with standard upload visibility. Show a safe placeholder when an image cannot be retrieved.
- **FR-007**: Provide delivery feedback for unknown destinations, permission failures, oversized mail, and malformed mail. Send feedback only through a verified return path. Include original excerpts only when the recipient is verified as the submitting sender and is entitled to receive the content. Disclose resolved destination details only to a recipient currently authorized to see them. Suppress feedback for automated delivery failures and unverified return paths.
- **FR-008**: Let organization administrators configure an enabled fallback channel, conventionally #email. Route unmatched gateway mail only if the organization is established independently, the sender is verified, and the sender has posting permission in the fallback. Explicit failures involving channel or reply addresses must remain delivery failures.
- **FR-009**: Queue inbound delivery through the existing email gateway, process remote image retrieval and thumbnailing separately from inbound receipt, and enforce a configurable per-sender rate limit. Reprocessing the same delivery must not create a duplicate post.
- **FR-010**: Record post, rejection, bounce, and fallback outcomes with sender address, resolved user and channel when available, and timestamp. Restrict operational records to authorized operators and exclude message content and routing credentials from routine logs. Restrict raw email access to authorized troubleshooting staff and delete raw email after seven days by default.
- **FR-011**: Support a controlled Zulip Cloud pilot with the three design partners before self-hosted availability in Zulip Server 15.0. Keep notification delivery policy and content unchanged except for channel Reply-To support. Direct-message email posting and email-client features are outside this feature's scope.

### Key Entities

- **Inbound channel address** — Organization, channel, routing token, and enablement.
- **Reply address** — Notification, intended recipient, and referenced channel message.
- **Inbound email** — Verified sender, destination, subject, body, attachments, and handling outcome.
- **Fallback configuration** — Organization and eligible channel for reviewing misaddressed mail.
- **Delivery record** — Event, timestamp, sender address, resolved account and channel where available, and outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least three design partners enable email-in and complete a successful post during the first month of the Cloud pilot.
- **SC-002**: At least 98% of eligible, distinct inbound submissions become visible posts in the intended channel and topic during the first pilot month. Eligibility requires a verified, authorized sender, a valid route, and compliance with published content and rate limits. Processing failures on eligible submissions count against the target.
- **SC-003**: In the supported-content acceptance set, 100% of accepted files download intact and eligible embedded and remote images render with the same visibility and preview behavior as equivalent in-app uploads.
- **SC-004**: Every eligible reply in the acceptance set, including older notifications and messages moved to another topic within a channel, appears under the intended account in the current topic. Every unauthorized sender, destination, and forwarded-reply case in the set produces zero posts.

## Assumptions

- Recipient routing selects the organization before account matching. An address shared across organizations maps only to the account in the destination organization. Ambiguous matches within that organization fail.
- Delivery to the gateway establishes routing context only. Identity verification must establish that the sender is entitled to use the matching account email. External partners without accounts need a separately authorized identity model, which is outside this release. Ticketing systems can use a verified, authorized account.
- The formal tokenized address format takes precedence over the example friendly alias. Existing email routes remain compatible with their existing behavior.
- “Any channel message” covers channel messages for which the recipient receives a notification. This feature adds no new notification triggers. Older replies remain eligible while the referenced message, verified recipient, and permissions remain valid.
- Fallback is for unmatched addresses on an independently identified organization gateway. Invalid tokens, disabled channels, and invalid replies are explicit delivery failures.
- Enterprise images require administrator-approved isolated access. Delivery feedback limits quotes and destination details to verified recipients with access, and raw inbound mail defaults to seven days of restricted troubleshooting retention.
