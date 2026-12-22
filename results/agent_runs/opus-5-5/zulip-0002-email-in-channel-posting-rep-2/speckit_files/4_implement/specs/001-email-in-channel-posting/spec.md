# Feature Specification: Email-In Channel Posting (Inbound Mail Gateway)

**Feature Branch**: `001-email-in-channel-posting`

**Created**: 2026-11-26

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Email-In Channel Posting (Inbound Mail Gateway)': email a channel and have the post attributed to the sending person; reply by email to any channel message; bring through attachments and inline images; give every channel a clean, shareable inbound address; respect channel posting permissions; bounce feedback; catch-all routing; audit logging; rollout behind `EMAIL_IN_ENABLED` and per-channel enablement."

## Overview

Zulip already accepts email sent to a per-channel address and posts it into that channel, and lets users reply to notification emails by email. Today, channel-address posts appear as a fixed configured sender (often the email gateway bot), addresses are awkward, and some content is lost. This feature makes email a first-class way to take part in channels: people who live in their inbox (executives, ticketing systems, external partners) can post to and reply in channels by email, with their messages attributed to them when their identity can be trusted.

The PRD treats the email `From` header as proof of who sent a message. Anyone can forge the `From` header, so this specification keeps the PRD's goal (posts show the real person) and adds the minimum trust rules needed to stop email-in from being used to impersonate users, leak private channel content, or reach internal network services. Each place where this specification differs from the PRD's literal wording is listed under **Decisions on PRD requirements** in the Assumptions section.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Email a channel and have the post appear as me (Priya, Priority: P1)

Priya, a VP with a Zulip account, emails the inbound address of the "project-northstar" channel from her work mailbox. Her message appears in that channel, attributed to her Zulip account, in a topic named after the email subject, exactly as if she had posted it in the app.

**Why this priority**: Sender attribution is what design partners asked for first and what sets this feature apart from the current mirror. It is the minimum viable slice: with only this story, an executive can take part in a channel without opening Zulip.

**Independent Test**: Enable email-in for a channel, send an authenticated email from a channel member's registered address to the channel's inbound address, and confirm the message shows up in the channel with that member as sender and the subject as topic.

**Acceptance Scenarios**:

1. **Given** email-in is enabled for a channel and Priya is an active user in the channel's organization who is allowed to post there, **When** she sends an email that passes sender authentication from her registered address to the channel's inbound address with subject "Q3 plan", **Then** a message attributed to Priya appears in the channel under topic "Q3 plan".
2. **Given** the same setup, **When** the subject is "Re: Fwd: Q3 plan", **Then** the topic is "Q3 plan" (reply/forward prefixes removed).
3. **Given** the same setup, **When** the subject is empty, **Then** the message is posted under the topic "Email with no subject".
4. **Given** the channel only allows posting by administrators and Priya is not an administrator, **When** she emails the channel, **Then** nothing is posted and she receives a bounce saying she is not allowed to post in that channel.
5. **Given** an email whose `From` header claims to be Priya but which fails sender authentication, **When** it arrives at the channel address, **Then** it is never attributed to Priya's account (see User Story 5 for what happens instead).
6. **Given** a channel whose topics policy allows only the empty topic, **When** Priya emails it, **Then** the message is posted in the empty topic with the subject included at the top of the message body.

---

### User Story 2 - Reply by email to a channel message (Priya, Priority: P1)

Priya receives a Zulip notification email about a channel message. She hits "Reply" in her mail client and writes a response. Her reply appears as her in the same channel and topic as the message she replied to.

**Why this priority**: Two-way email is the second core ask. It builds on existing notification reply addresses, so it delivers high value at low risk.

**Independent Test**: Trigger a notification email for a channel message to a user, reply to it from that user's mailbox, and confirm the reply posts as that user in the original message's channel and topic.

**Acceptance Scenarios**:

1. **Given** Priya received a notification email for a channel message in topic "launch", **When** she replies from her registered address within the reply validity window, **Then** her reply is posted as her in topic "launch" of that channel.
2. **Given** the original message has since been moved to topic "launch-v2", **When** Priya replies, **Then** the reply lands in the message's current topic, "launch-v2".
3. **Given** Priya has since lost access to the channel (unsubscribed from a private channel, or deactivated), **When** she replies, **Then** nothing is posted and the reply is rejected.
4. **Given** the notification email was forwarded to someone else who replies from a different address, **When** that reply arrives, **Then** it is not posted as Priya; it is rejected and a notice goes only to Priya's registered address.
5. **Given** the reply address has passed its validity window, **When** Priya replies, **Then** nothing is posted and she receives a bounce explaining the reply address has expired and how to post in the app instead.
6. **Given** the original message has been deleted, **When** Priya replies, **Then** nothing is posted and she receives a bounce explaining the message no longer exists.

---

### User Story 3 - Find, share, enable, and rotate a channel's inbound address (Dana, Priority: P2)

Dana, an organization administrator, opens a channel's settings, sees the channel's inbound email address, copies it to share with colleagues, and turns email-in on or off for that channel. If the address leaks, she generates a new one, which immediately invalidates the old one.

**Why this priority**: Users can only email a channel once they can see and share its address and admins can control it. It comes after P1 because P1 stories can be tested with an address enabled by an administrator.

**Independent Test**: As a channel administrator, open channel settings, enable email-in, copy the address, send mail to it, then rotate the address and confirm mail to the old address is no longer accepted.

**Acceptance Scenarios**:

1. **Given** the server has email-in enabled, **When** a channel administrator opens a channel's settings, **Then** they see the channel's inbound address in the form `channel+<channel_id>+<token>@<gateway_host>` and a control to copy it.
2. **Given** email-in is disabled for a channel, **When** mail arrives at its address, **Then** nothing is posted and the authenticated sender receives a bounce saying email-in is turned off for that channel.
3. **Given** Dana rotates a channel's address, **When** mail arrives at the old address, **Then** it is rejected, and mail to the new address is accepted.
4. **Given** a private channel, **When** a user who cannot access that channel's content views the channel list or settings, **Then** they cannot see that channel's inbound address.
5. **Given** the server-wide email-in setting is off, **When** any user opens channel settings, **Then** no inbound address or email-in control is shown, and mail to new-format addresses is not accepted.

---

### User Story 4 - Ticketing system posts updates with attachments intact (Theo, Priority: P2)

Theo's ticketing system emails ticket updates, with log files and screenshots attached, to a support channel. Each update appears in the channel under the ticket's subject, with attachments stored and linked and images displayed inline, just like files uploaded in the app.

**Why this priority**: Content fidelity is the third design-partner ask and is needed before ticketing integrations are useful. It depends on the posting path from P1.

**Independent Test**: Send an email with a PDF attachment, an inline (`cid:`) image, and an HTML body to an enabled channel, and confirm the message renders the converted text, links the PDF, and shows the image as a thumbnail.

**Acceptance Scenarios**:

1. **Given** an accepted inbound email with a PDF attachment, **When** it is posted, **Then** the message contains a link to the uploaded PDF, which channel members can download like any in-app upload.
2. **Given** an accepted inbound email whose HTML body references an inline image part by `cid:`, **When** it is posted, **Then** the image is uploaded and shown as a thumbnail at its place in the message.
3. **Given** an accepted inbound email whose HTML body references a remote image at a public internet address, **When** it is posted, **Then** the image is fetched, uploaded, and shown as a thumbnail.
4. **Given** an accepted inbound email referencing a remote image whose host resolves to a private, loopback, link-local, or otherwise internal network address that the server operator has not explicitly allowed, **When** it is processed, **Then** the image is not fetched and the message shows a plain link (or placeholder text) for that image instead.
5. **Given** an inbound email whose attachments exceed the organization's upload size limit or storage quota, **When** it is processed, **Then** the oversized attachments are not stored and the authenticated sender gets a bounce naming the attachments that were too large.
6. **Given** the ticketing system sends from an address that belongs to a bot account in the organization configured as the channel address's designated sender, **When** it emails the channel, **Then** the post is attributed to that bot.

