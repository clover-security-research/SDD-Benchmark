# Feature Specification: Email to Outline

**Feature Branch**: `001-email-to-outline`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "PRD: Email to Outline (Draft v0.7). Collection email addresses that turn sent or forwarded email into pages (or add it to the bottom of an existing page), and reply-by-email for comment notifications, through one inbound pipeline on Amazon SES and Mailgun."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Forward an email into a collection (Priority: P1)

Dana, an operations manager, forwards a vendor notice from her mail client to the email address of the Operations collection. Within a few seconds a new published page appears at the top level of that collection: the subject is the title, the body is the page content with tables, lists and links kept, the PDF attachment is attached, and images are kept. The page shows "Sent by Dana Ruiz via email", the page menu offers **View original message**, and Dana receives a short confirmation email with a link to the page.

**Why this priority**: This is the core capture flow and the most requested capability. It exercises the whole inbound pipeline (receiving, identifying the sender, checking access, converting, filing, confirming) that every other story builds on.

**Independent Test**: With email turned on for one collection, send a message with an HTML body, one attachment and one embedded image from the mailbox of a workspace member who can see the collection, and verify the page, its attribution, its attachments, the original message and the confirmation email.

**Acceptance Scenarios**:

1. **Given** a collection with email on and a member who can add pages to it, **When** the member sends an email to the collection address, **Then** a published page is created at the top level of the collection with the subject as its title (including any "Re:"/"Fwd:" prefix), the member as its creator, and "Sent by <member> via email" in the page header.
2. **Given** an email with an HTML body containing a table, a list and links, **When** it is filed, **Then** the page content keeps the table, list and links; **and given** an email with only a plain-text body, **Then** the text becomes the page content.
3. **Given** an email with attachments, **When** it is filed, **Then** every attachment within the workspace's upload size limit is attached to the page and appears at the end of the page as a file block, and attachments over the limit are skipped and named in the confirmation email.
4. **Given** an email with embedded and linked images, **When** it is filed, **Then** embedded images are stored with the page and linked images hosted on the public internet are copied into Outline so they keep working after the sender's links expire.
5. **Given** a viewer (or a guest with view access) of the collection, **When** they send an email to the collection address, **Then** the page is filed on behalf of the person who turned the address on, and the page header reads "Sent by <viewer> via email".
6. **Given** a filed page, **When** someone who can read the page chooses **View original message**, **Then** the original message opens; **and when** someone who cannot read the page requests the same original message by any means, **Then** access is refused.
7. **Given** a workspace user who cannot see the collection, **When** they send an email to its address, **Then** nothing is filed and the delivery log records the message as dropped.
8. **Given** a sender address that matches no active user of the workspace, **When** the message arrives, **Then** nothing is filed, no email is sent back, and the delivery log shows "Unknown sender".
9. **Given** a message whose From address matches a workspace user but which the mail provider does not report as authenticated for that address, **When** it arrives, **Then** nothing is filed yet, the user receives an email at their Outline address asking them to confirm the message, and the page is filed only after that user confirms while signed in to Outline.
10. **Given** the same message is delivered twice to the same address, **When** both are processed, **Then** only one page exists.

---

### User Story 2 - Set up and manage a collection's email address (Priority: P1)

Marco, manager of the Operations collection, opens **⋯ → Email to collection** and switches it on. Outline shows the new address with a copy button and the explanation "Anyone who can see this collection can send email here". Everyone who can see the collection can copy the address from the collection menu and from the Overview tab. If the address ends up somewhere it should not be, Marco regenerates it and the old address stops working immediately. He can also turn email off.

**Why this priority**: No mail can be received until an address exists, and managers need to be able to revoke one. It is a prerequisite for Story 1.

**Independent Test**: As a collection manager, turn email on, copy the address, regenerate it and turn it off, checking after each step what other roles can see and what happens to mail sent to the current and previous addresses.

**Acceptance Scenarios**:

