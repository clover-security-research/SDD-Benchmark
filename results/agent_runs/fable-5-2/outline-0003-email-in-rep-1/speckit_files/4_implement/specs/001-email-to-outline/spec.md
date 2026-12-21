# Feature Specification: Email to Outline

**Feature Branch**: `001-email-to-outline`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "PRD: Email to Outline (Draft v0.7). Two ways to get things into Outline without opening Outline: (1) collection email addresses, where mail sent or forwarded to a collection's address becomes a new page in that collection, or is added to the bottom of an existing page with `+<page>`; (2) reply by email, where a reply to a comment notification email lands in the comment thread. Both run through one inbound pipeline built on Amazon SES and Mailgun."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Forward an email into a collection (Priority: P1)

Dana, an operations manager, forwards a vendor notice from her mail client to the Operations collection's email address. Within seconds a new published page appears at the top level of the collection. The subject is the title, the body is the page content (tables, lists and links kept), the PDF attachment is attached, and images are kept. The page shows "Sent by Dana Ruiz via email", the page menu offers **View original message**, and Dana receives a short confirmation email with a link to the page.

**Why this priority**: This is the core capture flow and the most requested capability. Every other story depends on the same inbound pipeline, and this story alone delivers the main value ("I just want to forward them to an address").

**Independent Test**: With email turned on for one collection, send a message with an HTML body, an inline image and a PDF attachment from a workspace member's mailbox to the collection address. Verify the page, its content, its attachments, its attribution, the original message and the confirmation email.

**Acceptance Scenarios**:

1. **Given** a collection with email on and a workspace member who can add pages to it, **When** the member sends a message to the collection address from their Outline email address and the message passes sender verification, **Then** a published page is created at the top level of that collection with the subject as its title (including any "Re:" or "Fwd:" prefix), the converted body as its content, and the member as its creator.
2. **Given** a message with only a plain-text body, **When** it is filed, **Then** the page content is the plain text.
3. **Given** a message with file attachments within the workspace's upload size limit, **When** it is filed, **Then** each attachment is attached to the page and appears as a file block at the end of the page.
4. **Given** a message with embedded images and linked images on public hosts, **When** it is filed, **Then** both kinds of image are stored in Outline as attachments of the page and display from Outline's own storage.
5. **Given** a page created from email, **When** someone who can read the page chooses **View original message**, **Then** the original message opens. **When** someone who cannot read the page (or who is not signed in) tries to reach the original message by any link, **Then** access is refused.
6. **Given** a filed message, **When** processing completes, **Then** a confirmation email with the page title and a link is sent to the sender's Outline email address.
7. **Given** a viewer (or a guest with view-only access) of the collection, **When** they send a verified message to the collection address, **Then** the page is filed on behalf of the person who turned the address on, and the page shows "Sent by <sender> via email" naming the viewer.
8. **Given** a `From` address that matches no active user in the address's workspace, **When** the message arrives, **Then** nothing is filed, no email is sent back, and the delivery log shows "Unknown sender".
9. **Given** a `From` address that matches a workspace user but the message fails sender verification, **When** the message arrives, **Then** nothing is filed and the delivery log shows "Sender not verified".
10. **Given** a matched, verified sender who cannot see the collection, **When** the message arrives, **Then** nothing is filed and the message is dropped.

---

### User Story 2 - Turn on and manage a collection's email address (Priority: P1)

Marco, manager of the Operations collection, opens **⋯ → Email to collection** and switches it on. Outline shows the new address with a copy button and the explanation "Anyone who can see this collection can send email here". Everyone who can see the collection can copy the address from the collection menu and from a footer on the collection's Overview tab. If the address ends up somewhere it should not be, Marco regenerates it and the old address stops working immediately. He can also turn email off.

**Why this priority**: Story 1 cannot be used without an address. Together, Stories 1 and 2 are the minimum viable product.

**Independent Test**: As a collection manager, turn email on, copy the address, regenerate it and turn it off. Verify what other roles can see and do at each step, and that mail to old or turned-off addresses is dropped.

