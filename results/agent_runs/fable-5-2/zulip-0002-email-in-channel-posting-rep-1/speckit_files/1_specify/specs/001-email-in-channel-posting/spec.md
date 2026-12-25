# Feature Specification: Email-In Channel Posting (Inbound Mail Gateway)

**Feature Branch**: `001-email-in-channel-posting`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Email-In Channel Posting (Inbound Mail Gateway) — turn the existing inbound email mirror into a first-class way to participate in Zulip by email: a person emails a channel and the message appears as them; they can reply to any channel message by email; attachments and inline images come through; every channel has a clean, shareable email address; posting by email respects the same channel permissions as posting in-app." (Epic ZS-5120, PRD last updated 2026-11-22.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Email a channel and have it appear as me (Priority: P1)

Priya, a VP who lives in her inbox, sends an email from her work address to a channel's inbound address. The message appears in that channel attributed to Priya's own Zulip account, in a topic named after the email subject, exactly as if she had typed it in Zulip.

**Why this priority**: Attribution to the real person is the defining capability of the feature and the top request from all design partners. Without it the feature is no better than the existing mirror.

**Independent Test**: With email-in enabled for a channel, send an email from the address of a user who may post there, and confirm that the message appears in the channel under that user's name in the topic matching the subject. Then send the same email with a forged `From` address and confirm nothing is posted.

**Acceptance Scenarios**:

