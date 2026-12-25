# Feature Specification: Email-In Channel Posting

**Feature Branch**: `001-email-in-channel-posting`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: PRD "Email-In Channel Posting (Inbound Mail Gateway)", epic ZS-5120, last updated 2026-11-22. In summary: turn the existing inbound email mirror into a first-class way to participate by email. A person emails a channel and the message appears as them; they can reply to channel messages by email; attachments and images come through; every channel has a shareable inbound address; failures are reported to the sender; misaddressed mail can be found by an administrator.

## Terms

- **Channel address**: the shareable inbound address of one channel.
- **Reply address**: the address placed in the Reply-To of a channel message notification email.
- **Verified sender**: the author address of an email, once the gateway has confirmed that the domain in the visible `From` address actually authorized that email (see FR-010). An email whose `From` has merely been read, not confirmed, has no verified sender.
- **Email Gateway identity**: the existing system bot that posts mirrored email.
- **Existing generated address**: a channel email address created with today's "Generate email address" feature, whose posting identity was chosen by its creator.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Email a channel and appear as myself (Priority: P1)

Priya, a VP who lives in her inbox, sends an email to a channel's address. The message appears in the channel under her own name, in a topic taken from the subject. Nobody else can cause a message to appear under her name by writing her address in the `From` line.

**Why this priority**: Attribution is the defining capability of the feature. It is only valuable if colleagues can trust that a message shown as Priya's came from Priya.

**Independent Test**: Enable email-in on a channel, send a properly authenticated email from an account holder's address, and confirm the post's author and topic. Send the same email with a forged `From` and confirm nothing is posted.

**Acceptance Scenarios**:

1. **Given** Priya may post in an email-in enabled channel, **When** she emails the channel address with subject "Q1 plan", **Then** the message appears in that channel, authored by Priya, in topic "Q1 plan".
2. **Given** an attacker knows the channel address, **When** they send an email whose `From` is Priya's address but which her domain did not authorize, **Then** nothing is posted under any identity, no attachment is stored, no image is fetched, and no email is sent to Priya's address.
3. **Given** Priya may read but not post in a channel, **When** she emails its address, **Then** nothing is posted and she is told the message was not delivered.
4. **Given** Priya may not start new topics in a channel, **When** she emails it with a subject that matches no existing topic, **Then** the message is refused, exactly as it would be in the app.
5. **Given** Priya's account is deactivated, **When** an email from her address arrives, **Then** it is not posted.
6. **Given** Priya has accounts in two organizations on the same server, **When** she emails a channel address of one, **Then** she is matched only to her account in the organization that owns that channel.
7. **Given** Priya once emailed a third party, **When** that party re-submits her original, validly signed email to a channel address, **Then** it is not posted.

---

### User Story 2 - Get, share and control a channel's address (Priority: P1)

Dana, an administrator, turns on email-in for selected channels, copies each channel's address to share it, and can turn email-in off or replace an address that has leaked.

**Why this priority**: No one can use Story 1 without an address, and per-channel control is a rollout condition.

**Independent Test**: Enable, copy, replace and disable a channel's address in channel settings, sending a test email after each step.

**Acceptance Scenarios**:

1. **Given** email-in is available to the organization, **When** Dana enables it on a channel, **Then** the channel's address is shown in channel settings with a way to copy it, and mail to it is accepted.
2. **Given** an enabled channel, **When** Dana disables email-in, **Then** subsequent mail to its channel address and to reply addresses issued while it was enabled is refused.
3. **Given** a leaked address, **When** Dana replaces it, **Then** the old address stops working immediately and the new one works.
4. **Given** a private channel, **When** a person without access to it uses the app or the API, **Then** they cannot obtain its address, and nothing in the address itself reveals the channel's name.
5. **Given** a member who cannot administer the channel, **When** they view its settings, **Then** they cannot enable, disable or replace the address.

---

### User Story 3 - Reply to a channel message by email (Priority: P2)

Priya receives a notification email about a channel message, replies from her mail client, and the reply appears as her in the same conversation.

**Why this priority**: Two-way email completes the experience, but relies on the verification and permission behavior from Story 1.