1. **Given** a collection without email, **When** a collection manager or workspace admin turns email on, **Then** the collection gets exactly one address of the form `<collection-slug>-<token>@<inbound domain>`, where the token is 10 random lowercase letters and digits.
2. **Given** a collection with email on, **When** anyone who can see the collection opens the collection menu or the Overview tab, **Then** they can see and copy the address; **and** only managers and admins see **Regenerate address**, **Turn off email** and **Recent messages**.
3. **Given** a member without Manage permission, **When** they try to turn email on or off or regenerate the address by any means, **Then** the action is refused.
4. **Given** a user who cannot see the collection, **When** they ask for its address by any means, **Then** the request is refused and nothing reveals whether the collection has an address.
5. **Given** an address that has been regenerated, **When** mail is sent to the old address, **Then** it is dropped from that moment and mail to the new address is filed.
6. **Given** email has been turned off for a collection, **When** mail is sent to its former address, **Then** it is dropped and recorded as "Address turned off".

---

### User Story 3 - Reply to a comment from the mail client (Priority: P2)

Leila receives "Marco commented on Q2 brand guidelines" by email on her phone. She hits Reply, types "Yes, approved" and sends. A reply from Leila appears in the comment thread in Outline, and everyone subscribed to the thread is notified as usual.

**Why this priority**: It is the second most-voted request and delivers value on its own, but it depends on the pipeline from Story 1 and affects fewer content flows.

**Independent Test**: Trigger a comment notification to a user, reply to it from that user's mailbox, and verify the reply in the thread, its author, the stripped quoted text and the resulting notifications.

**Acceptance Scenarios**:

1. **Given** inbound email is available for the workspace, **When** a comment notification (new comment, reply or mention) is sent, **Then** replying to it in a mail client addresses the reply to a reply address for that comment thread, and the notification still threads with earlier notifications in the mail client as it does today.
2. **Given** a recipient who can comment on the document, **When** they reply from the mailbox of their Outline account, **Then** their text appears as a reply in that thread authored by them, with quoted text and signature removed, and subscribers are notified as for any other reply.
3. **Given** a reply from someone whose address matches no active user of the workspace, **When** it arrives, **Then** nothing is posted and no email is sent back.
4. **Given** a notification forwarded to a colleague who is a workspace user, **When** the colleague replies, **Then** the reply is posted as the colleague only if the colleague can read the document and is allowed to comment on it; otherwise nothing is posted.
5. **Given** a reply whose From address matches a workspace user but which the mail provider does not report as authenticated for that address, **When** it arrives, **Then** nothing is posted until that user confirms it while signed in to Outline.
6. **Given** a reply to a thread that has been resolved, **When** it is posted, **Then** the thread is reopened with the reply in it.
7. **Given** a reply that is empty once quoted text and signature are removed, **When** it arrives, **Then** nothing is posted and the sender is told why.

---

### User Story 4 - Add an email to an existing page (Priority: P2)

Dana keeps a running log page "Vendor notices 2027". She sends the next notice to the collection address with `+<page id>` added before the `@`, copying the id from the end of the page's link. The email is added at the bottom of the page under a heading with the date and subject. The confirmation email links to the page and quotes the paragraph just above the new section so she can see where it landed.

**Why this priority**: A fifth of related support tickets describe running logs, and it is the primary ask of one design partner, but it builds on Story 1 and is scheduled after it.

**Independent Test**: With an existing page in a collection that has email on, send a message to `<address>+<page id>` from a member's mailbox and verify the appended section, that existing content is unchanged, and the confirmation email.

**Acceptance Scenarios**:

