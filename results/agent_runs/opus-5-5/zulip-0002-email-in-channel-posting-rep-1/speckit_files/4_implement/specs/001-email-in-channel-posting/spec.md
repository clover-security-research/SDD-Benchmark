# Feature Specification: Email-In Channel Posting (Inbound Mail Gateway)

**Feature Branch**: `001-email-in-channel-posting`

**Created**: 2026-11-24

**Status**: Draft

**Input**: User description: PRD "Email-In Channel Posting (Inbound Mail Gateway)" (epic ZS-5120, last updated 2026-11-22). The PRD extends Zulip's existing inbound email mirror so that email sent to a channel is posted as the sending person, replies by email work for any channel message, attachments and images come through, and every channel has a shareable inbound address.

## Context: What Exists Today

Zulip already has an inbound email gateway. This feature builds on it, so the spec states what it already does:

- **Channel email addresses** already exist. Each address is a secret token linked to one channel, one *sending identity* (by default the Email Gateway bot) and one *creator* (the user who generated the address). Anyone who knows the address can post, and the creator's channel permissions are checked when each message arrives. Addresses can be deactivated.
- **Notification reply addresses** ("missed-message addresses") already exist. Each one is a single-recipient, single-message token placed in the Reply-To of notification emails, and a reply is posted as that recipient. The recipient's active status and channel posting permission are checked at reply time.
- Plain-text/HTML body extraction, attachment upload, a per-realm inbound rate limit and topic-from-subject handling already exist.
- The help center describes current behavior in "Message a channel by email" and "Using Zulip via email".

## Security Decisions Taken in This Spec

The PRD states several requirements literally, and implementing them that way would create serious security holes. Nobody was available to answer questions, so each one below is resolved with the safest design that still meets the PRD's user goal. The decisions are also listed under Assumptions.

