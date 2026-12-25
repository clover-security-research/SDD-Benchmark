# Feature Specification: Email-In Channel Posting

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft specification for approved epic ZS-5120  
**Input**: Email-In Channel Posting PRD dated 2026-11-22. Target release is Zulip Cloud Q1 2027, followed by Zulip Server 15.0.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Participate as yourself (Priority: P1)

Priya emails a decision to a project channel. Colleagues see Priya as its author and can continue the discussion under the email subject.

**Why this priority**: Accurate authorship makes a shared channel address useful to multiple correspondents.

**Independent Test**: Have two members send from their respective mailboxes to the same enabled channel and inspect both posts.

**Acceptance Scenarios**:

1. **Given** both senders may post, **when** they email the channel with the same subject, **then** each message appears once under its own author in the same topic.
2. **Given** Priya belongs to two organizations, **when** she emails a private channel in one, **then** only her account and permissions in the destination organization apply.
3. **Given** an external partner has the address but lacks an eligible account, **when** they email the channel, **then** no post is created. A partner with a permitted guest account can participate entirely by email.

### User Story 2 - Manage channel addresses (Priority: P1)

Dana copies the channel address from settings and shares it with project participants. She can stop email posting when the project closes.

**Why this priority**: Admins need control over which channels receive mail before inviting participants.

**Independent Test**: Enable two channels, copy their addresses, disable one and deliver mail to both.

**Acceptance Scenarios**:

1. **Given** the gateway is enabled, **when** Dana opens settings for a public or private channel she manages, **then** she can enable email-in and copy that channel's distinct address.
2. **Given** Dana disables one channel, **when** mail arrives at either saved address, **then** only the still-enabled channel receives its post.

### User Story 3 - Reply from an inbox (Priority: P2)

Priya replies to a channel message notification days later. Colleagues see her reply in the conversation she read.

**Why this priority**: Email participation includes following up after others respond in Zulip.

**Independent Test**: Reply to an older notification after renaming its topic and editing the email subject.

**Acceptance Scenarios**:

1. **Given** Priya still has posting access, **when** she sends the reply, **then** it appears as Priya in the referenced message's current topic.
2. **Given** Priya forwarded her notification to another member, **when** that member replies using Priya's reply address, **then** neither member is credited with a new post.

### User Story 4 - Read a ticket update with its files (Priority: P2)

Theo's ticketing system sends a report with a PDF and a screenshot. Channel readers can read the report and inspect its evidence within Zulip.

**Why this priority**: Losing a file or its place in the text can change the meaning of a ticket update.

**Independent Test**: Send a ticket from its registered account with a PDF, an embedded screenshot and an image hosted by the partner.

**Acceptance Scenarios**:

1. **Given** the files meet normal upload limits, **when** a member reads the post, **then** the PDF opens with its original contents and both supported images display previews alongside their captions.
2. **Given** a referenced image is unavailable, **when** processing finishes, **then** the text and other accepted files remain readable and the missing image is indicated.

### User Story 5 - Recover misaddressed mail (Priority: P3)

Dana can find a mistyped delivery in the organization's designated channel. A sender whose delivery fails receives enough information to correct it.

**Why this priority**: Recovery matters once participants depend on email for routine work.

**Independent Test**: Send to an unassigned name, then send an oversized message to a valid channel.

**Acceptance Scenarios**:

1. **Given** the sender may post to the configured recovery channel, **when** they email an unassigned name on their organization's gateway, **then** Dana sees the message there and its delivery record identifies the fallback.
2. **Given** a verified sender submits an oversized message, **when** delivery fails, **then** they receive one explanation identifying the size limit, with a bounded excerpt and the target they may see.

### Edge Cases