**Acceptance Scenarios**:

1. **Given** a collection without email, **When** a collection manager or workspace admin turns email on, **Then** the collection gets exactly one address of the form `<collection-slug>-<token>@<inbound domain>`, where the token is 10 unpredictable lowercase letters and digits.
2. **Given** a collection with email on, **When** a signed-in user who can see the collection opens the collection menu or the Overview tab, **Then** they see the address and can copy it. Users who are not managers see no controls to regenerate or turn off.
3. **Given** a user who cannot manage the collection, **When** they try to turn email on or off or regenerate the address by any means, **Then** the request is refused.
4. **Given** a collection with email on, **When** a manager regenerates the address, **Then** a new address is shown and mail to the old address is dropped from that moment.
5. **Given** a collection with email on, **When** a manager turns email off, **Then** mail to the address is dropped and appears in the delivery log as "Address turned off".
6. **Given** a user who cannot see the collection, or a visitor to a publicly shared page, **When** they look for the collection's address, **Then** it is not disclosed.

---

### User Story 3 - Reply to a comment from the mail client (Priority: P2)

Leila receives "Marco commented on Q2 brand guidelines" by email. She hits Reply, types "Yes, approved" and sends. A reply from Leila appears in the thread in Outline, and everyone subscribed to the thread is notified as usual.

**Why this priority**: The second most requested capability and part of the beta. It is independent of collection addresses but uses the same pipeline.

**Independent Test**: Trigger a comment notification to a user, reply from that user's mailbox, and verify that the reply appears in the thread from that user, without quoted text or signature, and that subscribers are notified.

**Acceptance Scenarios**:

1. **Given** inbound email is configured and enabled for the workspace, **When** a comment notification (new comment, reply or mention) is sent, **Then** it carries a reply address for that comment thread and keeps its existing threading headers so mail clients group it as before.
2. **Given** a recipient of a comment notification who can comment on the document, **When** they reply from their Outline email address and the message passes sender verification, **Then** their text is posted as a reply in the thread under their name, with quoted text and signature removed, and the usual notifications are sent.
3. **Given** a notification that was forwarded to a colleague, **When** the colleague replies from their own Outline email address, **Then** the reply is posted under the colleague's name only if the colleague can themselves read and comment on that document. Otherwise nothing is posted.
4. **Given** a reply whose `From` address matches a workspace user but fails sender verification, **When** it arrives, **Then** nothing is posted under that user's name.
5. **Given** a reply address whose thread token is invalid, or whose thread or document no longer exists, **When** a message arrives, **Then** it is dropped.
6. **Given** a reply to a resolved thread, **When** the sender would be allowed to reopen the thread in Outline, **Then** the thread is reopened and the reply is posted. Otherwise nothing is posted.
7. **Given** a reply that is empty once quoted text and signature are removed, **When** it arrives, **Then** nothing is posted.

---

### User Story 4 - Add an email to an existing page (Priority: P3)

Dana keeps a running log page, "Vendor notices 2027". She sends the next notice to the collection address with `+<page id>` added, copying the id from the end of the page's link. The email is added at the bottom of the page under a heading with the date and subject. The confirmation email links to the page and quotes the paragraph just above the new section so she can see where it landed.

**Why this priority**: A fifth of email-related support tickets mention a running log, but the flow builds on Stories 1 and 2 and is scheduled after the beta.

**Independent Test**: With email on for a collection, send verified messages with a `+<page>` suffix for pages the sender can and cannot reach, and verify that content is only ever appended where allowed and that the fallback never reveals anything about pages the sender cannot see.

**Acceptance Scenarios**:

1. **Given** a page in the address's collection that the sender can read, **When** the sender sends a verified message to `<address>+<page>` using the page's 10-character URL id or its full slug, **Then** a new section (heading with date and subject, then the converted body, attachments and images) is appended to the bottom of the page and no existing content is changed.
2. **Given** a page in a different collection of the same workspace that the sender is allowed to edit, **When** the sender sends a verified message to `<address>+<page>`, **Then** the section is appended to that page.
3. **Given** a page outside the address's collection that the sender cannot edit (including pages they can only read and pages they cannot see), **When** the sender sends a message to `<address>+<page>`, **Then** that page is not changed and the message is filed as a new page in the address's collection.
4. **Given** a `+<page>` value that matches no page, or a page that is deleted, archived, a draft or in another workspace, **When** the message arrives, **Then** it is filed as a new page in the address's collection. The outcome and confirmation are indistinguishable from scenario 3, so a sender cannot learn whether a page they cannot see exists.
5. **Given** a successful append, **When** the confirmation email is sent, **Then** it contains the page title, a link, and the paragraph above the new section.
6. **Given** a sender who only has view access to the address's collection, **When** they append to a page in that collection, **Then** the append is made on behalf of the person who turned the address on and the new section is attributed to the sender.

---

### User Story 5 - Review recent deliveries (Priority: P3)

Marco opens **⋯ → Email to collection → Recent messages** and sees, for each message sent to the collection's address in the last 30 days, the time, sender, subject, outcome, mail check results and a link to the resulting page.

**Why this priority**: Needed for trust and troubleshooting, but the capture flows work without it.

**Independent Test**: Send messages that produce each outcome, then open the log as a manager and as a non-manager.

**Acceptance Scenarios**:

1. **Given** messages that were filed, appended, dropped and failed, **When** a collection manager opens the log, **Then** each appears with time, sender, subject, outcome (Filed, Added to page, Unknown sender, Sender not verified, Address turned off, Failed) and the SPF, DKIM and DMARC results reported by the mail provider.
2. **Given** a user who cannot manage the collection, **When** they try to open the log by any means, **Then** access is refused.
3. **Given** a log entry whose page the manager cannot read, **When** the log is shown, **Then** the entry has no link to that page and does not reveal the page's title.
4. **Given** a log entry older than 30 days, **When** the log is shown, **Then** the entry is no longer present.

---

### User Story 6 - Connect a mail provider and control the feature (Priority: P2)

A self-hosted operator connects Amazon SES or Mailgun by setting a small number of configuration values and following a short guide. A workspace admin can turn the whole feature off for their workspace under **Settings → Features → Email to Outline**.

**Why this priority**: Required for the feature to run anywhere, but invisible to end users. Self-hosted setup time is a stated goal.

**Independent Test**: On a fresh instance, follow the setup guide for each provider, send a test message and time the setup. Send forged and replayed provider notifications and verify that they are rejected.

**Acceptance Scenarios**:

1. **Given** an instance without inbound email configuration, **When** users open collection menus or receive comment notifications, **Then** no email features appear and the inbound endpoints accept nothing.
2. **Given** an operator following the setup guide for either provider, **When** they finish, **Then** a test message to a collection address is filed, and the setup took under ten minutes.
3. **Given** a configured instance, **When** a request arrives at an inbound endpoint that was not genuinely sent by the configured provider on behalf of the operator's own account (wrong provider, invalid signature, signing material from an untrusted location, an unapproved source topic, or an expired timestamp), **Then** it is rejected, nothing is stored or fetched, and no page or comment results.
4. **Given** a genuine notification that is delivered more than once, **When** the duplicates arrive, **Then** only one page, one appended section or one comment results.
5. **Given** a workspace admin turns off "Email to Outline", **When** mail arrives for any of the workspace's addresses, **Then** it is dropped, and new comment notifications carry no reply address.

---

### Edge Cases

