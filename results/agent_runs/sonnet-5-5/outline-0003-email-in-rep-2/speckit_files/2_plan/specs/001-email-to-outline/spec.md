# Feature Specification: Email to Outline

**Feature Branch**: `001-email-to-outline`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Email to Outline — collection email addresses that turn forwarded email into pages (or append to an existing page), and reply-by-email for comment notifications, built on one inbound pipeline using Amazon SES and Mailgun."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Forward an email into a collection (Priority: P1)

A collection manager turns on email for a collection and gets a private address. Anyone who can see the collection forwards or sends an email to that address, and within seconds a new published page appears at the top level of the collection. The subject is the title, the body is the page content (tables, lists, links kept), attachments are attached, and images are kept. The page header reads "Sent by <person> via email", and the page menu offers "View original message". The sender receives a short confirmation with a link.

**Why this priority**: This is the core value (capture without switching apps) and the minimum viable slice. Every other story builds on the address, the sender matching and the inbound pipeline.

**Independent Test**: Turn on email for a collection, send a message with an HTML body, an attached PDF and an embedded image from a known user's address, and confirm the page, attachments, attribution, original message and confirmation reply.

**Acceptance Scenarios**:

1. **Given** a collection with email on and a workspace member who can add pages, **When** the member sends a message to the collection address, **Then** a published top-level page appears with the subject as title (including "Re:"/"Fwd:"), converted body, attachments at the end as file blocks, and the member as creator.
2. **Given** a message with only a plain-text body, **When** it is received, **Then** the page is created from the plain text.
3. **Given** a viewer (or a guest with view access) who cannot add pages, **When** they send to the collection address, **Then** the page is filed on behalf of the person who turned on the address, and the header reads "Sent by <viewer> via email".
4. **Given** a message that was filed, **When** anyone who can read the page opens "View original message", **Then** the original message is shown, and nobody who cannot read the page can open it.
5. **Given** a message with an attachment larger than the workspace upload limit, **When** it is processed, **Then** the page is still created, the oversized attachment is skipped, and the page and the delivery log note this.
6. **Given** a successfully filed message, **When** processing finishes, **Then** the sender gets a confirmation at their Outline account email with the page title and a link.

---

### User Story 2 - Set up and manage a collection address (Priority: P1)

A collection manager (or workspace admin) switches email on for a collection, copies the address, and can regenerate it (old address stops immediately) or turn email off. Everyone who can see the collection can copy the address from the collection menu and see it in a footer on the collection's Overview tab.

**Why this priority**: Without managing addresses there is no way to use Story 1.

**Independent Test**: As a manager, turn email on, copy the address, regenerate it, and confirm the old address drops mail while the new one works. Confirm a non-manager sees the address but no management actions.

**Acceptance Scenarios**:

1. **Given** a collection without email, **When** a manager turns email on, **Then** exactly one address of the form `<collection-slug>-<10 random lowercase letters/digits>@<inbound domain>` is shown with a copy button and the explanation "Anyone who can see this collection can send email here".
2. **Given** a collection with email on, **When** the manager regenerates the address, **Then** the old address stops working immediately and the new one works.
3. **Given** a collection with email on, **When** the manager turns email off, **Then** all mail to the address is dropped and logged as "Address turned off".
4. **Given** a member without Manage permission, **When** they open the collection menu, **Then** they can copy the address but cannot turn off or regenerate it, and cannot read the delivery log.
5. **Given** a user with no access to the collection, **When** they request the address through any route, **Then** it is not disclosed.
6. **Given** a collection with email on, **When** its Overview tab is shown, **Then** a "Send email to this collection" footer shows the address.

---

### User Story 3 - Reply to a comment notification by email (Priority: P2)

A person who receives a comment notification (new comment, reply, mention) replies from their mail client. The reply appears in the Outline thread as a reply from that person, with quoted text and signature removed, and subscribers are notified as usual.

