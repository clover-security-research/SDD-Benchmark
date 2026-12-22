# Feature Specification: Email-In Channel Posting

**Feature Branch**: Detached checkout

**Created**: 2026-11-27

**Status**: Draft

**Input**: Email-In Channel Posting PRD, epic ZS-5120.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Post from an inbox as yourself (Priority: P1)

A channel member sends an email and sees their own Zulip identity on the resulting post.

**Why this priority**: Attribution and posting permissions determine whether email can serve as an everyday way to participate.

**Independent Test**: Send a plain-text email from a verified account to an enabled channel and inspect the author, topic, and body in Zulip.

**Acceptance Scenarios**:

1. **Given** an active user with posting permission, **when** they email the channel from their verified account address, **then** Zulip posts as that user under the email subject.
2. **Given** a private channel and its valid address, **when** a sender without posting permission emails it, **then** no message appears and any permitted feedback reveals no private channel details.
3. **Given** email claiming the address of an authorized user, **when** the gateway cannot verify that identity, **then** the email creates no post as that user.

### User Story 2 - Reply in the original topic (Priority: P1)

An email participant replies from their mail client when they receive a channel message notification.

**Why this priority**: Participants can continue a conversation from their inbox.

**Independent Test**: Reply to an older notification after the referenced message has moved within the realm.

**Acceptance Scenarios**:

1. **Given** a valid notification reply address for a channel message, **when** its intended recipient replies from their verified address with current posting permission, **then** the reply appears as that user in the referenced message’s current channel and topic.
2. **Given** a forwarded notification, revoked access, or a deleted referenced message, **when** a reply fails the sender or destination checks, **then** it creates no post and cannot enter catch-all routing.

### User Story 3 - Share attachments and images (Priority: P2)

A support engineer’s ticketing system sends formatted updates with files and images that channel members can view and download.

**Why this priority**: Channel readers need the context and files supplied in the original email.

**Independent Test**: Send a formatted email with a file, an embedded image, and an image from an approved corporate host.

**Acceptance Scenarios**:

1. **Given** an authorized sender and supported files, **when** the gateway receives the update, **then** formatted text remains readable, the downloaded file matches the original, and supported inline and approved remote images display in the message.
2. **Given** a blocked or unavailable remote image, **when** the rest of the email can be posted, **then** the text and valid files remain available and the message indicates that the image is unavailable.

### User Story 4 - Manage addresses and recover misaddressed mail (Priority: P2)

An administrator copies a channel address, controls availability, and configures a restricted destination for eligible misaddressed mail.

**Why this priority**: Administrators need to control where inbound mail appears and diagnose failures.

**Independent Test**: Copy a channel address, toggle email-in, and submit an unmatched recipient on the realm’s gateway.

**Acceptance Scenarios**:

1. **Given** an administrator with channel settings permission, **when** they disable email-in for the channel, **then** its channel and notification reply addresses stop accepting new posts through this feature.
2. **Given** a realm-specific gateway and an enabled, restricted catch-all channel, **when** an eligible sender mails an unrecognized ordinary recipient address, **then** the message appears only in that configured channel.
3. **Given** a verified sender and an oversized submission, **when** the gateway rejects it, **then** the sender gets an actionable size error without a copy of the original mail.

### Edge Cases