**Independent Test**: Trigger a channel notification email, reply to it, and confirm author, channel and topic; repeat from a different person's address, and after expiry.

**Acceptance Scenarios**:

1. **Given** a channel message notification sent to Priya, **When** she replies from her account's email address, **Then** the reply appears as her in that message's channel and topic, without the quoted history.
2. **Given** the message has since moved to another topic, **When** she replies, **Then** the reply lands in the message's current topic.
3. **Given** Priya forwarded the notification to someone else, **When** that person writes to the reply address, **Then** nothing is posted as Priya or as them.
4. **Given** Priya has lost permission to post in the channel, **When** she replies to an old notification, **Then** nothing is posted and the refusal reveals no channel or topic information she can no longer see.
5. **Given** a reply address older than its validity period, **When** Priya replies, **Then** nothing is posted and she is told that the reply address expired and to reply in the app.
6. **Given** a valid reply address, **When** Priya sends several distinct replies, **Then** each is posted.

---

### User Story 4 - Attachments and images come through (Priority: P2)

People and systems send email containing files and images; these arrive in the channel intact.

**Why this priority**: Fidelity was requested by all design partners, but text posting is useful without it.

**Independent Test**: Send emails with an attachment, an embedded image, a public remote image and a remote image on an internal host, and inspect each resulting post.

**Acceptance Scenarios**:

1. **Given** a permitted sender, **When** they attach files within the organization's limits, **Then** each file is linked in the message and is accessible to exactly the people who can access that message.
2. **Given** an email with an embedded image, **When** it is posted, **Then** the image renders like an uploaded image, even if the email also has a plain-text version.
3. **Given** an email referencing an image on a publicly reachable host, **When** it is posted, **Then** a stored copy renders and readers' devices do not contact the remote host.
4. **Given** an email referencing an image at an internal, loopback, link-local or cloud-metadata destination, directly or through a redirect or name lookup, **When** it is processed, **Then** no request reaches that destination and the message still posts with a placeholder for the image.
5. **Given** a remote image that is slow, too large or not an image, **When** the email is processed, **Then** the text still posts promptly, with a placeholder.

---

### User Story 5 - External partners and automated systems (Priority: P2)

An external partner without an account, or Theo's ticketing system, emails into a channel whose administrator chose to accept such mail. The post is clearly marked as coming from an external sender.

**Why this priority**: Two of the three design partners need it, but it is independent of member attribution.

**Independent Test**: Enable external senders on one channel only; send from an address with no account to that channel and to another.

**Acceptance Scenarios**:

1. **Given** a channel accepting external senders, **When** a verified sender with no account emails it, **Then** the message is posted by the Email Gateway identity and shows the sender's email address.
2. **Given** a channel not accepting external senders (the default), **When** the same email arrives, **Then** nothing is posted.
3. **Given** a channel accepting external senders, **When** an email claims an account holder's address but cannot be verified, **Then** it is refused and is not posted as an external message.
4. **Given** the administrator who enabled external senders can no longer post in the channel, **When** external mail arrives, **Then** it is refused until someone with permission re-enables the option.
5. **Given** a ticketing system using an existing generated address, **When** email-in is enabled, **Then** its mail continues to post as before.

---

### User Story 6 - Know when a message was not delivered (Priority: P3)

A sender whose message could not be posted learns why, so they can correct and resend it.

**Why this priority**: Important for trust, but only affects failures.

**Independent Test**: Cause each failure type as a verified and as an unverified sender and inspect every outgoing email and delivery refusal.

**Acceptance Scenarios**:

1. **Given** a verified sender with an account, **When** their message is refused for an oversize attachment, **Then** they receive one notice with the reason, how to fix it, the original subject, and a short excerpt of their own text.
2. **Given** a verified sender who cannot access the target channel, **When** their message is refused, **Then** the notice does not name the channel or confirm that it exists.
3. **Given** an unverified sender, **When** their message is refused, **Then** the gateway refuses it during mail delivery and sends no email to the claimed address.
4. **Given** an automatic reply or a delivery failure report, **When** it reaches the gateway, **Then** no notice is generated.

---

### User Story 7 - Find misaddressed mail (Priority: P3)

