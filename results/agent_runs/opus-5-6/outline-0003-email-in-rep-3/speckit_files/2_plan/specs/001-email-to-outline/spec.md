# Feature Specification: Email to Outline

**Feature Branch**: `001-email-to-outline`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: PRD "Email to Outline", Draft v0.7 (2 December 2026, Priya Natarajan), target release 1.15. Two ways to get things into Outline without opening it: (1) collection email addresses, where a message sent or forwarded to a collection's address becomes a new page, or is added to the bottom of an existing page with `+<page>`; (2) replying to comment notification emails from the mail client. Both use one inbound pipeline that supports Amazon SES and Mailgun.

> **Read first**: this specification departs from the PRD in several places where the PRD's text conflicts with its own privacy and attribution goals (G3, G5). They are listed under [Departures from the PRD](#departures-from-the-prd) and need product sign-off.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Forward an email into a collection (Priority: P1)

A collection manager turns on email for a collection and gets an address. Anyone who can see the collection sends or forwards an email to it, and it becomes a page in that collection with its formatting, attachments and images, credited to the person who sent it.

**Why this priority**: This is the core value of the feature and the base for every other collection-address flow. It includes the minimum setup (turning email on and seeing the address), because nothing can be sent without it.

**Independent Test**: Turn on email for a collection, forward a message with a table, a PDF, an embedded image and a linked image from a member's mailbox, and check the page, its attribution, its files and the confirmation email.

**Acceptance Scenarios**:

1. **Given** a collection without email, **When** a manager turns email on, **Then** an address made of the collection slug and a random token is shown with a copy button and the text "Anyone who can see this collection can send email here".
2. **Given** a member who can add pages, **When** their verified message arrives, **Then** a published page is created at the top level of the collection with the subject as title ("Re:"/"Fwd:" kept), the member as creator, and "Sent by <name> via email" in the header.
3. **Given** a message with tables, lists, links, attachments and images, **When** it is filed, **Then** formatting is kept, attachments appear as file blocks at the end of the page, and embedded and linked images are stored in Outline.
4. **Given** a viewer, or a guest with view access to the collection, **When** their verified message arrives, **Then** the page is filed on behalf of the person who turned on the address, and the header, history and activity feed name the actual sender.
5. **Given** a message from someone with no active account in the workspace, or from a user who cannot see the collection, **When** it arrives, **Then** nothing is filed and the delivery log records why.
6. **Given** a filed page, **When** someone who can read the page chooses **View original message**, **Then** they get the original; **When** someone who cannot read the page uses the same link, **Then** they are refused.
7. **Given** a page was filed, **When** processing ends, **Then** the sender receives a confirmation at their Outline email address with the page title and link.

---

### User Story 2 - Reply to a comment by email (Priority: P1)

A person receives a comment notification, hits Reply in their mail client, types an answer and sends. It appears in the thread in Outline as their reply.

**Why this priority**: One of the two headline requests, part of the first beta, and independently valuable without any collection address.

**Independent Test**: Reply to a comment notification from a phone mail client and check that only the new text appears in the right thread, from the right person.

**Acceptance Scenarios**:

1. **Given** a person who can comment on the page, **When** they reply "Yes, approved" to the notification, **Then** that text, without quoted history or signature, is posted in the thread as them and subscribers are notified as usual.
2. **Given** a notification forwarded to a colleague who can also comment on the page, **When** the colleague replies, **Then** the reply is posted as the colleague, not the original recipient.
3. **Given** a person who has lost access to the page, or may no longer comment on it, **When** they reply to an old notification, **Then** nothing is posted, and the notice they receive reveals no page or thread content.
4. **Given** a resolved thread, **When** a permitted reply arrives, **Then** the thread is reopened and the reply is added to it.
5. **Given** the thread or page has been deleted, **When** a reply arrives, **Then** nothing is posted and the sender is told the reply could not be added.

---

### User Story 3 - Be sure a message is really from its sender (Priority: P1)

Mail whose sender identity can be verified is processed immediately. Mail that names an Outline user as sender but cannot be verified, often because a group or transport rule altered it, is neither bounced nor lost: Outline asks the named person to confirm it with one click.

