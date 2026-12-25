# Feature Specification: Email-In Channel Posting (Inbound Mail Gateway)

**Feature Branch**: `001-email-in-channel-posting`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Email-In Channel Posting (Inbound Mail Gateway) — let people participate in Zulip channels by email: messages appear as the sending person, replies by email land in the right topic, attachments and images come through, and every channel has a clean shareable address."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Email a channel and appear as myself (Priority: P1)

Priya, a VP who lives in her inbox, sends an email to a channel's inbound address. Her message appears in that channel as her (her name and avatar), in a topic derived from the email subject, exactly as if she had posted in the app.

**Why this priority**: This is the defining new capability and the main ask of all design partners. Without it the feature offers nothing beyond today's gateway.

**Independent Test**: Send an email from a mailbox whose address belongs to an active member of the realm to that channel's inbound address, with the message passing sender authentication. Verify the message appears in the channel attributed to that member, in a topic matching the subject.

**Acceptance Scenarios**:

1. **Given** an active member who is allowed to post in a channel with email-in enabled, **When** they send an authenticated email to the channel's inbound address, **Then** the message appears in the channel attributed to them, in a topic derived from the subject.
2. **Given** the same member and a channel where they lack permission to post (for example an announcement-only channel), **When** they email the channel, **Then** nothing is posted and they receive an error email explaining that they cannot post there.
3. **Given** an email whose `From` address matches a member but which fails sender authentication, **When** it arrives at the channel address, **Then** it is not posted as that member (see FR-006).
4. **Given** an email with an empty subject, **When** it is posted, **Then** it lands in the channel's standard "no topic" topic.
5. **Given** a channel with email-in disabled, **When** anyone emails its address, **Then** nothing is posted.

---

### User Story 2 - Reply by email to any channel message (Priority: P1)

Priya receives a Zulip notification email about a message in a channel. She replies from her mail client and her reply appears in that message's topic, as her. This works for any notification, including older ones in a long thread.

**Why this priority**: Two-way email is the second core ask and is what makes participating by email practical day to day.

**Independent Test**: Trigger a notification email to a user, reply to it from that user's mailbox, and verify the reply appears as that user in the original message's topic.

**Acceptance Scenarios**:

1. **Given** a notification email for a channel message, **When** the recipient replies from the address the notification was sent to, **Then** the reply is posted as that user in the same channel and topic.
2. **Given** a notification received several days earlier in a long thread, **When** the recipient replies to it, **Then** the reply is posted in that message's topic (within the reply address lifetime).
3. **Given** a reply address that is expired, invalid, or belongs to a different user than the authenticated sender, **When** a reply arrives, **Then** it is not posted and the sender gets an error email that does not reveal message content.
4. **Given** the replying user has since been deactivated or lost access to the channel, **When** they reply, **Then** nothing is posted.
5. **Given** an automated reply (out-of-office or other auto-submitted mail), **When** it arrives at a reply address, **Then** it is dropped silently with no bounce.

---

### User Story 3 - Attachments and images come through (Priority: P2)

Theo's ticketing system emails updates into a channel. The post contains the converted body text, attached files linked in the message, and images that render inline like any uploaded image.

**Why this priority**: Fidelity is what makes posts from ticketing and business email useful, but plain text posting delivers value without it.

**Independent Test**: Email a channel a message with an HTML body, a PDF attachment, an embedded inline image, and a link to a publicly hosted image. Verify the message shows converted text, a linked file, and rendered images.

**Acceptance Scenarios**:

1. **Given** an email with plain-text and HTML parts, **When** it is posted, **Then** the message body is readable Zulip-formatted text, preferring the HTML content when it carries more structure.
2. **Given** an email with file attachments within size limits, **When** it is posted, **Then** each attachment is stored as it would be if uploaded in the app and linked in the message, subject to the same size and storage limits as in-app uploads.
3. **Given** an email with an embedded inline image, **When** it is posted, **Then** the image displays inline with a thumbnail like an in-app image upload.
4. **Given** an email referencing an image at a publicly reachable web address, **When** it is posted, **Then** the image is retrieved and displayed like an uploaded image.
5. **Given** an email referencing an image hosted at a private, internal, loopback, link-local, or cloud-metadata address, **When** it is posted, **Then** that address is never contacted and the image appears as a plain link or omitted (see FR-017).
6. **Given** an oversize attachment, **When** the email arrives, **Then** the sender is told which part was rejected and why.

