# Feature Specification: Email-In Channel Posting

**Feature Branch**: `001-email-in-channel-posting` (feature identifier only)  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved ZS-5120 PRD dated 2026-11-22, targeting Cloud Q1 2027 and Zulip Server 15.0.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Post under my own name (Priority: P1)

Priya emails a project decision and colleagues see her as the author in the relevant topic.

**Why this priority**: Accurate attribution and channel permissions are essential to trusting decisions made by email.

**Independent Test**: Send the same subject from an authorized member and a read-only member to a private project channel.

**Acceptance Scenarios**:

1. **Given** Priya has accounts in two organizations, **when** she sends verified mail titled “Launch date” to Acme’s channel address, **then** only Acme receives one post, under her Acme identity in “Launch date”.
2. **Given** a sender cannot post in the channel or start that topic in Zulip, **when** they email its valid address, **then** no post or shared file appears anywhere and the verified sender receives a denial.
3. **Given** an unverified claim to Priya’s address, **when** mail arrives, **then** no post appears and Priya receives no unsolicited bounce.

### User Story 2 - Manage channel addresses (Priority: P1)

Dana enables selected channels and shares their addresses with participants.

**Why this priority**: Administrators need control over where email can enter the organization.

**Independent Test**: Enable a public and a private channel, copy each address, then disable one and test both.

**Acceptance Scenarios**:

1. **Given** the feature is available, **when** Dana opens settings for a channel she manages and can access, **then** she can copy its unique address and change enablement. An outsider cannot discover private channel details.
2. **Given** a copied address, **when** Dana disables that channel before delivery, **then** both new posts and replies are refused while the other enabled channel continues accepting mail.

### User Story 3 - Continue a conversation by email (Priority: P2)

Priya replies from her inbox even weeks after receiving a channel notification.

**Why this priority**: Participation depends on preserving the conversation without manual topic selection.

**Independent Test**: Reply twice to an older notification after renaming the topic and editing the email subject.

**Acceptance Scenarios**:

1. **Given** a notification about an ordinary channel message, **when** Priya sends two distinct replies, **then** both appear once as Priya in the current topic regardless of subject.
2. **Given** a forwarded notification or revoked posting rights, **when** another person or the former member replies, **then** neither can post using Priya’s reply address.

### User Story 4 - Share ticket details and images (Priority: P2)

Theo receives readable ticket updates with the files and screenshots needed to resolve them.

**Why this priority**: Missing evidence forces support staff back into the ticketing system.

**Independent Test**: Send equivalent plain and formatted tickets with a document, embedded screenshot and approved enterprise image.

**Acceptance Scenarios**:

1. **Given** a permitted ticketing identity, **when** a multipart update arrives, **then** one readable body appears, the document downloads unchanged and each image has an in-context preview.
2. **Given** an unavailable image, **when** the ticket arrives, **then** the remaining content is usable and the missing image is indicated.

### User Story 5 - Recover misdirected mail (Priority: P3)

Dana locates misaddressed mail while senders receive enough information to correct delivery errors.

**Why this priority**: Recovery reduces lost updates during adoption.

**Independent Test**: Send to an unknown alias, then repeat with the fallback disabled and inspect feedback and records.

**Acceptance Scenarios**:

1. **Given** an authorized sender and configured fallback, **when** an unknown alias reaches the organization, **then** Dana finds one post in the fallback with the attempted destination available for review.
2. **Given** no eligible fallback, **when** verified mail cannot be delivered, **then** the sender gets one explanation and a safe excerpt, and Dana can trace the failure.

### Edge Cases

