# Feature Specification: Email to Outline

**Feature Branch**: `001-email-to-outline`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Email to Outline' (Draft v0.7, 2 December 2026): collection email addresses that turn sent or forwarded email into new pages or append it to an existing page (`+<page>`), reply-by-email for comment notifications, a delivery log for collection managers, and one inbound pipeline using Amazon SES or Mailgun, for cloud and self-hosted installs."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Forward an email into a collection as a new page (Priority: P1)

Dana, an operations manager, forwards a vendor notice from her usual mail client to the Operations collection's email address. A few seconds later a new, published page appears at the top level of the Operations collection. Its title is the email subject, its body is the email content with tables, lists, links and images kept, and the PDF attachment is attached to the page. The page shows "Sent by Dana Ruiz via email" and offers **View original message**. Dana receives a short confirmation email with a link to the page.

**Why this priority**: Capturing email into the knowledge base without switching apps is the core value of the feature and the most-requested capability. Every other story builds on the same inbound pipeline, sender matching and address resolution.

**Independent Test**: With one collection that has email turned on, send a message with an HTML body, an inline image, a linked image and a PDF attachment from a workspace member's address. Verify the page, its content, its attachments, its attribution, the original message and the confirmation email.

**Acceptance Scenarios**:

1. **Given** a collection with email turned on and a sender whose `From` address matches (case-insensitively) an active member who can add pages to that collection, **When** the sender emails the collection address, **Then** a published page is created at the top level of the collection, its creator is the sender, its title is the subject exactly as sent (including "Re:" / "Fwd:"), and the page shows "Sent by <sender name> via email".
2. **Given** a message with an HTML part, **When** it is filed, **Then** the body is converted the same way Outline's HTML import converts HTML, keeping headings, lists, tables and links; **Given** a message with only a plain-text part, **Then** the plain text becomes the page body.
3. **Given** a message with file attachments within the workspace's upload size limit, **When** it is filed, **Then** each attachment is stored as an attachment of the page and inserted as a file block at the end of the page; attachments over the limit are skipped and listed in the confirmation email.
4. **Given** a message with embedded (`cid:`) images and images linked from public internet hosts, **When** it is filed, **Then** both kinds of image are stored in Outline as attachments of the page and the page shows the stored copies, not the sender's links.
5. **Given** a filed page, **When** a person who can read the page chooses **View original message**, **Then** they receive the original message exactly as received; **When** a person who cannot read the page requests the same original, **Then** it is refused and no content is revealed.
6. **Given** a filed page, **When** processing completes, **Then** the sender receives a confirmation at their Outline account email address containing the page title and a link to the page.
7. **Given** a message that fails SPF, DKIM or DMARC (for example, forwarded through a Google Group or an Exchange transport rule), **When** it arrives, **Then** it is never bounced or discarded because of the failed checks; it is handled as described in FR-024 and the check results are recorded in the delivery log.

---

### User Story 2 - Turn on, share, regenerate and turn off a collection address (Priority: P1)

Marco, manager of the Operations collection, opens **⋯ → Email to collection** and switches email on. Outline shows the address with a copy button and the explanation "Anyone who can see this collection can send email here." Everyone who can see the collection can copy the address from the collection menu and from a footer on the collection's Overview tab. If the address leaks, Marco regenerates it and the old address stops working immediately. He can also turn email off.

**Why this priority**: Without an address there is nothing to send to; this is a prerequisite for Story 1 and is part of the cloud beta.

**Independent Test**: As a collection manager, turn email on, copy the address, regenerate it, and turn it off; as a viewer, verify the address is visible but management actions are not; send mail to the old and new addresses and verify only the current address is accepted.

**Acceptance Scenarios**:

