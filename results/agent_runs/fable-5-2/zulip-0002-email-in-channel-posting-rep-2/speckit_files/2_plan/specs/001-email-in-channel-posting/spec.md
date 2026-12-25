# Feature Specification: Email-In Channel Posting (Inbound Mail Gateway)

**Feature Branch**: `001-email-in-channel-posting`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Email-In Channel Posting (Inbound Mail Gateway), epic ZS-5120 — extend the existing inbound email mirror so that a person can email a channel and have the message appear as them, reply by email to any channel message, bring attachments and images through, give every channel a clean shareable inbound address, send delivery feedback on failures, and optionally route misaddressed mail to a catch-all channel."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Email a channel and have it appear as me (Priority: P1)

Priya, a VP who prefers email, sends an email from her work address to a
channel's inbound address. The message appears in that channel attributed to
her own Zulip account, in a topic taken from the email subject, exactly as if
she had typed it in the app.

**Why this priority**: Attribution to the real person is the defining
capability requested by every design partner. Without it the feature is no
different from today's email mirror.

**Independent Test**: With email-in enabled for one channel, send an
authenticated email from an address belonging to an active member who may
post there, and confirm that the message appears in the channel under that
member's name in the topic named by the subject.

**Acceptance Scenarios**:

1. **Given** email-in is enabled for a channel and Priya may post there,
   **When** she sends a sender-authenticated email with subject "Q1 plan" to
   the channel's inbound address, **Then** a message with the email's body
   appears in that channel, in topic "Q1 plan", with Priya as its sender.
2. **Given** Priya may not post in a channel under its posting policy,
   **When** she emails that channel's address, **Then** no message is posted
   and she receives delivery feedback saying the message was not posted.
3. **Given** an email whose `From` header names Priya's address but which
   fails sender authentication, **When** it arrives at a channel address,
   **Then** nothing is posted under Priya's account.
4. **Given** a private channel that Priya is not subscribed to, **When** she
   (or anyone) emails its address with a valid routing token, **Then** nothing
   is posted under her account, because she could not post there in the app.
5. **Given** an email with an empty subject, **When** it is posted, **Then**
   it lands in the organization's default topic for messages without a topic.

---

### User Story 2 - Reply by email to a channel message (Priority: P2)

Priya receives a notification email about a channel message. She presses
Reply in her mail client, writes an answer, and sends it. Her reply appears
in the same channel and topic as the message she was notified about,
attributed to her.

**Why this priority**: Two-way participation is what lets inbox-first users
stay in a conversation rather than only start one. It builds on the existing
reply-to-notification mechanism, so it is lower risk than Story 1 but
dependent on the same posting rules.

**Independent Test**: Trigger a notification email for a channel message,
reply to it from a mail client, and confirm that the reply appears in the
original message's channel and topic under the notified user's name.

**Acceptance Scenarios**:

1. **Given** Priya has a notification email for a message in channel
   "northstar", topic "launch", **When** she replies to it by email, **Then**
   her reply is posted to "northstar" > "launch" as Priya.
2. **Given** the notified message has since been moved to another topic or
   channel, **When** Priya replies, **Then** the reply follows the message to
   its current location, provided she may still post there.
3. **Given** Priya has since lost access to the channel, or her account has
   been deactivated, **When** a reply is sent to that reply address, **Then**
   nothing is posted.
4. **Given** a notification email that is several months old, **When** Priya
   replies to it and still has posting access, **Then** the reply is posted.
5. **Given** a reply address with an unknown or revoked token, **When** mail
   is sent to it, **Then** nothing is posted and the token's validity is not
   confirmed to the sender beyond a generic failure notice.

---

### User Story 3 - Attachments and images come through (Priority: P3)

Theo's ticketing system emails updates into a channel. Each update can carry
file attachments and images. The posted message links the attachments and
shows the images the same way an in-app upload would.

**Why this priority**: Fidelity is the third design-partner ask. It adds
value on top of Stories 1 and 2 but neither depends on it.

**Independent Test**: Send an email with one file attachment, one inline
image and one image referenced by a public web address to an enabled channel,
and confirm that the attachment is linked and both images render.

**Acceptance Scenarios**:

1. **Given** an email with a PDF attachment, **When** it is posted, **Then**
   the message contains a working link to the uploaded file, which is subject
   to the same access rules as any file uploaded to that channel.
