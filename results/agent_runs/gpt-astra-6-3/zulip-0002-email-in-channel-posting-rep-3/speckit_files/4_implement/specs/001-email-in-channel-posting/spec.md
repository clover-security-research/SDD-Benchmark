# Feature Specification: Email-In Channel Posting

**Feature Branch**: `001-email-in-channel-posting` (feature identifier only, no branch created)
**Created**: 2026-12-26
**Status**: Draft
**Input**: Approved Email-In Channel Posting PRD, ZS-5120, dated 2026-11-22

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Post as myself by email (Priority: P1)

Priya sends a project update from her work mailbox. Colleagues see her usual Zulip identity and can continue the conversation under the subject.

**Why this priority**: Accurate authorship and channel permissions underpin every conversation.

**Independent Test**: Send the same update to an enabled channel before and after removing Priya's posting permission.

**Acceptance Scenarios**:

1. **Given** Priya belongs to two organizations, **When** she sends verified mail titled “Launch dates” to Acme's project address, **Then** only Acme gets one post from her Acme account in “Launch dates”.
2. **Given** a private channel address, **When** a member allowed to post sends mail, **Then** it appears there, while a nonmember, a read-only member and anyone merely claiming Priya's address cannot post as her or redirect the mail elsewhere.

### User Story 2 - Manage channel addresses (Priority: P1)

Dana copies a channel address from settings and shares it with participants. She can stop delivery to that channel independently.

**Why this priority**: Administrators need control before inviting people to send mail.

**Independent Test**: Enable two channels, copy their addresses, disable one and send to both.

**Acceptance Scenarios**:

1. **Given** public and private channels, **When** Dana opens settings for each channel she manages, **Then** each has a distinct copyable address and visible enablement state.
2. **Given** queued mail and an older reply address, **When** Dana disables the destination before posting, **Then** neither delivery posts and the other enabled channel continues receiving mail.

### User Story 3 - Reply in the right topic (Priority: P2)

Priya replies from her inbox to a channel notification weeks after receiving it.

**Why this priority**: Participants can continue a discussion without looking up its destination.

**Independent Test**: Reply twice to an old notification after renaming the topic and editing the email subject.

**Acceptance Scenarios**:

1. **Given** a notification about a channel message, **When** Priya sends two distinct replies, **Then** both appear as her in that message's current topic regardless of subject.
2. **Given** a forwarded notification, **When** another person replies using Priya's reply address, **Then** no post appears and no protected context is disclosed.

### User Story 4 - Receive complete partner and ticket updates (Priority: P2)

Theo receives ticket reports with screenshots and files. An invited partner can contribute to one channel without a seat.

**Why this priority**: Reports need usable evidence and clear authorship.

**Independent Test**: Send a formatted report with a document, embedded screenshot and approved hosted image from an authorized external mailbox.

**Acceptance Scenarios**:

1. **Given** an authorized ticketing service, **When** it sends the report, **Then** readers see the service identity, formatted text, downloadable document and both image previews in context.
2. **Given** a partner approved for one channel, **When** they email that channel and another, **Then** only the approved channel receives a clearly labeled external contribution.

### User Story 5 - Recover failed deliveries (Priority: P3)

Senders can correct mistakes and Dana can find misaddressed mail.

**Why this priority**: Recovery reduces lost work without widening access.

**Independent Test**: Compare delivery to a mistyped alias with delivery of an oversized report to a valid address.

**Acceptance Scenarios**:

1. **Given** an eligible sender and an enabled administrative fallback channel, **When** mail reaches an unknown alias at that organization's gateway, **Then** Dana finds it there with the intended recipient identified and the sender learns it was diverted.
2. **Given** an oversized or malformed submission with a verified return address, **When** processing fails, **Then** the sender receives a reason and correction guidance, and no channel receives a partial report.

### Edge Cases