1. **Given** a user with Manage permission on a collection (or a workspace admin), **When** they turn email on, **Then** the collection gets exactly one address of the form `<collection-slug>-<token>@<inbound domain>`, where the token is 10 random lowercase letters and digits.
2. **Given** a collection with email on, **When** any user who can read the collection opens the collection menu or the Overview tab, **Then** they can see and copy the address; **When** a user who cannot read the collection asks for the address, **Then** it is not revealed.
3. **Given** a member with edit access, a viewer or a guest, **When** they look at the collection menu, **Then** they do not see **Regenerate address**, **Turn off email** or the delivery log, and attempts to perform these actions are refused.
4. **Given** an address that has been regenerated, **When** mail arrives at the old address, **Then** it is dropped and logged as "Address turned off"; mail to the new address is processed.
5. **Given** a collection whose email has been turned off, **When** mail arrives at its last address, **Then** it is dropped and logged as "Address turned off", and the Overview footer and copy action no longer appear.
6. **Given** a workspace where an admin has turned off **Settings → Features → Email to Outline**, **When** mail arrives for any of the workspace's addresses, **Then** it is dropped, and collection menus no longer offer email.

---

### User Story 3 - Reply to a comment notification by email (Priority: P1)

Leila receives "Marco commented on Q2 brand guidelines" by email. She taps Reply on her phone, types "Yes, approved" and sends. Her reply appears in the comment thread in Outline as a reply from Leila, without the quoted notification or her signature, and everyone subscribed to the thread is notified as usual.

**Why this priority**: It is one of the two most-voted requests, is part of the cloud beta, and is independent of collection addresses.

**Independent Test**: Trigger a comment notification for a user, reply to it from that user's address with quoted text and a signature, and verify the reply in the thread, the stripped content, the author, and the downstream notifications.

**Acceptance Scenarios**:

1. **Given** email-in is available for the workspace, **When** any comment notification email is sent (new comment, reply, mention), **Then** its reply address is `reply+<thread-token>@<inbound domain>`, and its existing threading headers are unchanged.
2. **Given** a reply from an address that matches an active workspace user who can read the document and comment on it, **When** the reply arrives, **Then** a reply comment authored by that user is added to the thread, with quoted text and signature removed, and subscribers are notified as they would be for a reply written in Outline.
3. **Given** a notification forwarded to a colleague in the same workspace, **When** the colleague replies, **Then** the reply is posted as the colleague, provided the colleague can read the document and comment on it.
4. **Given** a reply from someone who cannot comment on the document (no access, commenting disabled for the workspace, or not a workspace user), **When** it arrives, **Then** no comment is created and nothing about the thread or document is revealed to the sender.
5. **Given** a reply to a thread that has been resolved, **When** it is posted, **Then** the reply is added to the thread and the thread is reopened.
6. **Given** a reply whose content is empty after quoted text and signatures are removed, **When** it arrives, **Then** no comment is created and the message is logged as dropped with reason "Empty reply".
7. **Given** a workspace with the email feature turned off, **When** comment notifications are sent, **Then** they carry no reply address, and replies to earlier reply addresses are dropped.

---

### User Story 4 - Add an email to the bottom of an existing page (Priority: P2)

Dana keeps a running page "Vendor notices 2027". She copies the 10-character id from the end of the page link and sends the next notice to `operations-k7q2m9x4tr+Xp3k9LmQ2a@in.getoutline.com`. The email is added to the bottom of the page under a heading with the date and subject. The confirmation email links to the page and quotes the paragraph just above the new section.

**Why this priority**: 21% of email-in support tickets describe a running-log page. It ships after the beta (12 February 2027 milestone) and depends on Story 1.

**Independent Test**: With a page the sender can edit, send to the collection address with `+<page url id>` and with `+<full page slug>`; verify the appended section, that earlier content is untouched, and the confirmation content. Repeat with a page the sender cannot edit and a page id that does not exist.

**Acceptance Scenarios**:

1. **Given** a page in the same workspace as the address that the sender can edit, **When** a message is sent to `<address>+<page url id>` or `<address>+<full page slug>`, **Then** a new section (a heading with the received date and subject, followed by the converted body, attachments and images) is added at the end of the page and all existing content is unchanged.
2. **Given** the target page is in a different collection of the same workspace, **When** the sender can edit that page, **Then** the message is appended there.
3. **Given** a target that does not exist, is deleted or archived, belongs to another workspace, or that the sender cannot edit, **When** the message arrives, **Then** it is filed as a new page in the address's collection exactly as in Story 1, and the confirmation does not reveal whether the target page exists or what it contains.
4. **Given** a successful append, **When** the confirmation is sent, **Then** it contains the page title, a link, and the text of the paragraph immediately above the new section.

