# Feature Specification: Email-In Channel Posting

**Feature Branch**: Detached checkout

**Created**: 2026-12-25

**Status**: Draft

**Input**: Approved PRD ZS-5120, Email-In Channel Posting, dated 2026-11-22. Target releases are Zulip Cloud in Q1 2027 and Zulip Server 15.0.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Post as yourself by email (Priority: P1)

Priya emails the project channel with the subject “Launch date”. Her colleagues see her name beside the message and can continue the conversation in the Launch date topic.

**Why this priority**: Participants need to know who said what, and channel owners need the same posting controls across email and Zulip.

**Independent Test**: Send to an enabled private channel from Priya’s verified mailbox, then repeat after removing her access.

**Acceptance Scenarios**:

1. **Given** Priya can start a topic in the channel, **when** her email arrives, **then** the channel shows one message under her account in the subject’s topic.
2. **Given** Priya has lost access, **when** she sends to the saved address, **then** no message appears in any channel and she receives delivery feedback.
3. **Given** two organizations have an account with the same email, **when** Priya emails one organization, **then** only that organization’s account and permissions apply.

### User Story 2 - Reply from a notification (Priority: P1)

Priya replies from her inbox to a project update, even weeks later.

**Why this priority**: Email participation includes continuing an existing discussion without having to find its address or reproduce its topic name.

**Independent Test**: Reply to an older channel notification after renaming its topic and edit the email subject.

**Acceptance Scenarios**:

1. **Given** Priya still has permission, **when** her reply arrives, **then** it appears under her account in the referenced message’s current topic.
2. **Given** a colleague received a forwarded copy of the notification, **when** the colleague replies, **then** no post appears under either identity.

### User Story 3 - Share a ticket with its evidence (Priority: P2)

Theo’s ticketing system sends a formatted report, a log attachment and a screenshot. Readers can inspect all three in Zulip.

**Why this priority**: The report loses diagnostic value if readers cannot see the evidence.

**Independent Test**: Deliver a multipart ticket from an authorized service account and compare its files and image previews with the same files uploaded in-app.

**Acceptance Scenarios**:

1. **Given** plain text and HTML alternatives, an attached log and an embedded screenshot, **when** the ticket posts, **then** readers see one body, a downloadable intact log and the screenshot in its intended position.
2. **Given** an image from a company image service approved for channel sharing, **when** its preview is available, **then** readers can view it under normal upload access rules. An unavailable image leaves the report readable.

### User Story 4 - Manage addresses and delivery errors (Priority: P2)

Dana shares a channel address, disables it when the project ends, and reviews misaddressed mail in the organization’s designated channel.

**Why this priority**: Administrators need control over where messages can appear and enough information to resolve delivery problems.

**Independent Test**: Copy an address from channel settings, deliver mail before and after disabling it, and send a separate message to a mistyped mailbox.

**Acceptance Scenarios**:

1. **Given** an enabled channel, **when** Dana copies its address and the channel is renamed, **then** authorized senders can still use the copied address.
2. **Given** Dana disables email-in, **when** queued mail or a reply arrives for that channel, **then** neither is posted or redirected.
3. **Given** a verified sender who can post in the configured catch-all, **when** their mail names an unknown mailbox in that organization, **then** the administrator finds it in the catch-all and the sender learns where it went.

### Edge Cases