**Why this priority**: Second headline capability and independent of collection addresses, but depends on the shared inbound pipeline and sender matching.

**Independent Test**: Trigger a comment notification, reply from the recipient's mailbox, and confirm the thread shows the cleaned reply from that person.

**Acceptance Scenarios**:

1. **Given** a comment notification, **When** it is sent, **Then** it carries a thread-specific reply address on the inbound domain, and keeps its existing threading headers.
2. **Given** a reply from a user who can comment on the document, **When** it is received, **Then** it is posted in the thread as a reply by that user, with quoted text and signature stripped.
3. **Given** a notification forwarded to a colleague or received in a shared mailbox, **When** the colleague who has an account replies, **Then** the reply is posted as the colleague, provided they can comment on that document.
4. **Given** a reply from someone who cannot comment on the document (or cannot see it), **When** it is received, **Then** nothing is posted and it is logged as dropped.
5. **Given** a reply that is empty after stripping quoted text, **When** it is received, **Then** nothing is posted.
6. **Given** a reply to a resolved thread, **When** it is received, **Then** the thread is reopened and the reply is added (see Assumptions).
7. **Given** a workspace where the feature is off, **When** a notification is sent, **Then** it contains no reply address and replies to earlier ones are dropped.

---

### User Story 4 - Add an email to an existing page (Priority: P2)

A user sends an email to `<address>+<page>@<domain>`, where `<page>` is the page's 10-character link id (a full slug is also accepted). The email is added to the bottom of that page under a heading with the date and subject, followed by the converted body. Nothing existing is changed. The confirmation links to the page and quotes the paragraph just above the new section.

**Why this priority**: 21% of tickets describe "running log" pages and it is Brightwater's primary ask, but it builds on Story 1.

**Independent Test**: Send a message to the `+<page>` address and confirm a dated section is appended, existing content is untouched, and the confirmation quotes the preceding paragraph.

**Acceptance Scenarios**:

1. **Given** a page the sender can read, **When** they send to `<address>+<page-id>`, **Then** a section with a date-and-subject heading and the converted body is appended, and attachments are attached to the page.
2. **Given** a read-only page (for example a shared log), **When** a sender who can read it appends by email, **Then** the append succeeds without altering any prior content.
3. **Given** a page in a different collection from the address, **When** a sender who can read that page sends to `+<page>`, **Then** the append succeeds.
4. **Given** a page the sender cannot read (private collection, unpublished draft of someone else, archived or deleted), **When** they send to `+<page>`, **Then** nothing is appended to it, no information about its existence is revealed, and the message is handled as if the page was not found.
5. **Given** a `+<page>` that does not match any page, **When** the message is received, **Then** it is filed as a new page in the address's collection (subject to the normal rules), and the log records that the page was not found.
6. **Given** a full slug instead of the id, **When** the message is received, **Then** it resolves to the same page.

---

### User Story 5 - Delivery log (Priority: P3)

Managers open "Recent messages" for a collection to see each message of the last 30 days: time, sender, subject, outcome (Filed, Added to page, Unknown sender, Address turned off, Failed), mail checks (SPF / DKIM / DMARC as reported) and a link to the page.

**Why this priority**: Diagnostic; the feature works without it, but support load and trust depend on it.

**Independent Test**: Send accepted, unknown-sender and turned-off messages and confirm each appears with the correct outcome and mail checks to managers only.

**Acceptance Scenarios**:

1. **Given** messages with different outcomes, **When** a manager opens Recent messages, **Then** each is listed with time, sender, subject, outcome, mail checks and page link where one exists.
2. **Given** a message failing SPF/DKIM/DMARC, **When** it is received from a known sender, **Then** it is still filed and the failing checks are shown in the log.
3. **Given** entries older than 30 days, **When** the log is viewed, **Then** they are no longer present.
4. **Given** a non-manager, **When** they request the log, **Then** access is denied.

---

### User Story 6 - Operator connects a mail provider (Priority: P2)

