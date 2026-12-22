# Feature Specification: Email to Outline

**Feature Branch**: Detached checkout  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Email to Outline PRD, draft v0.7

## User Scenarios & Testing *(mandatory)*

### User Story 1 - File an email in a collection (Priority: P1)

A collection reader forwards an email from their usual mail client and receives a link to the resulting page. This removes the manual work of copying notices and attachments into Outline.

**Independent Test**: Forward a formatted email with a PDF to an enabled collection and open the resulting page from the confirmation.

**Acceptance Scenarios**

1. **Given** a contributor with create permission, **when** they forward a message with a formatted body, images and a PDF within the upload limit, **then** a published top-level page appears under their name with the full subject, converted body, copied images and a file block for the PDF.
2. **Given** a viewer or guest with collection read access, **when** they send plain-text mail, **then** a page is created through the eligible address owner, the viewer or guest is credited as the sender, and their account mailbox receives the link.
3. **Given** an imported page with an original message, **when** a reader opens **View original message**, **then** they can retrieve the original. A signed-out visitor or account without page access cannot retrieve it, any attachments or copied images through a forwarded link.

### User Story 2 - Reply to a comment notification (Priority: P1)

A commenter can respond from their inbox and continue the conversation in Outline.

**Independent Test**: Reply to a comment notification with a short answer above quoted text and a signature.

**Acceptance Scenarios**

1. **Given** a forwarded notification and an active workspace account with access and permission to comment, **when** that person replies from their account mailbox, **then** the thread shows their reply without quoted history or signature and subscribers are notified as usual.
2. **Given** a resolved thread, **when** an authorized, nonempty reply arrives, **then** the thread reopens with the reply. If commenting permission has been revoked, the thread stays resolved and no reply appears.

### User Story 3 - Manage an address and review delivery (Priority: P1)

A manager can enable collection email, share the address, replace it and diagnose delivery issues.

**Independent Test**: Enable email as a manager, copy the address as a reader, send a message and review its outcome as a manager.

**Acceptance Scenarios**

1. **Given** an enabled workspace, **when** a manager enables a collection address, **then** collection readers can copy it from the collection menu and see it on Overview. Only managers and workspace admins can manage the address or read the delivery log.
2. **Given** a copied address, **when** a manager regenerates or disables it, **then** subsequent delivery to that address creates no content. A regenerated address receives new mail.
3. **Given** a forwarded message with failed mail checks from an independently verified, eligible sender, **when** it is processed, **then** it is filed and the reported checks remain visible in Recent messages. An unmatched sender appears as **Unknown sender**.

### User Story 4 - Append an email to a running log (Priority: P2)

A reader contributes to a running log by adding the page identifier to a familiar collection address.

**Independent Test**: Send to an enabled collection address with the URL identifier of a readable page in another collection in the same workspace.

**Acceptance Scenarios**

1. **Given** read access to the addressed collection and the destination page, **when** the sender supplies the page URL identifier or full slug, **then** the page gains one section at the bottom with a date, subject and converted content. Existing content is preserved and the confirmation links to the page.
2. **Given** read access to the addressed collection, **when** the page suffix resolves to no readable page in that workspace, **then** the message follows normal new-page filing and the confirmation reveals only the new page.
3. **Given** a readable destination and no access to the addressed collection, **when** a message arrives for the destination, **then** no page is created or changed and no confirmation is sent.

### User Story 5 - Connect an inbound mail provider (Priority: P2)

A self-hosted operator can connect Amazon SES or Mailgun to an existing installation using a documented setup.

**Independent Test**: Follow the setup walkthrough for each provider and deliver a test message with an attachment.

**Acceptance Scenarios**

1. **Given** a configured provider and domain, **when** the provider delivers either an inline or stored message through its supported delivery flow, **then** an eligible message reaches the intended page or thread once.
2. **Given** an authenticated provider event that references an unapproved source, **when** Outline processes it, **then** it neither retrieves data from that source nor forwards provider credentials to it.

### Edge Cases

