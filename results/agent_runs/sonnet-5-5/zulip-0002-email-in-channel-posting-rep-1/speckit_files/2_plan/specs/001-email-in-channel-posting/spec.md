# Feature Specification: Email-In Channel Posting

**Feature Branch**: `001-email-in-channel-posting`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Email-In Channel Posting (Inbound Mail Gateway) — people email a channel (or reply to a notification email) and the message appears in Zulip as them, with attachments and inline images, using a clean shareable per-channel address. Targets Zulip Server 15.0 / Cloud Q1 2027; epic ZS-5120."

## Overview

Zulip already accepts email sent to a per-channel address and replies to missed-message notification emails, but the resulting posts are attributed to a generic gateway identity, rich content is dropped, and addresses are awkward. This feature makes email a first-class way to participate: a person emails a channel and the post appears **as them**, replies by email land in the right topic, attachments and images come through, and every channel has a clean, shareable address that admins can disable.

Because email sender identity is trivially forgeable, a central design constraint is that **a post is attributed to a person only when the system has sufficient evidence that the mail really came from them**, and that email-in can never reach anything the sender could not reach in the app. Where the source PRD's wording would conflict with this constraint, the decision is recorded in *Assumptions & Decisions* below.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Email a channel and appear as myself (Priority: P1)

Priya, a VP who prefers email, sends a message to a channel's inbound address. The message appears in that channel under her own name and avatar, in a topic derived from the email subject.

**Why this priority**: This is the defining capability of the feature and the main thing design partners asked for.

**Independent Test**: Send an email from a verified address belonging to a realm member who can post to the channel, addressed to the channel's inbound address. Confirm the message appears in the channel as that member, with the subject as the topic.

**Acceptance Scenarios**:

1. **Given** a channel with email-in enabled and a member whose email is verified as sender, **When** the member emails the channel address, **Then** the message appears in the channel authored by that member, in a topic derived from the subject.
2. **Given** the same setup but the email lacks a subject, **When** it is sent, **Then** it posts under a sensible default topic.
3. **Given** a sender address that matches no account in the channel's realm, **When** the email arrives, **Then** nothing is posted and the sender is told it was not accepted (see Story 5).
4. **Given** mail whose sender identity cannot be authenticated (for example a forged `From`), **When** it arrives, **Then** it is not posted as the claimed person; no message is created under that person's name.
5. **Given** a member who lacks permission to post in the channel in the app, **When** they email it, **Then** the post is refused for the same reason.
6. **Given** a deactivated user's address, **When** they email the channel, **Then** nothing is posted.

---

### User Story 2 - Reply to a notification email and land in the right topic (Priority: P1)

Priya replies to a Zulip notification email. Her reply posts as her into the topic of the message the notification was about, including when she replies days later to an older notification.

**Why this priority**: Two-way email is the second core design-partner request and builds on existing reply behavior.

**Independent Test**: Trigger a notification email for a channel message, reply from the recipient's mailbox, and confirm the reply appears in the same topic as that user.

**Acceptance Scenarios**:

1. **Given** a notification email for a channel message, **When** the recipient replies, **Then** the reply posts as the recipient in that message's channel and topic.
2. **Given** a notification email several days old, **When** the recipient replies within the reply address validity period, **Then** the reply still posts correctly.
3. **Given** a reply address past its validity period or usage limit, **When** a reply arrives, **Then** it is not posted and the sender is told why.
4. **Given** the recipient has since lost access to the channel (for example, left a private channel) or been deactivated, **When** they reply to an older notification, **Then** nothing is posted.
5. **Given** a reply address that was issued to user A but the reply comes from a different, unauthenticated sender, **When** it arrives, **Then** it is not posted as A.

---

### User Story 3 - Rich content comes through (Priority: P2)

Theo's ticketing system emails updates into a channel. Plain-text and HTML bodies are converted to readable message content, attachments are stored and linked, and inline and remote images render like uploaded images.