---

### User Story 5 - Viewers and guests send email to a collection (Priority: P2)

Teachers at Pinewood have Viewer accounts and receive district newsletters worth keeping. A teacher forwards a newsletter to the collection address. The page is filed in the collection on behalf of the manager who turned on the address, and shows "Sent by <teacher> via email".

**Why this priority**: Most design-partner senders are viewers; without this, the largest audience is excluded. It depends on Stories 1 and 2.

**Independent Test**: As a viewer of a collection with email on, send a message to the address and verify the page exists in that collection, is created on behalf of the address owner, and is attributed to the viewer as sender.

**Acceptance Scenarios**:

1. **Given** a sender who can read the collection but cannot add pages to it, **When** they email the collection address, **Then** a page is created in the collection with the address owner as the acting user, the page shows "Sent by <sender> via email", and the delivery log records both the sender and the acting user.
2. **Given** the address owner has since lost the ability to add pages to the collection or has been suspended or removed, **When** a viewer's message arrives, **Then** it is not filed, the delivery log records "Failed" with reason "Address owner no longer has access", and the collection managers can fix it by regenerating the address (which makes the regenerating manager the new owner).
3. **Given** a sender who cannot read the collection, **When** they email its address, **Then** the message is dropped and logged as "Unknown sender" or "No access", and no page is created.

---

### User Story 6 - Review recent messages in the delivery log (Priority: P3)

Marco wants to know why a forwarded email did not appear. He opens **⋯ → Email to collection → Recent messages** and sees, for the last 30 days, each message's time, sender, subject, outcome, SPF / DKIM / DMARC results, and a link to the resulting page.

**Why this priority**: Supportability for managers; ships with the 12 February 2027 milestone.

**Independent Test**: Send messages that are filed, appended, from an unknown sender, to a turned-off address, and one that fails processing; verify each appears with the right outcome to a manager and is not visible to non-managers.

**Acceptance Scenarios**:

1. **Given** messages to a collection's current and previous addresses in the last 30 days, **When** a collection manager opens Recent messages, **Then** each message appears with time, sender, subject, outcome (Filed, Added to page, Unknown sender, Address turned off, Awaiting sender confirmation, No access, Failed), mail check results, and a link to the page if one was created or appended to.
2. **Given** a message appended to a page in another collection, **When** the manager follows its link, **Then** the normal page permissions apply; the log entry does not grant access to that page.
3. **Given** a log entry older than 30 days, **When** the log is viewed, **Then** the entry is no longer present.
4. **Given** a user who is not a manager of the collection, **When** they request the delivery log, **Then** it is refused.

---

### User Story 7 - Connect a mail provider on a self-hosted install (Priority: P2)

Ji-woo, a platform engineer at Corvid, connects Outline to Amazon SES (or Mailgun) by setting environment variables and following a short setup guide, in under ten minutes, without manual steps in the provider console beyond creating the receipt rule or route and the subscription.

**Why this priority**: Self-hosted customers cannot use the feature otherwise; the pipeline is shared with cloud.

**Independent Test**: On a fresh install, configure the SES path and then the Mailgun path, send a message through each, and verify a page is created; verify unconfigured installs show no email options.

**Acceptance Scenarios**:

1. **Given** an install without an inbound provider and inbound domain configured, **When** any user opens a collection menu, **Then** no email options appear and no reply addresses are added to notifications.
2. **Given** SES configured with the allowed notification topic(s), **When** the operator subscribes Outline's SES endpoint to the topic, **Then** Outline confirms the subscription automatically, and subsequent mail notifications from that topic are processed.
3. **Given** a notification from a topic that is not on the allowed list, or whose signature does not verify against a genuine provider signing certificate, **When** it arrives, **Then** it is rejected and nothing is processed or fetched.
4. **Given** Mailgun configured with an API key and webhook signing key, **When** a correctly signed notification arrives, **Then** it is processed; **When** a notification has an invalid signature, a timestamp outside the accepted window, or a signature token that was already used, **Then** it is rejected.
5. **Given** a message too large to be included inline in the provider notification, **When** it is stored by the provider (SES in the configured inbound bucket, Mailgun in its message storage or an operator-allowed storage host), **Then** Outline retrieves it and processes it normally.
6. **Given** an install on a private network whose operator has allowed specific internal hosts, **When** an email links images on those hosts, **Then** they are copied into Outline; images on internal hosts that the operator has not allowed are left as links and not fetched.