- Empty subjects use the realm’s existing default topic. A blank body can post if it contains an accepted attachment or image. A wholly empty submission fails.
- A valid-looking channel or reply address with an invalid token, an archived or disabled destination, and an ambiguous realm all fail without fallback.
- Forwarded reply addresses do not confer posting rights. Subsequent distinct replies to the same valid notification are allowed. Reprocessing the same accepted delivery creates no duplicate post.
- Multiple or missing From identities fail verification. Automated delivery failures and auto-replies do not receive automated feedback.
- Address sharing, channel renames, and changes in account or channel permissions do not grant posting access.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Provide each channel, including private channels, an inbound address in the form `channel+<channel_id>+<token>@<gateway_host>`. Authorized channel managers can view and copy it in channel settings. A rename preserves the address. Address visibility honors private-channel access.
- **FR-002**: Resolve the target from the delivery recipient and validate its routing token. Attribute the post to the active account matching the independently verified From mailbox within the destination realm. Reject unverified, unknown, or ambiguous identities. Gateway delivery and possession of the address alone confer no authority.
- **FR-003**: Apply current in-app channel posting rules when publishing any email-in message, including rules for access, posting, and topic creation. New posts use the subject under normal topic rules. Reject content that exceeds applicable limits before publishing a message or exposing its uploads.
- **FR-004**: Every channel message is eligible for an email reply when it generates a notification for a recipient. Each such notification carries a distinct `reply+<reply_token>@<gateway_host>` Reply-To address linking the intended account and referenced message. Verify the sender against that account and evaluate current access to the referenced message and its destination before posting there. Tokens support older notifications while the account, message, and route remain eligible. Existing rules governing whether a notification is sent still apply.
- **FR-005**: Show plain-text or HTML mail as readable Zulip Markdown. Preserve supported attachments through the same download, access, and upload limits as in-app files. Render supported embedded and eligible remote images with the same access controls and previews as in-app images.
- **FR-006**: Retrieve remote images only from explicitly approved sources, under bounded resource limits. Corporate sources qualify through an isolated administrator-approved arrangement that provides no access to private network resources, infrastructure services, or credentials. Unapproved or failed image references remain inert with a visible placeholder. Viewing a message does not cause a recipient’s client to contact the original image host.
- **FR-007**: Provide actionable failure feedback for unknown destinations, denied posting, oversized mail, and malformed submissions. Send asynchronous feedback only to an independently verified and authorized return recipient when safe. Use the stated From address only when verified for that purpose. Include a reference and the error category. Disclose the destination only when the recipient may know it. Omit submitted content, attachments, and routing secrets. Use a generic rejection when delivery can be refused safely and no verified feedback recipient is available.
- **FR-008**: Permit administrators to configure a restricted, email-enabled catch-all channel, conventionally `#email`, for otherwise-unmatched ordinary recipients on a gateway address associated unambiguously with one realm. Apply the same identity, posting, and content rules. Failed channel or reply routes are never eligible. With no eligible catch-all, follow normal failure handling.
- **FR-009**: Process mail asynchronously through the existing inbound gateway and perform remote image retrieval and thumbnailing independently of inbound delivery. Apply per-sender rate limits keyed to verified sender addresses. Throttled submissions produce no post when rejected. Deduplicate repeated processing of the same delivery.
- **FR-010**: Record post, rejection or bounce, and catch-all outcomes in a restricted audit history with timestamp, presented sender address, resolved user, and resolved target where available. Exclude routing and reply secrets from audit records. Restrict raw inbound mail to authorized troubleshooting access and delete it after seven days.
- **FR-011**: Require both the deployment feature switch (`EMAIL_IN_ENABLED`) and per-channel enablement for this feature. Disabling either stops new posts through this feature, including queued submissions evaluated after disablement. Roll out to the three Zulip Cloud design partners in Q1 2027 before self-hosted availability in Zulip Server 15.0.

### Key Entities *(include if feature involves data)*

- **Channel email route** — Destination realm, channel, routing token, and enablement.
- **Verified sender** — Mailbox identity and matching active account in the destination realm.
- **Notification reply route** — Intended account and referenced channel message for one notification.
- **Inbound delivery** — Recipient, verified sender when available, subject, body, files, and processing outcome.
- **Catch-all destination** — Optional restricted channel belonging to the realm that received unmatched mail.
- **Audit event** — Restricted record of delivery outcome, attribution, destination, and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least three design partners have email-in active by the end of the first month of the Cloud pilot.
- **SC-002**: At least 98% of eligible inbound submissions during the pilot result in one correctly attributed post in the intended channel and topic. Count distinct deliveries that meet sender, recipient, permission, content, and rate policies.
- **SC-003**: In the release acceptance set, 100% of supported attachments retain their original file contents, and 100% of supported embedded and eligible remote images show the same previews as equivalent in-app uploads.
- **SC-004**: In pilot acceptance testing, at least 90% of participants complete a first post and a notification reply from their usual mail client on their first attempt.

## Assumptions

- Where a mailbox is registered in multiple Cloud realms, the validated recipient route establishes the realm before account lookup. Duplicate eligible accounts within that realm or missing realm context cause rejection.
- Raw inbound mail has a seven-day troubleshooting retention period. Published messages and files follow the realm’s normal retention policies.
- The tokenized address in the PRD’s addressing requirements is canonical. The vanity address in the user story is illustrative.
- External partners and ticketing systems must use a verified, permitted account identity in the destination realm for the new posting flow. Existing configured gateway routes remain supported under their existing rules.
- The PRD’s any-message goal applies to every channel message that generates an email notification. Messages that generate no notification have no email reply address in this release. Direct messages, new outbound notifications, and email-client features are outside scope.
- Sender identity requires verification independent of the From claim. Reply address possession alone is insufficient, and age alone does not invalidate a reply address.
- Enterprise image support requires an approved source isolated from private services. Failure feedback uses minimal detail and catch-all routing is restricted to a single authorized realm. These decisions narrow the PRD’s unrestricted private-host fetching, quoted bounces, and unconditional fallback.
- Feature availability depends on a configured inbound gateway and existing channel authorization, notification, upload, and preview capabilities. Catch-all routing is off until configured.