- Recheck access at posting time if a sender leaves a private channel or a channel is archived while mail is waiting.
- Reject a structured channel or reply address with an invalid token. Never send its content to the recovery channel.
- Reject replies to deleted messages. For moved messages, require access to the original context and permission to post at the current destination.
- Treat a file-only email as content. Reject an empty body with no usable file. Apply the channel's normal topic policy when the subject is empty.
- Duplicate delivery of the same email to the same destination produces one post and one set of attachments.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Every public and private channel MUST have a distinct address of the form `channel+<channel_id>+<token>@<gateway_host>`. Channel settings MUST allow authorized participants to copy it and authorized administrators to enable or disable delivery. Renaming the channel MUST preserve its address.
- **FR-002**: Both the deployment switch `EMAIL_IN_ENABLED` and destination channel enablement MUST permit posting. Disabling either MUST stop direct deliveries and replies, including pending deliveries.
- **FR-003**: The recipient MUST resolve to one organization. Channel ID and routing token MUST match the same channel in that organization. A verified From mailbox MUST match exactly one active account there. Missing, ambiguous or unverified identities MUST produce no post.
- **FR-004**: Each post MUST appear under the resolved account and pass the same current channel access, posting and topic rules as an in-app post by that account. Knowing a channel address or reply address confers no additional permission.
- **FR-005**: Direct deliveries MUST use the email subject as the topic, following existing Zulip email subject normalization and topic limits. Retries MUST preserve a single delivery outcome per message and destination.
- **FR-006**: Every notification that references a channel message eligible for email-in MUST carry a per-notification `reply+<reply_token>@<gateway_host>` Reply-To bound to its intended user and referenced message. Replies MUST match that user and follow the message's current conversation regardless of the reply subject. Age alone MUST NOT invalidate a reply.
- **FR-007**: Plain text and HTML mail MUST produce readable Zulip Markdown. Alternative representations MUST yield one body. Paragraphs, supported emphasis, links and image placement in HTML MUST survive conversion where Zulip supports them.
- **FR-008**: Attachments and embedded image parts referenced by content ID MUST be available under normal upload limits, ownership and channel access rules. Supported remotely referenced images MUST receive the same previews as equivalent uploads. Enterprise-hosted images MUST be supported from explicitly authorized sources. An email alone MUST NOT authorize access to a private network destination, including after a redirect.
- **FR-009**: Unknown or disabled targets, malformed mail, size violations and permission failures MUST produce a reason for non-delivery. Feedback to a verified From mailbox MUST quote a bounded excerpt of sender-supplied text and identify the resolved target only when visible to that sender. Feedback MUST omit routing secrets and attachments. Where no verified return address exists, record the failure without mailing the claimed sender. Automatic failure notices MUST NOT trigger bounce loops.
- **FR-010**: Otherwise unrecognized recipient names on a uniquely identified organization's gateway MUST route to its configured recovery channel (default `#email`) under the original author's posting permissions. An unavailable or disabled recovery channel, denied access, or indeterminate organization MUST fail delivery. Failed addressed deliveries MUST NOT fall through to recovery.
- **FR-011**: The gateway MUST accept mail for queued processing and apply a configurable per-sender address limit. Exceeding the configured limit MUST prevent further posts from that sender during the limit window. Preview generation MUST be able to finish after the text becomes available.
- **FR-012**: Authorized operators MUST be able to trace each inbound post, rejection, bounce and fallback by timestamp, sender address, resolved user and target channel, indicating unknown values explicitly. Raw inbound mail retained for troubleshooting MUST be restricted to authorized operators and expire after seven days by default.
- **FR-013**: Rollout MUST support enabling the three Cloud design partners independently before self-hosted availability in 15.0. Existing channel address configurations and missed-message replies MUST retain their documented behavior outside the new address formats.

### Key Entities

- **Channel address** — identifies one organization and channel across renames. Its routing token distinguishes valid deliveries.
- **Sender account** — active member, guest or registered integration account whose verified mailbox and current permissions determine authorship.
- **Reply address** — connects a notification recipient to a particular channel message throughout its lifetime.
- **Inbound delivery** — the received email, its intended destination, imported content and eventual posting or failure outcome.
- **Recovery channel** — the organization's selected destination for mail sent to an unassigned name.
- **Delivery record** — operator-visible evidence of the routing decision and outcome, distinct from the temporarily retained original mail.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within the first month of the Cloud pilot, at least three design partners each enable a channel and successfully post by email.
- **SC-002**: At least 98% of eligible inbound deliveries during that month produce exactly one correctly attributed post in the intended conversation. Count distinct deliveries from authorized senders to enabled destinations within supported limits, including processing failures in the denominator.
- **SC-003**: Across the pilot acceptance set of supported attachments, embedded images and approved hosted images, 100% open or preview with the same contents and access restrictions as their in-app upload equivalents.
- **SC-004**: Each pilot partner can complete a send-and-reply exercise from an ordinary mail client without manual rerouting, topic correction or author correction.
- **SC-005**: In acceptance tests for private channels, revoked access, mismatched identities and forwarded notifications, zero unauthorized posts or disclosures of private target details occur.

## Assumptions

- The explicit tokenized address format governs the release. The friendly project-name address in the story illustrates intent. An organization must be identifiable from trusted delivery context before any account lookup or fallback.
- Attribution requires trustworthy evidence of control of the individual From mailbox. Delivery to a shared address, the displayed From field, or domain identity alone is insufficient. Ticketing systems use a registered integration identity. Seatless participation is limited to partners who can be represented by an authorized account under the organization's existing guest policy.
- “Any channel message” means any channel message represented in an existing notification, regardless of missed-message status. Reply-To is the only outbound notification change. Digest entries without a unique reply context, new notification subscriptions, email-client features and DM-by-email extensions are outside scope.
- Recovery applies only to an unassigned recipient name. A damaged targeted address or a denied private-channel post must fail privately. The sender's verified address is the only email feedback destination. A short plain-text excerpt suffices for troubleshooting.
- Enterprise image access requires organization-approved access to the specific image source. Unsupported or inaccessible remote images degrade individually. Existing inbound intake, upload and background thumbnailing facilities are dependencies.
- New email-in delivery starts disabled until explicitly enabled. The seven-day default applies to raw mail, including failed deliveries, independently of normal Zulip message retention.
