# Feature Specification: Email to Outline

**Feature Branch**: `001-email-to-outline`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Email to Outline, draft v0.7 (2 December 2026), target release 1.15. Two ways to get things into Outline without opening it: (1) collection email addresses, where mail sent or forwarded to a collection's address becomes a page in that collection, or is added to the bottom of an existing page with `+<page>`; (2) reply by email, where a reply to a comment notification lands in the comment thread. Both run on the mail providers customers already use, Amazon SES and Mailgun."

> Several PRD statements are changed here because, as written, they conflict with the PRD's own goal G3 ("collections stay the unit of access") or with how the product works today. Each change is listed under [Departures from the PRD](#departures-from-the-prd) for product review.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Turn on email for a collection (Priority: P1)

Marco manages the Operations collection. He opens **⋯ → Email to collection**, switches it on, and gets an address to share. If the address leaks, he regenerates it and the old one stops working at once.

**Why this priority**: Nothing can be sent until an address exists, and the manager's decision to turn it on is what permits people to contribute by email.

**Independent Test**: Turn email on, view and copy the address as different roles, regenerate it, turn it off, and check who can do each and which addresses still accept mail.

**Acceptance Scenarios**:

1. **Given** a collection manager and a collection with email off, **When** they switch email on, **Then** they see a unique address with a copy button and the text "Anyone who can see this collection can send email here".
2. **Given** email is on, **When** anyone who can see the collection opens its menu or Overview tab, **Then** they can see and copy the address.
3. **Given** a person who can see but not manage the collection, **When** they try to turn email on or off, regenerate the address, or read the delivery log by any route, **Then** they are refused.
4. **Given** a person who cannot see the collection, **When** they ask for its address, **Then** they are refused without learning whether email is on.
5. **Given** an address has been regenerated or turned off, **When** mail arrives at the old address, **Then** nothing is filed.

---

### User Story 2 - Forward an email into a collection (Priority: P1)

Dana forwards a vendor notice to the Operations address. A page appears in the collection with the email's subject, formatted body, images and PDF. It shows that Dana sent it, and Dana gets a confirmation with a link.

**Why this priority**: This is the core value of the feature and the most-requested part.

**Independent Test**: Forward an email with a table, list, links, an embedded image, a linked image and a PDF from a member's mailbox, then compare the page with the email.

**Acceptance Scenarios**:

1. **Given** Dana can add pages to Operations, **When** she forwards an email that is verified as coming from her address, **Then** a published page appears at the top level with her as creator, the subject as title ("Fwd:" kept) and the converted body.
2. **Given** the email has attachments, embedded images and linked images, **When** it is filed, **Then** the attachments are file blocks at the end of the page and both kinds of image are stored in Outline.
3. **Given** a teacher with view-only access to the collection, **When** they forward a newsletter to its address, **Then** a page is created in that collection only, and its header and history show the teacher as the sender.
4. **Given** the sender's address matches no active account in the workspace, **When** the message arrives, **Then** nothing is filed, no reply is sent, and the log shows "Unknown sender".
5. **Given** the sender has an account but cannot see the collection, **When** the message arrives, **Then** nothing is filed and the log shows "No access".
6. **Given** a page created from email, **When** someone who can read it chooses **View original message**, **Then** they get the exact message; **When** someone who cannot read the page tries the same link, signed in or not, **Then** they are refused.
7. **Given** the same message is delivered twice by the provider, **When** both are processed, **Then** only one page exists and one confirmation is sent.

---

### User Story 3 - Confirm a message that cannot be verified (Priority: P1)

Mikkel's company forwards mail through rules that break the usual mail checks. When a message claims to be from him but this cannot be verified, Outline neither files it nor loses it. It emails Mikkel, at his account address, to ask whether he sent it. One click files it.

**Why this priority**: The visible sender of an email is trivially forged. Without this step anyone who learns an address could create pages or post comments in a colleague's name. Rejecting such mail instead would break customers like Halden Freight, where 23% of internally forwarded mail fails these checks.

**Independent Test**: Send a message with a member's `From` address that fails verification. Check that nothing appears until that member confirms, and that it is then filed normally.

**Acceptance Scenarios**:

1. **Given** a message whose `From` address belongs to a member but is not verified, **When** it arrives, **Then** nothing is filed, posted or fetched from links in it, the log shows "Waiting for confirmation", and that member's account address receives a confirmation request.
2. **Given** a confirmation request, **When** the member opens it and presses the confirm button, **Then** the message is processed exactly as a verified one, with permissions checked again at that moment.
3. **Given** a confirmation request, **When** a mail scanner or preview merely opens its link, **Then** nothing is filed.
4. **Given** a confirmation request, **When** the member chooses "I didn't send this" or does nothing for 7 days, **Then** the message content is deleted and nothing is filed.
5. **Given** a message whose checks pass only for a domain unrelated to its `From` address, **When** it arrives, **Then** it is treated as unverified.

---

### User Story 4 - Reply to a comment from the mail client (Priority: P2)

Leila gets "Marco commented on Q2 brand guidelines" on her phone, replies "Yes, approved", and her reply appears in the thread.

**Why this priority**: High demand and independently valuable, but it relies on the same intake and sender verification as stories 2 and 3.

**Independent Test**: Reply to a comment notification from the recipient's mailbox and check the thread, author and notifications. Repeat from an account without access to the page.

**Acceptance Scenarios**:

1. **Given** Leila can comment on the page, **When** she replies from her account address, **Then** only her new text is added to the thread, authored by her, and thread subscribers are notified as usual.
2. **Given** the notification was forwarded to a colleague, **When** the colleague replies, **Then** it is posted as the colleague if they can currently read and comment on that page, and otherwise not posted.
3. **Given** a person who has since lost access to the page, **When** they reply to an old notification, **Then** nothing is posted and nothing about the page or thread is revealed.
4. **Given** commenting is disabled for the workspace or the collection, or limited so that this person cannot comment, **When** they reply, **Then** nothing is posted.
5. **Given** a resolved thread, **When** a permitted reply arrives, **Then** it is posted and the thread is reopened.

---

### User Story 5 - Add an email to a running log (Priority: P2)

Dana keeps "Vendor notices 2027". She sends each notice to the collection address with the page's id after a `+`, and it is added at the bottom under a heading with the date and subject. She can let people who only have view access add to it by email too.

**Why this priority**: 21% of `email-in` tickets describe a running log. It extends story 2.

**Independent Test**: Send mail to the `+<page>` address as an editor, as a viewer with and without the page's opt-in, and as someone who cannot see the page.

**Acceptance Scenarios**:

1. **Given** Dana can edit the page, **When** she sends to `<address>+<page>`, **Then** a section with date, subject, sender and converted body is added at the bottom and everything already on the page is unchanged.
2. **Given** the page is in a different collection of the same workspace, **When** Dana can see the address's collection and edit the page, **Then** the section is added there.
3. **Given** a sender who can view but not edit the page, **When** someone who manages the page has turned on "People who can view this page can add to it by email", **Then** the section is added and attributed to the sender.
4. **Given** the same sender and the setting is off, **When** they send to the page, **Then** the page is untouched, the message is filed as a new page in the address's collection, and the confirmation says so.
5. **Given** a page id that does not exist, belongs to another workspace, or that the sender cannot see, **When** the message arrives, **Then** it is filed as a new page in the address's collection, with the same confirmation text in all three cases.
6. **Given** a section was added, **When** the confirmation is sent, **Then** it links to the page and quotes the paragraph above the new section.
7. **Given** other people are editing the page, **When** an email is added, **Then** nobody's changes are lost.

---

### User Story 6 - Connect a mail provider on a self-hosted instance (Priority: P2)

Ji-woo runs Outline on a private network and connects Amazon SES, or a Mailgun-compatible relay, by setting environment variables and following a short guide.

**Why this priority**: Self-hosted customers cannot use the feature otherwise. The cloud needs the same provider connection, configured by our own operators.

**Independent Test**: Follow the guide on a clean instance with each provider, send a small and a large message, then send forged provider notifications and confirm that they are refused.

**Acceptance Scenarios**:

1. **Given** provider and domain are not configured, **When** anyone uses the instance, **Then** no email-to-Outline option or reply address appears and the intake endpoints accept nothing.
2. **Given** SES is configured with the operator's AWS account, **When** the operator subscribes the instance to their topic, **Then** the subscription is confirmed automatically.
3. **Given** a correctly signed notification from an AWS account the operator has not listed, **When** it arrives, **Then** it is refused, and no address in it is visited.
4. **Given** the operator moves their topic to another region in the same AWS account, **When** mail arrives, **Then** it is processed without reconfiguration.
5. **Given** a notification that says the message is stored on a host or in a bucket that is neither the provider's nor listed by the operator, **When** it arrives, **Then** nothing is requested from there and no credentials are sent.
6. **Given** the operator has allowed specific private network addresses, **When** an email links to images on them, **Then** the images are copied; images on any other private address are not requested.

---

### User Story 7 - See what happened to a message (Priority: P3)

Marco opens **⋯ → Email to collection → Recent messages** to find out why a colleague's email did not show up.

**Why this priority**: Important for support and trust, but mail can be filed without it.

**Independent Test**: Produce each outcome and check that the log shows it to managers only.

**Acceptance Scenarios**:

1. **Given** messages with different outcomes, **When** a manager opens the log, **Then** each shows time, sender, subject, outcome, mail checks and, where applicable, a link to the page.
2. **Given** a message was added to a page the manager cannot see, **When** they view the log, **Then** the outcome is shown without the page's title or link.
3. **Given** an entry is older than 30 days, **When** the log is opened, **Then** it is gone, but the original message is still available from the page.

---

### User Story 8 - Turn the feature off for a workspace (Priority: P3)

A workspace admin decides that content must not arrive by email and turns "Email to Outline" off.

**Why this priority**: Needed for governance before general availability.

**Independent Test**: Turn the setting off, send mail to an existing address and an existing reply address, and trigger a comment notification.

**Acceptance Scenarios**:

1. **Given** the setting is off, **When** mail arrives at any of the workspace's collection or reply addresses, or someone confirms a held message, **Then** nothing is filed or posted.
2. **Given** the setting is off, **When** a comment notification is sent, **Then** it has no Outline reply address and behaves as it did before this feature.
3. **Given** the setting is turned back on, **When** mail arrives at a previously active address, **Then** it works again unchanged.

### Edge Cases

**Content**

- No subject: the title is "Email from <sender name>, <date>". A subject longer than a page title allows is shortened.
- No body, only attachments: a page is created with just the attachments.
- An attachment is over the upload limit: the rest is filed, and the page and confirmation name the omitted file.
- A linked image cannot be copied, is not an image, or is over a limit: the page is still filed with a plain link in its place, never an image that loads from the sender's server.
- The converted body is too large for a page: the message fails with a clear reason and the sender is told.
- The message contains scripts, unsafe links, or text that looks like an Outline mention, template variable or link to an internal file: it is treated as inert content; nobody is notified and nothing is looked up using anyone's access.

**Addressing**

- One message sent to several Outline addresses: each is handled separately.
- The Outline address is in Bcc or was reached through a forwarding rule or group: the address the provider delivered to is used, not the visible "To".
- A mail system lower-cases the page id: an exact match is tried first, then a case-insensitive one if it identifies a single page; otherwise the page counts as not found.
- The collection's name has no Latin letters, is very long, or changes later: the address is still valid, leaves room for `+<page>`, and does not change on rename.
- The target page is a draft, template, archived or deleted: it counts as not found.

**People**

- The person who turned on the address is suspended, removed or can no longer add pages: mail from people who can add pages themselves still works; mail from view-only senders is not filed until another manager takes the address over.
- `From` contains several addresses, or matches several accounts: treated as unknown sender.
- A group rewrites `From` to its own address: unknown sender, unless that address belongs to an account.
- The sender's access changes between sending and processing or confirming: access at the time of filing decides.

**Mail behaviour**

- Out-of-office and other automatic replies to a notification are never posted as comments. Outline never answers automatically generated mail, and ignores mail it sent itself, so mail loops cannot form.
- A reply is empty once quotes and signature are removed: it is not posted and the sender is told.
- The thread or page of a reply address has been deleted: nothing is posted.
- Someone floods an address, or uses forged messages to trigger many confirmation requests: limits apply (FR-037, FR-038).
- Processing fails halfway and is retried: no duplicate page, section, comment, file or confirmation results.

