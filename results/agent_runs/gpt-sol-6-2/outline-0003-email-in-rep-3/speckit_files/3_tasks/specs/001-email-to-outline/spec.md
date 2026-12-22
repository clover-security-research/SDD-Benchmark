# Feature Specification: Email to Outline

**Feature Branch**: Detached checkout

**Created**: 2026-12-11

**Status**: Draft

**Input**: Email to Outline PRD v0.7, dated 2026-12-02

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Forward email into a collection (Priority: P1)

A contributor forwards a message and gets a published page with its formatted body, images, and attachments.

**Why this priority**: Capturing information from a mail client removes the primary manual copying step.

**Independent Test**: Forward a formatted notice with a PDF and two kinds of images to an enabled collection.

**Acceptance Scenarios**:

1. **Given** a sender with create access, **when** their forwarded notice arrives, **then** it becomes a top-level published page they created, the subject retains its prefix, the formatting and eligible files are present, and the sender receives a link.
2. **Given** a viewer or guest with collection read access, **when** they send a plain-text message, **then** it is filed under the address owner with the actual sender shown in the page header.
3. **Given** a filed message, **when** a reader opens **View original message**, **then** they can view the original. A user without page access cannot retrieve it or its files, including through a copied link.
4. **Given** a forwarded message from an eligible sender with independently verified sender identity, **when** provider mail checks report failures, **then** the message is filed and the reported results are visible to the collection manager.

### User Story 2 - Manage collection email (Priority: P1)

A collection manager enables delivery and can revoke an address. Readers can find and copy the current address.

**Why this priority**: Collection delivery depends on a discoverable address with a clear revocation control.

**Independent Test**: Enable, copy, regenerate, and disable an address with separate manager and viewer accounts.

**Acceptance Scenarios**:

1. **Given** an eligible collection, **when** a manager enables email, **then** collection readers can copy the address from the header menu and see it in Overview, and management controls are restricted to managers and workspace admins.
2. **Given** a live address, **when** a manager regenerates or disables it, **then** mail to the prior address cannot change content after the revocation takes effect.
3. **Given** deliveries with mixed outcomes, **when** a manager opens **Recent messages**, **then** they see the retained delivery details and only target links they can access.

### User Story 3 - Reply to comments from email (Priority: P1)

A notification recipient answers in their mail client and the reply appears under their own name in the existing thread.

**Why this priority**: A quick response should require only the mail client where the notification was read.

**Independent Test**: Reply to a comment notification with a one-line answer, a signature, and quoted text.

**Acceptance Scenarios**:

1. **Given** a comment, reply, or mention notification, **when** an eligible user replies, **then** only their answer appears in the thread under their name and subscribers receive their usual notifications.
2. **Given** a forwarded notification, **when** an eligible colleague replies to its thread address, **then** the reply is attributed to that colleague. An account lacking permission to comment cannot post through the same address.
3. **Given** a resolved thread, **when** an authorized email reply succeeds, **then** that thread reopens and contains the reply.

### User Story 4 - Append email to a running log (Priority: P2)

A contributor uses an address with a page suffix to add the next entry to an existing log, including a readable log in another collection in the same workspace.

**Why this priority**: Running logs keep recurring notices together.

**Independent Test**: Send to a suffixed address using a viewer account and inspect the page and confirmation.

**Acceptance Scenarios**:

1. **Given** read access to the addressed collection and a read-only target in the same workspace, **when** the sender uses the URL ID or full page slug, **then** one new section appears at the bottom with a date, subject, body, and eligible files. Existing content stays intact and confirmation includes the preceding paragraph if present.
2. **Given** an eligible sender and a suffix that does not identify an eligible readable page, **when** the message arrives, **then** it becomes a new page in the addressed collection without revealing whether a restricted page exists.
3. **Given** two distinct deliveries to the same page, **when** both finish, **then** both sections are present once and neither overwrites the other.

### User Story 5 - Connect a self-hosted mail provider (Priority: P2)

An operator connects SES or Mailgun so inbound email works with the organization's existing mail routing.

**Why this priority**: Self-hosted workspaces need to capture messages from existing forwarding rules and internal tools.

**Independent Test**: Follow the setup guide using each supported provider and send a sample message.

