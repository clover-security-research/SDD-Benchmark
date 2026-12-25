# Feature Specification: Email-In Channel Posting

**Feature Branch**: Detached checkout, no branch created  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved PRD ZS-5120, dated 2026-11-22, targeting Zulip Cloud Q1 2027 and Server 15.0.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Post as yourself from email (Priority: P1)

Priya emails a project update and colleagues see her usual Zulip identity in the project channel.

**Why this priority**: Participants need to trust authorship and channel boundaries.

**Independent Test**: Send the same subject and body to an enabled private channel before and after removing Priya's access.

**Acceptance Scenarios**:

1. **Given** Priya can start topics there, **When** she sends verified mail with subject “Launch dates”, **Then** one post appears as Priya in “Launch dates” in the addressed organization.
2. **Given** she has lost access, **When** the mail is processed, **Then** neither that channel nor the fallback receives a post and feedback reveals no private channel details.
3. **Given** an approved external partner has access only to this channel, **When** they email it, **Then** readers see their external identity and the same sender cannot post elsewhere.

### User Story 2 - Manage channel addresses (Priority: P1)

Dana copies a channel address from settings and controls when it accepts mail.

**Why this priority**: Administrators need a way to stop delivery even after sharing an address.

**Independent Test**: Enable one of two channels, copy its address, send mail, then disable it and resend.

**Acceptance Scenarios**:

1. **Given** the organization has email-in available, **When** Dana opens settings for either channel, **Then** she sees its distinct address, copy action and enablement state.
2. **Given** Dana disables the channel, **When** queued mail or a new reply arrives for it, **Then** neither posts and the other channel's settings remain unchanged.

### User Story 3 - Reply in context (Priority: P2)

Priya replies from her inbox weeks after a discussion started.

**Why this priority**: Replies keep decisions together even when the subject changes.

**Independent Test**: Reply to two notifications for different topics using identical edited subjects.

**Acceptance Scenarios**:

1. **Given** two notifications with distinct reply addresses, **When** Priya replies to each, **Then** each reply appears as Priya in the referenced discussion.
2. **Given** a forwarded notification, **When** a different user replies, **Then** no message posts under either identity.

### User Story 4 - Share ticket evidence (Priority: P2)

Theo's ticketing service sends formatted updates with screenshots and files.

**Why this priority**: Readers need the evidence to act without opening the original email.

**Independent Test**: Compare an emailed ticket containing a PDF, embedded screenshot and hosted image with the same files uploaded in Zulip.

**Acceptance Scenarios**:

1. **Given** equivalent text and HTML alternatives, **When** the ticket arrives, **Then** readers see one readable body, a downloadable PDF and both supported images in context.
2. **Given** a hosted image is unavailable, **When** processing finishes, **Then** readers see a missing-image indication and retain the text and available files.

### User Story 5 - Recover misaddressed mail (Priority: P3)

Dana reviews unmatched mail and senders learn how to correct delivery failures.

**Why this priority**: Recovery reduces lost updates while limiting disclosure.

**Independent Test**: Send one unknown alias and one oversized message from an authorized mailbox.

**Acceptance Scenarios**:

1. **Given** a configured review channel the sender may post to, **When** an unknown alias receives mail, **Then** Dana finds one attributed post with the attempted destination and the sender learns where it went.
2. **Given** an oversized email, **When** delivery fails, **Then** the verified sender receives the applicable limit, a safe excerpt and an authorized destination when available, with no partial post.

### Edge Cases

