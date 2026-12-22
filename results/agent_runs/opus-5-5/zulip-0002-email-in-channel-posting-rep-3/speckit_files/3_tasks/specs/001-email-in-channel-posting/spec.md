# Feature Specification: Email-In Channel Posting (Inbound Mail Gateway)

**Feature Branch**: `001-email-in-channel-posting`

**Created**: 2026-11-27

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Email-In Channel Posting (Inbound Mail Gateway) — email a channel and have the post attributed to the sending person; reply by email to any channel message; bring through attachments and inline images; give every channel a clean, shareable inbound address; respect channel posting permissions; bounce feedback; catch-all routing; audit logging; rollout behind `EMAIL_IN_ENABLED` and per-channel enablement."

## Overview

Zulip already lets people email a channel through a per-channel address, and lets users reply by email to message notification emails. Today, a channel email is posted as whichever sender was picked when the address was generated (usually the Email Gateway bot, or the person who generated the address). The original sender only shows up in an optional "From:" line. This feature makes email a first-class way to take part in Zulip:

- When the platform can verify who sent an email, the post appears **as that person**.
- People can reply by email to any channel message notification.
- Attachments and images come through.
- Every channel can have a clean, shareable inbound address.

Email headers can be forged, and a channel address is a shareable secret. So the spec only treats the `From` address as an identity when the mail **authenticates** (see FR-010 to FR-016). Several PRD requirements are adjusted to keep email-in from becoming a way around Zulip's permissions. Each adjustment is recorded under **Assumptions → Decisions that refine the PRD**.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Email a channel and have the post appear as me (Priya) (Priority: P1)

Priya, a VP who works from her inbox, emails her project channel's address from her work account. That email address is also her Zulip account email. The message appears in the channel as a normal message from Priya, with no bot. The email subject becomes the topic.

**Why this priority**: Sender attribution is the defining new capability and the top design-partner request. Without it, the feature adds little to today's mirror.

**Independent Test**: Configure a channel address. Send an authenticated email (passing sender-domain authentication) from an address that belongs to an active realm member who can post in the channel. Confirm the message is posted as that member, in the topic taken from the subject.

**Acceptance Scenarios**:

1. **Given** Priya is an active member of the realm who can post to `#project-northstar`, and her email domain authenticates, **When** she emails the channel's inbound address with subject "Q1 plan", **Then** a message from Priya appears in `#project-northstar` > "Q1 plan", with the email body as content.
2. **Given** someone sends an email whose `From` claims to be Priya but fails sender authentication, **When** it arrives at the channel address, **Then** it is **not** posted as Priya. It follows the unverified-sender handling for that address (FR-014): either posted as the address's fallback sender with a visible "unverified sender" From line, or rejected, depending on the channel's setting.
3. **Given** Priya's account cannot post to the channel (for example, only admins may post there), **When** she emails the channel's address, **Then** nothing is posted and she gets a delivery-failure notice explaining that she lacks permission (FR-030).
4. **Given** the email subject is empty, **When** the email is posted, **Then** it goes to the topic "Email with no subject". If the channel allows only the general chat topic, the subject is placed in the message body (existing behavior).
5. **Given** the authenticated `From` address matches no active user in the realm that owns the channel, **When** the email arrives, **Then** it is handled as an unverified/unknown sender (FR-014). It is never matched to a user in a different realm.

---

### User Story 2 - Reply by email to a channel message (Priya) (Priority: P1)

Priya gets an email notification about a channel message. She hits Reply in her mail client, and her reply is posted as her in the same channel and topic as the original message.

**Why this priority**: Two-way email is the second top request and builds directly on the existing notification-reply machinery.

**Independent Test**: Trigger a channel message notification email to a user. Reply from that user's mailbox. Confirm the reply posts as that user in the original message's channel and topic.

**Acceptance Scenarios**:

