# Feature Specification: Email-In Channel Posting

**Feature Branch**: Unassigned (detached checkout)  
**Created**: 2026-11-30  
**Status**: Draft  
**Input**: Email-In Channel Posting PRD (ZS-5120), approved November 22, 2026.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Post to a channel as yourself (Priority: P1)

A member emails an enabled channel from their verified address and sees the post under their own Zulip identity in a topic based on the subject.

**Why this priority**: Members can contribute from their inbox with the same accountability as in the app.

**Independent Test**: Email public and private test channels from accounts with different posting permissions and inspect the resulting messages.

**Acceptance Scenarios**

1. **Given** an active member allowed to post, **when** they send verified mail to the channel address, **then** one message appears under their account in the subject-derived topic.
2. **Given** a matching From address without verified sender identity, an inactive account, or a member denied posting in the app, **when** mail arrives at a valid channel address, **then** no message appears.
3. **Given** the same email address on two organizations, **when** verified mail arrives for one organization, **then** only that organization's account is considered.

### User Story 2 - Reply from an inbox (Priority: P2)

A member replies to a channel message notification and their reply appears in the message's current topic.

**Why this priority**: Members can continue a discussion without leaving their email client.

**Independent Test**: Reply to a recent notification and an older notification after moving the original message to a different topic.

**Acceptance Scenarios**

1. **Given** an eligible notification and a verified recipient who can still post, **when** they reply, **then** the reply appears under their account in the original message's current channel and topic.
2. **Given** a forwarded notification, a revoked or expired reply address, a deleted original, or lost posting access, **when** a reply arrives, **then** no reply is posted when any required identity, context, or permission check fails.

### User Story 3 - Send attachments and images (Priority: P3)

An authorized ticketing integration or member sends formatted updates with files and images that channel readers can see in Zulip.

**Why this priority**: Readers can review the complete update in the channel.

**Independent Test**: Send a plain-text email and an HTML email with a file, an embedded image, and an image from an approved source.

**Acceptance Scenarios**

1. **Given** supported content within upload limits, **when** the email posts, **then** its readable body, downloadable files, and rendered images are available under ordinary Zulip access rules.
2. **Given** a remote image that is unavailable or outside the approved policy, **when** an otherwise valid email arrives, **then** the post appears with an image-unavailable indication and without retrieving content from disallowed destinations.

### User Story 4 - Manage channel addresses and recover delivery failures (Priority: P4)

An administrator controls which channels accept email, shares addresses with intended senders, and reviews eligible misaddressed mail.

**Why this priority**: Administrators control participation and can help senders recover from mistakes.

**Independent Test**: Copy addresses from channel settings, disable a channel, and send mail to an eligible unmatched address and to an invalid channel address.

**Acceptance Scenarios**

1. **Given** a configured gateway and an authorized administrator, **when** they open public or private channel settings, **then** they can copy the channel address and manage its enablement. Disabling it prevents subsequent email-in posts and replies to that channel.
2. **Given** a verified sender and an eligible unmatched address on an unambiguous organization gateway, **when** the sender has posting access to the enabled recovery channel, **then** the message appears there under the verified identity and is marked as misaddressed.
3. **Given** a failed delivery, **when** the sender can be verified, **then** eligible human-originated mail receives actionable feedback without exposing restricted channel details. Unverified and automated mail generates no unsolicited response.

### Edge Cases

