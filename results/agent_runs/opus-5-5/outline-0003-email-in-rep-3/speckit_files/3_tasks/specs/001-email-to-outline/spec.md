# Feature Specification: Email to Outline

**Feature Branch**: `001-email-to-outline`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Email to Outline' (Draft v0.7): collection email addresses that turn forwarded mail into pages or append it to an existing page, reply-by-email for comment notifications, a delivery log for collection managers, and an inbound pipeline built on Amazon SES and Mailgun."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Forward an email into a collection as a new page (Priority: P1)

A workspace member who can see a collection forwards or sends an email (for example a vendor notice) to the collection's email address. A new page appears at the top level of that collection. The subject becomes the title and the body becomes the page content, with tables, lists, links, images and attachments kept. The page shows who sent it ("Sent by Dana Ruiz via email") and offers **View original message**. The sender receives a short confirmation email with a link to the page.

**Why this priority**: This is the core value of the feature (G1). It is the most requested capability, and the other stories depend on the same inbound pipeline. Without it nothing else is useful.

**Independent Test**: With email on for a collection, send a message from a workspace member's own mailbox to the collection address. Check that one page with the expected title, content, attachments and sender attribution appears in the collection, and that the sender gets a confirmation.

**Acceptance Scenarios**:

1. **Given** the Operations collection has email on and Dana (a member with edit access) sends "Fwd: Price change for nitrile gloves" with a PDF attached, **When** the message is processed, **Then** a published page titled "Fwd: Price change for nitrile gloves" exists at the top level of Operations, created by Dana. The PDF appears as a file block at the end of the page, and Dana receives a confirmation email that links to the page.
2. **Given** a message whose HTML body contains a table, a bulleted list, a link and an embedded (`cid:`) image, **When** it is filed, **Then** the page contains the table, the list, the link and the image, and the image is stored in Outline rather than referenced externally.
3. **Given** a message whose body links to an image on a public internet host, **When** it is filed, **Then** the image is copied into Outline and the page shows the copy.
4. **Given** a message with only a plain-text body, **When** it is filed, **Then** the page content is the plain text with paragraphs preserved.
5. **Given** a teacher with a Viewer account on the collection sends a newsletter, **When** it is filed, **Then** the page is created on behalf of the manager who turned on the address, the page header reads "Sent by <teacher> via email", and the teacher receives the confirmation.
6. **Given** a page created from email, **When** a user who can read the page chooses **View original message**, **Then** they can open the original message exactly as it was received. **And When** a user who cannot read the page, or someone who is not signed in, requests the original message or its storage location, **Then** access is denied.
7. **Given** the same message is delivered twice (provider retry or duplicate notification), **When** both are processed, **Then** only one page exists.

---

### User Story 2 - Turn on and manage a collection email address (Priority: P1)

A collection manager (Manage permission on the collection, or a workspace admin) opens **⋯ → Email to collection**, switches email on and gets an address of the form `<collection-slug>-<token>@<inbound domain>`, with a copy button and the explanation "Anyone who can see this collection can send email here". Everyone who can see the collection can copy the address from the collection menu and see it in the footer of the collection's Overview tab. Managers can regenerate the address or turn email off.

**Why this priority**: Story 1 cannot happen until an address exists, so this story ships together with it as the MVP.

**Independent Test**: As a manager, turn email on, copy the address, regenerate it and turn it off. Verify which users can see the address and which actions they are offered, and verify that mail to old or disabled addresses is not filed.

**Acceptance Scenarios**:

1. **Given** a manager on a collection without an address, **When** they switch email on, **Then** exactly one address is created for the collection, its token is 10 random lowercase letters and digits, and the address is shown with a copy action.
2. **Given** a collection with an address, **When** a viewer of the collection opens the collection menu, **Then** they see **Copy email address** but not **Regenerate address** or **Turn off email**.
3. **Given** a user who cannot see the collection, **When** they request the collection's address, **Then** they get no address and nothing that reveals the collection exists.
4. **Given** a manager regenerates the address, **When** mail arrives at the old address afterwards, **Then** it is not filed and the delivery log records "Address turned off".
5. **Given** a manager turns email off, **When** mail arrives at the address, **Then** it is not filed and the delivery log records "Address turned off".
6. **Given** a member with edit access but not Manage permission, **When** they try to turn on, regenerate or turn off the address, **Then** the action is refused.

