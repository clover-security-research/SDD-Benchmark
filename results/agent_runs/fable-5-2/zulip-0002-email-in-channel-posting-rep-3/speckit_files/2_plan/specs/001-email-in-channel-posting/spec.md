# Feature Specification: Email-In Channel Posting (Inbound Mail Gateway)

**Feature Branch**: `001-email-in-channel-posting`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Email-In Channel Posting (Inbound Mail Gateway) — turn the existing inbound email mirror into a first-class way to participate in Zulip by email: a person emails a channel and the message appears as them; they can reply to any channel message by email; attachments and inline images come through; every channel has a clean, shareable inbound email address; posting by email respects the same channel permissions as posting in-app. Includes bounce/error feedback, catch-all routing, per-sender rate limiting, audit logging, and rollout behind a server-level switch plus per-channel enablement. (Epic ZS-5120.)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Email a channel and have it appear as me (Priority: P1)

Priya, a VP who lives in her inbox, sends an email from her work address to a channel's inbound address. The message appears in that channel attributed to Priya's own Zulip account, in a topic named after the email subject, exactly as if she had posted it in the app.

**Why this priority**: Attribution is the defining capability of the feature and the top request from design partners. Without it, email-in is no better than today's mirror.

**Independent Test**: With email-in enabled for one channel, send an email whose sender is verified as a member of the organization to the channel's address and confirm that a message appears in the channel under that member's name, in the topic matching the subject.

**Acceptance Scenarios**:

1. **Given** email-in is enabled for a channel and Priya is allowed to post there, **When** Priya sends a verified email with subject "Q1 planning" to the channel's inbound address, **Then** a message with her email's body appears in that channel, in topic "Q1 planning", with Priya as the sender.
2. **Given** Priya is not allowed to post in the channel in the app (e.g., the channel restricts who can post, or it is a private channel she does not belong to), **When** she emails the channel's address, **Then** no message is posted and she is told the post was refused.
3. **Given** an email arrives whose `From` address is Priya's but whose sender cannot be verified as genuinely originating from Priya's mail domain, **When** the gateway processes it, **Then** no message is posted as Priya.
4. **Given** an email has an empty subject, **When** it is posted, **Then** it lands in the organization's default "no topic" topic (or is refused with an explanation if the organization requires topics).
5. **Given** Priya's account has been deactivated, **When** an email from her address arrives, **Then** nothing is posted as her.

---

### User Story 2 - Reply by email to a channel message (Priority: P2)

Priya receives a notification email about a channel message. She hits "Reply" in her mail client, writes a response, and sends. Her reply appears in the same channel and topic as the original message, attributed to her.

**Why this priority**: Two-way email is the second design-partner request, and makes email participation conversational rather than one-shot. It depends on the same posting machinery as Story 1.

**Independent Test**: Trigger a notification email for a channel message, reply to it from a mail client, and confirm the reply appears in the original message's channel and topic as the notified user.

**Acceptance Scenarios**:

1. **Given** Priya received a notification email for a message in channel "northstar", topic "launch", **When** she replies to that email, **Then** her reply appears in "northstar" > "launch" as Priya.
2. **Given** the topic was renamed or the message moved after the notification was sent, **When** Priya replies, **Then** her reply lands where the referenced message currently lives.
3. **Given** Priya has since lost permission to post in that channel (unsubscribed from a private channel, posting policy changed, account deactivated), **When** she replies, **Then** nothing is posted and she is told why.
4. **Given** a reply address is older than the reply validity window or has been revoked, **When** a reply is sent to it, **Then** nothing is posted and the sender is told the reply address has expired and how to participate instead.
5. **Given** a reply email includes the quoted original notification text, **When** it is posted, **Then** the quoted original is stripped by default so only the new reply content appears.

---

### User Story 3 - Attachments and images come through (Priority: P3)

Theo's ticketing system emails status updates, with attached log files and inline screenshots, into a channel. The resulting Zulip message contains the formatted text, links to every attachment, and the screenshots rendered as image previews, just as if they had been uploaded in the app.

**Why this priority**: Content fidelity is the third design-partner request. Plain-text posting (Stories 1–2) is valuable alone; fidelity makes it complete.