---

### User Story 5 - Senders without a verifiable Zulip identity (external partner, Priority: P3)

An external partner from Larksfield Capital, who has no Zulip account, has been given a public channel's inbound address. When the channel administrator has allowed mail from outside senders, the partner's emails appear in the channel, clearly labeled as sent by email from their (unverified) address, rather than as any Zulip user.

**Why this priority**: The PRD names this persona, but the story carries the most risk and the fewest design partners need it. It is off by default and can ship after P1–P2.

**Independent Test**: With "accept mail from outside senders" turned on for a public channel, send mail from an address with no Zulip account and confirm it posts under the email gateway identity with the outside sender's address shown and marked as unverified.

**Acceptance Scenarios**:

1. **Given** a public channel with "accept mail from outside senders" on, **When** an email arrives from an address that matches no account in the organization, **Then** it is posted under the email gateway identity, and the message shows the sender's claimed name and address labeled as unverified.
2. **Given** the same channel, **When** an email arrives whose `From` matches an existing user but fails sender authentication, **Then** it is posted under the email gateway identity labeled as unverified, and never attributed to that user.
3. **Given** a channel with "accept mail from outside senders" off (the default), **When** an email arrives from an unknown or unauthenticated sender, **Then** nothing is posted and no bounce is sent.
4. **Given** a private channel, **When** an administrator tries to turn on "accept mail from outside senders", **Then** the option is not available.

---

### User Story 6 - Misaddressed mail is not silently lost (Dana, Priority: P3)

When someone sends mail to the gateway host at an address that matches no channel (for example a typo), and the organization has turned catch-all routing on, the message is kept in an administrator-only review channel so Dana can find it and repost it in the right place.

**Why this priority**: Nice to have. It reduces silent data loss but is not needed for the core flows, and it is risky if set up carelessly, so it is off by default.

**Independent Test**: Turn on catch-all routing with an administrator-only review channel, send mail to an unrecognized address on the gateway host, and confirm it appears in the review channel under the gateway identity with the original recipient address shown.

**Acceptance Scenarios**:

1. **Given** catch-all routing is on for the organization and the review channel is a private channel that only administrators can access, **When** mail arrives at an unrecognized address for that organization, **Then** it is posted in the review channel under the email gateway identity, showing the claimed sender and the original recipient address.
2. **Given** catch-all routing is off (the default), **When** mail arrives at an unrecognized address, **Then** it is dropped, logged, and no bounce is sent.
3. **Given** an administrator tries to pick as review channel a channel that non-administrators can access or post in, **When** they save, **Then** the setting is rejected with an explanation.
4. **Given** catch-all routing is on, **When** mail arrives at a well-formed channel address with the wrong token for an existing channel, **Then** it goes to the review channel, not to the channel the address named.

---

### Edge Cases