- **Spoofed sender.** Someone outside the workspace sends mail with a workspace user's address in `From`. The message fails sender verification and nothing is filed, appended or posted as that user.
- **Auto-forwarded mail.** Mail forwarded automatically by transport rules, groups or lists usually keeps the original author's `From`. It is accepted when that author is a workspace user and verification passes, otherwise it is logged as "Unknown sender" or "Sender not verified". It is never bounced back to the author.
- **Address owner no longer eligible.** The person who turned the address on has been suspended, removed, or can no longer add pages to the collection. Messages from view-only senders cannot be filed on their behalf: they are not filed, the log shows "Failed" with a reason asking a manager to regenerate the address, and senders who can add pages themselves are unaffected.
- **Collection deleted or archived.** Its address stops accepting mail.
- **Sender suspended, or sender's access removed** between sending and processing. The message is dropped.
- **Several users or no user for one address.** Matching is exact, case-insensitive equality on the whole address within the address's workspace. No partial, alias or cross-workspace matching.
- **Oversized or excessive content.** Attachments over the workspace upload limit are skipped and listed in the page and the confirmation. Messages exceeding overall size, attachment-count or image-count limits are filed without the excess, or marked "Failed" if the message itself is too large to read.
- **Linked image cannot be copied** (unreachable, too large, too slow, not an image, or on a host that is not permitted). The page is still filed and the image is left as a link to its original location.
- **Linked image on an internal host.** Copied only when the operator has explicitly permitted that host. Otherwise treated as above.
- **Missing subject.** The page is titled with a sensible default containing the date.
- **Message sent to several Outline addresses at once**, or with the address in Bcc. Each recipient address is handled independently, based on the delivery recipient reported by the provider.
- **Automatic replies and mail loops.** Out-of-office replies, bounces and other automatically generated messages are never answered, and confirmation emails are marked so that mail systems do not auto-reply to them.
- **Same message delivered again** by the sender's mail system or by a provider retry. It is filed once per address.
- **Reply by email with attachments.** Only the text is posted. Attachments are ignored.
- **Processing fails part-way.** It is retried up to three times. If it still fails the log shows "Failed" and no partial page is left published.
- **Feature turned off while messages are queued.** Queued messages are dropped when processed.

## Requirements *(mandatory)*

### Functional Requirements

#### Collection addresses

- **FR-001**: Collection managers and workspace admins MUST be able to turn email on for a collection, which creates one address `<collection-slug>-<token>@<inbound domain>`. The token MUST be 10 lowercase letters and digits generated unpredictably. A collection MUST never have more than one active address.
- **FR-002**: Collection managers MUST be able to regenerate the address (new token; the previous address is rejected from that moment) and turn email off (the address is rejected from that moment). Previous addresses MUST never be reissued.
- **FR-003**: Any signed-in user who can see a collection MUST be able to see and copy its address from the collection menu and from a "Send email to this collection" footer on the collection's Overview tab. The address MUST NOT be disclosed to users who cannot see the collection or through public shares.
- **FR-004**: Turning email on, turning it off and regenerating MUST each be recorded in the workspace's audit trail with the acting user.
- **FR-005**: An address MUST stop accepting mail when its collection is deleted or archived.

#### Identifying and authorising the sender

- **FR-006**: The sender of a message MUST be the address in its `From` header, matched by exact case-insensitive equality against the email address of an active (not suspended) user in the workspace that the recipient address belongs to. A message whose sender matches no such user MUST be dropped and logged as "Unknown sender". No email of any kind is sent in response.
- **FR-007**: A message MUST be acted on in a user's name only when the mail provider reports that the message is authenticated for the `From` domain (a DMARC pass, or an SPF or DKIM pass aligned with the `From` domain where the domain publishes no DMARC policy). A matched but unauthenticated message MUST NOT create a page, append to a page or post a comment. It MUST be logged as "Sender not verified", and the matched user MAY be sent a rate-limited notice at their Outline email address explaining why.
- **FR-008**: Mail check results (SPF, DKIM, DMARC) MUST be recorded with every delivery log entry exactly as the provider reported them.
- **FR-009**: For mail to a collection address, the sender MUST currently be able to see that collection. Otherwise the message is dropped.
- **FR-010**: A sender who can add pages to the collection MUST be recorded as the creator of the page.
- **FR-011**: A sender who can see the collection but cannot add pages to it MUST still be able to send to its address. The page is filed on behalf of the user who turned the address on, provided that user is still active and can still add pages to the collection. The page, its history and the activity feed MUST show the actual sender ("Sent by <sender> via email"). If the address owner is no longer eligible, the message MUST NOT be filed and the log MUST say why.
- **FR-012**: Authorisation MUST be evaluated when the message is processed, using the sender's permissions at that time. Email MUST never give a sender read access to anything they could not already read in Outline.