1. **Given** Priya received a notification email for a message in `#design` > "logo", **When** she replies to it, **Then** her reply appears as her in `#design` > "logo".
2. **Given** the topic has since been renamed or the message moved, **When** Priya replies, **Then** the reply lands in the message's current channel and topic.
3. **Given** Priya has lost access to the channel, or can no longer post there, since the notification was sent, **When** she replies, **Then** nothing is posted and she gets a delivery-failure notice that does not reveal channel content she can no longer see.
4. **Given** the reply address has expired or been revoked, or the account is deactivated, **When** a reply arrives, **Then** nothing is posted. An active owner gets a notice explaining the reply could not be delivered and linking to the conversation in Zulip.
5. **Given** a notification email was forwarded to someone else, **When** that person replies and the authenticated `From` does not match the user the reply address was issued to, **Then** the reply is not posted as the original recipient (FR-022).

---

### User Story 3 - Ticketing system posts updates with attachments intact (Theo) (Priority: P2)

Theo's ticketing system emails ticket updates to a support channel's address. Each update appears in the channel, with attachments (logs, screenshots, PDFs) uploaded and linked, and inline images displayed.

**Why this priority**: This brings fidelity up to par with in-app uploads, a stated success metric. It builds on the existing attachment upload in the mirror but adds inline and remote images.

**Independent Test**: Send an email with a PDF attachment, an inline `cid:` image, and a remote public image reference to a channel address. Confirm the PDF is uploaded and linked, and both images render in the message the same way an uploaded image would.

**Acceptance Scenarios**:

1. **Given** an email with a 3 MB PDF attachment, **When** it is posted, **Then** the PDF is stored as a Zulip upload, linked in the message, and counts toward the realm's upload quota.
2. **Given** an HTML email with an inline image referenced by `cid:`, **When** it is posted, **Then** the image is uploaded and displayed inline at the position it held in the email, with a thumbnail like any uploaded image.
3. **Given** an HTML email references a remote image on a publicly reachable host, **When** it is posted, **Then** the image is fetched, stored and thumbnailed like an upload.
4. **Given** an email references a remote image on a private, internal, loopback, link-local or otherwise non-public address, **When** it is processed, **Then** the gateway does **not** fetch it, and the message shows a plain link to the original URL instead (FR-028).
5. **Given** an attachment exceeds the realm's maximum upload size, **When** the email is processed, **Then** the rest of the message is posted with a note that the attachment was too large to include.
6. **Given** the ticketing system's sending address is not a Zulip user, **When** it emails the channel, **Then** the message is posted as the fallback sender configured on that address (for example, a bot Theo owns), as the mirror does today.

---

### User Story 4 - Admin views, shares, and controls channel addresses (Dana) (Priority: P2)

Dana, an organization administrator, opens a channel's settings, sees its inbound email address, copies it to share, and can turn email-in off for that channel. She can also regenerate the address if it leaks.

**Why this priority**: Administrators need to configure and govern the feature, and the PRD requires per-channel enablement for rollout.

**Independent Test**: As an admin, open channel settings. Copy the inbound address, disable email-in, and confirm mail to the address is no longer posted. Regenerate the address and confirm the old one stops working.

**Acceptance Scenarios**:

1. **Given** email-in is enabled for the server and channel, **When** a user who can post to the channel opens channel settings, **Then** they see the channel's inbound address in the form `channel+<channel_id>+<token>@<gateway_host>`, with a copy control.
2. **Given** a user who cannot post to the channel, or cannot see a private channel, **When** they look at channel settings, **Then** they cannot see the inbound address.
3. **Given** Dana disables email-in for `#finance`, **When** mail arrives at `#finance`'s address, **Then** it is not posted, and the sender gets the generic "address not accepting mail" notice when bounces apply (FR-030).
4. **Given** Dana regenerates `#finance`'s address, **When** mail arrives at the old address, **Then** it is treated as an unknown address, and the new address works right away.
5. **Given** a channel is archived, **When** mail arrives at its address, **Then** it is not posted.

---

### User Story 5 - Senders learn why their email didn't post (Priority: P3)

When an email can't be posted, an authenticated sender gets a short, clear notice saying why, so they can fix the problem and resend.

**Why this priority**: This improves success rate and reduces confusion. It is not core to posting, and it has to be designed so it cannot be used for spam reflection or information disclosure.

