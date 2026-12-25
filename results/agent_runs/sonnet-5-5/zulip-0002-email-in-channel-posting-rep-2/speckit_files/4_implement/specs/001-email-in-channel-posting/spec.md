# Feature Specification: Email-In Channel Posting

**Feature Branch**: `001-email-in-channel-posting`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Email-In Channel Posting (Inbound Mail Gateway) — people email a channel and the message appears as them; reply by email to any channel message; attachments and inline images come through; every channel has a clean, shareable inbound address (epic ZS-5120)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Email a channel and appear as myself (Priority: P1)

Priya, a VP who prefers email, sends a message to a channel's inbound address. The message appears in that channel attributed to her own Zulip account, in a topic derived from the email subject, exactly as if she had posted in the app.

**Why this priority**: This is the defining new capability; every design partner asked for it.

**Independent Test**: Send an email from a verified address belonging to a realm member to that channel's inbound address, and confirm it appears in the channel as that member, in the expected topic.

**Acceptance Scenarios**:

1. **Given** a channel with email-in enabled and a member whose email is verified as the sender, **When** the member emails the channel address, **Then** the message appears as that member, in a topic taken from the subject.
2. **Given** the same setup, **When** the subject is empty, **Then** the message uses the realm's standard "no topic" naming.
3. **Given** a sender who is a member but lacks permission to post in that channel, **When** they email it, **Then** nothing is posted and they are told why.
4. **Given** a sender whose identity cannot be verified as the claimed `From` address, **When** they email a channel, **Then** the message is not attributed to the claimed user, and no message is posted as that user.
5. **Given** a `From` address matching no account in the channel's realm, **When** it is emailed to a channel, **Then** the message is not posted as any user, and the outcome follows the unrecognized-sender rule in the requirements.

---

### User Story 2 - Reply by email to any channel message (Priority: P1)

Priya receives a notification email about a channel message and replies from her mail client. Her reply lands in the same topic as that message, posted as her. This works for notifications sent for any channel message, including older ones in a long thread.

**Why this priority**: Two-way email is the second core design-partner request and extends an existing capability.

**Independent Test**: Trigger a notification email, reply to it from the recipient's address, and confirm the reply appears in the original topic as the recipient.

**Acceptance Scenarios**:

1. **Given** a notification email for a channel message, **When** the recipient replies, **Then** the reply posts to that message's topic as the recipient.
2. **Given** an older notification in a long thread, **When** the recipient replies within the token validity period, **Then** the reply still posts correctly.
3. **Given** a reply token used by someone other than the user it was issued to, **When** the reply arrives, **Then** it is rejected and not posted.
4. **Given** an expired or unknown reply token, **When** a reply arrives, **Then** it is rejected with an explanation to the verified sender.

---

### User Story 3 - Rich content comes through (Priority: P2)

Theo's ticketing system emails updates into a channel. The post includes the text (plain or HTML converted to Zulip formatting), attachments as normal Zulip uploads, and inline or remote images that render like any uploaded image.

**Why this priority**: Fidelity makes the feature usable for ticketing and partner use cases, but plain-text posting delivers value first.

**Independent Test**: Email a channel a message with an HTML body, a file attachment, an inline image, and a remote image; confirm all appear and images render.

**Acceptance Scenarios**:

1. **Given** an HTML email, **When** it is posted, **Then** the body appears as correctly formatted Zulip content.
2. **Given** an email with attachments, **When** it is posted, **Then** each attachment is stored as a normal upload, linked in the message, and subject to the same size and quota rules as in-app uploads.
3. **Given** an inline image part, **When** it is posted, **Then** it renders in the message like an uploaded image.
4. **Given** a remote image on a public internet host, **When** it is posted, **Then** it is fetched, thumbnailed, and rendered.
5. **Given** a remote image URL that points to a private, internal, loopback, or link-local network address (including via redirects), **When** the email is processed, **Then** the system does not fetch it. The image is left as a plain link or omitted, and the rest of the message posts.

---

### User Story 4 - Admins see, share, and control channel addresses (Priority: P2)

Dana, an administrator, views each channel's inbound address in channel settings, copies it to share, and can disable email-in for a channel. She can also regenerate the address if it leaks.