- A blank subject uses the organization’s empty-topic convention where allowed. Otherwise request a subject. Apply ordinary topic length rules.
- Reject conflicting recipients, multiple From mailboxes and ambiguous organization matches without guessing a destination.
- A deleted reference, archived channel or invalid reply address fails closed. Never redirect a reply to the fallback.
- A file-only message can post with its file link. Reject mail with no usable body or file. Reprocessing one delivery must never duplicate a post.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Gate the feature on `EMAIL_IN_ENABLED` and explicit channel enablement. With the feature off, preserve existing email gateway behavior. With it on, recheck both controls at delivery.
- **FR-002**: Provide every public and private channel a distinct, stable `channel+<channel_id>+<token>@<gateway_host>` address. Require the organization, channel and routing token to agree. Renaming a channel must preserve its address.
- **FR-003**: Allow authorized channel managers with access to view, copy and share the address and toggle delivery in channel settings. Sharing grants no membership or posting rights.
- **FR-004**: Determine the organization from trusted delivery routing before matching the verified From mailbox to exactly one active local account. Use that account as author. Reject ambiguous, inactive or unverified identities.
- **FR-005**: Apply current in-app posting, topic creation, channel access and upload restrictions to each delivery, including replies and fallback posts. Denied content must remain inaccessible.
- **FR-006**: Use the subject for new topics, following existing email subject cleanup. Keep posts with the same resulting topic together.
- **FR-007**: Give each eligible channel notification a distinct `reply+<reply_token>@<gateway_host>` Reply-To bound to the intended user, organization and referenced conversation. Cover any channel message represented in notifications. Preserve notification recipients, frequency and direct-message behavior.
- **FR-008**: Accept repeated distinct replies without an age cutoff while the verified sender matches the intended user and the reference remains accessible. Follow the referenced message’s current channel and topic, checking enablement and permissions there. Reject unresolved references.
- **FR-009**: Convert plain text and HTML to readable Zulip Markdown, preserving paragraphs, lists, links and emphasis where present. Show one alternative only and exclude executable content.
- **FR-010**: Present attachments as ordinary Zulip uploads with filenames, links, size limits, quotas and access controls. Reject oversized submissions without partial publication.
- **FR-011**: Resolve embedded cid images and retrieve permitted remote images, including explicitly approved enterprise image sources. Generate ordinary thumbnail previews in context. Block unapproved private destinations even after redirection. Show a placeholder on failure without delaying the text indefinitely.
- **FR-012**: Route unknown aliases within one identified organization to its configurable review channel, defaulting to #email. Require an enabled destination and authorized sender. Invalid tokens, disabled routes, denied posts and failed replies must never fall back.
- **FR-013**: For unknown targets without fallback, permission failures, size violations, malformed mail and other permanent failures, send one actionable error to the verified From mailbox. Quote a bounded excerpt of submitted text and identify the resolved target only if visible to that sender. Otherwise use a generic destination description. Omit tokens, files and private metadata. Suppress replies to automated errors and unverifiable senders.
- **FR-014**: Queue accepted mail for processing through the existing gateway. Apply the configured per-sender address limit across destinations. Reject excess mail, limit repeated feedback and record suppressed errors. Process remote previews independently of text delivery.
- **FR-015**: Record each post, fallback, rejection and bounce with timestamp, sender address, resolved account, organization, target and outcome. Mark unavailable values explicitly. Restrict records to authorized operators and exclude body content and routing secrets.
- **FR-016**: Restrict raw email access to authorized troubleshooting staff within the affected organization’s scope. Delete raw copies seven days after receipt by default, independently of posted content and reply validity.

### Key Entities *(include if feature involves data)*

- **Channel address** associates one organization and channel with a routing token and enablement state.
- **Inbound delivery** associates the original mail, sender, intended recipient, receipt time and delivery outcome with any resulting post and files.
- **Reply address** associates a notification recipient with a referenced channel conversation.
- **Review destination** identifies the organization’s designated channel for unknown aliases.
- **Audit event** records a delivery decision and the identities and destination known at that time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In the first 30 days of the Cloud pilot, at least three design partners each enable a channel and receive at least one successful post.
- **SC-002**: At least 98% of distinct eligible deliveries received during that month appear exactly once under the correct author in the intended conversation. Count processing failures against this rate. Exclude policy rejections and report fallback deliveries separately.
- **SC-003**: In paired email and in-app tests, 100% of supported sample files download unchanged and all available permitted sample images have equivalent previews and access restrictions.
- **SC-004**: All permission and organization isolation scenarios prevent unauthorized publication and disclosure, including in feedback and fallback handling.
- **SC-005**: At least four of five pilot participants can send a new post and reply to an older notification unaided within five minutes and confirm both appear where expected.

## Assumptions

- The explicit tokenized address takes precedence over the illustrative friendly alias. Existing gateway configuration, trusted sender verification, organization routing and normal upload facilities are prerequisites. The Cloud pilot covers Acme Freight, Helioscale and Larksfield Capital before self-hosted release in 15.0.
- Delivery alone cannot establish authorship. Require trusted evidence of mailbox identity in addition to From. A shared address across organizations resolves only within the destination organization. An unregistered partner or ticketing system needs an explicitly authorized local identity to post. Seatless personal posting is deferred because the PRD defines no equivalent in-app permissions.
- To protect private correspondence, catch-all delivery covers unknown aliases only. An unrecognized channel ID paired with an unverifiable token is a failed route. Feedback quotes at most 500 characters of safe text when available. When no safe return address exists, the audit record provides recovery information.
- Internal image access requires explicit organization approval for the source. Ordinary public images remain eligible. Existing service limits apply, with sender limits set by the operator. Seven days is the default troubleshooting window.
- A notification covering multiple messages uses its principal message, or the last included message if none is designated. No new notifications, inbox UI, folders or new direct-message posting are in scope.
- The five-minute usability test is an added pilot benchmark. Eligibility for the posting metric requires a valid direct or reply route, authorized sender, usable content and compliance with size and rate limits.