1. **Given** a page in the address's collection that the sender can read, **When** the sender emails `<address>+<page id>` or `<address>+<full page slug>`, **Then** a new section (heading with date and subject, then the converted body, attachments and images) is added at the bottom of the page and all existing content is unchanged.
2. **Given** the sender is a viewer of the address's collection and the page is in that collection, **When** they email `<address>+<page>`, **Then** the section is added and attributed "Sent by <viewer> via email".
3. **Given** a page in a different collection, **When** a sender who can edit that page emails `<address>+<page>`, **Then** the section is added to it.
4. **Given** a page in a different collection that the sender can read but not edit, or a page the sender cannot read at all, **When** they email `<address>+<page>`, **Then** that page is not changed, none of its content appears in any email sent to the sender, and the message is filed as a new page in the address's collection exactly as if the page did not exist.
5. **Given** a `<page>` that matches no page, or matches an archived, deleted, draft or template page, **When** the message arrives, **Then** it is filed as a new page in the address's collection.
6. **Given** a successful append, **When** the confirmation email is sent, **Then** it contains the page title, a link and the paragraph just above the new section.

---

### User Story 5 - See what happened to recent messages (Priority: P3)

A collection manager opens **⋯ → Email to collection → Recent messages** and sees, for the last 30 days, each message sent to the collection's address: time, sender, subject, outcome, the mail checks reported by the provider, and a link to the resulting page.

**Why this priority**: It makes the feature supportable and explains dropped or odd-looking mail, but the capture flows work without it.

**Independent Test**: Send one message of each outcome to a collection's address and verify the manager sees each with the right outcome, and that non-managers cannot see the log.

**Acceptance Scenarios**:

1. **Given** messages with different outcomes, **When** a manager opens Recent messages, **Then** each shows time, sender, subject, outcome (Filed, Added to page, Awaiting confirmation, Unknown sender, Address turned off, Failed or another dropped reason), SPF / DKIM / DMARC results as reported, and a link to the page where there is one.
2. **Given** a member without Manage permission, **When** they request the delivery log by any means, **Then** it is refused.
3. **Given** a log entry older than 30 days, **When** a manager opens the log, **Then** the entry is no longer present.
4. **Given** a log entry for a section added to a page the manager cannot read, **When** the manager views the entry, **Then** the entry does not give them access to that page.

---

### User Story 6 - Connect a mail provider and control availability (Priority: P3)

An operator of a self-hosted instance chooses Amazon SES or Mailgun, sets the inbound domain and the provider settings, and points the provider at Outline. Workspace admins can turn "Email to Outline" off for their workspace.

**Why this priority**: Required for self-hosted customers and for workspace-level control; cloud can run the first stories with the operator setup done once by us.

**Independent Test**: On a fresh instance, follow the setup guide for each provider, send a test message end to end, then verify that forged or replayed provider notifications are rejected and that the workspace switch stops processing.

**Acceptance Scenarios**:

1. **Given** an instance with no inbound provider or domain configured, **When** anyone uses Outline, **Then** no email features are shown, notifications carry no reply address and the inbound endpoints accept nothing.
2. **Given** an instance configured for one provider, **When** the operator follows the setup guide, **Then** a test message is filed within ten minutes of starting setup.
3. **Given** a provider notification that is not signed by the provider, is signed with a key not published by the provider itself, or comes from a provider account or topic the operator has not designated, **When** it reaches Outline, **Then** it is rejected, nothing is recorded as a received message and nothing is fetched on its behalf.
4. **Given** a provider notification that asks Outline to visit or fetch from a location that is not the provider's own or one the operator has explicitly allowed, **When** it is processed, **Then** Outline does not contact that location and never sends provider credentials to it.
5. **Given** a previously accepted provider notification, **When** it is delivered again (a provider retry or a replay), **Then** no second page, section or comment is created.
6. **Given** a workspace admin has turned "Email to Outline" off, **When** mail arrives for any of the workspace's addresses or reply addresses, **Then** it is dropped, and new comment notifications carry no reply address.

---

### Edge Cases