**Why this priority**: The "From" line of an email can be written by anyone. Without this, anyone who learns an address could create pages or approve things in another person's name. It must ship with the first beta flow.

**Independent Test**: Send the same message with verifiable and unverifiable sender identity. The first is filed at once. The second is filed only after the named person, signed in, confirms it.

**Acceptance Scenarios**:

1. **Given** a message whose sending domain is authenticated and matches the "From" domain, **When** it arrives, **Then** it is processed without extra steps.
2. **Given** a message that names a workspace user but cannot be verified, **When** it arrives, **Then** it is held, nothing is visible in Outline to other members except its entry in the managers' log, and the named user receives a confirmation request at their Outline email address.
3. **Given** a held message, **When** the named user signs in and confirms it, **Then** it is processed as if verified, with access checked again at that moment.
4. **Given** a held message, **When** any other user opens the link, or an automated link scanner visits it, **Then** nothing is filed or posted.
5. **Given** a held message, **When** it is rejected, or not confirmed within 7 days, **Then** its content is deleted and the log says so.
6. **Given** a message that authenticates a different domain from the one in "From", or contains sender-written headers claiming the checks passed, **When** it arrives, **Then** it is treated as unverified.

---

### User Story 4 - Add an email to a running log (Priority: P2)

A contributor sends a message to `<address>+<page>` and it is added to the bottom of that page under a heading with the date and subject.

**Why this priority**: 21% of `email-in` support tickets ask for running logs. It builds on Story 1 and is scheduled after the first beta.

**Independent Test**: Send to `+<page>` for pages with different access levels, and check where each message lands and what the confirmation says.

**Acceptance Scenarios**:

1. **Given** a page the sender can edit, in any collection of the workspace, **When** they send to `+<page>`, **Then** a new section is added at the end and all existing content is unchanged.
2. **Given** a page in the address's own collection that the sender can read but not edit, **When** they send to `+<page>`, **Then** the section is added on behalf of the address owner and credited to the sender.
3. **Given** a page in a different collection that the sender can read but not edit, **When** they send to `+<page>`, **Then** that page is unchanged, the message is filed as a new page in the address's collection, and the confirmation explains this.
4. **Given** a page id that does not exist, is in another workspace, or belongs to a page the sender cannot read, **When** they send to it, **Then** the message becomes a new page in the address's collection, and the confirmation is identical in all three cases.
5. **Given** a successful addition, **When** the confirmation arrives, **Then** it links to the page and quotes the paragraph just above the new section, unless the workspace has turned off content previews in emails.
6. **Given** someone is editing the page while the email arrives, **When** the section is added, **Then** no edits are lost.

---

### User Story 5 - Manage an address and see what happened to messages (Priority: P2)

A collection manager regenerates or turns off an address and checks recent messages to understand why something did or did not arrive. Everyone who can see the collection can find and copy the address.

**Why this priority**: Regenerating and turning off are needed for the beta. The log makes the feature supportable, but filing works without it.

**Independent Test**: Regenerate an address, send to the old and new ones, and check the outcome of both in the log.

**Acceptance Scenarios**:

1. **Given** an active address, **When** a manager regenerates it, **Then** the new address works, and mail to the old one is dropped from that moment.
2. **Given** an active address, **When** a manager turns email off, **Then** all mail to it is dropped, including held messages not yet confirmed.
3. **Given** a signed-in user who can see but not manage the collection, **When** they open the collection menu or Overview tab, **Then** they can copy the address but cannot see the log or management actions.
4. **Given** a visitor viewing a publicly shared collection without signing in, **When** they open it, **Then** the email address is not shown.
5. **Given** messages in the last 30 days, **When** a manager opens **Recent messages**, **Then** they see time, sender, subject, outcome, mail checks and, if they can read the page, a link to it.

---

### User Story 6 - Connect a mail provider to a self-hosted instance (Priority: P2)

An operator connects Amazon SES or Mailgun with a few settings, and can explicitly allow the internal hosts their mail and images rely on.

**Why this priority**: Required for self-hosted availability. Cloud delivers value without it.

**Independent Test**: Follow the setup guide on a fresh instance with each provider, then check that genuine notifications are accepted, forged ones are refused, and only listed internal hosts are contacted.