**Why this priority**: Needed for control and safe rollout, but depends on the address format and posting being in place.

**Independent Test**: Open channel settings, see the address, send an email to it successfully, disable email-in for the channel, and confirm a further email is refused.

**Acceptance Scenarios**:

1. **Given** a channel, **When** an authorized user opens its settings, **Then** the inbound address is displayed and copyable.
2. **Given** email-in is disabled for a channel, **When** an email is sent to its address, **Then** nothing is posted and the sender is told email-in is unavailable.
3. **Given** a regenerated address, **When** an email is sent to the old address, **Then** it is rejected.
4. **Given** a private channel, **When** a user who cannot access that channel opens its settings, **Then** they cannot see its address.

---

### User Story 5 - Clear feedback when an email cannot be posted (Priority: P3)

When an inbound message cannot be posted (unknown or disabled channel, permission denied, oversize, malformed), a verified sender gets a clear explanatory email so they can fix and resend.

**Why this priority**: Improves usability and supportability but does not block core posting.

**Independent Test**: Send emails that each fail for a different reason and confirm each yields an appropriate explanation, with no leakage of information to unverified senders.

**Acceptance Scenarios**:

1. **Given** a verified sender who is denied posting permission, **When** processing fails, **Then** they receive an email naming the reason.
2. **Given** a failure notice, **When** it is sent, **Then** it states the reason and refers to the original message by subject and time, without echoing the body or revealing private channel details the sender is not entitled to see.
3. **Given** an email whose sender cannot be verified, **When** it fails, **Then** no reply is sent to the claimed `From` address, so the system cannot be used to send unsolicited mail to third parties.

---

### User Story 6 - Misaddressed mail is not silently lost (Priority: P3)

Mail sent to the gateway host that matches no known channel address is handled visibly, so administrators can find and deal with it, and it is not silently dropped.

**Why this priority**: Operational safety net; lower value than core posting.

**Independent Test**: Send mail to an unknown address on the gateway host and confirm it is recorded for administrators and not posted into any shared channel.

**Acceptance Scenarios**:

1. **Given** mail to an unknown address, **When** it is processed, **Then** an audit record is created and it is visible to administrators only.
2. **Given** the same mail, **When** processed, **Then** it is not posted into any channel that non-administrators can read.

---

### Edge Cases

- Sender uses an alias or different case of their email; matching is case-insensitive on verified addresses only.
- Sender's account is deactivated, a bot, or a guest without access to the channel: not posted, same permission rules as in-app.
- Sender's email visibility settings hide the address from others: the mapping still works against the account's real email; the posted message does not reveal it.
- Channel is archived or deactivated, or the realm has posting restrictions (admins only, waiting period, topic rules): treated exactly as in-app.
- Email is oversize, has too many attachments, malformed MIME, or an unknown character set: rejected or degraded with a clear reason.
- Multiple recipients including more than one channel address: each channel is evaluated separately, and one failure does not block the others.
- Duplicate delivery of the same email (same Message-ID): posted at most once.
- Reply token for a message in a channel the user has since lost access to: rejected.
- Auto-replies, bounces, and mail-loop headers (`Auto-Submitted`, `Precedence`): not posted and never answered with a failure notice.
- A `From` address that matches accounts in multiple realms: the realm is determined by the recipient address, so there is no cross-realm ambiguity.
- Remote image fetch times out, is too large, is not an image, or redirects somewhere disallowed: the message posts without that image.
- Rate limit exceeded: further mail from that sender is rejected until the window resets.
- Quoted reply text and signatures in replies are stripped using the existing behavior.

## Requirements *(mandatory)*

### Functional Requirements

**Addressing**

- **FR-001**: Each channel MUST have a unique inbound address that identifies the channel and includes a secret per-channel routing token, and the address MUST be displayed in channel settings to users allowed to see it.
- **FR-002**: Addresses MUST exist for all channels, including private ones, but a private channel's address MUST be visible only to users who can access that channel (and administrators).
- **FR-003**: The routing token MUST be unguessable, MUST be validated on every inbound message, and MUST be regenerable by a channel administrator, immediately invalidating the old address.
- **FR-004**: Notification emails MUST carry a reply address containing a per-notification reply token tied to the recipient user and the message and topic context. Reply tokens MUST be generated for notifications about any channel message.
- **FR-005**: Reply tokens MUST be bound to the user they were issued to, MUST expire after a limited period (default 30 days, configurable), and MUST become invalid when the user loses access to the message.