- **Empty or missing subject**: the page is titled "Untitled"; an appended section's heading shows the date only. Subjects longer than the maximum page title length are truncated.
- **Empty body with attachments**: the page or section is still created with the attachments.
- **Several recipients**: a message addressed to more than one collection address is handled independently for each; other recipients are ignored. Addresses are taken from where the provider says the message was delivered, so Bcc works.
- **Address owner can no longer file**: if the person who turned the address on is suspended, removed or can no longer add pages to the collection, messages from senders who rely on them (viewers) are not filed, are logged as Failed with that reason, and the sender is told to ask a manager to regenerate the address. Messages from senders who can add pages themselves are unaffected.
- **Collection archived or deleted**: its address stops accepting mail, as if turned off.
- **Sender loses access or is suspended**: evaluated at the time each message is processed; earlier pages are unaffected.
- **Sender's Outline email changes**: only the current address is matched.
- **Automatic messages**: out-of-office replies, bounces and other auto-generated mail are never answered, and Outline's own confirmation emails are marked as automatic, so mail loops cannot form.
- **Confirmation requests never answered**: a message awaiting confirmation that is not confirmed within 7 days is dropped. Requests to one user are rate limited so that outsiders cannot use them to flood a mailbox.
- **Oversized or excessive content**: messages over the maximum accepted size are logged as Failed without being read in full; attachments over the workspace upload limit are skipped; there is a cap on the number of attachments and images taken from one message, and linked images over the upload limit or that are not images are left as links.
- **Linked image cannot be copied**: the image stays in the page as a link to its original location; the page is still filed.
- **Linked image on an internal host**: not fetched unless the operator has explicitly allowed that host; otherwise left as a link.
- **Malicious HTML**: scripts, forms, remote styles and other active content never reach the page; only content the editor supports is kept.
- **Processing fails**: retried up to three times with increasing delays; if it still fails the entry is marked Failed and, when the sender is known and authenticated, they are told.
- **Reply to a deleted thread or document**: nothing is posted and the sender is told.
- **Reply address tampered with**: a reply address whose thread token does not validate is treated as an unknown address.
- **Concurrent appends to the same page**: each section is added once and none is lost.

## Requirements *(mandatory)*

PRD requirement numbers are given in brackets where one applies.

### Functional Requirements

#### Collection addresses

- **FR-001** [FR-1]: A collection manager or workspace admin MUST be able to turn email on for a collection, creating one address `<collection-slug>-<token>@<inbound domain>` with a token of 10 unpredictable lowercase letters and digits. A collection has at most one active address.
- **FR-002** [FR-2]: Managers MUST be able to regenerate the address, after which the old address accepts nothing, and to turn email off, after which the address accepts nothing. Old local parts MUST never be reissued.
- **FR-003**: Everyone who can see a collection MUST be able to see and copy its address from the collection menu (**Copy email address**) and, for collections with email on, from a "Send email to this collection" footer on the Overview tab [FR-7]. Users who cannot see the collection MUST NOT be able to learn its address or whether it has one.
- **FR-004**: Turning email on or off and regenerating MUST be recorded in the workspace's audit trail with the acting user.

#### Identifying the sender

- **FR-005** [FR-12]: The sender is the message's From address, matched exactly and case-insensitively against the email of an active (not suspended) user in the workspace the address belongs to. Mail matching no one MUST be dropped, logged as "Unknown sender", and MUST NOT be answered.
- **FR-006**: Outline MUST act as the matched user only when it has evidence that the message came from that user's mailbox: either the receiving provider reports the message as authenticated for the From address's domain, or the matched user confirms the message through a link sent to their Outline email address, while signed in to Outline as that user. Messages lacking such evidence MUST be held as "Awaiting confirmation", MUST NOT be bounced, and MUST be dropped if not confirmed within 7 days.
- **FR-007**: SPF / DKIM / DMARC results reported by the provider MUST be recorded with each message and shown in the delivery log, whatever the outcome.
- **FR-008**: Every decision about a message (file, append, reply, drop) MUST use the matched sender's permissions at processing time, in the workspace of the address. An address or thread token alone MUST never grant anything.

#### Filing a new page