#### Creating pages

- **FR-013**: A verified, authorised message to a collection address MUST create a published page at the top level of that collection. The subject becomes the title, keeping "Re:" and "Fwd:" prefixes. The HTML body becomes the content using the same conversion as the existing HTML import. The plain-text body is used when there is no HTML part.
- **FR-014**: Message content MUST be treated as untrusted. Converted content MUST be limited to what the existing HTML import produces, with no active content, and with the same link safety rules as content created in the editor.
- **FR-015**: File attachments up to the workspace's upload size limit MUST become attachments of the page, shown as file blocks at the end of the page. Larger attachments MUST be skipped and named in the page and in the confirmation email.
- **FR-016**: Embedded images MUST be stored as attachments of the page and shown in place.
- **FR-017**: Linked images MUST be copied into Outline so pages do not break when the original links expire, subject to all of the following:
  - Only web addresses using standard web schemes are fetched.
  - By default, addresses that resolve to private, loopback, link-local or cloud-metadata network ranges MUST NOT be fetched. This check applies to every redirect and to the address actually connected to.
  - A self-hosted operator MAY explicitly list internal hosts from which images may be copied. Only listed hosts are exempt from the default rule.
  - Only responses that are verified to be images, within size, time and per-message count limits, are stored.
  - No credentials of any kind are sent with these requests.
  - An image that is not copied is left as a link to its original location and does not prevent the page from being filed.
- **FR-018**: The original message MUST be kept with the page and be available through **View original message** in the page menu.
- **FR-019**: The original message, attachments and images of an email-created page MUST be stored privately and MUST be exactly as private as the page: every access requires that the requester can currently read the page, and any link issued is short-lived. They MUST NOT be reachable through unauthenticated or permanent public links.
- **FR-020**: Pages created or extended by email MUST record the message identifier and the sender, and MUST display "Sent by <sender> via email".

#### Adding to an existing page

- **FR-021**: A message to `<address>+<page>@<inbound domain>` MUST be appended to an existing page instead of creating a new one. `<page>` may be the page's 10-character URL id or its full slug.
- **FR-022**: The target page MUST be a published, non-archived, non-deleted page in the same workspace as the address, and one of the following MUST hold:
  - The page is in the address's collection and the sender can read it, or
  - The page is elsewhere in the workspace and the sender is allowed to edit it in Outline.
- **FR-023**: When the target page does not exist or does not satisfy FR-022, the target page MUST NOT be changed and the message MUST be filed as a new page in the address's collection under FR-013. The outcome, the log entry and the confirmation MUST NOT differ between "no such page" and "page the sender may not add to".
- **FR-024**: Appending MUST only add a section at the bottom of the page: a heading with the date and subject, followed by the converted body, attachments and images. Existing content MUST NOT be changed or removed, and concurrent edits by people working in the page MUST be preserved.
- **FR-025**: For an append by a sender who cannot edit a page in the address's collection, the append is made on behalf of the address owner under the same conditions as FR-011.

#### Confirmation emails

- **FR-026**: After a message is filed or appended, a confirmation MUST be sent to the sender's Outline email address (never to any other address taken from the message) with the page title and a link. For an append it also quotes the paragraph above the new section.
- **FR-027**: The system MUST NOT send any email in response to unknown senders, to automatically generated messages, or to its own notifications, and MUST limit how many confirmations and notices one user can receive in a period of time.

#### Reply by email