**Independent Test**: As an authenticated sender, send an oversized email to a valid address. Confirm a single notice arrives that explains the size limit and includes an excerpt of the sender's own text.

**Acceptance Scenarios**:

1. **Given** an authenticated sender whose email exceeds the size limit, **When** processing fails, **Then** they get one notice stating the reason and the limit, quoting a truncated excerpt of their own message body.
2. **Given** an email with a forged or unauthenticated `From`, **When** processing fails, **Then** no notice is sent (preventing backscatter), and the failure is logged.
3. **Given** an email sent to an address that does not exist, or has been revoked, **When** a notice is sent, **Then** it uses the same generic wording for both cases and does not reveal channel names, whether a channel exists, or whether it is private.
4. **Given** an email marked auto-submitted/auto-replied, or one that is itself a bounce, **When** processing fails, **Then** no notice is sent.

---

### User Story 6 - Misaddressed mail is held for admins instead of silently lost (Priority: P3)

If enabled, mail sent to the gateway that matches no valid address is delivered to an admin-designated **private** catch-all channel, so admins can find and reroute it.

**Why this priority**: The PRD asks for this for completeness. It is opt-in because it accepts mail from anyone.

**Independent Test**: Enable catch-all with a private admin channel. Send mail to a mistyped address and confirm it appears in the catch-all channel, posted by the Email Gateway bot, with the original sender and recipient shown as unverified metadata.

**Acceptance Scenarios**:

1. **Given** catch-all is disabled (the default), **When** mail arrives for an unknown address, **Then** it is dropped and logged.
2. **Given** catch-all is enabled with private channel `#email-quarantine`, **When** mail arrives for an unknown address on the realm's gateway, **Then** it is posted in `#email-quarantine` by the Email Gateway bot. The message shows the claimed `From` and the original recipient address, and is labeled as unverified.
3. **Given** an admin tries to designate a public or web-public channel as the catch-all, **When** they save, **Then** the setting is rejected with an explanation.
4. **Given** misaddressed mail floods in, **When** the catch-all rate limit is reached, **Then** further mail is dropped and logged rather than posted.

---

### Edge Cases

- **Forged `From`**: The gateway never posts as a user unless the mail passes sender authentication aligned with the `From` domain (FR-011). Otherwise the unverified-sender handling applies.
- **`From` matches users in several realms (Zulip Cloud)**: Matching happens only within the realm that owns the target channel. Accounts in other realms are never used.
- **`From` matches a deactivated user, a bot, or a mirror dummy user**: The email is not attributed to that account and is treated as an unknown sender.
- **Same person has several email addresses**: Only the email on their Zulip account (matched case-insensitively) is recognized.
- **Leaked channel address**: Anyone holding the address can only post as the address's fallback sender, with a visible unverified label, or be rejected, per channel setting. They can never post as a real user. Admins and the address creator can regenerate the address.
- **Private channel addresses**: The address is visible only to users who can post to the channel. Attributed posts are permission-checked against the attributed user. Fallback posts are checked against the address's creator and fallback sender, as today.
- **Channel permissions change after an address is created**: Every inbound email re-checks permissions at posting time.
- **Reply to a message that was deleted**: Nothing is posted, and the sender gets a generic "conversation no longer available" notice if authenticated.
- **Reply address used after the channel was archived or the user removed**: Nothing is posted (see User Story 2, scenario 3).
- **Mail loops** (an auto-responder replies to a bounce notice): Auto-submitted mail and bounces are never answered. Rate limits cap any remaining loop.
- **Malformed MIME or undecodable body**: Nothing is posted. An authenticated sender gets a "could not read message" notice. The failure is logged.
- **Email with only attachments and no body text**: The attachments are posted with a short placeholder body instead of the email being dropped.
- **Subject too long for a topic**: The subject is truncated for the topic and included in full in the body (existing behavior).
- **Remote image redirects to an internal address**: The fetch is refused (DNS and redirect targets are validated too, not just the original URL).
- **Very large or many remote images**: Per-message limits on count and total bytes apply. Images over the limits become links.
- **Existing (legacy-format) channel addresses and notification reply addresses**: They keep working unchanged.

