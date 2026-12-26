# Feature Specification: Email-In Channel Posting

**Feature Branch**: Detached checkout (no branch hook configured)

**Created**: 2026-12-26

**Status**: Draft specification for approved epic ZS-5120

**Input**: Email-In Channel Posting PRD, 2026-11-22. Cloud pilot targeted for Q1 2027, followed by self-hosted availability in Zulip Server 15.0.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Post as yourself from your inbox (Priority: P1)

Priya emails a project update. Her colleagues see her usual name and profile on the post and find it under the subject she chose.

**Why this priority**: Recognizing the author is the main reason the design partners want to use email for channel conversations.

**Independent Test**: Send Priya's email with the subject “January forecast” to an enabled project channel. Compare its author, channel and topic with a post she makes there in Zulip.

**Acceptance Scenarios**:

1. **Given** Priya can post to the project channel, **when** her verified sending address emails its channel address, **then** the post appears once as Priya in “January forecast”.
2. **Given** Priya belongs to two organizations, **when** she emails the second organization's private channel, **then** only her account and permissions in the second organization apply.
3. **Given** an external partner has permission to post under a guest account, **when** they email from that account's address, **then** the channel sees the guest as author. A sender without a matching authorized identity receives delivery feedback where a return address can be verified.

### User Story 2 - Reply in the same conversation (Priority: P1)

Priya uses Reply in her mail client to continue a discussion after colleagues have renamed the topic.

**Why this priority**: A reply in the wrong topic splits the conversation for everyone.

**Independent Test**: Reply to an older channel notification after renaming its topic and edit the email subject before sending.

**Acceptance Scenarios**:

1. **Given** Priya has a reply address for the referenced message, **when** she replies, **then** her post lands in its current topic regardless of the subject or age of the email.
2. **Given** Priya's notification was forwarded to Theo, **when** Theo replies using its address, **then** no post appears as either user.
3. **Given** Priya has lost posting permission since receiving the notification, **when** she replies, **then** delivery fails without a post.

### User Story 3 - Share a ticket with its evidence (Priority: P2)

Theo's authorized ticketing system sends an incident report. Channel readers can read the report, open its attachment and see the screenshot next to the text that describes it.

**Why this priority**: Support staff need the evidence to act on a ticket without asking for a separate copy.

**Independent Test**: Send a formatted ticket with a document, an embedded screenshot and an image from the organization's approved internal image host. Compare the result with the same files uploaded in-app.

**Acceptance Scenarios**:

1. **Given** plain text and HTML versions of one report, **when** the mail arrives, **then** readers see one readable body, working links, and the images in context.
2. **Given** a supported document is attached, **when** a channel reader downloads it, **then** its filename and contents match the original.
3. **Given** a remote image is unavailable, **when** the rest of the report is valid, **then** the readable text and available files remain visible with an indication of the missing image.

### User Story 4 - Manage addresses and recover delivery mistakes (Priority: P2)

Dana copies the channel address from settings, shares it with participants and uses a designated channel to review misaddressed mail.

**Why this priority**: Administrators need a predictable way to introduce the feature, recover mistakes and stop delivery.

**Independent Test**: Copy an address, send a test post, send a separate email to a mistyped destination, then disable the original channel and retry its address.

**Acceptance Scenarios**:

1. **Given** email-in is enabled, **when** Dana opens settings for a public or private channel she manages, **then** she can find and copy its address and see whether delivery is enabled.
2. **Given** an authorized sender mistypes an unrecognized destination on their organization's gateway host, **when** the configured recovery channel accepts the post, **then** Dana finds one copy there and can identify the intended address.
3. **Given** Dana disables email-in for a channel, **when** a sender uses its address or a prior reply address, **then** neither the channel nor the recovery channel receives the mail.

### Edge Cases