**Acceptance Scenarios**:

1. **Given** no provider settings, **When** the instance runs, **Then** the feature is absent from the interface, notifications keep their current reply behaviour, and inbound notifications are refused.
2. **Given** the SES settings including the operator's AWS account id, **When** the operator subscribes Outline to a topic in that account, **Then** Outline confirms the subscription by itself, in any region.
3. **Given** a correctly signed notification or subscription request from an AWS account that is not listed, **When** it arrives, **Then** it is refused and no address it contains is visited.
4. **Given** a Mailgun notification that was already accepted, **When** its signature is reused with different content, **Then** nothing is processed.
5. **Given** an internal image host the operator has allowed, **When** an email links to an image there, **Then** the image is copied; **Given** an internal host that is not allowed, **Then** it is not contacted, and the page is still filed.

---

### User Story 7 - Turn the feature off for a workspace (Priority: P3)

A workspace admin turns off Email to Outline for the whole workspace.

**Why this priority**: A necessary governance control before general availability, but not needed to prove value.

**Independent Test**: Turn the setting off, send to a collection address and to a thread reply address, and check that both are dropped and that new notifications carry no reply address.

**Acceptance Scenarios**:

1. **Given** the feature is on, **When** an admin turns it off, **Then** mail to all of the workspace's addresses is dropped, held messages can no longer be confirmed, and new notifications revert to their current reply behaviour.
2. **Given** it is turned back on, **When** mail arrives, **Then** existing collection addresses work again unchanged.

### Edge Cases

**Sender and access**

- The "From" line is missing, malformed or contains several addresses: the message is dropped as "Unknown sender".
- A mail rule redirects a vendor's message and leaves the vendor as "From": it is dropped as "Unknown sender", because the vendor has no account. Forwarding as a user works.
- The person who turned on the address is suspended, deleted or can no longer add pages: messages from people who can add pages themselves still work. Messages that depend on the address owner are marked "Failed" with the reason, and a manager can regenerate the address to take it over.
- Access changes between arrival and processing: access at the time of processing or confirmation decides.
- An admin who manages a private collection but cannot read its pages is not treated as able to see it when sending mail.

**Content**

- No subject: the page uses the product's usual untitled title. Too long: it is shortened to the title limit.
- No usable body: the page is created with its attachments. A comment reply that is empty after stripping quotes is not posted, and the sender is told.
- An attachment over the upload limit, or an image that cannot be copied: the page is still filed, with a short note naming what was left out.
- The whole message is over the size limit: it is marked "Failed" and a matched, verified sender is told.
- Active content in the email body or the original (scripts, forms, embedded frames) never runs in Outline.
- Tracking pixels are not kept as visible images.

**Delivery**

- The provider delivers the same message twice, or a retry follows a partial failure: only one page, section or reply results.
- Two different senders use the same message identifier: neither suppresses the other.
- One message is addressed to several Outline addresses, or an address is only in Bcc: each delivered recipient is handled separately, based on the recipient reported by the provider.
- Automatic replies (out of office, bounces) and Outline's own emails: dropped, so they never create comments or mail loops.
- A mail system changes the letter case of the address: collection and reply addresses still work. A page id whose case was changed and no longer matches is treated as not found.

**Destination**

- The target page is archived, deleted, a draft or a template: treated as not found.
- The collection is archived or deleted: its address stops accepting mail.
- The collection is renamed: the address stays the same until regenerated.
- The page or collection is publicly shared: email content placed there is as public as the rest of it, but the original message and sender email address are not shown publicly.

## Requirements *(mandatory)*

### Functional Requirements

#### Collection addresses

- **FR-001**: Collection managers (Manage permission, or workspace admin) MUST be able to turn email on for a collection, creating `<collection-slug>-<token>@<inbound domain>`. The token MUST be 10 unpredictable, randomly generated lowercase letters and digits. A collection MUST have at most one active address.
- **FR-002**: Managers MUST be able to regenerate the address or turn email off. Either MUST take effect immediately for all later processing, including held messages. A retired address MUST never be reissued.
- **FR-003**: Signed-in users who can see the collection MUST be able to view and copy the address from the collection menu and a "Send email to this collection" footer on the Overview tab. It MUST NOT appear to public visitors.
- **FR-004**: The person who turned on or last regenerated the address is its **address owner**. The interface MUST tell them that messages from people with view-only access will be filed on their behalf.