---

### User Story 3 - Reply to a comment notification from the mail client (Priority: P2)

A user who receives a comment notification email (new comment, reply or mention) hits Reply in their mail client, types a short answer and sends it. The answer appears as a reply in the same comment thread in Outline, authored by that user, and the usual thread notifications go out.

**Why this priority**: This is the second headline capability (G2). It is part of the cloud beta but is independent of collection addresses.

**Independent Test**: Trigger a comment notification to a user, reply to it from that user's mailbox, and verify the reply appears in the thread as that user with quoted text and signature removed.

**Acceptance Scenarios**:

1. **Given** Leila received "Marco commented on Q2 brand guidelines", **When** she replies "Yes, approved" from her account's mailbox, **Then** a reply "Yes, approved" from Leila appears in that thread, without the quoted notification or her signature, and thread subscribers are notified as usual.
2. **Given** a notification is forwarded to a colleague who is a workspace member and can comment on the document, **When** the colleague replies, **Then** the reply is posted as the colleague.
3. **Given** a reply comes from a workspace member who cannot read the document or is not allowed to comment on it, **When** it is processed, **Then** no comment is created.
4. **Given** a reply comes from an address that matches no active user in the thread's workspace, **When** it is processed, **Then** no comment is created.
5. **Given** comment notification emails, **When** they are sent, **Then** they keep their existing threading headers and carry the thread's reply address. **And When** the workspace has turned the feature off or the instance has no inbound provider configured, **Then** they carry no reply address.
6. **Given** a reply to a thread that has been resolved, **When** it is processed, **Then** the reply is added to that thread and the thread is reopened.

---

### User Story 4 - Add an email to the bottom of an existing page (Priority: P2)

A user who keeps a running log page (for example "Vendor notices 2027") sends mail to `<address>+<page id>@<domain>`, using the 10-character id at the end of the page link or the full page slug. The email is added at the bottom of that page under a heading with the date and subject, and existing content is not changed. The confirmation email links to the page and quotes the paragraph just above the new section.

**Why this priority**: 21% of `email-in` tickets ask for running logs. The PRD schedules it after the beta.

**Independent Test**: Create a page in a collection with email on, send a message to `+<page id>` on the collection's address, and verify a new section is appended while existing content is unchanged.

**Acceptance Scenarios**:

1. **Given** the page "Vendor notices 2027" (URL id `Xp3k9LmQ2a`) in the Operations collection, and Dana can edit it, **When** she sends mail to `operations-<token>+Xp3k9LmQ2a@<domain>`, **Then** a heading with the date and subject followed by the converted body is appended to the bottom of the page, and all earlier content is unchanged.
2. **Given** the same page, **When** the address uses the full slug `vendor-notices-2027-Xp3k9LmQ2a`, **Then** the result is the same as with the bare id.
3. **Given** the target page is in the address's collection and the sender can read it but cannot edit it (for example a viewer), **When** they send to `+<page>`, **Then** the section is appended on behalf of the address owner, provided the owner can still edit the page, and is attributed "Sent by <sender> via email".
4. **Given** the `+<page>` id does not match any page, or matches a page the sender cannot read, or matches a page outside the address's collection, **When** the message is processed, **Then** it is filed as a new page in the address's collection, the confirmation does not reveal whether such a page exists, and nothing is quoted from it.
5. **Given** an append succeeded, **When** the confirmation is sent, **Then** it contains the page title, a link and the paragraph immediately above the new section.

---

### User Story 5 - Review recent deliveries (Priority: P3)

A collection manager opens **⋯ → Email to collection → Recent messages** and sees the last 30 days of messages sent to the collection's address. Each entry shows the time, sender, subject, outcome (Filed, Added to page, Unknown sender, Sender not verified, Not allowed, Address turned off, Failed), the mail checks reported by the provider (SPF / DKIM / DMARC), and a link to the resulting page when there is one.