**Acceptance Scenarios**:

1. **Given** an operator with provider and domain access, **when** they configure either provider, **then** they can capture a test message, including when the original is stored by an approved provider or relay.
2. **Given** an approved internal host, **when** a message includes an image from that host, **then** Outline copies the image into the page and renders it after the source becomes unavailable.
3. **Given** a disabled workspace or unconfigured instance, **when** mail arrives or a comment notification is sent, **then** mail cannot change content and the notification omits the inbound reply address.

### Edge Cases

- Unknown or suspended senders, unverifiable sender identity, and insufficient access cause a drop without sending confirmation.
- Oversized files are omitted while the rest of the message is filed. A failed image copy leaves readable fallback text and is recorded as an omission. A missing subject uses “Untitled email.”
- A reply that is empty after cleanup, or targets a missing or inaccessible thread, is dropped without reopening a thread or notifying subscribers.
- Duplicate provider deliveries, partial processing failures, and worker retries produce at most one page, append, comment, and confirmation per message and destination.
- A failed confirmation is retried independently of the content change. A final failure is visible to managers for collection deliveries.
- Workspace or address revocation and sender permission changes take effect for work that has yet to commit.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Collection managers with Manage permission and workspace admins MUST be able to enable, regenerate, and disable collection email. There MUST be at most one live address per collection, using its slug and a random 10-character lowercase alphanumeric token at the configured inbound domain.
- **FR-002**: Everyone who can read an enabled collection MUST be able to copy the current address from the collection header menu and see it in the Overview footer. Regeneration and disablement MUST immediately invalidate the affected address, including routing with page suffixes.
- **FR-003**: An accepted message to a base address MUST create a published, top-level page with the subject as title, including reply and forward prefixes. Use the HTML body with the same formatting support as HTML import and use plain text when HTML is absent.
- **FR-004**: Include email files within the workspace upload limit as file blocks at the end of the imported content. Preserve embedded images and copy permitted linked images into the page so they survive source expiration. Operators MUST be able to authorize specific internal image origins on self-hosted instances. All retrieval MUST enforce destination restrictions and bounded reads, including on redirects.
- **FR-005**: Readers MUST be able to open each original message as an .eml from the destination page, including from signed-in mobile clients. Page access MUST govern originals, imported files, and images, including when accessed from previews or copied links. Original messages MUST remain available with the page after the delivery log expires.
- **FR-006**: A page suffix MUST accept a 10-character document URL ID or full page slug. An eligible sender with read access to both the addressed collection and a published destination in the same workspace MUST be able to append regardless of edit permission. Append a heading with date and subject followed by the converted body and eligible files. Missing, inaccessible, unpublished, or out-of-workspace destinations MUST be treated like a missing destination and filed in the addressed collection.
- **FR-007**: Match the message From address exactly and case-insensitively to an active account in the destination workspace. Inbound provider authenticity and the sender's entitlement to use that mailbox MUST be verified before mutation. Forwarding and shared mailboxes MUST be supported when that entitlement can be verified. Provider SPF, DKIM, and DMARC results MUST be recorded as available and individual failures MUST NOT by themselves cause rejection.
- **FR-008**: Enforce collection read access for collection mail. For new pages, attribute creation to the sender if they can create there, otherwise use the enabling manager as the creation actor. If that manager can no longer create there, hold no content change and record a failure. The page and activity MUST identify the actual sender for a filing or append, including the “Sent by [sender] via email” page attribution.
- **FR-009**: After a successful filing or append, send confirmation to the matched account email with the page title and link, and for an append include the paragraph immediately preceding the new section if available. Send only while the sender retains read access.
- **FR-010**: While enabled, new comment, reply, and mention notifications MUST carry a verifiable, thread-specific inbound reply address shared among recipients of that thread. Preserve existing mail threading headers. A valid reply MUST obey current thread visibility and commenting rules, remove quoted text and signatures, post as the matched sender, and trigger ordinary thread notifications.
- **FR-011**: Managers and workspace admins MUST be able to see recent collection deliveries for 30 days, including receipt time, sender, subject, reported SPF/DKIM/DMARC results, outcome, and authorized page link where applicable. Show Filed, Added to page, Unknown sender, Address turned off, Dropped, or Failed as applicable. Delete expired log entries without deleting content. Keep the log available to managers after collection address revocation.
- **FR-012**: Support one configured inbound provider per instance, Amazon SES or Mailgun, using an operator-selected domain. Authenticate provider deliveries before acknowledging acceptance. Support inline originals and retrieval from approved storage, including AWS-managed and explicitly trusted self-hosted storage. Only contact trusted provider endpoints for verification and subscription confirmation, and restrict storage credentials to their designated origin. Provide separate setup walkthroughs.
- **FR-013**: Acknowledge accepted deliveries after durable receipt. Deduplicate using Message-ID and the complete normalized destination, and preserve the result across re-delivery and partial failure. Retry transient processing failures up to three times after the initial attempt with increasing delays. Record final failures and drops without notifying unauthorized senders.
- **FR-014**: Cloud availability MUST be controlled by staged rollout, with design partners targeted for January 18, 2027, and general availability targeted for April 6, 2027 in 1.15. Workspace admins MUST have a default-on workspace control where available. Disabling it MUST prevent inbound mutations and suppress inbound reply addresses on new notifications. Self-hosted instances MUST remain off until provider and domain configuration are valid.
- **FR-015**: Record collection address lifecycle actions and attach an email source to ordinary page creation, page update, and comment creation activity. Operators MUST be able to correlate processing logs by provider request and message identifiers and measure receipts, filings, drops, median processing time, and leading drop reasons by provider.
- **FR-016**: This release MUST support creating pages, appending sections, and adding comment replies through email. Outbound page composition, mailing-list archiving, editing or deleting existing content by email, per-collection templates, and MCP tools are out of scope.

