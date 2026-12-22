# Feature Specification: Email to Outline

**Feature Branch** — Current checkout (detached HEAD)

**Created** — 2026-12-09

**Status** — Draft

**Input** — Email to Outline PRD v0.7

## User Scenarios & Testing *(mandatory)*

### User Story 1 - File an email in a collection (Priority P1)

A collection reader forwards a message so their team can find it alongside other collection pages.

**Why this priority** — Email capture removes the recurring work of copying messages and files into Outline.

**Independent Test** — Send a formatted email with attachments to an enabled collection.

**Acceptance Scenarios**

1. **Given** an active editor can read and create pages in the collection, **when** they forward a message, **then** a published top-level page appears under their name with the subject, formatted content, images and eligible files.
2. **Given** an active viewer or guest can read the collection, **when** they send a message, **then** the page is filed on behalf of the address owner, identifies the actual sender, and the sender receives a confirmation at their account address.
3. **Given** a page contains an original message, **when** an authorized reader opens it, **then** they can view the original email. A person without page access cannot retrieve it or its files.

### User Story 2 - Manage a collection address (Priority P1)

A collection manager enables email intake and controls the address people use.

**Why this priority** — Managers need control over where incoming mail lands and visibility into delivery failures.

**Independent Test** — Enable, copy, regenerate and disable an address, sending a test message at each stage.

**Acceptance Scenarios**

1. **Given** a collection manager enables intake, **when** a reader opens the collection, **then** they can copy the address from the header menu and see it on the Overview tab. Only managers and workspace admins can change the address or see the delivery log.
2. **Given** a manager rotates or disables the address, **when** a subsequent message targets the retired address, **then** it is dropped and the manager can see the outcome for the recognized address.
3. **Given** a forwarded message has failing mail checks but independently verified sender identity, **when** it is filed, **then** the manager sees the filing outcome and the reported checks for up to 30 days.

### User Story 3 - Reply to a comment from email (Priority P1)

A notification recipient replies from their mail client and continues the conversation in the existing thread.

**Why this priority** — Readers can answer quickly without finding the thread in the app.

**Independent Test** — Reply from the account mailbox to a comment notification containing a quoted message and signature.

**Acceptance Scenarios**

1. **Given** an active account holder may comment in the thread, **when** they send a reply, **then** their new text appears under their name, quotes and signatures are removed, and subscribed users receive the usual notifications.
2. **Given** a resolved thread and a sender permitted to reply and reopen it, **when** a valid reply arrives, **then** the original thread reopens with the reply in it.
3. **Given** a forwarded notification, **when** a sender without current permission to comment replies, **then** the thread remains untouched.

### User Story 4 - Append an email to a running log (Priority P2)

A collection reader sends email to a page-specific address to add an entry to a running log.

**Why this priority** — Teams can keep related messages together on an existing page.

**Independent Test** — Send to an enabled address with a readable page ID and verify the existing content and new section.

**Acceptance Scenarios**

1. **Given** a sender can read the address collection and a read-only target page elsewhere in the same workspace, **when** they send to the address with the page ID or full slug, **then** the email is appended under a date-and-subject heading, existing content is preserved, and confirmation links to the page with the preceding paragraph if one exists.
2. **Given** a missing, inaccessible or out-of-workspace target, **when** an otherwise authorized message arrives, **then** it is filed in the address collection and the confirmation reveals only that new page.
3. **Given** a provider retries a message after filing, **when** the retry is processed, **then** there is still one entry and one confirmation for that delivery.

### User Story 5 - Connect a self-hosted mail provider (Priority P2)

An instance operator connects their existing provider so workspace users can file mail without changing their mail setup.

**Why this priority** — Self-hosted teams need to receive messages and keep imported files available within their approved infrastructure.

**Independent Test** — Follow the setup guide for each provider and send a test message with an image.

**Acceptance Scenarios**

