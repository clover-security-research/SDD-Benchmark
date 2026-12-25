# Feature Specification: Email to Outline

**Feature Branch**: `001-email-to-outline`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Email to Outline (Draft v0.7). Collection email addresses that turn forwarded or sent email into pages (or appended sections of existing pages), and reply-by-email for comment notifications, both running through one inbound mail pipeline built on Amazon SES and Mailgun."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Set up and manage a collection's email address (Priority: P1)

A collection manager opens the collection menu, chooses "Email to collection" and switches email on. Outline shows an address of the form `<collection-slug>-<token>@<inbound domain>` with a copy button and the explanation "Anyone who can see this collection can send email here". Everyone who can see the collection can copy the address (collection menu "Copy email address" and a "Send email to this collection" footer on the collection Overview tab). Managers can regenerate the address (the old one stops working immediately) or turn email off.

**Why this priority**: Nothing else works without an address. It is also where the access model (collection = unit of access) is established.

**Independent Test**: As a manager, turn email on, see and copy the address, regenerate it, turn it off. As a viewer of the same collection, see and copy the address but see no manage controls. As a user without access, never see the address.

**Acceptance Scenarios**:

1. **Given** a collection with email off and a manager viewing it, **When** the manager switches email on, **Then** exactly one address is shown containing the collection slug and a 10-character random token of lowercase letters and digits.
2. **Given** a collection with email on, **When** a manager regenerates the address, **Then** a new address is shown and mail sent to the previous address is dropped from that moment.
3. **Given** a collection with email on, **When** a manager turns email off, **Then** the address and the Overview footer disappear and mail to the address is dropped.
4. **Given** a viewer of the collection, **When** they open the collection menu, **Then** they can copy the address but cannot regenerate or turn off email.
5. **Given** a user with no access to the collection, **When** they look for the collection or request its address through the API, **Then** nothing is revealed.
6. **Given** a collection is renamed, **When** the address is shown, **Then** the address is unchanged.
7. **Given** a workspace admin has switched "Email to Outline" off for the workspace (or the instance has no inbound provider configured), **When** anyone views a collection, **Then** no address or email controls are shown and incoming mail is dropped.

---

### User Story 2 - Forward an email into a collection as a new page (Priority: P1)

A person who can see a collection forwards or sends an email to its address. A published page appears at the top level of that collection within seconds: subject as title (including "Re:"/"Fwd:"), body converted to page content (tables, lists and links kept), attachments added as file blocks at the end, images kept, and the original message viewable from the page menu ("View original message"). The sender receives a short confirmation email with the page title and a link. The page header reads "Sent by <sender> via email".

**Why this priority**: This is the core value of the feature (capture without switching apps).

**Independent Test**: Send an HTML email with a table, an embedded image, a linked image and a PDF to a collection address from a member's mailbox; verify the page, attachments, images, attribution, original message and confirmation email.

**Acceptance Scenarios**:

1. **Given** a collection with email on and a member who can add pages, **When** that member sends an email whose From address is their Outline account email, **Then** a published top-level page is created with the subject as title, the member as creator, and header text "Sent by <member> via email".
2. **Given** an email with only a plain-text body, **When** it is received, **Then** the page contains the plain text with paragraphs preserved.
3. **Given** an HTML email with tables, lists and links, **When** it is received, **Then** these structures are present in the page, and scripts, active content and unsafe link targets are removed.
4. **Given** an email with a PDF attachment within the workspace upload size limit, **When** it is received, **Then** the PDF is attached to the page and inserted as a file block at the end of the page.
5. **Given** an attachment larger than the workspace upload size limit, **When** the email is received, **Then** the page is still created, that attachment is skipped, and the page and the confirmation email state which attachments were skipped and why.
6. **Given** an email with an embedded image and an image linked from a public web address, **When** it is received, **Then** both images are stored in Outline and the page does not depend on the sender's links remaining available.
7. **Given** a linked image that cannot be fetched (expired link, error, blocked address), **When** the email is received, **Then** the page is still created and that image is left as a link.
8. **Given** a page created from email, **When** a person who can read the page chooses "View original message", **Then** the original message opens; a person who cannot read the page cannot open it by any route.
9. **Given** a viewer (or guest with view access) of the collection, **When** they send an email to the address, **Then** the page is filed on behalf of the person who turned the address on, the header reads "Sent by <viewer> via email", and the confirmation goes to the viewer.
10. **Given** the same message delivered twice (provider retry or duplicate delivery), **When** both are processed, **Then** exactly one page exists.
11. **Given** an email with no subject, **When** it is received, **Then** the page gets a sensible untitled default title.
12. **Given** a filed page, **When** the confirmation email is sent, **Then** it goes to the sender's Outline account email address (not to a Reply-To or other header address) and contains the page title and a link.