## Requirements *(mandatory)*

### Functional Requirements

#### Enablement & rollout

- **FR-001**: The system MUST provide a server-level switch (`EMAIL_IN_ENABLED`). When it is off, all new email-in behavior is inactive and the existing email mirror behaves exactly as it does today.
- **FR-002**: The system MUST let users with permission to administer a channel enable or disable email-in for that channel. Disabled channels MUST NOT accept inbound posts.
- **FR-003**: Existing channel email addresses and existing notification reply addresses MUST continue to work after the feature ships.

#### Addressing

- **FR-004**: Each channel with email-in enabled MUST have an inbound address of the form `channel+<channel_id>+<token>@<gateway_host>`. `<token>` MUST be an unguessable, per-channel secret with at least 128 bits of randomness.
- **FR-005**: The system MUST accept an inbound channel address only when **both** `<channel_id>` and `<token>` match the same active address record. A valid token paired with a different channel id MUST be rejected.
- **FR-006**: The inbound address MUST be shown, with a copy control, in channel settings, and only to users who can post to that channel. For private channels, the viewer must also have access to the channel.
- **FR-007**: Channel administrators and the address's creator MUST be able to regenerate a channel's address. Regenerating MUST invalidate the previous address immediately.
- **FR-008**: Addresses MUST be available for public and private channels. The address alone MUST NOT grant anyone the right to post as a specific user (see FR-010 to FR-016).
- **FR-009**: Notification emails for channel messages MUST carry a `Reply-To` address of the form `reply+<reply_token>@<gateway_host>`.

#### Sender attribution

- **FR-010**: When an inbound email to a channel address passes sender verification (FR-011), the system MUST map the `From` address to the active, non-bot human user with that email (case-insensitive) in the **realm that owns the target channel**, and post as that user.
- **FR-011**: A `From` address MUST be treated as verified only if the message passes sender-domain authentication aligned with the `From` domain (DMARC-aligned SPF or DKIM pass). The result must come from a trusted source: the gateway's own check, or the receiving mail server that the operator has configured as trusted. Authentication results asserted by untrusted upstream hops MUST be ignored.
- **FR-012**: Realm administrators MUST be able to turn off attribution for their realm. When it is off, all channel email is handled as in FR-014.
- **FR-013**: Attribution MUST NOT match accounts in any realm other than the one that owns the target channel, and MUST NOT match deactivated accounts, bots, or mirror dummy accounts.
- **FR-014**: When the sender is unverified or does not match an eligible user, the system MUST apply the channel address's **unverified-sender policy**. One option is to post as the address's configured fallback sender (the Email Gateway bot, the address creator, or a bot they own, as today), with a visible line showing the claimed `From` labeled as unverified. The other option is to reject the email. The default MUST be to post as the fallback sender with the label.
- **FR-015**: A message posted on a user's behalf by email MUST be marked as sent via email, consistent with how the mirror marks messages today, so that recipients and admins can tell how it was sent.
- **FR-016**: Users MUST be able to see, and get notified about, messages posted as them by email, the same way they see their own messages sent from other clients.

#### Target resolution & posting permissions

- **FR-017**: The target channel MUST be resolved from the recipient address (FR-005), and the topic from the email subject. Subject cleanup MUST follow existing rules: strip "Re:/Fwd:" prefixes, remove unprintable characters, handle empty subjects, respect topic length limits, and respect the channel's topics policy.
- **FR-018**: Before posting, the system MUST check posting permission exactly as in-app posting would, at the time the email is processed. For attributed posts the check uses the attributed user. For fallback posts it uses the same user(s) the mirror checks today (the address creator when the sender is the Email Gateway bot, otherwise the configured sender). If the check fails, nothing MUST be posted.
- **FR-019**: Inbound posting MUST obey every other in-app sending rule that applies to the posting user, including message length limits, the realm's upload quota and per-file size limits, wildcard and group mention permissions, and archived/deactivated channel rules.

#### Reply handling