**Why this priority**: Fidelity makes machine-sent and executive email usable, but the feature delivers value even with text only.

**Independent Test**: Send an email with an HTML body, a PDF attachment, an inline (embedded) image, and a remote image link to a channel; confirm the post shows formatted text, a link to the attachment, and rendered images.

**Acceptance Scenarios**:

1. **Given** an HTML-only email, **When** it is posted, **Then** the message shows equivalent formatted content and no active/unsafe content.
2. **Given** an email with attachments within size limits, **When** posted, **Then** each attachment is stored and linked, subject to the same limits and permissions as in-app uploads.
3. **Given** an email with an embedded inline image, **When** posted, **Then** the image displays inline in the message.
4. **Given** an email referencing a remote image on a publicly reachable host, **When** posted, **Then** the image is retrieved and displayed like an uploaded image.
5. **Given** an email referencing an image on a private, internal or otherwise non-public host, **When** posted, **Then** the image is not retrieved; the message posts with the link left as plain text/link and no failure to the rest of the message.
6. **Given** an attachment exceeding the size limit, **When** the email arrives, **Then** the sender is told it was rejected and what the limit is.

---

### User Story 4 - Admins see, share, rotate and disable channel addresses (Priority: P2)

Dana sees each channel's inbound address in channel settings, copies it to share, can disable email-in for a channel, and can regenerate the address if it leaked.

**Why this priority**: Required for safe rollout and admin control but depends on stories 1–3 for value.

**Independent Test**: Open a channel's settings, view the address, send mail to it (accepted), disable email-in, send again (rejected), regenerate the address, confirm the old address stops working.

**Acceptance Scenarios**:

1. **Given** a channel the viewer can access, **When** they open its settings, **Then** the inbound address is shown in the clean form and can be copied.
2. **Given** a private channel, **When** a user who cannot access that channel looks for its settings, **Then** the address is not revealed to them.
3. **Given** email-in is disabled for a channel, **When** mail arrives at its address, **Then** nothing is posted and the sender is told email-in is off for that channel.
4. **Given** an address is regenerated, **When** mail arrives at the old address, **Then** it is rejected like any unknown address.
5. **Given** email-in is disabled organization- or server-wide, **When** mail arrives, **Then** nothing is posted anywhere.

---

### User Story 5 - Clear feedback when a message can't be posted (Priority: P2)

When an email can't be posted (unknown or disabled channel, no permission, oversize, malformed, unverified sender), a legitimate sender gets a concise error email explaining why so they can fix and resend — without that mechanism leaking information or being abusable.

**Why this priority**: Prevents silent loss and support burden, but must be conservative in what it reveals.

**Independent Test**: Send each failure type and check that the sender receives a short error explaining the cause, that nothing sensitive is revealed to an unverified sender, and that no error loop occurs.

**Acceptance Scenarios**:

1. **Given** a verified realm member sends to a channel they cannot post in, **When** it is refused, **Then** they receive an email stating the reason in general terms.
2. **Given** a refused email from a verified sender, **When** the error email is sent, **Then** it identifies the target by the channel's name only if that sender is allowed to know the channel exists, and includes the subject but does not reproduce the full original body or attachments.
3. **Given** mail whose sender cannot be authenticated, **When** it is refused, **Then** no error email is sent to the claimed `From` address (avoiding backscatter to forged senders); the rejection is only logged.
4. **Given** automatic mail (auto-replies, bounces, mailing-list traffic), **When** it is refused, **Then** no error email is sent in response.
5. **Given** repeated failing mail from one sender, **When** thresholds are exceeded, **Then** further error emails are suppressed.

---

### User Story 6 - Operators can audit and control the gateway (Priority: P3)

Operators can see, for every inbound mail, what happened and why, can gate the feature behind a switch, and can rely on per-sender rate limits.

**Why this priority**: Required for operability and rollout, lower user-facing value.