2. **Given** an email whose HTML body embeds an inline image, **When** it is
   posted, **Then** the image appears in the message as a thumbnail, at the
   position it had in the email.
3. **Given** an email whose HTML body references an image on a public web
   host, **When** it is posted, **Then** the image renders in the message.
4. **Given** an email that references an image on a non-public network
   address (loopback, private range, link-local, cloud metadata), **When**
   it is processed, **Then** the server does not request that address, and
   the message is still posted with the reference shown as a plain link.
5. **Given** an email whose attachments exceed the organization's upload
   size limit or storage quota, **When** it is processed, **Then** the
   outcome follows the same rule as an in-app upload of that size, and the
   sender is told which part was not accepted.
6. **Given** an email with both plain-text and HTML bodies, **When** it is
   posted, **Then** the message is readable Zulip-formatted text with no raw
   HTML or active content.

---

### User Story 4 - Administer channel addresses (Priority: P3)

Dana, an administrator, opens a channel's settings, sees its inbound email
address, copies it to share with colleagues, and can turn email-in on or off
for that channel. If an address has leaked, she can replace it.

**Why this priority**: Address discovery and control are required to use
Story 1 in practice, but an early pilot can run with addresses handed out by
an administrator.

**Independent Test**: In channel settings, enable email-in, copy the address,
confirm that mail to it posts; disable email-in and confirm that mail to the
same address no longer posts; regenerate the address and confirm that the old
one stops working.

**Acceptance Scenarios**:

1. **Given** email-in is available on the server, **When** Dana opens a
   channel's settings, **Then** she sees whether email-in is enabled for the
   channel and, if so, the channel's inbound address with a copy control.
2. **Given** email-in is disabled for a channel, **When** mail arrives at its
   address, **Then** nothing is posted there.
3. **Given** Dana regenerates a channel's address, **When** mail arrives at
   the previous address, **Then** it is treated as addressed to an unknown
   channel.
4. **Given** a user who cannot view a private channel, **When** they look at
   that channel in any part of the product, **Then** they cannot see its
   inbound address or routing token.
5. **Given** email-in is switched off for the whole server, **When** any
   user opens channel settings, **Then** no new-format address or email-in
   control is offered.

---

### User Story 5 - Senders learn when a message was not posted (Priority: P4)

Priya emails a channel she is not allowed to post in. She receives an email
telling her the message was not posted and why, with her original text
included so that she can fix the problem and resend.

**Why this priority**: Feedback raises the post success rate and lowers
support load, but the core flows work without it.

**Independent Test**: Send an authenticated email that is certain to be
refused (for example to a channel where the sender may not post) and confirm
that a failure notice arrives at the sender's address with the reason and
the original text.

**Acceptance Scenarios**:

1. **Given** an authenticated email from a known user that cannot be posted
   because of channel permissions, **When** it is refused, **Then** the
   sender receives one failure notice stating the reason, naming the target
   channel, and quoting the text of their message.
2. **Given** an email that fails sender authentication, **When** it is
   refused, **Then** no failure notice is sent to the address in its `From`
   header.
3. **Given** an email from a sender who has no access to the addressed
   channel, **When** it is refused, **Then** any failure notice gives a
   generic reason and does not disclose the channel's name, existence or
   membership.
4. **Given** an automatically generated email (auto-reply, delivery status
   notice, mailing-list bulk mail), **When** it is refused, **Then** no
   failure notice is sent.
5. **Given** many refused emails from one sender address in a short time,
   **When** the notice limit is reached, **Then** further notices are
   suppressed.

---

### User Story 6 - Misaddressed mail is not lost (Priority: P5)

Dana turns on catch-all routing for her organization and picks a channel
that only administrators can read. A colleague mistypes a channel address.
Instead of vanishing, the email shows up in the catch-all channel, clearly
marked as unverified inbound mail, and Dana forwards it to the right place.

**Why this priority**: It is a safety net for the other stories and carries
the highest abuse potential, so it ships last and off by default.

**Independent Test**: Enable catch-all routing with a chosen channel, send
mail to a non-existent address at the organization's gateway host, and
confirm that it appears in the chosen channel under the gateway identity
with the claimed sender shown as unverified.

**Acceptance Scenarios**:

1. **Given** catch-all routing is enabled for an organization, **When** mail
   arrives for that organization that matches no channel or reply address,
   **Then** it is posted in the configured catch-all channel under the
   gateway identity, never under a user's account, with the claimed sender
   address displayed as unverified.
