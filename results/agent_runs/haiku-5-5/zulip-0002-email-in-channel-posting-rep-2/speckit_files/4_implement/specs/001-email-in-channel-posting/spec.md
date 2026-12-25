# Feature Specification: Email-In Channel Posting

**Feature Branch**: `001-email-in-channel-posting` (feature directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Email-In Channel Posting (Inbound Mail Gateway). Targets Zulip Server 15.0 / Zulip Cloud Q1 2027; epic ZS-5120."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Post to a channel by email as myself (Priority: P1)

A person who prefers email (for example, a VP) sends an email to a channel's inbound address. The message appears in that channel attributed to the sender's own Zulip account, not to a generic gateway or bot identity, in a topic derived from the email subject.

**Why this priority**: This is the defining new capability of the feature and the reason design partners asked for it. Without attribution to the sender, the feature delivers only the existing bot-style mirror.

**Independent Test**: From a mailbox belonging to an existing realm user who may post to a channel, send an email with a subject and body to that channel's inbound address. Verify the message appears in the channel, authored by that user, in a topic matching the subject. Verify the same flow for a private channel the user belongs to.

**Acceptance Scenarios**:

1. **Given** a realm user who is allowed to post in a public channel, **When** they email the channel's inbound address from the email address registered to their account, **Then** the message appears in the channel authored by that user, in a topic derived from the email subject.
2. **Given** a realm user who is a member of a private channel, **When** they email that private channel's inbound address, **Then** the message appears in the private channel authored by that user.
3. **Given** an email whose subject is empty or consists only of reply or forward prefixes, **When** it is posted to a channel, **Then** the message is posted to a default topic name and is not rejected.
4. **Given** an email whose sender address matches no active user in the realm, **When** it is sent to a channel's inbound address, **Then** nothing is posted and the sender receives a bounce (see User Story 5).

---

### User Story 2 - Find and share each channel's inbound address (Priority: P1)

An administrator or channel member can see a channel's inbound email address in channel settings, copy it, and share it. An administrator can turn email-in off for an individual channel, after which mail sent to its address is not posted.

**Why this priority**: Users cannot use the feature without a discoverable address, and admins need control over which channels accept mail.

**Independent Test**: Open channel settings for a public and a private channel the user can see. Confirm an inbound address is displayed and can be copied. Disable email-in for one channel, send mail to its address, and confirm it is bounced and nothing is posted; re-enable and confirm posting works again.

**Acceptance Scenarios**:

1. **Given** a channel with email-in enabled, **When** a user opens its settings, **Then** the channel's inbound address is shown with a control to copy it.
2. **Given** a private channel, **When** a member opens its settings, **Then** the inbound address is shown to that member.
3. **Given** a channel with email-in disabled, **When** mail is sent to its previously valid address, **Then** nothing is posted and the sender receives a bounce stating that email posting is disabled for that channel.
4. **Given** an administrator who regenerates a channel's routing token, **When** mail is sent to the old address, **Then** nothing is posted and the sender receives a bounce stating the address is unknown.

---

### User Story 3 - Reply to any channel message by email (Priority: P2)

A user receives an email notification for a channel message, or otherwise has access to a channel message's reply address, and replies by email from any mail client. The reply is posted to the channel under the replying user's account, in the same topic as the message being replied to.

**Why this priority**: Two-way email for all messages is a stated design partner need, but it depends on the addressing and attribution in User Stories 1 and 2.

**Independent Test**: Trigger a notification email for a channel message in a topic, reply to it from a mail client, and verify the reply appears in that topic under the replying user. Repeat with a notification several days old within a long thread.

**Acceptance Scenarios**:

1. **Given** a notification email for a channel message in topic T, **When** the recipient replies from a mail client, **Then** the reply appears in the channel, topic T, authored by the recipient.
2. **Given** an older notification email from a long thread, **When** the recipient replies to it, **Then** the reply is still posted to the correct topic.
3. **Given** a reply address for a user who has since been deactivated or lost access to the channel, **When** the reply is sent, **Then** nothing is posted and the sender receives a bounce.
4. **Given** a channel message that was not part of a notification to the user, **When** the user wants to reply by email, **Then** the reply address for that message is available in a notification or in channel settings so the same reply flow applies.

---

### User Story 4 - Attachments and images come through (Priority: P2)

A ticketing system or person emails an update to a channel with attachments and images, some embedded inline and some referenced from the sender's own web servers, including servers inside the sender's corporate network. The posted message includes the attachments as downloadable files and the images render in the channel as they would for an uploaded image.

**Why this priority**: Fidelity is a stated design partner need (Helioscale's ticketing integration), and parity with in-app uploads is a success metric.

**Independent Test**: Send emails with (a) a PDF attachment, (b) an inline image attached as an embedded part, (c) an HTML body referencing a remote image on a public host, and (d) an HTML body referencing an image on a host the administrator has allowed for internal image retrieval. Verify each attachment is downloadable from the posted message and each image renders.

**Acceptance Scenarios**:

1. **Given** an email with a file attachment, **When** it is posted, **Then** the file is stored with the same access rules as an upload in that channel and linked from the message.
2. **Given** an HTML email with an embedded inline image, **When** it is posted, **Then** the image is shown in the message and is not left as a broken reference.
3. **Given** an HTML email referencing a remote image on a public web host, **When** it is posted, **Then** the image is fetched and shown in the message.
4. **Given** an HTML email referencing an image on an internal host that the administrator has allowed for image retrieval, **When** it is posted, **Then** the image is fetched and shown.
5. **Given** an HTML email referencing an image on an internal host that the administrator has not allowed, or on a host that is a loopback, link-local, or cloud metadata address, **When** it is posted, **Then** the message is posted with a visible placeholder in place of that image and the image is not fetched.
6. **Given** an email whose plain-text and HTML bodies both exist, **When** it is posted, **Then** the message body is taken from the HTML body converted to Zulip Markdown, falling back to the plain-text body when no HTML body exists.

---

### User Story 5 - Get a bounce that explains a failed email (Priority: P2)

When an email cannot be posted, the sender receives an error email explaining why and quoting the original message content and the resolved target so they can fix the problem and resend.

**Why this priority**: Without feedback, senders (especially external partners and ticketing systems) cannot tell whether their mail was lost, which undermines the feature's reliability.

**Independent Test**: Send emails that each trigger one failure (unknown address, no posting permission, oversize, malformed). Verify each sender receives a bounce with the reason, the quoted content, and the resolved target where one exists.

**Acceptance Scenarios**:

1. **Given** an email to an unknown or malformed channel address, **When** it is processed, **Then** the sender receives a bounce stating the address is not recognized and quoting the original content.
2. **Given** a sender without permission to post to the target channel, **When** they email it, **Then** the sender receives a bounce stating they cannot post there, naming the channel, and quoting the original content.
3. **Given** an email whose content exceeds the size limit, **When** it is processed, **Then** the sender receives a bounce stating the size limit and the limit value, with the original content quoted in truncated form.
4. **Given** an email that cannot be parsed, **When** it is processed, **Then** the sender receives a bounce stating the message could not be read.
5. **Given** a bounce that would itself be sent to an address that is not a valid sender, **When** the failure occurs, **Then** no bounce is sent and the failure is recorded in the audit log.

---

### User Story 6 - Catch misaddressed mail in a default channel (Priority: P3)

An administrator configures a default channel, named `#email` by default. Mail sent to the gateway that does not match any channel address is posted there, so it can be found and moved to the right channel rather than being lost.

**Why this priority**: It prevents silent loss of mail but is not needed for the core posting experience.

**Independent Test**: Configure a default channel, send mail to an address on the gateway host that matches no channel, and verify it appears in the default channel with the sender attributed as in User Story 1, and that the administrator can see the original address it was sent to.

**Acceptance Scenarios**:

1. **Given** a configured default channel and mail to a non-matching address on the gateway host, **When** it is processed, **Then** the message is posted to the default channel with the sender's identity and the original recipient address included in the message.
2. **Given** no default channel is configured or the configured channel no longer exists, **When** mail to a non-matching address arrives, **Then** the sender receives a bounce rather than the mail being silently dropped.
3. **Given** a default channel the sender may not post to, **When** mail to a non-matching address arrives, **Then** the sender receives a bounce.

---

### Edge Cases

- What happens when the same email address is registered to more than one active user in the realm? Posting is refused and the sender receives a bounce asking them to contact an administrator; no user is guessed.
- What happens when the sender's address differs only in letter case from the registered address? It is matched case-insensitively.
- What happens when a message is sent to a channel address but its sender is not authenticated as the mailbox owner (for example, the From header is forged)? The message is not posted as the named person (see FR-010).
- What happens when a single email has many recipients, including several channel addresses? Each channel address is handled separately; a failure for one does not prevent posting to the others.
- What happens when a message is an automatic reply, delivery status notice, or mailing-list message? It is discarded without a bounce to avoid mail loops.
- What happens when a sender exceeds the per-sender rate limit? Further mail is refused with a bounce stating the limit, and posting resumes after the limit window passes.
- What happens when a reply token refers to a message that has been deleted or moved? The reply is posted to the channel and topic where the referenced context still exists if possible; otherwise the sender receives a bounce.
- What happens when an email is sent to a channel address that is valid but the channel has been archived or deleted? Nothing is posted and the sender receives a bounce.
- What happens when a remote image is slow or unavailable? The message is posted without waiting indefinitely; the image is replaced by a visible placeholder.
- What happens when a sender includes an extremely large number of remote images? Only a bounded number are fetched per message; the rest are replaced by placeholders.
- What happens when the email is a forward of another email? The subject is used for the topic after stripping forwarding prefixes, and the body is posted as received.

## Requirements *(mandatory)*

### Functional Requirements

**Addressing and settings**

- **FR-001**: System MUST give every channel, public and private, a unique inbound email address that identifies the channel and carries a per-channel routing token.
- **FR-002**: System MUST display each channel's inbound address in channel settings to users who can see the channel, with a control to copy it.
- **FR-003**: Administrators MUST be able to enable or disable email-in for each channel independently.
- **FR-004**: Administrators MUST be able to regenerate a channel's routing token; the previous address MUST stop accepting mail immediately.
- **FR-005**: The email-in feature MUST be available only when the realm and server have it enabled; when it is disabled, no inbound channel address is displayed and mail to such addresses is bounced.

**Sender attribution and permissions**

- **FR-006**: System MUST post an accepted email to its target channel as the active realm user whose registered email address matches the sender address, matched case-insensitively.
- **FR-007**: System MUST NOT post an email as a user if more than one active user in the realm has that email address; the sender MUST receive a bounce.
- **FR-008**: System MUST refuse an email whose sender matches no active realm user, and MUST bounce it.
- **FR-009**: System MUST apply the same channel posting permission rules to email-in as to in-app posting, including membership requirements for private channels, channel posting policy, and the restrictions on archived or deactivated channels and users.
- **FR-010**: System MUST NOT post an email as a named user unless the sender's identity is supported by evidence that the message was sent by that user's mail provider (for example, the server's sender authentication results for the sender's domain). Mail without such evidence MUST be bounced with an explanation, and MUST NOT be posted under any user's identity.
- **FR-011**: System MUST NOT post an email under the gateway or bot identity as a fallback for attribution failures.

**Target resolution and topics**

- **FR-012**: System MUST determine the target channel from the recipient address's channel identifier and routing token; a mismatch between the identifier and token MUST be treated as an unknown address.
- **FR-013**: System MUST post each accepted email to a topic derived from its subject with reply and forward prefixes removed; when the subject yields no usable name, a documented default topic name MUST be used.
- **FR-014**: System MUST process each recipient channel address in a multi-recipient email independently, so a failure for one address does not block posting to another.

**Reply handling**

- **FR-015**: Every channel message that is included in a notification email MUST carry a reply address that identifies the recipient and the message's channel and topic.
- **FR-016**: A reply sent to a reply address MUST be posted to the same channel and topic as the referenced message, under the replying user's identity, subject to the rules in FR-006 through FR-011.
- **FR-017**: Reply addresses MUST remain usable for notification emails for at least the mail retention period, regardless of how long the thread has been active, and MUST stop working once the recipient loses posting access.
- **FR-018**: Users MUST be able to obtain a reply address for any channel message they can see, without waiting for a notification.

**Content fidelity**

- **FR-019**: System MUST accept plain-text and HTML bodies and convert the chosen body to Zulip Markdown, preserving links, lists, emphasis, code blocks, and tables where the source contains them.
- **FR-020**: System MUST store each file attachment with the same access and retention rules as an upload made by the same user to the same channel, and link it from the posted message.
- **FR-021**: System MUST display images embedded as inline parts of the email in the posted message.
- **FR-022**: System MUST fetch remote images referenced by the HTML body, and display them in the posted message, when the image host is permitted by FR-023.
- **FR-023**: System MUST NOT fetch remote images from loopback, link-local, or cloud instance-metadata addresses under any configuration. System MUST fetch remote images from other private or internal hosts only when an administrator has explicitly allowed those hosts. Public hosts MUST be allowed by default.
- **FR-024**: System MUST replace any image that is not fetched, fails to fetch, is not an image, or exceeds size limits with a visible placeholder that names the reason; the rest of the message MUST still post.
- **FR-025**: System MUST limit the number and total size of remote images fetched for a single email and the time spent fetching them, so that an email cannot cause unbounded work or delay.
- **FR-026**: Images that are displayed MUST be thumbnailed and rendered in the same way as an image uploaded in-app.

**Bounces and error feedback**

- **FR-027**: When an email cannot be posted for any reason, System MUST send one bounce to the sender address of the email explaining the reason, unless FR-028 applies.
- **FR-028**: System MUST NOT send a bounce to automatic replies, delivery status notices, or mail whose sender address is the gateway itself, to prevent loops.
- **FR-029**: Each bounce MUST quote the original message's subject and body (truncated when long) and MUST state the resolved target channel where one was determined.
- **FR-030**: Failure reasons MUST include at least: unknown or disabled address, no matching user, ambiguous user, no permission to post, channel archived or deleted, message too large, message unreadable, and rate limit exceeded.
- **FR-031**: The bounce MUST NOT disclose information the sender is not already entitled to see, such as the names or membership of a private channel, beyond the channel's name when the sender is a member.

**Catch-all routing**

- **FR-032**: Mail sent to the gateway host that does not match a known channel address MUST be posted to the configured default channel, which defaults to `#email`, with the sender identity and the original recipient address shown in the message.
- **FR-033**: If no default channel is configured, or the configured channel is unavailable to the sender, the email MUST be bounced rather than dropped.

**Operations and limits**

- **FR-034**: System MUST rate-limit inbound email per sender address, and the limit MUST be administrator-configurable with a default equal to the existing email-mirror limits.
- **FR-035**: System MUST process inbound email asynchronously so that receipt by the mail server path is not blocked by posting, image fetching, or thumbnailing.
- **FR-036**: System MUST keep inbound mail that fails processing for troubleshooting for the configured retention period, defaulting to 7 days, after which it is deleted.

**Audit and observability**

- **FR-037**: System MUST log every inbound post, bounce, and catch-all route with the sender address, the resolved user (if any), the target channel (if any), the outcome, and the timestamp.
- **FR-038**: Audit records MUST be viewable by administrators.

**Rollout**

- **FR-039**: The feature MUST be controlled by a server-level switch and by per-channel enablement; with the server switch off, none of the email-in behavior is active.

### Key Entities *(include if feature involves data)*

- **Channel inbound address**: The address for a channel, consisting of the channel identifier, a routing token, and the gateway host. Attributes: channel, token, enabled state, creation and regeneration times.
- **Reply address**: A per-notification address that identifies the recipient, the referenced message, and its channel and topic. Attributes: recipient, referenced message, channel, topic, expiry tied to retention and access.
- **Inbound email**: A received email processed for posting. Attributes: sender address, recipient address, subject, body, attachments, remote image references, outcome.
- **Bounce**: A reply sent to the sender explaining a failure. Attributes: reason, quoted content, resolved target.
- **Audit record**: A log entry for an inbound post, bounce, or catch-all route. Attributes: sender address, resolved user, target channel, outcome, timestamp.
- **Image host allowlist**: Administrator-approved internal hosts from which remote images may be fetched.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 98% of well-formed emails from permitted senders to an enabled channel address are posted successfully, measured over a rolling 30-day period.
- **SC-002**: 100% of emails that are not posted produce a bounce or a logged outcome; none are silently dropped.
- **SC-003**: Sixty seconds or less passes between a permitted email being received and the message appearing in the channel for 95% of emails.
- **SC-004**: At least 95% of attachments and images in accepted emails are available and display correctly, matching the rate achieved for in-app uploads of the same files.
- **SC-005**: Zero emails are posted under a named user's identity without sender authentication evidence, verified by audit review.
- **SC-006**: A sender receives a bounce that identifies the failure reason within five minutes for 95% of rejected emails.
- **SC-007**: At least three design partners have email-in active within one month of rollout to Zulip Cloud.
- **SC-008**: Users can reply to a channel message by email and see the reply in the same topic in under two minutes for 95% of replies, including replies to notifications older than one week.

## Assumptions

Decisions below were made without clarification (no one was available to answer). Each is a reasonable default that the Email & Notifications WG should confirm before implementation planning relies on it.

- **Attribution requires sender authentication (decision on PRD §6.2).** The PRD says the From address is taken as the sender's identity because the mail was delivered to a realm-specific gateway address. A From header can be forged, and the current email mirror authenticates only with the per-channel address token, which is effectively a shared secret for posting as the gateway. Trusting From alone would let anyone who learns a channel address post as a VP. The spec therefore requires authentication evidence for attribution (FR-010) and bounces mail without it (FR-011). Whether the evidence is domain-level sender authentication, a per-user token, or both is left to planning.
- **Multiple accounts with one email (PRD §10 open question).** Resolution is limited to the realm that owns the channel. Within a realm, an email matching multiple active users is refused and bounced (FR-007). Across realms on Cloud, no resolution occurs, because the gateway address is per realm.
- **Internal image hosts (decision on PRD §6.5).** The PRD requires fetching from sender-internal and enterprise image servers. Those hosts are often private addresses, which is the same risk shape as server-side request forgery. The default is: public hosts are allowed; private hosts are allowed only when an administrator adds them to an allowlist; loopback, link-local, and metadata addresses are never fetched (FR-023). This is a security-sensitive choice that the WG should review.
- **Reply addresses do not expire while the recipient keeps posting access.** The PRD asks for replies to older notifications to work. The default is to keep them valid for the mail retention period and revoke them when access is lost (FR-017). Reply addresses are not single-use.
- **Raw inbound mail retention is 7 days** for failed or troubleshooting mail (PRD §10 default, FR-036). Successful mail keeps only the posted message and the audit record.
- **Default topic name** for mail with no usable subject is a fixed, documented placeholder chosen during planning (FR-013).
- **Bounce content limits.** Quoted content is truncated when it exceeds a configured length; the default is a few thousand characters, with the full message kept only in the troubleshooting store.
- **Rate limits** default to the existing email-mirror limits (FR-034). The PRD gives no numbers.
- **Catch-all channel** defaults to `#email` and is created by the administrator if it does not exist; no channel is created automatically (FR-032, FR-033).
- **Mailing-list and automated mail** is discarded without bounce to prevent loops (FR-028).
- **Outbound notifications are unchanged** except for the addition of reply addresses (PRD non-goal). Users with the feature disabled see no change.
- **Direct messages by email are out of scope** (PRD non-goal). Only channel messages can be replied to by email.
- **Threading UI, folders, and general email-client features are out of scope** (PRD non-goal).
- **Rollout** is behind a server switch and per-channel enablement (FR-039). Zulip Cloud is the first deployment, followed by self-hosted in Server 15.0.
- **Existing channel permissions and attachment rules** are reused as-is; no new permission model is introduced.
- **Design-partner use cases** (executive email, ticketing system updates, external partner loop-in) are representative and are the basis for the acceptance scenarios.