- A missing subject follows the channel’s in-app empty-topic policy. A sender permitted to reply but forbidden to start topics can only post where the same in-app action succeeds.
- Deleted messages, archived channels, invalid routing tokens and ambiguous recipients produce a delivery failure. These failures never redirect the original content.
- A failed image preview leaves a descriptive placeholder. An attachment exceeding upload limits fails the submission with feedback so readers cannot mistake a partial ticket for a complete one.
- Duplicate delivery of the same submission creates at most one post. Delivery reports and automated bounces cannot start a feedback loop.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Every channel, including private channels, MUST have a shareable address of the form `channel+<channel_id>+<token>@<gateway_host>`. Settings MUST expose it to channel members authorized to view the address and let channel administrators enable or disable delivery. Channel, token and organization MUST agree.
- **FR-002** Posting MUST require both `EMAIL_IN_ENABLED` and enablement for the destination channel. The gateway MUST check both at posting time.
- **FR-003** A post MUST appear as the active account matching the verified From mailbox in the recipient organization. The delivery service MUST establish that the sender controls that mailbox. An unverified, missing, ambiguous or unmatched From address MUST produce no post.
- **FR-004** New mail MUST use the subject to select its topic. Every posting decision, including replies and catch-all delivery, MUST apply the account’s current in-app permissions for the destination channel and topic.
- **FR-005** Every notification referencing a channel message MUST carry a per-notification Reply-To of the form `reply+<reply_token>@<gateway_host>` bound to the recipient, organization and referenced message. Replies MUST follow the message to its current topic regardless of subject edits or notification age, while its destination, authorization and token remain valid.
- **FR-006** Readers MUST receive a single Zulip Markdown body preserving readable paragraphs, lists and links from supported HTML or plain text. Supported attachments MUST retain their contents and filenames and follow ordinary upload size and access rules.
- **FR-007** Embedded images referenced by content ID and permitted remote images MUST appear inline with the same thumbnail behavior as equivalent uploads. Enterprise-hosted images MUST be supported where the organization explicitly authorizes the source and its content for channel sharing. Sender-supplied references alone cannot authorize access to private services.
- **FR-008** For unknown destinations, denied posts, oversize mail and malformed content, the gateway MUST explain the failure to the verified From mailbox. Feedback MUST quote a bounded excerpt of the sender’s original text and identify the resolved target only to a sender entitled to see it. Unverified mail receives no emailed copy. Failures MUST be available for operator review.
- **FR-009** Unrecognized mailboxes on an identified organization’s gateway host MUST route to its configurable catch-all (default `#email`) only if sender, destination and access checks succeed. A recognized channel or reply address that fails validation MUST fail closed. An unavailable catch-all or ambiguous organization MUST result in a delivery failure.
- **FR-010** Mail MUST enter through the existing queued inbound delivery service. Image retrieval and thumbnailing MUST run asynchronously so unavailable previews do not hold up the post. A per-sender address limit MUST reject excess mail with a recorded rate-limit outcome.
- **FR-011** Authorized operators MUST be able to trace posts, bounces, suppressed feedback and catch-all routes by timestamp, sender address, resolved account and destination, with unresolved values identified. Raw mail retained for troubleshooting MUST expire after seven days by default.
- **FR-012** Rollout MUST support selective activation for the three Cloud design partners before self-hosted availability. Existing notification selection and existing direct-message reply behavior MUST be preserved.

### Key Entities

- **Channel address** identifies one organization and channel and carries its routing token. Its enablement controls delivery.
- **Sender account** represents the person, guest or ticketing service whose verified mailbox and current permissions govern the post.
- **Notification reply address** associates an intended recipient with the original channel message across topic renames.
- **Inbound submission** carries the sender, recipient, subject, body and files. Its delivery outcome records where it went or why it failed.
- **Catch-all channel** is the organization’s designated destination for eligible misaddressed mail.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least three Cloud design partners each enable email-in and successfully post by email within the first month of rollout.
- **SC-002** At least 98% of distinct eligible submissions in that month appear once under the correct account in the intended channel and topic. Count processing failures against the target. Measure intentional policy rejections and catch-all deliveries separately.
- **SC-003** In a comparison covering supported attachments, embedded and remote images, every file downloadable or previewable after an in-app upload has the same contents and corresponding display or download behavior after email delivery.
- **SC-004** In pilot acceptance tests, a member can start a topic and reply to a renamed topic using only their mail client. Every unauthorized sender, revoked membership and disabled-channel case produces zero posts.
- **SC-005** In delivery tests covering each failure and catch-all outcome, operators can identify the disposition of every submission and every verified sender receives the permitted feedback without disclosure of private destinations.

## Assumptions

- The explicit channel-ID address in the addressing requirement takes precedence over the friendly alias in Priya’s example. Legacy mirror addresses retain existing behavior outside the new mode. New channels require explicit email-in activation.
- Delivery to an organization identifies where to look up an account. Attribution requires independent evidence for the specific From mailbox. A ticketing integration uses an authorized service account. A partner can use an existing guest identity with channel access. Seatless posting by an unidentified partner would require a separate identity and permission model and is outside this release.
- Replying to “any message” means every channel message included in an existing email notification is eligible. Notification frequency and recipient selection stay as configured. A notification covering several messages uses the context of the message it invites the user to reply to. The release adds no mail client UI or new direct-message entry point.
- An approved enterprise image source is configured by the receiving organization. Arbitrary private-network retrieval, including through redirects, is outside the supported sharing model.
- Only verified senders receive bounces. The excerpt is limited to the first 200 characters of sender-authored plain text, excluding quoted history, attachments and routing tokens. When no target can be disclosed, feedback describes the addressing problem generically.
- The catch-all is intended for administrative review. Organizations enabling it choose its membership and tell senders that unrecognized mailboxes can route there. Default raw-mail retention is seven days from receipt with access limited to authorized troubleshooting staff.
- Delivery depends on the existing inbound gateway, account directory, channel posting policies, upload and thumbnail services, and channel notification emails.