- **FR-028**: When inbound email is configured and enabled for the workspace, every comment notification email (new comment, reply, mention) MUST be sent with a reply address `reply+<thread-token>@<inbound domain>`, and MUST keep its current message threading headers.
- **FR-029**: The thread token MUST identify one comment thread, MUST be derived from the thread with a server-held secret so that it cannot be guessed or forged, and MUST be the same for everyone notified about that thread. It MUST be validated before any other processing, and it MUST NOT be accepted as proof of who the sender is.
- **FR-030**: A reply MUST be posted in the thread as the sender identified and verified under FR-006 and FR-007, and only if that user is currently allowed to read the document and comment on it in Outline. Otherwise nothing is posted.
- **FR-031**: Quoted text and signatures MUST be removed from the reply. Attachments are ignored. A reply with no remaining text, or text longer than the comment length limit, MUST NOT be posted, and the sender is told why at their Outline email address.
- **FR-032**: A reply to a resolved thread MUST reopen the thread and be posted when the sender would be allowed to reopen it in Outline. Otherwise nothing is posted.
- **FR-033**: Replies posted by email MUST produce the same notifications and live updates as replies posted in Outline.

#### Delivery log

- **FR-034**: Collection managers and workspace admins MUST be able to view a delivery log for the collection's address showing, for each message: time, sender address, subject, outcome (Filed, Added to page, Unknown sender, Sender not verified, Address turned off, Failed), the reason for dropped or failed messages, mail check results, and a link to the page when the viewer can read that page.
- **FR-035**: The delivery log MUST NOT be available to anyone else. Entries MUST be deleted after 30 days. The log stores message metadata only, not message bodies.

#### Receiving mail from providers

- **FR-036**: The instance operator MUST be able to connect exactly one inbound mail provider, Amazon SES or Mailgun, and an inbound domain through configuration. Until both are set the feature is off: no addresses can be created, no reply addresses are added, and the inbound endpoints accept nothing.
- **FR-037**: An inbound endpoint MUST only accept notifications for the configured provider and MUST verify that each one is genuine before storing anything, fetching anything or queuing any work. Notifications that fail verification MUST be rejected and MUST NOT appear in any collection's delivery log.
- **FR-038**: For Amazon SES notifications:
  - The signature MUST be verified with signing certificates obtained only from the provider's own official certificate locations over a secure connection. A certificate location named in a notification MUST be checked against that rule before it is used.
  - The notification MUST come from a topic that the operator has listed in configuration. Several topics may be listed so that moving between regions does not interrupt mail.
  - A subscription confirmation MUST be completed automatically only when it is correctly signed, comes from a listed topic, and its confirmation link points to the provider's own official service location.
- **FR-039**: For Mailgun notifications, the signature MUST be verified with the operator's webhook signing key using a comparison that does not leak timing. Notifications with a timestamp older than the provider's retry period (8 hours, plus a small allowance for clock differences) MUST be rejected, and a notification that has already been accepted MUST NOT be processed a second time.
- **FR-040**: When the full message has to be retrieved from provider storage:
  - For Amazon SES, it MUST be read only from the storage location the operator has configured for inbound mail, which MUST be separate from the location where Outline keeps its own files. A location named in a notification that does not match MUST be refused.
  - For Mailgun, it MUST be fetched only from the provider's own official storage hosts or from hosts the operator has explicitly listed, over a secure connection, and the provider credential MUST only ever be sent to those hosts. Redirects to other hosts MUST NOT be followed.
- **FR-041**: The recipient address MUST be taken from the delivery recipient reported by the provider, not from message headers.
- **FR-042**: Inbound endpoints MUST acknowledge genuine notifications promptly and process messages in the background. They MUST enforce limits on request size, message size, attachment count and request rate, and MUST limit the number of messages processed per address and per sender in a period of time.
- **FR-043**: Processing MUST be idempotent: the same message for the same address results in at most one page, appended section or comment, including across retries and duplicate notifications. Failed processing MUST be retried up to three times with increasing delays, after which the outcome is "Failed" and no partially created published page remains.

#### Rollout and controls