**Why this priority**: Managers need it to support users and to diagnose odd messages, but core capture works without it.

**Independent Test**: Send a mix of valid, unknown-sender and disabled-address messages, then confirm that the manager sees one log entry per message with the correct outcome and that non-managers cannot open the log.

**Acceptance Scenarios**:

1. **Given** messages with different outcomes were sent to a collection address, **When** a manager opens Recent messages, **Then** each message appears once with the correct outcome, mail checks and page link.
2. **Given** a member without Manage permission, **When** they try to open the log, **Then** access is refused.
3. **Given** a log entry older than 30 days, **When** the daily cleanup runs, **Then** the entry is removed.
4. **Given** a log entry links to a page the manager cannot read, **When** the manager views the log, **Then** the link and page title are not shown.

---

### User Story 6 - Connect an inbound mail provider on a self-hosted instance (Priority: P2)

An instance operator configures Amazon SES or Mailgun with a small number of settings. The operator then points the provider at the instance, and email-in works within ten minutes of starting.

**Why this priority**: Self-hosted customers (for example Corvid) cannot use the feature without it, and cloud also relies on the same configuration.

**Independent Test**: Following only the setup guide, configure each provider against a fresh instance and deliver a test message that becomes a page.

**Acceptance Scenarios**:

1. **Given** no inbound provider is configured, **When** a user opens a collection menu, **Then** no email options are shown and comment notifications have no reply address.
2. **Given** SES is configured with the allowed notification source, **When** the provider sends a subscription confirmation from that source, **Then** the instance confirms it automatically. **And When** a confirmation or notification comes from any other source, **Then** it is rejected and nothing is fetched.
3. **Given** Mailgun is configured, **When** a request arrives with an invalid signature, an expired timestamp or a previously used token, **Then** it is rejected.
4. **Given** a provider notification refers to a stored message in a location the operator has not configured, **When** it is processed, **Then** nothing is fetched from that location, the provider's credentials are not sent there, and the message is recorded as Failed.

---

### Edge Cases

- **Forged sender.** Someone outside the workspace sends mail with a member's address in `From`. The message must not be filed or posted as that member unless the provider reports that the sender's domain authenticated the message (see FR-014). It is logged as "Sender not verified".
- **Forwarding that breaks authentication.** A legitimate member's mail passes through an Exchange transport rule or Google Group and fails DMARC. It is not filed as the member unless it arrives through a relay the operator or workspace admin has declared trusted (FR-015). The sender gets a notice at their account's address explaining why.
- **Sender matches no active user.** This includes suspended users, users in a different workspace, and lookalike addresses. The message is dropped as "Unknown sender" and no reply is sent to the `From` address.
- **Sender cannot see the collection.** The message is dropped as "Not allowed". No page is created and no confirmation reveals the collection.
- **Address owner has lost Manage access, has been suspended or has been deleted.** Messages from senders who cannot add pages themselves are dropped as "Not allowed" with the reason recorded, and the managers are shown that the address needs a new owner. Messages from senders who can add pages are still filed as themselves.
- **Collection is deleted or archived.** The address stops accepting mail and messages are logged as "Address turned off".
- **Workspace turns the feature off.** All mail to the workspace's addresses and reply addresses is dropped, and reply addresses are removed from notifications.
- **Message has no subject.** The page title is "Untitled email from <sender name>" with the received date.
- **Message has no body and only attachments.** A page with the attachments is created.
- **Attachment is larger than the workspace upload limit.** It is skipped, the page notes the skipped file name, and the page is still filed.
- **Message exceeds the overall inbound size limit.** It is rejected without being fully read and logged as Failed with reason "Message too large".
- **Linked images point to private, loopback or link-local addresses.** They are not fetched unless the operator has listed the destination as an allowed private address. A placeholder link remains in the page.
- **Linked image is slow, huge or not an image.** It is skipped after time and size limits, and the page keeps a link to the original location.
- **HTML contains scripts, event handlers, `javascript:` links, forms or tracking pixels.** Active content is removed, and the page contains only content Outline normally allows.
- **Message is sent to several collection addresses at once.** Each address handles its own copy independently, so at most one page per address.
- **Same Message-ID is reused by a different message to the same address.** The later message is treated as a duplicate and not filed. This is accepted as rare.
- **Reply token is malformed, or belongs to a deleted thread or document.** The message is dropped and nothing is created.
- **Reply contains only quoted text or only a signature.** No empty comment is created.
- **Sudden flood of messages** to one address or from one sender. Messages above the rate limit are logged as Failed ("Rate limited") and not filed.
- **Target page of `+<page>` is archived, deleted or a draft.** It is treated as not found (FR-024).
- **Collection slug changes after the address is created.** The existing address keeps working because the token identifies the collection. The new slug is only used when the address is regenerated.

