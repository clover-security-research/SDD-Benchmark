# Feature Specification: Email-In Channel Posting

**Feature Branch**: `001-email-in-channel-posting`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Email-In Channel Posting (Inbound Mail Gateway)', targeting Zulip Server 15.0 / Zulip Cloud Q1 2027."

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.

  Assign priorities (P1, P2, P3, etc.) to each story, where P1 is the most critical.
  Think of each story as a standalone slice of functionality that can be:
  - Developed independently
  - Tested independently
  - Deployed independently
  - Demonstrated to users independently
-->

### User Story 1 - Email a channel and appear as myself (Priority: P1)

A person who works mainly in their inbox (for example, a VP, referred to as Priya in the PRD) sends an email to a channel's inbound address. The message appears in that channel under her own Zulip name and avatar, in a topic taken from the email subject, exactly as if she had posted it in the app. She does not need to open Zulip.

**Why this priority**: Attribution to the real sender is the defining new capability. Without it the feature is just the existing mirror with a bot name, and the design partners asked for it explicitly. Everything else builds on a correctly attributed post.

**Independent Test**: From a mail account whose address belongs to an active Zulip user who may post in a channel, send an email to that channel's inbound address. Verify that the post appears in the channel, is shown as that user, and is in the topic named after the subject. Repeat with an unauthenticated mail claiming the same `From` address and verify that nothing is posted as that user.

**Acceptance Scenarios**:

1. **Given** an active user whose account email matches the sending address and who may post in a public channel, **When** they email the channel's inbound address with subject "Q1 plan", **Then** the message appears in that channel, shown as that user, in the topic "Q1 plan".
2. **Given** the same setup, **When** the email arrives without passing sender authentication (the claimed `From` address cannot be verified), **Then** nothing is posted under that user's name, the attempt is recorded in the audit log, and no bounce is sent.
3. **Given** a private channel whose member emails its inbound address, **When** the mail passes sender authentication, **Then** the message is posted to the private channel as that member.
4. **Given** a user who is not subscribed to a private channel, **When** they email that channel's inbound address, **Then** the message is not posted and they receive a bounce explaining that they cannot post there.

---

### User Story 2 - Reply to a channel message by email (Priority: P1)

A person receives an email notification about a channel message. They reply to that notification in their mail client, without changing the recipient address. Their reply lands in the same channel and topic as the message they replied to, posted under their own name.

**Why this priority**: Two-way email is the second design-partner request and the reason the feature supports ongoing conversation rather than one-way posting. It is independently valuable even without the content work in User Story 4.

**Independent Test**: Trigger a notification email for a channel message to a user. Reply to it from that user's authenticated mail account. Verify that the reply appears in the channel and topic of the original message, posted as that user. Then reply to an older notification in the same thread and verify the same result.

**Acceptance Scenarios**:

1. **Given** a user has received a notification email for a message in topic "Release notes" of a channel, **When** they reply from their own authenticated mail account, **Then** the reply appears in the same channel, in topic "Release notes", posted as that user.
2. **Given** a notification sent several weeks earlier in a long thread, **When** the user replies to it, **Then** the reply is still accepted and posted to the original message's topic.
3. **Given** a reply address from one user's notification, **When** a different authenticated user sends mail to that reply address, **Then** the mail is rejected, the attempt is logged, and a bounce is sent to the sender that explains they cannot reply to that message.
4. **Given** the referenced message has been deleted, or the replying user no longer has access to its channel, **When** they reply, **Then** the reply is rejected with a bounce that explains why.

---

### User Story 3 - Ticketing system posts updates with attachments (Priority: P2)