- **FR-020**: Each reply token MUST be unguessable (at least 128 bits of randomness), stored server-side, and tied to exactly one recipient user and one message. The token MUST NOT encode user or message identifiers in a form that could be forged or enumerated.
- **FR-021**: A reply MUST be posted as the token's user into the referenced message's **current** channel and topic. Posting permission MUST be re-checked at processing time, as in FR-018.
- **FR-022**: When the reply's `From` is verified (FR-011) and does not match the token's user, the system MUST NOT post the reply.
- **FR-023**: Reply tokens MUST stop working when the user is deactivated, the user can no longer access the message, the message is deleted, or the token expires. Expiry happens a configurable time after issue; the default is 90 days.
- **FR-024**: Users MUST be able to revoke all of their outstanding reply tokens.
- **FR-025**: Replies to direct message notifications MUST keep working exactly as they do today. This feature does not add any new direct-message-by-email capability.

#### Content fidelity

- **FR-026**: The system MUST convert plain-text and HTML email bodies into Zulip message formatting, keeping paragraphs, links, lists, emphasis, and quoted text. Quote stripping and footer filtering follow existing mirror options.
- **FR-027**: The system MUST store email attachments and inline (`cid:`) images as Zulip uploads owned by the posting user, linked or embedded in the message, and thumbnailed like any uploaded image. These uploads are subject to the realm's upload quotas and file size limits.
- **FR-028**: The system MUST fetch remote images (`<img src>` URLs) only from publicly routable hosts. All fetches go through the server's standard outbound request protections, which MUST refuse private, loopback, link-local, metadata-service, and other internal destinations, including when reached through DNS resolution or redirects. Images that can't be fetched MUST appear as plain links to the original URL.
- **FR-029**: Remote image fetching MUST enforce per-message limits on number of images, bytes per image, total bytes, and fetch time, and MUST accept only image content types. Fetching and thumbnailing MUST happen in the background so that posting the message is not delayed. The message MUST still be posted if images fail.

#### Delivery feedback (bounces)

- **FR-030**: When an inbound email can't be posted, the system MUST send a delivery-failure notice to the `From` address **only if** all of the following hold:
  - the sender is verified (FR-011);
  - the email is not auto-submitted, auto-replied, or itself a bounce;
  - the per-recipient bounce rate limit has not been reached.

  Otherwise it MUST send no notice and log the failure.
- **FR-031**: A notice MUST state the reason in plain language (permission denied, too large, malformed, address not accepting mail, conversation no longer available). It MAY include a truncated excerpt of the sender's own message body, up to 1,000 characters. It MUST NOT reveal the name or existence of a channel the sender cannot access. Unknown, revoked, and disabled addresses MUST all produce the same generic "address not accepting mail" wording.
- **FR-032**: A notice MUST NOT include content from other people's messages, including the referenced message for a reply.

#### Catch-all routing

- **FR-033**: Realm administrators MUST be able to enable catch-all routing for their realm. It is **disabled by default**.
- **FR-034**: The catch-all destination MUST be a private channel chosen by a realm administrator. The system MUST reject public and web-public channels as catch-all destinations.
- **FR-035**: Mail routed to catch-all MUST be posted by the Email Gateway bot, never as any user. It MUST show the claimed `From` and original recipient address, labeled as unverified. Remote images MUST NOT be fetched for catch-all mail, and no bounce MUST be sent.
- **FR-036**: Catch-all MUST only receive mail addressed to the realm's own gateway that fails address resolution. Mail with a valid address that fails permission checks MUST NOT be redirected to catch-all.

#### Rate limiting & abuse

- **FR-037**: Inbound processing MUST be rate-limited per claimed sender address, per target channel address, and per realm (the existing per-realm limit stays). Bounce notices and catch-all posts MUST each have their own rate limits.

#### Audit & observability

- **FR-038**: The system MUST log each of the following:
  - every inbound post, recording the claimed sender address, whether it was verified, the resolved user (if any), the target channel, the outcome, and a timestamp;
  - every rejection, with its reason;
  - every bounce sent or suppressed;
  - every catch-all route.

  Logs MUST follow existing email-address redaction practices for gateway addresses (tokens MUST NOT appear in logs in full).