**Independent Test**: Process accepted, refused and rate-limited mails and confirm each yields an audit record with the required fields; toggle the feature switch and confirm behavior.

**Acceptance Scenarios**:

1. **Given** any inbound mail outcome (posted, refused, error email sent), **When** it completes, **Then** an audit record exists with timestamp, sender address, resolved user (if any), target channel (if any), outcome and reason.
2. **Given** the feature switch is off, **When** mail arrives, **Then** existing behavior is unchanged.
3. **Given** a sender exceeds the allowed rate, **When** more mail arrives, **Then** excess mail is refused and logged.

---

### Edge Cases

- A `From` address matches accounts in several realms (Cloud): realm is determined only by the recipient address, so only the account in that realm is considered; no cross-realm lookup is ever made.
- A sender uses an alias or secondary address not stored on their account: not matched.
- Multiple recipients: an email addressed to several channel addresses posts to each channel the sender is permitted to post in, with per-channel results; duplicates (same message delivered twice) are not posted twice.
- Email with subject only, empty body, or only attachments.
- Very long subjects (topic truncated to the topic length limit) and unusual encodings.
- Quoted reply history and signatures are trimmed as the existing mirror does.
- Reply to a message since deleted or moved to a different topic or channel.
- A channel's privacy changes, or is archived, after the address was issued.
- A sender removed from a private channel after sending is not an issue; a sender removed before sending is refused.
- Malformed MIME, nested messages, zip-bomb-style or very large attachments, many attachments.
- Remote image URLs that redirect to internal hosts, resolve to private addresses, or are extremely slow or large.
- Mail sent to an address at the gateway host that matches no channel or reply token.
- Gateway-bot–authored messages already in a channel are not rewritten retroactively.

## Requirements *(mandatory)*

### Functional Requirements

**Addressing**

- **FR-001**: Every channel (including private channels) MUST be able to have a clean, shareable inbound email address that includes the channel's identifier and an unguessable routing secret specific to that channel.
- **FR-002**: The inbound address MUST be shown in channel settings only to users who can access that channel, and MUST be copyable.
- **FR-003**: Admins MUST be able to disable email-in per channel and to regenerate a channel's address; a disabled or regenerated-away address MUST stop being accepted immediately.
- **FR-004**: The routing secret alone MUST NOT be treated as authorization to post; it only identifies the target channel.
- **FR-005**: Reply addresses embedded in notification emails MUST use a distinct form from channel addresses and MUST be unguessable.

**Sender attribution**

- **FR-006**: An inbound message MUST be posted as the Zulip user whose account email matches the sender, looked up only within the realm that owns the target channel/reply address.
- **FR-007**: The system MUST post as a person only when sender authentication evidence (as determined by the receiving mail infrastructure, such as passing domain-level sender authentication aligned with the `From` domain) shows the mail genuinely originates from that address. Otherwise the mail MUST be refused and MUST NOT be attributed to that person or to any other user.
- **FR-008**: Mail from an unmatched, deactivated or non-posting-eligible account MUST be refused; it MUST NOT fall back to posting as a gateway/bot identity under this feature.
- **FR-009**: Realm resolution MUST NOT depend on the sender's address, so a sender who has accounts in multiple realms is never ambiguous.

**Target resolution and posting**

- **FR-010**: The target channel MUST be resolved from the recipient address; the topic MUST be derived from the subject (default topic if empty), or from the referenced message for replies.
- **FR-011**: Posting by email MUST enforce exactly the same permissions as posting in the app for the resolved sender, evaluated at the time of delivery (channel access, posting policy, topic and message limits, guest restrictions, deactivated/archived state).
- **FR-012**: A sender who does not have access to a private channel MUST be refused even if they present a valid address for it.
- **FR-013**: Duplicate delivery of the same email MUST NOT produce duplicate posts.

**Reply handling**