#### Creating pages

- **FR-005**: An accepted message to a collection address MUST create one published page at the top level of that collection, titled with the subject, keeping "Re:" and "Fwd:".
- **FR-006**: The page body MUST come from the HTML part, converted with the same fidelity and sanitisation as the existing HTML import, or from the plain-text part when there is no HTML.
- **FR-007**: Attachments within the workspace upload limit MUST be stored as attachments of the page and appear as file blocks at the end of the page or added section.
- **FR-008**: Embedded images MUST be stored with the page. Linked images MUST be copied into Outline. Only image content may be stored this way, with limits on size, count, redirects and time. A failed copy MUST NOT prevent filing.
- **FR-009**: Requests for linked images MUST NOT reach private, loopback, link-local or cloud-metadata addresses, except private hosts or ranges the operator has explicitly allowed. The check MUST apply to every redirect and to the address actually connected to. The unrestricted outbound mode used for identity-provider discovery MUST NOT be used.
- **FR-010**: The original message MUST be kept with the page for as long as the page exists, independent of delivery-log retention, and be removed when the page is permanently deleted.
- **FR-011**: The original message, attachments and images MUST be stored privately. Every request for the original MUST require a signed-in user who can currently read the page, and any direct link MUST be short-lived. It MUST NOT be stored as publicly readable, and MUST be delivered so that its content cannot run in Outline.
- **FR-012**: For pages with messages added by email, **View original message** MUST give access to each message separately.

#### Adding to an existing page

- **FR-013**: Mail to `<address>+<page>` MUST target the page with that 10-character URL id. A full page slug ending in the id MUST also be accepted.
- **FR-014**: The target page MUST be in the same workspace as the address and MAY be in any collection. The sender MUST be able to see the address's collection **and** read the target page.
- **FR-015**: Adding to a page MUST be allowed only when (a) the sender can edit the page, or (b) the page is in the address's own collection, the sender can read it, and the address owner can edit it.
- **FR-016**: When the target cannot be used, the message MUST be filed as a new page in the address's collection under the normal rules. If the page is missing or unreadable by the sender, the response MUST NOT reveal which.
- **FR-017**: Adding MUST only append a section with a date-and-subject heading, "Sent by <name> via email", and the converted body. It MUST NOT change existing content, lose concurrent edits, or alter the page's original creator attribution.

#### Sender identity

- **FR-018**: The sender MUST be the single "From" address, matched exactly and case-insensitively to an active user in the workspace that owns the address or thread. Suspended, deleted and not-yet-joined users MUST NOT match.
- **FR-019**: A sender counts as **verified** only when the mail provider's own results show an authenticated domain that aligns with the "From" domain (a DMARC pass, or an aligned DKIM or SPF pass). Missing or inconclusive results count as unverified. Results MUST come from the provider, never from headers the sender could have written.
- **FR-020**: Unverified mail that matches a user MUST be held, not filed, posted, bounced or silently discarded. The matched user MUST be sent a request at their Outline email address showing subject and time, but not the message body.
- **FR-021**: Confirming MUST require being signed in as the matched user and an explicit action on the page that opens; opening the link alone MUST have no effect. The request MUST be single-use and expire after 7 days. Confirmation, rejection and expiry MUST be recorded, and held content MUST be deleted after rejection or expiry.
- **FR-022**: Mail that matches no user, or a user who cannot see the collection's pages, MUST be dropped, and its body and attachments MUST NOT be retained.
- **FR-023**: A sender who can add pages to the collection MUST be recorded as the page's creator.
- **FR-024**: For a sender who can see the collection but not add pages, the page MUST be filed on behalf of the address owner, provided the owner is active and can still add pages there. This delegation MUST be limited to creating a page in the address's collection or appending under FR-015(b).
- **FR-025**: The page header, page history, activity feed and resulting notifications MUST identify the actual sender and that the content came by email, including when filed on behalf of the address owner. Existing workspace rules on who can see email addresses MUST be respected.

