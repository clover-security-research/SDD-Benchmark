# Feature Specification: Email-In Channel Posting

**Feature Branch**: `001-email-in-channel-posting` (directory name only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Email-In Channel Posting (Inbound Mail Gateway) PRD: let people post to and reply in Zulip channels by email, posted as themselves, with attachments and images, per-channel addresses, bounces, and catch-all routing."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Post to a channel by email as yourself (Priority: P1)

A Zulip user (for example, an executive who prefers email) sends an email to a channel's inbound address. The message appears in that channel under the user's own name, in a topic taken from the email subject. The user never opens Zulip.

**Why this priority**: This is the defining capability of the feature and the reason design partners asked for it. Without correct attribution and permission checks, nothing else in the feature is useful or safe.

**Independent Test**: With email-in enabled for a channel, a realm member sends an email with a subject and body to that channel's address from their registered email address. The message appears in the channel, authored by that member, in a topic matching the subject. The same email sent by a user who cannot post to that channel produces no post and a bounce.

**Acceptance Scenarios**:

1. **Given** email-in is enabled for channel "project-northstar" and Priya is an active member with posting rights who is subscribed to it, **When** Priya emails the channel's inbound address with subject "Q1 plan" from her registered address and passing sender authentication, **Then** a message from Priya appears in "project-northstar" in topic "Q1 plan" with the body converted to Zulip Markdown.
2. **Given** an email whose subject is empty, **When** it is posted, **Then** the message is posted to the realm's default topic for messages without a topic name.
3. **Given** an email sent to a private channel's inbound address by a subscriber of that channel, **When** it is posted, **Then** the message appears in the private channel, attributed to the subscriber.
4. **Given** an email sent to a private channel's inbound address by a realm member who is not subscribed to that channel, **When** it is processed, **Then** nothing is posted and the sender receives a bounce stating that they cannot post to that channel, without the private channel's name being revealed.
5. **Given** an email whose From address claims to be Priya but fails sender authentication, **When** it is processed, **Then** nothing is posted as Priya or as anyone else, and no bounce is sent to the claimed address.

---

### User Story 2 - Reply to any channel message by email (Priority: P1)

A user replies to an email notification for any channel message, including an older notification in a long thread, and the reply lands in that message's topic in that channel, posted as the user.

**Why this priority**: Two-way email for all channel messages (not only missed-message notifications) is one of the three gaps design partners named. It is the second core path and shares the attribution and permission rules of User Story 1.

**Independent Test**: A user receives a notification email for a channel message in topic "Launch", replies from the same email account to it weeks later, and the reply appears in "Launch" in that channel, posted as the user.

**Acceptance Scenarios**:

1. **Given** Priya received a notification email for a message in channel "project-northstar", topic "Launch", **When** she replies from her registered address (passing sender authentication) using the reply address in that email, **Then** her reply appears in topic "Launch" of that channel, attributed to her.
2. **Given** the same notification email is replied to 60 days after it was sent, **When** the reply is processed and the user still has access to the channel, **Then** the reply is posted.
3. **Given** a notification email was forwarded to a colleague who replies to it from the colleague's own address, **When** the reply is processed, **Then** nothing is posted and the colleague receives a bounce explaining that the reply address belongs to a different account.
4. **Given** the user who received the notification has been deactivated or has lost access to the channel, **When** a reply arrives, **Then** nothing is posted and the sender receives a bounce.

---

### User Story 3 - Attachments and images come through (Priority: P2)

A ticketing system (or a person) emails updates into a channel with attachments and inline or remotely hosted images. The message posts with its attachments available for download, and images render in the message like uploaded images, including images served from the sender's own corporate or internal image servers.

**Why this priority**: Fidelity was a named design partner requirement, but a text-only post is still useful, so it is ranked below the core posting and reply paths.

**Independent Test**: An email with one PDF attachment, one inline image (`cid:` part), and one remote image on an allowed internal host is posted. All three are available in the message and the images render as thumbnails.

**Acceptance Scenarios**:

1. **Given** an email with a PDF attachment under the realm's upload size limit, **When** it is posted, **Then** the message contains a link to a stored copy of the attachment that behaves like an attachment uploaded in the app.
2. **Given** an email with an inline image attached as a `cid:` part, **When** it is posted, **Then** the image renders inline in the message as a thumbnail.
3. **Given** an email referencing a remote image on a public host, **When** it is posted, **Then** the image is fetched, stored as a copy on the server, and rendered as a thumbnail; the message does not hotlink the sender's server.
4. **Given** an email referencing a remote image on an internal host that the administrator has allowed, **When** it is posted, **Then** the image is fetched and rendered like the previous scenario.
5. **Given** an email referencing a remote image on an internal host that the administrator has not allowed, **When** it is processed, **Then** the image is not fetched, the message is still posted with a visible note that the image could not be retrieved, and the server makes no connection to that internal host.
6. **Given** an email with an attachment larger than the realm's upload size limit, **When** it is processed, **Then** nothing is posted and the sender receives a bounce explaining the size limit.

---

### User Story 4 - Admin sees, shares, and controls channel addresses (Priority: P2)

A realm administrator opens channel settings, sees each channel's inbound address, copies it to share with partners or systems, enables or disables email-in for that channel, and can replace a channel's address if it has leaked.

**Why this priority**: The shareable address is how external partners and ticketing systems reach a channel, and an admin must be able to turn that off. It is required for the feature to be usable, but it depends on the posting path above.

**Independent Test**: An admin enables email-in for a channel, copies its address, sends a test email from an authenticated account, confirms the post, disables email-in, sends another email, and confirms it bounces. The admin then replaces the address and confirms the old address no longer posts.

**Acceptance Scenarios**:

1. **Given** a channel with email-in disabled, **When** a realm administrator opens its settings, **Then** the inbound address is visible and marked as inactive.
2. **Given** a realm administrator enables email-in for a channel, **When** they copy the address, **Then** the address is of the form `channel+<channel_id>+<token>@<gateway_host>`.
3. **Given** a realm administrator disables email-in for a channel, **When** an email arrives at that channel's address, **Then** nothing is posted and the sender receives a bounce stating that email posting is disabled for the channel.
4. **Given** a realm administrator replaces a channel's address, **When** an email is sent to the previous address, **Then** nothing is posted and the sender receives a bounce stating the address is no longer valid.
5. **Given** a private channel, **When** a realm member who is not subscribed opens the channel's settings or the channel is listed, **Then** the inbound address is not shown to them.

---

### User Story 5 - Bounces explain failures and nothing is silently lost (Priority: P2)

When an email cannot be posted, the sender receives a bounce explaining why and quoting their original message and the resolved target, so they can fix it and resend. Mail sent to the gateway host that matches no channel address goes to a configured default channel, so administrators can find and reroute it.

**Why this priority**: Feedback on failures is what makes email-in reliable for external senders, and the catch-all prevents silent loss. Both depend on the posting path.

**Independent Test**: Send an email to a non-existent channel address from an authenticated account and confirm a bounce arrives quoting the subject and body. Enable the catch-all and send mail to an unknown address on the gateway host from an authenticated, permitted user and confirm it appears in the catch-all channel.

**Acceptance Scenarios**:

1. **Given** an email to an address that matches no channel, **When** it is processed from an authenticated sender, **Then** the sender receives a bounce stating the address is unknown and quoting the original subject and body.
2. **Given** a catch-all channel is configured, **When** an authenticated, permitted user sends mail to an unknown address on the gateway host, **Then** the message posts to the catch-all channel as that user, and the administrator can see that it was routed there.
3. **Given** no catch-all channel is configured, **When** mail arrives at an unknown address, **Then** the sender receives a bounce stating the address is unknown.
4. **Given** an email whose body exceeds the maximum message length, **When** it is processed, **Then** nothing is posted and the bounce states the maximum length.

---

### Edge Cases

- What happens when the From address matches no active account in the realm? The sender receives a bounce stating that no Zulip account uses that address; nothing is posted and nothing is posted as a gateway identity.
- What happens when the From address matches more than one active human account in the realm? Nothing is posted; the sender receives a bounce asking them to contact an administrator.
- What happens when the From address matches a bot account or a deactivated account? Treated as no matching account (bounce); bots are never attributed to inbound email.
- What happens when an email is addressed to two or more channel addresses? Nothing is posted; the sender receives a bounce asking them to send to one channel at a time.
- What happens when an email is itself an automatic reply, a delivery failure notice, or another email the gateway sent? It is not processed, so the gateway never answers its own bounces or notifications and cannot loop.
- What happens when the target channel has been archived or deactivated? Nothing is posted; the sender receives a bounce.
- What happens when a remote image cannot be fetched (timeout, error, non-image content, too large)? The message still posts; the image is replaced by a visible note with the original link text; no retry is made after the first failed attempt.
- What happens when the sender's mail is a reply that contains quoted history? Quoted text appears as Markdown quote blocks; stripping quoted history is out of scope for this feature.
- What happens when an attachment has a name that is empty, duplicated, or contains unusual characters? The attachment is stored with a safe generated name and remains downloadable.
- What happens when the same email is delivered twice? A second copy of an already-posted message is posted again; duplicate suppression is out of scope for this feature.
- What happens when a sender exceeds the per-sender rate limit? Excess messages are not posted, and the sender receives a bounce stating they are sending too quickly and when to retry.
- What happens when the sender is an external partner with a guest account in the realm but not subscribed to the channel? Same as any other non-subscriber: nothing is posted; a bounce is sent.
- What happens when a reply token is malformed, unknown, or was revoked? Nothing is posted; the sender receives a bounce stating the reply address is not valid.

## Requirements *(mandatory)*

### Functional Requirements

**Addressing and settings**

- **FR-001**: System MUST give every channel, including private channels, an inbound email address of the form `channel+<channel_id>+<token>@<gateway_host>`, where the token is unguessable and specific to that channel.
- **FR-002**: System MUST show each channel's inbound address in channel settings to users who can already access those settings, and to realm administrators.
- **FR-003**: System MUST NOT show a private channel's inbound address to users who are not subscribed to that channel.
- **FR-004**: Email-in MUST be off for each channel until a realm administrator enables it for that channel. Realm administrators MUST be able to enable and disable email-in per channel.
- **FR-005**: Realm administrators MUST be able to replace a channel's inbound address token. After replacement, the previous address MUST NOT post anything.
- **FR-006**: The server MUST support an administrator-set master switch (the PRD's `EMAIL_IN_ENABLED`); when it is off, no inbound email is posted and channel email-in toggles are not offered.

**Sender identity and authentication**

- **FR-007**: System MUST attribute an inbound post only to a sender whose From address has a passing sender-authentication result from the receiving mail server (DMARC pass, or DKIM aligned with the From domain). Mail that fails or lacks this result MUST NOT be posted under any identity.
- **FR-008**: For mail that fails sender authentication, System MUST NOT send a bounce to the From address, and MUST log the event (FR-038).
- **FR-009**: System MUST match the authenticated From address to an active, non-bot user account in the realm that the gateway address belongs to. Matching MUST NOT consider accounts in other realms.
- **FR-010**: If no account matches, or more than one active account matches, System MUST NOT post and MUST send a bounce that states the reason.
- **FR-011**: Inbound posts MUST be sent under the matched user's account, displayed with that user's name and avatar, and not under a gateway or bot identity.

**Posting and permissions**

- **FR-012**: System MUST apply the same authorization used for in-app posting to each inbound message: the sender must be allowed to send to the target channel under the realm's rules, including subscription requirements for private channels, realm posting policies, and guest restrictions. Email-in MUST NOT allow posting that in-app posting would refuse.
- **FR-013**: System MUST reject inbound posts to archived or deactivated channels, with a bounce.
- **FR-014**: System MUST derive the topic of a new inbound post from the email subject by removing reply and forward prefixes (for example "Re:" and "Fwd:") and truncating to the maximum topic length. If the result is empty, System MUST use the realm's default topic for messages without a topic name.
- **FR-015**: System MUST reject an email addressed to more than one channel address and MUST send a bounce asking the sender to use one channel per email.
- **FR-016**: System MUST post at most one message per inbound email.

**Reply handling**

- **FR-017**: System MUST include a reply address of the form `reply+<reply_token>@<gateway_host>` in the Reply-To of every email notification for a channel message, not only missed-message notifications.
- **FR-018**: Each reply token MUST be unguessable, MUST be generated per notification email, and MUST NOT reveal the user, message, or topic to anyone who reads it. The server MUST resolve tokens to the user, channel, and topic through server-side records.
- **FR-019**: A reply token MUST remain usable for replies after any length of time while the user remains active and able to access the channel, including replies to notifications older than 60 days.
- **FR-020**: A reply MUST be accepted only when the authenticated From address belongs to the same account the reply token was issued to. A reply from any other account MUST be bounced.
- **FR-021**: A reply MUST be posted into the topic of the referenced message, and MUST be rejected with a bounce if the user no longer has access to that channel or the channel is archived.
- **FR-022**: Replies MUST pass the same content, size, and rate checks as new inbound posts.

**Content fidelity**

- **FR-023**: System MUST convert plain-text and HTML bodies to Zulip Markdown. Quoted text from earlier messages MUST appear as quote blocks; stripping quoted history is out of scope.
- **FR-024**: Each attachment MUST be stored through the same mechanism and subject to the same size limit as attachments uploaded in the app, and MUST be linked in the message.
- **FR-025**: Inline `cid:` images MUST be stored and rendered inline as thumbnails, like uploaded images.
- **FR-026**: Remote `<img>` references MUST be fetched, stored as server-side copies, and rendered as thumbnails. The message MUST NOT link to the sender's server for display.
- **FR-027**: Remote image fetches MUST NOT reach loopback, link-local, or private-network addresses unless the destination host has been explicitly allowed by a server administrator. Administrators MUST be able to allow specific internal or enterprise image hosts.
- **FR-028**: Remote image fetches MUST NOT send any credentials or cookies, MUST follow only a bounded number of redirects, MUST enforce a time limit and a size limit, and MUST accept only image content.
- **FR-029**: A failed remote image fetch MUST NOT prevent the message from posting; the image MUST be replaced by a visible note that it could not be retrieved.
- **FR-030**: Remote image fetching and thumbnailing MUST run in the background, not while the inbound email is being accepted.

**Limits, rate, and loop prevention**

- **FR-031**: Message body length MUST respect the same maximum as in-app messages. Oversize messages and messages with attachments over the realm upload limit MUST NOT post in part; they are rejected with a bounce stating the limit.
- **FR-032**: System MUST rate-limit inbound email per sender address. The default limit is 20 accepted messages per sender address per hour, configurable by the server administrator. Excess messages MUST be bounced with a retry time.
- **FR-033**: System MUST NOT process mail marked as automatic (for example auto-replies or delivery notices) or mail sent by the gateway itself (notifications and bounces).

**Bounces, catch-all, and audit**

- **FR-034**: When an authenticated inbound email cannot be posted, System MUST send a bounce to its From address that states the reason and quotes the original subject and body. The bounce MUST name the target channel only when the sender can access that channel; otherwise it MUST refer to the address the sender used without revealing the channel.
- **FR-035**: Bounces MUST NOT include attachments from the original email.
- **FR-036**: Mail sent to the gateway host that matches no channel address MUST be posted to a catch-all channel when the server administrator has configured one. Catch-all posts MUST follow FR-007 through FR-012 and FR-031 through FR-033; the catch-all MUST NOT bypass authentication or permissions.
- **FR-037**: When no catch-all channel is configured, unknown addresses MUST be bounced.
- **FR-038**: System MUST log each inbound post, bounce, and catch-all route with the sender address, resolved user (if any), target channel (if any), outcome, and timestamp.
- **FR-039**: System MUST retain raw inbound email for troubleshooting for 7 days and then delete it. Raw email MUST be visible only to server administrators.

**Rollout**

- **FR-040**: The feature MUST ship behind the server-level switch (FR-006) and per-channel enablement (FR-004). It MUST be available first on Zulip Cloud with design-partner realms, then on self-hosted servers in version 15.0.

### Key Entities

- **Channel Inbound Address**: The address of a channel for email posting. Attributes: channel, token, enabled state. A channel's token can be replaced, which invalidates the previous address.
- **Reply Address**: A per-notification reply address embedded in the Reply-To of an email notification. Attributes: issuing user, target channel and topic (or message), and an unguessable token. It remains valid while the user can access the target channel.
- **Inbound Email**: An email received at a channel, reply, or catch-all address. Attributes: sender address, sender-authentication result, recipient address, subject, body, attachments, remote image references, received time, and outcome (posted, bounced, dropped).
- **Bounce**: A reply sent to an authenticated sender explaining why an inbound email was not posted. Attributes: reason, quoted subject and body, and the target if the sender may know it.
- **Catch-All Setting**: The server-level configuration naming the channel that receives mail sent to unknown addresses on the gateway host. Off by default.
- **Trusted Image Host**: A server-level allowlist entry naming an internal or enterprise host from which remote images may be fetched.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a test realm with email-in enabled, an email from an authenticated, permitted member appears in the target channel within 2 minutes of being sent, authored by that member, in the topic derived from the subject, in 100% of test runs.
- **SC-002**: Of authenticated emails from eligible senders to an enabled channel, at least 98% are posted; the remaining emails are each rejected with a bounce that states the reason.
- **SC-003**: In 100% of tests with a failing or missing sender authentication result, no post is created and no bounce is sent to the claimed address.
- **SC-004**: A reply to a channel notification email, including one sent more than 60 days after the notification, posts into the correct topic in 100% of tests where the user still has access.
- **SC-005**: In 100% of tests, a reply from an account other than the one the reply address was issued to is not posted.
- **SC-006**: Attachments and images from inbound emails are downloadable or viewable in the message in at least 99% of test cases that are within the size limits, and a user cannot tell from the message whether it was uploaded in the app or sent by email (for the same file type and size).
- **SC-007**: No connection is made to an internal or private address during remote image retrieval unless an administrator has allowed that host, in 100% of tests that include such addresses.
- **SC-008**: Every rejected inbound email results in a bounce that states a reason, except emails that failed sender authentication or were automatic (FR-008, FR-033), in 100% of tests.
- **SC-009**: Each inbound post, bounce, and catch-all route is recorded with sender address, resolved user, target channel, outcome, and timestamp, in 100% of tests.
- **SC-010**: At least 3 design-partner realms have email-in active within one month of launch on Zulip Cloud.

## Assumptions

The feature description did not settle the points below. Each was decided with the stated reasoning. Several of them deliberately depart from or narrow the PRD, and the Email & Notifications WG and Security review should confirm them before rollout.

- **A1. Sender identity needs authentication, not just a From header (departs from PRD §6.2).** The PRD says that because mail arrived at the gateway address, its From address is the sender's identity. Delivery to a gateway address proves nothing about From, which any sender can set to any value. Channel addresses are shareable by design, so without authentication anyone with a channel address could post as any realm member, including executives. Decision: attribution requires a passing sender-authentication result from the receiving mail server (FR-007). No gateway-identity fallback is used. This is the most important decision in the spec and is flagged for Security review.
- **A2. Unauthenticated mail gets no bounce (refines PRD §6.6).** Bounces go only to authenticated senders, so the gateway is not used to send unsolicited mail to forged addresses (FR-008).
- **A3. External partners need a guest account (resolves PRD persona conflict).** PRD §4 says an external partner participates "without a Zulip seat", but §6.2 requires a matching account to attribute a post. Decision: an external partner is a realm guest account, which is the existing Zulip mechanism for limited participation and is not a full-seat member. Realm administrators create it. Partners without an account get a bounce (FR-010).
- **A4. Realm scope and multiple matches (resolves PRD open question, §10).** Matching is done only inside the realm that owns the gateway address, so there is no cross-realm lookup on Cloud. Only active human accounts match. If several match, nothing is posted (FR-009, FR-010, Edge Cases).
- **A5. Posting permissions are the in-app rules (PRD §6.3).** Email-in uses the same authorization checks as in-app posting, so private-channel subscription and realm posting policies apply to email (FR-012).
- **A6. Private-channel addresses are credentials, so visibility is limited.** The PRD requires addresses for all channels. Because an address lets anyone with it attempt to post, addresses of private channels are shown only to subscribers and realm administrators (FR-002, FR-003). A subscriber who shares an address is still limited by FR-012, and an admin can replace the token (FR-005).
- **A7. Email-in is opt-in per channel (interprets PRD §8 "per-channel enablement").** Addresses exist for every channel, but posting is off until a realm administrator enables it (FR-004). Only realm administrators can change this setting in this version; channel administrators are not included.
- **A8. Reply tokens are random and server-side, and replies are tied to the issuing account (refines PRD §6.4).** The PRD says the reply token "encodes the replying user and the message/topic context". Encoding readable identifiers would let anyone who sees a token learn the user and channel and would make revocation impossible. Decision: tokens are random values resolved on the server (FR-018). Because a notification can be forwarded, a reply is accepted only from the account the token was issued to (FR-020). Replies from aliases or other addresses are bounced with a reason, which is the cost of this rule.
- **A9. Reply tokens do not expire but stop working when access ends (PRD §6.4 "at their leisure").** Tokens stay valid while the user is active and can access the channel (FR-019). Deactivation or loss of access ends the ability to post by reply (User Story 2).
- **A10. Remote-image fetching is restricted by default (narrows PRD §6.5).** The PRD requires fetching from sender-hosted and internal or enterprise image servers. Fetching arbitrary URLs from inbound mail lets a sender cause the server to contact internal services, such as cloud metadata endpoints or private networks. Decision: private and loopback destinations are blocked unless an administrator allowlists the host (FR-027). This meets the design-partner need through explicit, reviewable allowlisting. Security review must approve the allowlist mechanism.
- **A11. Remote images are re-hosted, not hotlinked.** Fetched images are stored as server copies (FR-026). This avoids sender tracking through images and matches "render like any uploaded image".
- **A12. Remote-image failures do not reject the message (refines PRD §6.5).** Remote images are secondary content. A failed fetch yields a visible note, not a bounce (FR-029). Attachments over the size limit and oversize bodies do reject the whole message, so a partial post is never created (FR-031).
- **A13. Size and length limits.** Body length uses the in-app maximum message length. Attachment size uses the realm's existing upload limit (FR-024, FR-031). Topic length uses the in-app maximum topic length (FR-014).
- **A14. Multi-channel emails are rejected (resolves an unaddressed case).** A single email posts to one channel only (FR-015, FR-016). Posting to several channels would create duplicate posts and make attribution and bounce handling ambiguous.
- **A15. Rate limit default (resolves a PRD gap).** The PRD requires per-sender rate limiting without a number. Default: 20 accepted messages per sender address per hour, configurable by the server administrator (FR-032). Chosen as a conservative starting point; the Email & Notifications WG may change it before rollout.
- **A16. Catch-all is off by default and does not bypass checks (refines PRD §6.7).** The catch-all channel is named by the server administrator, and it is off until configured (FR-036, FR-037). Catch-all mail gets the same authentication, account, and permission checks as other mail, so the catch-all cannot be used to post as anyone or to bypass permissions.
- **A17. Loop prevention.** Automatic mail and the gateway's own notifications and bounces are never processed (FR-033).
- **A18. Quoted history is not stripped (narrows PRD §6.5).** Quoted text is kept as Markdown quote blocks. Reliable stripping of quoted history across mail clients is a separate project.
- **A19. Retention and privacy.** Raw inbound email is kept for 7 days, which is the PRD default, then deleted (FR-039). Audit logs include sender addresses (FR-038). Retention of audit entries follows the server's existing log policy.
- **A20. Success-rate definition (clarifies PRD §9).** The 98% metric counts only authenticated emails from eligible senders (a matching active account with permission to post) to enabled channels. Emails rejected for gateway-side reasons, such as a delivery or processing error, count against the rate; emails rejected for reasons the sender controls, such as an oversize body or a wrong address, do not (SC-002).
- **A21. Design-partner addresses.** Example addresses and names in the PRD (for example `channels.acme.zulip.example`, and partners listed in Appendix A) are illustrative and are not requirements.
- **A22. Existing mirror behavior is the starting point.** Today's mirror already has per-channel tokens, rate limiting per realm, and MIME parsing, and it posts as a gateway bot. This feature keeps the channel-token model and changes attribution, replies, content, and limits as described above.
- **A23. Duplicate deliveries are not suppressed.** Duplicate suppression is out of scope for this version (Edge Cases).
- **A24. Non-goals (from PRD §3).** Out of scope: direct messages by email (channels only); changes to outbound notification content or delivery, other than adding reply addresses to channel notifications (FR-017); full email-client features such as threading UI or folders; and inbound email for any destination other than channels and the catch-all channel.