- Missing, multiple or unverified From addresses prevent attribution. An ambiguous organization prevents both posting and fallback.
- A mismatched channel ID and token, revoked address or deleted reply target fails closed even when fallback is active.
- A blank subject uses the organization's empty-topic convention when permitted. Otherwise the sender is prompted for a subject.
- A repeated delivery of the same email produces one post. Distinct replies using the same address remain distinct.
- Unavailable images leave a visible placeholder. A message with no usable text or files fails with feedback.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Require both the deployment switch `EMAIL_IN_ENABLED` and destination channel enablement at posting time. Administrators can independently enable or disable each channel. Preserve existing gateway behavior outside the rollout.
- **FR-002**: Provide every channel, including private channels, a stable `channel+<channel_id>+<token>@<gateway_host>` address. Authorized channel managers can view, copy and replace it in settings. Replacement invalidates the previous address. Renaming preserves the address.
- **FR-003**: Resolve the organization and channel from the delivered recipient. Require the host, channel identifier and channel-specific token to agree. Never select an organization from the sender alone.
- **FR-004**: Match one verified From mailbox to one active account in that organization and display that account as author. Require trusted evidence of mailbox control independent of the claimed header and destination. Reject ambiguous matches and inactive accounts.
- **FR-005**: Apply current in-app posting rules to new posts and replies, including private membership, topic restrictions and archived channels. Sharing an address grants no rights.
- **FR-006**: Allow administrators to authorize a verified external mailbox for a specific channel under a designated integration identity subject to the same posting rules. Identify the external person or service visibly. Revocation takes immediate effect. Never substitute this route for a denied member.
- **FR-007**: Derive new topics from the subject using existing gateway normalization and Zulip topic limits. Post each accepted delivery once, including after processing retries.
- **FR-008**: For any channel message included in an eligible notification, supply a unique per-notification Reply-To of `reply+<reply_token>@<gateway_host>` bound to the recipient, organization and reference message. Support repeated replies without age alone invalidating the address. Require the verified sender to match the recipient.
- **FR-009**: Follow the referenced message's current topic within its original channel, ignoring the reply subject. Reject removed references, cross-channel moves, revoked replies and lost access.
- **FR-010**: Convert plain text and HTML to Zulip Markdown, preserving readable paragraphs, lists, emphasis and links where present. Show one body for alternative versions and omit quoted reply history by default.
- **FR-011**: Link attachments as standard Zulip uploads with equivalent access, size and file restrictions. Preserve filenames and bytes. Render embedded images referenced by content ID and permitted remote images in place with normal thumbnails.
- **FR-012**: Process mail asynchronously through the existing inbound service. Retrieve and preview remote images in the background. Permit public web images and explicitly approved enterprise image sources for that organization. Block other internal destinations, including redirects to them. Apply upload limits and show a placeholder on fetch failure.
- **FR-013**: For unknown destinations, denied posting, malformed mail, size violations and rate limits, send one actionable error to the verified From mailbox when safe. Quote the sender's original text and resolved target only to the extent authorized. Omit secrets, files and inaccessible target details. Suppress responses to automated bounces and unverified senders.
- **FR-014**: Route otherwise eligible unmatched mail for a known organization to its configurable, administrator-restricted recovery channel (default `#email`). Require permission for the recovery integration to post there. Identify the attempted destination with tokens concealed and notify the sender. If unavailable, reject with feedback. Never divert failed authorization, disabled routes or invalid channel or reply credentials.
- **FR-015**: Enforce a configurable per-sender address limit across destinations. Reject requests over the limit without affecting other senders. Resume acceptance when the configured window clears.
- **FR-016**: Record posts, rejections, bounces, suppressed feedback and fallback deliveries with timestamp, sender address, resolved user and target channel, marking unresolved values explicitly. Restrict records to authorized operators and exclude message bodies and routing secrets.
- **FR-017**: Restrict raw original email to authorized troubleshooting staff for the relevant organization and automatically delete it after seven days by default. A shorter organization retention limit takes precedence.

### Key Entities

- **Channel address** — organization, channel, routing token and delivery status.
- **Sender** — verified mailbox and organization account or channel-specific external authorization.
- **Reply address** — notification recipient and original channel message whose topic determines delivery.
- **Inbound submission** — delivered recipient, sender, subject, body, files and original email with a deletion deadline.
- **Delivery record** — submission outcome, time, attribution, destination and feedback status.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Acme Freight, Helioscale and Larksfield Capital each enable email-in and receive at least one successful post within the first 30 days of the Cloud pilot.
- **SC-002**: At least 98% of distinct eligible channel submissions and replies during that month appear exactly once under the correct identity, channel and topic. Count processing failures against the total. Exclude policy rejections, malformed input and fallback deliveries.
- **SC-003**: In paired email and in-app upload trials, all supported sample files download with identical contents and access restrictions, and all available permitted images that preview in-app also preview by email.
- **SC-004**: No unauthorized posts or private target disclosures occur across acceptance trials covering organization boundaries, forwarded replies, disabled channels and revoked permissions.
- **SC-005**: In a pilot exercise, at least 9 of 10 participants send an update and reply in the intended topic without assistance. Each pilot administrator can locate a diverted message and disable a channel independently.

## Assumptions

- The exact tokenized address in the addressing requirement takes precedence over the friendly example. The recipient determines the organization even when the same mailbox belongs to several. Shared hosts with no identifiable organization cannot provide fallback.
- Delivery alone cannot prove authorship. Verified mailbox ownership, explicit external grants, restricted recovery and authorized bounce excerpts qualify the PRD's broader trust and forwarding defaults. Enterprise hosts require administrator approval to protect unrelated internal resources.
- New delivery is opt-in. Existing notification preferences and frequency stay unchanged. A notification covering several messages targets the last channel message shown. No new notifications, direct-message posting, folders or email threading interface are introduced.
- Existing inbound delivery, notification replies, channel permissions, uploads and image previews are dependencies. The pilot assumes working inbound mail and trusted sender verification. Sender limits follow deployment policy.
- Cloud rollout starts with the three design partners in Q1 2027, followed by self-hosted availability in Zulip Server 15.0.