- Blank subjects use the existing no-subject topic where named topics are allowed. Channel topic rules and length limits apply.
- Invalid channel or reply tokens, disabled routes, and failed authorization never become catch-all posts.
- Ambiguous organization, recipient, or sender matches fail closed. A retry of an already accepted delivery produces no duplicate post.
- Malformed messages and content beyond permitted size limits fail before a visible post is created. Rate-limited senders receive the same privacy-preserving feedback policy as other failures.
- An unavailable or disabled recovery channel leaves mail undelivered. Automatic responses and delivery reports generate neither posts nor further responses.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Provide each public and private channel with its own address of the form `channel+<channel_id>+<token>@<gateway_host>`. Authorized users can view and copy the address in channel settings. Private channel addresses are visible only to users with channel access and address-management permission.
- **FR-002** — Require both deployment-level `EMAIL_IN_ENABLED` and destination channel enablement to process feature mail. Validate the recipient's organization, channel ID, and channel token together. Channel addresses confer routing only.
- **FR-003** — Attribute posts to the unique active account whose registered email matches the verified From mailbox within the destination organization. Require trusted evidence that the sender is authorized to use that mailbox before assigning the account identity.
- **FR-004** — Check current in-app permission to post as the resolved account at delivery time for direct posts, replies, and catch-all posts. Respect ordinary channel and topic rules, including private access and archived channels. Map a new post's subject to its topic.
- **FR-005** — Give each eligible channel notification a recipient-specific `reply+<reply_token>@<gateway_host>` Reply-To bound to the recipient, organization, and original message. Require a verified matching sender and valid reply context before posting in the original message's current channel and topic. Support repeated distinct replies while the address is valid.
- **FR-006** — Render plain-text and HTML bodies as Zulip Markdown, preserve readable formatting and supported links, and exclude active email content. Apply normal upload limits and access controls to downloadable attachments and embedded images, and display supported images with standard thumbnails.
- **FR-007** — Retrieve remote images only from administrator-approved public sources or enterprise image sources explicitly authorized through a dedicated, isolated connection. Unavailable or disallowed images leave an indication in the post while the rest of eligible mail is delivered.
- **FR-008** — For unknown destinations, denied posting, malformed mail, oversize mail, or throttling, record the failure and provide an actionable error to a verified human sender when a safe return path exists. Keep feedback to the reason and a safe correlation reference. Protect original message content, private destinations, and routing credentials from disclosure.
- **FR-009** — Allow administrators to configure a recovery channel, initially suggested as `#email`. Route unmatched mail only when the recipient unambiguously identifies the organization, the address is outside the reserved channel and reply formats, and sender and posting checks pass for the enabled recovery channel.
- **FR-010** — Accept mail through the existing gateway and process it asynchronously, including remote-image retrieval and thumbnail creation. Apply per-sender limits, with an independent protective limit for unverified traffic. Process repeat deliveries without duplicate posts or feedback.
- **FR-011** — Record successful posts, failures, feedback, and recovery routes with timestamp, outcome, reason where applicable, sender address and verification status where available, resolved account, and destination where resolved. Limit access to authorized operators and exclude message bodies and routing credentials from routine logs.
- **FR-012** — Automatically remove raw inbound mail from restricted troubleshooting storage after seven days. Roll out to the three Cloud design partners in Q1 2027 before enabling self-hosted availability in Zulip Server 15.0.

### Key Entities *(include if feature involves data)*

- **Channel email route** — Organization, channel, shareable address, routing credential, and enablement.
- **Reply address** — Notification recipient, original message, organization, validity period, and revocation status.
- **Inbound delivery** — Recipient, claimed and verified sender, subject, body, files, and delivery outcome.
- **Recovery destination** — Administrator-selected channel for eligible unmatched mail within an organization.
- **Audit event** — Restricted record of delivery disposition and the identities and destinations resolved during processing.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least three design partners have email-in enabled and each completes at least one successful post during the first rollout month.
- **SC-002** — At least 98% of eligible unique inbound deliveries during the first rollout month produce a visible post under the expected account in the expected channel and topic. Eligibility requires verified identity, a valid enabled route, posting permission, and compliance with published limits.
- **SC-003** — For every supported file and image in the acceptance fixture set, readers can download the same file bytes or view the same supported thumbnail and access protections as for an equivalent in-app upload.
- **SC-004** — All acceptance fixtures for spoofed sender identity, unauthorized private-channel posting, invalid routing credentials, and misdirected feedback result in zero unauthorized posts or restricted disclosures.
- **SC-005** — Each pilot organization can complete an authorized channel post and notification reply using its usual email client without opening Zulip to send either message.

## Assumptions

- The channel address format in §6.1 governs over the friendly example in the user story. Existing channel integrations and missed-message replies retain their existing behavior.
- Verification is a prerequisite for native attribution. The From mailbox supplies the lookup value, and the resolved recipient scopes the lookup to one organization. External partners need an authorized guest account for native attribution. Ticketing systems may use a verified, authorized integration account.
- “Any channel message” covers messages for which the user receives a notification under existing email notification rules. Outbound changes are limited to the Reply-To for eligible notifications. Reply addresses remain usable for 90 days from issuance, subject to revocation and current authorization.
- A dedicated enterprise image connection requires explicit authorization by the operator responsible for that source. Ordinary email content cannot grant access to private networks. Skipped images do not count as supported uploads for fidelity parity.
- Feedback omits quoted content and restricted destination details. Recovery is opt-in and disabled on shared gateway addresses that cannot identify a single organization. Invalid or denied routes are rejected even when a recovery destination is configured.
- The seven-day raw mail window is for authorized troubleshooting. Message and attachment retention after posting follows ordinary organization policy.
- Scope covers channel participation. Direct-message changes, notification expansion, and email-client features such as folders and threading UI are outside the release.