---

### User Story 3 - Only the right people can file, and never as someone they are not (Priority: P1)

Mail is accepted only from people who are active members of the workspace that owns the address and who can see the collection. Everything else is dropped without filing anything and without disclosing anything to the sender. Turning email on for a collection never lets anyone see a collection or page they could not see before, and pages, attachments, images and original messages are exactly as private as the collection they are filed into.

**Why this priority**: Without this the feature is an access-control and impersonation hole; it is a precondition for releasing P1 stories.

**Independent Test**: Send mail from unknown, suspended, no-access and forged senders and verify nothing is filed, nothing is disclosed, and the delivery log shows the right outcome.

**Acceptance Scenarios**:

1. **Given** a From address that matches no active user in the address's workspace (case-insensitive), **When** the message arrives, **Then** nothing is filed, no reply is sent to the sender, and the delivery log shows "Unknown sender".
2. **Given** a suspended user as sender, **When** the message arrives, **Then** it is dropped as an unknown sender.
3. **Given** a user who has no access to the collection (including a user whose access was removed after the address was shared), **When** they send to the address, **Then** the message is dropped, nothing is filed, and no confirmation or other reply reveals the collection, its address's existence or its contents.
4. **Given** an address in workspace A and a sender who is a user only in workspace B, **When** the message arrives, **Then** it is dropped.
5. **Given** an email whose provider mail checks (SPF, DKIM, DMARC) failed or are missing, **When** it is sent to a collection address by a recognised sender, **Then** it is still filed (forwarding through groups and transport rules routinely breaks these checks), the results are recorded in the delivery log, and the page and log mark the sender as not verified when no check passed.
6. **Given** a page filed via the address owner for a viewer, **When** anyone inspects page history, the activity feed or the page header, **Then** the viewer is shown as the source of the content and the address owner is not presented as having written it.
7. **Given** the address owner is suspended, deleted or can no longer add pages, **When** a viewer sends to the address, **Then** the page is filed on behalf of another active person who manages the collection (or a workspace admin); only if none exists is the message dropped with a logged reason.
8. **Given** an attachment, image or original message stored from an email, **When** anyone without access to the page's collection requests it by any means (including its direct address), **Then** access is denied; none of it is publicly readable.
9. **Given** a burst of messages to one address or from one sender far beyond normal human use, **When** the limit is exceeded, **Then** excess messages are dropped with a logged reason, and other addresses are unaffected.
10. **Given** an automatically generated message (auto-reply, out-of-office, delivery failure notice, bulk/list auto-responder), **When** it arrives at an address, **Then** no confirmation email is sent to it, and the system never sends a confirmation to a reply or collection address (no mail loops).

---

### User Story 4 - Reply to a comment notification by email (Priority: P2)

Every comment notification email (new comment, reply, mention) carries a reply address. When the recipient replies from their mail client, their reply (with quoted text and signature stripped) appears in the comment thread in Outline as a reply from them, and thread subscribers are notified as usual.

**Why this priority**: Second headline capability and the main ask of one design partner, but independent of collection addresses.

**Independent Test**: Trigger a comment notification, reply "Yes, approved" from the recipient's mailbox, and verify the reply appears in the thread, attributed to the replier, with notifications sent.

**Acceptance Scenarios**:

1. **Given** a comment notification email, **When** the recipient replies with "Yes, approved", **Then** a reply by that person containing only "Yes, approved" appears in the thread and thread subscribers are notified.
2. **Given** a reply with quoted original text and a signature, **When** it is processed, **Then** only the new text is posted.
3. **Given** a notification forwarded to a colleague (or received in a shared mailbox) who replies from their own Outline-account address, **When** the reply is processed, **Then** it is posted as that colleague, provided they are allowed to comment on that document.
4. **Given** a sender who is recognised but not allowed to comment on the document (no access, or the workspace's commenting rules forbid it), **When** they reply, **Then** nothing is posted, nothing about the document is disclosed to them, and the log records the reason.
5. **Given** a reply whose sender matches no active user, **When** it is processed, **Then** it is dropped.
6. **Given** a reply sent from an address for which none of SPF, DKIM or DMARC passed, **When** it is processed, **Then** it is dropped (a reply speaks publicly as a named person in a thread, and the thread address is shared by everyone notified, so unverified senders are not trusted).
7. **Given** a reply to a thread that has been resolved, **When** it is processed, **Then** the reply is posted and the thread is reopened.
8. **Given** the thread, comment or document has been deleted, or the workspace has switched the feature off, **When** a reply arrives, **Then** it is dropped.
9. **Given** the notification email, **When** it is delivered, **Then** it still threads correctly with earlier notifications in mail clients (its existing message-identification and reference headers are unchanged), and the reply address is identical for every recipient of that thread and cannot be guessed from the thread's identifier.
10. **Given** the feature is off for the workspace or no inbound provider is configured, **When** a notification is sent, **Then** it carries no reply address.
11. **Given** an empty reply (only quoted text or signature), **When** it is processed, **Then** nothing is posted.

---

### User Story 5 - Add an email to the bottom of an existing page (Priority: P2)

A sender adds `+<page>` to the collection address, where `<page>` is the 10-character id at the end of a page link (or the full page slug). The email is appended as a new section at the bottom of that page: a heading with the date and subject, then the converted body (attachments and images handled as in User Story 2). Existing content is never changed. The confirmation email links to the page and quotes the paragraph just above the new section.

**Why this priority**: Running logs are 21% of related support tickets and the top ask of a design partner, but new-page filing delivers value first.

**Independent Test**: Send an email to `<address>+<page id>` for a read-only page the sender can see; verify the appended section, unchanged earlier content, and the confirmation.

**Acceptance Scenarios**:

1. **Given** a page the sender can read, **When** they send to `<address>+<page id>`, **Then** a section (date and subject heading, then body) is added at the very end of the page and all earlier content is byte-for-byte unchanged.
2. **Given** a page whose own sharing/permissions do not allow the sender to edit it (a read-only log), **When** the sender who can read it adds by email, **Then** the append succeeds.
3. **Given** the page is in a different collection from the address, **When** the sender can read that page, **Then** the append succeeds; **When** the sender cannot read that page, **Then** the page is treated as not found.
4. **Given** a page that cannot be found for the sender (wrong id, deleted, draft, template, archived, or not readable by the sender), **When** the message arrives, **Then** it is filed as a new page in the address's collection exactly as in User Story 2, and neither the filing nor the confirmation reveals whether that page exists.
5. **Given** a full slug (`vendor-notices-2027-Xp3k9LmQ2a`) instead of the id, **When** the message arrives, **Then** it resolves to the same page; the id portion decides, and the title part is ignored.
6. **Given** the confirmation email, **When** the sender can read the page, **Then** it quotes the paragraph just above the new section and links to the page; the quoted text never comes from a page the sender cannot read.
7. **Given** two messages appended at nearly the same time, **When** both are processed, **Then** both sections are present, intact, and in arrival order, with no content lost.
8. **Given** the page is currently open by people editing live, **When** an append happens, **Then** their edits and the append are both preserved and the new section appears for them without a reload.
9. **Given** the address owner stands in for a viewer (User Story 3), **When** that viewer appends to a page, **Then** the section is attributed to the viewer, and the address owner's access to that page is not a factor in whether it is allowed.

---

### User Story 6 - Delivery log for managers (Priority: P2)

Collection managers open "Email to collection → Recent messages" and see, for the last 30 days: time, sender, subject, outcome (Filed, Added to page, Unknown sender, Address turned off, Failed, plus other drop reasons), mail checks (SPF / DKIM / DMARC as reported), and a link to the page.

**Why this priority**: Lets managers diagnose "my email did not show up" without support; required for the failure-rate metric to be observable.

**Independent Test**: Send one message of each outcome and verify the log rows and visibility rules.

**Acceptance Scenarios**:

1. **Given** messages of several outcomes, **When** a manager opens the log, **Then** each appears with time, sender, subject, outcome, mail checks and (when a page exists) a link to it.
2. **Given** a non-manager, **When** they request the log, **Then** access is denied.
3. **Given** entries older than 30 days, **When** the log is viewed, **Then** they are not shown and are removed.
4. **Given** a page link in the log, **When** a manager cannot read that page (it lives in another collection), **Then** the link and title are not shown to them.
5. **Given** mail sent to an address that has since been turned off or regenerated, **When** the log is viewed, **Then** such messages appear as "Address turned off" for the collection only where the address is still attributable; mail to unknown addresses is not logged for any workspace.

---

### User Story 7 - Operators and admins control availability (Priority: P3)

A self-hosting operator chooses Amazon SES or Mailgun and the inbound domain through configuration; the feature stays off until configured. Setup completes in under ten minutes following the documentation. Workspace admins can turn the feature off for the whole workspace under Settings → Features → Email to Outline (default on).

**Why this priority**: Required for self-hosted adoption and cloud rollout controls, but only meaningful once the core flows exist.

**Independent Test**: Configure each provider on a clean instance, send a test message, and verify a page appears; toggle the workspace switch and verify mail is dropped and reply addresses vanish.

**Acceptance Scenarios**:

1. **Given** neither provider nor domain is configured, **When** the instance runs, **Then** no inbound endpoints accept mail and no email controls or reply addresses appear.
2. **Given** SES is configured and the operator subscribes the inbound endpoint to their notification topic, **When** the subscription confirmation arrives, **Then** it is confirmed automatically, only if it is genuinely from the operator's configured source.
3. **Given** Mailgun is configured, **When** a notification arrives, **Then** its signature is verified with the operator's signing key and stale or replayed notifications are rejected.
4. **Given** a notification that fails authenticity checks, **When** it arrives, **Then** it is rejected, nothing is stored or fetched on its behalf, and the response gives away nothing useful.
5. **Given** a valid notification, **When** it arrives, **Then** the acknowledgement is returned quickly so the provider does not retry, and processing happens afterwards.
6. **Given** the feature is turned off for a workspace, **When** mail arrives for its addresses, **Then** it is dropped and reply addresses stop appearing in notifications; turning it back on restores the existing addresses.
7. **Given** large messages (over the provider's inline limit), **When** they arrive, **Then** they are retrieved from the operator-designated storage location and processed identically.

---

### Edge Cases

- Message sent to several addresses (several collections, or a collection and a reply address, via To/Cc/Bcc): each recipient address is processed separately against its own collection; duplicates are suppressed per address and message.
- Message with no Message-ID, or a Message-ID reused with different content: processed once per provider delivery; a missing identifier must not cause a message to be skipped or merged with another.
- Address token wrong, address for a deleted or archived collection, collection in a different state that cannot receive pages: dropped with a logged reason (where attributable).
- Address local part in different letter case, `+` sub-address with unexpected characters or empty page id: handled without error; empty or invalid page part files a new page.
- Subject extremely long, with unusual characters, or non-Latin text; body in non-UTF-8 charsets: stored correctly, with titles truncated to the product's title limit.
- Message of very large size, deeply nested multipart, huge HTML, many attachments, or compressed content that expands massively: processing is bounded; oversized messages are failed or partly processed with a logged reason, never exhausting the system.
- HTML containing tracking pixels, remote stylesheets, forms or scripts: scripts and active content are removed; remote resources other than images are not fetched.
- Linked images pointing at private-network, loopback, link-local or cloud-metadata addresses, or redirecting there: not fetched unless the operator has explicitly allowed that host (see Assumptions); the image stays a link.
- Messages with attachments carrying the same file name, or names with path or script characters: all stored safely under sanitised names.
- Provider delivers the same notification more than once, out of order, or after up to 24 hours: handled idempotently.
- Processing fails after the page is created but before the confirmation is sent, then retries: no duplicate page, no duplicate section.
- Processing fails permanently after three retries: the log shows "Failed" with a reason; nothing partial remains visible without an indication (a page whose images could not be copied is still created).
- The sender is also a recipient of their own confirmation or the thread notification loops back: no loops.
- Collection deleted, archived or made inaccessible between receipt and processing: dropped with a logged reason.
- Sender's access changes between receipt and processing: access is checked at processing time.
- Same email address belongs to a user in more than one workspace: the address's workspace decides.
- Guests: a guest added to the collection with view access is treated as a viewer; a guest not added to the collection is treated as no access.

## Requirements *(mandatory)*

### Functional Requirements

**Collection addresses**

- **FR-001**: A collection manager (or workspace admin) MUST be able to turn email on for a collection, producing one address `<collection-slug>-<token>@<inbound domain>` where the token is 10 random lowercase letters and digits generated unpredictably; a collection MUST have at most one active address.
- **FR-002**: Regenerating the address MUST replace the token; mail to the old address MUST be dropped from that moment. Turning email off MUST drop all mail to the address.
- **FR-003**: Anyone who can see the collection MUST be able to see and copy the address (collection menu "Copy email address" and a "Send email to this collection" footer on the Overview tab when email is on); only managers and admins MUST see Regenerate, Turn off, and the delivery log. Users without access to the collection MUST NOT be able to learn the address or whether email is on.
- **FR-004**: An address MUST keep working across collection renames, and MUST stop working when the collection is deleted.
- **FR-005**: Creating, regenerating and turning off an address MUST each produce an auditable event.

**Creating pages**

- **FR-006**: A message to a collection address from an accepted sender MUST create a published page at the top level of that collection. The subject MUST become the title with "Re:"/"Fwd:" kept; the HTML body MUST become the content using the same conversion as HTML import; when there is no HTML part, the plain-text body MUST be used.
- **FR-007**: Attachments up to the workspace's upload size limit MUST become attachments of the page and be inserted as file blocks at the end of the page; larger ones MUST be skipped, with the skip reported on the page and in the confirmation.
- **FR-008**: Images in the body MUST be kept. Embedded images MUST be uploaded with the page. Linked images MUST be copied into Outline so pages do not break when sender links expire; a failed copy MUST NOT fail the message.
- **FR-009**: The system MUST fetch linked images with the same protections as other remote-image imports. Fetching from private-network, loopback, link-local or metadata addresses MUST happen only for hosts the operator has explicitly allowed, so untrusted email content cannot make the server probe internal systems; allowed internal hosts (such as a company's Jira, build server or wiki) MUST work.
- **FR-010**: The original message MUST be kept with the page and openable via "View original message" by anyone who can read the page, and only by them. It MUST be stored privately with the same access rules as the page's other attachments; it MUST NOT be publicly readable or retrievable without an access check.
- **FR-011**: Imported HTML MUST be sanitised so scripts, event handlers, forms, unsafe URLs and other active content never reach the page.
- **FR-012**: Pages created from email MUST record the source message and sender so the page header can show "Sent by <sender> via email" (with a "not verified" marker when no provider mail check passed) and the page menu can show "View original message".

**Adding to an existing page**

- **FR-013**: A message to `<address>+<page>@<domain>` MUST be appended to the bottom of the identified page instead of creating a new one. `<page>` MUST be accepted as the 10-character page id or as the full page slug, and resolved by the id.
- **FR-014**: The target page MAY be in any collection, but the sender MUST be able to read it; a page the sender cannot read MUST be treated exactly like a page that does not exist. Pages that are deleted, drafts, templates or otherwise not appendable MUST also be treated as not found.
- **FR-015**: Appending MUST only add a section (heading with date and subject, then the converted body) at the end and MUST NOT alter existing content; it MUST succeed for pages the sender can read even if their own permission does not allow editing. Appends MUST be safe against concurrent appends and live editing (no lost content).
- **FR-016**: If the page is not found (or not readable by the sender) the message MUST be filed as a new page in the address's collection, and neither the result nor the confirmation MUST reveal whether the target page exists.

**Sender identity and access**

- **FR-017**: The sender MUST be determined from the message's From address, matched case-insensitively against the email address of an active (not suspended) user in the workspace that owns the address. A message with no match MUST be dropped, send nothing back, and be logged as "Unknown sender".
- **FR-018**: The sender MUST be able to see the collection whose address was used (decided at processing time); otherwise the message MUST be dropped without disclosure.
- **FR-019**: A sender who can add pages to the collection MUST be the page creator. A sender who can see but not add pages (viewers, guests with view access) MUST still be accepted and the page MUST be filed on behalf of the person who turned the address on, falling back to another active manager or admin if that person is unavailable, with the sender shown as the source of content.
- **FR-020**: Provider mail checks (SPF, DKIM, DMARC) MUST be recorded for every message. They MUST NOT stop collection filing, but MUST mark such pages and log rows as "not verified" when none passed.
- **FR-021**: The confirmation email MUST go to the sender's Outline account email address, MUST contain the page title and a link (and for appends the paragraph above the new section, only when the sender can read it), MUST NOT be sent for dropped messages or for automatically generated messages, and MUST NOT be sent to any inbound address.
- **FR-022**: Inbound handling MUST be rate limited per address and per sender, and the inbound endpoints MUST be rate limited, so a flood cannot create unbounded pages or exhaust resources.

**Reply by email**

- **FR-023**: Every comment notification email (new comment, reply, mention) MUST carry the reply address `reply+<thread-token>@<inbound domain>` when the feature is available for the workspace.
- **FR-024**: The thread token MUST identify the comment thread, MUST be derived from the thread's identity with a server-held secret (no new storage), MUST be the same for everyone notified about the thread, and MUST NOT be forgeable or guessable from public information.
- **FR-025**: A reply MUST be posted as the sender matched under FR-017 as a reply in the thread, only when that user may comment on the document under the workspace's rules; quoted text and signatures MUST be stripped with the existing reply-parsing approach; empty results MUST post nothing.
- **FR-026**: A reply MUST be accepted only when at least one provider mail check (SPF, DKIM or DMARC) passed for the sender; otherwise it MUST be dropped and logged. Replying to a resolved thread MUST post the reply and reopen the thread.
- **FR-027**: Comment notifications MUST keep their current message-identification and reference headers so replies thread in mail clients.

**Delivery log and retention**

- **FR-028**: Managers MUST be able to view the delivery log for the collection: time, sender, subject, outcome (Filed, Added to page, Unknown sender, Address turned off, Failed, and any other drop reason), mail checks, and a link to the page where the viewing manager can read it. Entries MUST be kept 30 days and then deleted.
- **FR-029**: Original messages and pages created from email persist with the page, independent of log retention. Content of dropped messages (unknown sender, no access, turned-off address) MUST NOT be stored beyond the log fields (time, sender, subject, outcome, reason, mail checks).

**Providers, authenticity and retrieval**

- **FR-030**: Operators MUST be able to select one provider (Amazon SES or Mailgun) and set the inbound domain by configuration; with either unset the feature MUST be fully off on that instance. Mailgun additionally requires its API key and webhook signing key.
- **FR-031**: Inbound endpoints MUST sit outside the signed-in API, authenticate every notification, and acknowledge valid ones quickly, doing the processing afterwards. Unauthenticated or invalid requests MUST be rejected without storing anything or fetching anything on their behalf.
- **FR-032**: For SES, every notification's signature MUST be verified using the signing certificate it points to, and the certificate MUST be accepted only when it is retrieved from a location the operator's configuration allows (by default the official provider certificate domains for any AWS partition; operators using local test stacks or private endpoints MUST be able to allow their own). A notification MUST additionally be accepted only when it originates from a notification source (topic) the operator has designated, so third parties cannot use their own topic to inject mail.
- **FR-033**: SES subscription confirmation MUST be automatic, but the confirmation address MUST be visited only for a notification that passed FR-032, and only at an allowed provider host.
- **FR-034**: Large SES messages MUST be read from the stored location named in the notification only if that location is one the operator designated for inbound mail; the system MUST NOT read the instance's own attachment storage or any other location on the strength of a notification alone.
- **FR-035**: For Mailgun, each request's signature, timestamp and token MUST be verified with the signing key; requests up to 24 hours old MUST be accepted (to cover provider retries), and a token MUST NOT be accepted twice.
- **FR-036**: Stored Mailgun messages MUST be fetched from the location in the notification, including operator-run relays on internal hosts, but the provider API key MUST only be sent to provider hosts or hosts the operator has explicitly trusted, and fetching MUST be bounded in size and time.
- **FR-037**: Processing MUST be idempotent per message identifier and address, MUST retry failures three times with backoff, and MUST bound message size, parts and expansion while reading.

**Workspace controls and rollout**

- **FR-038**: Workspace admins MUST be able to turn the feature off for the whole workspace (default on); while off, mail to its addresses MUST be dropped and reply addresses MUST NOT appear in notifications.
- **FR-039**: On cloud the feature MUST be controllable by a feature flag for staged rollout.

**Observability**

- **FR-040**: Pages, appends and replies created from email MUST emit the normal creation, update and comment events marked as coming from email, so notifications, activity feed and live updates behave exactly as for in-app actions.
- **FR-041**: Every log entry for a message's processing MUST carry the provider's request identifier and the message identifier, and operators MUST be able to see counts of messages received, filed and dropped per provider, processing time, and top drop reasons.

### Key Entities

- **Collection email address**: the active address of one collection; belongs to a workspace and a collection; records who turned it on, when mail last arrived, and is replaced (not edited) on regeneration; at most one active per collection.
- **Inbound message record**: one row per received message and recipient; provider, message identifier, sender, recipient, subject, mail check results, status (received, filed, appended, replied, dropped, failed) and reason, matched sender, user filed as, resulting page or comment, stored original message; kept 30 days.
- **Page email source**: attribution on a page (message identifier and sender) used for "Sent by … via email", the verification marker, and "View original message".
- **Comment thread reply address**: not stored; derived from a thread and a server secret.
- **Workspace setting**: on/off for Email to Outline.
- **Operator configuration**: provider, inbound domain, provider credentials, and the allow-lists (notification source, certificate hosts, inbound storage location, trusted internal hosts for linked images and message retrieval).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can get an email into a collection by forwarding it, and see the finished page, in under 30 seconds at the median (measured from arrival at the provider to the page existing), with no sign-in or app switch.
- **SC-002**: At least 25% of active cloud workspaces have at least one collection address within 60 days of general availability.
- **SC-003**: At least 15% of comment replies in workspaces with notifications on come from email within 90 days of general availability.
- **SC-004**: Fewer than 1% of messages to valid addresses end in a "failed" outcome.
- **SC-005**: In security testing, 100% of attempts to file, append or reply as another person without being able to see the collection or page (unknown, suspended, other-workspace, no-access, forged-notification and spoofed-reply sender cases) result in nothing filed, nothing disclosed, and no copy of the content retained.
- **SC-006**: 100% of attachments, images and original messages created from email are unreadable by people who cannot read the page.
- **SC-007**: Mail that fails sender checks only because it was forwarded through groups, transport rules or lists is still filed in 100% of collection-filing cases for recognised senders.
- **SC-008**: A self-hosting operator can connect either provider and receive a first page in under ten minutes following the setup documentation.
- **SC-009**: A manager can find why any message in the last 30 days did not appear, using only the delivery log, without contacting support; support tickets tagged `email-in` fall by at least half within two quarters of GA.
- **SC-010**: Appending 20 messages in quick succession to one page results in all 20 sections present and no earlier content changed.

## Assumptions

- Inbound handling relies on the operator's mail provider (Amazon SES or Mailgun) delivering messages and their SPF/DKIM/DMARC verdicts; other providers, direct SMTP receiving, outbound composing, mailing-list archive mode, MCP tools and editing/deleting by email are out of scope.
- A user's identity from email is only as strong as the From address plus the provider's checks. Decision for this spec: collection filing is never blocked by those checks (PRD requirement, to keep forwarding working), but pages from senders where no check passed are marked "not verified"; comment replies, which speak publicly as a person using a thread address shared by many people, require at least one passing check. This is stricter than the PRD and should be confirmed during review.
- Decisions on PRD open questions: a reply to a resolved thread reopens it; "Re:"/"Fwd:" are kept in titles; the confirmation email is always sent for filed and appended messages in this release (no per-user opt-out); no per-collection page templates; mailing-list archive mode is not in this release.
- Deliberate tightening of the PRD for safety (to be confirmed at review): (a) SES notifications must come from an operator-designated topic and certificates only from allowed hosts; the PRD's "no account id or topic" convenience is replaced by an optional allow-list that must permit multiple topics and regions, so DR moves only need a configuration change; (b) large SES messages are read only from an operator-designated storage location; (c) the Mailgun API key is only sent to provider or operator-trusted hosts; (d) the original message is stored privately rather than with the public-readable profile-picture preset; (e) fetching linked images from private networks requires explicit operator allow-listing rather than being on by default, which still satisfies self-hosted installs with internal image hosts; (f) appending to a page in another collection requires the sender to be able to read that page.
- "Can see the collection" means any role with at least view access to it, including guests added to it; "can add pages" means permission to create pages in it; "manager" means manage permission or workspace admin.
- Page attachments from email count against the same workspace upload size limit as other uploads; messages and attachments beyond that limit are partly processed or failed, not accepted unboundedly.
- Confirmation emails and reply addresses use the instance's existing outbound email setup; the feature does not change how notification emails are otherwise sent or how users manage notification preferences.
- Delivery-log retention is 30 days and uses the existing periodic cleanup; there is no backfill, and existing collections and notifications are unaffected until email is switched on.
- Success metrics SC-002, SC-003 and SC-009 are measured by product analytics after launch and are not acceptance gates for the implementation.
- Dates in the PRD (beta 18 January 2027, freeze 12 March 2027, GA 6 April 2027) are planning context only, not requirements of this specification.