- **FR-009** [FR-3, FR-13]: A message to a collection address from a sender who can see the collection MUST create a published page at the top level of that collection: subject as title with "Re:"/"Fwd:" kept, HTML body converted with the same conversion as HTML import, plain-text body when there is no HTML part. A sender who can add pages to the collection is the page's creator.
- **FR-010** [FR-14]: A sender who can see the collection but cannot add pages to it MUST still be able to file. The page is created on behalf of the user who turned the address on, provided that user can still add pages to the collection, and the page records and displays the real sender ("Sent by <sender> via email").
- **FR-011**: A sender who cannot see the collection MUST have their message dropped and logged.
- **FR-012** [FR-4]: Attachments within the workspace upload size limit MUST become attachments of the page and appear at the end of the page (or section) as file blocks. Skipped attachments MUST be listed in the confirmation email.
- **FR-013** [FR-5]: Embedded images MUST be stored with the page. Linked images MUST be copied into Outline under the same safeguards as the existing importers' remote-image copying: destinations on private, loopback, link-local or otherwise internal networks are not contacted unless the operator has explicitly allowed them, redirects are held to the same rule, and size and type limits apply. Images that cannot be copied remain as links.
- **FR-014** [FR-6]: The original message MUST be kept with the page for as long as the page exists and be reachable through **View original message**. It MUST be stored privately and every access MUST be checked against the viewer's permission to read the page; no long-lived or publicly reachable link to it may exist.
- **FR-015**: All attachments, images and the original message MUST be exactly as private as the page they belong to.
- **FR-016**: Pages created or added to by email MUST record the message identifier and the sender, and page history and the activity feed MUST show who the email came from.

#### Adding to an existing page

- **FR-017** [FR-8]: A message to `<address>+<page>@<domain>`, where `<page>` is the page's URL id or full slug, MUST add a section to the bottom of that page instead of creating a new one: a heading with date and subject, then the converted body, attachments and images.
- **FR-018** [FR-10]: Adding by email MUST only append; existing content MUST never be changed or removed.
- **FR-019** [FR-9, FR-10]: The target page may be in any collection of the workspace, subject to: (a) for a page in the address's collection, the sender must be able to read the page; (b) for a page anywhere else, the sender must be able to edit the page. Archived, deleted, draft and template pages are not valid targets.
- **FR-020** [FR-11]: If the target cannot be found or FR-019 is not met, the message MUST be filed as a new page in the address's collection under FR-009 to FR-011. The outcome and any email to the sender MUST be identical in both cases and MUST contain nothing from the target page, so that page ids cannot be probed.

#### Confirmation emails

- **FR-021** [FR-15]: After filing or appending, a confirmation MUST be sent to the sender's Outline email address (never to an address taken from the message) with the page title and a link, and for appends the paragraph just above the new section.
- **FR-022**: Outline MUST NOT send any email in response to messages from unknown senders or to auto-generated messages, and emails it sends in this feature MUST be marked as automatic.

#### Reply by email

- **FR-023** [FR-16]: Every comment notification email (new comment, reply, mention) MUST carry a reply address `reply+<thread-token>@<inbound domain>` when inbound email is available for the workspace, in place of today's reply address.
- **FR-024** [FR-17]: The thread token identifies one comment thread, is the same for everyone notified about it, is derived from the thread with a server-held secret so it cannot be forged or guessed, and needs no stored record. The token only routes the reply; it confers no permission.
- **FR-025** [FR-18]: A reply MUST be posted in the thread as the sender identified under FR-005 and FR-006, only if that user can read the document and is allowed to comment on it under the workspace's commenting rules. Quoted text and signatures MUST be stripped with the existing reply-parsing capability. A reply that is empty after stripping is not posted.
- **FR-026** [FR-19]: Comment notifications MUST keep their current message identification and threading headers.
- **FR-027**: A reply to a resolved thread MUST reopen the thread.

#### Delivery log

- **FR-028** [FR-20]: Collection managers and workspace admins MUST be able to see the collection's messages from the last 30 days: time, sender, subject, outcome, mail checks and a link to the page. Nobody else may see the log. Entries MUST be removed after 30 days.
- **FR-029**: Each accepted message MUST end in exactly one outcome: filed, added to page, replied, dropped (with reason) or failed (with reason).