## Requirements *(mandatory)*

### Functional Requirements

**Collection addresses**

- **FR-001**: Collection managers (Manage permission on the collection, or workspace admins who can manage it) MUST be able to turn email on and off, regenerate the address, and take over responsibility for it. Nobody else may.
- **FR-002**: Each collection MUST have at most one active address of the form `<collection-slug>-<token>@<inbound domain>`, where the token is 10 unpredictable lowercase letters and digits. Addresses MUST be unique across the instance and matched case-insensitively.
- **FR-003**: Regenerating MUST invalidate the old address immediately, including for messages received but not yet filed. Turning email off MUST do the same; turning it on again creates a new address. Old addresses MUST never be reissued.
- **FR-004**: Everyone who can see the collection, and nobody else, MUST be able to see and copy the address from the collection menu and from a "Send email to this collection" footer on the Overview tab. It MUST NOT appear on publicly shared versions of the collection.
- **FR-005**: An archived or deleted collection MUST NOT accept mail.

**Who a message is from**

- **FR-006**: The sender MUST be the single `From` address of the message, matched case-insensitively and exactly to one active account in the workspace that owns the address. Suspended, deleted and not-yet-accepted invited accounts do not match. Other headers such as `Reply-To` or `Sender` MUST NOT be used to identify the sender.
- **FR-007**: A message MUST count as verified only if the provider's mail checks establish that the domain in the `From` address authorised it (a DMARC pass, or an SPF or DKIM pass for a matching domain). Results MUST come from the provider's own report, never from headers the sender could have written. Missing or inconclusive results count as unverified.
- **FR-008**: A message from a matched but unverified sender MUST be held rather than filed or rejected. A confirmation request MUST go to the matched account's address only, naming the subject and time received. It MUST NOT be sent if the sender would have been refused anyway.
- **FR-009**: Confirming MUST require an explicit action after opening the link, work once, apply only to that message, expire after 7 days, and need no sign-in. Declined or expired messages MUST have their content deleted.
- **FR-010**: Messages from unknown senders MUST NOT be filed, and MUST NOT trigger any reply.

**Filing a new page**

- **FR-011**: The sender MUST be able to see the address's collection when the message is filed. If not, the message is dropped and logged as "No access".
- **FR-012**: An accepted message MUST create one published page at the top level of the address's collection, titled with the subject (prefixes such as "Re:" and "Fwd:" kept). The body comes from the HTML version, converted as the existing HTML import does and keeping tables, lists and links, or from plain text when there is no HTML.
- **FR-013**: When the sender can add pages to the collection, they MUST be the page's creator.
- **FR-014**: When the sender can see the collection but not add pages, the page MUST be filed on behalf of the person responsible for the address. This MUST only ever create a new page in that one collection, and only while that person is active and can themselves add pages there. It MUST NOT give the sender any other access, and nothing in the message may be resolved using the responsible person's access.
- **FR-015**: If FR-014 cannot apply because the responsible person no longer qualifies, the message MUST NOT be filed. The log MUST give the reason, the sender MUST be told, and managers MUST see a notice offering to take over without changing the address.
- **FR-016**: The page header MUST read "Sent by <sender> via email". Page history and the activity feed MUST show the sender, including under FR-014, where they also show on whose behalf it was filed. The sender's email address MUST NOT be exposed through the page.

**Attachments, images and the original message**

- **FR-017**: Attachments within the workspace's upload size limit MUST be added as file blocks at the end of the new content. Larger ones MUST be omitted and named.
- **FR-018**: Embedded images MUST be stored with the page. Linked images MUST be copied into Outline; if that is not possible, a plain link is left instead.
- **FR-019**: Copying linked images MUST only request public internet addresses, plus private addresses the instance operator has explicitly allowed through the instance's existing private-address allow-list. This MUST also hold for redirects. On the cloud, private addresses MUST never be requested. Only images are kept, with limits of 100 images per message, the upload size limit per image, and 2 minutes in total.
- **FR-020**: Attachments and images from email MUST be stored privately with the same protection as files added to a page by hand. They MUST never be stored at a publicly readable location.
- **FR-021**: The exact original message MUST be kept privately for as long as the page exists, and permanently deleted with it. Every request to open it MUST check that the person is signed in and can currently read the page. It MUST NOT be reachable through a public share, a general file link, or any lasting public link.
- **FR-022**: **View original message** MUST be available for created pages and for each section added by email. Opening it MUST NOT run or load anything contained in the message.