- After regeneration, queued deliveries to the old address are dropped if the address change takes effect before their content write. Disabling workspace email similarly stops queued writes and removes reply addresses from future notifications.
- Redelivery, concurrent attempts and retries after partial failure result in at most one page, section or comment and at most one confirmation. A confirmation failure does not cause the content to be written again.
- A blank subject becomes “Untitled email.” Oversized files are omitted and the confirmation identifies the omissions. Unavailable or unapproved linked images are represented by their alternate text or an image-unavailable indication.
- An empty reply after cleanup, a deleted thread or a sender who loses access produces no comment or notification. If the address owner is no longer eligible to create the page, filing that depends on the owner fails until a manager re-enables the address under an eligible owner.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Collection managers and workspace admins MUST be able to enable, regenerate and disable collection email, with one active address per collection. The address MUST use the collection slug and a randomly generated 10-character lowercase alphanumeric token at the configured domain. Regeneration MUST immediately invalidate the preceding address.
- **FR-002** — Collection readers MUST be able to copy the enabled address from the collection header menu and see the address and sending instructions in the Overview footer. Address management and Recent messages MUST be restricted to managers and workspace admins.
- **FR-003** — Outline MUST authenticate delivery as originating from an authorized provider integration before accepting it, and establish that the sender is authorized to use the message’s From mailbox before attributing any write. It MUST match that mailbox by exact case-insensitive equality to an active account in the destination workspace. Supported forwarding and relay configurations MUST offer a trusted way to establish mailbox identity even when SPF, DKIM or DMARC fails. Reported mail checks MUST be recorded independently of the mailbox verification decision.
- **FR-004** — Collection mail MUST require current read access to the addressed collection. An eligible message to a bare collection address MUST create a published top-level page whose title retains the full subject, including Re: and Fwd:. It MUST use the same HTML conversion behavior as HTML import, preserving supported tables, lists and links, and use the plain-text body when HTML is absent.
- **FR-005** — Messages from contributors who can create pages MUST be filed with the sender as creator. For eligible viewers and guests who cannot create pages, Outline MUST use the eligible manager who enabled the address as the filing actor. The page header and activity MUST distinguish the actual sender from the filing actor.
- **FR-006** — Outline MUST add attachments within the workspace upload limit as file blocks after the imported content, preserve embedded images and copy linked images from approved sources so their display survives expiration of the source link. Self-hosted operators MUST be able to authorize specific internal image sources. Page-derived requests MUST remain within the approved source boundary, including after redirects.
- **FR-007** — Outline MUST retain each original message associated with a filed page or appended section and make it available from that page to current readers. The original, copied images and attachments MUST inherit current page access, including through mobile or preview surfaces and direct download links.
- **FR-008** — A plus suffix MUST accept a ten-character page URL identifier or full page slug. An append MUST require current read access to the addressed collection and destination page in the same workspace. It MUST work for read-only destinations and across collections, append the date and subject heading plus converted content and files, preserve existing content, and keep simultaneous contributions intact. If no readable target resolves, normal new-page filing rules MUST apply.
- **FR-009** — A successful file or append MUST send one confirmation to the sender’s account mailbox with the page title and link. For an append, it MUST include the preceding paragraph when one exists and the sender can still read the page at send time. If access has been revoked before confirmation, Outline MUST suppress the email.
- **FR-010** — With the feature enabled, all new-comment, reply and mention notifications MUST offer a stable thread reply address shared by recipients, while preserving mail conversation threading. The address MUST identify the thread without granting access.
- **FR-011** — An eligible reply MUST be posted as the verified sender under current page access and workspace commenting rules, with signatures and quoted history stripped. A successful reply to a resolved thread MUST reopen it and trigger normal thread notifications.
- **FR-012** — Recent messages MUST show time, sender, subject, outcome, reported mail checks and an authorized page link when available, for 30 days. Outcomes MUST distinguish **Filed**, **Added to page**, **Unknown sender**, **Address turned off**, **Dropped** and **Failed**. For a cross-collection append, managers lacking destination read access MUST see the outcome without destination details or a page link.
- **FR-013** — Operators MUST be able to choose SES or Mailgun and configure the inbound domain. SES setup MUST support authorized subscriptions and inline or object-stored mail. Mailgun setup MUST support authorized, signed deliveries and stored messages, including explicitly approved compatible relay storage. Only approved provider and storage sources may be contacted or receive credentials, and access MUST remain scoped to configured integrations. The self-hosted guide MUST cover both providers.
- **FR-014** — Outline MUST acknowledge valid deliveries after recording them for background processing. It MUST deduplicate provider redelivery and task retries by Message-ID per recipient address and retry transient failures up to three times after the initial attempt with increasing delays. Terminal failures MUST appear in delivery reporting.
- **FR-015** — Workspace administrators MUST be able to disable the feature under **Settings → Features → Email to Outline**. Cloud workspaces MUST default to on when included in the rollout. Self-hosted instances MUST default to off until the provider and domain are configured. Disabling inbound email MUST stop writes to workspace addresses and remove reply addresses from new notifications.
- **FR-016** — Successful page creates, appends and comment replies MUST appear through ordinary activity, notifications and live updates with the email source identified. Address lifecycle actions MUST be auditable. Operators MUST be able to see counts of received, filed and dropped messages by provider, median processing time and leading drop reasons, and correlate diagnostics by provider request identifier and Message-ID.

