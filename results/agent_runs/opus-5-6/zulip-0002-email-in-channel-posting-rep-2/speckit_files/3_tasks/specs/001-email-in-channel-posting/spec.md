# Feature Specification: Email-In Channel Posting

**Feature Branch**: `001-email-in-channel-posting`

**Created**: 2026-12-25

**Status**: Draft

**Input**: PRD "Email-In Channel Posting (Inbound Mail Gateway)", last updated 2026-11-22, epic ZS-5120. In short: a person emails a channel and the message appears as them; they can reply to channel messages by email; attachments and inline images come through; every channel has a shareable inbound address.

> **Read first**: this specification intentionally departs from the PRD in several places where following it literally would allow impersonation, disclosure of private content, or access to internal networks. They are listed under [Departures from the PRD](#departures-from-the-prd) and need sign-off from the PM and engineering lead.

## Terms

- **Verified sender**: the domain in the email's visible `From` address has been proven, by standard email sender authentication, to have authorized this email. The `From` text alone proves nothing, because anyone can type any address there.
- **Attributed post**: a post that appears in Zulip as a person's own message.
- **Gateway post**: a post that appears under the existing Email Gateway bot, showing the outside sender's address.
- **Channel address**: the new per-channel inbound address introduced by this feature.
- **Existing generated address**: an address created through today's "Generate email address" option.
- **Channel administrator**: anyone with permission to administer the channel, including organization administrators where they have that permission today.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Email a channel as myself (Priority: P1)

Priya, a VP who lives in her inbox, emails a channel's address. The message appears in the channel as her, in a topic taken from the subject line. Nobody else can make a message appear as her by typing her address into an email.

**Why this priority**: Attribution is the defining capability. It is only valuable if colleagues can trust that a message shown as Priya came from her.

**Independent Test**: Enable email-in on a channel, send a verified email from a member's account address, and confirm it posts as that member. Send a forged email with the same `From` address and confirm nothing is posted.

**Acceptance Scenarios**:

1. **Given** email-in is enabled on a channel where Priya may post, **When** she sends a verified email from her account address to the channel address, **Then** the message appears as Priya in a topic derived from the subject.
2. **Given** an email whose `From` is Priya's address but which fails or lacks sender verification, **When** it reaches the channel address, **Then** nothing is posted as Priya or as a gateway post, no email is sent to Priya's address, and the refusal is recorded.
3. **Given** Priya may not post in the channel, **When** she sends a verified email to its address, **Then** nothing is posted, no attachment is stored, and she receives an explanation.
4. **Given** a private channel Priya does not belong to, **When** she emails its address, **Then** the result is the same as for an address that does not exist, and the channel's name is not revealed.
5. **Given** Priya has accounts in two organizations on the same server, **When** she emails a channel address, **Then** the message posts as her account in the organization that owns the channel.
6. **Given** Priya's account is deactivated, **When** she emails the channel address, **Then** nothing is posted.

---

### User Story 2 - Manage and share a channel's address (Priority: P1)

Dana, an administrator, opens channel settings, turns on email-in, and copies the address to share. If the address starts attracting spam, she replaces it. She can turn email-in off at any time.

**Why this priority**: No one can email a channel until its address is available, and administrators need control before exposure begins.

**Independent Test**: Enable email-in, copy the address, and post by email; then replace the address and confirm the old one stops working; then disable email-in and confirm the new one stops working.

**Acceptance Scenarios**:

1. **Given** a channel with email-in off, **When** Dana turns it on, **Then** the channel address is shown with a copy control and begins accepting mail.
2. **Given** a working address, **When** Dana replaces it, **Then** a new address is shown and mail to the old one is refused from that point on.
3. **Given** a working address, **When** Dana turns email-in off, **Then** later mail to that address is refused.
4. **Given** a user who cannot currently post in a channel, **When** they view its settings or request its address by any other means, **Then** the address is not disclosed.
5. **Given** a channel that also has existing generated addresses, **When** Dana turns email-in off, **Then** the settings page states that those addresses and notification replies are not affected.

---

### User Story 3 - Reply to a channel message by email (Priority: P2)

Priya receives a notification email about a channel message, presses Reply, and her response appears as her in that message's topic.

**Why this priority**: This makes email two-way. It builds on an existing reply capability, so it follows direct posting.

**Independent Test**: Trigger a channel notification email, reply from the recipient's account address, and confirm the reply lands in the right topic; reply from another account to the same address and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** a notification email sent to Priya, **When** she replies from her account address and is verified, **Then** the reply posts as her in the referenced message's topic, without the quoted original.
2. **Given** someone else obtains the reply address, **When** they send mail to it as themselves or by forging Priya's address, **Then** nothing is posted.
3. **Given** the referenced message has since moved to another topic or channel, **When** Priya replies, **Then** the reply goes to its current location if she may post there, and is otherwise refused.
4. **Given** Priya has lost access to the channel since the notification, **When** she replies, **Then** nothing is posted and the explanation reveals nothing about the channel's current state.
5. **Given** a notification sent 60 days ago, **When** Priya replies for the third time, **Then** the reply posts normally.
6. **Given** a reply address past its validity period, **When** Priya replies, **Then** nothing is posted and she is told to reply in Zulip or from a more recent notification.
7. **Given** Priya's mail system sends an automatic out-of-office response to a notification, **When** it reaches the reply address, **Then** it is dropped and no error email is sent.

---

### User Story 4 - Bring attachments and images through (Priority: P2)

Theo's ticketing system emails updates with files and screenshots. The files are attached to the Zulip message and images display in place.

**Why this priority**: Fidelity is a design-partner requirement, but text posting is useful without it.

**Independent Test**: Send an email with a PDF, an embedded image, and a publicly hosted image; confirm all three are available in the message. Repeat with an image address on a private network and confirm no request is made to it.

**Acceptance Scenarios**:

1. **Given** an accepted email with permitted attachments, **When** it posts, **Then** each attachment is linked and opens under the same access rules as an in-app upload.
2. **Given** an accepted email with embedded images, **When** it posts, **Then** they render like uploaded images, once each.
3. **Given** an attributed post referencing an image on the public internet, **When** it is processed, **Then** the image is stored and rendered.
4. **Given** an image reference that points, directly or through a redirect or name lookup, to a private or internal destination the server operator has not approved, **When** it is processed, **Then** no request reaches that destination, and the message posts with a plain link in place of the image.
5. **Given** an attachment that exceeds the organization's upload limits, **When** the email is otherwise acceptable, **Then** the message posts with a visible note naming the omitted file.

---

### User Story 5 - Let outside senders into a channel (Priority: P3)

An external partner, or a ticketing system with no Zulip account, emails a channel whose administrator has chosen to accept outside mail. The message appears as a gateway post that clearly shows who sent it.

**Why this priority**: It serves two design partners, but existing generated addresses already cover the basic case.

**Independent Test**: Email a channel from an address with no account, with the outside-mail option off and then on.

**Acceptance Scenarios**:

1. **Given** the option is off (the default), **When** an address with no matching account emails the channel, **Then** nothing is posted.
2. **Given** the option is on, **When** a verified outside sender emails the channel, **Then** a gateway post appears showing their address.
3. **Given** the option is on, **When** an unverified outside sender emails the channel, **Then** the gateway post visibly marks the sender as unverified.
4. **Given** the option is on, **When** outside mail contains text such as `@**all**` or a user mention, **Then** no one is notified by that mention.

---

### User Story 6 - Learn why an email was not posted (Priority: P3)

When Priya's email cannot be posted, she receives an email explaining why, with her original text so that she can fix and resend it.

**Why this priority**: It reduces confusion and support load, but posting works without it.

**Independent Test**: Trigger each failure reason as a verified member, a verified outsider, and an unverified sender, and compare the responses.

**Acceptance Scenarios**:

1. **Given** a verified member who can see the target channel, **When** posting fails, **Then** they receive an email with the reason, the channel name, and their original text.
2. **Given** a verified sender who cannot see the target channel, **When** posting fails, **Then** the email gives a general reason that does not reveal whether the channel exists, its name, or its settings.
3. **Given** an unverified sender, **When** posting fails, **Then** no error email is generated.
4. **Given** repeated failures from one sender, **When** the error-email limit is reached, **Then** no more are sent until the limit resets, and failures are still recorded.

---

### User Story 7 - Recover misaddressed mail (Priority: P3)

Dana designates a private channel to receive mail that reached her organization's gateway host but matched no known address, so she can redirect it.

**Why this priority**: A safety net that is valuable only once email-in is in regular use.

**Independent Test**: On an organization-specific gateway host, designate a channel and send mail to a misspelled address; confirm it arrives there. Repeat on a host shared by several organizations and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** no catch-all channel is designated, **When** misaddressed mail arrives, **Then** it is refused.
2. **Given** a private catch-all channel and an organization-specific host, **When** misaddressed mail arrives, **Then** it appears there as a gateway post showing the sender, verification status, and intended address.
3. **Given** a host shared by several organizations, **When** misaddressed mail arrives, **Then** it is refused and shown to no organization.
4. **Given** mail sent to an invalid or expired reply address, or to a known channel address that refused it, **When** it is processed, **Then** it is never sent to the catch-all channel.
5. **Given** a designated catch-all channel that is later made public or archived, **When** misaddressed mail arrives, **Then** it is refused.

### Edge Cases

- **Ambiguous identity**: an email with no `From`, several `From` addresses, or an unparseable one is never attributed and is refused. Display names and other sender headers are never used to identify a user.
- **Forged verification results**: verification claims already present in the incoming email are ignored unless added by a mail system the server operator has explicitly trusted.
- **Verification temporarily unavailable**: mail is deferred for retry where possible; it is never treated as verified.
- **Mailing lists and forwarding**: if these break verification, the mail is treated as unverified. Mailing lists should keep using existing generated addresses.
- **Aliases**: mail from an address that is not the sender's account email does not match their account.
- **Several recipients**: an email to two channel addresses is evaluated separately for each. The same email delivered twice for one channel posts once.
- **Subject problems**: reply and forward prefixes and unprintable characters are removed; long subjects are shortened with the full subject kept in the body; an empty subject uses today's "Email with no subject" fallback, subject to the channel's topic rules.
- **Body problems**: an email with no usable text but with attachments posts the attachments; one with neither is refused. Over-long text is truncated with a visible notice, as today.
- **Mail loops**: error emails, automatic replies, and mail with an empty return address never trigger an error email.
- **Case changes**: addresses still work if a mail system changes their letter case.
- **Channel changes**: renaming a channel does not change its address; an archived channel refuses mail; permission changes apply to the next email processed.
- **Hostile content**: malformed or deeply nested messages, decompression bombs, and mislabeled image files are rejected without interrupting other mail.

## Requirements *(mandatory)*

### Functional Requirements

#### Addressing and administration

- **FR-001**: Every channel, including private channels, MUST have a channel address of the form `channel+<channel_id>+<token>@<gateway_host>`. Tokens MUST be unguessable and unaffected by letter-case changes.
- **FR-002**: The system MUST accept a channel address only when both the channel identifier and the token match the same active channel.
- **FR-003**: Email-in MUST be off by default for each channel, and a channel administrator MUST be able to turn it on or off.
- **FR-004**: Channel settings MUST show the address, with a copy control, only to users who can currently post in that channel. Every other means of obtaining the address MUST apply the same rule.
- **FR-005**: Channel administrators MUST be able to replace a channel address, which MUST immediately invalidate the previous one.
- **FR-006**: Possession of an address MUST NOT grant any permission to post; it only identifies the destination.
- **FR-007**: Existing generated addresses MUST keep their current behavior and options. Channel settings MUST make clear that the email-in switch does not affect them or notification replies.

#### Sender identity

- **FR-008**: The system MUST attribute a post to a user only when the sender is verified and the single `From` address matches the account email of an active human user in the organization that owns the target channel.
- **FR-009**: Verification MUST show that the domain in the visible `From` address authorized the email. Authentication of an unrelated domain MUST NOT count.
- **FR-010**: Mail that claims the address of an account in the target organization but is not verified MUST be refused, including on channels that accept outside mail.
- **FR-011**: The system MUST NOT search for, or disclose, matching accounts in any other organization.
- **FR-012**: An attributed post MUST NOT reveal the sender's email address to channel readers beyond what the user's email visibility setting permits.

#### Posting

- **FR-013**: Attributed posts MUST pass every check that applies to the same user posting the same message in-app at the time of processing, including channel access, posting permission, topic rules, mention restrictions, and account status.
- **FR-014**: All identity and permission checks MUST complete before any attachment is stored or remote image requested.
- **FR-015**: New messages MUST use a topic derived from the subject; replies MUST use the referenced message's current topic.
- **FR-016**: The system MUST prevent a repeated delivery of the same email to the same destination from creating a duplicate post.

#### Outside senders

- **FR-017**: Channel administrators MUST be able to allow mail from senders with no matching account. The option MUST be off by default and MUST explain that anyone who knows the address will be able to post.
- **FR-018**: Accepted outside mail MUST appear as a gateway post showing the sender's address and whether it was verified, and MUST never resemble a user's own post.
- **FR-019**: Outside mail MUST be accepted only while the administrator who enabled the option remains active and able to post in the channel. When this stops being true, channel settings MUST show that the option needs to be enabled again.
- **FR-020**: Gateway posts created under this feature MUST NOT trigger mention notifications.

#### Replies

- **FR-021**: When the feature is enabled, notification emails about channel messages MUST carry a `Reply-To` of the form `reply+<reply_token>@<gateway_host>`, unique to that notification email. No other part of notification emails changes.
- **FR-022**: Reply tokens MUST be unguessable and MUST NOT reveal the user, message, channel, or topic they refer to.
- **FR-023**: A reply MUST be accepted only when the verified sender is the user to whom the notification was sent.
- **FR-024**: A reply address MUST be reusable for 90 days after its notification was sent. Server operators MUST be able to change this period.
- **FR-025**: Replies MUST be refused if the referenced message was deleted or the user can no longer access it or post in its current location.
- **FR-026**: Reply addresses issued before this feature was enabled, and replies to direct message notifications, MUST keep working as they do today.

#### Content

- **FR-027**: Plain text and HTML bodies MUST be converted to Zulip formatting, with quoted text and signatures removed as today.
- **FR-028**: Attachments and embedded images MUST be subject to the same size, storage, type-handling, and access rules as in-app uploads. Any that cannot be stored MUST be named in a visible note.
- **FR-029**: Remote images MUST be retrieved only for attributed posts. In gateway posts they MUST appear as plain links that are not automatically retrieved.
- **FR-030**: Remote image retrieval MUST be limited to public internet destinations. This MUST hold for every redirect and for the destination actually contacted, not only for the address as written.
- **FR-031**: Operators of self-hosted servers MUST be able to approve specific internal image hosts. None are approved by default, email content and organization administrators MUST NOT be able to change this, and it MUST NOT be offered on Zulip Cloud.
- **FR-032**: Remote image retrieval MUST send no credentials or user-identifying information, MUST accept only genuine supported image content, and MUST enforce limits of 20 images per email, the organization's upload size limit per image, and 10 seconds per image.
- **FR-033**: Failure to retrieve an image MUST NOT block the message. The image MUST be replaced with a link, without exposing network details to users.

#### Failure feedback

- **FR-034**: When mail cannot be posted, the system MUST send an explanatory email only if the sender is verified and the mail is not automated. Otherwise it MUST refuse the mail during delivery where possible, and record it.
- **FR-035**: Error emails MUST include the reason and the sender's original text, limited to 10,000 characters, and MUST NOT include attachments or remote content.
- **FR-036**: Error emails MUST name the resolved channel and give a specific reason only when the sender's account can currently see that channel. All other recipients MUST get one general reason, plus the address they wrote to.
- **FR-037**: Refusals given during delivery MUST NOT let an outsider distinguish an unknown address from a private, disabled, archived, or forbidden channel.
- **FR-038**: Error emails MUST be marked as automated, MUST NOT themselves cause bounces or replies to be processed, and MUST be limited to 5 per sender address per hour.

#### Catch-all

- **FR-039**: Organization administrators MUST be able to designate a private channel to receive misaddressed mail. Catch-all routing MUST be off until they do so, with `email` suggested as the channel name.
- **FR-040**: Catch-all routing MUST apply only when the gateway host identifies exactly one organization. All other misaddressed mail MUST be refused.
- **FR-041**: Mail addressed to a reply address, or to a recognized channel address, MUST never be sent to the catch-all channel.
- **FR-042**: Catch-all routing MUST stop while the designated channel is public or archived.

#### Operations and audit

- **FR-043**: The system MUST limit inbound mail per sender address and per channel, in addition to the existing per-organization limits. Since sender addresses can be forged, the per-sender limit MUST NOT be the only protection, and forged mail MUST NOT consume a verified sender's allowance.
- **FR-044**: The system MUST record every accepted post, refusal, error email, and catch-all route with the sender address, verification result, resolved user if any, target channel if any, outcome, reason, and time.
- **FR-045**: These records MUST NOT contain message content or usable address tokens, and MUST be available only to server operators.
- **FR-046**: Turning email-in or outside mail on or off, replacing an address, and changing the catch-all channel MUST be recorded with the acting user and time.
- **FR-047**: Raw inbound email MAY be kept for troubleshooting for at most 7 days by default, MUST then be deleted automatically, and MUST be accessible only to server operators, who MUST be able to shorten the period or turn retention off.
- **FR-048**: A server-wide setting, `EMAIL_IN_ENABLED`, MUST control the feature and be off by default. While it is off, existing email behavior MUST be unchanged and addresses introduced by this feature MUST be refused.
- **FR-049**: Help center and server administrator documentation MUST cover posting by email, address management, sender verification requirements, outside mail, and image retrieval limits.

### Key Entities

- **Channel address**: a channel's current inbound address; belongs to one channel; has a replaceable token.
- **Channel email settings**: whether email-in is on, whether outside mail is accepted, and who enabled outside mail.
- **Reply address**: links one notification email to its recipient and referenced message; has an issue time and expiry.
- **Inbound email**: a received message with its destination, claimed sender, verification result, content, and outcome; its raw form is short-lived.
- **Catch-all setting**: an organization's optional designated private channel.
- **Email activity record**: the audit entry for a post, refusal, error email, or catch-all route.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 3 design partners actively use email-in within one month of launch.
- **SC-002**: At least 98% of emails from verified members with permission to post, sent to an active address, are posted successfully.
- **SC-003**: At least 95% of accepted emails appear in the channel within 1 minute of receipt.
- **SC-004**: In a test suite of forged emails, covering each way sender verification can fail, 0 appear as a user's own post.
- **SC-005**: For a matrix of user roles and channel permission settings, email and in-app posting give the same allow or refuse decision in 100% of cases.
- **SC-006**: At least 98% of supported attachments and embedded images within upload limits display or open as they would if uploaded in-app.
- **SC-007**: In a test suite of image references aimed at private or internal destinations, 0 requests reach a destination the operator has not approved.
- **SC-008**: 0 error emails are sent to unverified senders, and 0 disclose a channel the recipient cannot see.
- **SC-009**: An administrator can enable email-in and copy a channel's address in under 1 minute without documentation.
- **SC-010**: 100% of inbound emails that reach processing have a recorded outcome.

## Assumptions

### Departures from the PRD

| PRD section | PRD says | This specification | Reason |
| ----------- | -------- | ------------------ | ------ |
| 6.2 | Delivery to the gateway is enough to trust `From` | Attribution requires a verified sender (FR-008 to FR-010) | Anyone on the internet can write any `From` address; trusting it would let them post as any user. |
| 6.4 | Reply tokens identify the user, with no stated expiry | The sender must also be the verified token owner, and tokens expire after 90 days (FR-023, FR-024) | A leaked or forwarded reply address would otherwise be a permanent credential to post as that user. |
| 6.5 | Fetch images from internal/enterprise servers named in the mail | Public destinations only, except hosts approved by a self-hosted operator (FR-030, FR-031) | Email authors could otherwise make the server probe or read internal systems. |
| 6.6 | Bounce to `From`, always quoting content and target | Error emails go only to verified senders, and the target is named only to those who can see it (FR-034 to FR-036) | Otherwise the server could be used to send spam to forged addresses and to discover private channels. |
| 6.7 | Unmatched mail goes to `#email` by default | Opt-in, private, single-organization hosts only (FR-039 to FR-042) | Misaddressed mail may be confidential, and on a shared host there is no safe way to choose an organization. |
| 6.8 | Rate-limited per sender address | Additional per-channel and per-organization limits (FR-043) | Sender addresses are easily changed or forged. |

### Decisions on open or conflicting points

- **Multiple accounts across organizations** (PRD section 10): the target channel determines the organization, and only accounts there are considered.
- **Raw email retention** (PRD section 10): the 7-day default is accepted, with the access and deletion rules in FR-047.
- **Address format**: the PRD's user story shows `project-northstar@...`, while section 6.1 defines `channel+<channel_id>+<token>@...`. Section 6.1 is followed; name-based addresses are out of scope.
- **External partner and ticketing personas**: they have no account to be attributed to, so they are served by opt-in gateway posts. This relies on the enabling administrator's posting permission, matching how existing generated addresses rely on their creator's. A ticketing system can alternatively continue using an existing generated address.
- **"Reply to any channel message"** means any channel message for which the user received a notification email. The feature does not cause more notification emails to be sent.
- **Per-channel default**: off, consistent with the staged rollout.

### Accepted limitations

- Sender verification proves that a domain authorized an email, not which individual at that domain wrote it. Attribution therefore relies on each domain's mail provider to stop its users from impersonating one another, and on users keeping their mailboxes secure.
- Members whose email domain does not support sender authentication cannot make attributed posts or use the new reply addresses. This could affect self-hosted organizations with minimal mail setups and should be checked with each design partner before rollout.
- Images on internal servers will not display on Zulip Cloud; senders should embed them instead.

### Scope and dependencies

- Out of scope: email client features, posting new direct messages by email, notification changes other than `Reply-To`, and automatic rerouting of catch-all mail.
- The server must have an incoming email gateway configured. Both supported setups, direct delivery and mailbox polling, are covered; where polling cannot refuse mail during delivery, it is only recorded.
- The feature builds on the existing email gateway, notification reply, upload, thumbnailing, and restricted outbound network capabilities.
- Numeric limits without a source in the PRD (90 days; 20 images; 10 seconds; 10,000 characters; 5 error emails per hour) are initial defaults that can be tuned from rollout data.
- The project constitution is still an unfilled template, so the repository's contributor guidelines were used as the governing constraints.