**Adding to an existing page**

- **FR-023**: Mail to `<address>+<page>`, where `<page>` is the 10-character page id or the full page slug, MUST be added to the bottom of that page when FR-024 allows it. Existing content MUST NOT change, and simultaneous edits MUST NOT be lost.
- **FR-024**: Adding MUST require all of: the sender can see the address's collection; the page is a live, published page in the same workspace; the sender can read the page; and the sender can either edit the page or the page has opted in under FR-025.
- **FR-025**: People who can manage a page's sharing MUST be able to turn on "People who can view this page can add to it by email". It MUST be off by default, and it allows appending by email only.
- **FR-026**: Each added section MUST have a heading with date and subject, the sender's name, the converted body, and its attachments. The addition MUST be attributed to the sender in page history. Dates use the sender's time zone, or UTC if unknown.
- **FR-027**: If FR-024 is not met but the sender can see the address's collection, the message MUST be filed as a new page there under FR-012 to FR-016. The confirmation MUST NOT distinguish a page that does not exist from one the sender cannot see.

**Confirmation email**

- **FR-028**: After filing or adding, a confirmation with the page title and a link MUST go to the sender's account address, never to an address taken from the message. For additions it MUST also quote the paragraph above the new section, unless the workspace has turned off content previews in emails or the sender can no longer read the page.
- **FR-029**: When a message from a verified or confirmed sender cannot be filed or posted, the sender MUST be told in general terms, without revealing the existence, title or content of anything they cannot see. Senders refused under FR-011 receive no reply.

**Reply by email**

- **FR-030**: Emails about a new comment, a reply, or a mention in a comment (including group mentions) MUST carry a reply address identifying the thread, when the feature is on. They MUST keep their current threading headers. The address may be the same for everyone notified, MUST NOT be guessable or alterable to point to another thread, and MUST survive lower-casing.
- **FR-031**: Holding a reply address MUST NOT grant anything. A reply is posted only if the sender passes FR-006 to FR-009 and can currently read and comment on that page under the workspace's and collection's commenting rules.
- **FR-032**: The reply MUST be posted in the thread as the sender, without quoted text or signature, and notify subscribers as usual. A reply to a resolved thread MUST reopen it.

**Delivery log and workspace control**

- **FR-033**: Collection managers MUST see a log of messages sent to the collection's current and former addresses with time, sender, subject, outcome, SPF/DKIM/DMARC results and page link. Outcomes are: Filed, Added to page, Waiting for confirmation, Not confirmed, Unknown sender, No access, Address turned off, Failed (with reason). Page details MUST be hidden if the manager cannot read the page. Member email addresses MUST follow the workspace's email visibility setting.
- **FR-034**: Log entries MUST be deleted after 30 days. Content of messages that were not filed MUST NOT be kept once their outcome is final. Comment replies MUST NOT appear in collection logs.
- **FR-035**: Workspace admins MUST be able to turn "Email to Outline" on or off for the workspace (default on). Off takes effect immediately for intake, held messages and reply addresses, and hides the feature.

**Intake and reliability**

- **FR-036**: The same message delivered or retried more than once to the same recipient address, including its `+<page>` part, MUST take effect once. A held, dropped or forged message MUST NOT prevent a genuine one from being processed. Failed processing MUST be retried three times with increasing delays.
- **FR-037**: Intake MUST enforce limits while reading, covering overall message size, number of parts and nesting, and rate limits per provider connection, per address (300 messages per hour) and per sender (60 per hour).
- **FR-038**: No person may receive more than 10 confirmation requests per hour because of held messages; further ones MUST be combined.
- **FR-039**: Automatically generated replies MUST NOT be posted as comments, Outline's own mail MUST be ignored, and no email may be sent in response to automatically generated mail.

**Provider connection**