---

### Edge Cases

- **Spoofed `From` address**: A message claims to be from a workspace user but provider-reported authentication (DMARC, or aligned SPF/DKIM) does not pass. It is not filed, appended or posted immediately; it is held and the matched user is asked to confirm at their Outline email address (FR-024). Unconfirmed messages expire after 7 days.
- **Sender matches users in several workspaces**: Matching is only done within the workspace that owns the address or thread.
- **Sender's account is suspended, deleted or unconfirmed (invited but never signed in)**: Treated as "Unknown sender".
- **Message sent to several Outline addresses at once** (To and Cc): Each recipient address is processed independently, using the recipient the provider delivered for.
- **Same message delivered twice** (provider retry or task retry): Only one page, append or comment results (idempotent per address, sender and Message-ID).
- **Two different senders reuse the same Message-ID**: Both are processed; one sender cannot suppress another's message.
- **Message with no `Message-ID`**: A stable identifier is derived from the provider's delivery id so retries are still idempotent.
- **Empty subject**: The page title is "Untitled email from <sender name>".
- **Empty body with only attachments**: The page contains only the file blocks.
- **Auto-replies, bounces and mailing-list loops** (`Auto-Submitted`, `Precedence: bulk/auto_reply`, delivery status notifications, or mail sent by Outline itself): Dropped without a confirmation email so that Outline never enters a mail loop.
- **Very large messages or very many attachments**: Messages above the maximum accepted message size (default 25 MB) or with more than 50 attachments are logged as "Failed" with a clear reason; the sender gets a confirmation explaining what was skipped or why nothing was filed.
- **Linked image that fails to download, is not an image, is too large, or points to a disallowed host**: The original link is kept in the page; the rest of the message is still filed.
- **Dangerous HTML** (scripts, event handlers, `javascript:` links, tracking pixels, remote style sheets): Removed during conversion, exactly as for HTML import.
- **Original message viewed in the browser**: Always delivered as a download, never rendered as a web page by Outline.
- **Collection deleted or archived**: Its address stops accepting mail ("Address turned off").
- **Collection renamed**: The address keeps working; the slug part is not re-derived until the address is regenerated.
- **Collection slug produces an invalid or overly long local part** (non-ASCII, very long names): The slug part is transliterated to ASCII and truncated so the whole local part stays within 64 characters; an empty result uses "collection".
- **Unknown sender**: No reply is sent to the unknown address, so the feature cannot be used to discover which addresses have accounts or which collections exist.
- **Reply token for a deleted thread or document**: Dropped and logged with reason "Thread not found"; nothing is sent to the sender.
- **Processing failure** (for example the provider's message storage is temporarily unavailable): Retried three times with backoff, then logged as "Failed".

## Requirements *(mandatory)*

### Functional Requirements

#### Collection addresses

- **FR-001**: Collection managers (Manage permission on the collection) and workspace admins MUST be able to turn email on for a collection. The system MUST then give the collection exactly one active address `<collection-slug>-<token>@<inbound domain>`, where the token is 10 random lowercase letters and digits generated with a cryptographically secure random source.
- **FR-002**: Managers and admins MUST be able to regenerate the address. Regeneration MUST replace the token, MUST make the regenerating user the new address owner, and mail to the previous address MUST be dropped from that moment.
- **FR-003**: Managers and admins MUST be able to turn email off. Mail to the last address MUST then be dropped.
- **FR-004**: Every user who can read the collection MUST be able to see and copy the active address from the collection menu (**⋯ → Copy email address**) and from a "Send email to this collection" footer on the collection's Overview tab. Users who cannot read the collection MUST NOT be able to obtain it.
- **FR-005**: Only managers and admins MUST see and be allowed to use **Regenerate address**, **Turn off email** and the delivery log.
- **FR-006**: Turning email on, regenerating and turning off MUST each be recorded as an event attributed to the acting user.

#### Filing new pages

- **FR-007**: A message to an active collection address MUST create a published page at the top level of that collection.
- **FR-008**: The page title MUST be the message subject as sent, including "Re:" / "Fwd:" prefixes; an empty subject MUST produce "Untitled email from <sender name>".
- **FR-009**: When the message has an HTML part, the page content MUST be produced by the same conversion and sanitization Outline uses for HTML import; otherwise the plain-text part MUST be used.
- **FR-010**: Attachments no larger than the workspace's upload size limit MUST be stored as attachments of the page and inserted as file blocks at the end of the page. Larger attachments MUST be skipped and named in the confirmation email.
- **FR-011**: Embedded (`cid:`) images MUST be stored as attachments of the page and shown in place.
- **FR-012**: Linked images MUST be copied into Outline as attachments of the page, the same way the Markdown and Notion importers copy remote images. Copying MUST use the standard outbound protection that refuses private, loopback, link-local and cloud metadata addresses, except for the private addresses or ranges the operator has explicitly allowed for outbound requests. Requests MUST have a time limit and a size limit, only images MUST be kept, and images that cannot be copied MUST remain as their original links.
- **FR-013**: The original message MUST be stored as a private attachment of the page with exactly the same access as the page itself. It MUST only be retrievable by users who can currently read the page, through Outline's normal authorized download flow, and MUST always be delivered as a download rather than rendered inline. It MUST NOT be stored or served with public access.
- **FR-014**: Each page created or appended by email MUST record the sender and the message's identifier, and the page MUST show "Sent by <sender name> via email" and offer **View original message** to users who can read it.

#### Appending to an existing page

- **FR-015**: A message to `<address>+<page>@<inbound domain>`, where `<page>` is the page's 10-character URL id or its full URL slug, MUST append a new section to the end of that page: a heading with the received date and subject, then the converted body, images and attachments. Existing content MUST NOT be changed.
- **FR-016**: The target page MAY be in any collection of the workspace that owns the address, but MUST NOT be in another workspace, and the sender (the matched user, never the address owner) MUST have permission to edit it at the time of processing. Deleted, archived and template pages MUST NOT be targets.
- **FR-017**: When the target cannot be found or the sender cannot edit it, the message MUST be filed as a new page in the address's collection under the rules of FR-007 to FR-014 and FR-019 to FR-021. The sender-visible result MUST be the same in both cases, so the feature reveals nothing about pages the sender cannot edit.

#### Who a message is from

- **FR-018**: The sender MUST be determined from the message's `From` address, matched case-insensitively and exactly against the email address of an active (not suspended, not deleted) user in the workspace that owns the address or thread. Mail with no match MUST be dropped and logged as "Unknown sender", with no reply sent.
- **FR-019**: A sender who can add pages to the collection MUST be the creator of the page.
- **FR-020**: A sender who can read the collection but cannot add pages to it (viewers and guests with view access) MUST have their message filed in that collection with the address owner as the acting user, provided the owner can still add pages to the collection at processing time; otherwise it MUST be logged as "Failed" with reason "Address owner no longer has access". The page MUST show the actual sender per FR-014.
- **FR-021**: A sender who cannot read the collection MUST have their message dropped and logged as "No access"; no page MUST be created.
- **FR-022**: Access decisions MUST be made per message at processing time against the current permissions of the sender (and, for FR-020, the owner). Turning on email for a collection MUST NOT let anyone read a collection, page, attachment or original message they could not read before.
- **FR-023**: The system MUST record provider-reported SPF, DKIM and DMARC results for every message and show them in the delivery log.
- **FR-024**: Failed or missing mail checks MUST NEVER cause a message to be bounced or silently discarded. When the provider reports that the `From` domain is authenticated (DMARC pass, or SPF or DKIM pass aligned with the `From` domain), the message MUST be processed immediately. Otherwise the message MUST be held in an "Awaiting sender confirmation" state and the matched user MUST receive an email at their Outline account address, describing the message (subject, time, target collection or thread) with a single-use confirmation link that requires them to be signed in as that user. Confirming MUST process the message exactly as if it had passed; unconfirmed messages MUST expire after 7 days and be logged as dropped.
- **FR-025**: After filing or appending, the sender MUST receive a confirmation email at their Outline account address containing the page title, a link, any skipped attachments, and, for appends, the paragraph immediately above the new section. Confirmations MUST NOT be sent to the `From` address when it differs from the account address, and MUST NOT be sent in reply to auto-generated mail.

#### Reply by email

- **FR-026**: When email-in is available for a workspace, every comment notification email (new comment, reply, mention) MUST carry the reply address `reply+<thread-token>@<inbound domain>`. Existing Message-ID and References headers MUST be kept unchanged.
- **FR-027**: The thread token MUST identify the comment thread, MUST be derived from the thread identifier with a server-side secret so that it cannot be guessed or forged, MUST be the same for every recipient of that thread's notifications, and MUST NOT require new stored data.
- **FR-028**: A reply MUST be posted as a reply in that thread, authored by the sender matched under FR-018, only if that user can currently read the document and comment on it under the workspace's commenting settings. Otherwise it MUST be dropped without revealing anything to the sender.
- **FR-029**: Quoted text and signatures MUST be removed from replies before posting; replies that are empty afterwards MUST be dropped as "Empty reply".
- **FR-030**: A reply to a resolved thread MUST be added to the thread and reopen it.
- **FR-031**: Replies MUST trigger the same notifications, events and live updates as replies written in Outline.

#### Inbound providers and message intake

- **FR-032**: Operators MUST be able to enable the feature by choosing one provider (Amazon SES or Mailgun) and an inbound domain through configuration. Without both, the feature MUST be completely hidden and inactive.
- **FR-033**: Inbound provider endpoints MUST accept notifications without a user session, MUST verify every notification before trusting or acting on any of its contents, MUST record accepted messages and queue them for processing, and MUST respond quickly so providers do not retry unnecessarily.
- **FR-034** (SES): Notification signatures MUST be verified using a signing certificate that is fetched only over HTTPS from a genuine Amazon SNS host for the notification's region and partition (commercial, GovCloud and China partitions supported); certificate locations on any other host MUST be rejected. Notifications MUST be accepted only from topics on an operator-configured list of allowed topics; the list MAY contain several topics so that topics in multiple regions keep working during disaster-recovery moves. Subscription confirmations MUST be verified the same way and the confirmation link visited only when it is an Amazon SNS URL for an allowed topic. Operators MAY explicitly configure an alternate SNS endpoint host for local testing (for example LocalStack); this MUST be off by default.
- **FR-035** (SES): Messages too large to be included in the notification MUST be retrieved only from the operator-configured inbound mail bucket (and optional key prefix). Notifications naming any other bucket MUST be rejected; Outline's own file storage bucket MUST NEVER be used as an inbound source.
- **FR-036** (Mailgun): Every notification MUST be verified with the webhook signing key over its timestamp and token. Timestamps older than 24 hours or more than 5 minutes in the future MUST be rejected, and each signing token MUST be accepted only once.
- **FR-037** (Mailgun): Stored messages MUST be retrieved over HTTPS only from Mailgun's own message storage hosts or from hosts the operator has explicitly allowed (for example a self-hosted relay's storage). The Mailgun API key MUST be sent only to Mailgun's own hosts, never to operator-allowed or other hosts. Any other message location MUST be rejected.
- **FR-038**: Processing MUST be idempotent per recipient address, matched sender and message identifier, and MUST retry failed processing three times with backoff before recording "Failed".
- **FR-039**: The system MUST enforce a maximum accepted message size (default 25 MB) and a maximum attachment count (default 50) while reading the message, stopping as soon as a limit is exceeded rather than after reading it all.
- **FR-040**: Auto-generated mail (auto-replies, delivery status notifications, bulk/list mail flagged as automatic, and mail sent by Outline itself) MUST be dropped without any reply.