- An ambiguous organization, multiple From mailboxes or conflicting destinations prevent delivery. No organization is selected by searching for the sender globally.
- A mismatched channel token, invalid reply address or deleted target fails closed. None qualifies as an unknown alias.
- A renamed topic follows the referenced message. A deleted message or move to another channel requires a fresh destination.
- Repeated delivery of the same mail produces one post. Distinct replies to an older notification remain eligible.
- Automated failure notices never trigger further bounces. A missing or inaccessible review channel never causes a second fallback.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Require both EMAIL_IN_ENABLED and channel opt-in for new email-in posts and replies. Allow organization administrators to manage each channel independently within their access rights. Check both controls again at delivery.
- **FR-002**: Give every public and private channel a distinct, stable `channel+<channel_id>+<token>@<gateway_host>` address. Authorized channel managers can view and copy it in settings. A rename preserves the address. Require the organization, channel and routing token to agree.
- **FR-003**: Resolve one organization from the receiving destination before matching a single verified From mailbox to an active account there. Display that account as author. Reject ambiguous, inactive or unverified identities. Possession of an address alone grants no posting rights.
- **FR-004**: Allow administrators to authorize a verified external mailbox without a paid seat for a named channel under guest-equivalent restrictions. Identify external authors distinctly. Require ticketing services to use an authorized service identity. Never substitute a generic sender for an unmatched mailbox.
- **FR-005**: Apply current in-app posting rules to every destination, including private access, archived channels, topic creation and reply restrictions. Use the trimmed subject for new posts. Apply normal empty-topic policy to blank subjects and report invalid topics.
- **FR-006**: For notifications of any enabled channel message, set Reply-To to a distinct `reply+<reply_token>@<gateway_host>` per notification and recipient. Bind it to the original organization, recipient, channel and referenced message. Require the verified sender to match that recipient. Use the message's current topic regardless of subject or notification age.
- **FR-007**: Accept mail through the existing queued inbound mail service. Count attempts per sender address across destinations against the configured rate limit. Reject excess attempts until the window resets. Prevent duplicate posts from delivery retries.
- **FR-008**: Convert plain text or HTML into one Zulip Markdown body preserving paragraphs, links and lists where present. Omit executable content. Retain supported attachments with filenames and download links under normal upload limits and access rules.
- **FR-009**: Display embedded cid images and permitted remote images at their original positions with the same previews as ordinary uploads. Process hosted images and thumbnails asynchronously. Allow approved enterprise image hosts, including designated internal servers. Block all other private destinations, including redirects, and never forward user credentials. Show a placeholder for failed images.
- **FR-010**: Route otherwise unmatched gateway aliases only within a known organization to its configurable review channel, defaulting to #email. Require enablement and posting rights there, label the attempted alias and notify the sender. Permit administrators to reroute using ordinary message movement permissions. Never redirect rejected posts or replies there.
- **FR-011**: For unknown destinations without successful recovery, denied access, rate limits, oversized or malformed mail, send one actionable error to the verified From mailbox. Quote the original body up to 500 characters and identify the resolved target only when the sender may see it. Omit unavailable content, routing secrets and attachments. Suppress automated loops and unverified returns.
- **FR-012**: Record posts, rejections, bounces, suppressed feedback and fallback deliveries with time, sender address, organization, resolved identity, target and outcome, explicitly indicating unresolved values. Restrict audit access to authorized operators and exclude bodies and tokens.
- **FR-013**: Restrict raw original mail to authorized troubleshooting staff, isolate it by organization and delete it automatically after seven days by default. Discard originals with no identifiable organization after processing.
- **FR-014**: Preserve existing mirror addresses and missed-message behavior outside the new feature. Keep notification selection and content unchanged apart from channel reply addressing. Exclude new direct-message delivery, mailbox management and threading interfaces.

### Key Entities *(include if feature involves data)*

- **Channel address** links one organization and channel to its routing token and enablement state.
- **Sender identity** connects a verified mailbox to a local user, service or channel-specific external authorization.
- **Reply address** identifies one notification recipient and the message whose discussion receives replies.
- **Inbound email** carries the sender, destination, subject, body alternatives, files and image references. Its temporary original has a separate lifetime from the resulting post.
- **Delivery record** describes the attempted route, resolved participants, time and outcome, including recovery or feedback.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 30 days of Cloud launch, at least three design partners each enable a channel and receive an attributed email post.
- **SC-002**: During that month, at least 98% of distinct, correctly addressed, authorized emails within published limits appear exactly once under the correct author in the intended topic within 24 hours. Count processing failures as misses and report fallback deliveries separately.
- **SC-003**: In partner acceptance tests, every supported file downloads with identical contents and every available permitted image has the same preview availability as an in-app upload.
- **SC-004**: Across all acceptance cases, zero unauthorized posts or private destination disclosures occur. Every failed delivery has a recorded outcome.
- **SC-005**: At least one participant at each pilot organization completes a post and a reply without assistance and confirms that both author and discussion are clear.

## Assumptions

- The explicit address format takes precedence over the friendly alias in the example. Cloud pilots are Acme Freight, Helioscale and Larksfield Capital, followed by self-hosted availability in Server 15.0. Both controls default off.
- The receiving address must establish organization context independently of From. Shared hosts need unambiguous routing even for fallback. The same mailbox in another organization has no bearing on attribution.
- Delivery alone cannot establish authorship. This specification tightens the PRD by requiring trusted mailbox verification for attribution and feedback, approved access for internal image sources and bounded quotations. External participation assumes a separately authorized, revocable guest-equivalent identity.
- The review channel is restricted to intended reviewers and authorized contributors. Successful recovery replaces a failure bounce. Unknown senders cannot use recovery to bypass posting rules.
- Older replies remain valid while their context and authorization remain valid. For grouped notifications the last included message supplies context. No additional notifications are sent to create reply opportunities.
- Operations depend on configured inbound mail, sender verification, rate limits, upload and image services, and return mail. Seven days runs from receipt and applies only to troubleshooting copies. The 24-hour measurement window and 500-character excerpt are proposed defaults.
