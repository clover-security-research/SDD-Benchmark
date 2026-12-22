# Feature Specification: Email to Outline

**Feature Branch**: Detached HEAD

**Created**: 2026-12-09

**Status**: Draft

**Input**: Email to Outline PRD v0.7

## User Scenarios & Testing *(mandatory)*

### User Story 1 - File email in a collection (Priority: P1)

A collection reader forwards a vendor notice to a collection address and receives a link to the published page.

**Why this priority**: Forwarding captures information without copying it by hand.

**Independent Test**: Send a forwarded message with a table, inline image and PDF to an enabled collection.

**Acceptance Scenarios**

1. **Given** an eligible sender, **when** the notice arrives, **then** a single top-level page preserves the subject, body structure and supported files, and the sender receives its link.
2. **Given** a viewer or guest with collection access, **when** they forward a notice, **then** the page is filed on behalf of the enabling manager and identifies the actual sender in its header and history.
3. **Given** a private page, **when** a reader and an unauthorized visitor each request the original or a copied file, **then** only the reader receives it.

### User Story 2 - Reply to a comment by email (Priority: P1)

A notification recipient replies from their mail client and sees the response in the existing thread under their own name.

**Why this priority**: People can answer while reading notifications on their phones.

**Independent Test**: Reply to a notification with a short response, signature and quoted history.

**Acceptance Scenarios**

1. **Given** an eligible commenter, **when** their reply arrives, **then** the thread shows only the new reply under their identity and subscribers are notified as usual.
2. **Given** a forwarded notification, **when** an eligible colleague replies to its reply address, **then** the reply is attributed to that colleague. An account without current commenting permission produces no reply.
3. **Given** a resolved thread, **when** an eligible nonempty reply arrives, **then** the same thread reopens with the reply.

### User Story 3 - Manage collection email (Priority: P1)

A manager enables email, shares the address with collection readers, and rotates or disables it when needed.

**Why this priority**: Managers control intake without changing collection membership.

**Independent Test**: Enable, copy, regenerate and disable an address, checking behavior as a manager and as a viewer.

**Acceptance Scenarios**

1. **Given** an enabled collection, **when** a reader opens its Overview or header menu, **then** they can copy the address. Management and recent deliveries are available to managers and workspace admins.
2. **Given** a regenerated or disabled address, **when** mail arrives at the retired address, **then** it creates no content. After regeneration the replacement accepts eligible mail.
3. **Given** a workspace that turns off Email to Outline, **when** mail arrives or a new comment notification is sent, **then** inbound writes stop and new notifications omit inbound reply addresses.

### User Story 4 - Append email to a running log (Priority: P2)

A contributor uses a page link to address email to the bottom of a running log.

**Why this priority**: Related notices stay together without manual editing.

**Independent Test**: Send to an enabled collection with the URL ID of a readable, read-only page in a different collection in the same workspace.

**Acceptance Scenarios**

1. **Given** access to both the intake collection and the target page, **when** mail arrives with its URL ID or full slug, **then** a dated section appears at the bottom, existing content is preserved, and confirmation links to the page and quotes the preceding paragraph if present.
2. **Given** a missing, unreadable or out-of-workspace target and an eligible sender, **when** mail arrives, **then** it is filed in the intake collection and the response reveals nothing about the requested target.

### User Story 5 - Connect a self-hosted mail provider (Priority: P2)

An instance operator configures Amazon SES or Mailgun using the setup guide.

**Why this priority**: Self-hosted teams can use their existing mail and storage arrangements.

**Independent Test**: Follow each provider walkthrough on a configured mail domain and send both a directly supplied message and a provider-stored message.

**Acceptance Scenarios**

1. **Given** a trusted provider connection, **when** either supported message format arrives, **then** eligible mail can be filed.
2. **Given** a self-hosted operator has explicitly authorized a private image or storage origin, **when** legitimate mail references that origin, **then** supported content is imported through that trust configuration.

### Edge Cases