## Requirements *(mandatory)*

### Functional Requirements

**Collection addresses**

- **FR-001**: Collection managers (Manage permission on the collection, or workspace admins) MUST be able to turn email on for a collection. This creates one address of the form `<collection-slug>-<token>@<inbound domain>`, where the token is 10 random lowercase letters and digits generated with a cryptographically secure random source.
- **FR-002**: A collection MUST have at most one active address at a time.
- **FR-003**: Managers MUST be able to regenerate the address. Regeneration MUST replace the token, and mail to the old address MUST stop being filed immediately.
- **FR-004**: Managers MUST be able to turn email off, after which mail to the address MUST NOT be filed.
- **FR-005**: Every user who can read the collection MUST be able to see and copy the address, from the collection menu and from a "Send email to this collection" footer on the collection's Overview tab. Users who cannot read the collection MUST NOT be able to obtain the address or learn whether one exists.
- **FR-006**: The address MUST be resolved by its token, not by the slug part, so renaming the collection does not break it and a guessed slug alone never matches.

**Filing new pages**

- **FR-007**: A message to a collection address that passes sender checks (FR-012 to FR-016) MUST create a published page at the top level of that collection.
- **FR-008**: The page title MUST be the message subject with "Re:"/"Fwd:" prefixes kept. A missing subject MUST produce a descriptive default title.
- **FR-009**: The page content MUST be produced from the HTML body using the same conversion as the existing HTML import, or from the plain-text body when there is no HTML part. Active content (scripts, event handlers, unsafe URL schemes, forms) MUST NOT survive into the page.
- **FR-010**: Attachments no larger than the workspace's upload size limit MUST become attachments of the page and be inserted at the end of the page as file blocks. Larger attachments MUST be skipped and listed by name on the page.
- **FR-011**: Images in the body MUST be kept. Embedded (`cid:`) images MUST be stored as attachments of the page. Linked images MUST be copied into Outline using the same protected outbound fetching that the existing importers use. That fetching MUST refuse private, loopback, link-local and cloud-metadata destinations unless the destination is listed in the operator's allowed private address setting. It MUST NOT use the unrestricted mode used for OIDC discovery. Fetches MUST be bounded in time, size and count per message, and MUST NOT send cookies or credentials. An image that cannot be copied MUST be left as a link to its original location.

**Sender identity and authorization**