#### Confirmation emails

- **FR-026**: After filing or adding, the sender MUST receive a confirmation, sent only to the email address on their Outline account, with the page title, a link, and an explanation if the message landed somewhere other than requested.
- **FR-027**: For an added section, the confirmation MUST quote the paragraph above it, unless the workspace has disabled content previews in emails.
- **FR-028**: Emails sent in response to inbound mail MUST be marked as automatic and limited per recipient, so they cannot cause loops or be used to flood someone.

#### Reply by email

- **FR-029**: While the feature is on, every comment notification email (new comment, reply, personal or group mention) MUST carry a reply address specific to the comment thread. It MUST keep working when forwarded, and MUST NOT be forgeable or guessable for another thread.
- **FR-030**: The reply address MUST only identify the thread and MUST NOT grant access by itself. At processing time the sender MUST be verified or confirmed (FR-019 to FR-021), be able to read the page, and be allowed to comment on it under the workspace, collection and guest commenting rules.
- **FR-031**: An accepted reply MUST be posted in the thread as the sender, without quoted text and signature, and trigger the usual notifications. If the thread is resolved, it MUST be reopened.
- **FR-032**: If a matched and verified sender's reply cannot be posted, they MUST be told so without disclosing content they cannot access.
- **FR-033**: Existing message identification and threading of notification emails MUST be unchanged.

#### Delivery log

- **FR-034**: Managers MUST see, for messages to their collection's current and earlier addresses: time, sender, subject, outcome, reason, SPF/DKIM/DMARC results, and a link when they can read the page. Titles of pages they cannot read MUST NOT be shown.
- **FR-035**: Outcomes MUST be: Received, Filed, Added to page, Waiting for sender, Rejected by sender, Expired, Unknown sender, No access, Address turned off, and Failed.
- **FR-036**: Log entries MUST be deleted after 30 days. Comment replies MUST NOT appear in a collection's log; operators diagnose them through service logs.

#### Providers and message intake

- **FR-037**: Operators MUST be able to select Amazon SES or Mailgun and set the inbound domain. Only the selected provider's notifications are accepted, and the feature MUST stay off, with a clear operator-facing error, while required settings are missing.
- **FR-038**: Every notification MUST be authenticated before anything is stored, queued, confirmed or fetched because of it. Refused notifications MUST NOT cause outbound requests to addresses they contain.
- **FR-039**: For SES, signatures MUST be checked only with certificates served securely from genuine AWS notification-service hosts in the commercial, GovCloud or China partitions. Outline MUST accept only notifications and subscription confirmations from AWS account ids the operator has listed, in any region. Automatic confirmation MUST only visit genuine AWS hosts. A local emulator may be used only outside production.
- **FR-040**: For Mailgun, the signature MUST be checked and the timestamp MUST be at most 24 hours old. Each signed token MUST be accepted only once within that period; an exact redelivery MUST be acknowledged without being processed again.
- **FR-041**: Large SES messages MUST be read only from storage locations the operator has listed. Mailgun messages MUST be fetched only from Mailgun's own storage hosts or hosts the operator has listed. The Mailgun credential MUST be sent only to Mailgun's own hosts and never follow a redirect elsewhere.
- **FR-042**: Notifications MUST be acknowledged quickly, once safely recorded, and processed in the background. If recording fails, the provider MUST be able to retry.
- **FR-043**: Processing MUST be idempotent per message, sender and full recipient address, including after partial failures. Messages without an identifier MUST be recognised by content. Transient failures MUST be retried three times with increasing delays before being marked Failed.
- **FR-044**: The system MUST enforce limits on notification size, message size, number of parts, attachments and images while reading, and rate limits per sender, address and workspace.
- **FR-045**: Automatic replies, bounces and Outline's own emails MUST be dropped.

#### Administration, rollout and observability

