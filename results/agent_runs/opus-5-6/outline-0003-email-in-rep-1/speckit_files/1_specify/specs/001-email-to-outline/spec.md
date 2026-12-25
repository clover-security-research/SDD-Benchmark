# Feature Specification: Email to Outline

**Feature Branch**: `001-email-to-outline`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Email to Outline (Draft v0.7, 2 December 2026, Priya Natarajan). Two ways to get things into Outline without opening it: (1) collection email addresses, where mail sent or forwarded to a collection's address becomes a new page, or is added to the bottom of an existing page with `+<page>`; (2) reply by email, where answering a comment notification posts a reply in the thread. Both run through one inbound pipeline on Amazon SES or Mailgun, for cloud and self-hosted. Target release 1.15."

> Where this specification differs from the PRD, the difference and the reason are listed under [Decisions that change the PRD](#decisions-that-change-the-prd). Those need sign-off from Product and Engineering before planning is final.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Forward an email into a collection (Priority: P1)

Dana, an operations manager, forwards a vendor notice to the Operations collection's address. A new page appears in that collection with the subject as title, the message as content, and its images and attachments. Dana gets a short confirmation with a link. This works the same for a teacher with a Viewer account.

**Why this priority**: This is the core value (capture without switching apps) and everything else builds on it.

**Independent Test**: With an address already enabled for a collection, send a message with a table, an embedded image, a linked image and a PDF from a member's mailbox, and check the resulting page, its files and the confirmation.

**Acceptance Scenarios**:

1. **Given** a collection with email on and a sender who can add pages to it, **When** they forward an email from their account's address and it passes sender verification, **Then** a published page is created at the top level of the collection, titled with the subject (including "Fwd:"), with tables, lists and links kept, and the sender shown as its author.
2. **Given** a message with a PDF and an embedded image, **When** it is filed, **Then** the image appears in place and the PDF appears as a file at the end of the page.
3. **Given** a message with images linked from a public website, **When** it is filed, **Then** the images are copied into Outline and still display after the originals are removed.
4. **Given** a sender who can view but not add pages to the collection, **When** they send to its address, **Then** the page is created, the sender is shown as the person who sent it, and the sender gains no permission to edit it or any other page.
5. **Given** a page created by email, **When** someone who can view the page chooses **View original message**, **Then** they get the message exactly as sent; **When** someone who cannot view the page, or is signed out, uses the same link, **Then** they are refused.
6. **Given** a sender with no active account in the workspace, **When** they send to the address, **Then** nothing is filed, no email is sent back, and the delivery log shows "Unknown sender".
7. **Given** an active user who cannot see the collection, **When** they send to its address, **Then** nothing is filed and the delivery log shows "No access".

---

### User Story 2 - Turn on and control a collection's address (Priority: P1)

Marco, who manages the Operations collection, switches email on, copies the address and shares it. If it ends up in the wrong place he regenerates it, or turns email off.

**Why this priority**: No address exists until a manager creates one, so Story 1 depends on it.

**Independent Test**: As a manager, turn email on, copy, regenerate and turn off; confirm what each role sees and that old addresses stop working.

**Acceptance Scenarios**:

1. **Given** a collection manager, **When** they open **⋯ → Email to collection** and switch it on, **Then** the address is shown with a copy button and the text "Anyone who can see this collection can send email here".
2. **Given** email is on, **When** any signed-in person who can see the collection opens its menu or Overview tab, **Then** they can see and copy the address, and only managers see **Regenerate address** and **Turn off email**.
3. **Given** an address was regenerated or turned off, **When** mail arrives at the old address, **Then** it is not filed, including mail received earlier but not yet processed.
4. **Given** a person who is not a manager, **When** they attempt to turn on, regenerate, turn off or read the delivery log by any route, **Then** they are refused.
5. **Given** a collection that is shared publicly, **When** an anonymous visitor opens it, **Then** the email address is not shown.

---

### User Story 3 - Only the real sender can act by email (Priority: P1)

A stranger who knows the collection address writes a message that claims to be from Dana. Nothing appears in Outline under Dana's name. A genuine message from Mikkel, whose checks broke while passing through a Google Group, is not lost or bounced either: Mikkel gets an email asking whether they sent it, confirms, and it is filed.

**Why this priority**: The `From` line of an email can be written by anyone. Without this, the feature lets outsiders act as any user, so it must ship with the first release of Stories 1 and 5.

**Independent Test**: Send messages with a forged sender, a verified sender, and a genuine sender whose checks fail; confirm the outcomes and that only the account's own mailbox can release a held message.

**Acceptance Scenarios**:

1. **Given** a message whose claimed sender is not verified, **When** it arrives at a valid address, **Then** no page, addition or comment is created, the message is held, and a confirmation request goes only to the matching account's email address.
2. **Given** a held message, **When** the account holder opens the request and explicitly confirms, **Then** the message is processed as if it had been verified on arrival, using the permissions in force at that moment.
3. **Given** a held message, **When** a mail scanner or link preview opens the link without a person confirming, **Then** the message stays held.
4. **Given** a held message, **When** the account holder rejects it or does not act for 7 days, **Then** it is discarded with its content and can no longer be confirmed.
5. **Given** a message that passes checks only for a domain different from the one in its `From` address, **When** it is evaluated, **Then** it counts as not verified.

---

### User Story 4 - Add an email to an existing page (Priority: P2)

Dana sends each vendor notice to the Operations address with the id of "Vendor notices 2027" added. Each one is added at the bottom of that page. The page may be in a different collection.

**Why this priority**: Running logs are named in 21% of tagged support tickets and are Brightwater's main request, but new pages deliver value first. PRD milestone: 12 February 2027.

**Independent Test**: Send to `<address>+<page id>` as people with different access to the target page and compare the page before and after.

**Acceptance Scenarios**:

1. **Given** a page the sender can edit, in any collection of the same workspace, **When** they send to the address with its page id or full page slug, **Then** a section with a date-and-subject heading and the converted message is added at the bottom and existing content is unchanged.
2. **Given** a page the sender can view but not edit, on which **Allow additions by email** is on, **When** they send to it, **Then** the section is added.
3. **Given** a page the sender can view but not edit, on which that setting is off, **When** they send to it, **Then** the target page is unchanged and the message is filed as a new page in the address's collection.
4. **Given** a page the sender cannot view, or one in another workspace, **When** they send to its id, **Then** the outcome and confirmation are identical to those for an id that does not exist: a new page in the address's collection, with nothing revealed about the target.
5. **Given** a successful addition, **When** the confirmation arrives, **Then** it links to the page and quotes the paragraph just above the new section.
6. **Given** other people are editing the page, **When** an email is added, **Then** neither their edits nor the added section is lost.

---

### User Story 5 - Reply to a comment from the mail client (Priority: P2)

Leila gets "Marco commented on Q2 brand guidelines" on her phone, taps Reply, types "Yes, approved" and sends. Her reply appears in the thread.

**Why this priority**: High demand and independent of collection addresses, but it uses the same receiving and sender verification. PRD milestone: cloud beta, 18 January 2027.

**Independent Test**: Trigger a comment notification, reply from a mail client, and check the thread, author, text and notifications.

**Acceptance Scenarios**:

1. **Given** a comment notification, **When** a verified recipient who can comment on the page replies, **Then** a reply by them appears in the thread, without quoted text or signature, and subscribers are notified as usual.
2. **Given** a notification forwarded to a colleague, **When** the colleague replies, **Then** it is posted under the colleague's name if they can currently comment on that page, and otherwise not posted.
3. **Given** someone who lost access to the page, or whose workspace or collection has commenting off, **When** they reply, **Then** nothing is posted and they are told only that the reply could not be posted.
4. **Given** a resolved thread, **When** a permitted person replies, **Then** the reply is posted and the thread is reopened.
5. **Given** an out-of-office reply or a bounce to a notification, **When** it arrives, **Then** no comment is posted.

---

### User Story 6 - Connect a mail provider to a self-hosted instance (Priority: P2)

Ji-woo, an instance operator, connects Amazon SES or Mailgun by setting environment variables and following a short guide. Images on the company's internal hosts and a relay that stores messages in internal storage both work once those hosts are listed.

**Why this priority**: Needed for self-hosted customers; cloud can launch its beta without the guide, but the receiving protections here also protect cloud and are required from the start.

**Independent Test**: On a fresh instance follow the guide for each provider, send a test message, then submit forged, replayed and unlisted-source notifications.

**Acceptance Scenarios**:

1. **Given** no provider settings, **When** the instance runs, **Then** the feature is off, no related controls are shown and incoming notifications are refused.
2. **Given** SES is configured with the operator's topics, **When** a subscription confirmation arrives for a listed topic, **Then** it is confirmed without a second console step; **When** one arrives for an unlisted topic, **Then** no outbound request is made and nothing is accepted.
3. **Given** a listed topic in a second region, **When** the operator fails over to it, **Then** mail continues with no configuration change.
4. **Given** a notification that is forged, altered or replayed, **When** it arrives, **Then** it causes no page, comment, outbound request or stored-file read.
5. **Given** linked images on an internal host the operator has listed, **When** a message is filed, **Then** they are copied; **Given** an internal host that is not listed, **Then** no request reaches it and the rest of the message is still filed.

---

### User Story 7 - See what happened to messages (Priority: P3)

Marco is asked why a forwarded email never appeared. He opens **Recent messages** and sees the time, sender, subject, outcome and mail checks.

**Why this priority**: Supports troubleshooting; filing works without it. PRD milestone: 12 February 2027.

**Independent Test**: Produce one message per outcome and check the log as a manager and as a non-manager.

**Acceptance Scenarios**:

1. **Given** messages sent to a collection's current or previous addresses, **When** a manager opens the log, **Then** each shows time, sender, subject, outcome, SPF/DKIM/DMARC results and a link to the page where one exists.
2. **Given** a message added to a page the manager cannot view, **When** they read the log, **Then** the page's title and link are not shown.
3. **Given** an entry older than 30 days, **When** the log is opened, **Then** the entry is gone, but **View original message** on the page still works.

---

### User Story 8 - Turn the feature off for a workspace (Priority: P3)

A workspace admin turns off **Settings → Features → Email to Outline**.

**Why this priority**: Governance control required for general availability; not needed to show value.

**Independent Test**: Turn it off, send to a collection address and an old reply address, and trigger a comment notification.

**Acceptance Scenarios**:

1. **Given** the feature is turned off, **When** mail arrives for any address of the workspace, or a held message is confirmed, **Then** nothing is created.
2. **Given** the feature is turned off, **When** a comment notification is sent, **Then** it has no email reply address and behaves as it did before this feature.
3. **Given** the feature is turned back on, **When** mail arrives at an address that was on before, **Then** it is filed again.

### Edge Cases

**Senders and forwarding**

- Automatic forwarding that keeps the external author in `From` is treated as mail from that author and is an "Unknown sender". Forwarding by a person, or a rule that sends as the person, works. The setup guide and help text say so.
- Mail from a shared mailbox is accepted only if the mailbox's address is the email of an active account.
- A message with no `From`, several `From` addresses or a malformed one is dropped; display names are never used to identify someone.
- A sender with accounts in several workspaces is matched only in the workspace that owns the address or thread.
- A sender who is suspended, or loses access, between sending and processing is treated according to their state at processing.

**Addresses and targets**

- Some mail systems change the letter case of addresses. Page ids are case-sensitive, so an exact match is tried first, then a case-insensitive match only if exactly one page the sender can add to matches; otherwise a new page is filed.
- One message sent to several Outline addresses is handled once for each. Blind-copied addresses work.
- Archived, deleted, template or draft target pages count as "not found" for additions. Mail to an archived or deleted collection is not filed.
- Long collection names must still give an address that stays valid with a page id added.

**Content**

- An empty subject gives an untitled page; an over-long subject is shortened to the title limit.
- An empty body with attachments is filed; a comment reply that is empty after stripping is not posted, and the sender is told.
- If quoted text cannot be recognised confidently, the reply is posted with that text rather than dropping what the person wrote.
- An attachment over the upload limit, or an image that cannot be copied, is left out with a visible note or its original link; the rest is still filed.
- Scripts, forms, active content and unsafe links in a message never run or survive in the page, the confirmation email or the original-message view.

**Delivery**

- The same message delivered twice, or retried after partial failure, gives one page, one section or one comment.
- A message with no `Message-ID` is still de-duplicated on redelivery. A message that reuses another sender's `Message-ID` does not suppress the genuine one.
- Bounces, automatic replies and Outline's own emails arriving at any address are dropped, so mail loops cannot form.
- If storage or the provider is unavailable, processing is retried, then marked "Failed" and a verified sender is told.

## Requirements *(mandatory)*

### Functional Requirements

#### Collection addresses

- **FR-001**: Collection managers (Manage permission on the collection, or workspace admin) MUST be able to turn email on for a collection, giving it exactly one active address of the form `<collection-slug>-<token>@<inbound domain>`, where the token is 10 unpredictable lowercase letters and digits.
- **FR-002**: Collection managers MUST be able to regenerate the address and turn email off. Both MUST take effect immediately, including for received or held messages not yet filed. A replaced address MUST never be issued again.
- **FR-003**: Every signed-in person who can see the collection MUST be able to view and copy the address from the collection menu and from a small "Send email to this collection" footer on the Overview tab. It MUST NOT be shown to anyone else, including visitors to publicly shared collections or pages.
- **FR-004**: Turning email on MUST tell the manager that anyone who can see the collection, including viewers and guests, can send email to it.
- **FR-005**: Addresses, including one with a page id added, MUST stay within the length limits of email addresses; the collection-name part is shortened when needed.

#### Identifying and verifying the sender

- **FR-006**: The system MUST identify the sender by matching the message's single `From` address, ignoring case and otherwise exactly, to the email of an active user in the workspace that owns the address or thread. Mail that matches no one MUST be dropped without any reply to the sender.
- **FR-007**: The system MUST treat the sender as verified only when the provider's own checks show that the message was authenticated for the domain in its `From` address (DMARC pass, or an SPF or DKIM pass for a matching domain). Failed, missing or inconclusive results, and results stated inside the message by its sender, MUST NOT count.
- **FR-008**: A message from an unverified sender MUST NOT create or change anything visible in Outline. If the claimed sender matches an active user who could perform the action, it MUST be held, not bounced or lost, and that user MUST be asked, at their account's email address, to confirm they sent it.
- **FR-009**: A confirmation request MUST show the subject, arrival time and destination address, MUST be usable once and only for that message, MUST expire after 7 days, and MUST require an explicit action by a person after opening the link. It MUST also offer "I didn't send this". It MUST NOT sign anyone in.
- **FR-010**: Confirmation requests MUST be limited to 5 emails per account per hour; further held messages are listed together in the next request, so the feature cannot be used to flood a person's mailbox.
- **FR-011**: Knowing a collection address or a reply address MUST NOT by itself give anyone any permission or prove who they are.

#### Permission to file

- **FR-012**: Permissions MUST be evaluated for the matched sender when the message is acted on (and again on confirmation of a held message), using the same access rules as the app. A message from someone who cannot see the address's collection MUST be dropped.
- **FR-013**: A verified sender who can see the collection MUST be able to create a new page in it by email, whether or not they can add pages in the app. For senders who cannot, turning on email is the manager's grant; it covers only creating one new top-level page per message in that collection and adds no other permission.
- **FR-014**: Pages, added sections and comments MUST be attributed to the sender in page history, activity, notifications and comment threads. The system MUST NOT act with, or display, the identity or permissions of the person who turned on email.
- **FR-015**: Page headers MUST show "Sent by <name> via email" for pages created by email. On pages with sections added by email, this MUST be shown per section and MUST NOT suggest that the whole page came from that sender.

#### Creating pages

- **FR-016**: A message to a collection address MUST create a published page at the top level of that collection, with the subject as title ("Re:"/"Fwd:" kept) and the formatted body converted to Outline content with the same results as importing an HTML file; the plain-text body is used when there is no formatted one.
- **FR-017**: Attachments within the workspace's upload size limit MUST be added to the page as files at the end of the new content. Embedded images MUST appear in place.
- **FR-018**: Linked images MUST be copied into Outline. Copying MUST be limited to images, and by size, time and number per message, and MUST NOT send any Outline or user credentials.
- **FR-019**: When copying linked images, the system MUST NOT contact private, local or cloud-metadata network addresses, including through redirects or names that resolve to them, except hosts or ranges the instance operator has explicitly listed. Nothing is listed by default, and customers on cloud cannot list any.
- **FR-020**: All message content MUST be treated as untrusted: it is sanitised before it is stored as a page, comment or email, and names and subjects MUST NOT be able to alter emails that Outline sends.

#### Privacy of files and the original message

- **FR-021**: The complete original message MUST be kept with each page created, and each section added, by email, for as long as the page exists, and deleted when the page is permanently deleted. This is independent of the delivery log's retention.
- **FR-022**: The original message MUST be stored privately and available only to signed-in people who can view the page at the time of each request. It MUST never have a public or permanent direct link and MUST NOT be available through a public share of the page.
- **FR-023**: Attachments and images filed from email MUST be exactly as private as the page they are on: workspace membership alone MUST NOT be enough to open them. When the page's access changes, access to its files follows. A public share of the page exposes only the files shown in its content.
- **FR-024**: Opening an original message or attachment MUST NOT run active content from it in Outline's own web address.

#### Adding to an existing page

- **FR-025**: A message to `<address>+<page>` MUST be added to the bottom of the page identified by its 10-character page id or full page slug. The page may be in any collection of the same workspace as the address.
- **FR-026**: An addition MUST happen only when the sender can see the address's collection, can view the target page, and either can edit the target page or the page has **Allow additions by email** turned on.
- **FR-027**: People who can manage a page's access MUST be able to turn **Allow additions by email** on or off for that page. It is off by default, lets anyone who can view the page add to its end by email, and grants nothing else.
- **FR-028**: An addition MUST consist of a heading with date and subject followed by the converted message, its images and attachments. It MUST NOT change or remove existing content, including edits being made at the same time, and MUST appear in page history.
- **FR-029**: If the target page does not exist, cannot be viewed by the sender or does not accept their additions, the message MUST be filed as a new page in the address's collection. Responses MUST NOT let a sender tell a page they cannot view from one that does not exist.

#### Confirmations to the sender

- **FR-030**: After filing, the system MUST send a confirmation to the sender's Outline account email, never to a reply address given in the message, containing the page title and a link and, for additions, the paragraph just above the new section. If a requested addition became a new page, it MUST say so.
- **FR-031**: A verified sender MUST be told when their message permanently failed or their comment reply could not be posted, without revealing content or names they may not see.
- **FR-032**: The system MUST NOT send confirmations or notices in response to automatic replies, bounces or its own emails, and MUST mark its own as automatic.

#### Reply by email

- **FR-033**: When the feature is available to the workspace, comment notification emails (new comment, reply, mention, including group mention) MUST carry a reply address `reply+<thread-token>@<inbound domain>`, replacing the commenter's personal address currently used for replies.
- **FR-034**: The thread token MUST identify one thread, be unguessable without the server's secret, be the same for everyone notified, survive changes of letter case, and fit email address length limits.
- **FR-035**: A reply MUST be posted in the thread, as the verified sender, only if that person can currently view and comment on the page under workspace, collection and page rules. It MUST NOT be posted if the thread or page is deleted or the page is archived.
- **FR-036**: Quoted text and signatures MUST be removed from replies. Attachments to comment replies are not added.
- **FR-037**: A reply to a resolved thread MUST reopen it.
- **FR-038**: Comment notifications MUST keep their current message identifiers and threading references.

#### Receiving mail from providers

- **FR-039**: Instance operators MUST be able to connect one provider, Amazon SES or Mailgun, using environment variables only. The feature MUST be off until provider and inbound domain are set, and incomplete security settings MUST stop mail being accepted, with a clear message to the operator.
- **FR-040**: Every provider notification MUST be authenticated before it is stored, processed or causes any outbound request. Unauthenticated ones MUST be refused.
- **FR-041**: For SES, the system MUST accept notifications and confirm subscriptions only for topics the operator has listed. Several topics, in different regions and accounts, MUST be supported so that failover topics can be listed ahead of time.
- **FR-042**: For SES, signing certificates and subscription confirmations MUST be fetched only over secure connections from genuine Amazon notification hosts (commercial, GovCloud and China). Any alternative for local testing MUST be impossible to use in production.
- **FR-043**: For Mailgun, signed requests up to 24 hours old MUST be accepted so provider retries succeed. Because the signature does not cover the message details, a signed request MUST be usable for only one message: a reuse MUST never cause different content to be processed.
- **FR-044**: Large SES messages MUST be read only from storage locations the operator has listed for inbound mail, and never from Outline's own file storage area. A location named in a notification is not trusted by itself.
- **FR-045**: Stored Mailgun messages MUST be fetched only from Mailgun's own hosts or hosts the operator has explicitly listed, such as a self-hosted relay's storage. The Mailgun API key MUST be sent only to Mailgun's hosts, and redirects MUST NOT bypass these rules.
- **FR-046**: Accepted notifications MUST be acknowledged promptly and processed in the background. Failed processing MUST be retried three times with increasing delay.
- **FR-047**: Processing MUST be idempotent per destination, sender and message identifier, so redelivery or retry never creates duplicates and one sender cannot suppress another's message.
- **FR-048**: The system MUST limit message size, attachment count and processing effort per message, and MUST limit message rates per sender, address and workspace and on the receiving endpoints. Limited messages appear in the delivery log.

#### Delivery log, administration and observability

- **FR-049**: Only collection managers MUST be able to read the collection's delivery log (**⋯ → Email to collection → Recent messages**), showing time, sender, subject, outcome, SPF/DKIM/DMARC as reported, and a link to the page if the reader can view it. Outcomes are: Filed, Added to page, Waiting for confirmation, Not confirmed, Unknown sender, No access, Address turned off, Rejected (automatic message or limit), Failed.
- **FR-050**: Log entries MUST be deleted after 30 days. Content of dropped messages MUST be discarded once the outcome is decided, of held messages on rejection or expiry, and of failed messages within 30 days. Comment replies MUST NOT appear in collection logs.
- **FR-051**: Workspace admins MUST be able to turn the feature off for the workspace (on by default). While off, no mail to its addresses is filed and notifications carry no reply address.
- **FR-052**: On cloud, availability MUST be controllable per workspace for a staged rollout.
- **FR-053**: Turning on, regenerating and turning off an address MUST be recorded in the audit trail. Pages, additions and comments from email MUST produce the normal events, marked as coming from email.
- **FR-054**: Operators MUST be able to see messages received, filed, held and dropped per provider, median processing time and top drop reasons, and trace a message by its provider and message identifiers. Logs MUST NOT contain message bodies, secrets, or usable confirmation links.
- **FR-055**: A setup guide MUST cover both providers, listing internal hosts, and how forwarding affects sender verification.

### Key Entities

- **Collection email address**: The address of one collection: its unique local part, who turned it on (for audit only), when it last received mail, and whether it is active or replaced. At most one active per collection.
- **Inbound message**: One received message for one destination: provider, message identifier, claimed sender, recipient, subject, reported checks, verification result, outcome and reason, matched user, and resulting page or comment. Kept 30 days.
- **Held message**: An inbound message waiting for its claimed sender to confirm, with a single-use confirmation that expires after 7 days.
- **Original message**: The complete message as received, privately stored and tied to the page (and section) it produced. Outlives the log entry.
- **Email origin**: The record on a page or section of who sent it and which message it came from.
- **Page email setting**: Whether a page accepts additions by email from people who can view but not edit it.
- **Comment thread reply address**: The address identifying a thread; it carries no permission.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 25% of active cloud workspaces have at least one collection address within 60 days of general availability.
- **SC-002**: The median time from a verified message reaching the provider to its page existing is under 30 seconds.
- **SC-003**: Within 90 days, 15% of comment replies in workspaces with notifications on come from email.
- **SC-004**: Fewer than 1% of messages to valid addresses end as "Failed".
- **SC-005**: A new operator following the guide receives a first test message as a page in under 10 minutes, with either provider.
- **SC-006**: In testing, 100% of messages with a forged sender produce no page, addition or comment unless the account holder confirms them.
- **SC-007**: In testing across every role and access combination, no one can open a page, file, original message, title or excerpt through this feature that they could not open in the app.
- **SC-008**: In testing, 100% of forged, replayed or unlisted-source provider notifications result in no stored content and no outbound request, and message content causes no request to an unlisted internal host.
- **SC-009**: No genuine message from an active user with access is lost because mail checks failed: every one is either filed or offered for confirmation, and at least 90% of confirmed messages are filed within 30 seconds of confirming.
- **SC-010**: Delivering the same message 10 times yields exactly one page, section or comment.
- **SC-011**: A manager can turn on email for a collection and copy its address in under 30 seconds.

## Assumptions

### Decisions that change the PRD

These PRD statements conflict with its own goals (mainly G3 "Collections stay the unit of access" and G5 "Clear attribution") or with how the repository works today. Each was resolved without a reviewer available.

| PRD | Problem | Decision here |
|-----|---------|---------------|
| §5, FR-12, §8.4: `From` identifies the person; mail checks never affect filing | `From` is freely forgeable. The email sign-in link is not equivalent: it proves control of the mailbox. | Unverified mail is held for one-step confirmation by the account holder. It is never bounced, which keeps Halden's requirement (FR-007 to FR-010). Cost: the roughly 23% of Halden's internally forwarded mail that fails DMARC may need confirming, unless SPF or DKIM still passes for the sender's domain. |
| FR-14, §8.4: viewers' mail is filed as the person who turned on the address | Misattributes content and uses a manager's permissions for someone else's input, even after that manager leaves. | Viewers can still file, but as themselves, under a narrow grant made by turning email on (FR-013, FR-014). |
| FR-9, FR-10, §11: anyone who can see the address's collection can add to any page | Lets people change pages they cannot edit or even see, and the confirmation would quote private content back. | The sender must be able to view the page, and either edit it or the page must opt in to email additions (FR-026, FR-027). Cross-collection and read-only logs still work. |
| FR-6: original stored with the profile-picture preset | That preset makes files publicly readable. | Private storage with a page access check on each request (FR-021, FR-022). Quick opening is kept as a goal, without a public link. |
| FR-5: image copying uses the OIDC discovery outbound settings | Those allow every private address, which is acceptable for an operator-chosen host but not for links in email. | The operator lists internal hosts; Outline already has such an allowlist (FR-019). Corvid lists its Jira, build server and wiki. |
| §8.2 SES: trust the certificate and subscription links in the message; do not ask for topics | Anyone could sign with their own certificate or topic, and make Outline call any address. | Amazon hosts only, and an operator list of topics (FR-041, FR-042). This adds one setting; DR topics are listed in advance. |
| §8.3: read whatever bucket or `message-url` the notification names | Could expose stored files, internal services and the Mailgun API key. | Listed locations and hosts only (FR-044, FR-045). Corvid lists its MinIO. |
| §8.2 Mailgun: signature and 24-hour window only | The signature covers only the timestamp and token, so a captured one could carry other content for a day. | The window is kept; each signed request is single-use (FR-043). |
| §9: original reachable through a log row kept 30 days; one email origin per page | The original would become unreachable after 30 days, and pages with several added emails would lose earlier origins. | Originals and origins are tied to the page and section (FR-015, FR-021). |

### Resolved open questions

- **Resolved threads**: a reply reopens the thread (the PRD's leaning).
- **"Re:/Fwd:" in titles**: kept, as in PRD FR-3 and Flow A.
- **Optional confirmation emails per user**: not in this release; filing confirmations are always sent.
- **Mailing-list archive mode and per-collection templates**: out of scope.

### Other assumptions

- "Can see the collection" means being able to view its pages, so an admin who has not joined a private collection can manage its address but cannot send to it. This narrows the PRD's admin row for that case.
- Personal collections do not get addresses in this release, because they have no Overview page or members.
- A 7-day hold and the confirmation-email limit are initial values chosen here; exact size, count and rate limits are set in planning.
- Trusting particular forwarders or forwarding chains, to reduce confirmations, is a possible follow-up and not in this release.
- A self-hosted relay must report mail check results that the operator trusts; without them its messages are held for confirmation.
- Listing an internal host lets any sender with access cause image downloads from it. Operators accept this by listing the host, and the guide says so.

### Scope boundaries

- Not included: filing mail from people without an account, composing or sending pages as email, editing or deleting content by email, and tools for AI assistants (MCP).

### Dependencies and constraints for planning

- Names fixed by the PRD: settings `INBOUND_EMAIL_PROVIDER` (`ses` or `mailgun`), `INBOUND_EMAIL_DOMAIN`, `MAILGUN_API_KEY`, `MAILGUN_WEBHOOK_SIGNING_KEY`; receiving endpoints `/email/inbound/ses` and `/email/inbound/mailgun`; methods `emailAddresses.info`, `.create`, `.regenerate`, `.delete` and `inboundMessages.list`, `.original`; audit events `email_addresses.create`, `.regenerate`, `.delete`; event marker `data.source = "email"`; cloud flag `inboundEmail`. New settings are needed for allowed SES topics, inbound storage locations and extra message hosts.
- **Reply parsing**: the PRD refers to an existing reply-parsing library, but none was found among the repository's dependencies. One must be chosen or written. A MIME parsing library is already present.
- **File access**: today private files can be opened by any member of the workspace who has the link, by design. FR-022 and FR-023 need a page-level check for files from email, which generic file links must not bypass. Planning must also cover pages that are moved, duplicated or shared.
- **Thread token**: the notification pixel token is a one-way hash looked up alongside an id, and at 64 characters it does not fit in the local part of an address after `reply+`. The same construction therefore cannot be used unchanged, and the thread must be recoverable from the address.
- The relevant provider accounts, DNS records and inbound domain are set up by the operator (or by Outline for cloud).
- Target dates from the PRD: cloud beta 18 January 2027 (Stories 1, 2, 3 and 5, with the receiving protections of Story 6), additions and delivery log 12 February, feature freeze 12 March, general availability 6 April 2027 in 1.15.