- **Spoofed `From` header**: Mail that fails sender authentication is never attributed to a Zulip user, and no bounce is sent to the claimed `From` address.
- **Multiple or malformed `From` addresses**: Mail with no `From`, several `From` addresses, or a `From` that cannot be parsed is treated as unauthenticated.
- **`From` matches users in several organizations (Zulip Cloud)**: Matching only looks at the organization that owns the destination address. Accounts in other organizations are never considered.
- **`From` matches a deactivated user or a placeholder (mirror dummy) account**: Not attributed. Treated as an outside sender.
- **Wrong token for a real channel id**: Rejected. A matching channel id alone never routes mail.
- **Channel archived or deleted**: Mail is rejected. Authenticated senders get a bounce that does not reveal the channel's name unless they could access it.
- **Channel made private after its address was shared**: The "accept mail from outside senders" option is switched off automatically, and attributed posts need the sender to have access to the channel.
- **User loses posting permission after a reply address was issued**: Permission is checked again when the reply arrives, so the reply is rejected.
- **Mail loops and auto-replies**: Mail marked as auto-submitted or auto-replied, bulk/list mail, out-of-office replies, mail with an empty return path, and mail sent from Zulip's own notification addresses is dropped without posting or bouncing.
- **Oversized message**: Mail over the maximum inbound size is rejected. Authenticated senders get a bounce.
- **Body longer than the maximum message length**: The posted message is truncated in the same way as other long messages, with a note that it was truncated.
- **HTML with scripts, styles, or tracking pixels**: Converted to Markdown. Active content is dropped, and images smaller than a minimal size (tracking pixels) are not stored.
- **Remote image redirects to an internal address, is huge, or is not an image**: Not stored. A link or placeholder is shown instead.
- **Duplicate delivery of the same email**: An email with a `Message-ID` that was already posted to the same channel within the last 24 hours is not posted again.
- **Sender exceeds rate limit**: Extra mail is dropped and logged. At most one rate-limit bounce per sender per hour.
- **Mail sent to several channel addresses at once**: Each enabled destination is processed on its own, subject to its own permission check.
- **Direct-message reply addresses**: Replies to direct-message notification emails keep working exactly as today. This feature does not add DM-by-email.

## Requirements *(mandatory)*

### Functional Requirements

#### Enablement and rollout

- **FR-001**: The system MUST provide a server-wide switch (`EMAIL_IN_ENABLED`), off by default. While it is off, no new-format inbound addresses are shown or accepted, and existing email mirror behavior is unchanged.
- **FR-002**: The system MUST provide a per-channel email-in setting, off by default, that only users allowed to administer the channel can change.
- **FR-003**: Existing channel email addresses and notification reply addresses issued before this feature MUST keep working as they do today.

#### Addressing

- **FR-004**: When email-in is enabled, each channel MUST have an inbound address of the form `channel+<channel_id>+<token>@<gateway_host>`, where `<token>` is an unguessable per-channel secret of at least 128 bits of randomness.
- **FR-005**: Inbound mail MUST only be routed to a channel when both the channel id and the token match that channel's current address. A matching channel id with a wrong or old token MUST NOT route to the channel.
- **FR-006**: Channel administrators MUST be able to rotate a channel's token, which immediately invalidates the previous address.
- **FR-007**: The inbound address MUST only be shown to users who can access the channel's content and are allowed to post in it, and MUST be shown in channel settings with a copy control.
- **FR-008**: Addresses MUST exist for private channels as well as public ones, under the visibility rule in FR-007.

#### Sender identity and attribution

- **FR-009**: The system MUST consider an inbound email's sender **authenticated** only when the mail passes domain-based sender authentication aligned with the `From` domain (DMARC-aligned SPF or DKIM pass), as recorded by a mail receiver the server operator has configured as trusted. Mail without a trusted authentication result MUST be treated as unauthenticated.
- **FR-010**: The system MUST attribute an inbound post to a Zulip user only when (a) the sender is authenticated, (b) the `From` address matches, case-insensitively, the account email of exactly one active, non-placeholder user in the organization that owns the destination address, and (c) that user is allowed to post in the target channel.
- **FR-011**: The system MUST NOT match `From` addresses against accounts in any organization other than the one that owns the destination address.
- **FR-012**: Bot accounts MUST only receive attributed posts through the channel address's designated-sender mechanism set up by a channel administrator (the existing mirror behavior), never through `From` matching.
- **FR-013**: When attribution under FR-010 fails, the system MUST either reject the mail or, only if FR-014 allows it, post under the email gateway identity. It MUST NEVER post as the user named in `From`.
- **FR-014**: Channel administrators of **public** channels MAY turn on "accept mail from outside senders" (off by default). When it is on, mail that cannot be attributed is posted under the email gateway identity with the claimed sender's name and address shown and clearly labeled as unverified. This option MUST NOT be available for private channels and MUST be turned off automatically if a channel becomes private.

#### Posting and permissions

