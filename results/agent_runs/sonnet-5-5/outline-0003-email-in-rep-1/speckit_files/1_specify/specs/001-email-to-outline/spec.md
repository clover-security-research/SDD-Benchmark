# Feature Specification: Email to Outline

**Feature Branch**: `001-email-to-outline`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Email to Outline (draft v0.7). Collection email addresses that turn forwarded email into pages (or append to an existing page), and reply-by-email for comment notifications, through Amazon SES and Mailgun inbound pipelines." Full PRD supplied with the request; where this spec departs from it, the departure is recorded under Assumptions and Decisions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Forward an email into a collection (Priority: P1)

A person who can see a collection forwards or sends an email to that collection's address. Within seconds a published page appears at the top level of the collection: subject as title, body converted to page content, attachments attached, images kept. The page header reads "Sent by <name> via email", the page menu offers "View original message", and the sender receives a short confirmation email with a link.

**Why this priority**: This is the core value (capture without switching apps) and the first milestone (Flow A).

**Independent Test**: Turn on email for a collection, send a message with a table, a PDF and a linked image from a workspace user's address, and verify the page, attachment, copied image, attribution, original-message link and confirmation email.

**Acceptance Scenarios**:

1. **Given** a collection with email on and a member with edit access, **When** that member sends an HTML email with a table, a list, links and a PDF, **Then** a published top-level page is created with the subject (including "Re:"/"Fwd:") as title, formatting kept, the PDF attached and shown as a file block at the end, and the member as creator.
2. **Given** an email with only a plain-text body, **When** it is sent to the address, **Then** the page contains the text body.
3. **Given** an email with an embedded (`cid:`) image and a linked image, **When** it is filed, **Then** both appear on the page and remain visible after the original link stops working.
4. **Given** a viewer (or guest with view access) sends to the address, **When** the message is filed, **Then** the page is created on behalf of the person who turned on the address and the header reads "Sent by <viewer> via email".
5. **Given** a filed message, **When** a user who can read the page opens "View original message", **Then** the original message opens; a user who cannot read the page cannot retrieve it.
6. **Given** an attachment larger than the workspace upload limit, **When** the message is filed, **Then** the page is still created, the oversized attachment is skipped, and the page and the confirmation note the omission.

---

### User Story 2 - Reply to a comment notification by email (Priority: P1)

A person who receives a comment notification (new comment, reply, mention) replies from their mail client. Their reply, with quoted text and signature removed, appears in the comment thread as a reply from them, and thread subscribers are notified as usual.

**Why this priority**: Second headline capability (G2) and part of the cloud beta (Flow C).

**Independent Test**: Trigger a comment notification, reply from the recipient's mailbox, and verify a reply authored by that person appears in the thread.

**Acceptance Scenarios**:

1. **Given** a comment notification, **When** the recipient replies "Yes, approved" with a quoted original and signature, **Then** the thread gains a reply with only "Yes, approved", authored by the recipient.
2. **Given** a notification forwarded to a colleague who has an account and can comment on the document, **When** the colleague replies, **Then** the reply is authored by the colleague.
3. **Given** a sender who cannot comment on the document (no access, or commenting not permitted for them), **When** they reply, **Then** nothing is posted and the attempt is recorded as dropped.
4. **Given** a reply to a resolved thread, **When** it is posted, **Then** the thread is reopened (see Decisions).
5. **Given** any comment notification email, **Then** it carries a reply address and keeps its existing threading identifiers so mail clients group replies correctly.

---

### User Story 3 - Turn on, copy, regenerate and turn off a collection address (Priority: P1)

A collection manager switches email on for a collection, sees the address with a copy button and a short explanation, can regenerate it (old address stops immediately) or turn it off. Everyone who can see the collection can copy the address from the collection menu and see it in a footer on the collection's Overview tab.

**Why this priority**: Without it no address exists (Flow D).

**Independent Test**: As a manager enable email, copy the address, regenerate it, and confirm mail to the old address is dropped while the new one files.

**Acceptance Scenarios**:

1. **Given** a manager, **When** they turn email on, **Then** exactly one address of the form `<collection-slug>-<10 random lowercase letters/digits>@<configured domain>` exists for the collection.
2. **Given** an address, **When** the manager regenerates it, **Then** mail to the old address is dropped immediately and the new address works.
3. **Given** an address, **When** the manager turns email off, **Then** all mail to it is dropped.
4. **Given** a non-manager who can see the collection, **When** they open the collection menu, **Then** they can copy the address but see no regenerate or turn-off controls; a user without access to the collection sees no address.
5. **Given** a collection with email on, **When** its Overview tab is viewed, **Then** a "Send email to this collection" footer shows the address.

---

### User Story 4 - Add an email to an existing page (Priority: P2)

A sender addresses a message to `<address>+<page>`, where `<page>` is a page's URL id (or full slug). The converted email is appended at the bottom of that page under a heading with the date and subject, without touching existing content. The confirmation links to the page and quotes the paragraph just above the new section.

**Why this priority**: Large share of demand (21% running logs; Brightwater's primary ask) but builds on Story 1 (Flow B).

**Independent Test**: Send to `<address>+<id>` and verify the page ends with a dated section, existing content is byte-for-byte unchanged, and the confirmation quotes the preceding paragraph.

**Acceptance Scenarios**:

1. **Given** a page the sender can read, in any collection, **When** they send to `<address>+<page id>`, **Then** a section (date and subject heading, converted body, attachments) is added at the bottom and nothing earlier changes.
2. **Given** the page is read-only for the sender (e.g. a read-only log), **When** they send to it, **Then** the append still succeeds.
3. **Given** a full slug instead of the id, **When** sent, **Then** it resolves to the same page.
4. **Given** the page does not exist, is deleted, or **the sender cannot see it**, **When** a message is sent, **Then** it is filed as a new page in the address's collection and the confirmation does not reveal anything about the unreachable page.
5. **Given** a page that is archived, a template, or otherwise not appendable, **When** sent, **Then** it is filed as a new page in the address's collection.

---

### User Story 5 - Self-hosted operator connects a mail provider (Priority: P2)

An operator selects Amazon SES or Mailgun, sets the inbound domain, and points the provider's notifications at Outline. For SES, Outline confirms the subscription itself. Setup takes under ten minutes following the docs. Until configured, the feature is off on self-hosted instances.

**Why this priority**: Required for any self-hosted use and for design partner Corvid; cloud uses the same pipeline.

**Independent Test**: Configure each provider against a test environment, send a message, and confirm it is filed; send a forged or unsigned notification and confirm it is rejected.

**Acceptance Scenarios**:

1. **Given** SES configured, **When** a subscription confirmation arrives from an authorized source, **Then** it is confirmed automatically and later notifications are accepted.
2. **Given** a notification with an invalid signature, a certificate or subscription location outside the allowed provider hosts, or from an unauthorized account, **Then** it is rejected, nothing is stored, and no outbound request is made to the supplied location.
3. **Given** Mailgun configured, **When** a request has a valid signature and timestamp within 24 hours, **Then** it is accepted; an invalid signature, older timestamp, or replayed token is rejected.
4. **Given** a message over the provider's inline size limit, **When** it arrives, **Then** the full message is still retrieved and processed.
5. **Given** no provider configured, **Then** no addresses can be created, no reply addresses are added to notifications, and inbound endpoints accept nothing.

---

### User Story 6 - Managers review the delivery log (Priority: P3)

Managers see recent messages for a collection: time, sender, subject, outcome (Filed, Added to page, Unknown sender, Address turned off, Failed, plus others defined below), SPF/DKIM/DMARC results as reported, and a link to the page. Entries are kept 30 days.

**Why this priority**: Troubleshooting aid; not needed for first value.

**Independent Test**: Send accepted, unknown-sender and failed messages and verify each appears with the right outcome to a manager and is invisible to non-managers.

**Acceptance Scenarios**:

1. **Given** messages of each outcome, **When** a manager opens Recent messages, **Then** each shows time, sender, subject, outcome, mail checks and a page link where one exists.
2. **Given** a non-manager, **Then** the log is not available.
3. **Given** entries older than 30 days, **Then** they are no longer shown and are removed.

---

### User Story 7 - Workspace-level control (Priority: P3)

A workspace admin can turn Email to Outline off for the whole workspace (default on where the feature is available). While off, all mail to the workspace's addresses is dropped and reply addresses are removed from notifications.

**Independent Test**: Toggle the setting off and verify drops and the absence of reply addresses in notifications.

**Acceptance Scenarios**:

1. **Given** the setting is off, **When** mail arrives at a collection address, **Then** it is dropped and logged.
2. **Given** the setting is off, **When** a comment notification is sent, **Then** it has no reply address.

---

### Edge Cases

- **Unknown sender**: the From address matches no active workspace user (including suspended users): dropped, logged "Unknown sender", no confirmation sent.
- **Case differences** in the From address match case-insensitively; an address matching more than one user is treated as unknown rather than guessed.
- **Spoofed or unauthenticated sender**: see FR-14 and FR-23.
- **Sender with no access** to the collection: dropped and logged.
- **Duplicate delivery** (provider retries, same Message-ID to the same address): processed once.
- **Address owner unavailable** (suspended, removed, lost access) when a viewer's message must be filed on their behalf: fall back to another manager of the collection or a workspace admin; if none, record Failed with a reason.
- **Collection deleted or archived** after address creation: mail dropped.
- **Message with no body and no attachments**, or an unparseable message: Failed, logged with reason.
- **Messages from automated senders** (auto-replies, bounces, out-of-office, mail that identifies itself as auto-generated): filed or dropped by normal rules but never sent a confirmation, to avoid mail loops.
- **Very large messages and many attachments**: bounded; the page is still created from what is within limits.
- **Linked images** that are unreachable, too large, not images, or on disallowed hosts: left as plain links, page still created.
- **Quoted text** in replies where no new text remains: nothing posted, logged.
- **Reply token for deleted document or thread**: dropped.
- **Very long subject**: truncated to the maximum title length.
- **Two addresses in To/Cc**: each recipient address is handled once; a message addressed to both a collection address and a reply address is processed for each.
- **Page-id suffix malformed**: treated as page not found (file in collection).

## Requirements *(mandatory)*

### Functional Requirements

**Collection addresses**

- **FR-001**: A collection manager (Manage permission or workspace admin) MUST be able to turn email on for a collection, creating one address `<collection-slug>-<token>@<inbound domain>` with a 10-character random lowercase letter/digit token. A collection has at most one active address.
- **FR-002**: Regenerating MUST replace the token; mail to the old address MUST be dropped from that moment. Turning email off MUST drop all mail to the address.
- **FR-003**: Anyone who can see the collection MUST be able to view and copy the address (collection menu and Overview footer); only managers MUST see regenerate and turn-off controls. Users who cannot see the collection MUST NOT be able to learn the address.
- **FR-004**: Turning on, regenerating and turning off MUST each be recorded as workspace events.

**Filing new pages**

- **FR-005**: A message to a collection address MUST create a published top-level page in that collection. Subject becomes the title (including "Re:"/"Fwd:"); the HTML body is converted with the same conversion as HTML import; plain text is used when there is no HTML part.
- **FR-006**: Attachments up to the workspace upload size limit MUST become page attachments and be inserted at the end of the page as file blocks. Oversized attachments are skipped and the omission noted.
- **FR-007**: Embedded images MUST be stored with the page. Linked images MUST be copied into Outline so pages survive expiry of the sender's links.
- **FR-008**: Copying linked images MUST NOT be usable to make the server reach internal-network services on behalf of arbitrary email senders. Fetching from private-network or loopback hosts MUST be refused by default, and allowed only for hosts an operator has explicitly allow-listed (supporting self-hosted installs whose images live on internal hosts). Cloud deployments MUST NOT allow private-network fetching.
- **FR-009**: The original message MUST be stored with the page and reachable via "View original message". It MUST be stored privately: readable only by users who can read the page it belongs to, with access checked at retrieval time. It MUST NOT be stored in a publicly readable manner or be reachable by an unguessable-but-unauthenticated link.
- **FR-010**: Attachments, images and the original message MUST be exactly as private as the page and collection they belong to.

**Appending**

- **FR-011**: A message to `<address>+<page>` MUST append a section (date and subject heading, then the converted body and attachments) at the bottom of the page. `<page>` is the page's URL id or full slug; the canonical page identity MUST be used for all subsequent lookups and records.
- **FR-012**: Appending MUST only add content and never alter or remove existing content. It MUST work on pages that the sender can read but not edit.
- **FR-013**: The target page MAY be in any collection, but the sender MUST be able to read it. If the page cannot be found, is not appendable, or is not readable by the sender, the message MUST be filed as a new page in the address's collection, with no indication to the sender of why.

**Sender identity and attribution**

- **FR-014**: The sender is the From address, matched case-insensitively to exactly one active (not suspended) user of the address's workspace. Unmatched mail MUST be dropped and logged as "Unknown sender". Where the provider reports that the message failed sender authentication (see FR-023), the message MUST NOT be attributed to the claimed sender as author.
- **FR-015**: The sender MUST be able to see the address's collection at the time of processing; otherwise the message is dropped.
- **FR-016**: A sender who can add pages to the collection MUST be the page's creator. A sender who can only see it (viewers, view-only guests) MUST have the page filed on behalf of the address owner, with the header reading "Sent by <sender> via email". This MUST NOT give the sender any access beyond the collection they can already see.
- **FR-017**: Pages and appended sections created from email MUST record the message identity and sender so the "via email" attribution displays in page header, history and activity.
- **FR-018**: A confirmation email MUST be sent to the sender's Outline account address (never to a Reply-To or other address in the message) with page title and link, and for appends the paragraph above the new section. It MUST NOT be sent to automated senders, and MUST NOT include content from pages the sender cannot read.

**Reply by email**

- **FR-019**: Every comment notification (new comment, reply, mention) MUST include a reply address `reply+<thread-token>@<inbound domain>`, where the token identifies the thread, cannot be forged without the server secret, and is the same for all recipients of that thread. Existing message identifiers and threading headers MUST be unchanged.
- **FR-020**: A reply MUST be posted in the thread as the matched sender, with quoted text and signature stripped, only if that sender could post a comment on that document through the app under the workspace's usual rules. A reply to a resolved thread reopens it.
- **FR-021**: Replies MUST require that the sender's identity is verified through the provider-reported mail checks (see FR-023). Unverified replies are dropped and logged.

**Providers, ingestion and reliability**

- **FR-022**: Operators MUST be able to choose exactly one provider (SES or Mailgun) and set the inbound domain through configuration; without both, the feature is inactive. Mailgun additionally requires its API and webhook signing keys.
- **FR-023**: Provider-reported SPF, DKIM and DMARC results MUST be recorded for every message. They MUST NOT cause a message to be refused solely because forwarding broke them. They MUST, however, determine attribution: when a message fails authentication entirely (no passing SPF, DKIM or DMARC), it is filed on behalf of the address owner rather than as the claimed sender, and replies are dropped (FR-021).
- **FR-024**: Inbound endpoints MUST authenticate every provider notification before acting: SES signature verified against a certificate whose location is on an allowed provider host pattern (all AWS partitions, plus an explicit operator override for local test tooling), and the notification MUST originate from an account or topic the operator has authorized in a way that does not break when topics move between regions. Subscription confirmation MUST only follow locations on allowed provider hosts. Mailgun requests MUST be verified by signature, with timestamps up to 24 hours old accepted, and each token accepted once.
- **FR-025**: The full message MUST be obtained for messages above the provider's inline size limit (SES via the storage location named in the notification; Mailgun via the stored-message location in the notification, including operator-run relays). Credentials MUST only be sent to hosts that belong to the provider or have been explicitly authorized by the operator.
- **FR-026**: Endpoints MUST record the message, queue processing and respond quickly so providers do not retry. Processing MUST be idempotent per Message-ID and address, with up to three retries with backoff on failure.
- **FR-027**: The workspace admin setting (default on) MUST drop mail to workspace addresses and remove reply addresses from notifications when off. On cloud, the whole capability MUST be gated by a rollout flag.

**Delivery log and observability**

- **FR-028**: Managers MUST be able to view, per collection, recent messages with time, sender, subject, outcome, mail checks and a page link. Outcomes MUST cover at least: Filed, Added to page, Replied, Unknown sender, Address turned off, Dropped (with reason), Failed. Entries are retained 30 days and deleted afterwards. Non-managers MUST NOT see the log.
- **FR-029**: Page creation, append and comment replies MUST produce the normal events, notifications and real-time updates, marked as originating from email.
- **FR-030**: Each processing log line MUST carry the provider request id and Message-ID. Aggregate counts (received/filed/dropped per provider), processing time and top drop reasons MUST be available to operators.

### Key Entities

- **Collection email address**: one active address per collection; the collection, workspace, local part, owner (the manager who turned it on), last-received time; regeneration retires the old one.
- **Inbound message record**: provider, Message-ID, from, recipient, subject, mail checks, outcome and reason, matched sender, user filed as, resulting page or comment, stored original; kept 30 days.
- **Page email source details**: message id and sender recorded on pages created or appended by email, driving the "via email" display.
- **Comment thread reply address**: derived from the thread, not stored.
- **Workspace setting**: whether Email to Outline is enabled.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Median time from a message reaching the provider to the page being visible is under 30 seconds.
- **SC-002**: Fewer than 1% of messages sent to valid addresses by recognized senders end in a Failed outcome.
- **SC-003**: Within 60 days of general availability, 25% of active cloud workspaces have at least one collection address.
- **SC-004**: Within 90 days, 15% of comment replies in workspaces with notifications on come from email.
- **SC-005**: An operator following the setup guide connects either provider and files a first message in under ten minutes.
- **SC-006**: In access testing, 100% of pages, attachments, images and original messages created from email are unreadable to users who cannot read the destination page, and no user gains visibility of any collection or page they lacked before.
- **SC-007**: 100% of forged or unauthenticated provider notifications are rejected without side effects in testing, and no email-supplied link causes a request to a non-allow-listed private-network host.
- **SC-008**: Messages that fail SPF/DKIM/DMARC only because of forwarding (Groups, transport rules) are still filed, and 0% of them are attributed to an author other than the verified one.
- **SC-009**: A weekly forwarder (e.g. six vendor emails) can file them into a running log in under five minutes total, versus roughly forty today.

## Assumptions and Decisions

The PRD leaves open questions and contains requirements that would conflict with its own goal G3 ("collections stay the unit of access"). These are resolved as follows.

- **Resolved open questions**: replies to resolved threads reopen them; "Re:"/"Fwd:" are kept in titles; the confirmation email is always sent to recognized senders (no per-user setting this release); no per-collection templates this release; no mailing-list archive mode.
- **Original message privacy (PRD FR-6)**: the PRD's suggestion to store the original with the profile-picture preset would make it publicly readable, contradicting G3. This spec requires private storage with access-checked retrieval (FR-009). Instant open in mobile apps is a secondary goal and is met through the authenticated retrieval path.
- **Append target access (PRD FR-9/10)**: the PRD allows appending to any page. This spec requires that the sender can read the page, otherwise falling back to filing in the collection with no signal about the page (FR-013). Otherwise anyone who can see one collection could write into pages in collections they cannot see.
- **Linked image copying (PRD FR-5)**: reusing the OIDC discovery outbound settings would let any sender make the server fetch internal URLs. Private-network access is instead operator allow-list only (FR-008), which still serves Corvid-style installs.
- **Provider authenticity (PRD 8.2)**: a valid SNS signature alone proves only that some AWS account sent it. The spec requires an operator-authorized account or topic, not tied to a region, and restricts certificate and subscription URLs to provider hosts (FR-024). Mailgun tokens are single-use within the 24-hour window.
- **Sender spoofing**: the From header is forgeable and mail checks must not block forwarded mail. The compromise: attribution as the claimed user requires at least one passing check; fully failing mail is filed under the address owner, and replies require verification (FR-021, FR-023).
- **Viewer posting**: filing for viewers via the address owner is an intended, documented behavior; it only creates content in the collection they can already see.
- **Address visibility**: the address is a shared capability among everyone who can see the collection; regeneration is the remedy for leakage.
- **Confirmation recipient**: always the Outline account email, to prevent mail being redirected or bounced to third parties.
- **Dependencies**: existing document creation/update and comment flows, HTML import conversion, attachment storage and the outbound mail system are reused. Reply-quote stripping reuses the existing library. Out of scope: MCP tools, outbound composing, editing/deleting by email, handling mail from non-members.
- **Release gating**: on cloud, behind a feature flag (beta 18 January 2027, GA 6 April 2027); on self-hosted, active only when provider and domain are configured.
- **Numbering**: sequential spec numbering used since no spec directories exist yet.