---

### User Story 4 - Admins see, share, and control channel addresses (Priority: P2)

Dana, an admin, opens a channel's settings, sees its inbound address, copies it to share, and can disable email-in for that channel, or regenerate the address if it leaks.

**Why this priority**: Required for the feature to be discoverable and governable; without per-channel control the rollout is unsafe.

**Independent Test**: Open channel settings, confirm the address is shown and copyable, disable email-in and confirm mail to the address is no longer posted, then regenerate and confirm the old address stops working.

**Acceptance Scenarios**:

1. **Given** a channel with email-in enabled, **When** an authorized viewer opens its settings, **Then** the inbound address is shown and can be copied.
2. **Given** an admin disables email-in for a channel, **When** mail arrives at its address, **Then** nothing is posted.
3. **Given** an admin regenerates a channel's address, **When** mail arrives at the old address, **Then** it is rejected and the new address works.
4. **Given** a private channel, **When** a user who is not a member views its settings, **Then** the address is not visible to them.

---

### User Story 5 - Clear feedback when posting fails (Priority: P2)

When an email cannot be posted (unknown or disabled channel, permission denied, oversize, malformed), the sender gets an email explaining why, so they can correct and resend.

**Why this priority**: Prevents silent loss and support burden, but only matters once posting works.

**Independent Test**: Send emails that fail for each reason and confirm the appropriate sender receives a clear reason, with no sensitive leakage.

**Acceptance Scenarios**:

1. **Given** an authenticated sender whose permission is denied, **When** the post fails, **Then** a bounce goes to that sender stating the reason and quoting the sender's own message (truncated) so they can resend.
2. **Given** an email that fails sender authentication or whose sender is unknown, **When** it is rejected, **Then** no bounce containing message content or channel details is sent; at most a generic notice that carries neither.
3. **Given** mail addressed to a channel the sender cannot access, **When** it is rejected, **Then** the response does not confirm that the channel exists.
4. **Given** automated or bulk mail, **When** it fails, **Then** no bounce is sent, so that mail loops cannot occur.

---

### User Story 6 - Non-members and unmatched mail handled safely (Priority: P3)

An external partner without a Zulip seat can be allowed, per channel, to post by email. Mail that matches no channel address is not posted anywhere and is visible to admins only as an audit record.

**Why this priority**: Serves a stated persona and the "nothing is silently lost" goal, but it is the highest-risk area and lowest priority.

**Independent Test**: Enable external senders on one channel, send from an unknown address, and verify the post is clearly labeled as external. Send to an unmatched address and verify no channel post is created and an audit record exists.

**Acceptance Scenarios**:

1. **Given** a channel that an admin has explicitly opted in to accept external senders, **When** a sender with no account (or an unauthenticated one) emails its address, **Then** the post appears under the gateway identity with the original sender's address clearly shown as external.
2. **Given** a channel without that opt-in, **When** an unmatched sender emails it, **Then** nothing is posted.
3. **Given** mail to the gateway host that matches no channel or reply address, **When** it arrives, **Then** it is not posted to any channel, a generic rejection is returned at delivery time, and an audit record is written.

---

### Edge Cases

- Sender's address matches an account that is deactivated, a bot, or a guest with no access to the target channel: not posted as them.
- Same email address exists in several realms (Cloud): the realm is determined solely by the recipient address, so only that realm's account can match; no cross-realm ambiguity exists.
- Multiple inbound addresses in To/Cc: each valid channel address is processed independently; duplicates of one message are not posted twice.
- Message with an enormous body, thousands of attachments, or deeply nested MIME: rejected or truncated within defined limits.
- Forwarded messages, quoted reply history, and signatures: handled like the current gateway (quotes and footers stripped where possible).
- Same message delivered twice (retry): posted at most once.
- Address of a channel that was renamed, archived, or deleted: archived and deleted channels reject mail; rename does not affect the address.
- Gateway feature disabled server-wide: all inbound addresses are rejected and settings show no address.
- A sender mails faster than the rate limit: excess mail is rejected without being processed.
- Email using a spoofed `From` address that equals a member's address: see FR-006; must not be posted as that member.
- Image or attachment referencing a redirect that leads to an internal address: treated as an internal address.

## Requirements *(mandatory)*

### Functional Requirements

**Addressing**