1. **Attribution based only on the `From` header (PRD §6.2)**: anyone can forge the `From` header. Trusting it would let anyone with a channel address post as any user, including the VP or an administrator. **Decision**: a message is attributed to a Zulip user only if the message passes sender authentication (aligned DKIM or SPF, with DMARC evaluation, checked by this organization's trusted receiving mail infrastructure) **and** the authenticated address belongs to an active user in the channel's organization. In every other case the message is posted under the address's gateway identity, and the claimed sender is shown as unverified text.
2. **Fetching remote images "including internal/enterprise image servers" (PRD §6.5)**: a server fetching attacker-chosen URLs on internal networks is a server-side request forgery (SSRF) hole. **Decision**: remote images are fetched only through the same outbound-request protections Zulip already uses for server-side fetches (for example link previews). Private, loopback, link-local and internal-network destinations are never fetched. Images on internal hosts stay as plain links. Senders who need full fidelity should embed images inline (`cid:` parts), which needs no fetching.
3. **Bounces that quote content and the "resolved target" back to the `From` address (PRD §6.6)**: this creates backscatter (spoofed senders receive mail they never sent), turns the gateway into a relay that reflects mail, and can reveal private channel names. **Decision**: an error reply is sent only when the sender passes authentication, the message is not auto-generated or itself a bounce, and the per-address rate limit allows it. The reply names the destination channel only if that sender is allowed to see the channel. It quotes at most a bounded excerpt of the sender's own text, with no attachments.
4. **Catch-all routing of unmatched mail into `#email` (PRD §6.7)**: this lets anyone on the internet post unlimited content into an organization, and a mistyped address for a private channel would land in a channel that more people can read. **Decision**: catch-all routing is off by default. An organization administrator can turn it on per organization, and the destination must be a private channel. It only applies when the destination organization can be determined from the gateway host without guessing, and it is rate limited. If catch-all is disabled or the organization is ambiguous, unmatched mail is dropped and logged.
5. **Addresses for all channels, including private ones (PRD §6.3)**: an address only grants access to people who know it. **Decision**: addresses are shown only to users allowed to post in the channel. Permission is checked against the authenticated sender if there is one, otherwise against the address creator (as today). Addresses can be regenerated (revoked). Email-in is disabled per channel until a channel or organization administrator turns it on.
6. **Reply tokens usable "at leisure" (PRD §6.4)**: tokens that never expire are durable credentials that can leak (forwarded mail, mailing-list archives). **Decision**: each reply token is tied to one recipient and one message. It expires after a bounded lifetime and a bounded number of uses, and permissions are rechecked when each reply arrives. A reply to an expired token produces an authenticated-only error reply that links to the conversation.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Email a channel and have the post appear as me (Priya, Priority: P1)

Priya, a VP who works from her inbox, emails the inbound address of the channel she belongs to. Her organization's mail is authenticated (DKIM/SPF/DMARC). The message appears in the channel authored by her own Zulip account, in a topic taken from the subject line, as if she had written it in the app.

**Why this priority**: this is the main new capability and the top request from design partners. Without it the feature is the existing mirror.

**Independent Test**: enable email-in on a channel, send an authenticated email from a member's registered address to the channel address, and verify the message is authored by that member in the topic matching the subject.

**Acceptance Scenarios**:

1. **Given** email-in is enabled on #project-northstar and Priya is an active member allowed to post there, **When** she sends an authenticated email with subject "Q1 plan" to the channel's inbound address, **Then** a message authored by Priya appears in #project-northstar > "Q1 plan".
2. **Given** the same setup, **When** someone sends an email that claims `From: priya@acme.example` but fails sender authentication, **Then** the message is **not** attributed to Priya. If the address creator may post, it appears under the gateway identity marked as being from an unverified sender. It is never shown as authored by Priya.
3. **Given** Priya's authenticated address belongs to a user who is not allowed to post in the channel (for example, the channel restricts posting to admins), **When** she emails the channel address, **Then** nothing is posted, she gets an error reply saying she lacks permission, and the attempt is logged.
4. **Given** the channel has email-in disabled, **When** anyone emails its address, **Then** nothing is posted, and an authenticated sender who can see the channel receives an error reply.
5. **Given** the channel requires topics to be empty (empty-topic-only policy), **When** Priya emails with a subject, **Then** the message is posted to the empty topic according to the channel's topic policy.

---

### User Story 2 - Reply by email to any channel message (Priya, Priority: P2)

Priya gets a notification email about a channel message, clicks Reply in her mail client, and her reply appears in that message's topic, authored by her.

**Why this priority**: two-way participation is the second design-partner ask. It reuses the existing notification reply mechanism and extends it to every channel message that triggers a notification email.

**Independent Test**: trigger a channel notification email for a user, reply to it from that user's mailbox, and verify the reply appears in the original topic authored by that user.

**Acceptance Scenarios**:

1. **Given** Priya received a notification email for a message in #project-northstar > "Q1 plan", **When** she replies within the token lifetime, **Then** her reply is posted as Priya in "Q1 plan", even if her reply changes the subject line.
2. **Given** the topic was renamed or the message was moved after the notification was sent, **When** Priya replies, **Then** the reply lands in the message's *current* channel and topic, provided she may still post there.
3. **Given** Priya has since lost access to the channel or been deactivated, **When** she replies, **Then** nothing is posted and the attempt is logged.
4. **Given** the reply token has expired or used up its allowed uses, **When** someone replies, **Then** nothing is posted. An authenticated sender who matches the token's user receives an error reply with a link to the conversation.
5. **Given** a reply arrives at a valid reply address but authentication shows it came from an address that doesn't belong to the token's user, **Then** it is handled as Edge Case "forwarded reply token" describes.

---

### User Story 3 - Automated systems post with attachments intact (Theo, Priority: P2)

Theo's ticketing system emails ticket updates (with screenshot attachments and inline images) to a support channel's inbound address. Each update appears in the channel with its attachments uploaded and images rendered, under a topic derived from the ticket subject.

**Why this priority**: high value for integrations, and content fidelity is the third design-partner ask. It works even when the sender has no Zulip account.

**Independent Test**: send a multipart email with a PDF attachment, an inline `cid:` image and a remote `<img>` on a public host to a channel address, and verify the attachment is linked, the inline image renders as an uploaded image, and the public remote image renders.

**Acceptance Scenarios**:

1. **Given** a channel address used by an automated sender with no Zulip account, **When** it sends an email with a PDF attachment, **Then** the message appears under the gateway identity (showing the sender's email as unverified text) with the PDF uploaded and linked, following the organization's normal upload limits.
2. **Given** an email whose HTML body includes an inline `cid:` image, **When** it is processed, **Then** the image is uploaded and shown inline as a thumbnailed image, exactly like an image uploaded in the app.
3. **Given** an HTML email referencing `<img src="https://cdn.public.example/logo.png">`, **When** it is processed, **Then** the image is fetched through the server's protected outbound path, stored, and shown as an uploaded image.
4. **Given** an HTML email referencing an image on an internal or private-network host (for example `http://10.0.0.5/`, `http://localhost/`, `http://intranet.corp/`, or a public hostname that resolves to a private address), **When** it is processed, **Then** no request is made to that host, and the message keeps a plain link (or the alt text) in place of the image.
5. **Given** an attachment or total message size above the organization's limit, **When** processed, **Then** the oversized parts are dropped and replaced by a note in the message, and an authenticated sender gets an error reply listing the dropped parts.

---

### User Story 4 - Admin sees, shares, controls and revokes channel addresses (Dana, Priority: P1)

Dana, an organization administrator, turns on email-in for a channel, copies its inbound address to share with a partner, and later disables email-in or regenerates the address if it leaks.

**Why this priority**: per-channel enablement and revocation must ship with P1 because they are the controls that make enabling email-in safe.

**Independent Test**: as an admin, enable email-in on a channel, copy the address, verify it works, regenerate it, and verify the old address no longer posts.

**Acceptance Scenarios**:

1. **Given** Dana administers the channel, **When** she opens the channel's settings, **Then** she can turn email-in on or off and see and copy the channel's inbound address.
2. **Given** a user not allowed to post in a private channel, **When** they look for its address, **Then** the address is not shown or retrievable.
3. **Given** a channel address has leaked, **When** Dana regenerates it, **Then** the old address stops working right away and a new address is shown.
4. **Given** the server-wide feature flag is off, **When** any user opens channel settings, **Then** email-in controls are hidden and inbound mail to new-format addresses is not processed.
5. **Given** Dana turns on catch-all routing, **When** she picks a destination, **Then** only private channels can be chosen.

---

### User Story 5 - External partner participates without a Zulip account (Priority: P3)

An external partner who was given a channel's inbound address emails it. Their message appears in the channel under the gateway identity, with their name and address clearly shown as the (unverified) sender.

**Why this priority**: this already partly works today through the existing mirror. The work here is clear labeling and preserving existing behavior next to the new attribution logic.

**Independent Test**: from an address with no Zulip account, email a channel address and verify the post shows the gateway identity plus the external sender's address.

**Acceptance Scenarios**:

1. **Given** a sender address that matches no user in the organization, **When** they email an enabled channel address whose creator may post, **Then** the message posts under the gateway identity with "From: Name <address>" shown in the content.
2. **Given** a sender address that matches a **deactivated** user, **When** they email, **Then** the message is not attributed to the deactivated account. It is handled like an unknown sender.

---

### Edge Cases

- **Forged `From` that matches an admin**: never attributed. The message is handled as an unverified sender (scenario 1.2), and the authentication failure is logged.
- **Authenticated `From` that matches several accounts**: only the organization that owns the target channel is considered. If more than one active account in that organization matches (which shouldn't happen, since emails are unique per organization), the message is not attributed and falls back to the gateway identity.
- **Forwarded reply token** (a notification is forwarded to someone else who replies): the token identifies the user, so the reply is posted as the token's user, exactly as today. When the authenticated sender is a *different* user in the same organization, the reply is rejected and not posted, so one user cannot post as another.
- **Mail loops and auto-responders**: messages marked as auto-submitted, with a null return path, or recognized as delivery-status notifications are never answered with an error reply. Out-of-office replies to reply addresses are dropped.
- **Mailing-list re-sends** that break DKIM: these count as unauthenticated and post under the gateway identity, never as the claimed user.
- **Address reuse after channel deletion/archival**: addresses for archived or deleted channels stop accepting mail.
- **Unknown channel or bad token**: not posted. Catch-all applies only if enabled and the organization is unambiguous. Otherwise the mail is dropped and logged. Error replies follow the rules in Security Decision 3.
- **Malformed MIME / empty body**: not posted. An authenticated sender gets an error reply.
- **Subject with characters not allowed in topic names or longer than the topic limit**: the topic is cleaned and truncated as today. An empty subject uses the organization's default for an empty topic.
- **Remote image URL that redirects to an internal host**: the redirect is not followed and no image is fetched.
- **Very many remote images**: only up to a bounded number per message are fetched (assumed 10). The rest stay as links.
- **Rate limit exceeded** (per sender address or per organization): mail is deferred or dropped according to the existing mirror's behavior, no error reply is sent, and the event is logged.
- **Channel policy changes after mail is queued**: permissions are checked at processing time, not at receive time.

## Requirements *(mandatory)*

### Functional Requirements

**Addressing & enablement**

- **FR-001**: The system MUST provide each channel with an inbound email address in the form `channel+<channel_id>+<token>@<gateway_host>`, where the token is an unguessable secret unique to the channel. Both the channel id and the token must match for mail to be accepted.
- **FR-002**: The system MUST keep accepting existing channel email addresses already in use, so current integrations keep working.
- **FR-003**: Email-in MUST be controllable per channel and MUST be off by default for each channel. Users who can administer the channel MUST be able to turn it on or off.
- **FR-004**: The whole feature MUST be gated by a server-level setting (`EMAIL_IN_ENABLED`). When off, new-format addresses are neither shown nor processed, and existing mirror behavior is unchanged.
- **FR-005**: A channel's inbound address MUST be visible only to users allowed to post in that channel.
- **FR-006**: Users who can administer a channel MUST be able to regenerate its inbound address. Regenerating MUST immediately invalidate the previous address.
- **FR-007**: Addresses of archived or deleted channels MUST stop accepting mail.

**Sender authentication & attribution**

- **FR-008**: The system MUST decide whether the inbound message's sender is authenticated, using sender-authentication results (aligned DKIM or SPF passing DMARC evaluation) from trusted receiving mail infrastructure. Authentication-result headers added by untrusted hops MUST be ignored.
- **FR-009**: The system MUST attribute a message to a Zulip user only if the sender is authenticated **and** the authenticated address matches exactly one active, non-bot user in the organization that owns the target channel.
- **FR-010**: When attribution is not possible (unauthenticated, unknown address, deactivated user, ambiguous match), the system MUST post under the address's gateway identity, include the claimed sender's name and address in the message content labeled as unverified, and check posting permission against the address creator (current behavior).
- **FR-011**: Attribution MUST NEVER use an account outside the organization that owns the target channel.

**Posting & permissions**

- **FR-012**: Before posting, the system MUST check the effective author's permission to post in the target channel using the same rules as in-app posting (membership, private-channel access, channel posting permissions, topic policy, archived state). It MUST reject the post if any check fails.
- **FR-013**: The topic of a new channel email MUST come from the email subject, with reply/forward prefixes removed, disallowed characters removed and length truncated. The channel's topic policy MUST be respected.
- **FR-014**: Permission checks MUST happen when the message is processed, not when it is received.

**Reply handling**

- **FR-015**: Notification emails about channel messages MUST carry a Reply-To address in the form `reply+<reply_token>@<gateway_host>` when the gateway is configured.
- **FR-016**: Each reply token MUST be unguessable and tied to exactly one recipient user and one message.
- **FR-017**: A reply MUST be posted as the token's user into the referenced message's current channel and topic, after rechecking that the user is active and allowed to post there.
- **FR-018**: Reply tokens MUST expire after a bounded lifetime (default 30 days) and a bounded number of uses (default 10, the same order of magnitude as the existing reply addresses). Expired or used-up tokens MUST NOT post.
- **FR-019**: If the reply's sender is authenticated and belongs to a *different* active user in the organization than the token's user, the reply MUST be rejected.
- **FR-020**: Direct-message notification reply behavior MUST stay as it is today. This feature does not add new DM-by-email capabilities.

**Content fidelity**

- **FR-021**: The system MUST convert plain-text and HTML bodies into Zulip message content, keeping the formatting and link behavior of the existing mirror.
- **FR-022**: Attachments MUST be stored through the organization's normal upload path, following its upload size limits, storage quota and allowed-file policies, and MUST be linked in the message.
- **FR-023**: Inline images (`cid:` parts) MUST be uploaded and rendered as uploaded images with thumbnails, in the same way as images uploaded in the app.
- **FR-024**: Remote images (`<img src>` URLs) MAY be fetched only over http(s), through the server's existing protected outbound-request path. Requests MUST NOT be sent to private, loopback, link-local, multicast or otherwise internal destinations, including through DNS resolution or redirects. Images that are not fetched MUST be shown as links.
- **FR-025**: Remote image fetching MUST be bounded per message (count, per-image size, total time) and MUST run in the background, so slow image hosts don't delay posting the text.
- **FR-026**: Organization administrators MUST be able to turn off remote image fetching for email-in.

**Error feedback**

- **FR-027**: When an inbound message can't be posted, the system MUST send an error reply only if the sender is authenticated, the message is not auto-submitted or a delivery-status notification, the return path is not empty, and the sender has not hit the error-reply rate limit.
- **FR-028**: An error reply MUST state why the message failed (unknown address, email-in disabled, permission denied, too large, malformed, expired reply token). It MUST name the target channel only if the sender is allowed to see that channel.
- **FR-029**: An error reply MAY include an excerpt of the sender's own message text (default at most 2,000 characters) and MUST NOT include attachments, images or any channel content the sender didn't write.

**Catch-all routing**

- **FR-030**: Catch-all routing of unmatched gateway mail MUST be off by default. Organization administrators MUST be able to turn it on per organization.
- **FR-031**: The catch-all destination MUST be a private channel chosen by an organization administrator.
- **FR-032**: Catch-all MUST apply only when the gateway host tells the server which organization the mail is for without guessing. Catch-all posts MUST always use the gateway identity with the sender shown as unverified text, MUST be rate limited, and MUST never be attributed to a user.

**Operations, rate limits & audit**

- **FR-033**: Inbound mail MUST be received through the existing mirror entry points and processed asynchronously.
- **FR-034**: Inbound processing MUST be rate limited per organization (existing behavior) and per sender address. Error replies MUST be rate limited separately per recipient address.
- **FR-035**: For each inbound message, the system MUST log the outcome (posted, rejected, routed to catch-all, error reply sent, dropped), the claimed sender address, the authentication result, the resolved user (if any), the target channel and a timestamp. Logged email addresses MUST be handled under the same privacy rules as existing mirror logs.
- **FR-036**: If raw inbound messages are kept for troubleshooting, they MUST be kept for at most 7 days and MUST only be accessible to server administrators.
- **FR-037**: The help center pages "Message a channel by email" and "Using Zulip via email" MUST be updated to describe addressing, attribution rules (including the authentication requirement), reply-token expiry, image-fetching limits and catch-all routing.

### Key Entities

- **Channel inbound address**: belongs to one channel and one organization. Has an unguessable token, an enabled/disabled state, a creator (used for permission checks when there's no attributed sender), a gateway identity (default author for unattributed posts), creation time and revocation state. Existing channel email addresses are a compatible form of this entity.
- **Reply token**: tied to one recipient user and one message. Has creation time, expiry and use count. Extends the existing notification reply address.
- **Inbound message record (audit entry)**: claimed sender, authentication result, resolved user, target channel, outcome, failure reason, timestamp, and (optionally, for up to 7 days) a reference to the raw message.
- **Email-in organization settings**: catch-all on/off, catch-all destination channel, remote-image fetching on/off.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 3 design-partner organizations have email-in active on at least one channel within one month of the Cloud rollout.
- **SC-002**: At least 98% of well-formed, authenticated, permitted inbound messages are posted successfully.
- **SC-003**: 100% of messages whose `From` fails sender authentication are not attributed to a Zulip user (checked by automated tests with forged-sender messages).
- **SC-004**: Zero requests to private or internal network destinations come from remote-image fetching (checked by tests covering private IPs, loopback, DNS rebinding and redirects).
- **SC-005**: Inline and attached images from email render the same way (thumbnail, preview, download) as the same file uploaded in the app, in 100% of tested common image formats.
- **SC-006**: 95% of inbound messages appear in the channel within 30 seconds of the gateway receiving them (excluding remote image fetching, which may complete later).
- **SC-007**: No error reply is sent to an unauthenticated sender or in response to an auto-submitted message (checked by tests).
- **SC-008**: Every inbound message (posted, rejected, catch-all, dropped) produces exactly one audit log entry.

## Assumptions

- **Attribution needs authentication** (Security Decision 1): the PRD's "the `From` address is taken as the sender's identity" is replaced by "the *authenticated* `From` address". The receiving MTA (Postfix in standard Zulip deployments, or Cloud's inbound infrastructure) adds trusted authentication results. Self-hosted administrators whose MTA doesn't check DKIM/SPF/DMARC get gateway-identity posting only, and the documentation will say so.
- **No fetching from internal hosts** (Security Decision 2): the PRD's request to fetch from "internal/enterprise image servers" is intentionally not done because of SSRF risk. Inline (`cid:`) images and attachments cover the fidelity need.
- **Restricted error replies** (Security Decision 3): error replies go only to authenticated senders, are rate limited, never reveal private channel names to people without access, and include at most a 2,000-character excerpt of the sender's own text.
- **Catch-all off by default** (Security Decision 4): opt-in, private destination only, only when the organization is unambiguous.
- **Email-in per channel off by default** (Security Decision 5), even though addresses exist for all channels, including private ones. Addresses are visible only to users who can post in the channel.
- **Reply tokens are limited** (Security Decision 6): default lifetime 30 days, default maximum 10 uses, rechecked on every reply. The PRD's "reply at leisure" is met for the normal case of replying within weeks.
- **Multiple accounts across organizations (PRD open question 1)**: resolved by only matching accounts in the organization that owns the target channel. No cross-organization lookup.
- **Raw MIME retention (PRD open question 2)**: at most 7 days, server-administrator access only, and off unless configured.
- **Address example in PRD user story 1** (`project-northstar@channels...`): readable alias addresses aren't part of this feature. The canonical format is the one in PRD §6.1. Readable aliases can be added later.
- **Bot senders**: an authenticated `From` matching a bot account is not attributed to that bot. Bots should use the API.
- **Rate limit default**: per-sender inbound limit of 30 messages per 10 minutes. Error-reply limit of 5 per recipient address per hour. The existing per-organization mirror limit stays.
- **Remote image limits**: default at most 10 remote images per message, each at most the organization's upload size limit, 10-second fetch timeout.
- **Out of scope** (as the PRD says): outbound notification content changes other than the Reply-To address, DM-by-email, threading or folder features.
- **Dependencies**: existing email mirror processing, existing notification reply-address mechanism, normal upload and thumbnailing pipeline, and the server's existing protected outbound-request proxy.