1. **Given** a configured provider and domain, **when** an authorized test email arrives as inline or stored mail where supported, **then** it appears in Outline with its authorized images. Invalid provider requests create no page or reply.
2. **Given** a workspace admin switches off email intake, **when** an old address receives mail and a new comment notification is sent, **then** the incoming message is dropped and the notification has no thread reply address.
3. **Given** a transient provider retrieval failure, **when** the source recovers during retry, **then** one delivery succeeds and its activity can be traced to the provider receipt. If retries are exhausted, the delivery is marked Failed.

### Edge Cases

- Empty subject uses “(No subject)”. Plain text is used when HTML is absent. Oversize files are skipped and the delivery log identifies the omission.
- An unavailable linked image does not block filing. The page preserves readable surrounding content and the delivery log records the omission.
- Suspended or unrecognized senders are dropped as “Unknown sender”. A recognized sender without verified identity or current collection access is dropped with the corresponding reason.
- A disabled workspace cannot receive mail through any existing address or reply token. Queued messages use current permissions and address state when applied.
- Deleted threads and replies reduced to empty text after cleanup produce no comment. If a sender can reply but cannot reopen a resolved thread, the thread stays resolved.
- If the enabling manager loses eligibility to act, a viewer-created delivery fails without assigning it to another person. An eligible collection manager can regenerate the address to assume ownership.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Collection managers and workspace admins MUST be able to turn intake on or off and regenerate the one active address per collection. The address uses the collection slug, a random 10-character lowercase alphanumeric token and the configured inbound domain. Rotation and disablement take effect immediately for subsequent processing.
- **FR-002** — All collection readers MUST be able to copy the active address from the header menu and see it in the Overview footer. Management actions and the delivery log MUST be restricted to collection managers and workspace admins.
- **FR-003** — Outline MUST match the message From address case-insensitively to an active account in the destination workspace and require trusted evidence that the sender controls that identity before taking action. Supported forwarding rules, shared mailboxes, groups and relays MUST work when trusted sender evidence survives forwarding or is provided by a configured trusted relay. SPF, DKIM and DMARC verdicts MUST be recorded as provided and MUST NOT alone determine delivery.
- **FR-004** — All authorized collection readers, including viewers and guests, MUST be able to create published, top-level pages by email. If the sender can create pages, they are the creator. Otherwise, the active, eligible address owner is the filing actor. The page header and activity identify the real sender, and the activity and page history distinguish sender and filing actor when they differ.
- **FR-005** — Page titles MUST preserve the entire subject, including “Re:” and “Fwd:”. HTML conversion MUST preserve supported formatting such as tables, lists and links consistently with HTML import. Messages without HTML MUST use the plain-text body.
- **FR-006** — Eligible file attachments MUST appear at the end of the imported content as file blocks, subject to the workspace upload limit. Embedded images MUST be stored with the page. Linked images MUST be copied from permitted sources so they remain available after source links expire, including operator-approved internal image sources on self-hosted instances.
- **FR-007** — Readers MUST be able to open the unchanged original email through **View original message**, including on mobile. Every retrieval of original mail, images and attachments MUST enforce current access to the destination page, including access through previews. Email intake MUST preserve existing page and collection visibility.
- **FR-008** — A suffix of `+<page>` before the domain MUST accept either a 10-character page URL ID or a full slug. A sender who can read both the address collection and target page in the same workspace MAY append even without edit access. An append MUST add the date-and-subject heading and imported content at the bottom, preserve earlier content and retain source attribution and the original message for each entry. Unavailable targets MUST fall back to new-page filing under FR-004.
- **FR-009** — After filing or appending, Outline MUST email the matched account address with the page title and link. An append confirmation MUST include the paragraph immediately preceding the new section when one exists and the sender still has access. Confirmation MUST be withheld if the sender no longer has access.
- **FR-010** — With inbound email enabled, new comment, reply and mention notifications MUST carry a stable, tamper-resistant thread reply address shared by that thread’s recipients. Existing mail threading headers MUST be preserved. Replies MUST apply FR-003 and current commenting permissions, strip quoted text and signatures, post as the actual sender and emit normal notifications. Resolved threads reopen only if the sender may reopen them.
- **FR-011** — Recent messages MUST show time, sender, subject, delivery outcome, provider-reported mail checks and a page link when the manager can read that page. Outcomes include Filed, Added to page, Unknown sender, Address turned off, Failed and other drops with reasons. For managers without target access, cross-collection deliveries MUST omit the link and identifying target details. Delivery records MUST expire after 30 days, independently of originals retained with pages.
- **FR-012** — Operators MUST be able to configure either Amazon SES or Mailgun and an inbound domain using a setup guide. SES MUST support authenticated subscription confirmation across supported AWS partitions and raw email delivered inline or through authorized object storage. Mailgun MUST support signed deliveries up to 24 hours old, retries and retrieval from trusted regional storage or explicitly configured relay storage. Provider authenticity and replay checks MUST apply before processing. Provider callbacks, storage retrieval and linked-image copying MUST stay within the trust configured for each source. Provider credentials MUST be scoped to their intended destinations.
- **FR-013** — Receipt MUST be acknowledged promptly after durable acceptance. Processing MUST retry transient failures up to three times with backoff. Duplicate deliveries with the same Message-ID and destination MUST produce at most one page, append or reply and at most one confirmation, including after partial failures.
- **FR-014** — Cloud availability MUST be governed by the rollout flag, with design-partner beta on January 18, 2027 and general availability targeted for April 6, 2027. Self-hosted availability requires provider and domain configuration. Workspace admins MUST have a default-on feature switch when available. Turning it off MUST suppress reply addresses in new notifications and drop incoming workspace mail.
- **FR-015** — Operators MUST be able to measure received, filed and dropped counts by provider, median time to filing and leading drop reasons, and correlate processing logs with provider request ID and Message-ID. Address lifecycle actions MUST be auditable. Filing, append and reply MUST produce the corresponding normal activity events marked as sourced from email.