Dana designates a restricted channel in which mail from the organization's own members to an unrecognized gateway address is collected, so she can redirect it.

**Why this priority**: A convenience on top of delivery notices, with real privacy consequences if misconfigured; it should not block the core feature.

**Independent Test**: Configure the catch-all, then send mail to an unrecognized address as a member and as an outsider.

**Acceptance Scenarios**:

1. **Given** a catch-all channel is configured, **When** a verified member emails an unrecognized address on the organization's gateway host, **Then** the mail appears in that channel, posted by the Email Gateway identity with the sender and the address used, and the sender is told it did not reach a channel.
2. **Given** no catch-all is configured (the default), **When** such mail arrives, **Then** it is refused.
3. **Given** any catch-all configuration, **When** mail arrives for an expired reply address, or a channel address that is disabled or has a wrong token, **Then** it is refused and never copied to the catch-all.
4. **Given** mail whose organization cannot be determined from the gateway host, **When** it arrives, **Then** it is refused and is visible to no organization.

### Edge Cases

- **Ambiguous author**: an email with several `From` headers or addresses, or a malformed one, is refused. Display names are never used for identification.
- **Mailing lists, forwarding and blind copy**: mail whose visible recipients do not include the channel address, or whose authentication was broken in transit, is refused at the channel address. Existing generated addresses remain the supported route for mailing lists.
- **Author address belongs to a bot or placeholder account**: never posted as that account.
- **Several channel addresses in one email**: each is evaluated independently; failure of one does not affect the others.
- **Repeated delivery of the same email**: posted at most once per target.
- **Empty or missing subject**: existing "no subject" topic behavior applies; channels without topics follow their own topic policy.
- **Over-long subject**: the topic is shortened and the full subject is included in the body.
- **Email with attachments and no text**: posted with the attachments.
- **Empty email**: refused with a notice.
- **Over-long body**: truncated with a visible marker; attachments remain linked.
- **Archived channel, or organization deactivated**: refused.
- **Original message deleted before a reply**: refused, with advice to post in the app.
- **Original message moved to a channel the user cannot post in**: refused without naming the new location.
- **Group and wildcard mentions**: subject to the author's in-app permissions; external and catch-all posts never notify through wildcard or group mentions.
- **Verification cannot be completed** (for example, a temporary lookup failure): delivery is deferred so the sending server retries; the mail is never accepted as verified.
- **Mail servers that rewrite `+`**: the same address written with `.` as separator is accepted.
- **Feature switched off after use**: channel addresses and new-style reply addresses are refused; pre-existing mirror features keep working.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and administration

- **FR-001**: Email-in MUST be available only when enabled at all three levels: the server (`EMAIL_IN_ENABLED`), the organization, and the individual channel. All three MUST be off by default.
- **FR-002**: Organization administrators MUST control the organization setting. Users who can administer a channel MUST control that channel's setting.
- **FR-003**: With email-in off, today's behavior for existing generated addresses and notification replies MUST be unchanged. With it on, existing generated addresses MUST continue to work as their creators configured them.

#### Addressing

- **FR-004**: Every channel, public or private, MUST be able to have one shared channel address of the form `channel+<channel_id>+<token>@<gateway_host>`. The token MUST be unguessable, and the address MUST NOT contain the channel name.
- **FR-005**: Channel settings MUST show the address, with a copy action, to users who can both access and post in the channel. While email-in is off for the channel, only users who can administer it MUST see that an address exists.
- **FR-006**: Users who can administer the channel MUST be able to replace its address; the previous one MUST stop working immediately.
- **FR-007**: The target MUST be resolved only when the channel id and token both match the same channel. A mismatch, an unknown id and a disabled channel MUST be indistinguishable to unverified senders.
- **FR-008**: Possession of a channel address MUST NOT by itself grant permission to post or establish anyone's identity.

#### Sender verification and attribution