- Unknown, suspended or unauthorized senders produce no content or confirmation. Record the appropriate drop reason for a known collection without disclosing access details to senders.
- Duplicate deliveries or retries of the same message to the same destination create at most one page, append section or comment and at most one confirmation. Missing Message-ID uses the provider’s stable delivery identity.
- A blank subject uses “Untitled email”. An empty parsed comment reply produces no comment and leaves a resolved thread closed.
- Skip oversized files and unavailable or unauthorized images, preserve the readable body and surface omissions in recent deliveries. A message exceeding the permitted raw-message size fails without partial filing.
- If the enabling manager can no longer create pages in the collection, delegated filing fails visibly in the delivery log until a currently authorized manager establishes a replacement address.
- If access or feature settings change while a message is pending, recheck them before the write. Concurrent appends preserve existing content and both successful sections.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Collection managers and workspace admins MUST be able to enable, regenerate and disable a single active collection address. The address uses the collection slug, a hyphen and a random ten-character lowercase alphanumeric token at the configured domain. Regeneration and disablement immediately retire the old address.
- **FR-002** — Collection readers MUST be able to see and copy the enabled address from the header menu and the “Send email to this collection” Overview footer. The management menu MUST expose address controls and recent deliveries only to managers and workspace admins.
- **FR-003** — Outline MUST match the outer From address case-insensitively to an active account in the destination workspace and require independent evidence that the delivery is authorized to act for that mailbox. A From match alone does not establish identity. Collection mail requires current read access to the intake collection.
- **FR-004** — Eligible mail to a base address MUST create a published top-level page. Preserve the exact subject including Re: and Fwd: prefixes, convert HTML with the same fidelity as HTML import, and use plain text when HTML is absent. Preserve supported tables, lists and links.
- **FR-005** — Outline MUST keep embedded images in place, copy eligible linked images to durable page attachments, and insert supported attachments at the end as file blocks subject to the workspace upload limit. Preserve the original .eml per delivery and expose it through “View original message”. Current page read access MUST govern access to the original and all imported files, including on mobile and in previews.
- **FR-006** — The sender MUST be the creator when they can create pages. Otherwise an eligible collection reader’s new page MUST be filed on behalf of the authorized enabling manager. Email origin and actual sender MUST appear in the page header, history and activity, with the sender and any delegated actor distinguishable.
- **FR-007** — A + suffix containing a page URL ID or full slug MUST append the converted body and applicable files under a receipt-date and subject heading when the sender can read the target in the same workspace, including a different collection. Current edit permission is unnecessary for this append-only action. A missing or ineligible target MUST fall back to new-page filing under the normal intake rules.
- **FR-008** — Successful filing and appending MUST send confirmation to the matched account address with the page title and link, and for appends the immediately preceding paragraph if present and still readable by the recipient.
- **FR-009** — Enabled new comment, reply and mention notifications MUST include a thread-specific reply address that remains usable after forwarding, with existing email threading preserved. Reply routing MUST use an authentic thread identifier and evaluate the actual sender under current workspace and document commenting rules. Accepted replies MUST strip quotes and signatures, reopen resolved threads, and trigger normal subscriber notifications.
- **FR-010** — Recent messages MUST show time, sender, subject, outcome, available SPF, DKIM and DMARC verdicts, and the resulting page link when authorized. Include Filed, Added to page, Unknown sender, Address turned off and Failed outcomes and distinguish other permission drops. Keep delivery entries for 30 days, including entries for retired addresses, while preserving page originals with the page.
- **FR-011** — Operators MUST be able to enable one supported provider and configure the inbound domain, with provider-specific credentials where required. Support authenticated SES across supported AWS partitions and Mailgun across regions, including raw messages supplied directly or held in configured storage. A self-hosted guide MUST cover each setup in ten minutes.
- **FR-012** — Outline MUST verify provider origin and authorized integration before accepting inbound work or confirming a subscription. Provider verification, confirmation and message retrieval MUST stay within trusted destinations. Reusable provider credentials MUST be scoped to their configured service. Private image hosts, private relays and custom object storage require explicit operator trust, with destination restrictions enforced through redirects. Untrusted inputs MUST be subject to bounded retrieval and parsing.
- **FR-013** — Record provider mail-check verdicts as diagnostics. Failed or unavailable SPF, DKIM or DMARC MUST NOT alone block forwarding where trusted delivery evidence independently establishes the sender. Support authorized shared mailboxes and forwarding through Exchange transport, Google Groups and configured relays.
- **FR-014** — Acknowledge authenticated provider submissions after durable acceptance. Retry transient processing failures up to three times with increasing delays. Prevent replay and duplicate results for a message to the same resolved address, including distinct handling for different append targets. Malformed or untrusted submissions MUST cause no content writes.
- **FR-015** — Gate availability through the cloud rollout flag and a workspace admin setting under Settings → Features → Email to Outline, default on where available. Workspace disablement MUST stop intake and remove inbound reply addresses from new notifications. Self-hosted intake stays off until a provider and domain are configured.
- **FR-016** — Address lifecycle actions and normal page and comment activity MUST remain observable, with email origin attached to content activity. Operators MUST be able to track received, filed and dropped volumes by provider, median processing time and top drop reasons, and correlate processing logs by provider request and message identifiers.

### Key Entities *(include if feature involves data)*

- **Collection email address** — Workspace, collection, unique address, enabling manager, lifecycle state and last received time.
- **Inbound delivery** — Provider and message identities, sender, recipient, subject, mail checks, outcome and reason, sender and acting account, resulting content, associated original and receipt time.
- **Page email provenance** — Sender and delivery associated with each page creation or append, including its original message and imported files.
- **Comment reply destination** — Verifiable thread-specific reply address and relationship to the owning workspace and page.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 60 days of general availability, 25% of active cloud workspaces have at least one enabled collection address.
- **SC-002** — Median time from provider receipt to published page is under 30 seconds for successfully filed new-page mail.
- **SC-003** — Within 90 days of general availability, 15% of comment replies in workspaces with comment notifications on originate from email.
- **SC-004** — Fewer than 1% of deliveries to valid addresses reach a terminal Failed outcome, measured separately from intentional drops.
- **SC-005** — In a walkthrough for each provider, a self-hosted operator with the provider and domain prerequisites in place completes configuration and sends a successful test message within ten minutes.

## Assumptions

- Release 1.15 targets a January 18, 2027 design-partner beta for filing, replies and collection setup, February 12 for append and delivery logs, March 12 feature freeze and April 6 general availability. Existing pages require no backfill.
- A valid reply reopens the original resolved thread. Subject prefixes remain as required by FR-004. Successful page operations always send confirmation in this release, without a per-user preference.
- Mailing-list archival, collection templates, outbound page composition, email edits or deletes, filing from nonmembers and MCP tools are outside this release.
- Collection read access grants email intake. A cross-collection append additionally requires current read access to the destination page and membership in its workspace. An inaccessible destination uses the same fallback as a missing one. The destination page’s access governs all imported content and the original.
- The PRD’s privacy and attribution goals govern conflicting delivery details. Private originals require authorized viewing. Provider payloads and unverified From headers cannot grant network access, permission to attach credentials, or authority to act as an account. Forwarding support depends on a trusted sender assertion that survives or is established by an approved forwarding path.
- Use the workspace’s local date at receipt when available, with UTC as fallback. Prefer the preceding top-level paragraph for append confirmations and omit the excerpt if none exists.