#### Delivery log

- **FR-041**: Collection managers and admins MUST be able to view, under **⋯ → Email to collection → Recent messages**, every message received for the collection's current and previous addresses in the last 30 days, with time, sender, subject, outcome (Filed, Added to page, Unknown sender, No access, Address turned off, Awaiting sender confirmation, Failed), mail check results and a link to the resulting page.
- **FR-042**: Delivery log entries and held unconfirmed messages MUST be deleted after 30 days; the stored original message attached to a page MUST follow the page's lifecycle instead.

#### Workspace control and rollout

- **FR-043**: Workspace admins MUST be able to turn the feature off under **Settings → Features → Email to Outline** (default on). While off, all mail to the workspace's addresses and reply addresses MUST be dropped, collection email options MUST be hidden, and notifications MUST carry no reply address.
- **FR-044**: On cloud, the feature MUST be available only to workspaces enabled for the inbound email rollout.
- **FR-045**: Page creation, appends and comment replies made by email MUST emit the same events as their in-app equivalents, marked as coming from email.
- **FR-046**: Every processing log line MUST include the provider's delivery id and the message identifier, and MUST NOT include message bodies, attachment contents, or provider secrets.

### Key Entities *(include if feature involves data)*

- **Collection email address**: The address that routes mail into one collection. Belongs to one workspace and one collection; has a local part (slug + token), an owner (the manager who turned it on or last regenerated it), the time mail was last received, and is either active or retired. At most one active address per collection; retired addresses are kept so mail to them can be logged as "Address turned off".
- **Inbound message**: One received message for one recipient address. Records provider, provider delivery id, message identifier, sender address, recipient, subject, mail check results, status (received, awaiting confirmation, filed, appended, replied, dropped, failed) and reason, the matched sender and acting user, the resulting page or comment, and the stored original message. Kept 30 days.
- **Sender confirmation**: A pending, single-use, expiring request for a matched user to confirm a message that did not pass authentication (FR-024).
- **Thread reply token**: A value derived from a comment thread identifier and a server secret; not stored.
- **Email source information on a page**: The sender and message identifier for pages created or appended by email, used for "Sent by … via email" and **View original message**.
- **Workspace email setting**: The admin switch that turns the feature off for a whole workspace.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 25% of active cloud workspaces have at least one collection address within 60 days of general availability.
- **SC-002**: For authenticated senders, the median time from a message reaching the mail provider to the page, append or comment being visible in Outline is under 30 seconds; 95% complete within 2 minutes.
- **SC-003**: Within 90 days, 15% of comment replies in workspaces with notifications on are made by email.
- **SC-004**: Fewer than 1% of messages to valid addresses end in the "Failed" state.
- **SC-005**: An operator can connect a provider on a self-hosted install, following the setup guide, in under 10 minutes.
- **SC-006**: 0 cases in which a user can read a page, attachment, original message or collection address through this feature that they could not read without it (verified by permission tests for every persona in the access table and by security review).
- **SC-007**: 0 messages are filed, appended or posted under a user's identity without either passing provider authentication or being confirmed by that user (verified with forged-sender tests).
- **SC-008**: 100% of forged or unverifiable provider notifications are rejected before any message content is fetched or processed.
- **SC-009**: Messages forwarded through Google Groups, Exchange transport rules or mailing lists that fail mail checks are never bounced; at least 90% of those that the sender confirms appear in Outline within 1 minute of confirmation.