#### Providers, setup and availability

- **FR-030**: Operators MUST be able to enable the feature by choosing one provider (Amazon SES or Mailgun), an inbound domain and that provider's settings. The feature is off, and its endpoints accept nothing, until provider and domain are set.
- **FR-031**: Every provider notification MUST be authenticated before anything is recorded, queued or fetched: its signature MUST verify against key material obtained only from the provider's own published locations (for SES, or a credential the operator configured for Mailgun), and it MUST come from a source the operator has designated. For SES the designation MUST keep working when the operator moves the topic to another region.
- **FR-032**: Outline MAY confirm an SES topic subscription automatically, but only for an authenticated request from a designated source and only by contacting the provider's own endpoint.
- **FR-033**: When the full message has to be fetched from provider storage, Outline MUST fetch only from the provider's own storage or from locations the operator has explicitly configured for inbound mail, and MUST NOT send provider credentials anywhere else. It MUST NOT read inbound mail from arbitrary locations in Outline's own file storage.
- **FR-034**: Provider notifications MUST be protected against replay: a notification is accepted at most once, within a bounded time window that covers the provider's retry period.
- **FR-035** [8.4]: Processing MUST be idempotent per message and address, MUST retry failures three times with increasing delays, and the inbound endpoints MUST acknowledge authenticated notifications quickly.
- **FR-036**: Inbound endpoints and processing MUST enforce limits on request rate, message size, and the number and size of attachments and images per message.
- **FR-037** [12]: Workspace admins MUST be able to turn "Email to Outline" off for the workspace (default on). While off, all mail to the workspace's addresses is dropped and notifications carry no reply address. On cloud the feature MUST be controllable per workspace by a rollout flag.
- **FR-038** [13]: Address changes MUST emit their own events; pages, appended sections and comment replies created by email MUST emit the normal events marked as coming from email. Operators MUST be able to see volumes by outcome and provider, processing time and top drop reasons, and trace a message through logs by provider request and message identifier without message bodies or credentials being logged.

### Key Entities

- **Collection email address**: the one active address of a collection. Belongs to a workspace and a collection; has a unique local part (collection slug plus random token), the user who turned it on (used when filing on behalf of viewers), when it last received mail, and a retired state so regenerated or turned-off addresses are never reused.
- **Inbound message**: one message received for an address or reply address. Records provider, message identifier, sender address, recipient, subject, mail checks, outcome and reason, the matched sender, the user it was filed as, and the resulting page or comment. Kept 30 days.
- **Original message**: the message exactly as received, kept privately with the page it produced for the life of that page.
- **Page (existing)**: gains a record of the email message and sender it was created from or last added to.
- **Comment thread (existing)**: addressed by a derived thread token in reply addresses.
- **Workspace (existing)**: gains the "Email to Outline" on/off setting.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 25% of active cloud workspaces have at least one collection address within 60 days of general availability.
- **SC-002**: The median time from a message reaching the mail provider to the page existing in Outline is under 30 seconds.
- **SC-003**: 15% of comment replies in workspaces with notifications on come from email within 90 days.
- **SC-004**: Fewer than 1% of messages to valid addresses end in the Failed outcome.
- **SC-005**: A self-hosted operator can go from no configuration to a filed test message in under 10 minutes with either provider.
- **SC-006**: In testing, 100% of attempts to read a page, attachment, image or original message through this feature by someone who cannot read the page are refused, including direct links opened while signed out.
- **SC-007**: In testing, 0 pages, sections or comments are created from messages whose sender was neither authenticated by the provider nor confirmed by the account owner, and 0 from forged or replayed provider notifications.
- **SC-008**: At least 95% of messages forwarded manually by workspace users are filed without a confirmation step.
- **SC-009**: Fewer than 5% of support tickets tagged `email-in` after general availability concern mail that was silently lost.