- **FR-040**: Operators MUST be able to connect either Amazon SES or Mailgun by configuration. Without a provider and domain, or with an incomplete configuration, the feature MUST be off, and an incomplete configuration MUST be reported to the operator.
- **FR-041**: Every provider notification MUST be proven genuine before anything in it is acted on, stored or visited. This includes SES subscription confirmations.
- **FR-042**: For SES, the operator MUST list the AWS account or accounts they send from, and notifications from any other account MUST be refused even if validly signed. Signing certificates and subscription links MUST only be fetched over a secure connection from Amazon's own notification service hosts, in any AWS partition. A local emulator may be used only in non-production environments.
- **FR-043**: For Mailgun, each notification MUST be validated with the signing key, be no more than 24 hours old, and be accepted only once, while allowing the provider to retry one that was not accepted.
- **FR-044**: Full messages MUST only be fetched from the provider's own storage hosts, or from storage locations the operator has listed (S3 buckets for SES, relay storage hosts for Mailgun). Provider credentials MUST only be sent to the provider's own hosts, and redirects MUST NOT lead elsewhere. A listed relay host may be on a private network.
- **FR-045**: Intake MUST acknowledge a genuine notification only once it has been durably recorded, and before slow processing starts.

**Rollout and measurement**

- **FR-046**: On the cloud the feature MUST be enabled per workspace for the beta and for all workspaces at general availability.
- **FR-047**: Turning on, regenerating, taking over and turning off an address MUST be recorded as audit events. Pages, additions and comments from email MUST produce the usual events, marked as coming from email and identifying the sender.
- **FR-048**: Operators MUST be able to see messages received, filed, held, dropped and failed per provider, median processing time and top drop reasons, and trace one message by provider request id and Message-ID. Logs MUST NOT contain message bodies, reply addresses, confirmation links or credentials.
- **FR-049**: A setup guide for both providers MUST be published on the documentation site.

### Key Entities

- **Collection email address**: Belongs to one collection and workspace. Has its address, the person responsible for it (who turned it on, regenerated it or took it over), when it last received mail, and whether it is active. Former addresses are remembered so they stay dead and their mail can be explained in the log.
- **Inbound message**: One delivery to one recipient address. Records provider, message identity, sender address, subject, mail checks, outcome and reason, matched sender, the person it was filed on behalf of, and the resulting page or comment. Kept for 30 days.
- **Held message**: An inbound message waiting for confirmation, with its content and expiry. Its content is removed when it is confirmed and filed, declined, or expired.
- **Original message**: The exact message as received. Belongs to a page created or extended by email and lives as long as the page, independently of the log entry. A page can have several.
- **Email attribution**: The link between a page or added section and its sender, separate from who it was filed on behalf of.
- **Page email opt-in**: A page's setting that lets people with view access add to it by email.
- **Thread reply address**: Identifies one comment thread. It carries no permission.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 25% of active cloud workspaces have at least one collection address within 60 days of general availability.
- **SC-002**: The median time from a verified message reaching the provider to the page being visible is under 30 seconds.
- **SC-003**: 15% of comment replies in workspaces with notifications on come from email within 90 days of general availability.
- **SC-004**: Fewer than 1% of messages to valid addresses end as "Failed".
- **SC-005**: No message with a forged or unverifiable sender results in a page, section or comment without confirmation by the account's owner, across the full set of forgery test cases.
- **SC-006**: In access tests covering every role, no one can open a page, original message or quoted excerpt that they could not already read, nor change a page they may not edit unless that page has opted in.
- **SC-007**: 100% of legitimate messages from matched senders that fail mail checks because of forwarding can be filed with a single confirmation; none are silently lost.
- **SC-008**: An operator following the guide on a self-hosted instance files a first email in under 10 minutes with either provider, given an existing provider account and domain.
- **SC-009**: 90% of managers in usability tests turn on email and copy the address in under 1 minute without help.
- **SC-010**: Redelivering or retrying any message never produces a duplicate page, section, comment or confirmation.

## Assumptions

### Departures from the PRD