1. **Given** email-in is enabled for a channel and Priya is allowed to post there, **When** Priya sends an email with subject "Q1 plan" from her account's email address to the channel's inbound address and the mail is verified as genuinely coming from her address, **Then** a message with the email's body appears in that channel, in topic "Q1 plan", attributed to Priya.
2. **Given** the same channel, **When** an email arrives whose `From` header names Priya's address but the mail cannot be verified as genuinely coming from that address, **Then** no message is posted as Priya or as anyone else, and the event is logged.
3. **Given** a channel where Priya is not allowed to post in the app (for example she is not subscribed to a private channel, or the channel's posting permission excludes her), **When** her verified email arrives at that channel's inbound address, **Then** no message is posted and she is told the message could not be delivered.
4. **Given** an email with a valid channel id but an incorrect routing token, **When** it arrives, **Then** it is treated exactly like mail to a nonexistent address and nothing is posted to that channel.
5. **Given** a verified email from an address that belongs to no active user in the channel's organization, **When** it arrives at a channel's inbound address, **Then** no message is posted under any user's identity.
6. **Given** an email with an empty subject, **When** it is posted, **Then** it lands in the same default topic the existing email mirror uses for mail without a subject.

---

### User Story 2 - See, share, and control a channel's inbound address (Priority: P1)

Dana, an administrator, opens a channel's settings, turns email-in on for that channel, sees the channel's inbound email address, and copies it to share with colleagues. She can turn email-in off again, and can replace the address if it has been shared too widely.

**Why this priority**: Nobody can use the feature until an address exists and is discoverable, and per-channel enablement is the rollout gate. It is the first item in the PRD's implementation sequence.

**Independent Test**: As a channel administrator, enable email-in in channel settings, copy the displayed address, confirm that mail to it is accepted, then disable email-in and confirm mail to the same address is refused.

**Acceptance Scenarios**:

1. **Given** the server-wide email-in switch is on and Dana administers a channel, **When** she enables email-in in that channel's settings, **Then** the settings show one inbound address for the channel of the form `channel+<channel_id>+<token>@<gateway_host>` with a control to copy it.
2. **Given** email-in is disabled for a channel, **When** mail arrives at its inbound address, **Then** nothing is posted to that channel or to any other channel.
3. **Given** a private channel, **When** a user who cannot access that channel looks at any part of the product, **Then** they cannot see or derive the channel's inbound address.
4. **Given** an address has leaked, **When** Dana regenerates the channel's routing token, **Then** the old address stops working immediately and the settings show the new address.
5. **Given** the server-wide email-in switch is off, **When** any user opens channel settings, **Then** no email-in controls or addresses are shown and no mail to email-in addresses is accepted.

---

### User Story 3 - Reply by email to a channel message (Priority: P2)

Priya receives a notification email about a channel message and presses "Reply" in her mail client. Her reply appears in Zulip as her, in the same channel and topic as the message she was notified about.

**Why this priority**: Two-way email is the second design-partner request. It builds on the existing notification-reply mechanism, so it delivers value after the P1 stories.

**Independent Test**: Trigger a notification email for a channel message, reply to it from a mail client, and confirm the reply appears in the original message's channel and topic as the notified user.

**Acceptance Scenarios**:

1. **Given** Priya received a notification email for a channel message, **When** she replies to it, **Then** her reply is posted as Priya in that message's channel and current topic.
2. **Given** a notification email whose reply address is still within its validity period, **When** Priya replies days later, after the conversation has continued, **Then** the reply still lands in that message's topic.
3. **Given** Priya has since lost permission to post in that channel, or her account has been deactivated, **When** a reply to an old notification arrives, **Then** nothing is posted.
4. **Given** a reply address that is expired, altered, or never issued, **When** mail arrives at it, **Then** nothing is posted and the mail is handled like mail to a nonexistent address.
5. **Given** a reply address issued to Priya for one conversation, **When** it is used, **Then** it can only ever post as Priya and only into that conversation; it cannot be used to post elsewhere or as another user.

---

### User Story 4 - Attachments and images come through (Priority: P2)

Theo's emails into a channel include a PDF attachment, a screenshot pasted inline, and a logo referenced by web address. The posted Zulip message links the PDF, and shows the images the way images uploaded in the app are shown.

**Why this priority**: Fidelity is the third design-partner request and determines whether email-in is usable for real work, but text-only posting is already valuable without it.

**Independent Test**: Send an email with an HTML body, one file attachment, one inline image, and one publicly hosted remote image; confirm the posted message has readable formatted text, a working file link, and both images displayed.

**Acceptance Scenarios**:

1. **Given** an email with both plain-text and HTML bodies, **When** it is posted, **Then** the message text is readable Zulip-formatted text preserving basic structure (paragraphs, lists, links, emphasis), with no active or hidden content carried over.
2. **Given** an email with file attachments within the organization's upload limits, **When** it is posted, **Then** each attachment is stored like a file uploaded in the app by the sender, is linked in the message, and is accessible to exactly the people who can see the message.
3. **Given** an email with an inline image embedded in the mail itself, **When** it is posted, **Then** the image is displayed in the message like an image uploaded in the app.
4. **Given** an email referencing an image by a public web address, **When** it is posted, **Then** the image is displayed in the message like any other externally hosted image in a Zulip message.
5. **Given** an email referencing an image whose address points at a private, internal, or local network destination, or at the Zulip server's own infrastructure, **When** it is processed, **Then** the server makes no request to that destination; the rest of the message is still posted and the image is left as a plain link or omitted.
6. **Given** an attachment or the whole email exceeds the allowed size, or the sender's organization is out of upload quota, **When** it is processed, **Then** the message is not posted partially without notice: the sender is told what was not accepted.

---

### User Story 5 - Know when an email was not delivered (Priority: P3)

Priya emails a channel she cannot post to. Instead of silence, she receives a short reply explaining that her message was not posted and why, so she can fix the problem and resend.

**Why this priority**: Feedback prevents silent loss and support burden, but the core flows work without it.

**Independent Test**: Send a verified email from a known user to a channel they cannot post in, and confirm they receive one non-delivery notice with a reason and a short excerpt of their own message; then send unverifiable mail with a forged sender and confirm no notice is sent to the forged address.

**Acceptance Scenarios**:

1. **Given** a verified email from a known user that cannot be posted (permission denied, email-in disabled for the channel, too large, malformed, rate limited), **When** processing fails, **Then** the sender receives one non-delivery notice stating the reason and including a short plain-text excerpt of their message.
2. **Given** an email whose sender cannot be verified, **When** it cannot be posted, **Then** no notice containing any of the original content is sent to the address in its `From` header.
3. **Given** a failure involving a channel the sender cannot access, or a wrong routing token, **When** a notice is sent, **Then** it does not reveal the channel's name, whether the channel exists, or whether the token was close to correct.
4. **Given** an automatically generated email (auto-reply, out-of-office, delivery report, or another non-delivery notice), **When** it cannot be posted, **Then** no notice is sent in response.

---

### User Story 6 - Misaddressed mail is not silently lost (Priority: P3)

A colleague mistypes a channel address. If Dana has configured a catch-all channel for her organization, the message is routed there with a note about where it was addressed, so an administrator can find and reroute it.

**Why this priority**: A safety net for mistakes; valuable to administrators but optional, and the last functional item in the PRD's sequencing.

**Independent Test**: Configure a catch-all channel, send a verified email from a known user of the organization to a nonexistent address at the gateway host, and confirm it appears in the catch-all channel; repeat from an unknown or unverified sender and confirm nothing is posted.

**Acceptance Scenarios**:

1. **Given** an organization has a catch-all channel configured, **When** a verified email from an active user of that organization arrives at a gateway address that matches no enabled channel address and no valid reply address, **Then** it is posted to the catch-all channel, clearly marked as misaddressed with the verified sender and the address it was sent to.
2. **Given** the same organization, **When** mail to an unmatched address arrives from a sender who is unverified or has no active account in that organization, **Then** it is not posted anywhere.
3. **Given** no catch-all channel is configured, or the organization the mail was meant for cannot be determined, **When** mail arrives at an unmatched address, **Then** it is not posted anywhere.

---

### Edge Cases

- **Forged sender**: Mail claiming to be from a user but failing sender verification is never posted as that user and never triggers a notice quoting its content (see FR-008, FR-031).
- **Multiple accounts with the same address across organizations**: The organization is determined by the destination address, and the sender is looked up only inside that organization; accounts in other organizations are never considered.
- **Sender is a bot, a deactivated user, or a placeholder account**: Not eligible for attribution; treated as a sender with no account.
- **Sender writes from an alias** that is not their account's email address: treated as a sender with no account; the notice (if the mail is verified) tells them to send from their account address.
- **Channel renamed, archived, or its permissions changed** after the address was shared: the address follows the channel (it is keyed by id and token, not name); archived channels accept no mail; permission is evaluated at the time the mail is processed.
- **Original message moved or deleted** before an email reply arrives: a moved message's reply follows it to its current channel and topic, if the user may still post there; a reply to a deleted message is not posted and the user is notified.
- **Reply to a direct-message notification**: continues to behave as it does today; this feature adds no new direct-message capability.
- **Subject too long or containing unusable characters**: handled as the existing mirror does (unusable characters removed; over-long subject moved into the message body). Channels that do not allow named topics receive the message in the channel's general conversation with the subject shown in the body.
- **Empty body with no attachments**: nothing is posted, as today.
- **Same email delivered more than once** (mail-server retry): results in at most one posted message.
- **One email addressed to several inbound addresses**: each destination is evaluated independently.
- **Mail loops**: mail sent by Zulip itself, or marked as automatically generated, never produces a post-and-notify cycle.
- **Many remote images, very large images, slow or redirecting image hosts**: bounded by count, size, and time limits; redirects are subject to the same destination restrictions as the original address; failures leave the image as a link and never block the post.
- **Burst of mail from one sender or to one organization**: excess mail is refused with a temporary failure rather than posted or queued without bound.
- **Email-in switched off server-wide** after addresses were shared: all email-in addresses stop accepting mail; existing mirror addresses are unaffected.

## Requirements *(mandatory)*

### Functional Requirements

**Addressing and enablement**

- **FR-001**: The feature MUST be controlled by a server-wide switch (`EMAIL_IN_ENABLED`), off by default. When it is off, no email-in address is shown or accepted, and existing email mirror behavior is unchanged.
- **FR-002**: Email-in MUST be enabled or disabled per channel, and MUST be off for every channel until someone with permission to administer that channel turns it on.
- **FR-003**: Every channel, public or private, with email-in enabled MUST have exactly one inbound address of the form `channel+<channel_id>+<token>@<gateway_host>`.
- **FR-004**: The routing token MUST be unique per channel, randomly generated, and long enough to be infeasible to guess. It MUST NOT be derivable from the channel id, the channel name, or any other visible information.
- **FR-005**: Mail MUST be routed to a channel only when both the channel id and the routing token in the address match. A correct channel id with an incorrect token MUST be handled identically, in every externally observable way, to an address that does not exist.
- **FR-006**: The inbound address MUST be shown in channel settings, with a copy control, only to users who can access the channel and are allowed to post in it. It MUST NOT be exposed to anyone else through any other part of the product.
- **FR-007**: Users who can administer the channel MUST be able to regenerate its routing token. The previous address MUST stop working immediately.

**Sender attribution**

- **FR-008**: An inbound email MUST be attributed to a user only when the receiving mail infrastructure has verified that the mail genuinely originates from the domain of its `From` address, using the industry-standard sender-authentication checks for email. The `From` header alone MUST NOT be treated as proof of identity, and knowledge of the channel address MUST NOT be treated as proof of identity.
- **FR-009**: Sender-verification results MUST come from the Zulip deployment's own trusted receiving mail infrastructure. Verification claims carried inside the inbound message itself MUST be ignored. Where the deployment cannot perform verification, attribution MUST NOT happen (fail closed).
- **FR-010**: The organization MUST be determined from the destination address. The verified `From` address MUST then be matched, case-insensitively, against the real account email addresses of users in that organization only.
- **FR-011**: Only active human user accounts are eligible for attribution. Bots, system accounts, deactivated users, and placeholder accounts MUST NOT be matched.
- **FR-012**: An email with more than one `From` address, or with no parseable `From` address, MUST NOT be posted.
- **FR-013**: When verification fails or no eligible account matches, the message MUST NOT be posted to the channel under any identity.

**Target resolution and posting**

- **FR-014**: A message that passes the checks above MUST be posted to the resolved channel as the resolved user, in a topic derived from the email subject using the existing mirror's subject rules.
- **FR-015**: Before posting, the system MUST apply to the resolved user exactly the checks that apply when that user posts in the app: channel access, subscription requirements for private channels, the channel's posting permission, topic rules, guest restrictions, and organization-level restrictions. Email-in MUST NOT allow any post that the same user could not make in the app at that moment.
- **FR-016**: Content arriving by email MUST be subject to the same rules as content composed in the app, including limits on message length and restrictions on mentions that notify many people.
- **FR-017**: Existing channel email addresses created by the current mirror MUST continue to work exactly as they do today.

**Reply handling**

- **FR-018**: Notification emails about channel messages MUST carry a `Reply-To` address of the form `reply+<reply_token>@<gateway_host>` whenever email-in is enabled on the server.
- **FR-019**: A reply token MUST be a random, unguessable value that the server maps to one recipient user and one message. It MUST NOT contain the user, message, channel, or topic in any form that a recipient could read or alter.
- **FR-020**: A reply sent to a valid reply address MUST be posted as the user the token was issued to, in the current channel and topic of the message it was issued for, and nowhere else.
- **FR-021**: At the time a reply is processed, the system MUST re-check that the user is active and may currently post in that conversation, applying FR-015 and FR-016.
- **FR-022**: Reply tokens MUST stop working after a bounded validity period (default 90 days, adjustable by the server administrator), and immediately when the user is deactivated.
- **FR-023**: Replies to direct-message notifications MUST keep their current behavior. This feature MUST NOT add any way to start or address a direct message by email.

**Content fidelity**

- **FR-024**: Plain-text and HTML bodies MUST be converted to Zulip-formatted text. Scripts, styling, tracking elements, forms, and any other active or hidden content MUST be discarded.
- **FR-025**: File attachments MUST be stored through the same path as in-app uploads, owned by the resolved sender, subject to the same size limits, quotas, and file-handling rules, and linked in the posted message with the same access rules as any uploaded file.
- **FR-026**: Images embedded in the email itself (inline parts) MUST be stored as uploads and displayed in the message like images uploaded in the app.
- **FR-027**: Images referenced by remote web address MUST be displayed like other externally hosted images in Zulip messages, and any retrieval by the server MUST go through the deployment's existing outbound-request protections.
- **FR-028**: The server MUST NOT make any request, on behalf of inbound email content, to loopback, link-local, private-network, or otherwise non-public destinations, to cloud-provider metadata services, or to the Zulip deployment's own internal services. This applies to the original address, to every redirect, and to the address the hostname actually resolves to at request time. Only web (`http`/`https`) addresses are eligible.
- **FR-029**: Remote image retrieval MUST be limited in number per message, size per image, and time per request; MUST accept only genuine image content; and MUST happen only for mail that has already passed sender verification and permission checks. A failed or refused retrieval MUST NOT prevent the message from being posted.
- **FR-030**: Any exception to FR-028 for a self-hosted deployment's own image hosts MUST be an explicit allow-list set by the server administrator in server configuration. Nothing in an email, and no setting available to organization administrators or users, may widen it.

**Error handling and delivery feedback**

- **FR-031**: A non-delivery notice MUST be sent only when the sender passed verification (FR-008). Unverified mail MUST be refused at acceptance time or discarded, and MUST NOT cause Zulip to send any message to the address in its `From` header.
- **FR-032**: A non-delivery notice MUST state the reason in plain language and MAY include a short plain-text excerpt of the original body, limited in length. It MUST NOT include attachments, images, or the original HTML.
- **FR-033**: A non-delivery notice MUST name the target channel only when the verified sender is a user who can already access that channel. Unknown channel, wrong token, and inaccessible channel MUST all produce the same generic "address not recognized or not permitted" wording.
- **FR-034**: No notice MUST be sent in response to automatically generated mail, delivery reports, mail with an empty return path, or mail originating from Zulip itself.
- **FR-035**: Non-delivery notices MUST be rate limited per recipient address and per organization.

**Catch-all routing**

- **FR-036**: Catch-all routing MUST be off by default and active for an organization only after an organization administrator designates a catch-all channel.
- **FR-037**: Mail to an unmatched address MUST be routed to the catch-all channel only when the organization can be determined unambiguously from the destination, the sender passed verification, and the sender is an active user of that organization. All other unmatched mail MUST NOT be posted.
- **FR-038**: Catch-all posts MUST be marked as misaddressed mail and MUST show the verified sender and the address the mail was sent to. They MUST NOT be presented as an ordinary post by that user into a channel they chose.
- **FR-039**: Mail addressed to a channel whose email-in is disabled, or to an expired or invalid reply address, MUST NOT be routed to the catch-all channel.
- **FR-040**: The catch-all setting MUST warn the administrator that misaddressed mail may contain content meant for a private channel and that the catch-all channel should have a restricted audience.

**Operations, limits, and audit**

- **FR-041**: Inbound mail MUST be rate limited per verified sender, per destination channel, and per organization. Limits MUST be applied before attachments or images are processed, and the existing per-organization mirror limit MUST continue to apply.
- **FR-042**: Mail over the maximum accepted size MUST be refused when it is received, before it is queued for processing.
- **FR-043**: Each inbound post, refusal, non-delivery notice, and catch-all route MUST be recorded with the time, the sender address, the resolved user (if any), the target channel (if any), and the outcome. These records MUST NOT contain message bodies, attachments, routing tokens, or reply tokens.
- **FR-044**: Records for an organization MUST be available only to that organization's administrators and to server administrators.
- **FR-045**: Raw inbound email kept for troubleshooting MUST be retained for at most 7 days by default, be accessible only to server administrators, and be deleted automatically when the period ends.
- **FR-046**: User-facing help documentation MUST describe how to find a channel's address, who may post by email, how sender verification affects delivery, and how to configure the catch-all channel. Administrator documentation MUST describe the mail-server prerequisites for sender verification.

### Key Entities

- **Channel inbound address**: The single email-in address of a channel. Combines the channel's id with a secret routing token; has an enabled/disabled state; can be regenerated. Belongs to one channel and one organization.
- **Reply address**: A temporary address issued inside one notification email. Tied to one recipient user and one message; has an issue time and a validity period.
- **Inbound email**: A received message with its destination address, claimed sender, sender-verification result, subject, body parts, attachments, and image references.
- **Resolved sender**: The active human user in the destination organization whose account email matches the verified `From` address; may be absent.
- **Catch-all channel setting**: An organization-level choice of the channel that receives misaddressed mail; absent by default.
- **Inbound mail record**: An audit entry describing what happened to one inbound email (posted, refused, notice sent, routed to catch-all), without content.
- **Non-delivery notice**: A message sent back to a verified sender explaining why their email was not posted.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 3 design-partner organizations have email-in active on at least one channel within one month of availability.
- **SC-002**: At least 98% of verified emails from users permitted to post in the destination channel result in a posted message.
- **SC-003**: 95% of successfully posted emails appear in the channel within 1 minute of being received.
- **SC-004**: 100% of emails whose sender cannot be verified result in no post attributed to any user (measured by a forged-sender test suite and by audit records).
- **SC-005**: 0 messages are posted by email that the attributed user could not have posted in the app at that moment (measured by a permission test matrix covering public, private, restricted-posting, and guest cases).
- **SC-006**: 0 requests are made by the server to non-public network destinations as a result of inbound email content (measured by a test suite of internal, local, redirecting, and re-resolving addresses).
- **SC-007**: 0 non-delivery notices are sent to addresses whose mail failed verification.
- **SC-008**: For emails within limits, 100% of attachments and inline images are present in the posted message and displayed the same way as the same files uploaded in the app.
- **SC-009**: A channel administrator can enable email-in and copy the channel's address in under 30 seconds from opening channel settings.
- **SC-010**: At least 95% of verified senders whose email could not be posted receive a notice stating the reason within 5 minutes.

## Assumptions

### Decisions that depart from or tighten the PRD

These were made without a product owner available. Each is a decision the PRD's authors (Greta Lindqvist, Victor Alsina) and the Email & Notifications WG should confirm before planning is finalized.

- **Sender identity requires verification (PRD §6.2).** The PRD says the `From` address "is taken as the sender's identity" because the mail reached the gateway. The `From` header is set freely by whoever sends the mail, and channel addresses are meant to be shared, so that rule would let anyone who learns an address post as any user in the organization, including into private channels. This spec keeps the PRD's outcome (the VP's email shows as the VP) but requires verified sender authentication first (FR-008, FR-009), and rejects mail that fails it (FR-013). Consequence: senders whose mail domain does not publish sender-authentication records cannot use attributed posting.
- **No retrieval from internal hosts (PRD §6.5).** The PRD asks the image fetcher to reach "internal/enterprise image servers". A fetcher that follows addresses chosen by an email's author to non-public destinations lets any sender make the Zulip server probe or read from its own private network. This spec forbids it (FR-028) and allows only a server-administrator allow-list for self-hosted deployments (FR-030). Senders with internally hosted images get full fidelity by embedding the images in the email, which is covered by FR-026.
- **Non-delivery notices are restricted (PRD §6.6).** Sending a notice that quotes the original content to an unverified `From` address would let Zulip be used to deliver arbitrary content to third parties, and quoting the "resolved target" would reveal private channel names and confirm which channel ids exist. This spec sends notices only to verified senders, with a bounded plain-text excerpt, and names the target only to users who can already access it (FR-031 to FR-035).
- **Catch-all is opt-in and limited to verified organization members (PRD §6.7).** Routing all unmatched mail into a channel would let anyone on the internet post into the organization, and would not work where the organization cannot be determined from the address. This spec makes the catch-all opt-in, limited to verified active users of an identifiable organization (FR-036 to FR-040). Unmatched mail from anyone else is refused rather than posted.
- **Reply addresses are opaque and expire (PRD §6.4).** The PRD says the token "encodes" the user and context and that users may reply "at their leisure". This spec requires tokens to be random references held by the server rather than readable or alterable encodings (FR-019), valid for 90 days by default (FR-022), with permissions re-checked on use (FR-021). The 90-day default is a judgment call balancing "reply to older notifications" against the life of a credential that sits in mailboxes.
- **Rate limiting is not per sender address alone (PRD §6.8).** Because the sender address is attacker-chosen until verified, limits are also applied per channel and per organization (FR-041).
- **Email-in is off per channel by default (PRD §6.3, §8).** The PRD says addresses are generated for all channels and also that rollout is behind per-channel enablement. This spec reads these together as: every channel, including private ones, *can* have an address, and it exists and accepts mail only once email-in is enabled for that channel.
- **Address format (PRD §5 vs §6.1).** User story 1 in the PRD uses a name-only address (`project-northstar@…`). §6.1's `channel+<channel_id>+<token>@<gateway_host>` is treated as authoritative; name-only addresses are guessable and are not supported.