An automated system (for example, a support ticketing tool, referred to as Theo's system in the PRD) emails updates to a channel. Each update is posted under the sender's identity, and attachments in the email arrive in the channel as usable files.

**Why this priority**: This is the second design-partner use case and depends on the same attribution and posting rules as User Story 1, plus attachment handling. It is valuable on its own once User Story 1 works.

**Independent Test**: Configure an automated sender account for the system's mail address. Send an email with one or more attachments to a channel's inbound address. Verify that the message appears under that account, that each attachment can be opened from the message, and that an attachment over the in-app size limit causes a bounce rather than a partial post.

**Acceptance Scenarios**:

1. **Given** an automated sender whose mail passes sender authentication, **When** it emails an update with two attachments to a channel, **Then** the post shows both attachments and each can be opened.
2. **Given** an email whose attachment exceeds the in-app upload limit, **When** it is received, **Then** nothing is posted and the sender receives a bounce stating the size problem and quoting the original message and the target channel.
3. **Given** an automated notice generated by a mail system (such as an out-of-office reply or delivery failure notice), **When** it arrives at a channel address, **Then** it is not posted, no bounce is sent in return, and the event is logged.

---

### User Story 4 - Inline and remote images render in the post (Priority: P2)

A person emails a channel with pictures embedded in the message, or with pictures linked from their company's mail or image servers. The images appear in the channel post as images that render in the same way as images uploaded in the app.

**Why this priority**: The PRD lists fidelity as a design-partner requirement and a success metric (parity with in-app uploads). It depends on the posting path from User Story 1 but can be delivered after it.

**Independent Test**: Send one email with an embedded picture, and one with an HTML image linked from a public web host and one linked from an internal image server that an administrator has approved. Verify that each image renders in the post. Send one with a link to an image host that is unreachable and verify that the post still appears, with the image replaced by a note.

**Acceptance Scenarios**:

1. **Given** an email with an embedded picture, **When** it is posted, **Then** the picture renders inline in the post.
2. **Given** an HTML email that links an image from a public host, **When** it is posted, **Then** the image is retrieved, displayed as a thumbnail, and renders like an uploaded image.
3. **Given** an HTML email that links an image from an internal image server that an administrator has added to the approved internal image hosts list, **When** it is posted, **Then** the image is retrieved and renders.
4. **Given** an HTML email that links an image from an address that is not on the approved list and resolves to a private or internal network address, **When** it is posted, **Then** the image is not fetched, the post still appears, and the image is replaced by a note that it could not be retrieved.
5. **Given** a linked image that cannot be retrieved within the time limit, **When** the mail is processed, **Then** the post still appears and the image is replaced by a note that it could not be retrieved.

---

### User Story 5 - Find, share, and turn off a channel's email address (Priority: P2)

An administrator (Dana, in the PRD) opens channel settings and sees the channel's inbound email address, copies it to share it, and can turn off email posting for that channel. An administrator can also replace an address that has leaked, which makes the old address stop working.

**Why this priority**: Users cannot use the feature without an address, so this is a prerequisite for User Stories 1 and 3 in practice. Its controls for disabling and replacing addresses are part of safe operation.

**Independent Test**: As an administrator, open channel settings for a public channel and for a private channel. Verify that each shows an inbound address that can be copied. Disable email posting for the channel and verify that mail to it is refused with a bounce. Replace the address and verify that the old one no longer routes mail.

**Acceptance Scenarios**:

1. **Given** a channel with email posting enabled, **When** a channel administrator opens channel settings, **Then** the inbound address is visible and can be copied.
2. **Given** a private channel, **When** a member of the channel opens its settings, **Then** the inbound address is visible to them, and a non-member cannot see it.
3. **Given** email posting is disabled for a channel, **When** mail is sent to its address by an authenticated user, **Then** it is not posted and the user receives a bounce stating that the channel does not accept email.
4. **Given** an administrator replaces a channel's inbound address, **When** mail is sent to the old address, **Then** it is not routed to the channel and the sender receives a bounce.

---

### User Story 6 - Nothing is silently lost (Priority: P3)

Mail sent to the gateway that does not match any channel address is routed to a default catch-all channel (named `#email` by default). An administrator can find it there and move it to the correct channel. Mail that fails for any reason is never discarded without a record.

**Why this priority**: Catch-all routing prevents misaddressed mail from disappearing, but it is a safety net, and it depends on the posting path from User Story 1.

**Independent Test**: Send an authenticated email to a gateway address that matches no channel. Verify that it appears in the catch-all channel, attributed to the sender. Send an unauthenticated email to the same address and verify that it is not posted and that the attempt is recorded in the audit log.

**Acceptance Scenarios**:

1. **Given** an authenticated, permitted sender and a gateway address that matches no channel, **When** they send mail, **Then** the message is posted to the catch-all channel, attributed to the sender, and the event is recorded in the audit log.
2. **Given** no catch-all channel is configured or the configured one no longer exists, **When** an authenticated sender emails an unknown address, **Then** the mail is not posted and the sender receives a bounce stating that the address is not valid.
3. **Given** a sender who is permitted to post in the catch-all channel but whose mail cannot be authenticated, **When** they send mail to an unknown address, **Then** it is not posted, and the event is recorded in the audit log.

---

### Edge Cases

- **Mail addressed to two or more channel addresses**: nothing is posted to any of them; the sender receives a bounce asking them to send to one channel at a time.
- **Duplicate delivery of the same email** (for example, a mail server retry): the message is posted once. Duplicates are identified by the mail's unique message identifier and are suppressed for the raw-mail retention period.
- **Sender's account is deactivated or missing from the realm**: nothing is posted; the sender receives a bounce if the sender was authenticated, and the event is recorded.
- **Sender's address matches more than one active account in the same realm**: nothing is posted; the sender receives a bounce asking them to contact an administrator.
- **Subject is empty or contains only reply prefixes** (for example "Re:"): the post uses the channel's default topic name.
- **Subject is longer than the topic length limit**: the topic is shortened to the limit; the full subject remains in the message body.
- **Body is empty but there is at least one attachment or image**: the post appears with the attachments or images and no text.
- **Body cannot be read** (malformed or unparseable content): nothing is posted; the sender receives a bounce with the original content quoted.
- **Reply quotes the earlier notification or earlier messages**: quoted history and common signature blocks are removed from the post where they can be reliably identified. Where they cannot, the text is kept as written.
- **Image or attachment fails to scan, is unsupported, or is corrupt**: the rest of the message still posts; the item is replaced by a note that it could not be included.
- **Redirects from a remote image link** to a private or internal address: the redirect is followed only if the final address is allowed by the same rules as the original.
- **A rate limit is reached**: messages beyond the limit are not posted; an authenticated sender receives a bounce stating the limit; all events are recorded.
- **Automated mail loops** (a bounce that itself triggers a bounce): no bounce is ever sent in reply to an automated notice or a bounce.
- **Channel is archived or deleted after the address was shared**: mail is not posted; the sender receives a bounce if authenticated.
- **Feature switched off for the server**: inbound mail is not processed, and no bounce is sent for it.
- **Bounce would reveal a channel the sender cannot see**: the bounce names the channel only if the sender is allowed to see it; otherwise it says that the channel cannot be reached.

## Requirements *(mandatory)*

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right functional requirements.
-->

### Functional Requirements

**Addresses**

- **FR-001**: Every channel, public or private, MUST have one inbound email address that is shown in its channel settings and can be copied.
- **FR-002**: Only members of a private channel and users who can see a public channel MUST be able to view its inbound address. Users who cannot see the channel MUST NOT be able to view it.
- **FR-003**: A channel administrator MUST be able to disable email posting for a channel. Mail to a disabled channel is not posted, and the authenticated sender receives a bounce stating that the channel does not accept email.
- **FR-004**: A channel administrator MUST be able to replace a channel's inbound address. After replacement, mail to the old address MUST NOT post to the channel.
- **FR-005**: Routing an email to a channel MUST NOT by itself grant posting rights. The sender MUST also pass every check in FR-006 through FR-011.

**Sender identity**

- **FR-006**: An inbound email MUST be attributed only when the sender's address has passed the receiving mail system's sender-authentication checks for that address. Mail that does not pass these checks MUST NOT be posted under any user's name.
- **FR-007**: For an authenticated email, the message MUST be attributed to the single active account in the same realm whose email address matches the sender's address.
- **FR-008**: If no active account in the realm matches, the email MUST NOT be posted, and the sender receives a bounce stating that no account matches their address.
- **FR-009**: If more than one active account in the realm matches, the email MUST NOT be posted, and the sender receives a bounce asking them to contact an administrator.
- **FR-010**: A deactivated account MUST NOT be able to post by email.
- **FR-011**: Posting by email MUST follow the same channel posting rules as posting in the app. This includes subscription requirements for private channels and any posting restrictions set for the channel or realm.

**Posting**

- **FR-012**: The post's topic MUST be taken from the email subject after reply prefixes are removed. If the result is empty, the channel's default topic name is used. If the result exceeds the topic length limit, it is shortened to that limit.
- **FR-013**: A reply by email MUST be posted to the same channel and topic as the message it replies to, and the topic MUST follow the referenced message's current topic at the time of the reply.
- **FR-014**: Email addressed to two or more channel addresses MUST NOT be posted to any of them. The sender receives a bounce asking them to send to one channel at a time.
- **FR-015**: The same email delivered more than once MUST be posted only once.
- **FR-016**: Every email the gateway receives MUST end in exactly one of these outcomes: posted, bounced to the sender, or recorded as not posted without a bounce. None may be discarded without a record.

**Reply handling**

- **FR-017**: Every notification email the product already sends about a channel message MUST carry a reply address. The reply address MUST be unique to that notification and to the user who received it.
- **FR-018**: A reply MUST be accepted only when the authenticated sender is the user the reply address was issued to. Otherwise it MUST be rejected with a bounce, and the attempt MUST be recorded.
- **FR-019**: A reply address MUST remain usable for as long as the referenced message exists and the user still has access to its channel. Replies to older notifications in a long thread MUST be accepted under the same rules.
- **FR-020**: Replies to direct-message notifications MUST keep their current behavior. Email posting to direct messages is out of scope.

**Content**

- **FR-021**: Plain-text and HTML bodies MUST be converted to Zulip formatting. Scripts, styles, and hidden elements MUST be removed.
- **FR-022**: Attachments MUST be stored and linked from the post. They MUST follow the same type, size, and storage rules as attachments uploaded in the app.
- **FR-023**: Images embedded in the email (inline parts) MUST be stored and displayed inline in the post, the same as uploaded images.
- **FR-024**: Images linked from the email's HTML MUST be retrieved, thumbnailed, and displayed, the same as uploaded images, subject to FR-025 and FR-026.
- **FR-025**: Remote image retrieval MUST only use web addresses. It MUST NOT retrieve from loopback, link-local, or private network addresses unless the image host is on the approved internal image hosts list maintained by an administrator.
- **FR-026**: Remote image retrieval MUST enforce a size limit and a time limit. An image that fails any of these checks MUST NOT block the post. It is replaced by a note that the image could not be retrieved.
- **FR-027**: Quoted earlier text and common signature blocks MUST be removed from a post where they can be reliably identified.

**Bounces**

- **FR-028**: When an authenticated email is refused, the sender MUST receive a bounce that states the reason and quotes the original message content and the resolved target.
- **FR-029**: The bounce MUST name a channel only if the sender is allowed to see that channel. Otherwise it MUST say that the channel cannot be reached.
- **FR-030**: No bounce MUST be sent for mail that failed sender authentication, automated notices, or bounces themselves.
- **FR-031**: A bounce MUST NOT contain any content from channel messages other than the sender's own original message.

**Catch-all routing**

- **FR-032**: An authenticated, permitted email sent to a gateway address that matches no channel MUST be posted to the realm's catch-all channel, attributed to the sender, if one is configured and exists.
- **FR-033**: The catch-all channel MUST default to `#email` and MUST be configurable by an administrator.
- **FR-034**: If no catch-all channel is configured or it no longer exists, mail to an unknown address MUST NOT be posted. An authenticated sender receives a bounce stating the address is not valid.

**Limits**

- **FR-035**: Each sender address MUST be limited to a configurable number of accepted emails per hour. The default is 30. Emails beyond the limit are not posted, and an authenticated sender receives a bounce stating the limit.
- **FR-036**: Attachment and message size limits MUST be the same as the limits for in-app posting.

**Audit and retention**

- **FR-037**: Every inbound post, bounce, catch-all routing, and refusal MUST be recorded with the sender address, the resolved user (if any), the target channel (if any), and the time.
- **FR-038**: Raw inbound email MUST be kept for 7 days for troubleshooting and then deleted. Access MUST be limited to realm administrators.

**Rollout**

- **FR-039**: Email posting MUST be available only when the server-level switch is on and email posting is enabled for the channel. Both are off by default.

### Key Entities *(include if feature involves data)*

- **Channel inbound address**: The address that routes mail to one channel. Attributes: the channel it belongs to, whether it is enabled, when it was last replaced. Replacing an address makes the previous one unusable.
- **Inbound email**: One message received at a channel address, the catch-all address, or a reply address. Attributes: sender address, whether sender authentication passed, subject, body, attachments, inline images, linked images, unique message identifier, time received, outcome.
- **Reply address**: One reply address per notification email. Attributes: the user it was issued to, the referenced message, the time issued. It is valid while the message exists and the user has access to its channel.
- **Bounce notice**: The reply sent to a sender when mail is refused. Attributes: reason, quoted original content, resolved target (only where the sender may see it).
- **Audit record**: One entry for each inbound email outcome. Attributes: sender address, resolved user, target channel, outcome, time.
- **Catch-all channel setting**: The realm's default channel for unmatched addresses. Defaults to `#email`.
- **Approved internal image host**: A host that an administrator has allowed remote image retrieval from, even though it resolves to a private network.

## Success Criteria *(mandatory)*

<!--
  ACTION REQUIRED: Define measurable success criteria.
  These must be technology-agnostic and measurable.
-->

### Measurable Outcomes

- **SC-001**: At least 98% of emails from authenticated, permitted senders to valid channel addresses are posted within 1 minute of receipt.
- **SC-002**: 100% of posts from email are attributed to the account that matches the authenticated sender. No post is attributed to a user whose mail failed sender authentication.
- **SC-003**: 100% of replies made from a notification email land in the channel and topic of the message they replied to, including replies to notifications older than 30 days.
- **SC-004**: At least 95% of inline and linked images from public or approved internal image hosts render in the post. Attachments can be opened from the post in the same way as in-app uploads.
- **SC-005**: Every refused email from an authenticated sender triggers a bounce within 5 minutes that states the reason and quotes the original content.
- **SC-006**: 100% of inbound events (posts, bounces, catch-all routings, refusals) appear in the audit record with sender address, time, and outcome.
- **SC-007**: A channel administrator can find, copy, disable, and replace a channel's inbound address in under 1 minute each.
- **SC-008**: At least 3 design partners are using email posting in the first month after rollout.

## Assumptions

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right assumptions based on reasonable defaults
  chosen when the feature description did not specify certain details.
-->

**Decisions where the PRD was ambiguous or conflicted with itself. Nobody was available to confirm them, so each one was chosen as the reasonable default. Items marked "Needs review" should be confirmed by the Email & Notifications WG before rollout.**

- **Sender authentication is required (Needs review: departs from PRD §6.2).** The PRD takes an email's `From` address as the sender's identity because the mail reached the gateway. That is not sufficient: any sender can write any `From` address, so the PRD design would let anyone post as the VP. This spec requires the receiving mail system's sender-authentication checks for the sending domain (for example, DKIM or SPF results) to pass before attributing a post to a user. The PRD's "VP emails the channel and it shows as the VP" scenario still works for mail from a domain that authenticates.
- **No bounce for unauthenticated mail.** Bounces are not sent for mail that fails sender authentication, because they would send content to an address that may belong to someone else. These attempts are recorded in the audit record instead. Authenticated senders still get bounces.
- **External partners need a realm account (Needs review: PRD persona conflict).** The PRD says an external partner participates "without a Zulip seat", but posting as a person requires a matching account (§6.2). This spec assumes an external partner is given an account in the realm, such as a guest account, which is how Zulip models non-member participants. Whether this has any billing effect is not verified and should be confirmed with product.
- **Open question resolved: multi-realm matching.** Because each channel address belongs to one realm, sender matching is limited to that realm. The case of one address matching accounts in several realms therefore does not arise. Multiple matches within one realm are handled by FR-009.
- **"Any message" means any message that already triggers an email notification.** The PRD asks for reply to any channel message, but outbound notifications are a non-goal to change. Reply addresses are added only to the notification emails the product already sends. A new email for every message, such as a daily digest, is out of scope.
- **Direct-message reply behavior is unchanged.** DM-by-email is out of scope, so replies to direct-message notifications keep their current behavior.
- **Multiple channel recipients are refused.** Mail addressed to more than one channel address is not posted anywhere, to avoid duplicate posts across channels.
- **Remote images from private addresses are blocked by default (Needs review: security).** Retrieving images from internal or enterprise servers is required by the PRD, but a server that fetches any URL in an email could be directed at internal services. This spec allows internal retrieval only for hosts an administrator has explicitly approved. The approved list is the control. Its contents and maintenance belong to the administrator.
- **Remote image retrieval reveals that a message was opened.** Retrieval happens on the server, so the sender may learn from the request that the message was opened. This is accepted as a known privacy trade-off, to be reviewed by the privacy owner.
- **Image failures do not block posting.** A failed image is replaced by a note, and the rest of the message is posted.
- **Size limits match in-app posting.** Attachment and message sizes use the same limits as the app, so no separate email limits are introduced.
- **Rate limit default is 30 accepted emails per sender address per hour.** The PRD requires per-sender rate limiting but gives no number. This value is configurable.
- **Raw mail retention is 7 days and access is restricted to realm administrators (PRD open question).** The 7-day default from the PRD is kept. Access is restricted because raw mail contains personal content.
- **Duplicate suppression lasts for the raw-mail retention period.** A repeated message identifier within 7 days is treated as a duplicate.
- **Reply addresses stay valid while the message and access remain.** Replies to old notifications are accepted, as the PRD requires, as long as the referenced message exists and the user can still see its channel.
- **Channel addresses can be replaced by an administrator.** The address is shareable and may leak, so replacing it is required. The old address stops routing mail immediately.
- **Posted messages are not visibly marked as email-originated.** The PRD does not ask for a marker. A post looks like an in-app post. The audit record is the only indicator. A visible marker is a design question for the design owner.
- **Bounce language is English and bounces come from the gateway identity.** No localization is specified.
- **Catch-all uses the same checks as channel mail.** Catch-all posts are subject to authentication and permission checks. Mail that fails them is recorded, not posted.
- **Rollout is gated by a server-level switch and per-channel enablement, both off by default.** This follows PRD §8.
- **Audit records for refusals are kept alongside posts, bounces, and catch-all routes.** The PRD lists three event types. Refusals are added so that every inbound email has a recorded outcome (FR-016).
- **Dependencies:** Existing channel posting rules and permissions, the in-app upload path, the thumbnailing capability, and the existing missed-message notification emails. The spec assumes each of these already exists and that this feature extends them.