2. **Given** catch-all routing is not enabled, **When** unmatched mail
   arrives, **Then** it is refused and nothing is posted.
3. **Given** unmatched mail whose recipient address does not identify a
   single organization, **When** it arrives, **Then** it is refused and
   posted nowhere.
4. **Given** a burst of unmatched mail, **When** the catch-all rate limit is
   reached, **Then** further mail is refused until the limit resets.

---

### Edge Cases

- The `From` header holds several addresses, no address, or an address that
  differs from the authenticated sending domain: the mail is not attributed
  to any account.
- The `From` address matches a deactivated user, a bot, or a user in a
  different organization from the one the channel belongs to: no attribution
  to that account.
- The `From` address matches accounts in several organizations on a shared
  server: only the organization that owns the addressed channel is
  consulted.
- The channel id and routing token in an address do not belong together, or
  the token is correct but the id is not: treated as an unknown channel,
  with the same response as any other unknown address.
- The addressed channel has been archived, or the message being replied to
  has been deleted: nothing is posted; the sender gets feedback under the
  rules of Story 5.
- The same email is delivered twice (retry by the sending server): it is
  posted once.
- One email lists several channel addresses as recipients: each address is
  handled independently under its own channel's rules.
- The email is a notification that Zulip itself sent, or mail from the
  gateway's own address: it is not posted and no notice is sent, so that no
  mail loop can form.
- The subject is longer than the maximum topic length, or carries reply and
  forward prefixes: prefixes are removed and the topic is shortened to fit.
- The body is longer than the maximum message length: it is handled the same
  way as today's email mirror handles over-long bodies.
- The body is empty and there are no attachments: nothing is posted.
- The email carries a very large number of attachments or image references,
  an image that is extremely large, or an image link that redirects
  repeatedly: per-message limits apply and the remainder is skipped without
  blocking the post.
- A remote image host is slow or unreachable: the message is still posted
  promptly, with the image shown as a link.
- Email content contains mentions of users, groups or everyone: they take
  effect only to the extent the posting identity could use them in the app.
- A notification email is forwarded to a third person, who then replies to
  the embedded reply address: see the reply-address assumption below.

## Requirements *(mandatory)*

### Functional Requirements

**Addressing**

- **FR-001**: Every channel, public or private, MUST have an inbound address
  of the form `channel+<channel_id>+<token>@<gateway_host>`, where the token
  is a per-channel routing token.
- **FR-002**: Routing tokens MUST be generated randomly with enough length
  that they cannot be guessed or enumerated, and MUST NOT be derivable from
  the channel id, the channel name or any other visible property.
- **FR-003**: An inbound address MUST resolve to a channel only when both
  the channel id and the token match the same channel. Any other combination
  MUST be handled identically to an address that never existed.
- **FR-004**: A channel's inbound address MUST be shown in that channel's
  settings, with a copy control, only to users who can view the channel and
  may post in it. It MUST NOT be exposed to anyone else through any
  interface.
- **FR-005**: Users who may administer a channel MUST be able to replace its
  routing token. The previous address MUST stop working immediately.
- **FR-006**: Addresses issued by the existing email mirror MUST keep
  working with their current behavior.

**Enablement**

- **FR-007**: The whole feature MUST be controlled by a server-level switch
  that is off by default. While it is off, behavior MUST be identical to
  today's email mirror.
- **FR-008**: Each channel MUST have its own email-in switch, changeable by
  users who may administer the channel, and off by default. Mail to a
  channel whose switch is off MUST NOT be posted.

**Sender attribution**

- **FR-009**: An inbound email MUST be posted under a user's account only
  when all of the following hold: the `From` header contains exactly one
  address; that address is the account email of exactly one active,
  non-bot user in the organization that owns the addressed channel; and the
  email has passed sender authentication for that address's domain, as
  established by mail infrastructure the server operator has designated as
  trusted.
- **FR-010**: The `From` header alone MUST NOT be accepted as proof of
  identity. An email that fails, or has no, sender authentication MUST NOT
  be attributed to any user account.
- **FR-011**: Authentication results carried inside the email MUST be
  honoured only when they were added by the operator's designated trusted
  mail infrastructure; results that an external sender could have inserted
  MUST be ignored.
- **FR-012**: Attribution lookups MUST be confined to the organization that
  owns the addressed channel.