## Assumptions

Decisions made where the PRD left a choice open or where a PRD statement conflicted with its own goals (in particular G3, "Collections stay the unit of access", and G5, clear attribution). Each is recorded here in place of a clarification question.

- **Original message access (PRD FR-6)**: The PRD asks for the `.eml` to be stored with the public profile-picture upload preset so it opens without a signed link. That preset makes files publicly readable, which would expose private email content to anyone with the link and contradicts G3. Decision: the original is stored privately with the page's access and served through the normal authorized download (FR-013). Mobile apps and link previews use the existing authorized download flow.
- **Copying linked images on private networks (PRD FR-5)**: The PRD asks to copy images with the same outbound settings as OIDC discovery, which may reach any private-network address. That setting suits a single operator-configured URL, but image URLs here come from arbitrary email senders, so it would let anyone who can email an address make Outline fetch internal or cloud metadata endpoints. Decision: use the standard protected outbound requests and the operator's existing allow-list of private addresses (FR-012). Corvid adds its Jira, build server and wiki hosts to that list.
- **Appending to pages elsewhere (PRD FR-9, FR-10)**: The PRD allows appending to a page "anywhere in Outline" without permission to edit it. That would let anyone with a collection address write into any page, including pages in collections they cannot see and pages in other workspaces, and would reveal page content through the confirmation's quoted paragraph. Decision: the target must be in the same workspace and editable by the sender; otherwise the message is filed as a new page with an identical response (FR-016, FR-017). Read-only running logs are supported by giving the people who maintain the log edit access to that page. Viewers who send to `+<page>` still get their message kept as a new page, so nothing is lost, as the PRD intends.
- **Sender identity and spoofing (PRD FR-12, "Mail checks")**: The PRD identifies the sender only by the `From` header and never lets mail checks stop a message. The `From` header can be set to any value by anyone, so this would let outsiders create pages and post comment replies as any workspace user, including admins, which defeats G5 and the "no help desk" non-goal. Decision: messages are never bounced because of mail checks (as Halden requires), but those without passing provider authentication are held until the matched user confirms them from their own mailbox while signed in (FR-024).
- **SES topic restriction (PRD 8.2)**: The PRD deliberately does not ask for topic identifiers and takes the signing certificate location from the message. Without these restrictions, anyone with their own AWS account could send genuinely signed notifications to the endpoint, or point to a certificate they control. Decision: only genuine Amazon SNS certificate hosts are trusted, and operators list the allowed topics, which may span several regions to support disaster-recovery moves (FR-034). LocalStack is supported through an explicit, off-by-default testing setting.
- **SES large-message bucket (PRD 8.3)**: Reading whatever bucket the notification names with Outline's file storage credentials would let a forged or misrouted notification read any object those credentials can access, including other workspaces' attachments. Decision: large messages are read only from an operator-configured inbound bucket (FR-035).
- **Mailgun message location (PRD 8.3)**: Fetching any `message-url` with the Mailgun API key attached would leak the key and allow internal-network requests. Decision: retrieval is limited to Mailgun storage hosts and operator-allowed hosts, and the API key is sent only to Mailgun (FR-037).
- **Mailgun replay window (PRD 8.2)**: The 24-hour timestamp window is kept to cover Mailgun's 8-hour retry period, but each signing token is accepted once, so a captured request cannot be replayed (FR-036).
- **Viewers filing via the address owner (PRD FR-14)**: Kept as designed. The owner's ability to add pages is rechecked for each message, and regenerating the address transfers ownership to the regenerating manager (FR-020).
- **Comment reply permission (PRD FR-18)**: "Usual commenting rules" is taken to mean that the sender must currently be able to read the document and comment on it, not only that commenting is enabled in the workspace (FR-028).
- **Idempotency scope (PRD 8.4 "Retries")**: Message identifiers are chosen by the sender, so idempotency includes the matched sender to stop one sender from suppressing another's message (FR-038).
- **Open question 1 (resolved threads)**: A reply reopens the thread, following the PRD's leaning (FR-030).
- **Open question 2 (mailing-list archive mode)**: Out of scope for this release.
- **Open question 3 ("Re:" / "Fwd:" in titles)**: Kept, as PRD FR-3 states (FR-008).
- **Open question 4 (optional confirmation emails)**: Confirmations are always sent in this release; a per-user setting may follow.
- **Open question 5 (per-collection templates)**: Out of scope for this release.
- **Limits**: Maximum accepted message size 25 MB and at most 50 attachments, matching common provider limits; individual attachments follow the workspace upload limit.
- **Address local part**: Collection slugs are transliterated to ASCII and truncated so the full local part fits the 64-character email limit.
- **Unconfirmed users**: Invited users who have never signed in are treated as unknown senders.
- **Out of scope**: Outbound composing, editing or deleting content by email, mail from people without a workspace account, MCP tools, and per-collection templates.
- **Dependencies**: An existing inbound mail provider account (Amazon SES receiving or Mailgun routes) and a domain whose MX records point to it; Outline's existing HTML import conversion, remote image copying, comment and page creation flows, notification emails, and reply-text parsing.