- **FR-039**: The system MUST record changes to email-in settings in the realm's audit log: per-channel enablement, address regeneration, attribution on/off, the unverified-sender policy, and catch-all configuration.
- **FR-040**: If raw inbound messages are kept for troubleshooting, they MUST be deleted after a retention period (default 7 days) and MUST be accessible only to server administrators.

#### Documentation

- **FR-041**: The help center ("Message a channel by email", "Using Zulip via email") and the email-gateway production documentation MUST explain:
  - the new address format;
  - sender attribution and its verification requirement;
  - the unverified-sender policy;
  - reply-by-email for channel messages;
  - catch-all routing;
  - the per-channel and server-level controls.

### Key Entities

- **Channel inbound address**: The shareable address for one channel. Attributes: channel, routing token, creator, fallback sender, unverified-sender policy, content options (include `From` line, footers, quotes), enabled/deactivated state, creation time. Extends today's channel email address concept.
- **Reply token**: A server-side secret issued in a notification email. Attributes: recipient user, referenced message, issue time, expiry, times used, revoked state. Extends today's notification reply address concept.
- **Inbound email event**: A record of one processed email for audit purposes. Attributes: claimed sender, verification result, resolved user, target (channel, topic, or catch-all), outcome/reason, timestamp, and whether a bounce was sent.
- **Realm email-in settings**: Attribution enabled/disabled, catch-all enabled and destination channel, reply-token expiry.
- **Channel email-in setting**: Whether email-in is enabled for the channel.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 3 design-partner organizations have email-in active within the first month of availability.
- **SC-002**: At least 98% of well-formed inbound emails from verified senders who have permission to post are posted successfully. Failures due to permission or size limits count as correct rejections, not failures.
- **SC-003**: 100% of test emails with a forged or unauthenticated `From` are not attributed to the claimed user. This is verified by a test suite covering forged headers, failing alignment, and untrusted authentication results.
- **SC-004**: 100% of attempts to post by email to a channel where the posting user lacks in-app posting permission result in no message being posted.
- **SC-005**: Remote images pointing at internal or non-public destinations are never fetched (0 fetches in a test suite covering private ranges, loopback, link-local, metadata endpoints, DNS rebinding and redirects).
- **SC-006**: Attachments and inline images in inbound emails are viewable and thumbnailed in at least 99% of cases where the same file would succeed as an in-app upload.
- **SC-007**: A verified sender's email appears in the channel within 1 minute of arriving at the gateway in at least 95% of cases.
- **SC-008**: Bounce notices are sent to no unverified sender, and no sender receives more bounce notices than the configured bounce rate limit allows.
- **SC-009**: An administrator can find, copy, disable, or regenerate a channel's inbound address in under 1 minute from channel settings.

## Assumptions

### General

- The existing email mirror's mail reception, queueing, parsing, channel address model, notification reply addresses, attachment upload, and per-realm rate limiting are the foundation. This feature extends them rather than replacing them.
- The gateway host is the server's configured incoming email gateway domain. Self-hosted servers without a configured gateway do not get this feature (as today).
- "Every channel has an address" means an address is available for every channel where email-in is enabled and the viewer can post. Addresses are not created for, or shown to, people who can't use them.
- Converting HTML to Zulip formatting is best effort. Complex layouts (tables used for layout, styled newsletters) are simplified.
- External partners without a Zulip account cannot be attributed. Their mail posts as the address's fallback sender with a visible `From` line, which is today's behavior and meets the "participate without a seat" persona.
- Ticketing systems are typically configured with a bot as the address's fallback sender.
- Success criteria SC-002 and SC-006 are measured from server logs and the audit records in FR-038.

### Decisions that refine the PRD

Nobody was available to answer clarification questions, so these decisions were made during specification. Each one keeps the PRD's goal while closing a way around Zulip's permissions or privacy that the literal PRD text would open.