- **FR-001**: Every channel with email-in enabled MUST have a unique, shareable inbound address containing the channel identifier and an unguessable per-channel routing token. The address MUST be shown in channel settings to users who are allowed to see it.
- **FR-002**: Routing tokens MUST be unguessable and MUST be revocable and regenerable by channel administrators; regenerating immediately invalidates the previous address.
- **FR-003**: Addresses MUST be available for private channels as well as public ones, but a routing token alone MUST NOT authorize posting (see FR-007), and the address MUST be visible in settings only to those who can see that channel's settings.
- **FR-004**: Notification emails MUST carry a reply address that encodes the recipient user and the message/topic context. Each reply address MUST be bound to one user and one notification.

**Sender attribution**

- **FR-005**: When an email to a channel address comes from a sender who is authenticated (FR-006) and whose address matches exactly one active, non-bot user in the channel's realm, the post MUST be attributed to that user.
- **FR-006**: The `From` header MUST NOT be trusted by itself as proof of identity. A message MUST be attributed to a user only if the gateway has evidence that the sending domain authorized the message (for example, sender-authentication checks passing and aligning with the `From` domain). Mail that fails or lacks such evidence MUST NOT be attributed to a real user.
- **FR-007**: Posting by email MUST apply the same permission checks as posting in the app to the resolved user, evaluated at delivery time: channel access, membership of private channels, posting policy, guest limits, and the user's active status. The routing token identifies the channel only; it never substitutes for the sender's own authorization.
- **FR-008**: The realm MUST be determined only from the recipient address; the `From` address is matched only inside that realm.

**Posting and replies**

- **FR-009**: The topic MUST be derived from the email subject, with reply and forward prefixes stripped; replies via reply address MUST use the referenced message's topic.
- **FR-010**: A reply address MUST post as the encoded user only if the authenticated sender matches that user, the address has not expired (default lifetime stated in Assumptions), the user is still active, and the user still has access to the target. Reply addresses MUST be invalidated when the user is deactivated.
- **FR-011**: Auto-submitted, bulk, or list mail MUST be dropped without posting or bouncing.
- **FR-012**: Duplicate deliveries of the same email MUST result in at most one post.

**Content fidelity**

- **FR-013**: Plain-text and HTML bodies MUST be converted to Zulip-formatted text, with quoted history and footers stripped as they are today.
- **FR-014**: Attachments MUST be stored with the same limits, quotas, and access rules as in-app uploads and linked in the posted message. The posted attachment's access MUST match the channel's audience.
- **FR-015**: Inline (embedded) images MUST be stored and displayed like in-app image uploads, including thumbnails.
- **FR-016**: Images referenced by web address MUST be retrieved and shown like uploaded images when the address is publicly reachable, using bounded size, time, and redirect limits and an image-only content check.
- **FR-017**: Retrieval of remote content MUST NOT contact private, internal, loopback, link-local, or cloud-metadata network addresses, including via redirects or name resolution that yields such addresses. The PRD's request to fetch images from "internal/enterprise image servers" is not supported; those images will not be fetched, and senders should embed them as inline images or attachments instead.
- **FR-018**: Remote retrieval and thumbnailing MUST run in the background so that posting is not blocked by slow or failing remote hosts, and a failed retrieval MUST NOT prevent the message from being posted.

**Errors and feedback**

- **FR-019**: If a message cannot be posted, an error email MUST be sent only to an authenticated sender, stating the reason in plain language.
- **FR-020**: Error emails to authenticated senders MAY quote the sender's own original message text (truncated to a bounded length) and the resolved target channel, but only when that sender is entitled to see that channel. Error emails MUST NOT confirm the existence of, or reveal the name of, channels the sender cannot access.
- **FR-021**: Unauthenticated or unmatched mail MUST NOT trigger an error email that contains message content or channel details. Bounces MUST NOT be sent for automated mail, and MUST be rate-limited per recipient to prevent use of the gateway for harassment or backscatter.

**Unmatched mail and external senders**

- **FR-022**: Mail that matches no known channel or reply address MUST NOT be posted to any channel. It MUST be rejected with a generic response and recorded in the audit log. The PRD's catch-all `#email` channel routing is not adopted, because it would let anyone on the internet inject content into an internal channel.
- **FR-023**: Each channel MUST support an admin-controlled, default-off option to accept posts from senders who have no account or cannot be authenticated. Such posts MUST appear under the gateway identity, with the sender's address clearly labeled as unverified external, and MUST NOT be attributed to any realm user.