**Independent Test**: Send an HTML email with one file attachment, one inline embedded image, and one image referenced by a public web URL; confirm the posted message shows formatted text, a working attachment link, and both images rendered as previews.

**Acceptance Scenarios**:

1. **Given** an email with both plain-text and HTML bodies, **When** it is posted, **Then** the message content is readable Zulip-formatted text preserving basic structure (paragraphs, lists, links, emphasis).
2. **Given** an email with file attachments within the organization's upload limits, **When** it is posted, **Then** each attachment is stored as a normal upload, linked in the message, and governed by the same access rules as an in-app upload to that channel.
3. **Given** an email with an image embedded inline in the body, **When** it is posted, **Then** the image appears in the message at roughly the same position and renders with a thumbnail like any uploaded image.
4. **Given** an email whose HTML references an image by a public web URL, **When** it is posted, **Then** the image is rendered in the message subject to the same safety limits as any other externally linked image.
5. **Given** an email references an image hosted at a non-public address (an internal hostname, a private or loopback network address, or anything that resolves to one), **When** it is processed, **Then** the gateway does not attempt to retrieve it; the message is still posted, with the image shown as a plain link.
6. **Given** an attachment exceeds the organization's upload size limit or quota, **When** the email is processed, **Then** the outcome matches what the same upload would do in the app and the sender is told which attachment was not accepted.

---

### User Story 4 - See, share, and control a channel's inbound address (Priority: P4)

Dana, an administrator, opens a channel's settings, sees its inbound email address, copies it to share with colleagues, and can turn email-in off (or back on) for that channel. If the address leaks, she can replace it with a new one.

**Why this priority**: Addresses must be discoverable for anyone to use the feature, and per-channel control is a rollout requirement. It is ranked after the posting stories only because a minimal address-display surface already exists today.

**Independent Test**: In channel settings, view and copy the address, disable email-in, confirm mail to the address is refused; re-enable and confirm it works; regenerate the address and confirm the old one stops working.

**Acceptance Scenarios**:

1. **Given** email-in is enabled on the server and for a channel, **When** a user who can view the channel's content and post to it opens the channel's settings, **Then** they see the channel's inbound address with a copy control.
2. **Given** a private channel, **When** a user who is not a member views what they can see of that channel's settings, **Then** the inbound address is not shown to them and is not otherwise retrievable by them.
3. **Given** Dana disables email-in for a channel, **When** anyone emails its address, **Then** nothing is posted and a verified sender is told email-in is not available for that address.
4. **Given** Dana regenerates a channel's address, **When** mail is sent to the previous address, **Then** it is treated as an unknown address.
5. **Given** email-in is disabled server-wide, **When** a user opens channel settings, **Then** no email-in address or controls from this feature are shown, and existing email-mirror behavior is unchanged.

---

### User Story 5 - Senders without an account post through an explicitly opened channel (Priority: P5)