| PRD | This spec | Why |
| --- | --- | --- |
| §8.4: failed mail checks never stop a message being filed | Unverified mail is held until the account owner confirms it (FR-007 to FR-009) | `From` is freely forgeable and collection addresses are widely known, so anyone could act as any member. Nothing is bounced, so forwarding setups keep working. It adds a confirmation click for some mail. |
| FR-6: original stored like profile pictures | Stored privately, page access checked on each open (FR-021) | In this product, profile pictures are publicly readable by link, which contradicts G3. |
| FR-9, FR-10, §11: anyone who can see the address's collection can add to any page | The sender must be able to read the page, and to edit it unless the page opts in (FR-024, FR-025) | Otherwise people could change pages, and through the quoted paragraph read pages, that they have no access to. The opt-in keeps read-only logs possible. |
| FR-14: pages by viewers are filed as the address owner | Kept, but limited to new pages in that collection, ended when the owner loses access, and always attributed to the sender (FR-014 to FR-016) | Prevents borrowed access from outliving or exceeding the owner's own, and meets G5. |
| FR-17, FR-18: thread token plus workspace commenting rules | Current access to the page is also required (FR-031) | The shared token travels with forwarded notifications. |
| FR-5: images use the OIDC discovery outbound settings | Uses the operator's private-address allow-list (FR-019) | OIDC discovery allows every private address because an operator chose the URL. Here the URL comes from an email, so any sender could probe the internal network. Corvid lists its image hosts once. |
| §8.2: no account ids asked for; links in SES messages are trusted | The operator lists AWS account ids, and only Amazon hosts are contacted (FR-042) | Anyone can create a validly signed topic in their own AWS account. Account ids stay the same when topics move between regions, so DR drills are unaffected. |
| §8.3: fetch whatever location the notification names | Only provider hosts and operator-listed locations (FR-044) | Mailgun's signature does not cover the URL, so the API key could be sent to an attacker. Corvid lists its MinIO host. |
| §9, §10: originals are opened through a log entry deleted after 30 days | The original's life is tied to the page (FR-021) | Otherwise **View original message** would stop working after 30 days. |

### Decisions on open questions and gaps

- **Resolved threads** are reopened by a reply, as the PRD leans. Today a reply to a resolved thread stays resolved, so this is new behaviour for email replies only.
- **"Re:" and "Fwd:"** are kept in titles for everyone in this release.
- **The confirmation email** is not optional in this release; it also alerts people to mail filed in their name.
- **Mailing-list archive mode, per-collection templates, MCP tools and outbound composing** are out of scope.
- **Group-rewritten senders**: some groups replace `From` with the group's address. Such mail is not matched to a person in this release. Forwarding directly to the collection address is the supported alternative, and the setup guide says so.
- **Automatic forwarding that keeps an external `From`** (for example a rule redirecting a vendor's mail unchanged) also ends as "Unknown sender", because the PRD excludes mail from people without an account.
- **Original messages of comment replies** are not kept; only the posted text is.
- **Moving or duplicating a page**: originals follow a moved page and its new access rules; they are not copied to duplicates.
- **Numerical limits** without a PRD value (7-day hold, image, rate and confirmation limits) are initial values chosen here.

### Findings in the current product

- The PRD refers to an "existing reply-parsing library". None was found in the repository, so planning must select one or build this.
- The PRD places the workspace switch under **Settings → Features**, which does not exist. It is assumed to go in **Settings → Security**, next to the commenting and sharing switches.
- Comment notifications currently direct replies to the commenter's own mailbox when email visibility allows. With this feature on, replies go to the thread instead.
- Files on pages are currently available to any signed-in workspace member who has the file's unguessable link, regardless of page access. Attachments and images from email follow this existing rule, so G3 is met only to the same degree as for files added by hand. Original messages get the stricter check in FR-021. Tightening the general rule is a separate decision.

### Dependencies

- Outbound email is configured; confirmation requests and comment notifications depend on it. Without it the feature stays off.
- Operators can receive mail for the inbound domain through SES or Mailgun, and for SES messages over the size a notification can carry, can store them in a bucket that Outline may read.
- Account email addresses are trustworthy, as the existing email sign-in link already assumes.
- Dates follow the PRD: cloud beta 18 January 2027 (stories 1 to 4), adding to pages and the delivery log 12 February, freeze 12 March, general availability 6 April. Sender confirmation (story 3) must be in the beta because stories 2 and 4 depend on it.