**Controls, limits, and operations**

- **FR-024**: The feature MUST be controllable by a server-wide setting and by a per-channel setting, and both MUST default to off.
- **FR-025**: Inbound mail MUST be rate-limited per sending address and per realm; mail over the limit MUST be rejected without processing.
- **FR-026**: Inbound messages MUST be accepted by the existing email-mirror path and processed asynchronously.
- **FR-027**: Every inbound post, rejection, bounce, and unmatched-mail event MUST be logged with timestamp, sender address, resolved user (if any), target channel (if any), and outcome. Logs MUST NOT contain message bodies or routing/reply tokens in full.
- **FR-028**: Raw inbound messages kept for troubleshooting MUST be retained for no longer than 7 days, readable only by server operators, and deleted automatically afterward.

### Key Entities

- **Channel inbound address**: Identifies a channel as a mail destination. Attributes: channel, routing token, enabled state, external-sender opt-in. Regenerable.
- **Reply address**: A per-notification address tied to one user, one message, and its topic, with an expiry.
- **Inbound message**: A received email under processing: sender address, authentication result, resolved user, target, outcome.
- **Sender identity**: The mapping from an authenticated sender address to a realm user, with the "external / unverified" alternative.
- **Audit record**: Structured log entry for each post, rejection, bounce, or unmatched mail.
- **Remote image request**: A pending background retrieval for an image referenced by an email, with outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 3 design partners (Acme Freight, Helioscale, Larksfield Capital) have email-in active within the first month of rollout.
- **SC-002**: At least 98% of well-formed inbound emails from permitted, authenticated senders are posted successfully.
- **SC-003**: In acceptance testing, 100% of messages emailed by an authenticated member who has permission appear attributed to that member, and 0% of messages that fail sender authentication are attributed to any real user.
- **SC-004**: 100% of emails from senders lacking permission to post in-app are rejected, and the sender is informed within 5 minutes.
- **SC-005**: Attachments and inline images in a test set of typical business emails render as they would when uploaded in the app, with at least 95% of images displayed correctly.
- **SC-006**: In security testing, 0 requests are made to private, internal, loopback, link-local, or metadata network addresses from any image reference, including via redirects.
- **SC-007**: A user can find and copy a channel's address from its settings in under 30 seconds, and an admin can disable or regenerate it in under 1 minute.
- **SC-008**: A reply to a notification is posted in the correct topic in at least 99% of replies from the intended recipient within the reply address lifetime.
- **SC-009**: Messages posted by email appear within 1 minute of delivery to the gateway for at least 95% of messages without remote images.

## Assumptions

- Design decisions that deviate from the PRD, made for security reasons: (a) the `From` address is not treated as identity by itself, and sender authentication is required (PRD §6.2 stated it is taken as identity); (b) bounces quote content only to an authenticated sender entitled to see the target, and never leak channel existence (PRD §6.6); (c) unmatched mail is rejected and audited rather than routed to a default `#email` channel (PRD §6.7); (d) images on internal/private hosts are not fetched (PRD §6.5).
- The gateway deployment is able to obtain sender-authentication results for each incoming message, either from its own checks or from the upstream mail server. Where those are unavailable, mail is treated as unauthenticated.
- The "external partner" persona is served by the default-off external-sender opt-in (FR-023), not by giving them seats.
- Open question on `From` matching several accounts across realms is resolved by FR-008: the recipient address picks the realm. Multiple accounts matching in one realm are not possible because email addresses are unique per realm; where the realm hides emails, matching still uses the real address.
- Open question on raw MIME retention is resolved as 7 days (FR-028).
- Reply address default lifetime is 90 days, a balance between "reply at leisure to older notifications" and the risk of long-lived bearer addresses; adjustable by operators.
- Private channels receive addresses, but only existing members with posting permission can use them; membership changes take effect immediately.
- Out of scope: outbound notification changes, direct messages by email, full email-client features, and a mobile or web UI beyond channel settings.
- The feature builds on the existing email-mirror capabilities (message parsing, channel resolution, attachment handling, missed-message reply mechanism, thumbnailing worker, and rate limiting), and uses the same message size limits as the app.
- Existing channel email addresses already issued by the current gateway continue to work until a migration plan (decided in planning) retires them.
- Rollout follows the PRD: Zulip Cloud with three design partners first, then self-hosted in Zulip Server 15.0.