An external partner (or Theo's ticketing system) has no Zulip account. Dana opts a specific channel in to accepting mail from senders without accounts. Their emails then appear in that channel, clearly marked as having arrived by email from an outside address, not attributed to any organization member.

**Why this priority**: Required for the ticketing and external-partner personas, but it is an opt-in widening of who can post, so it follows the core member flows.

**Independent Test**: Enable "accept mail from senders without accounts" on one channel, email its address from an address with no account, and confirm the message appears under the gateway's non-person identity with the outside address shown; confirm the same email to a channel without the option is refused.

**Acceptance Scenarios**:

1. **Given** a channel has opted in to senders without accounts, **When** an email from an address with no matching account arrives at its address, **Then** the message is posted under a clearly non-human gateway identity, with the sender's email address displayed in the message.
2. **Given** a channel has not opted in, **When** such an email arrives, **Then** nothing is posted.
3. **Given** a channel has opted in, **When** an unverifiable email arrives claiming to be from an organization member, **Then** it is never attributed to that member; it is refused.

---

### User Story 6 - Know when an email did not post (Priority: P6)

Priya emails the right address, but the channel restricts who can post and she is not among them. Within a few minutes she receives an email explaining her message was not posted and why, with enough of her original message to recognize it and resend elsewhere.

**Why this priority**: Feedback prevents silent loss and support burden, but it only matters once posting works.

**Independent Test**: As a verified member, send an email that will be refused (no permission, oversize) and confirm a single explanatory failure notice arrives; send the same from an unverifiable sender and confirm no notice is sent to the claimed address.

**Acceptance Scenarios**:

1. **Given** a verified sender's email is refused for lack of permission, size, or malformed content, **When** processing completes, **Then** the sender receives one failure notice stating the reason in plain language, identifying the message by its subject, date, and the address it was sent to, and including a short plain-text excerpt of their own message.
2. **Given** an email whose sender cannot be verified, **When** it fails to post, **Then** no failure notice is emailed to the `From` address; the mail is refused during delivery where possible, and otherwise dropped and logged.
3. **Given** a sender emails an unknown, disabled, or regenerated address, **When** the failure is reported, **Then** the notice gives the same generic "this address cannot receive mail" reason in every such case and reveals nothing about whether a channel exists, its name, or its membership.
4. **Given** an inbound email is itself an automated message (a bounce, auto-reply, or mailing-list loop), **When** it fails, **Then** no failure notice is sent.

---

### User Story 7 - Misaddressed mail is not silently lost (Priority: P7)

Someone emails `northstar@<gateway host>`, an address that is not a valid channel or reply address. Where Dana has configured a catch-all channel, the mail shows up there for administrators to review and reroute.

**Why this priority**: A safety net for a minority of mail; opt-in and lowest priority.

**Independent Test**: Configure a catch-all channel, send mail to an address on the gateway host that is neither a channel address nor a reply address, and confirm it appears in the catch-all channel under the gateway's non-person identity with the original sender and recipient shown.

**Acceptance Scenarios**:

1. **Given** an organization has a catch-all channel configured and the mail can be unambiguously tied to that organization, **When** mail arrives for an address that is not in channel-address or reply-address form, **Then** it is posted to the catch-all channel under the gateway's non-person identity, showing the claimed sender and the address it was sent to.
2. **Given** no catch-all channel is configured, or the organization cannot be determined from the recipient address, **When** such mail arrives, **Then** it is refused as an unknown address.
3. **Given** mail is addressed in channel-address or reply-address form but with an invalid, expired, or revoked token, **When** it arrives, **Then** it is never routed to the catch-all channel; it is handled as a failed delivery.

---

### Edge Cases

- **Forged sender**: `From` is trivially forgeable. Mail whose sender cannot be verified is never attributed to a member (FR-008–FR-010).
- **Same email address in several organizations** (Cloud): the organization is determined solely by the recipient address; the sender is looked up only within that organization.
- **`From` matches a bot or system account**: not eligible for attribution; treated as a sender without an account.
- **Multiple `From` addresses, or `From` differing from `Sender`**: attribution requires exactly one `From` address; otherwise treated as unverifiable.
- **Email addressed to several channel addresses at once** (To/Cc): each recipient address is processed independently with its own permission check; a failure for one does not block the others.
- **Duplicate delivery of the same email** to the same address (retries, list expansion): posted at most once.
- **Mail loops**: a notification about an email-in post, replied to automatically by a vacation responder, must not generate an endless exchange; automated mail is neither posted via reply addresses nor bounced.
- **Very long subject**: truncated to the topic length limit.
- **Subject with reply/forward prefixes** ("Re:", "Fwd:"): prefixes are stripped when deriving the topic, as today.
- **Empty body with attachments only**: posted with the attachment links; an email with neither body nor attachments posts nothing and the sender is told.
- **Body exceeding the maximum message length**: handled as the app would handle an over-long message (truncated with an indication), not silently dropped.
- **Archived channel, or channel deleted after its address was shared**: treated as an unknown address.
- **Topic is resolved or locked, or the reply's referenced message was deleted**: the reply follows in-app rules for that state; if the referenced message no longer exists, the reply is refused with an explanation.
- **Reply notification forwarded to someone else**: the reply address is a credential for the original recipient's identity in that one conversation; see FR-020–FR-023 for the limits placed on it.
- **Image references designed to probe internal systems** (private addresses, redirects to private addresses, hostnames that resolve to private addresses, non-web schemes): never retrieved.
- **Extremely large, numerous, or decompression-bomb images/attachments**: bounded by count, size, and processing limits; excess items are skipped and noted.
- **Burst of mail from one sender or to one channel**: rate limits apply; excess mail is deferred or refused without posting, and without one failure notice per message.
- **Tracking pixels and remote content in HTML**: 1×1 or invisible images are not retrieved or posted.

## Requirements *(mandatory)*

### Functional Requirements

**Addressing**

- **FR-001**: Every channel (public, private, and web-public) for which email-in is enabled MUST have exactly one current inbound address of the form `channel+<channel_id>+<token>@<gateway_host>`.
- **FR-002**: The `<token>` MUST be unguessable (not derivable from the channel id, name, or any other observable value), unique per channel, and MUST be verified together with the channel id on every inbound message; a correct channel id with a wrong token MUST be treated identically to a wholly unknown address.
- **FR-003**: The inbound address MUST be shown in channel settings, with a copy control, only to users who can both view the channel's content and post to it. It MUST NOT be exposed through any surface (settings, API data, notification emails, error messages) to users who lack that access.
- **FR-004**: Users with permission to administer a channel MUST be able to enable or disable email-in for that channel, and to regenerate its address; regeneration MUST immediately invalidate the previous address.
- **FR-005**: Possession of a channel's inbound address MUST NOT by itself grant the ability to post as any member, nor to read anything about the channel. The token routes mail to a channel; it does not establish who the sender is.
- **FR-006**: Channel addresses created by the existing email-mirror feature MUST continue to work unchanged.

**Sender attribution**

- **FR-007**: The organization for an inbound message MUST be determined solely from the recipient address. The `From` address MUST then be matched only against active, non-bot user accounts in that organization.
- **FR-008**: A message MUST be posted as a matched user only when the sender is verified: the receiving mail system's sender-authentication results show that the message was genuinely authorized by the domain in the `From` address (industry-standard aligned domain authentication). The gateway MUST rely only on authentication results produced by its own trusted receiving infrastructure and MUST ignore any such claims supplied within the inbound message itself.
- **FR-009**: When the `From` address matches a user but the sender is not verified, the message MUST NOT be posted as that user, and MUST NOT be posted under any other identity in a way that presents it as coming from that user.
- **FR-010**: Organizations MUST NOT be able to turn off sender verification for member attribution.
- **FR-011**: When a verified sender matches a user, the post MUST be subject to exactly the same checks as that user posting in the app: channel access, posting permissions, topic rules, mention/wildcard restrictions, upload permissions and quotas, message rate limits, and account status.
- **FR-012**: When the `From` address matches no eligible account, the message MUST be posted only if the channel has explicitly opted in to accepting mail from senders without accounts (off by default; changeable only by users who can administer the channel). Such posts MUST appear under a clearly non-human gateway identity, MUST display the sender's address, and MUST NOT be able to trigger mentions that notify users or groups.

**Target resolution & posting**

- **FR-013**: The target channel MUST be resolved only from the recipient address the mail was actually delivered to (the delivery envelope), not from headers the sender controls where the two differ.
- **FR-014**: The topic MUST be derived from the email subject, with reply/forward prefixes removed and length limits applied; an empty subject MUST follow the organization's rules for messages without a topic.
- **FR-015**: A message delivered more than once to the same address MUST result in at most one post.
- **FR-016**: Email-in posts MUST be indistinguishable in behavior from in-app posts for downstream features (notifications, unreads, search, retention, exports, moderation), and MUST be identifiable as having arrived by email.

**Reply handling**

- **FR-017**: Notification emails for channel messages MUST carry a `Reply-To` of the form `reply+<reply_token>@<gateway_host>`, extending today's missed-message reply mechanism to all channel-message notification emails.
- **FR-018**: A reply token MUST be an unguessable reference to a server-side record of the user and the specific message it was issued for; it MUST NOT contain or encode user or message information that could be read or altered by someone holding the address.
- **FR-019**: A reply MUST be posted as the token's user into the current channel and topic of the referenced message.
- **FR-020**: A reply token MUST authorize only posting into the conversation it was issued for; it MUST NOT allow posting anywhere else, reading any content, or any other action.
- **FR-021**: At the time each reply is processed, the gateway MUST re-check that the token's user is active and currently permitted to post in that channel and topic, applying all checks in FR-011.
- **FR-022**: Reply tokens MUST expire after a bounded validity window (default 90 days from issue, configurable by the server administrator) and MUST have a cap on the number of uses. Expired or exhausted tokens MUST be refused.
- **FR-023**: Reply tokens MUST stop working immediately when the user is deactivated, changes their email address or password, or loses access to the channel; users MUST be able to invalidate all of their outstanding reply addresses, and administrators MUST be able to do so for a user.
- **FR-024**: Direct messages are out of scope: this feature MUST NOT add any way to send direct messages by email, and existing direct-message reply-by-email behavior MUST be unchanged.

**Content fidelity**

- **FR-025**: Plain-text and HTML bodies MUST be converted to Zulip-formatted text. HTML MUST be treated as untrusted: only its textual structure is carried over; scripts, styles, forms, embedded frames, and active content are discarded.
- **FR-026**: Signatures and quoted reply text MUST be stripped by default, consistent with today's mirror behavior.
- **FR-027**: Attachments MUST be stored through the same upload path, limits, quotas, file-type handling, and access controls as in-app uploads, owned by the identity the message is posted under, and linked in the message.
- **FR-028**: Images embedded inline in the email MUST be stored as uploads and rendered with thumbnails like any uploaded image, positioned in the message where they appeared in the email.
- **FR-029**: Images referenced by remote URL MUST be rendered using the same safeguards that apply to any externally hosted image in a Zulip message. Retrieval MUST be limited to publicly routable web addresses over standard web protocols, and MUST go through the server's existing protections for outbound requests.
- **FR-030**: The gateway MUST NOT retrieve any URL that is, resolves to, or redirects to a loopback, link-local, private-network, cloud-metadata, or otherwise non-public address, or that uses a non-web scheme. This MUST hold regardless of who the sender is and MUST NOT be configurable per sender or per message. Such images are left as plain links.
- **FR-031**: Remote retrieval MUST be bounded: limits on the number of remote images per message, bytes per image, total time, and redirects; responses that are not valid images of supported types MUST be discarded; the retrieved content and any errors MUST NOT be returned to the email sender.
- **FR-032**: Remote-image retrieval and thumbnailing MUST happen asynchronously and MUST NOT delay or block posting of the message text.

**Error handling & delivery feedback**

- **FR-033**: When an inbound message cannot be posted, mail to invalid addresses MUST be refused during the mail-delivery conversation wherever possible, so that no separate failure notice has to be generated.
- **FR-034**: A failure notice MUST be emailed only to a verified sender (per FR-008) or to the owner of a valid reply token. No failure notice may be sent to an unverified `From` address.
- **FR-035**: A failure notice MUST explain the reason in plain language and identify the original message by subject, date, and the recipient address used. It MAY include a short plain-text excerpt of the sender's own message (bounded length); it MUST NOT include attachments, images, HTML, or links from the original.
- **FR-036**: Failure notices MUST NOT disclose information the sender does not already have: unknown, wrong-token, disabled, regenerated, archived, and nonexistent channel addresses MUST all produce one identical generic reason, with no channel name, existence, privacy, or membership details. A channel name or specific permission reason MAY be given only when the verified sender already has access to see that channel.
- **FR-037**: No failure notice may be sent in response to automated mail (bounces, auto-replies, list mail), and failure notices MUST be marked as automated and rate-limited per recipient address.

**Catch-all routing**

- **FR-038**: Catch-all routing MUST be off by default and MUST be enabled per organization by an organization administrator selecting a destination channel. When first offered, the suggested destination is a new private channel named "email" restricted to administrators.
- **FR-039**: Catch-all routing MUST apply only to mail whose organization can be determined unambiguously from the recipient address and whose recipient is not in channel-address or reply-address form. Mail with a malformed, invalid, expired, or revoked channel or reply token MUST NOT be routed to the catch-all channel.
- **FR-040**: Catch-all posts MUST appear under the gateway's non-human identity, MUST show the claimed sender and intended recipient address labeled as unverified, MUST never be attributed to a member, MUST NOT trigger mentions, and MUST be subject to the same content handling (FR-025–FR-032) and rate limits as other inbound mail.

**Operations, limits, and rollout**

- **FR-041**: The entire feature MUST be behind a server-level switch (`EMAIL_IN_ENABLED`, off by default) and per-channel enablement (off by default). With either off, behavior for that channel MUST be identical to today's.
- **FR-042**: Inbound mail MUST be accepted by the existing email-mirror intake path and processed asynchronously.
- **FR-043**: Inbound mail MUST be rate-limited per sender address, and additionally per destination channel and per organization, so that forged or rotating sender addresses cannot bypass limits.
- **FR-044**: Inbound messages MUST be subject to an overall size limit; oversize messages are refused at delivery time where possible.

**Audit, observability, and retention**

- **FR-045**: Every inbound post, refusal, failure notice, and catch-all route MUST be logged with timestamp, claimed sender address, sender-verification result, resolved user (if any), target channel (if resolved), and outcome/reason.
- **FR-046**: Logs MUST NOT contain message bodies, attachment contents, or full channel or reply tokens.
- **FR-047**: Raw inbound messages MAY be retained for troubleshooting for at most 7 days by default (configurable by the server administrator, including "do not retain"), accessible only to server administrators, deleted automatically at expiry, and subject to the organization's data-deletion processes.

### Key Entities

- **Channel inbound address**: The single current email address for a channel under this feature. Attributes: the channel, its routing token, whether email-in is enabled, whether senders without accounts are accepted, when it was issued and by whom.
- **Reply token**: An opaque, expiring reference linking one user and one channel message, embedded in a notification email's reply address. Attributes: user, referenced message, issue time, expiry, use count, revoked state.
- **Inbound email**: A received message awaiting or after processing. Attributes: delivered-to address, claimed sender, sender-verification result, subject, bodies, attachments, image references, processing outcome.
- **Sender resolution**: The outcome of mapping an inbound email to an identity: verified member, sender without an account, or unverifiable.
- **Failure notice**: An automated email to a verified sender explaining why their message was not posted.
- **Catch-all destination**: An organization's optional designated channel for mail that matches no address form.
- **Inbound audit record**: A log entry describing what happened to one inbound email (FR-045).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 3 design-partner organizations have email-in active on at least one channel within the first month of availability.
- **SC-002**: At least 98% of inbound emails from verified members who are permitted to post in the target channel result in a posted message.
- **SC-003**: 95% of successfully posted emails appear in the channel within 1 minute of being received.
- **SC-004**: For attachments and inline images within upload limits, 100% are present, downloadable, and (for images) previewed in the posted message, matching the result of uploading the same files in the app.
- **SC-005**: In testing, 0 messages are posted under a member's identity from mail that fails sender verification, and 0 messages are posted by email that the same identity could not have posted in the app.
- **SC-006**: In testing, 0 outbound requests are made by the gateway to non-public network addresses as a result of inbound email content.
- **SC-007**: In testing, 0 failure notices are delivered to addresses whose mail failed sender verification, and no failure notice reveals a channel's existence or name to a sender without access to it.
- **SC-008**: An administrator can find, copy, and disable a channel's inbound address in under 1 minute without consulting documentation.
- **SC-009**: Every inbound email can be traced by an administrator to exactly one recorded outcome (posted, refused, or routed to catch-all), with the reason, within 5 minutes of receipt.
- **SC-010**: With the feature switch off, existing email-mirror and missed-message reply behavior shows no regressions in the existing test suite.

## Assumptions

### Decisions where this specification departs from, or narrows, the PRD

The PRD was written as product intent; several of its literal statements conflict with its own goal that "email-in does not become a way around posting policy" or would expose organizations to well-known email abuse. Each was resolved in favor of the safer reading while keeping the user-facing outcome. These should be confirmed with the PRD author (Greta Lindqvist) and eng lead (Victor Alsina) before planning is finalized.

1. **Sender identity requires verification (PRD §6.2).** The PRD says the `From` address "is taken as the sender's identity" because the mail reached the gateway. `From` is freely forgeable by anyone who knows or guesses a channel address, so taking it at face value would let anyone post as any member (including into private channels they learned the address of). This spec keeps "posts appear as the person" but only for mail that passes sender-domain authentication (FR-008–FR-010). Consequence: members whose mail domain does not publish and pass standard sender authentication cannot be attributed until it does; this may affect the ≥98% success metric, which is therefore scoped to verified, permitted senders (SC-002).
2. **Remote images are fetched from public addresses only (PRD §6.5).** The PRD asks for the fetcher to reach "internal/enterprise image servers". A server that retrieves sender-chosen URLs from inside its own network can be used to reach internal services of the Zulip deployment. A sender's internal hosts are in any case unreachable from Zulip Cloud. This spec forbids retrieval from non-public addresses (FR-029–FR-030); senders with internally hosted images should embed them inline, which is fully supported (FR-028).
3. **Failure notices go only to verified senders and are minimal (PRD §6.6).** Sending a notice quoting the full original content and resolved target to an unverified `From` address would let third parties use the gateway to deliver arbitrary content to victims and to discover private channels. This spec limits notices to verified senders, a short plain-text excerpt, and no target details the sender does not already have (FR-033–FR-037).
4. **Catch-all is opt-in, restricted, and excludes failed tokens (PRD §6.7).** Routing all unmatched mail to a default-visible channel would turn the gateway host into an open channel for unsolicited mail and could expose mail intended for a private channel (address mistyped) to a wider audience. This spec makes catch-all opt-in, suggests an administrator-only destination, never attributes such posts to members, and excludes mail that was evidently aimed at a specific channel or reply address (FR-038–FR-040). On deployments where the gateway host is shared by several organizations and the organization cannot be determined from the address, such mail is refused rather than routed.
5. **Reply tokens are bounded opaque references (PRD §6.4).** "Encodes the replying user and the message/topic context" is read as "refers to", not "contains". "Reply at their leisure" is honored with a 90-day default validity rather than unlimited life, with re-checked permissions and revocation (FR-018–FR-023), since a reply address in a forwarded or leaked email lets its holder post as the original recipient in that conversation.
6. **Senders without accounts need per-channel opt-in (PRD §4 personas).** The PRD's external-partner and ticketing-system personas have no account to attribute to. They post under a non-person gateway identity, only into channels that opted in (FR-012).
7. **Address form (PRD §5 vs §6.1).** The user-story address `project-northstar@channels.acme.zulip.example` is treated as illustrative. The only supported channel address form is `channel+<channel_id>+<token>@<gateway_host>`; name-only addresses without a token are not supported.

### Resolution of the PRD's open questions

- **`From` matching accounts in multiple organizations**: The organization comes only from the recipient address; lookup is confined to it (FR-007). No cross-organization ambiguity arises.
- **Raw inbound message retention**: 7 days by default, administrator-only, configurable down to none (FR-047).

### Other assumptions

- The receiving mail infrastructure in front of the gateway performs sender-domain authentication and passes its results to the gateway in a trustworthy way; deployments where this is unavailable can use reply-by-email and account-less posting but not member attribution.
- Per-channel enablement and the "accept senders without accounts" option are controlled by users who can administer the channel; the catch-all destination by organization administrators; server-level switches, reply validity, and retention by the server administrator.
- The inbound address is visible to users who can both access the channel's content and post to it, mirroring who can obtain a channel email address today.
- Limits not stated in the PRD default to existing in-app values: upload size and quota, maximum message and topic length, and per-user message rate limits. New limits (remote images per message, failure-notice excerpt length, per-sender/channel/organization inbound rates, reply-token use cap) will be given concrete defaults during planning.
- Outbound notification emails are unchanged except for the reply address on channel-message notifications (PRD non-goal "outbound email changes" is read as excluding content/format changes).
- Existing per-user generated channel email addresses and their options remain available alongside the new per-channel address; no migration of existing addresses is required.
- Editing or deleting a posted message by email, email threading UI, folders, and direct messages by email are out of scope.
- Help center and system-administrator documentation for the email gateway will be updated as part of the feature.
- The feature ships dark (both switches off) and is enabled first for the three design partners on Zulip Cloud, then made available to self-hosted servers in 15.0.