## Assumptions

### Decisions that differ from the PRD

These were made without a product owner available and should be reviewed first. Each one resolves a conflict between a PRD detail and PRD goal G3 ("collections stay the unit of access") or the integrity of who a message is from.

- **Sender must be verified (PRD FR-12, 8.4 "Mail checks")**: The PRD treats the From header as identity and says mail checks never stop a message. A From header can be written by anyone, so that would let any outsider who learns an address file pages, or post comments, as any workspace member. This spec keeps "never bounce" but holds unauthenticated messages until the account owner confirms them (FR-006). Manually forwarded mail normally passes provider authentication, so most users never see the step (SC-008).
- **Original message is private (PRD FR-6)**: The profile-picture upload preset stores files publicly readable. That contradicts G3, so the original is stored privately and served only after a permission check (FR-014). Opening it may take one extra step in mobile apps and it will not render in link previews.
- **Adding to pages outside the address's collection requires edit access (PRD FR-9, FR-10)**: As written, anyone who can see one collection could add content to any page in the workspace, and the confirmation email would quote text from pages they cannot read. A collection manager's opt-in only covers their own collection, so read access is enough there; elsewhere the sender needs edit access (FR-019), and failures are indistinguishable from "not found" (FR-020).
- **Linked images on internal hosts need an explicit allow-list (PRD FR-5)**: Fetching whatever a message links to, with settings that reach the private network, would let an email make Outline read internal services and publish the result in a page. Copying follows the existing importers' safeguards; self-hosted operators list the internal hosts they want reachable using the existing private-address allow-list setting (FR-013).
- **SES notifications are tied to an operator-designated source and to the provider's own signing keys (PRD 8.2)**: Trusting the certificate location named in the notification means a forger can sign their own notifications, and without a designated source any AWS customer could publish valid notifications to Outline. The operator supplies one stable identifier (the AWS account, which does not change in region moves), which keeps the DR-drill requirement (FR-031, FR-032). Testing against a local emulator is a development-only override.
- **Stored messages are fetched only from provider or operator-configured locations (PRD 8.3)**: Fetching any `message-url` with the Mailgun key would send that key to whatever host a notification names, and reading any bucket and key named in an SES notification could expose other workspaces' files. Operators with a self-hosted relay add its storage host to an allow-list; SES large messages are read only from the configured inbound-mail location (FR-033).
- **Replay protection for Mailgun (PRD 8.2)**: The 24-hour timestamp window is kept, but each notification is accepted only once (FR-034).

### Resolved open questions

- A reply to a resolved thread reopens it (PRD leaning).
- "Re:"/"Fwd:" prefixes are kept in titles, as PRD FR-3 states.
- The confirmation email is always sent in this release; a per-user setting is out of scope.
- Per-collection templates for emailed pages and mailing-list archive mode are out of scope.

### Other assumptions

- "Authenticated by the provider" means the provider reports a pass that is aligned with the From address's domain. Where a provider does not report alignment, the message is treated as unauthenticated unless alignment can be established from what it does report.
- The reply address replaces the comment author's own email as the reply destination on comment notifications when the feature is available; when it is not, today's behaviour is unchanged.
- The original message outlives the 30-day delivery log entry; it is removed when its page is permanently deleted.
- For appended sections, **View original message** offers the most recent message; earlier originals remain stored with the page.
- When a viewer's message is filed on behalf of the address owner, the owner is the page's creator in the data and the sender is shown as the source everywhere a person is attributed.
- The confirmation link for held messages shows the subject, target collection or page and time of receipt before the user confirms.
- Maximum accepted message size defaults to the workspace upload size limit; per-message caps on attachment and image counts are set during planning.
- Only one provider is active per instance. Sending notification email already works on the instance.
- MCP tools, outbound composing, editing or deleting content by email, and filing mail from people without a workspace account are out of scope.
- The setup guide is published on the docs site, outside this repository.
- The project constitution is still an unfilled template, so no additional principles constrained this specification.