- **FR-009**: A message sent to a channel address by a verified sender whose address matches an active, human account in the channel's organization MUST be posted as that user. Matching MUST use the account's real email address, ignore letter case, and consider only that organization.
- **FR-010**: The gateway MUST verify the `From` address before relying on it, by requiring a passing domain-level email authentication result (SPF or DKIM) that aligns with the domain of the visible `From` address. This MUST apply even if the domain publishes no enforcement policy.
- **FR-011**: Verification MUST be performed by the gateway itself, or taken from a mail system the server operator has explicitly designated as trusted. Authentication claims contained in an email from any other source MUST be ignored.
- **FR-012**: Mail that cannot be verified MUST be refused and MUST NOT be posted under any identity. The refusal MUST NOT reveal whether the claimed address has an account.
- **FR-013**: To prevent re-submission of genuine mail, the channel or reply address MUST appear in the email's visible To or Cc recipients, the email MUST be dated within the last 7 days, and a given email MUST be posted at most once per target. Where verification rests on a signature, that signature MUST cover the author, recipients, date, subject, message identifier and entire body.
- **FR-014**: Each channel MUST have an "accept external senders" option, off by default. When on, mail from a verified sender with no account in the organization MUST be posted by the Email Gateway identity with the sender's address shown. Changing this option requires permission both to administer and to post in the channel.
- **FR-015**: External posts MUST be authorized against the current permissions of the user who enabled the option.
- **FR-016**: Mail from an address belonging to a deactivated, bot or placeholder account MUST be refused, not treated as external.

#### Permissions and posting

- **FR-017**: Email posts MUST be subject to every rule that applies to the same user posting in the app, including channel access, posting permission, topic creation, topic policy, mention restrictions, content limits and archived state. Permissions MUST be evaluated when the message is posted, not only when mail is received.
- **FR-018**: The topic MUST be derived from the subject, with reply and forward prefixes and disallowed characters removed.
- **FR-019**: No attachment may be stored and no remote image fetched until the sender has been verified and authorized to post to the target.

#### Replies

- **FR-020**: Notification emails for messages in email-in enabled channels MUST carry a Reply-To of the form `reply+<reply_token>@<gateway_host>`, unique to that notification email. Notifications for other channels MUST keep today's reply mechanism, so that no user loses the ability to reply. Other aspects of notification emails MUST NOT change.
- **FR-021**: The reply token MUST be unguessable and opaque; it MUST NOT disclose the user, channel, topic or message to someone reading it.
- **FR-022**: A reply MUST be posted only if the verified sender is the user to whom the notification was sent. The reply token alone MUST NOT be sufficient.
- **FR-023**: Replies MUST be posted in the referenced message's current channel and topic, subject to FR-017 and to the channel's email-in setting.
- **FR-024**: Reply addresses MUST be usable repeatedly for 90 days by default (configurable by the server operator), and MUST stop working when they expire or when the user is deactivated or changes email address.
- **FR-025**: Replies to direct message notifications MUST continue to use today's mechanism unchanged.

#### Content

- **FR-026**: Plain-text and HTML bodies MUST be converted to Zulip formatting, with quoted history and signatures removed as they are today.
- **FR-027**: Attachments MUST be stored through the normal upload path, count against the same size and storage limits, and follow the same access rules as files uploaded in the app. If any attachment exceeds a limit, the whole message MUST be refused with a notice rather than posted incomplete.
- **FR-028**: Embedded images MUST be stored and rendered like uploaded images, whichever version of the body is used.
- **FR-029**: Remote images MUST be fetched once by the server, stored, and rendered from the stored copy. The fetch MUST NOT delay the message text.
- **FR-030**: Remote images MUST be fetched only from publicly routable destinations over HTTP or HTTPS. This MUST be enforced against the destination actually contacted, including after redirects and name resolution. Fetches MUST carry no credentials or information identifying users or the channel.
- **FR-031**: On self-hosted servers only, the server operator MAY list specific internal image hosts that are allowed. The list MUST be empty by default and MUST NOT be influenced by email content or by organization administrators. Zulip Cloud MUST NOT offer it.
- **FR-032**: Remote images MUST be limited to 10 per message, 10 MB each and 10 seconds each by default, and content that is not a supported image MUST be discarded. An image that cannot be fetched MUST leave a neutral placeholder showing its description, without an automatically loaded remote resource.

#### Delivery feedback