1. **Sender attribution requires verified sender authentication (PRD §6.2).** The PRD says the `From` address is "taken as the sender's identity" because the mail reached the realm's gateway. The `From` header can be set to anything by whoever sends the mail, and channel addresses are shared. Trusting it as written would let anyone holding an address post as any user, including admins. Decision: attribute only when the mail passes `From`-aligned sender authentication from a trusted source (FR-011). Otherwise use today's fallback-sender behavior with an "unverified" label, or reject, per channel setting (FR-014). Realms can turn attribution off (FR-012). The VP use case still works, because corporate mail domains typically authenticate.
2. **Cross-realm matching (PRD §10 open question).** `From` matching happens only in the realm that owns the target channel. Multiple accounts across realms are therefore never ambiguous.
3. **Address format (PRD §5 story 1 vs §6.1).** User story 1 shows a name-based address (`project-northstar@channels…`), but §6.1 specifies `channel+<channel_id>+<token>@<gateway_host>`. Name-based addresses would be guessable and would remove the secret that ties mail to a channel. Decision: use the §6.1 format only. Friendly name-based aliases are out of scope.
4. **Private channel addresses (PRD §6.3).** Addresses exist for private channels, but they are visible only to people who can post there (FR-006). They never grant posting as a user by themselves (FR-008), can be regenerated (FR-007), and every post is permission-checked at processing time (FR-018).
5. **Reply tokens (PRD §6.4).** The PRD wants tokens that "encode the replying user and message" and work "at leisure". Decision: use opaque, random, server-side tokens rather than tokens that encode identifiers (FR-020). They are bound to one user and message, and rejected when a verified `From` doesn't match (FR-022), which limits forwarded-notification misuse. Permission is re-checked on use (FR-021), and tokens are revocable (FR-024). They expire after a configurable period, default 90 days (FR-023). This keeps "reply at leisure" for realistic delays while limiting how long a leaked notification email stays dangerous.
6. **Remote image fetching (PRD §6.5).** The PRD asks the fetcher to retrieve images "from the sender's own hosts, including internal/enterprise image servers". Fetching internal addresses named by an outside email would let anyone who can email the gateway make the Zulip server request internal network resources and publish the results into a channel (server-side request forgery). Decision: fetch only from publicly routable hosts, through the server's standard outbound request protections. Non-public images become links (FR-028, FR-029). Senders who need internal images included can attach them, or embed them inline as `cid:` parts, which are fully supported.
7. **Bounce notices (PRD §6.6).** The PRD asks to bounce every failure to the `From` address and quote the original content and the resolved target. With forged `From` addresses this turns the gateway into a spam reflector. Quoting the resolved target would also reveal private channel names and confirm which addresses are valid. Decision: bounce only verified, non-automated senders, with rate limits (FR-030). Notices give the reason and may include a truncated excerpt of the sender's own text, but never reveal channels the sender can't access. They use identical wording for unknown, revoked, and disabled addresses (FR-031), and never include other people's content (FR-032).
8. **Catch-all routing (PRD §6.7).** Routing all misaddressed mail into a channel would let anyone on the internet post into the organization. A mistyped private-channel address could also leak its content to a wider audience. Decision: catch-all is opt-in (FR-033), the destination must be a private channel chosen by an admin (FR-034), and mail is posted only by the Email Gateway bot with unverified labels and no image fetching (FR-035). Only unresolvable addresses are routed there; permission failures are not (FR-036).
9. **Rate limiting (PRD §6.8).** Per-sender-address limits alone are easy to evade by forging `From`. Decision: also limit per channel address and per realm, with separate limits for bounces and catch-all (FR-037).
10. **Raw MIME retention (PRD §10 open question).** Raw messages are kept for 7 days, if kept at all, and are restricted to server administrators, because they contain private channel content (FR-040).
11. **Reply scope.** The PRD's non-goal "DM-by-email" is read as "no new DM-by-email capabilities". Existing replies to direct message notifications keep working unchanged (FR-025). The PRD's "outbound email changes" non-goal is read as allowing the `Reply-To` header and reply token on channel notification emails (FR-009), which the PRD itself requires.

### Out of scope

- Threading UI, folders, or other email-client features.
- Changes to outbound notification email content beyond the `Reply-To` address.
- New direct-message-by-email capabilities.
- Name-based or vanity channel addresses.
- Fetching images from non-public network locations.