- **FR-014**: Replies to notification emails MUST post as the user the notification was issued to, in the channel and topic of the message it concerned.
- **FR-015**: Reply addresses MUST be bound to one user and one message context, MUST expire after a defined validity period and a defined number of uses, and MUST stop working if the user is deactivated or loses access to the channel.
- **FR-016**: The reply sender MUST satisfy the same sender-authentication requirement as FR-007.
- **FR-017**: Reply support MUST extend to every channel message for which a notification email is sent; outbound notification content and design are otherwise unchanged.

**Content fidelity**

- **FR-018**: Plain-text and HTML bodies MUST be converted to message content; active or unsafe HTML content MUST NOT be carried through.
- **FR-019**: Attachments MUST be stored and linked using the same limits, quotas and access rules as in-app uploads.
- **FR-020**: Inline embedded images MUST render inline in the posted message.
- **FR-021**: Remote images referenced by publicly reachable hosts MUST be retrieved and rendered like uploaded images, subject to size, time and count limits.
- **FR-022**: Remote image retrieval MUST NOT contact private, internal, loopback, link-local or otherwise non-public network destinations, including via redirects or name resolution changes. Such images MUST be left as links and MUST NOT cause the post to fail.
- **FR-023**: Image retrieval MUST NOT delay posting the message itself.

**Error feedback**

- **FR-024**: When mail from an authenticated sender cannot be posted, the system MUST send that sender a concise error email stating the reason category (unknown or disabled channel, no permission, too large, malformed, rate limited).
- **FR-025**: Error emails MUST NOT disclose existence or details of channels the sender cannot access, MUST NOT reproduce full original bodies or attachments, and MUST NOT be sent for unauthenticated senders or automatically generated mail.
- **FR-026**: Error emails MUST be rate limited per realm and per recipient.

**Unmatched mail**

- **FR-027**: Mail to the gateway that matches no valid channel address or reply address MUST be refused and logged. It MUST NOT be posted into a default or catch-all channel.

**Operations, rollout and audit**

- **FR-028**: The feature MUST be controlled by a server-wide switch (default off) and per-channel enablement; with the switch off, existing mirror behavior is unchanged.
- **FR-029**: Inbound processing MUST reuse the existing mirror intake and queue; remote image work MUST run asynchronously in the existing thumbnailing worker.
- **FR-030**: Inbound mail MUST be rate limited per sender address and also per channel and per realm, since sender addresses can be forged.
- **FR-031**: Every inbound outcome (posted, refused, error email sent) MUST be recorded with timestamp, sender address, resolved user, target channel, outcome and reason. Audit records MUST NOT contain message bodies, and sender addresses in server logs follow existing redaction conventions.
- **FR-032**: Raw inbound mail retained for troubleshooting MUST be kept for 7 days by default, be accessible only to server operators, and then be deleted.
- **FR-033**: User-facing help documentation and the API/admin documentation for the channel address setting MUST be updated.

### Key Entities

- **Channel inbound address**: Per-channel, shareable address; attributes: channel, routing secret, enabled state, regeneration history.
- **Reply address**: Per-notification, bound to one user and message context; has expiry and use limit.
- **Inbound email**: A received message with sender, recipients, subject, body, attachments, authentication evidence and outcome.
- **Resolved sender**: The realm member matched to an authenticated sender address.
- **Audit record**: Timestamped outcome of one inbound email.
- **Remote image reference**: An image URL found in an email, with fetch result.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 3 design partners have email-in active within the first month after launch.
- **SC-002**: At least 98% of legitimate inbound emails from authenticated, permitted senders to enabled channels result in a posted message.
- **SC-003**: 100% of test emails with forged or unauthenticated senders result in no message attributed to the claimed person.
- **SC-004**: 100% of emails from senders lacking in-app posting permission are refused, and no private channel content or existence is disclosed to non-members in testing.
- **SC-005**: Attachments and images in email posts display with parity to in-app uploads in at least 95% of the representative mail samples.
- **SC-006**: 0 remote-image requests reach non-public network destinations across the test suite, including redirect and name-resolution-trick cases.
- **SC-007**: A sender receives an explanatory error email within 2 minutes in at least 95% of eligible refusals; no error email is sent for unauthenticated or automated mail.
- **SC-008**: An admin can find, copy, disable and regenerate a channel address in under 1 minute, and a disabled or regenerated-away address is rejected 100% of the time afterward.
- **SC-009**: A posted email message appears in the channel within 30 seconds of delivery in at least 95% of cases (images may follow later).