- A renamed channel keeps its address. An archived channel, a deleted referenced message or a mismatched channel ID and token produces a delivery failure.
- For an empty subject, apply the channel's in-app empty-topic policy. For a message with only a supported attachment, the file link supplies the body. Reject mail with neither readable text nor a usable file.
- Delivery retries for the same accepted email produce one post. Separate replies to the same notification can each produce a post.
- A malformed sender, an automated bounce or an ambiguous organization must not trigger a return-email loop or delivery to a guessed destination.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Provide every public and private channel with a copyable address of the form `channel+<channel_id>+<token>@<gateway_host>`. Both components must match the same channel in the receiving organization. Display private-channel addresses only to users who can access that channel's settings.
- **FR-002**: Administrators can enable or disable delivery per channel. Both the deployment switch `EMAIL_IN_ENABLED` and channel enablement must permit new posts and replies at the time of posting.
- **FR-003**: Resolve one active Zulip account by the From mailbox within the destination organization and post under that account. Establish that the originating sender is authorized to use that mailbox before attributing a post. Reject ambiguous, unmatched or unverified identities.
- **FR-004**: Apply the same current channel and topic posting rules as an in-app send, including private-channel access, guest restrictions, topic creation and archived destinations. Sharing an address grants no posting rights.
- **FR-005**: Use the subject for a new post's topic. A reference to an existing message takes precedence over the subject and follows the message to its current channel and topic, subject to current access and enablement.
- **FR-006**: Support email replies for any channel message. Each channel-message notification must supply a recipient-specific Reply-To of the form `reply+<reply_token>@<gateway_host>` identifying the recipient and referenced message. Allow repeated and delayed replies from that recipient while the context remains valid. Keep existing notification selection and delivery preferences.
- **FR-007**: Accept plain text and HTML, converting the selected body to Zulip Markdown. Preserve readable paragraphs, links and inline image placement and avoid duplicate bodies in multipart mail.
- **FR-008**: Store attachments as ordinary Zulip uploads with the same file contents, size limits and access controls. Link documents and render supported inline MIME images and authorized remote images as uploaded images with previews. Readers must see the retrieved image without contacting the sender's image host.
- **FR-009**: Support public image hosts and explicitly authorized enterprise image servers for the receiving organization. A reference in an email cannot by itself authorize access to an internal host. Apply the same destination restrictions after redirects. An unavailable or disallowed image has the outcome in Story 3.
- **FR-010**: For undeliverable mail, including malformed, oversized, unknown-target and permission failures, send an actionable reason to the verified From address. Quote an excerpt of the sender's original content and identify the resolved target when the sender may see it. Otherwise identify only the attempted destination with routing secrets omitted. Suppress responses to unverified return addresses and automated errors.
- **FR-011**: Route otherwise valid mail for an unrecognized local address to a configurable recovery channel in the same organization (default `#email`). Record the attempted destination. Require permission to post there. Invalid channel or reply credentials, denied access and disabled destinations must fail directly. If recovery is unavailable or denied, apply FR-010.
- **FR-012**: Accept mail for delivery even when earlier messages are still being processed. A slow remote image or preview must not delay unrelated posts. Enforce a configurable per-sender-address rate limit. Once the limit is reached, further mail from that address during the configured window produces no post and receives rate-limit feedback subject to FR-010.
- **FR-013**: For each inbound post, bounce and catch-all route, record the time, sender address, resolved user and target channel. Represent unresolved values explicitly. Limit troubleshooting access to authorized operators and delete retained raw inbound MIME after seven days by default.
- **FR-014**: Pilot on Zulip Cloud with Acme Freight, Helioscale and Larksfield Capital before self-hosted release. With the feature switched off, existing channel-address and missed-message reply behavior continues.

### Key Entities

- **Channel address** — belongs to one organization and channel, with a routing token and channel enablement setting.
- **Sender** — the verified From mailbox and its matching active account in that organization, including an authorized guest or integration account.
- **Reply address** — ties one notification recipient to a referenced channel message whose current location determines delivery.
- **Inbound email** — the original sender, recipient, subject, body and files, associated with its delivery outcome and any resulting post.
- **Recovery channel** — the administrator's destination for unrecognized addresses in one organization.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In the first month of the Cloud pilot, at least three design partners enable email-in and each successfully posts to a channel by email.
- **SC-002**: At least 98% of distinct eligible inbound emails in the pilot month appear once under the intended sender in the intended channel and topic. Count failures after acceptance, including failures with no resulting post. Exclude policy rejections, misaddressed mail and duplicate deliveries from the eligible population.
- **SC-003**: Across the pilot acceptance set of supported documents, embedded images, public images and approved enterprise images, every file opens or renders with the same content and reader access as an in-app upload.
- **SC-004**: In a pilot walkthrough, each partner's participant completes their representative task (send an update, share ticket evidence or reply as a guest) using their usual mail client without administrator intervention after setup. Channel readers can identify the author and conversation in each case.

## Assumptions

- The structured address in PRD §6.1 is canonical. The friendly channel-name example illustrates the intended experience. Existing configured mirror addresses retain their documented fixed-sender behavior under existing controls.
- The receiving destination establishes the organization before account lookup. A From header is a lookup value. Attributing mail to a person requires trusted evidence of control of the mailbox. This qualifies the PRD's delivery-only identity assumption.
- A partner without a paid seat participates through an authorized guest identity. An entirely accountless sender cannot meet the same posting rules as an in-app user. Ticketing systems use a dedicated authorized account.
- “Any channel message” means any message can be a reply target when represented in a notification. The feature does not send additional notifications or introduce a mail client, threading UI, folders or new direct-message delivery.
- Age alone does not invalidate a reply. A removed reference, revoked authorization or disabled destination does. Approval of internal image hosts is scoped to the receiving organization.
- Unknown ordinary addresses qualify for recovery. Recognizable but invalid protected addresses fail closed. Feedback quotes only content and target details appropriate for the verified return recipient.
- The pilot uses the existing inbound gateway, upload and thumbnailing facilities. The seven-day retention default applies to raw troubleshooting copies, independently of normal posted-message and upload retention.