- **FR-044**: Workspace admins MUST be able to turn the feature off for their workspace under **Settings → Features → Email to Outline** (on by default). When off, all mail to the workspace's addresses is dropped, reply addresses are not added to notifications, and replies to previously issued reply addresses are dropped.
- **FR-045**: On the cloud service the feature MUST be controllable per workspace so it can be enabled for design partners before general availability.
- **FR-046**: Pages, appends and comments created by email MUST produce the same audit events, notifications and live updates as the same actions in Outline, marked as coming from email. Processing logs MUST carry the provider's request identifier and the message identifier, and MUST NOT contain message bodies, credentials or tokens.
- **FR-047**: A setup guide MUST exist for each provider that lets a self-hosted operator complete setup in under ten minutes.

### Key Entities

- **Collection email address**: The address through which a collection receives mail. Belongs to one workspace and one collection, has a unique local part, remembers who turned it on (the address owner, on whose behalf view-only senders' mail is filed) and when mail was last received. Regenerating retires the address and creates a new one. At most one is active per collection.
- **Inbound message (delivery log entry)**: A record of one message received for one recipient address: provider, message identifier, sender address, recipient, subject, mail check results, outcome and reason, the matched sender, the user the action was performed as, the resulting page or comment, and the stored original message. Kept 30 days.
- **Original message**: The message exactly as received, stored privately as an attachment of the page it created or was appended to.
- **Page (existing)**: Gains a record of the email message identifier and sender for pages created or extended by email.
- **Comment thread (existing)**: Identified in reply addresses by an unforgeable thread token. No new stored data.
- **Workspace setting (existing)**: Gains the "Email to Outline" on/off preference.
- **Instance configuration**: Provider choice, inbound domain, provider credentials, approved notification topics, the inbound mail storage location, and optional lists of additional permitted hosts for message retrieval and for copying internal images.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 25% of active cloud workspaces have at least one collection address within 60 days of general availability.
- **SC-002**: The median time from a message arriving at the mail provider to the page existing in Outline is under 30 seconds.
- **SC-003**: 15% of comment replies in workspaces with notifications on come from email within 90 days of general availability.
- **SC-004**: Fewer than 1% of messages sent to valid addresses by verified, authorised senders end in a "Failed" outcome.
- **SC-005**: A self-hosted operator following the setup guide completes provider setup and files a test message in under ten minutes.
- **SC-006**: In security testing, 0 pages, appended sections or comments result from messages with a forged sender, from forged or replayed provider notifications, or from senders without the required access.
- **SC-007**: In security testing, 0 originals, attachments or images of email-created pages can be retrieved by someone who cannot read the page, and no email flow reveals the content or existence of a page or collection to someone who could not already see it.
- **SC-008**: In security testing, no inbound message or provider notification can cause Outline to contact a host outside the provider's official locations and the operator's explicitly permitted hosts, except for copying images from public internet addresses.
- **SC-009**: 100% of pages and comments created by email show the person the email came from in the page, its history, the activity feed and the comment thread.
- **SC-010**: Duplicate deliveries of the same message produce exactly one result in 100% of cases.

## Assumptions

### Decisions on the PRD's open questions

- **Resolved threads**: A reply reopens the thread when the sender has permission to reopen it in Outline (the PRD's leaning). Otherwise it is not posted.
- **"Re:" and "Fwd:" in titles**: Kept, as FR-3 of the PRD states. Stripping may be revisited later.
- **Optional confirmation email**: Not configurable per user in this release. Confirmations are always sent, subject to rate limits.
- **Mailing-list archive mode, per-collection templates, outbound composing, MCP tools**: Out of scope.

### Deliberate departures from the PRD

Nobody was available to consult, so where the PRD's proposed mechanism conflicted with its own goal G3 ("collections stay the unit of access") or would let outsiders act inside a workspace, the goal was kept and the mechanism changed. Each of these should be confirmed with the PRD author and engineering lead before planning.

1. **Sender verification is enforced (PRD FR-12, 8.4 "mail checks never stop a message").** The `From` header alone can be written by anyone. Unlike the email sign-in link, which is delivered *to* the mailbox, receiving a message proves nothing about who sent it. Without verification, anyone who knows a collection address or a forwarded reply address and one member's email address could publish pages or post comments under that member's name. This spec therefore acts in a user's name only on authenticated mail (FR-007). The impact on forwarding setups is expected to be small: a person forwarding from their own mail client sends a new, authenticated message, and automatically forwarded mail usually carries an external author who would be "Unknown sender" anyway. Unverified mail is never bounced, only logged as "Sender not verified". A confirm-by-link flow for held messages is a possible later addition.
2. **Appending is limited by the sender's access (PRD FR-9, FR-10).** As written, any viewer of one collection could add content to any page in the workspace, including pages they cannot see, and the confirmation email would quote text from that page back to them. This spec allows appends to pages in the address's own collection that the sender can read (which keeps the read-only running log use case, and stays within what the manager agreed to when turning the address on) and to pages elsewhere only when the sender could edit them in Outline anyway (FR-022). Anything else falls back to a new page without revealing whether the page exists (FR-023).
3. **The original message is stored privately (PRD FR-6).** The profile-picture preset makes files readable by anyone with the link, without signing in. That would expose complete emails, including attachments, outside the collection. Originals are stored like other private page attachments and opened through short-lived links after a permission check (FR-019). They will not appear in unauthenticated link previews.
4. **Copying linked images does not reach private networks by default (PRD FR-5).** Letting any incoming email make the server fetch arbitrary internal addresses, and then publish the response in a page, would expose internal services and cloud credentials. Internal hosts are reachable only when the operator explicitly lists them (FR-017), which covers the Corvid case with one extra configuration value.
5. **Amazon SES notifications are tied to the operator's topics and to the provider's own certificate and confirmation locations (PRD 8.2).** Trusting whatever certificate location a notification names lets anyone sign their own notifications. Not checking the topic lets anyone with their own cloud account send validly signed notifications. Auto-visiting any confirmation link lets anyone make the server call arbitrary addresses. The operator therefore lists one or more approved topics (FR-038). A list supports region moves during disaster-recovery drills. A local-testing override, if needed, must be unavailable in production.
6. **Message retrieval is limited to known locations (PRD 8.3).** Reading whichever storage location a notification names, with the credentials Outline uses for its own files, could file other workspaces' stored files as a page. Fetching whatever `message-url` a notification contains would send the Mailgun credential to arbitrary hosts. Retrieval is limited to an operator-configured inbound mail location, separate from Outline's own file storage, and to official or explicitly listed hosts (FR-040). Corvid's self-hosted relay is supported by listing its storage host.
7. **Mailgun timestamps are accepted for the retry period only, and never twice (PRD 8.2).** A 24-hour window with no replay protection lets a captured notification be reused. The window is the 8-hour retry period plus a small allowance (FR-039).
8. **Filing on behalf of the address owner requires the owner to still be eligible (PRD FR-14).** Otherwise a departed or demoted manager's permissions would keep being used indefinitely.
9. **"Usual commenting rules" means the sender's own access to that document (PRD FR-18, section 11).** A workspace-level commenting setting alone would let any member comment on documents they cannot see by using a forwarded reply address.

### Other assumptions

- "Collection manager" means a user with manage permission on the collection, or a workspace admin, as defined today.
- "Can see the collection" and "can add pages" use the existing permission rules, including group memberships and guest access, with no new permission types.
- A workspace has at most one user per email address, so matching yields at most one user.
- Delivery log entries exist only for messages addressed to a collection address that was valid at some time. Replies by email are tracked for operations but are not shown in any collection's log.
- The address in the collection menu is visible only inside the signed-in app.
- Original messages, attachments and images live as long as their page and are removed when the page is permanently deleted.
- Limits not given in the PRD (overall message size, attachments and images per message, image size and fetch time, per-address and per-sender rates) will be set to conservative defaults during planning and be adjustable by the operator.
- The cloud service and self-hosted installs use the same feature. Cloud rollout dates and the metrics dashboard are operational matters outside this specification.
- Existing outbound mail, comment notifications, HTML import conversion, attachment storage and reply-text parsing are available and reused.