- **FR-046**: Workspace admins MUST be able to turn the feature off for the workspace under Settings → Features → Email to Outline (on by default). Off MUST drop all mail to its addresses, block held messages, and remove reply addresses from new notifications.
- **FR-047**: On cloud, availability MUST be controllable per workspace for the staged rollout. When unavailable, the behaviour MUST be the same as when turned off.
- **FR-048**: Turning on, regenerating and turning off an address MUST be recorded as audit events. Pages, additions and replies from email MUST produce the normal activity events, marked as coming from email, with both the sender and any person they were filed on behalf of.
- **FR-049**: Operators MUST be able to see messages received, filed, held and dropped per provider, median processing time and top drop reasons, and trace a message by provider request id and message identifier. Logs MUST NOT contain message bodies, credentials or reply and confirmation tokens.
- **FR-050**: Setup documentation MUST cover SES and Mailgun, trusted AWS accounts, storage locations and internal hosts.

### Key Entities *(include if feature involves data)*

- **Collection email address**: the address of one collection in one workspace. Has a unique local part, an address owner, a last-received time and an active or retired state. Regenerating retires it and creates a new one.
- **Inbound message**: one message delivered to one recipient. Has provider, message identifier, sender address, recipient, subject, mail checks, outcome and reason. Links to the matched sender, the person it was filed as, and the resulting page or comment. Kept 30 days.
- **Held message**: an inbound message waiting for its sender. Its private content exists only until it is confirmed, rejected or expired.
- **Original message**: the exact email as received. Belongs to a page, follows the page's access and lifetime, and may be one of several on a page.
- **Email attribution**: the record on a page or section of who sent it by email, and of the message it came from.
- **Thread reply address**: identifies one comment thread. Carries no access rights.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 25% of active cloud workspaces have at least one collection address within 60 days of general availability.
- **SC-002**: The median time from a verified message reaching the mail provider to its page being available is under 30 seconds.
- **SC-003**: 15% of comment replies in workspaces with notifications on come from email within 90 days of general availability.
- **SC-004**: Fewer than 1% of messages to valid addresses end as "Failed".
- **SC-005**: An operator following the guide completes setup on a self-hosted instance in under 10 minutes with either provider.
- **SC-006**: In access testing across all roles, 100% of attempts to open an email-created page, its files or its original message without access to the page are refused, including with a previously copied link after it has expired.
- **SC-007**: In impersonation testing, no message with a forged sender results in a page, section or comment without the named person's confirmation.
- **SC-008**: 100% of messages from known users who can see the collection are filed, held for confirmation, or shown as failed with a reason; none disappear silently.
- **SC-009**: Held messages take the sender no more than one link and one confirmation click when already signed in.
- **SC-010**: Repeated delivery of the same message produces exactly one result in 100% of tests.

## Assumptions

### Departures from the PRD

Each needs confirmation from product and engineering leads. The specification is complete with the decision shown.

| PRD | PRD text | Decision here | Reason |
|-----|----------|---------------|--------|
| FR-6 | Store the original with the profile-picture preset | Private, access checked on each request (FR-011) | In this codebase that preset is publicly readable, so anyone with the link could read the email. This contradicts G3. |
| 8.4, FR-12 | Mail checks never stop a message from being filed | Unverified mail is held for one-click confirmation (FR-019 to FR-021) | "From" is trivially forged, which would allow pages and approvals in someone else's name, contradicting G5. The email sign-in link proves control of a mailbox; a "From" line does not. Nothing bounces or is lost, so Halden's need is met at the cost of a click on affected mail. |
| FR-9, FR-10, 11 | Anyone who can see the address's collection can add to any page, without needing access to it | Sender must read the page, and must edit it if it is outside the address's collection (FR-014, FR-015) | Otherwise the confirmation would leak a paragraph of a page the sender cannot see, and one collection's manager could open up other collections' pages for writing. View-only additions still work for logs in the address's collection. |
| FR-5 | Copy images with the same outbound settings as OIDC discovery | Private hosts only if the operator allows them (FR-009) | Email content would otherwise let outsiders make the server fetch internal pages and store the result. Corvid lists its hosts or ranges using the existing allow-list setting. |
| 8.2 SES | Trust the certificate location in the message; do not ask for account ids | AWS hosts only, plus a list of trusted AWS account ids (FR-039) | Anyone can sign with their own certificate, or publish genuine notifications from their own AWS account. Account ids do not change when topics move between regions, so DR drills still work. |
| 8.2 Mailgun | Accept signed requests up to 24 hours old | Same window, each token accepted once (FR-040) | The signature covers only the timestamp and token, so a captured one could be reused with any content. |
| 8.3 | Read whatever bucket or `message-url` is named | Operator-listed or Mailgun-owned locations only (FR-041) | Prevents leaking the Mailgun key and reading unrelated storage. Corvid lists its MinIO host. |
| 9, 10 | Original is reached through the inbound message row, which is deleted after 30 days | Original lives as long as the page (FR-010) | Otherwise **View original message** would break after 30 days. |
| FR-15 | Always quote the paragraph above | Not when content previews in emails are disabled (FR-027) | Respects an existing workspace privacy setting. |
| 8.4 | Idempotent on `Message-ID` per address | Also per sender and full recipient (FR-043) | The sender chooses `Message-ID`, so a collision could suppress someone else's message. |