- **FR-033**: When mail from a verified sender is refused, the sender MUST receive at most one notice per email, with a plain-language reason, suggested next step and the original subject.
- **FR-034**: Notices to verified account holders MUST also include an excerpt, of at most 500 characters, of the text they wrote. Notices MUST NOT include attachments, images, quoted history or HTML from the original, nor any channel address or reply address.
- **FR-035**: Notices MUST name the target channel only if the verified sender has an account with current access to it. Otherwise the reason MUST be generic.
- **FR-036**: The gateway MUST NOT send any email to an unverified address. Unverified mail MUST be refused within the mail delivery exchange, so that a legitimate sender is informed by their own mail provider. Where mail is collected by polling a mailbox, it MUST be dropped and logged.
- **FR-037**: Notices MUST be marked as automatic and MUST NOT be sent in response to automatic replies, bulk mail or delivery reports. Notices MUST be limited to 5 per hour per recipient by default.
- **FR-038**: Automatic replies and delivery reports MUST NOT be posted through channel or reply addresses. Automatically generated mail, such as ticket updates, MUST be accepted at channel addresses.

#### Catch-all

- **FR-039**: Organization administrators MUST be able to designate one catch-all channel; none is designated by default. Only a private channel MUST be selectable, and catch-all posting MUST stop if the channel later becomes non-private or is archived.
- **FR-040**: Only mail from a verified active member of the organization, to a gateway host belonging to exactly that organization, and to an address not resembling a channel, reply or existing generated address, MUST be routed to the catch-all. All other unmatched mail MUST be refused. The reserved `postmaster` address MUST keep its present behavior.
- **FR-041**: Catch-all posts MUST be made by the Email Gateway identity, never as the sender, and MUST NOT fetch remote images. The sender MUST be told the message did not reach a channel.

#### Abuse protection and observability

- **FR-042**: Inbound mail MUST be rate-limited per verified sender (default 10 per minute and 100 per hour, configurable), in addition to the existing per-organization limit. Unverified mail MUST be limited by its sending source, and MUST NOT count against the person whose address it claims or against the organization.
- **FR-043**: Every accepted post, refusal, notice and catch-all route MUST be recorded with timestamp, claimed sender address, verification result, resolved user if any, organization and channel if resolved, outcome and reason. Records MUST NOT contain message content or usable address tokens.
- **FR-044**: Enabling, disabling, replacing addresses, and changing external-sender or catch-all settings MUST be recorded with the acting user in the organization's audit history.
- **FR-045**: Raw email MUST be retained only for verified mail that failed because of a processing error, for at most 7 days by default (configurable, including not at all), accessible only to server operators, and then deleted automatically.
- **FR-046**: Help center, server operator and API documentation MUST describe the new behavior, including how verification works and what to do when a sender's domain cannot be verified.

### Key Entities

- **Channel address**: one current address per channel; has a token, enabled state, external-sender option and the user who authorized it, and creation and replacement times. Distinct from existing generated addresses, which belong to a creator and a chosen posting identity.
- **Reply address**: belongs to one notification email; refers to one user and one message; has creation and expiry times.
- **Inbound email**: one received email and target; has claimed author, verification result, message identifier, content and outcome.
- **Delivery notice**: an automatic explanation sent to a verified sender about one refused email.
- **Catch-all setting**: an organization's optional reference to a private channel.
- **Email-in log record**: the outcome of one inbound email or notice, without content or tokens.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 3 design partners have active email-in use within one month of launch.
- **SC-002**: At least 98% of emails from verified, permitted senders that are within content limits are posted correctly.
- **SC-003**: 95% of such emails appear in the channel within 1 minute of receipt.
- **SC-004**: In adversarial testing covering forged authors, look-alike display names, multiple authors, forged authentication claims and re-submitted genuine mail, 0 messages are posted as a person who did not send them.
- **SC-005**: In a side-by-side comparison of all channel permission settings, 100% of posting decisions by email match those in the app.
- **SC-006**: In testing with internal, loopback, link-local, metadata, redirecting and changing-name destinations, 0 image requests reach a non-public destination that an operator has not allowed.
- **SC-007**: 0 emails are sent to unverified addresses, and 0 notices reveal a channel the recipient cannot access.
- **SC-008**: 100% of attachments and embedded images accepted for in-app upload are also accepted and display equivalently when emailed.
- **SC-009**: A channel administrator can enable email-in and copy the address in under 1 minute without documentation.
- **SC-010**: Every inbound email can be traced to a recorded outcome and reason.
- **SC-011**: Existing generated addresses and direct message notification replies show no change in behavior after launch.