**Sender attribution**

- **FR-006**: A message MUST be posted as the sending person only when the sender's identity is verified. Verification means the receiving mail infrastructure has authenticated the sending domain (for example, a passing SPF, DKIM, and DMARC result, as recorded by the gateway's trusted mail server), or the message arrived through a reply token bound to that user. An unauthenticated `From` header alone MUST NOT be sufficient.
- **FR-007**: The verified sender address MUST be mapped to the user with that email in the realm that owns the target channel, with case-insensitive matching. The realm MUST be determined from the recipient address, never from the sender.
- **FR-008**: Deactivated users, and senders matching no realm account, MUST NOT cause a post as any user. For an unrecognized verified sender, the message is rejected with an explanation. Admin-controlled posting by unrecognized external senders is out of scope for this release (see Assumptions).
- **FR-009**: Posts attributed to a user MUST show the same attribution as in-app posts by that user.

**Target resolution & posting**

- **FR-010**: The target channel MUST be resolved from the recipient address and a valid token, and the post MUST go to a topic derived from the subject (reply: the referenced message's topic).
- **FR-011**: Posting MUST enforce exactly the same permissions and policies as in-app posting for the resolved sender, with no bypass, including private-channel membership, posting-permission settings, archived state, and topic rules.
- **FR-012**: Email-in MUST be gated by an instance-level setting and a per-channel setting. Disabled channels MUST refuse mail.
- **FR-013**: The same email (same Message-ID, same channel) MUST NOT be posted more than once.
- **FR-014**: Automatically generated mail (auto-replies, bounces, loops) MUST NOT be posted or answered.

**Content fidelity**

- **FR-015**: Plain-text and HTML bodies MUST be converted to Zulip Markdown, with quoted replies and footers stripped as the existing mirror does.
- **FR-016**: Attachments MUST be stored via the standard upload path, linked in the message, and subject to the same size, type, and quota limits as in-app uploads.
- **FR-017**: Inline image parts and remote images referenced in the email MUST be retrieved and displayed like uploaded images.
- **FR-018**: Retrieval of remote images MUST be restricted to publicly routable internet hosts. It MUST refuse private, loopback, link-local, and otherwise internal addresses, including after redirects and DNS resolution. It MUST also enforce limits on size, time, and redirect count, and MUST accept only genuine image content. Access to internal or enterprise image servers is NOT supported; such images appear as plain links or are omitted. Image-failure MUST NOT block the post.

**Error handling & delivery feedback**

- **FR-019**: If a message from a verified sender cannot be posted (unknown or disabled channel, permission denied, oversize, malformed, rate limited), the system MUST email that verified sender an explanation.
- **FR-020**: Failure notices MUST NOT quote the original body, MUST NOT reveal the existence or name of channels the sender cannot access, and MUST be sent only to the verified sender address. Where the sender is not verified, the system MUST NOT send any reply, and instead rejects the message during delivery where possible.
- **FR-021**: Failure notices MUST be rate-limited per sender address and per realm to prevent use as a mail amplifier.

**Unmatched mail**

- **FR-022**: Mail to the gateway host that matches no valid channel address or reply token MUST NOT be posted into any channel readable by non-administrators and MUST NOT be posted as any user. It MUST be recorded in an administrator-only review record and in the audit log, with a bounded retention, so administrators can find misaddressed mail.
- **FR-023**: Instance operators MUST be able to turn the unmatched-mail review record on or off.

**Operations**

- **FR-024**: Inbound mail MUST be accepted through the existing email-mirror path and processed asynchronously, so a slow image fetch cannot block mail receipt.
- **FR-025**: Remote image retrieval and thumbnailing MUST run outside the request path in the existing background media processing.
- **FR-026**: Inbound mail MUST be rate-limited per verified sender address and per realm.
- **FR-027**: Raw inbound messages kept for troubleshooting MUST be retained for 7 days by default (configurable), be readable only by server operators, and then be deleted.

**Audit & observability**

- **FR-028**: Inbound posts, failure notices, rejections, and unmatched-mail routes MUST be logged with sender address, resolved user, target channel, outcome, and timestamp. Secrets (routing and reply tokens) and message bodies MUST NOT appear in logs.

### Key Entities

- **Channel inbound address**: Per-channel address with a secret routing token; has an enabled state and can be regenerated.
- **Reply address and token**: Issued per notification email; bound to one user and a message/topic context; has an expiry.
- **Verified sender**: The result of authenticating the sending domain or reply token; links an email address to a realm user.
- **Inbound message record**: The received email, its processing outcome, and the raw-message retention timer.
- **Failure notice**: The explanation email to a verified sender, with its reason category.
- **Unmatched-mail record**: Admin-only record of mail that matched no channel address.
- **Audit log entry**: Sender, resolved user, target channel, outcome, timestamp.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A verified member's email to a channel appears in the channel as that member within 60 seconds in at least 95% of cases.
- **SC-002**: At least 98% of well-formed emails from verified, permitted senders to enabled channels are posted successfully.
- **SC-003**: In testing, 100% of emails with an unverified sender identity are never attributed to the claimed user.
- **SC-004**: In testing, 100% of emails that would be denied in-app (no permission, no membership, archived channel) are also denied by email.
- **SC-005**: Attachments and images from email render and download with parity to in-app uploads in all tested cases: documents, inline images, and remote images on public hosts.
- **SC-006**: In testing, 0 requests are made to private, loopback, or link-local addresses during remote image retrieval, including via redirects.
- **SC-007**: A reply to a notification email lands in the correct topic as the recipient in at least 99% of cases within the token validity period.
- **SC-008**: Every failure outcome yields an explanatory email to a verified sender, and none to unverified senders, with no content from the original message and no hidden channel names.
- **SC-009**: An administrator can find, copy, disable, and regenerate a channel address in under 1 minute.
- **SC-010**: At least 3 design partners have email-in active within the first month of rollout.

## Assumptions

- Email-in is in scope for channels only; direct messages by email, outbound notification changes, and full mail-client features are out of scope.
- The gateway's trusted mail server records sender-authentication results (SPF, DKIM, DMARC) for each message. Operators who cannot provide these can use only reply-token posting, so the feature defaults to the safe behavior.
- **Decision (PRD §6.2)**: The PRD treats the `From` header as identity because mail was delivered to the realm's gateway. That is not sufficient, since `From` can be forged by anyone who learns an address. This spec requires verified sender identity (FR-006).
- **Decision (PRD §6.3 / §10)**: Private channel addresses exist, but are visible only to people with access, and the token is regenerable. Cross-realm ambiguity is resolved by taking the realm from the recipient address.
- **Decision (PRD §6.5)**: The PRD asks to fetch images from internal and enterprise hosts. This is rejected for security reasons (server-side request forgery); only public hosts are supported. Customers needing internal images should attach them.
- **Decision (PRD §6.6)**: The PRD asks to quote the original content to the `From` address. This spec instead sends reasons only, to verified senders, to avoid leaking content and sending backscatter to forged addresses.
- **Decision (PRD §6.7)**: The PRD asks to route unmatched mail to a default `#email` channel. This spec routes it to an administrator-only record, so misdirected or hostile mail is not exposed to a shared channel or posted as the gateway.
- Unrecognized external senders (the "external partner without a seat") are not supported in this release. They can participate only via reply tokens issued to an account. Allowing admin-approved external senders is deferred.
- The default reply-token lifetime is 30 days. The PRD's "reply at leisure" is bounded to limit replay risk.
- Raw inbound MIME retention defaults to 7 days, per the PRD's open question.
- The existing email-mirror, missed-message reply, upload, thumbnailing, and rate-limiting capabilities are reused.
- The feature ships behind an instance-level enablement setting and per-channel enablement: Zulip Cloud first with three design partners, then self-hosted in Zulip Server 15.0.
- Existing channel email addresses keep working during migration, or are replaced with a clear transition (details for planning).