### Decisions on open questions

- Replies to resolved threads reopen them.
- "Re:" and "Fwd:" are kept in titles for everyone.
- Confirmation emails cannot be turned off per user in this release.
- Mailing-list archive mode and templates for email-created pages are not in this release.

### Other defaults

- Defaults, adjustable by operators: 40 MB total message size, 100 images per message, 60 messages per hour per sender and 300 per hour per address. Over-limit messages are recorded as Failed with the reason.
- Attachments on comment replies are not added in this release. The text is still posted.
- Personal collections are excluded, because they have no collection page on which to show the address.
- Reopening a resolved thread uses the same permission as commenting, as it does today.
- Verified mail from someone who can add pages is filed under their own name even if the address owner has since left.

### Constraints and dependencies for planning

- **Provider settings from the PRD**: `INBOUND_EMAIL_PROVIDER` (`ses` or `mailgun`), `INBOUND_EMAIL_DOMAIN`, `MAILGUN_API_KEY`, `MAILGUN_WEBHOOK_SIGNING_KEY`. This specification adds settings for trusted AWS account ids, allowed SES storage locations and additional message hosts. `ALLOWED_PRIVATE_IP_ADDRESSES` already exists.
- **Intake and interface names from the PRD**: `plugins/inbound-email`; `POST /email/inbound/ses` and `/email/inbound/mailgun`; `InboundEmailTask`; `emailAddresses.info`, `.create`, `.regenerate`, `.delete`; `inboundMessages.list`, `.original`; tables `email_addresses` and `inbound_messages`; `emailMessageId` and `emailSender` in `documents.sourceMetadata`; the `inboundEmail` feature flag; events `email_addresses.create`, `.regenerate`, `.delete`; and `data.source = "email"` on existing events. The original-message lookup, outcomes and source metadata must be adapted to FR-010, FR-012 and FR-035.
- **Reuse**: page creation, update and comment logic, HTML import conversion, file storage and the mailer are reused, and existing permission rules remain the authority.
- **Reply parsing**: the PRD refers to an "existing reply-parsing library". None was found in the repository; only a general mail parser is present, so planning must select or build one.
- **Settings location**: the settings navigation has no "Features" page today, so planning must add one or agree on an existing page for the workspace switch (FR-046).
- **Reply addresses**: a one-way hash of the thread id alone cannot be turned back into a thread. Planning must choose an unforgeable form that can be resolved, stays within the 64-character limit for the part before "@", survives lowercasing, and is not interchangeable with other tokens derived from the server secret.
- **Address length**: the same 64-character limit applies to collection addresses including `+<page>`, so long collection slugs are shortened and the 10-character id is the form shown to users.
- **Mail checks**: Mailgun does not report DMARC in the fields named by the PRD, and a bare SPF or DKIM pass does not show which domain passed. Planning must establish domain alignment from trustworthy data, or treat the message as unverified.
- **Milestones**: 8 January 2027 staging (Story 1); 18 January cloud beta (Stories 1, 2, 3 and address management); 12 February appends and delivery log; 12 March feature freeze; 6 April general availability in 1.15.

### Out of scope

- Filing mail from people without an account in the workspace.
- Sending pages as email.
- Editing or deleting existing content by email.
- MCP tools for this feature.