## Assumptions & Decisions

The PRD is approved but several statements conflict with each other or with its own goal that email-in must not bypass posting policy. No stakeholder was available, so each was resolved as follows; reviewers should confirm these.

1. **Authenticated sender required (deviates from PRD §6.2).** The PRD says the `From` address is taken as identity because mail reached the realm's gateway address. Delivery to the gateway address proves nothing about who sent it; `From` can be forged by anyone who knows or guesses an address, which would allow impersonating any member (including admins) in any channel the victim can post to. Decision: attribution requires sender-authentication evidence (FR-007). Mail failing it is refused, not posted under the claimed identity, and not posted as a bot.
2. **Cross-realm ambiguity (PRD §10) resolved.** The realm is fixed by the recipient address; `From` is matched only inside that realm (FR-006, FR-009).
3. **Private channels (PRD §6.3).** Addresses exist for all channels but are shown only to those with access, and the routing secret never authorizes posting; sender membership and permission are checked on every delivery (FR-002, FR-004, FR-012).
4. **Internal image hosts excluded (deviates from PRD §6.5).** Fetching images from "internal/enterprise" servers requires the server to make requests to private networks on behalf of arbitrary email content, which lets any sender probe or read internal services (SSRF) and leak cloud metadata credentials. Decision: only publicly reachable hosts are fetched (FR-022). Embedded inline images remain supported. If enterprise customers need internal images, they should embed them in the email; an admin-managed allowlist would be a separate, explicitly security-reviewed feature.
5. **Bounce content narrowed (deviates from PRD §6.6).** Quoting the original content and resolved target to the `From` address would send unverified content and private-channel names to forged addresses (backscatter, information disclosure). Decision: errors go only to authenticated senders, state a reason category and subject, never the full body, and reveal channel names only where the sender may already know them (FR-024–FR-026).
6. **No catch-all channel (deviates from PRD §6.7).** Routing unmatched mail into a default `#email` channel would let anyone on the internet post unauthenticated content into a realm-visible channel and could expose misdirected confidential mail to all channel members. Decision: unmatched mail is refused and logged (FR-027). Admins can find misaddressed mail through audit records.
7. **"Reply to any message" scoped to notification-bearing messages.** The PRD also says outbound notifications are unchanged, so reply addresses exist wherever a notification email already goes out (FR-017). Adding a reply path to arbitrary messages is not in scope.
8. **Reply token lifetime.** The PRD allows replying "at leisure" including to old notifications. Default: reply addresses are valid for 30 days and a limited number of uses, never beyond the user's access; exact values are a planning detail but must be bounded.
9. **Sender authentication source.** The determination of authentication evidence is made by the receiving mail infrastructure and passed to the application; deployments that cannot supply it (self-hosted without such headers) must configure an explicit trust setting, and the feature stays off for senders otherwise.
10. **Rollout.** Follows PRD §8: server switch plus per-channel enablement, Cloud design partners first, then self-hosted in 15.0.
11. **Non-goals unchanged.** No DM-by-email, no outbound notification changes, no full mail-client features.
12. **Retention.** Raw inbound mail kept 7 days by default (PRD §10), operator-only access.
13. **Existing behavior.** The existing gateway-bot-attributed channel addresses continue to work for channels while the switch is off; migration of old addresses is a planning decision.