- **FR-013**: Each channel MUST have an option, off by default, to accept
  mail from senders that cannot be attributed (no matching account, or not
  authenticated). When the option is on, such mail is posted under the
  gateway identity, with the claimed sender address displayed and marked as
  unverified. When it is off, such mail is not posted.

**Target resolution and posting**

- **FR-014**: The target channel MUST be resolved from the recipient address
  only, never from the body or other headers.
- **FR-015**: The topic MUST be derived from the email subject after
  removing reply and forward prefixes and shortening to the maximum topic
  length. An empty subject uses the organization's existing rule for
  messages without a topic.
- **FR-016**: Before posting under a user's account, the system MUST apply
  exactly the checks that would apply if that user posted the same message
  in the app at that moment: channel access, subscription requirements for
  private channels, the channel's posting policy, topic restrictions,
  mention permissions, and message limits. Possession of a routing token
  MUST NOT grant any permission the user does not otherwise hold.
- **FR-017**: Posts made under the gateway identity (FR-013, FR-034) MUST be
  limited to what the gateway identity is permitted to do in that channel.
- **FR-018**: A given email MUST be posted at most once per addressed
  channel, even if it is delivered repeatedly.

**Reply handling**

- **FR-019**: Notification emails about channel messages MUST carry a
  `Reply-To` address of the form `reply+<reply_token>@<gateway_host>`.
- **FR-020**: A reply token MUST be a random, unguessable reference that
  the server resolves to one user and one message. It MUST NOT embed
  readable or reversible user, message or channel identifiers.
- **FR-021**: A reply to a valid reply address MUST be posted under the
  token's user into the current channel and topic of the token's message.
- **FR-022**: At the time each reply is processed, the system MUST confirm
  that the token's user is active and may post at that destination, using
  the same checks as FR-016. If not, nothing is posted.
- **FR-023**: Reply tokens MUST remain usable for older notifications, with
  no expiry by age alone, and MUST stop working when the user is
  deactivated, when the user resets their own reply addresses, or when an
  administrator revokes them.
- **FR-024**: Users MUST have a way to invalidate all of their outstanding
  reply addresses.
- **FR-025**: Replies to notification emails about direct messages MUST keep
  their current behavior; this feature adds nothing for direct messages.

**Content fidelity**

- **FR-026**: Plain-text and HTML bodies MUST be converted to Zulip message
  formatting. No raw HTML, scripts or other active content may reach the
  posted message.
- **FR-027**: File attachments MUST be stored through the same upload path
  as in-app uploads, with the same size limits, storage quotas, type
  handling and access rules, and MUST be linked in the posted message.
- **FR-028**: Inline images carried inside the email MUST be stored like
  attachments and shown as thumbnails in the message.
- **FR-029**: Images referenced by web address MUST be retrieved only
  through the server's existing restricted path for outbound requests, so
  that requests to loopback, private, link-local, metadata-service and other
  non-public addresses are refused, including when reached through a
  redirect or a host name that resolves to such an address.
- **FR-030**: Retrieval of images from internal or enterprise hosts MUST be
  possible only for destinations that the server operator has explicitly
  allowed in server configuration. Nothing in an email may widen the set of
  reachable destinations.
- **FR-031**: Remote image retrieval MUST be limited per email in count,
  size per image, total size, redirects and time; accept only image content;
  and never forward credentials or internal headers. A failed retrieval MUST
  NOT prevent the message from being posted, and the detail of the failure
  MUST NOT be reported to the email's sender.
- **FR-032**: Remote images MUST be retrieved only for emails that will
  actually be posted, and never for mail routed to the catch-all channel.

**Catch-all routing**

- **FR-033**: Catch-all routing MUST be an organization-level option that is
  off by default and can be turned on only by organization administrators,
  who choose the target channel. The suggested default is a private channel
  named "email" readable by administrators.
- **FR-034**: When catch-all routing is on, mail that is addressed to the
  organization but matches no channel or reply address MUST be posted to
  the target channel under the gateway identity, with the claimed sender and
  the original recipient address displayed and marked as unverified. It
  MUST NOT be attributed to a user account.
- **FR-035**: Catch-all routing MUST apply only when the recipient address
  identifies exactly one organization. Otherwise the mail is refused.
- **FR-036**: Mentions and other notification-triggering content in
  catch-all posts MUST NOT notify anyone.