### Key Entities *(include if feature involves data)*

- **Collection email address** — Workspace, collection, current or revoked address, enabling manager, and most recent receipt.
- **Inbound delivery** — Provider and message identity, destination, sender, subject, reported mail checks, processing state and reason, attribution, and resulting page or reply.
- **Email-sourced page content** — Created page or appended section, sender attribution, eligible attachments and images, and associated original message.
- **Thread reply address** — Verifiable routing address bound to an existing comment thread.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 25% of active cloud workspaces have a live collection address within 60 days of general availability.
- **SC-002**: Median time from provider receipt to published page is under 30 seconds for accepted new-page deliveries.
- **SC-003**: At least 15% of comment replies in workspaces with comment notifications enabled originate from email within 90 days of general availability.
- **SC-004**: Fewer than 1% of unique deliveries to valid enabled addresses end in Failed over the first 60 days of general availability. Permission and policy drops are tracked separately.
- **SC-005**: An operator with provider and domain prerequisites can complete the documented setup and send a successful test message in under 10 minutes for either provider, excluding external domain propagation.
- **SC-006**: In acceptance testing, each of the four primary PRD flows can be completed on the first attempt using the supplied address or notification and an eligible account. Capture and reply require only the sender's mail client.

## Assumptions

- A successful reply reopens a resolved thread. Retain “Re:” and “Fwd:” in titles. Send mandatory filing and append confirmations for this release. Defer per-collection templates and mailing-list archiving beyond 1.15, with no release commitment.
- G3 takes precedence over conflicting details in the PRD. A cross-collection append requires read access to both collections and to the destination page. Files and originals require the same access as the destination. Collection managers without target access can see delivery metadata they received through their own collection address and cannot open the target or its original.
- Forwarding compatibility requires a trustworthy sender identity from the configured provider or trusted relay. A From match and a valid provider notification alone are insufficient. Provider diagnostics can still report failed checks on permitted forwarded mail.
- Operators explicitly designate trusted provider, storage, and internal image origins. This preserves supported regional and private deployments while binding each outbound operation and any credentials to the authorized destinations.
- Page dates use the provider receipt time in the workspace time zone or UTC when unset. Use stable provider delivery identity when Message-ID is absent, and reject messages with neither stable identifier. The address owner fallback requires a currently authorized owner. Managers can regenerate the address to restore fallback filing under a current manager.
- Use the workspace's existing upload limits, page and thread permission rules, and notification behavior. Rollout dates are PRD targets. Appends and the delivery log are targeted for February 12, 2027, and feature freeze for March 12, 2027.