**Release scope** — Cloud design-partner beta on 18 January 2027 covers filing, replying and address setup. Append and delivery history are targeted for 12 February, feature freeze for 12 March and general availability in 1.15 for 6 April 2027. Scope is limited to creating pages, appending sections and adding comment replies. Outbound composition, editing or deleting by email, mailing-list archives, per-collection templates and MCP tools are out of scope.

### Key Entities *(include if feature involves data)*

- **Collection email address** — A workspace and collection’s delivery address, with enabling manager, lifecycle and last receipt time.
- **Inbound delivery** — A provider delivery with message and recipient identifiers, sender, subject, mail checks, outcome, reason, attribution and any resulting page, comment or original message.
- **Email contribution** — A created page, appended section or comment reply with sender attribution. Page contributions link to their source message and files.
- **Comment reply address** — A stable routing address associated with a comment thread and shared by notification recipients.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 25% of active cloud workspaces have an enabled collection address within 60 days of general availability.
- **SC-002** — Median elapsed time between provider receipt and visibility of an email-created page is under 30 seconds.
- **SC-003** — At least 15% of comment replies in workspaces with comment notifications enabled arrive by email within 90 days of general availability.
- **SC-004** — Fewer than 1% of distinct messages sent to valid, enabled addresses reach a terminal Failed outcome.
- **SC-005** — A self-hosted operator with provider and domain prerequisites in place can follow either walkthrough and successfully file a test message in under ten minutes.
- **SC-006** — At least 90% of representative contributors in beta usability testing can forward a message and find the filed page using the confirmation on their first attempt without assistance.

## Assumptions

- A successful reply reopens a resolved thread. Titles retain Re: and Fwd: prefixes. Confirmations are on for all eligible successful page deliveries without a per-user setting in this release. Mailing-list archives and collection templates are deferred without a follow-up commitment.
- The PRD’s collection privacy goal governs cross-collection appends and originals. Page reads are required for appending, including for viewers, and missing, inaccessible and out-of-workspace targets all take the same fallback path. Originals remain private even after the 30-day delivery history expires, subject to the associated page’s retention and deletion lifecycle.
- The PRD’s forwarding goal depends on trusted provider or relay evidence of mailbox identity. A From match and a valid provider notification alone cannot establish that identity. Provider delivery, stored message retrieval and internal image access use operator-approved trust boundaries. Private source access is scoped to explicitly approved sources.
- Blank subjects and partial attachment or image import use the outcomes in Edge Cases. Dates use the workspace time zone, with UTC as the fallback. Missing Message-IDs use a stable provider delivery identity when available, with stable message-based deduplication otherwise.
- Access is rechecked when writing content and before sending a page confirmation. Re-enabling collection email issues a fresh address. A permanently failed confirmation is recorded for diagnosis while the successful filing outcome is retained.
- Existing collection and page permissions, commenting settings, upload limits, mail delivery and content conversion are dependencies. The first rollout begins with zero configured collection addresses. The first-attempt usability target is a proposed beta measure.