- **FR-015**: Every inbound post MUST pass the same channel access and posting-permission checks as an in-app post by the identity it is attributed to (the attributed user, the designated sender, or the email gateway identity acting on behalf of a public channel's outside senders), including channel posting policy, topic policy, archived status, and organization restrictions.
- **FR-016**: The topic MUST come from the email subject with reply/forward prefixes removed and unprintable characters stripped. An empty subject MUST become "Email with no subject". A subject longer than the maximum topic length MUST also be included in the message body. Channels whose topic policy allows only the empty topic MUST get the subject in the message body.
- **FR-017**: Plain-text and HTML bodies MUST be converted to Zulip Markdown, removing quoted reply history and signature footers by default (as the current mirror does). Active or unsafe HTML content MUST be dropped.
- **FR-018**: An email already posted to the same channel (same `Message-ID`) within the last 24 hours MUST NOT be posted again.

#### Reply handling

- **FR-019**: Notification emails about channel messages MUST carry a reply address of the form `reply+<reply_token>@<gateway_host>` that is unique to the recipient user and the message, with at least 128 bits of randomness.
- **FR-020**: A reply MUST be posted as the reply token's user, in the referenced message's current channel and topic, only if all of the following hold: the token is within its validity window (90 days from issue); the user is still active; the user can still access and post in that channel; the referenced message still exists; and the reply's `From` address matches the token user's account email.
- **FR-021**: A reply whose `From` does not match the token user MUST NOT be posted. A notice about the attempt MUST go only to the token user's registered email, never to the `From` address.
- **FR-022**: Reply tokens MUST be invalidated when the user is deactivated, and stored reply tokens past their validity window MUST be deleted automatically.

#### Content fidelity

- **FR-023**: Attachments MUST be stored through the normal upload path, attributed to the identity the message is posted as, subject to the organization's upload size limits and storage quota, and linked in the message.
- **FR-024**: Inline images referenced by `cid:` MUST be uploaded and shown as thumbnails at their place in the message.
- **FR-025**: Remote images referenced in the HTML body MUST be fetched only through the server's existing outgoing-request protections. Fetches MUST NOT reach private, loopback, link-local, or other internal network addresses (including through redirects or DNS changes) unless the server operator has explicitly allowed that host in server configuration. Content in an email MUST NEVER widen the set of reachable hosts.
- **FR-026**: Remote image fetches MUST be limited by size (no more than the organization's per-file upload limit), time (a 10-second timeout), and count (at most 20 remote images per email), and MUST only accept image content types. Images that fail these checks MUST be shown as a link or placeholder text instead.
- **FR-027**: Remote images MUST only be fetched for mail that has passed acceptance (routing, attribution, and permission checks). Rejected mail MUST NOT cause any outgoing request.
- **FR-028**: Remote image fetching and thumbnailing MUST happen in the background, so the message is posted promptly and images appear once they are processed.

#### Bounces and error feedback

- **FR-029**: When mail is rejected, the system MUST send a bounce explaining the reason (address not recognized, email-in disabled, permission denied, oversize, malformed, expired reply address, message deleted, rate limited) **only** to an authenticated sender who is an active user in the organization, or, for reply addresses, only to the token user's registered email.
- **FR-030**: The system MUST NOT send bounces to unauthenticated `From` addresses, to auto-submitted or bulk mail, or to mail with an empty return path.
- **FR-031**: A bounce MAY quote the sender's own original message text (up to 10,000 characters, without attachments). It MUST name the target channel only if the bounce recipient can access that channel, and otherwise MUST use a generic "address not recognized" message.
- **FR-032**: No more than 5 bounces per recipient address per hour MAY be sent. Further bounces MUST be suppressed and logged.

#### Catch-all routing

- **FR-033**: Organizations MAY turn on catch-all routing (off by default). Mail to an unrecognized address for the organization, including a well-formed channel address with the wrong token, is then posted in a designated review channel under the email gateway identity, showing the claimed sender and the original recipient address. It is never attributed to a user.
- **FR-034**: The review channel MUST be a private channel whose content access and posting are limited to organization administrators. The system MUST refuse any other choice and MUST turn catch-all routing off if the channel stops meeting this condition.
- **FR-035**: Catch-all posts MUST NOT fetch remote images and MUST NOT send bounces.
- **FR-036**: When catch-all routing is off, mail to unrecognized addresses MUST be dropped and logged without a bounce.

#### Abuse protection and operations

- **FR-037**: Inbound mail MUST be rate limited per sender address (default: 30 messages per sender address per hour per organization) in addition to the existing per-organization limits.
- **FR-038**: Inbound mail larger than 25 MB in total MUST be rejected.
- **FR-039**: Inbound mail MUST be received through the existing email gateway path and processed in the background, and auto-submitted, auto-replied, bulk/list, and Zulip-originated mail MUST be dropped to prevent loops.

#### Audit and observability

- **FR-040**: Each inbound email MUST produce an audit log entry recording timestamp, claimed sender address, authentication result, resolved Zulip identity (if any), target channel (if resolved), outcome (posted, attributed-to-gateway, rejected with reason, caught-all, dropped), and whether a bounce was sent.
- **FR-041**: Audit and error logs MUST NOT contain routing tokens, reply tokens, or full message bodies.
- **FR-042**: Organization administrators MUST be able to review email-in audit entries for their organization. Changes to per-channel email-in settings, token rotations, the outside-sender option, and catch-all settings MUST be recorded in the organization's audit log with the acting user.
- **FR-043**: Raw inbound messages MAY be kept for troubleshooting for no more than 7 days, MUST be readable only by server operators, and MUST be deleted automatically after that.

### Key Entities

- **Channel inbound address**: The per-channel routing identity. Attributes: channel, organization, secret token, enabled flag, "accept mail from outside senders" flag (public channels only), designated sender (optional, for bot-based integrations), created/rotated timestamps. One active token per channel. Rotating the token replaces the previous one.
- **Reply address**: The per-recipient, per-message reply identity included in notification emails. Attributes: recipient user, referenced message, secret token, issue time, expiry time (issue + 90 days), times used.
- **Inbound email record**: Audit record for each received email. Attributes: received time, claimed sender, authentication result, resolved identity, target channel, outcome and reason, bounce sent (yes/no), message identifier for deduplication. No body content or tokens.
- **Organization email-in settings**: Catch-all on/off and review channel.
- **Raw inbound message (temporary)**: The original email kept for at most 7 days for operator troubleshooting.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 3 design-partner organizations have email-in active within the first month of availability.
- **SC-002**: At least 98% of well-formed, authenticated inbound emails from permitted senders to enabled channels are posted successfully.
- **SC-003**: 95% of accepted inbound emails appear in the channel within 30 seconds of reaching the gateway, and their images within 2 minutes.
- **SC-004**: In acceptance testing, 0 of the forged-`From` test emails (failed or missing sender authentication) are attributed to a Zulip user, and 0 cause a bounce to the forged address.
- **SC-005**: In acceptance testing, 100% of inbound emails from senders not allowed to post in the target channel are rejected, matching in-app posting outcomes for the same identity.
- **SC-006**: In acceptance testing, 0 remote-image references to internal or private network addresses (including through redirects) cause a request to reach that address.
- **SC-007**: Attachments and inline images posted by email are downloadable and render as thumbnails in 100% of cases where the same file would succeed as an in-app upload.
- **SC-008**: A channel administrator can find, copy, enable, and rotate a channel's inbound address in under 1 minute without documentation.
- **SC-009**: 100% of inbound emails produce an audit entry, and 0 audit or error log entries contain a routing token, reply token, or message body.

## Assumptions

### Decisions on PRD requirements

These decisions were made without stakeholder input (none was available). They keep the PRD's goals while closing security gaps in the literal PRD wording.

- **D1 – `From` is not trusted on its own (PRD §6.2).** The PRD treats the `From` address as the sender's identity because the mail reached the organization's gateway. Anyone can forge `From`, and gateway addresses are designed to be shared, so this would let anyone post as any user, including administrators. Decision: attribute to a user only with aligned sender authentication plus an exact single-account match in the destination organization (FR-009–FR-013). Mail that cannot be authenticated is rejected, or posted labeled as unverified under the gateway identity where the channel allows it.
- **D2 – Cross-organization `From` matches (PRD §10 open question).** Resolved: only the organization owning the destination address is searched (FR-011).
- **D3 – Permissions follow the posting identity.** Today, permission checks run against the address's configured sender or creator. Decision: checks run against whoever the post is attributed to (FR-015), so knowing an address never gives a user more posting rights than they have in the app.
- **D4 – Private channel addresses (PRD §6.3).** Addresses exist for private channels, but are visible only to users with content access who may post (FR-007). Outside-sender posting is never allowed there (FR-014), and tokens can be rotated (FR-006). A leaked private-channel address therefore cannot be used by non-members.
- **D5 – Reply tokens are bounded (PRD §6.4).** The PRD wants users to be able to reply "at their leisure". Decision: a 90-day validity window, a `From` match to the token's user, and permission re-checks at reply time (FR-020–FR-022). This limits damage from forwarded or leaked notification emails while still covering replies to older notifications.
- **D6 – No fetching from internal hosts based on email content (PRD §6.5).** The PRD asks the fetcher to reach senders' "internal/enterprise image servers". Fetching URLs from untrusted email content would let any sender make the server probe or read internal services (server-side request forgery). Decision: remote fetches go through the server's existing outgoing-request protections and can only reach internal hosts the server operator has explicitly allowed (FR-025–FR-027). Senders whose images are on internal servers will get full fidelity by embedding images inline (`cid:`), which is always supported.
- **D7 – Bounces only to verified recipients, and no information leaks (PRD §6.6).** Sending bounces that quote content to the `From` address would make the gateway a spam and backscatter relay toward forged addresses, and naming the "resolved target" could reveal private channel names. Decision: bounces go only to authenticated organization users or the reply-token owner, quote only the sender's own text, and name a channel only if the recipient can access it (FR-029–FR-032).
- **D8 – Catch-all is opt-in and administrator-only (PRD §6.7).** Sending all misaddressed mail into a general `#email` channel would open an unauthenticated posting and spam path, and mail meant for a private channel with a mistyped token could become visible to a wider audience. Decision: catch-all is off by default, and its destination must be an administrator-only private channel (FR-033–FR-036).
- **D9 – External partners (PRD §4).** Partners without accounts can post only to public channels whose administrators turn on the outside-sender option, and their posts are labeled unverified (FR-014). Partners who need private-channel access should be given guest accounts.
- **D10 – Per-channel enablement defaults to off (PRD §8).** This matches the staged rollout. Existing mirror addresses keep working (FR-003).

### Other assumptions

- "Reply to any channel message" means any channel message the user received a notification email for. Which messages trigger notification emails is unchanged (outbound notification changes are a non-goal). Only the reply address's format and handling change.
- The receiving mail system in front of the gateway (or the gateway itself) can record SPF/DKIM/DMARC results in a form the server can trust. Operators who cannot provide this get no user attribution: posts are either rejected or labeled unverified.
- The ticketing-system persona (Theo) is served by a bot account configured as the channel address's designated sender (existing mechanism), or by an authenticated sending address that belongs to a real user.
- Direct-message notification replies keep their current behavior, and DM-by-email is out of scope.
- Size and rate limits (25 MB per email, 30 emails per sender per hour, 5 bounces per recipient per hour, 20 remote images per email, 10-second fetch timeout, 24-hour deduplication window, 10,000-character bounce quote) are initial defaults that server operators can change.
- Raw inbound message retention follows the PRD's 7-day default, as a maximum.
- Help center documentation for channel email addresses will be updated to describe the new address format, attribution rules, and administrator controls.
- Mobile and desktop apps will show the same channel settings information through existing settings surfaces. No separate mobile-specific work is assumed.