## Assumptions

### Decisions that depart from the PRD

These PRD statements conflict with its goals of trustworthy attribution and respect for channel permissions. The PM and engineering lead should confirm them before implementation.

- **Sender identity (§6.2)**: The PRD treats `From` as proof of identity because mail reached the gateway. Anyone can write any `From` address, so delivery proves nothing about the author. Verification is required (FR-010 to FR-013). Consequence: people whose domains do not support email authentication cannot use channel addresses.
- **Reply addresses (§6.4)**: The PRD makes the token sufficient and sets no lifetime. Notification emails are often forwarded, which would hand over the ability to post as the recipient. Replies must come from the recipient (FR-022) and expire after 90 days (FR-024). Consequence: replying from an alias or second mailbox is refused.
- **Internal image servers (§6.5)**: Fetching whatever internal address an email names would let senders direct requests into Zulip's or a customer's private network. Only public hosts are fetched, with an operator-controlled exception on self-hosted servers (FR-030, FR-031). Embedding images in the email works everywhere.
- **Bounces (§6.6)**: Replying to an unverified `From` sends unwanted mail to uninvolved people, and quoting content and target can disclose private information. Notices go only to verified senders, with a short excerpt and conditional channel name (FR-033 to FR-036).
- **Catch-all (§6.7)**: A default `#email` channel would expose misaddressed, possibly private, mail to a broad audience and invite spam. It is opt-in, private and limited to members' mail (FR-039 to FR-041). Other mail is refused with an explanation to the sending server rather than silently lost.
- **Raw email retention (§10)**: 7 days is kept as the maximum, but limited to processing failures, so that content deleted in Zulip does not survive in a separate store.

### Interpretations of the PRD

- **Address form**: User story 1 shows `project-northstar@…` whereas §6.1 specifies `channel+<channel_id>+<token>@…`. The latter is used: name-based addresses would be guessable and would reveal private channel names.
- **Unknown channel**: §6.6 says to bounce and §6.7 says to route to the catch-all. Mail resembling a channel or reply address is refused; only other addresses are eligible for the catch-all.
- **External partners and ticketing systems**: §4 includes people without accounts but §6.2 covers only account holders. The external-sender option fills this gap. Systems that cannot send authenticated mail continue to use existing generated addresses.
- **Multiple accounts (§10)**: The recipient address determines the organization; accounts elsewhere are irrelevant and are not disclosed.
- **"Any channel message"**: Means any channel message for which the user received a notification email; which messages trigger email is unchanged.
- **"For all channels" and "per-channel enablement"**: Every channel can have an address, but it accepts mail only once enabled. An organization-level switch is added to support the three-partner rollout.
- **Presentation**: Verified posts look like the user's other messages, as the PRD asks; their email origin is available in logs rather than marked in the interface.

### Defaults and dependencies

- The numeric defaults (90-day replies, 7-day mail age, image, notice and sender limits) are starting points to be tuned with design partners.
- Existing generated addresses let their holder post as the identity chosen by the creator without sender verification. That deliberate, pre-existing choice is out of scope to change; the new shared channel address never works this way.
- Reply addresses issued by today's mechanism, whether before email-in is enabled or for channels without it, keep today's behavior, including not checking who sent the reply. Disabling email-in on a channel therefore returns it to today's reply behavior for new notifications; it does not block replies altogether.
- The feature depends on a configured incoming email gateway. Servers that poll a mailbox use their mailbox's address pattern, and can accept only mail that remains verifiable after collection.
- On servers hosting several organizations, the catch-all requires a gateway host dedicated to the organization.
- Existing email parsing, uploads, image thumbnailing, protected outgoing requests and organization rate limits are reused.
- Out of scope: full email client features, other outbound email changes, new direct-message-by-email capability, and creating accounts from email.
- `.specify/memory/constitution.md` is an unfilled template, so repository guidelines in `AGENTS.md` are the governing constraints.