**Error handling and delivery feedback**

- **FR-037**: Wherever the outcome is known while the email is still being
  received, the system MUST refuse the email at that point rather than
  accept it and send a separate notice later.
- **FR-038**: When an accepted email cannot be posted (unknown channel,
  permission denied, email-in disabled, too large, malformed, unusable reply
  token), the system MUST send one failure notice explaining the reason,
  but only when the email passed sender authentication for its `From`
  address. No notice is sent to unauthenticated `From` addresses.
- **FR-039**: A failure notice MUST quote the text of the original message,
  up to a size limit, without attachments or images, and MUST NOT contain
  more content than the original email did.
- **FR-040**: A failure notice MUST name the target channel only when the
  authenticated sender is a user who can already see that channel. In all
  other cases the notice MUST use one generic reason that does not reveal
  whether the channel exists, whether a token was valid, or who is in the
  channel.
- **FR-041**: No failure notice may be sent in response to automatically
  generated mail, delivery status notices, mail with an empty return path,
  or mail originating from the gateway itself.
- **FR-042**: Failure notices MUST be rate-limited per recipient address
  and per organization.

**Operations, limits and audit**

- **FR-043**: Inbound mail MUST be accepted through the existing email
  mirror intake and processed asynchronously, so that slow processing never
  blocks mail intake.
- **FR-044**: Inbound mail MUST be rate-limited per claimed sender address
  and, because that address can be forged, also per organization and per
  target channel. Unusable-token attempts MUST be rate-limited per sending
  source.
- **FR-045**: Every inbound post, refusal, failure notice and catch-all
  route MUST be logged with the claimed sender address, the authentication
  outcome, the resolved user (if any), the target channel (if any), the
  result and a timestamp.
- **FR-046**: Logs MUST NOT contain message bodies, attachment content, or
  complete routing or reply tokens.
- **FR-047**: Raw inbound emails MAY be kept for troubleshooting for at most
  7 days by default (operator-configurable, including zero), readable only
  by server operators, and MUST then be deleted automatically.
- **FR-048**: Help-center and server-administration documentation MUST
  describe the new addresses, attribution rules, the unverified-sender and
  catch-all options, and the mail-authentication setup the operator needs.

### Key Entities

- **Channel inbound address**: The address through which a channel receives
  email. Belongs to one channel; consists of the channel id and a secret
  routing token; can be replaced; has an enabled state and an
  accept-unverified-senders option.
- **Reply address**: A per-notification address whose secret token refers to
  one user and one message. Can be revoked individually, per user, or by
  account deactivation.
- **Inbound email**: A received message with recipient address, claimed
  sender, authentication outcome, subject, bodies, attachments and image
  references. Kept in raw form only for the troubleshooting window.
- **Gateway identity**: The system sender used for posts that cannot be
  attributed to a user (unverified senders and catch-all posts).
- **Catch-all setting**: Per-organization choice of whether unmatched mail
  is kept and, if so, in which channel.
- **Inbound mail log entry**: Record of one processing outcome: claimed
  sender, authentication outcome, resolved user, target channel, result,
  time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 98% of authenticated emails sent by users to channels
  where they may post result in a posted message attributed to that user.
- **SC-002**: 95% of successfully posted emails appear in the channel within
  one minute of being accepted.
- **SC-003**: In testing, 0 messages are posted under a user's account from
  emails that fail sender authentication, across a suite of forged-sender
  cases.
- **SC-004**: In testing, 0 messages are posted by email that the same
  identity would have been refused when posting in the app, across the full
  matrix of channel privacy and posting-policy settings.
- **SC-005**: In testing, 0 requests are made by the server to non-public
  network addresses as a result of email content, across a suite of crafted
  image references including redirects and deceptive host names.
- **SC-006**: Attachments and images accepted by email display and download
  the same as the same files uploaded in the app, for every file type in the
  in-app upload test set.
- **SC-007**: At least 90% of replies to notification emails land in the
  channel and topic of the message being replied to on the first attempt.
- **SC-008**: An administrator can find, copy and share a channel's inbound
  address in under 30 seconds from opening the channel's settings.
- **SC-009**: Every refused email from an authenticated sender produces
  exactly one failure notice, and unauthenticated or automated mail produces
  none.
- **SC-010**: At least three design-partner organizations have email-in
  active within the first month of availability.

## Assumptions

