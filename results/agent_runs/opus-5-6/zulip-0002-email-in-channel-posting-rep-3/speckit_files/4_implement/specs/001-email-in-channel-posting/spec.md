# Feature Specification: Email-In Channel Posting

**Feature Branch**: `001-email-in-channel-posting`

**Created**: 2026-12-26

**Status**: Draft

**Input**: PRD "Email-In Channel Posting (Inbound Mail Gateway)", last updated 2026-11-22, epic ZS-5120. Summary: let people participate in Zulip channels by email. Mail to a channel's address is posted as the person who sent it; any channel message notification can be answered by email; attachments and images come through; every channel has a shareable address; and posting by email respects the same permissions as posting in the app.

> **Reviewers, read first**: this spec changes several PRD behaviours because, as written, they would let outsiders impersonate users, read private content or reach internal systems. Each change is listed with its reason and cost in [Departures from the PRD](#departures-from-the-prd).

## Terms

- **Verified sender**: an email whose visible `From` address has been confirmed, by standard email authentication for that address's domain, to have been sent with that domain's authorization. A `From` address alone is only a claim, which anyone can type.
- **Member**: a person with an active account, including guests, in the organization that owns the target channel.
- **External sender**: a verified sender whose address belongs to no account in that organization.
- **Channel address**: the shareable address of one channel, `channel+<channel_id>+<token>@<gateway_host>`.
- **Reply address**: the address embedded in a notification email, `reply+<reply_token>@<gateway_host>`.
- **Existing generated addresses**: addresses created with today's "Generate email address" feature, which post as a fixed sender chosen when the address was generated.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Email a channel and post as yourself (Priority: P1)

Priya, a VP who lives in her inbox, emails a channel's address. Her message appears in the channel under her own name, in a topic taken from the subject line, exactly as if she had posted it in the app. Nobody else can make a message appear under her name by typing her address into an email.

**Why this priority**: Attribution is the defining capability and what the design partners asked for first. It is only valuable if colleagues can trust the name on the message.

**Independent Test**: Enable email-in on one channel, send verified mail from a member's address, and confirm the post's author, topic and content. Then send the same mail from an unauthorized server and confirm that nothing is posted.

**Acceptance Scenarios**:

1. **Given** email-in is enabled for a channel Priya may post in, **When** she sends verified mail with the subject "Q3 plan" to its address, **Then** the message appears in topic "Q3 plan" with Priya as its author.
2. **Given** an attacker knows Priya's address and the channel address, **When** they send mail with Priya's address in `From` that fails verification, **Then** nothing is posted, under any name, and Priya's mailbox receives nothing.
3. **Given** the channel does not let Priya post, **When** she emails it, **Then** nothing is posted and she is told that the message was not accepted.
4. **Given** a private channel Priya is not in, **When** she emails its correct address, **Then** nothing is posted and the response reveals neither the channel's name nor its content.
5. **Given** Priya's account is deactivated, **When** verified mail arrives from her address, **Then** nothing is posted, even if the channel accepts external senders.
6. **Given** Priya has accounts in two organizations on the same server, **When** she emails a channel in one of them, **Then** she posts as her account in that channel's organization only.

---

### User Story 2 - Reply to a channel message by email (Priority: P1)

Priya receives a notification email about a channel message, presses Reply in her mail client, and her answer lands in that message's conversation under her name.

**Why this priority**: Two-way email is the second core request, and extends a flow users already rely on.

**Independent Test**: Trigger a notification email for a channel message, reply from the recipient's mailbox, and confirm author, channel and topic. Reply from a different mailbox and confirm that nothing is posted.

**Acceptance Scenarios**:

1. **Given** Priya received a notification for a message in topic "Launch", **When** she replies from her account's address, **Then** her reply is posted in "Launch" as Priya, without the quoted original.
2. **Given** the message has since been moved to another topic or channel, **When** she replies, **Then** the reply goes to its current location if she can read and post there, and is otherwise refused.
3. **Given** Priya forwarded the notification to a colleague, **When** the colleague replies to its reply address, **Then** nothing is posted as Priya.
4. **Given** Priya has lost access to the channel since the notification, **When** she replies, **Then** nothing is posted and she is told that it was not accepted.
5. **Given** a notification 60 days old, **When** she replies, **Then** the reply is posted normally.
6. **Given** a notification older than the reply address lifetime, **When** she replies, **Then** nothing is posted and she is told that the address has expired and to reply in Zulip.
7. **Given** Priya's vacation auto-responder answers a notification, **When** that mail arrives, **Then** nothing is posted and no response is sent.

---

### User Story 3 - Manage and share channel addresses (Priority: P1)

Dana, an administrator, turns on email-in for selected channels, copies each channel's address to share it, replaces an address that has leaked, and turns email-in off again.

**Why this priority**: Posting depends on an enabled channel with a visible address, and administrators need control before anything goes live.

**Independent Test**: Exercise enable, copy, replace and disable on one channel, sending mail after each step.

**Acceptance Scenarios**:

1. **Given** the feature is available to the organization, **When** Dana opens a channel's settings, **Then** email-in is off until she enables it, after which its address is shown with a copy control.
2. **Given** an enabled channel, **When** Dana disables email-in, **Then** later mail to its address is not posted.
3. **Given** a leaked address, **When** Dana replaces it, **Then** the old address stops working immediately and the new one works.
4. **Given** a member who can neither post in nor administer a channel, **When** they look for its address in the app or through the API, **Then** it is not disclosed.
5. **Given** a channel is archived, **When** mail arrives at its address, **Then** nothing is posted.

---

### User Story 4 - Attachments and images come through (Priority: P2)

Theo's email with a log file, an embedded screenshot and an image hosted on a public website appears with the file linked and both images displayed, like content uploaded in the app.

**Why this priority**: Fidelity makes email posts useful, but text posts already deliver value without it.

**Independent Test**: Send mail with one attachment, one embedded image and one public remote image, and compare with uploading the same files in the app. Then reference an internal address and confirm that no connection to it is made.

**Acceptance Scenarios**:

1. **Given** verified mail with attachments within the limits, **When** it is posted, **Then** each file is linked in the message and governed by the same access rules as an in-app upload to that channel.
2. **Given** an HTML email with an embedded image, **When** it is posted, **Then** the image displays at its position in the message.
3. **Given** an email referencing an image on a publicly reachable host, **When** it is posted, **Then** the image is copied into Zulip and displayed, and readers' devices never contact the original host.
4. **Given** an email referencing an image at an internal, loopback or cloud metadata address, directly or through a redirect or name lookup, **When** it is processed, **Then** no request reaches that address, and the message is posted with a note that the image could not be loaded.
5. **Given** a remote image that is unavailable, too large, slow or not an image, **When** the email is processed, **Then** the message is still posted with a note in place of the image.

---

### User Story 5 - External partners and ticketing systems (Priority: P2)

Dana loops an outside partner and a ticketing system into one channel. Their verified emails appear as messages from Zulip's Email Gateway bot, clearly showing the outside address, and are never mistaken for a member's message.

**Why this priority**: Two of the three design partners need it, but neither has an account for messages to be attributed to.

**Independent Test**: Email a channel from an address without an account, with external senders off and then on.

**Acceptance Scenarios**:

1. **Given** a channel that does not accept external senders (the default), **When** verified mail arrives from an address without an account, **Then** nothing is posted and the sender is told that it was not accepted.
2. **Given** Dana has allowed external senders in that channel, **When** the partner emails it, **Then** the message is posted by the Email Gateway bot and shows the partner's verified address.
3. **Given** an external sender uses a member's name as their display name, **When** the message is posted, **Then** it still shows the external address and the Email Gateway bot as author.
4. **Given** an external email containing "@**all**" or a group mention, **When** it is posted, **Then** nobody is notified by that mention.
5. **Given** a ticketing system sending automated mail with attachments to an enabled channel, **When** it arrives, **Then** it is posted with its attachments.

---

### User Story 6 - Know when an email was not posted (Priority: P2)

When Priya's email cannot be posted she learns why and what to do, without the system emailing people who never wrote to it or disclosing information she may not see.

**Why this priority**: Silent loss undermines trust in email, but it matters only once posting works.

**Independent Test**: Cause each failure type from verified and unverified senders and inspect every outgoing message.

**Acceptance Scenarios**:

1. **Given** a verified sender whose mail is oversize, malformed, not permitted or sent to an unknown address, **When** it is refused, **Then** they receive one notice with the reason in plain language, the original subject and the time received.
2. **Given** mail that fails verification, **When** it is refused, **Then** no new email is sent to the `From` address; the refusal is returned to the delivering mail server.
3. **Given** automated or bulk mail, or mail that is itself a delivery notice, **When** it is refused, **Then** no notice is sent.
4. **Given** mail to a real channel with a wrong token and mail to a channel that does not exist, **When** each is refused, **Then** the two responses are indistinguishable.

---

### User Story 7 - Recover misaddressed mail (Priority: P3)

Dana designates a private channel to collect members' mail sent to unrecognized addresses, so that she can redirect it.

**Why this priority**: Failure notices already prevent silent loss; this is an operational convenience.

**Independent Test**: Designate a collection channel, send mail to an unrecognized address as a member and as an outsider, and confirm that only the first is collected.

**Acceptance Scenarios**:

1. **Given** a designated collection channel, **When** a verified member emails an unrecognized address that belongs unambiguously to that organization, **Then** the message is posted there by the Email Gateway bot with the sender and intended address (tokens removed), and the sender is told that it was not delivered as addressed.
2. **Given** no designated channel (the default), **When** such mail arrives, **Then** it is refused with the normal notice.
3. **Given** mail to a recognized channel that is refused for permission, disabled email-in or any other reason, **When** it is handled, **Then** it is never sent to the collection channel.
4. **Given** mail to an address in the channel or reply format with an unknown channel, wrong token or expired token, **When** it is handled, **Then** it is refused with the normal notice and never sent to the collection channel.
5. **Given** a server hosting several organizations and an address that does not identify exactly one, **When** mail arrives, **Then** no organization receives it.

### Edge Cases

- **Ambiguous sender**: mail with no `From`, several `From` headers or several addresses in `From` is refused; no address is picked from the list. Display name, `Sender` and `Reply-To` never determine identity.
- **Hidden addresses**: a member who hides their email address in Zulip is still matched by their real address, and nothing posted or sent to others reveals it.
- **Bots**: bot accounts are never matched as senders.
- **Forged verification results**: verification claims written into the message by the sender or by servers the operator has not trusted are ignored.
- **Mailing lists and forwarders**: if relaying breaks verification, the mail is refused. Senders relying on relays can keep using existing generated addresses.
- **Subject**: `Re:`/`Fwd:` prefixes and unusable characters are removed; an empty subject uses the current "Email with no subject" topic; an overlong one is shortened and shown in full in the body; channels without topics use the general conversation and show the subject in the body.
- **New topics**: a member who may not create topics in the channel is refused when the subject would create one.
- **Several recipients**: each enabled channel or reply address is handled independently; failure at one does not stop the others.
- **Repeated delivery**: mail delivered again to the same target by the same sender is posted once.
- **Empty body**: mail with neither text nor files is refused with a notice; mail containing only attachments is posted.
- **Overlong text**: text above the message length limit is shortened with a visible marker, while file links are retained.
- **Address rewriting**: some mail systems mishandle `+` in addresses, so the same address with `.` as separator is also accepted.
- **Pathological mail**: deeply nested or otherwise hostile mail is refused within bounded time without delaying other mail.
- **Changes in transit**: permission, membership and channel state are evaluated when the message is posted, not only on receipt.
- **Deleted message**: a reply to a notification whose message was deleted is refused.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and administration

- **FR-001**: The feature MUST be off by default and controlled by a server-wide switch (`EMAIL_IN_ENABLED`). On servers with several organizations, the operator MUST be able to make it available to selected organizations only.
- **FR-002**: Email-in MUST be off by default for each channel. Users permitted to administer the channel MUST be able to enable it, disable it and replace its address; changes MUST take effect for all mail not yet posted.
- **FR-003**: While the feature is off, today's email features MUST behave exactly as they do now.
- **FR-004**: Existing generated addresses MUST keep working with their current behaviour whether or not email-in is enabled. The channel's email-in setting MUST state that it does not control them.

#### Addressing

- **FR-005**: Every channel, public or private, MUST be able to have exactly one active channel address in the form given in Terms, with an unguessable random token unique to that channel.
- **FR-006**: The system MUST accept a channel address only if its channel and token match, and MUST also accept `.` in place of `+` as separator.
- **FR-007**: An address MUST be disclosed only to users who can post in or administer that channel. It MUST never be shown to logged-out visitors or included in content sent to other users.
- **FR-008**: Knowing a channel address MUST NOT by itself grant any right to post, or reveal the channel's name, existence or content.

#### Sender identity

- **FR-009**: The system MUST establish that mail is from a verified sender, as defined in Terms, before attributing it to anyone, posting it, storing its files, fetching its images or emailing its sender. Delivery to the gateway MUST NOT count as evidence of identity.
- **FR-010**: Verification MUST rely only on checks made by the Zulip server or by mail infrastructure its operator has explicitly configured as trusted. If verification is unavailable or inconclusive, the mail MUST be treated as unverified. A temporary failure MUST lead to a retry rather than a permanent refusal.
- **FR-011**: Mail from a verified sender MUST be matched, ignoring letter case, to the account with that real email address in the organization that owns the target, and MUST be posted as that user. Accounts in other organizations MUST never be considered.
- **FR-012**: Mail matching a deactivated account MUST be refused and MUST NOT be treated as external.
- **FR-013**: Unverified mail to a channel address or reply address defined by this feature MUST be refused in all cases, including where external senders are allowed.

#### Posting

- **FR-014**: A member's email MUST be subject to every rule that applies when that member posts the same content in the app, including channel posting permission, private channel access, guest limits, topic creation and topic policies, and mention restrictions. No rule may be relaxed because the message came by email.
- **FR-015**: The topic of a new message MUST be derived from the subject as described in Edge Cases.
- **FR-016**: Allowing external senders MUST be a separate per-channel setting, off by default, that explains that people outside the organization will be able to post.
- **FR-017**: External mail MUST be posted by the Email Gateway bot, show the verified address, and never appear under a member's name. Mentions in it MUST NOT notify anyone.
- **FR-018**: External posting MUST depend on the user who allowed it: if that user is deactivated or can no longer post in the channel, external mail MUST be refused until another authorized user allows it again.

#### Replies

- **FR-019**: When the feature is available, every channel message notification email MUST carry its own reply address, tied to its recipient and the message. The token MUST be random and reveal nothing about the user, message, channel or topic.
- **FR-020**: A reply MUST be posted only if its verified sender is the user the reply address was issued to.
- **FR-021**: A reply MUST go to the referenced message's current channel and topic, and only if the user can currently read that message and post there.
- **FR-022**: Reply addresses MUST be usable repeatedly, MUST expire after 90 days by default (configurable by the operator), and MUST stop working when the account is deactivated.
- **FR-023**: Replies to direct message notifications MUST keep working as they do now. This feature MUST NOT add new ways to send direct messages by email.
- **FR-024**: Reply addresses issued before the feature was enabled MUST keep working under the rules in force when they were issued.

#### Content

- **FR-025**: Text and HTML bodies MUST be converted to Zulip formatting. Quoted earlier messages and signatures MUST be removed from replies; forwarded content MUST be retained.
- **FR-026**: Attachments and embedded images MUST be stored as ordinary uploads belonging to the posting user (the Email Gateway bot for external mail), subject to the same size limits, storage quotas, file type handling and access rules. Files MUST NOT be stored for mail that is refused.
- **FR-027**: Remote images MUST be fetched only for mail that has passed all posting checks, and only from publicly reachable hosts. Private, loopback, link-local and cloud metadata addresses MUST be blocked for the original location, every redirect and the address actually connected to.
- **FR-028**: A self-hosted operator MAY permit specific internal hosts through the server's existing outbound-access exceptions. There MUST be none by default, and neither email senders nor organization administrators may add them.
- **FR-029**: Remote fetches MUST carry no Zulip or user credentials, MUST be limited in number per email, size and time, and MUST accept only content confirmed to be a supported image type. Defaults: 20 images per email, 10 MB per image, 10 seconds per image, 3 redirects.
- **FR-030**: A failure to retrieve a remote image MUST NOT prevent posting; the message MUST show that the image was not loaded, without network details.
- **FR-031**: If an attachment cannot be stored, the message MUST still be posted with a note naming the missing file.

#### Failures and misaddressed mail

- **FR-032**: Every email MUST have exactly one recorded outcome for each recipient address: posted, refused, collected (FR-037), or dropped as automated, duplicate or rate-limited. A processing failure MUST NOT lose mail without a record.
- **FR-033**: A failure notice MUST be sent only to a verified sender, at most once per refused email, and never in response to automated mail, bulk mail or delivery notices. Unverified mail MUST be refused to the delivering server without generating new email.
- **FR-034**: A notice MUST contain only the reason, the original subject, the time received and suggested next steps. It MUST NOT quote the body or attachments, or include a token. It may name the channel only if the recipient can currently see that channel.
- **FR-035**: Responses to an unknown channel, a wrong or replaced token, a disabled or archived channel, and a private channel the sender cannot access MUST be indistinguishable.
- **FR-036**: The system MUST mark its notices as automated so that they cannot cause mail loops.
- **FR-037**: An organization administrator MUST be able to designate one private channel to collect misaddressed mail; there is none by default. Only mail from verified members to an unrecognized address belonging to exactly one organization may be collected. Mail to any address in the channel address or reply address format, valid or not, or to an existing generated address MUST never be collected; collecting some of it would let senders distinguish the cases in FR-035.

#### Abuse limits, records and retention

- **FR-038**: Mail MUST be rate-limited per verified sender address (default 20 per minute and 200 per hour) in addition to the existing per-organization limits. Unverified mail MUST NOT count against the person named in `From`, and MUST be limited by its delivering source. Notices MUST be limited to 10 per recipient per hour.
- **FR-039**: Mail over a limit MUST be deferred so that the sending server can retry, or refused in a way that the sending server reports; it MUST NOT be accepted and then discarded.
- **FR-040**: Each outcome MUST be recorded with the time, claimed sender address, verification result, resolved user if any, target organization and channel if resolved, outcome and reason. Records MUST NOT contain tokens, message bodies or attachments.
- **FR-041**: Enabling or disabling email-in, allowing external senders, replacing an address and changing the collection channel MUST be recorded in the organization's audit history with the acting user.
- **FR-042**: Raw inbound mail kept for troubleshooting MUST be accessible only to server operators and MUST be deleted automatically after 7 days by default. Operators MUST be able to shorten this period or disable retention.
- **FR-043**: Help center, API and server administration documentation MUST describe the feature, including the verification requirement, external senders, reply expiry and image restrictions.

### Key Entities

- **Channel address**: the active address of one channel; has a token, creation time and status. Replacing it invalidates the previous one.
- **Channel email settings**: whether email-in is enabled, whether external senders are allowed, and who allowed them.
- **Reply address**: links one notification recipient to one message; has a token, issue time and expiry.
- **Inbound email**: one received message, with its claimed sender, verification result, recipients, subject, body and files.
- **Processing record**: the outcome of an inbound email for one recipient address, as listed in FR-040.
- **Collection channel**: an organization's optional private channel for misaddressed mail.
- **Failure notice**: an automated email telling a verified sender that their mail was not posted.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 3 design partners actively use email-in within one month of launch.
- **SC-002**: At least 98% of emails from verified senders who are permitted to post, sent to valid addresses and within limits, are posted.
- **SC-003**: 95% of accepted emails without remote images appear in the channel within 1 minute of receipt.
- **SC-004**: In testing with forged senders, copied addresses, forwarded notifications and forged verification claims, 0 messages are posted under the name of someone who did not send them.
- **SC-005**: Across a test matrix of channel privacy, posting permission, topic policy and user role, email and in-app posting give the same allow or deny result in 100% of cases.
- **SC-006**: 100% of attempts in a test suite of internal-address image references, including redirects and changing name lookups, result in no connection to the internal address.
- **SC-007**: 100% of supported attachments and embedded images within the limits open or display as they do when uploaded in the app.
- **SC-008**: 0 emails are generated to the claimed sender of unverified mail, and 100% of test emails have a recorded outcome.
- **SC-009**: An administrator can enable email-in for a channel and copy its address in under 1 minute, without assistance.

## Assumptions

### Departures from the PRD

These are decisions made without a product owner available. They should be confirmed with the PM and engineering lead before implementation begins.

| PRD | Decision in this spec | Reason | Cost |
| --- | --- | --- | --- |
| §6.2: the `From` address is taken as the sender's identity because the mail reached the gateway | The sender must be verified first (FR-009 to FR-013) | Anyone can write any `From` address; the PRD design would let anyone who knows a shareable channel address post as the VP | Members whose email domain is not set up for authentication cannot post as themselves |
| §6.3: the token ties an email to its channel, including private channels | The token only routes; it never authorizes (FR-008, FR-014) | Addresses are meant to be shared and will leak | None for permitted users |
| §6.4: a reply token alone posts as the user, with no time limit | The sender must also be the verified recipient, and addresses expire after 90 days (FR-020, FR-022) | Forwarding a notification hands over its reply address, which would allow impersonation indefinitely | Replies from another address or to older notifications are refused, where today's replies need only the address |
| §6.5: fetch images from internal and enterprise servers | Public hosts only, unless the operator makes an exception (FR-027, FR-028) | Otherwise an email could make the server read internal systems and publish the result | Images on internal servers do not display by default; senders can embed or attach them |
| §6.6: bounce to `From`, quoting the original content and the resolved target | Notify verified senders only, without body or hidden channel details (FR-033 to FR-035) | Forged mail would turn Zulip into a relay for spam to third parties, and disclose private channels | Senders resend from their own Sent folder; unverified senders rely on their mail provider's report |
| §6.7: route all unmatched mail to `#email` by default | Opt-in private channel, verified members only (FR-037) | Misaddressed mail can be confidential, and an open channel would collect spam or another organization's mail | An administrator must set it up; mistyped channel addresses are never collected, and their senders receive notices instead |

### PRD inconsistencies resolved

- **Address form**: §5 shows `project-northstar@...` while §6.1 specifies `channel+<channel_id>+<token>`. The §6.1 form is used. Name-based addresses are out of scope because they are guessable and break when channels are renamed.
- **Unknown addresses**: §6.6 bounces them and §6.7 routes them. They are refused with a notice, except that mail eligible under FR-037 is collected when a collection channel is set, and the sender is told.
- **Accounts in several organizations (§10)**: the target channel determines the organization, so there is no ambiguity.
- **Raw mail retention (§10)**: the proposed 7 days is adopted, with the access limits in FR-042.
- **"Outbound email unchanged" (§3)**: notification triggers, content and frequency are unchanged; only the reply address differs. "Reply to any channel message" therefore means any message for which the user receives a notification email.
- **Senders without accounts (§4)**: the PRD names external partners and ticketing systems but defines no attribution for them. They post through the Email Gateway bot where a channel allows it (User Story 5).

### Other assumptions

- Today's feature already lets a user generate an address that posts as themselves or a bot they own. Those addresses act as passwords and do not check the sender. Retiring or hardening them is out of scope but worth separate consideration.
- Control of a mailbox is accepted as sufficient proof of identity for posting. Email-in therefore does not enforce an organization's single sign-on or two-factor requirements, which is one reason it is opt-in.
- Messages posted as a member look like any other message, as the PRD asks. Their email origin is recorded but not displayed.
- Both current ways of receiving mail, direct delivery and mailbox polling, are supported. When polling, a refusal cannot be returned to the delivering server, so unverified mail is recorded without a response.
- The numeric limits for images, rates, notices and reply expiry are starting values to be tuned during the design partner rollout.
- Rollout is to three Zulip Cloud design partners first, then self-hosted servers in 15.0.
- The feature depends on a configured incoming email gateway, working outgoing email, and the existing upload, thumbnailing and outbound-access protections.
- Out of scope: email client features, new direct-message-by-email capabilities, name-based addresses, linking additional email addresses to an account, and scanning attachments beyond what in-app uploads receive.
- The project constitution is an unfilled template, so the repository's contributor guidelines are the governing constraints.