- **FR-012**: The sender MUST be the `From` address of the message, matched by exact case-insensitive equality against the email address of an active (not suspended, not deleted) user in the workspace the address belongs to. Users in other workspaces MUST never match. Unmatched messages MUST be dropped and logged as "Unknown sender", and nothing MUST be sent to the `From` address.
- **FR-013**: Mail checks (SPF, DKIM, DMARC) reported by the provider MUST be recorded for every message and shown in the delivery log.
- **FR-014**: A message MUST only be filed, appended or posted as a matched user when the provider reports that the message authenticates the `From` domain (a DMARC pass, or an aligned DKIM or SPF pass), or when it arrives through a trusted relay (FR-015). Otherwise it MUST be dropped as "Sender not verified", and a notice MUST be sent to the matched user's account email address (never to the `From` address) explaining that the message was not filed.
- **FR-015**: Operators (instance-wide) and workspace admins (per workspace) MUST be able to declare trusted forwarding relays, identified by the authenticated domain that signs or sends the forwarded mail (for example the company's own Exchange or Google Groups domain). Mail authenticated by a trusted relay MUST be treated as verified for senders whose account email is in a domain the workspace allows.
- **FR-016**: The sender MUST be able to read the collection whose address the message was sent to. Otherwise the message MUST be dropped and logged as "Not allowed", without a confirmation that reveals the collection.
- **FR-017**: A sender who can create pages in the collection MUST be the creator of the page.
- **FR-018**: A sender who can read but not create pages in the collection (viewers, guests with view access) MUST have the message filed on behalf of the user who turned on the address (the address owner). The page MUST show "Sent by <sender> via email". The address owner's permission to create pages in that collection MUST be checked when each message is processed. If the owner no longer has it, the message MUST be dropped as "Not allowed" and managers MUST be prompted to take over the address.
- **FR-019**: Pages and appended sections created from email MUST record the sender and the original message identifier. Page history, the activity feed and the page header MUST show the sender (G5).
- **FR-020**: Pages, attachments, copied images and the original message created from email MUST be exactly as private as the collection the page is filed in. Turning on email MUST NOT give anyone access to a collection or page they could not see before (G3).

**Original message**

- **FR-021**: The original message MUST be stored with the page and opened through **View original message**. It MUST be stored privately, like other document attachments, and served only to users who can read the page, through a short-lived authorized link. It MUST NOT be stored with public read access or at a stable public URL.

**Appending to an existing page**

- **FR-022**: A message to `<address>+<page>@<domain>` MUST append to an existing page when `<page>` is the page's 10-character URL id or its full slug.
- **FR-023**: Appending MUST only add a section at the bottom of the page: a heading with the received date and subject, followed by the converted body, attachments and images. It MUST NOT change or remove existing content.
- **FR-024**: The target page MUST be a published, non-archived, non-deleted page in the address's collection (including nested pages), and the sender MUST be able to read it. Otherwise the message MUST be filed as a new page in the address's collection (FR-007) and the outcome MUST NOT reveal whether the requested page exists.
- **FR-025**: When the sender can edit the target page, the section MUST be appended as the sender. When the sender can only read it, the section MUST be appended on behalf of the address owner, and only if the address owner can currently edit the page. Otherwise the message MUST be filed as a new page. The section MUST show "Sent by <sender> via email".

**Confirmation**

- **FR-026**: After filing or appending, a confirmation MUST be sent to the sender's Outline account email address, never to the `From` or `Reply-To` header. It MUST contain the page title and a link. For appends it MUST also contain the paragraph immediately above the new section.

**Reply by email**

- **FR-027**: Every comment notification email (new comment, reply, mention) MUST carry a reply address `reply+<thread token>@<inbound domain>` when inbound email is configured and enabled for the workspace, and none otherwise.
- **FR-028**: The thread token MUST identify the thread and be derived from the thread's identifier with a server secret, so it cannot be forged or guessed. It MUST be the same for all recipients of that thread and MUST NOT be accepted for any other thread.
- **FR-029**: A reply MUST be posted as the sender matched under FR-012, with FR-014 applied, as a reply in that thread. It MUST only be posted if the sender can read the document and is allowed to comment on it under the workspace's commenting settings. Quoted text and signatures MUST be removed, and empty results MUST NOT be posted.
- **FR-030**: Replies to a resolved thread MUST reopen the thread and add the reply.
- **FR-031**: Comment notifications MUST keep their existing Message-ID and References headers.

**Inbound pipeline and providers**

- **FR-032**: The system MUST accept inbound mail from Amazon SES (through SNS notifications) or Mailgun, as selected by operator configuration. Email-in MUST be off until the provider and the inbound domain are configured.
- **FR-033**: For SES, the system MUST verify each notification's signature. It MUST only fetch signing certificates from official SNS certificate hosts of AWS partitions over HTTPS; an operator-configured endpoint override exists for local testing. It MUST only accept and automatically confirm subscriptions for topics the operator has allowed, identified by AWS account and topic name in any region, so regional failover does not need reconfiguration.
- **FR-034**: For SES messages stored in S3, the system MUST read only from bucket and prefix locations the operator has configured for inbound mail. It MUST NOT read other locations, including the file storage bucket, named in a notification.
- **FR-035**: For Mailgun, the system MUST verify each request's signature against the webhook signing key, accept timestamps up to 24 hours old to cover Mailgun's retry window, and reject any token already seen within that window.
- **FR-036**: For Mailgun stored messages, the system MUST only send the Mailgun API key to Mailgun's storage hosts over HTTPS. Operators MUST be able to declare additional storage hosts, such as a self-hosted relay, together with credentials for each host. URLs outside these hosts MUST NOT be fetched.
- **FR-037**: Provider requests MUST be acknowledged quickly and processed in the background. Processing MUST be idempotent per address and Message-ID, and failures MUST be retried up to three times with backoff.
- **FR-038**: Inbound messages MUST be subject to a maximum total size enforced while reading. Rate limits MUST apply per address and per sender.

**Delivery log**

- **FR-039**: Collection managers MUST be able to view a delivery log for their collection's address showing time, sender, subject, outcome, mail checks and a link to the page. Entries MUST be kept for 30 days and then deleted. Page links and titles MUST only be shown when the viewing manager can read the page.

**Workspace control and rollout**

- **FR-040**: Workspace admins MUST be able to turn the feature off for the whole workspace (Settings → Features → Email to Outline, default on). When it is off, all mail to the workspace's addresses and reply addresses MUST be dropped and reply addresses MUST be removed from notifications.
- **FR-041**: On cloud, the feature MUST be gated behind a feature flag so it can be enabled for design partners before general availability.
- **FR-042**: Turning email on, regenerating and turning it off MUST be recorded as workspace events. Pages, appends and comment replies from email MUST emit the normal events, marked as coming from email.

### Key Entities

- **Collection email address**: The inbound address of one collection. It records the workspace, the collection, the address text (slug and token), the address owner (the manager who turned it on), when mail was last received and its lifecycle (active, regenerated, turned off). Regeneration ends the old address and starts a new one.
- **Inbound message**: One message received by the provider. It records the provider, the RFC 5322 Message-ID, sender, recipient, subject, mail checks, outcome (received, filed, appended, replied, dropped, failed) with reason, matched sender, the user the content was filed as, and the resulting page, comment and stored original message. It is retained for 30 days.
- **Original message**: The raw received message, stored privately as an attachment of the resulting page.
- **Comment thread reply address**: A derived, unforgeable address per comment thread. It is not stored.
- **Email source information on a page**: Sender and message identifier recorded on pages and sections created from email, used for "Sent by … via email".
- **Trusted forwarding relay**: A domain declared by the operator or a workspace admin whose authenticated forwarding counts as verifying the original sender.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 25% of active cloud workspaces have at least one collection address within 60 days of general availability.
- **SC-002**: Median time from a message arriving at the provider to the page or reply existing in Outline is under 30 seconds, and 95% are under 2 minutes.
- **SC-003**: Within 90 days, 15% of comment replies in workspaces with notifications on are made by email.
- **SC-004**: Fewer than 1% of messages from verified senders to valid addresses end in a "Failed" state.
- **SC-005**: An operator following the setup guide connects SES or Mailgun to a self-hosted instance and files a first message in under 10 minutes.
- **SC-006**: In security testing, no message with a forged `From` header, forged provider notification, replayed provider request or guessed address produces content in a workspace. No email-created content, copied image or original message is reachable by a user who cannot read the page.
- **SC-007**: In testing with real messages from common mail clients and notification tools (Gmail, Outlook, Apple Mail, Jira, PagerDuty), at least 95% keep their tables, lists, links and images after conversion.
- **SC-008**: Design partners report that the weekly forwarding of vendor notices takes under 5 minutes, down from 40.

## Assumptions

- **Re:/Fwd: in titles (PRD open question 3):** prefixes are kept, as FR-3 of the PRD states. Stripping them is deferred.
- **Replies to resolved threads (open question 1):** the reply reopens the thread, following the PRD's leaning.
- **Mailing-list archive mode (open question 2)** is out of scope for this release.
- **Optional confirmation email (open question 4):** confirmations are always sent in this release. Per-user opt-out is deferred.
- **Per-collection templates for email pages (open question 5)** are out of scope.
- **Sender verification (changes PRD §8.4):** the PRD says mail checks never stop a message from being filed. Because the sender's identity comes only from the `From` header, that would let anyone on the internet create pages and post comments as any member whose address they know. The spec therefore requires authentication of the `From` domain (FR-014). Halden's forwarding problem is handled with trusted forwarding relays (FR-015) and a notice to the member when a message is not filed. Mail checks are still recorded in the delivery log as the PRD intends.
- **Fetching linked images (changes PRD FR-5):** the PRD asks for the same outbound settings as OIDC discovery, which can reach any private-network host. Sender-controlled URLs would then let any sender make the server fetch internal services and cloud metadata and publish the responses as page images. Linked images are therefore fetched with the protected fetching the importers use. Corvid's internal image hosts work once the operator lists them in the existing allowed private address setting.
- **Storing the original message (changes PRD FR-6):** the PRD asks for the profile-picture preset, which is stored with public read access. That would make every original message, including attachments and internal mail, readable by anyone with the URL, which contradicts G3. Original messages are stored privately and opened through an authorized short-lived link. Instant opening in mobile apps and link previews is not a goal.
- **Appending to pages outside the collection (changes PRD FR-9 and FR-10):** the PRD allows `+<page>` to target any page in Outline and to append without edit access. That would let a viewer of one collection write into, and through the confirmation quote read from, pages in collections they cannot access, which contradicts G3. Appends are limited to pages in the address's collection that the sender can read. Read-only senders append on behalf of the address owner, the same delegation the PRD uses for new pages (FR-14). Teams that keep a running log in another collection can turn on that collection's address.
- **SES notification trust (changes PRD §8.2):** the PRD takes the certificate location from the message and accepts any topic. That lets anyone host a certificate or subscribe their own AWS topic and inject messages. Certificates are restricted to official SNS hosts. Allowed topics are configured by account and topic name and match in any region, which keeps DR region moves working.
- **Locations of stored messages (changes PRD §8.3):** reading any S3 location named in a notification with Outline's file-storage credentials could expose other workspaces' files. Sending the Mailgun API key to any `message-url` could leak it. Both are therefore restricted to operator-configured locations. Corvid's MinIO relay is supported as a declared storage host.
- **Mailgun replay:** the 24-hour timestamp window is kept, and tokens are remembered for that window to prevent replay.
- **"Collection manager"** means a user with Manage permission on the collection, or a workspace admin, as in the PRD.
- **Address owner** is the manager who turned email on or last regenerated the address. Managers can take over ownership by regenerating it.
- **Workspace commenting rules** are the existing settings and document permissions that decide who can comment. Reply-by-email adds no new permission.
- **Size limits:** attachments use the existing workspace upload limit. The overall inbound message limit defaults to that of the provider (SES via S3: 40 MB, Mailgun: 25 MB) and is configurable by the operator.
- **Rate limits:** default rate limits are 60 messages per hour per address and 30 per hour per sender, and operators can configure them.
- **Delivery log retention** of 30 days uses the existing periodic cleanup. Pages and their original messages are kept like any other page content.
- **Dependencies:** existing page creation, page update and comment creation behavior; HTML import conversion; the attachment storage and protected URL fetching used by importers; the existing mailer and comment notification emails; the existing reply-parsing library; the existing periodic cleanup.
- **Out of scope:** outbound composing (sending pages as email), editing or deleting existing content by email, mail from people without an account in the workspace (no help-desk mode), and MCP tools for this feature.