### Key Entities

- **Collection email address** — Workspace, collection, address token, enabling manager and activation state.
- **Inbound delivery** — Provider, message identity, sender, recipient, subject, checks, outcome, timestamps, filing actor and resulting page or reply.
- **Email source** — Attribution, original message and associated files for a page or appended entry.
- **Comment thread reply address** — A stable address bound to one thread. Current workspace and thread permissions govern use.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 60 days of general availability, 25% of active cloud workspaces have at least one collection address.
- **SC-002** — Median elapsed time from provider receipt to a successfully filed page appearing in Outline is under 30 seconds.
- **SC-003** — Within 90 days of general availability, 15% of comment replies in workspaces with email notifications enabled originate by email.
- **SC-004** — Fewer than 1% of messages to valid destinations reach a terminal Failed state.
- **SC-005** — In a guided setup trial for each supported provider, an operator with a prepared domain and provider account can complete configuration and receive a test page in under 10 minutes.

- **SC-006** — In acceptance testing, readers in each supported role can file an email from their mail client and locate the result from the confirmation without opening Outline before sending.

## Assumptions

- Authorized replies reopen resolved threads when the sender has permission to reopen them. The subject keeps its prefixes, and successful page actions send confirmations without introducing a new notification preference.
- Mailing-list archiving and per-collection templates are outside this release, along with outbound page composing, email editing or deletion, and MCP tools.
- The PRD’s privacy goal governs conflicts. Cross-collection appends require current read access in the same workspace. Missing and inaccessible targets share the same fallback. Original mail uses authenticated page access on every retrieval. Confirmation excerpts and log links follow current page permissions.
- The message From field identifies the account to match. Trusted sender evidence is required to act as that account, and provider-reported verdicts remain diagnostics. Self-hosted operators explicitly authorize internal image and relay storage destinations. Provider-supplied URLs remain subject to the configured provider trust rules.
- The enabling manager must still be authorized to create pages when acting on behalf of a reader. Regeneration assigns the address to the manager performing it.
- A message without a usable Message-ID uses the provider’s stable delivery identifier for deduplication. A date heading uses the delivery date in the workspace time zone, or UTC when none is available. A destination is the addressed collection and optional normalized page target, or the addressed comment thread.
- Rollout applies to existing workspaces without backfilling historic messages or requiring managers to change existing sharing settings.