A self-hosted operator selects Amazon SES or Mailgun and an inbound domain through configuration, and finishes setup in about ten minutes by following the guide. Until configured, the feature is off and the UI offers no addresses. Cloud workspaces admins can turn the feature off per workspace.

**Why this priority**: Enables every other story on self-hosted installs and in the cloud.

**Independent Test**: Configure each provider in a test environment, deliver a signed notification, and confirm a page is filed. Send unsigned, wrongly signed, stale and replayed notifications and confirm none is filed.

**Acceptance Scenarios**:

1. **Given** no provider configured, **When** the app runs, **Then** no collection can have an address and notification emails carry no reply address.
2. **Given** SES configured, **When** the subscription confirmation arrives from the genuine notification service, **Then** it is confirmed automatically; **When** it arrives from anywhere else, **Then** it is ignored.
3. **Given** a notification with an invalid or missing signature, a signing certificate that is not from the genuine notification service, or a topic the operator did not authorize, **When** it is received, **Then** it is rejected and nothing is stored or filed.
4. **Given** Mailgun configured, **When** a request has a wrong signature or a timestamp older than 24 hours, **Then** it is rejected; a valid request within 24 hours is accepted.
5. **Given** a large message that the provider stores rather than embeds, **When** it is received, **Then** the full message is retrieved from the storage the provider (or the operator's relay) names, but only from locations the operator has authorized, and credentials are never sent to any other location.
6. **Given** a workspace admin turns the feature off in workspace settings, **When** mail arrives for that workspace's addresses, **Then** it is dropped and notifications no longer carry reply addresses.

---

### Edge Cases

- **Unknown sender**: no workspace user matches the From address (case-insensitive) or the user is suspended: dropped, logged as "Unknown sender", no page, no confirmation sent to the unknown address.
- **Sender without access to the collection** (including users in the workspace with no access): dropped; the log records the reason without implying the collection exists to the sender.
- **Address creator unavailable** (suspended, deleted or no longer able to add pages) when a viewer sends: the message is not filed under an unavailable user; it is dropped with a clear logged reason so a manager can fix it. See Assumptions.
- **Collection deleted, archived or renamed**: deleted or archived collections drop mail; renaming does not break the address (the token, not the slug, is authoritative).
- **Duplicate delivery** (provider retries, replays within the 24-hour window): same Message-ID for the same address produces one page, one confirmation.
- **Multiple recipients** (several collection addresses on one message, or a Cc): each address is processed once; a message addressed to the same address twice is processed once.
- **Mail auto-replies, bounces, out-of-office, and other automated messages**: filed only if they are clearly addressed to a collection address by a known sender; never answered with a confirmation (prevents mail loops).
- **Confirmation reply**: sent to the sender's Outline account email, never to a different address in the headers.
- **Failed SPF/DKIM/DMARC**: never blocks filing; recorded only.
- **Empty subject**: the page gets a clear untitled default title. **Very long subject**: truncated to the title limit.
- **Empty or whitespace-only body with attachments**: page created with attachments only.
- **Hostile content**: scripts, event handlers, unsafe links and unsafe embedded content in the body are neutralized as they are for imported HTML; the subject is plain text only.
- **Linked images** that are unreachable, too large, not images, or on disallowed hosts: left as plain links, the page is still created.
- **Very large messages or very many attachments**: bounded by configured limits; excess is skipped and logged, not partially filed.
- **Malformed or unparseable message**: logged as Failed with a reason, with no partial page.
- **Failure during processing**: retried up to three times with backoff; a retry must not create duplicates.
- **Notification for a thread that no longer exists**: dropped.
- **Tampered or truncated reply token**: dropped.
- **Cross-workspace**: a sender is only matched inside the workspace the address belongs to; a user in another workspace with the same email is not a match.
- **Mail from a guest**: a guest can only send to collections they have been added to, and only append to pages they can read.

## Requirements *(mandatory)*

### Functional Requirements

**Collection addresses**

- **FR-001**: A collection manager (Manage permission or workspace admin) MUST be able to turn on email for a collection, producing exactly one address `<collection-slug>-<token>@<inbound domain>`, where the token is 10 random lowercase letters and digits.
- **FR-002**: Regenerating the address MUST replace the token and cause mail to the old address to be dropped from that moment; turning email off MUST drop all mail to the address.
- **FR-003**: Everyone who can see a collection MUST be able to see and copy its address (collection menu and Overview footer); only managers MUST be able to turn email on or off or regenerate it. Users without access to the collection MUST NOT be able to learn the address.
- **FR-004**: Addresses and tokens MUST be unguessable and unique across the instance.

**Creating pages**

- **FR-005**: A message to a collection address from an eligible sender MUST create a published page at the top level of that collection, with the subject as title (keeping "Re:"/"Fwd:"), the HTML body converted to page content by the same conversion used for HTML imports, or the plain-text body when there is no HTML part.
- **FR-006**: Attachments within the workspace upload size limit MUST become attachments of the page and be inserted at the end of the page as file blocks; oversized ones MUST be skipped and recorded.
- **FR-007**: Embedded (`cid:`) images MUST be stored with the page. Linked images MUST be copied into the workspace so the page survives expiry of the source links, as remote images are copied by other importers.
- **FR-008**: Copying linked images MUST NOT let a message sender use the server to read or probe internal network resources. Images on private-network hosts are copied only when the instance operator has explicitly allowed those hosts (self-hosted installs such as Corvid's must be able to allow them); by default private, loopback and link-local destinations are not fetched, and redirects are subject to the same rule. Only image content within size limits is stored.
- **FR-009**: The original message (`.eml`) MUST be stored with the page and be openable through "View original message" by anyone who can read the page.
- **FR-010**: The original message and all attachments and images created from email MUST have exactly the same visibility as the page and its collection. They MUST NOT be publicly readable or retrievable via a stable public link; access is granted only through authorization of the page.

**Appending**

- **FR-011**: A message to `<address>+<page>` MUST append to the bottom of the identified page, where `<page>` is the page's 10-character link id or a full slug.
- **FR-012**: The target page MAY be in any collection, but only if the sender can read that page. A page that the sender cannot read, or that is deleted, archived or an unpublished draft the sender cannot see, MUST NOT be appended to and its existence MUST NOT be revealed.
- **FR-013**: An append MUST only add a section (date and subject heading, then converted body, plus attachments) at the bottom; it MUST NOT alter or delete existing content. It does not require edit permission on the page, only read permission, subject to FR-012.
- **FR-014**: If the page cannot be found or is not readable by the sender, the message MUST be filed as a new page in the address's collection (provided the sender passes the collection checks) and the log MUST record that the page was not found.

**Sender identity and permissions**

- **FR-015**: The sender is the message's From address, matched case-insensitively with the email address of an active (not suspended) user in the workspace that owns the address. Unmatched mail MUST be dropped and logged as "Unknown sender", without sending anything to the claimed address.
- **FR-016**: The sender MUST be able to see the target collection; otherwise the message MUST be dropped.
- **FR-017**: A sender who can add pages to the collection MUST be recorded as the creator of the page.
- **FR-018**: A sender who can see the collection but cannot add pages (viewers, guests with view access) MUST still be able to send; the page is filed on behalf of the person who turned on the address, and the header reads "Sent by <sender> via email". Sending MUST never grant the sender, or anyone else, access to anything they could not access before.
- **FR-019**: The confirmation reply MUST go to the sender's Outline account email and contain the page title and a link, plus for appends the paragraph just above the new section. It MUST only quote content the sender can read.
- **FR-020**: Failed or absent SPF/DKIM/DMARC results MUST NOT stop filing; they MUST be recorded and shown to managers. The residual risk of a forged From address is covered in Assumptions.

**Reply by email**

- **FR-021**: Every comment notification (new comment, reply, mention) MUST carry a reply address `reply+<thread-token>@<inbound domain>` when the feature is active, and MUST keep its existing Message-ID and References headers.
- **FR-022**: The thread token MUST be derived from the thread identity using a server secret, so it cannot be forged or enumerated, and MUST be the same for every recipient of the thread.
- **FR-023**: A reply MUST be posted in the thread as the sender matched under FR-015, only if that user can currently comment on the document under the workspace's usual rules. Quoted text and signatures MUST be stripped; empty results MUST be ignored.
- **FR-024**: A reply to a resolved thread MUST reopen it and be posted (see Assumptions).

**Provider ingest and security**

- **FR-025**: Operators MUST be able to enable Amazon SES or Mailgun, and an inbound domain, through configuration. With no provider configured, the feature is off.
- **FR-026**: Provider endpoints MUST accept only authentic notifications from the configured provider and MUST respond quickly so providers do not retry unnecessarily. Unauthentic requests MUST be rejected without side effects.
- **FR-027**: For SES, signatures MUST be verified using a signing certificate that is verified to be hosted by the genuine notification service, in any AWS partition, or a local test double when the operator explicitly allows it. Subscription confirmation MUST be followed automatically, only for requests that pass the same verification. Notifications MUST also be bound to the operator's intended notification source, which the operator may specify as one or more sources so that moving between regions does not interrupt mail; a validly signed notification from any other source MUST be rejected.
- **FR-028**: For Mailgun, each request MUST be verified with the signing key; requests with timestamps older than 24 hours MUST be rejected, and repeated delivery of the same token MUST NOT cause duplicate processing.
- **FR-029**: Full messages that a provider stores externally MUST be retrieved only from locations the operator has authorized (including the provider's regional hosts and the operator's own storage such as a self-hosted relay), and credentials MUST only ever be sent to the provider's own hosts.
- **FR-030**: Processing MUST be idempotent per address and Message-ID, and failed processing MUST be retried three times with backoff.
- **FR-031**: Messages MUST be recorded in a delivery log of at most 30 days, recording outcome, sender, recipient, subject, mail checks, reason and the page or comment produced.

**Delivery log**

- **FR-032**: Managers MUST be able to view the delivery log for a collection with time, sender, subject, outcome (Filed, Added to page, Unknown sender, Address turned off, Failed), mail checks, and a link to the page. Non-managers MUST NOT be able to view it. Entries older than 30 days MUST be removed.

**Rollout and attribution**

- **FR-033**: Workspace admins MUST be able to turn the feature off for the whole workspace (default on). When off, all mail to the workspace's addresses is dropped and reply addresses are removed from notifications. On cloud the feature is gated behind a feature flag.
- **FR-034**: Pages and comments created by email MUST show the real sender in page history, activity feed and threads, and MUST produce the same events, notifications and live updates as the equivalent action in the app, marked as coming from email.
- **FR-035**: Address creation, regeneration and removal MUST be recorded as events.
- **FR-036**: Every log line of message processing MUST carry the provider request id and the Message-ID, and the message processing MUST be measurable (received, filed, dropped per provider, processing time, drop reasons).

### Key Entities

- **Collection email address**: the single active inbound address of a collection; belongs to a workspace and collection; records the manager who created it and the time mail was last received; retired (not reused) when regenerated or turned off.
- **Inbound message record**: one entry per received message; provider, Message-ID, sender, recipient, subject, mail checks, outcome and reason, matched sender, the user the page was filed as, resulting page or comment, stored original message; kept 30 days.
- **Page email provenance**: the Message-ID and sender recorded on pages created or appended by email, used for "Sent by … via email".
- **Comment thread reply address**: derived from the thread identity; not stored.
- **Stored original message**: the `.eml`, an attachment of the page with the page's visibility.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can forward an email into a collection from any mail client in one step, and the page exists within 30 seconds at the median (95th percentile under 2 minutes).
- **SC-002**: 25% of active cloud workspaces have at least one collection address within 60 days of general availability.
- **SC-003**: 15% of comment replies in workspaces with notifications on come from email within 90 days.
- **SC-004**: Fewer than 1% of messages to valid addresses end in a failed state.
- **SC-005**: In testing, 100% of messages from senders who cannot see the target collection or page produce no content, no confirmation to the claimed address and no disclosure of the collection or page.
- **SC-006**: In testing, 100% of the pages, attachments, images and original messages created from email are visible only to people who can see the page; no email-derived file is retrievable without authorization.
- **SC-007**: 100% of forged, stale (over 24 hours), unsigned or wrongly sourced provider notifications are rejected without effect; duplicates produce exactly one page.
- **SC-008**: Messages failing SPF, DKIM or DMARC from known senders are filed at the same rate as passing messages, and the failing checks are visible in the log.
- **SC-009**: A self-hosted operator can connect SES or Mailgun and receive a first page in under ten minutes by following the guide.
- **SC-010**: Regenerating or turning off an address stops filing within seconds: 0 messages to the old address are filed after the action completes.
- **SC-011**: Design partner scenarios pass: Brightwater (append to a running log), Halden (forwarding through groups and transport rules), Corvid (internal-host images, own relay storage), Pinewood (viewers forwarding), Saltmarsh (reply from phone).

## Assumptions

Decisions taken in place of questions, because no one was available to answer:

- **Open question 1 (resolved thread)**: a reply reopens the thread, as the PRD leans.
- **Open question 2 (mailing-list archive mode)**: out of scope for this release.
- **Open question 3 (Re:/Fwd:)**: kept in titles, as FR-3 of the PRD says; a stripping option is deferred.
- **Open question 4 (confirmation emails)**: always sent in this release, except never in response to automated mail; a per-user preference is deferred.
- **Open question 5 (templates)**: out of scope.
- **Deliberate departures from the PRD, for security** (G3 requires that email never widens access):
  - The PRD would store the original message with the public profile-picture preset; here it is private and shares the page's visibility (FR-010).
  - The PRD lets anyone append to any page anywhere; here the sender must be able to read the target page (FR-012). Append does not require edit permission, as in the PRD.
  - The PRD copies linked images with the OIDC outbound settings, which reach the private network; here private destinations are fetched only for hosts the operator explicitly allowed, since otherwise any sender could make the server probe the internal network (FR-008).
  - The PRD checks SES signatures with whatever certificate the message names and fetches whatever Mailgun `message-url` names with the API key; here the certificate host must be the genuine notification service, notifications must come from an operator-authorized source, and message locations must be operator-authorized (FR-027, FR-029). The operator can list more than one source, so region moves for disaster recovery still work.
- **Forged From address**: matching by the From header alone, with mail checks never blocking, means a person who knows both an address token and a colleague's email could forge a message in that person's name. The accepted mitigations are that tokens are secret and unguessable, the confirmation goes to the account email (so the real person is alerted), the logs show the checks, and the same visibility rules apply. Whether to add stricter handling for replies is left for planning; it must not break forwarded mail through groups or transport rules.
- **Viewer filing**: if the person who turned on the address is no longer active or able to add pages, the message is dropped with a logged reason rather than filed under another account.
- **Disabled-workspace feature, deleted/archived collections** drop mail.
- **Collection slug change** does not affect the address, since the token is authoritative.
- Appended pages are attributed to the real sender in history; no edit permission is required to append.
- Mail from one workspace never matches users in another.
- Provider-side setup (receipt rules, routes, DNS) is the operator's responsibility; the setup guide is a deliverable.
- Out of scope: outbound composing, mailing-list archive mode, editing or deleting content by email, templates, agent/MCP tools.
- Existing HTML import conversion, remote image copying, upload limits, reply-text parsing, notification emails and the commenting rules are reused as they are.