**Decisions that depart from, or narrow, the PRD** (each should be confirmed
by the PRD author and eng lead before planning):

- **Sender identity requires authentication (PRD §6.2).** The PRD says the
  `From` address is taken as the sender's identity because the mail reached
  the gateway address. A `From` header can be set to any value by any
  sender, and channel addresses are meant to be shared, so that rule would
  let anyone who learns an address post as any member, including
  administrators, and would defeat the PRD's own goal that email-in must
  not bypass posting policy. This spec therefore attributes a post to a
  user only when the email passes sender authentication for the `From`
  domain (FR-009 to FR-011). Consequence: users whose mail domain does not
  publish or pass authentication cannot be attributed, and self-hosted
  operators must have a mail front end that performs these checks.
- **Remote image retrieval stays behind the outbound-request restrictions
  (PRD §6.5).** The PRD asks that the fetcher reach internal or enterprise
  image servers named in the mail. Letting email content direct the server
  to internal addresses would give any outside sender a way to probe or
  read from the operator's internal network. This spec keeps the server's
  existing outbound restrictions and lets only the operator allow specific
  internal destinations (FR-029, FR-030). Images on hosts the server cannot
  reach are shown as links.
- **Failure notices are limited (PRD §6.6).** Sending notices that quote
  message content to whatever address appears in `From` would let the
  gateway be used to deliver arbitrary content to third parties, and naming
  the resolved target would reveal private channels and confirm guessed
  tokens. Notices go only to authenticated senders, quote only the sender's
  own text, and name the channel only to people who can already see it
  (FR-038 to FR-042).
- **Catch-all routing is opt-in and unattributed (PRD §6.7).** Routing all
  unmatched mail into a channel by default would let anyone on the internet
  put content into every organization. It is off by default, per
  organization, posts under the gateway identity only, never notifies, is
  rate-limited, and is skipped when the organization cannot be determined
  (FR-033 to FR-036). Administrators should pick a channel with a restricted
  audience, because misaddressed mail may have been meant for a private
  channel.
- **Reply tokens are opaque references (PRD §6.4).** The PRD says the token
  "encodes" the user and message context. This spec requires a random
  reference resolved by the server, as the existing notification-reply
  mechanism does, so that tokens cannot be forged or decoded.
- **Per-channel enablement defaults to off (PRD §6.3, §8).** The PRD says
  addresses exist for all channels and also that rollout is behind
  per-channel enablement. Every channel has an address, but it accepts mail
  only after someone who administers the channel turns email-in on.

**Other assumptions**

- The address form in PRD §6.1 is authoritative. The friendlier address in
  user story 1 (`project-northstar@channels...`) is treated as illustrative;
  name-only addresses with no secret are not offered.
- A reply address acts as a credential for posting as its user in one
  conversation, as today's notification reply addresses do. Because the PRD
  requires that replies work from any mail client at any later time, replies
  are not additionally required to come from the user's own address. The
  risk of a forwarded notification is bounded by FR-022 to FR-024.
- "Reply to any channel message" means replying to any notification email
  the user receives about a channel message. No new kinds of outbound email
  are introduced, consistent with the PRD's non-goals.
- The external-partner and ticketing-system personas have no account to be
  attributed to. They are served by the accept-unverified-senders option
  (FR-013), under which their mail posts under the gateway identity with
  the claimed sender shown, as the current mirror does.
- PRD open question on a `From` address matching accounts in several
  organizations: resolved by FR-012; the addressed channel determines the
  organization.
- PRD open question on raw email retention: resolved by FR-047 at 7 days,
  with access limited to server operators because raw emails may contain
  private-channel content.
- On servers where one gateway host serves many organizations, unmatched
  mail usually cannot be tied to an organization, so catch-all routing
  depends on the organization having its own gateway host or address
  pattern.
- Matching a `From` address to a user uses the user's real account email,
  compared case-insensitively, regardless of the user's email-visibility
  setting. No alias or secondary-address matching is included.
- Existing per-address options of the current mirror (show sender, include
  footer, include quoted text, prefer HTML) keep working for existing
  addresses; whether the new address form carries them is left to planning.
- Rate-limit values, size and count limits for images, and the quoted-text
  limit for failure notices are set during planning, starting from the
  current mirror's and upload system's limits.
- Design-partner rollout order (Zulip Cloud first, then self-hosted in
  15.0) is a release-management matter and does not change the behavior
  specified here.