### Other assumptions

- **Reply addresses remain bearer credentials.** As today, whoever holds a notification email's reply address can post one user's reply into one conversation; the reply's own `From` is not required to match, so that users can reply from aliases and mobile clients. A forwarded notification email therefore carries that limited ability with it. This matches current behavior and is bounded by FR-020 to FR-022; it is called out here because the feature increases how much these addresses are used.
- **Senders without an account.** The "external partner without a Zulip seat" and "ticketing system" personas cannot be attributed to a user they do not have. They are served by the existing mirror addresses (FR-017), which post under the gateway identity on the authority of the user who created the address, or by giving the sender an account whose email matches. A new mode for accountless posting through email-in addresses is out of scope.
- **Multiple accounts across organizations (PRD §10).** Resolved by FR-010: the destination address fixes the organization, and only that organization's users are considered.
- **Raw email retention (PRD §10).** 7 days, server administrators only, automatic deletion (FR-045).
- **Who can enable email-in and see the address.** Users who can administer a channel enable or disable email-in and regenerate the token; users who can access the channel and post in it can see the address, matching who can obtain a channel email address today.
- **Outbound email is otherwise unchanged.** The only change to notification emails is the reply address format; which notifications are sent, and to whom, does not change. "Reply to any channel message" therefore means any channel message the user received a notification email for.
- **Deployment prerequisites.** The incoming email gateway is already configured, and the deployment's receiving mail server can evaluate sender authentication. Deployments that fetch mail from a mailbox without trustworthy verification results get no attributed posting.
- **Success metrics** SC-001 and SC-002 come from the PRD; the remaining criteria were added to make the security and usability requirements measurable.
- **Out of scope**: email-client features such as threading views or folders, direct messages by email, changes to which notifications are sent, and any new way for accountless senders to post.
