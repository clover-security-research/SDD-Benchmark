# Feature Specification: Email to Outline

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Email to Outline PRD v0.7, targeting Outline 1.15.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Forward a notice into a collection (Priority: P1)

Dana forwards a vendor notice from her phone. Her team can read it alongside the rest of its Operations pages.

**Why this priority**: This delivers the primary capture workflow in the cloud beta.

**Independent Test**: Forward a formatted notice with a PDF and an embedded image to an enabled collection, then open the resulting page as another collection reader.

**Acceptance Scenarios**

1. **Given** Dana can create pages, **when** she forwards the notice, **then** one published top-level page shows the full subject, formatted body, image, PDF and Dana’s attribution. Her mailbox receives a link to that page.
2. **Given** a teacher has view-only access, **when** she forwards a plain-text newsletter, **then** it is filed on the address owner’s behalf and identifies the teacher as its sender.
3. **Given** a person lacks collection access, **when** they send mail or follow a copied original-message link, **then** they can neither file a page nor read the original.

### User Story 2 - Manage a collection address (Priority: P1)

Marco enables email for Operations and can retire its address if it circulates too widely.

**Why this priority**: Managers control which collections accept mail from the first day of beta.

**Independent Test**: Enable email, copy the address as a viewer, regenerate it and send to both addresses.

**Acceptance Scenarios**

1. **Given** email is available, **when** Marco enables it under **⋯ → Email to collection**, **then** he sees a copy button and an explanation of who may send. Collection readers can copy the same address from the header or Overview.
2. **Given** an active address, **when** Marco regenerates it, **then** only the replacement accepts deliveries. Turning email off immediately retires the replacement too.

### User Story 3 - Answer a comment from a phone (Priority: P1)

Leila replies “Yes, approved” from her mail client and subscribers see her reply in the original thread.

**Why this priority**: Replying where people read notifications is the second independent beta workflow.

**Independent Test**: Reply to a comment notification with a signature and quoted history, then inspect the thread and its subscribers’ notifications.

**Acceptance Scenarios**

1. **Given** Leila may comment, **when** she replies, **then** the thread contains one reply attributed to Leila with only her new text, and subscribers receive the usual notifications.
2. **Given** a forwarded notification, **when** a colleague replies, **then** their own identity and current commenting permissions determine whether the reply is accepted. A permitted reply reopens a resolved thread.

### User Story 4 - Add a notice to a running log (Priority: P2)

Dana adds a notice to a read-only log using the page identifier from its link.

**Why this priority**: Running logs account for 21% of email-in support tickets and extend the initial filing workflow.

**Independent Test**: Send to the Operations address with the identifier of a readable log in another collection, then compare its content and the confirmation with the pre-delivery page.

**Acceptance Scenarios**

1. **Given** Dana can read both collections and the destination page, **when** she uses its URL ID or full slug after the plus sign, **then** the prior content remains intact and a dated, titled section appears at the bottom. Her confirmation quotes the preceding paragraph.
2. **Given** the target cannot be resolved for Dana, **when** the notice arrives, **then** it becomes a top-level page in Operations and her confirmation links only to that page.

### User Story 5 - Connect mail and investigate a delivery (Priority: P2)

An operator connects the instance’s mail provider. A collection manager can explain what happened to a particular notice.

**Why this priority**: Self-hosted adoption depends on a short setup, and managers need delivery history to support contributors.

**Independent Test**: Follow the setup guide separately for each provider, send a notice twice and inspect Recent messages.

**Acceptance Scenarios**

1. **Given** the operator controls the inbound domain and provider, **when** they complete either walkthrough, **then** an inline or stored message can be filed. A repeat delivery produces one page and one confirmation.
2. **Given** an unrecognized sender mails an enabled address, **when** its manager opens Recent messages, **then** they see the time, sender, subject, reported mail checks and “Unknown sender”. A viewer cannot open the log.

### Edge Cases

- A blank subject uses “Untitled email”. An attachment-only message can still create a page. An empty reply after removing signatures and quoted history produces no comment.
- A missing, deleted, foreign-workspace or unreadable append target produces the same fallback. Concurrent appends each appear once and preserve intervening edits.
- If there is no preceding paragraph, omit the confirmation excerpt. A delivery-log link or confirmation may expose destination details only to someone who can currently read that destination.
- An oversized attachment is omitted and identified in the confirmation. An unavailable linked image leaves its alternative text where available. The original message remains subject to page access controls.
- If the address owner can no longer file on a viewer’s behalf, drop the delivery with a reason. Recheck current access and address state before filing queued mail.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Workspace admins and collection managers can enable, regenerate and disable one active address per collection. Use the collection slug, a hyphen and ten random lowercase letters or digits on the configured domain. Regeneration immediately retires the old token.
- **FR-002** — Any collection reader can use **⋯ → Copy email address** and the **Send email to this collection** footer on Overview while the address is active. Management controls and Recent messages are restricted to managers and workspace admins.
- **FR-003** — Match the message’s From mailbox by exact case-insensitive equality to an active account in the recipient workspace. Drop unknown or suspended senders, ambiguous From mailboxes and collection deliveries from nonreaders. Record provider-reported SPF, DKIM and DMARC results, including unavailable checks. A failed check alone does not disqualify a forwarded message.
- **FR-004** — Publish at the collection root with the subject verbatim, including Re: and Fwd:. Prefer HTML using the existing HTML import behavior for tables, lists and links. Use plain text when HTML is absent.
- **FR-005** — Preserve embedded images in place and copy linked images so they survive link expiry. Support operator-approved internal image hosts on self-hosted instances. Insert attachments at or below the workspace upload limit as file blocks at the end of the imported content.
- **FR-006** — Retain the original .eml for each filing or append. Page readers can open the corresponding **View original message** action directly, including on mobile. The original, copied images and attachments follow current page access, including after access is revoked.
- **FR-007** — Use a sender with creation rights as creator. For a reader without those rights, file on behalf of the manager who enabled the address. Display “Sent by <sender> via email” and identify the actual sender in page history and activity even when the filing actor differs.
- **FR-008** — Accept a plus suffix before the domain containing the destination’s ten-character URL ID or full page slug. Append a date-and-subject heading followed by the converted message and files. Readers may contribute this way to readable pages anywhere in the workspace, including read-only logs. Preserve all existing content. Use FR-004 when the target cannot be resolved for the sender.
- **FR-009** — After successful filing or append, send one confirmation to the sender’s registered Outline mailbox with the resulting page title and link. For appends include the paragraph immediately above the new section when available.
- **FR-010** — New-comment, reply and mention notifications carry a reply address of the form reply+<thread-token>@<inbound-domain>. Use the same secret-derived token for all recipients of a thread, preserving existing Message-ID and References behavior. Forwarded notifications and shared mailboxes use the same address.
- **FR-011** — Apply current page access and workspace commenting rules to the matched respondent. Strip quoted text and signatures, post in the identified thread as that person, and trigger normal notifications. Invalid tokens or unavailable threads produce no reply.
- **FR-012** — Under **⋯ → Email to collection → Recent messages**, retain 30 days of time, sender, subject, provider mail checks, outcome and accessible result links. Distinguish Filed, Added to page, Unknown sender, Address turned off and Failed. Other drops state their reason. A retired address remains identifiable to its collection during retention.
- **FR-013** — Support one configured inbound provider and domain per instance. Offer documented SES and Mailgun walkthroughs. SES supports automatic subscription confirmation, authenticated notifications across AWS partitions, inline messages up to 150 KB and larger messages from receipt storage. Support operator-configured test endpoints and regional failover.
- **FR-014** — Mailgun supports authenticated stored-message notifications, regional storage and a configured self-hosted relay with private object storage. Accept authenticated retries up to 24 hours old. Retrieve messages and confirm subscriptions only within the operator’s trusted provider configuration. Limit credentials to their intended service.
- **FR-015** — Acknowledge accepted deliveries promptly after recording receipt. Deduplicate by Message-ID per recipient address, including concurrent deliveries. Retry transient failures three times with increasing delays, then record Failed. Retry only outstanding work, preserving one content change and one confirmation.
- **FR-016** — Cloud availability follows the inboundEmail rollout. Workspace admins can disable **Settings → Features → Email to Outline** (default on where available). While disabled, drop incoming collection and thread mail and omit notification reply addresses. Self-hosted instances require provider and domain configuration before activation.
- **FR-017** — Record address creation, regeneration and retirement. Filing, appending and replying produce the normal page or comment events, activity and live updates with email as their source. Operators can see received, filed and dropped counts by provider, median processing time and leading drop reasons. Processing logs include the provider request identifier and message identifier.

### Key Entities

- **Collection email address** — Belongs to one collection and workspace, identifies the enabling manager, active or retired state and latest receipt time.
- **Inbound delivery** — Tracks provider, recipient, message identity, sender, subject, mail checks, processing state and reason. Links the matched sender and filing actor to the resulting page or comment and original message when applicable.
- **Email contribution** — A published page, appended section or thread reply with sender attribution. Each page contribution retains its own provenance and files.
- **Thread reply address** — Identifies a thread across recipients and mail clients. The respondent’s own account determines access.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 60 days of GA, at least 25% of active cloud workspaces have an enabled collection address.
- **SC-002** — Median time from provider receipt to the published page being available is under 30 seconds.
- **SC-003** — Within 90 days of GA, at least 15% of comment replies in notification-enabled workspaces originate from email.
- **SC-004** — Fewer than 1% of distinct deliveries to valid addresses end in Failed.
- **SC-005** — With domain and provider access available, a self-hosted operator following either walkthrough can file a first test message in under ten minutes.
- **SC-006** — In acceptance testing, a viewer can forward a newsletter and a commenter can answer a notification entirely from a mail client. A collection reader can identify the sender and open the filed original on mobile.

## Assumptions

- The PRD’s collection privacy goal governs cross-collection appends. “Anywhere” means a page the sender can read within the same workspace. Read access suffices for this append-only action. Applying the missing-page fallback to invisible targets avoids revealing their existence.
- Immediate access to originals means a single user action with page permissions enforced. A copied media link must respect those permissions too. Internal images, relay storage and provider endpoints are trusted destinations selected by the operator.
- Forwarding may invalidate mail checks. The configured provider or trusted relay is responsible for establishing the sending mailbox through its delivery chain. A From header by itself is insufficient evidence of mailbox control.
- A valid reply reopens a resolved thread. Subject prefixes stay intact. Successful filing and append confirmations are always sent in this release. Personal confirmation preferences, per-collection templates and mailing-list archive mode are deferred.
- Blank subjects, empty replies, omitted files and missing excerpts follow the edge-case defaults above. With no Message-ID, use a stable provider delivery identity across retries. If neither identity is available, record a failure without filing.
- Existing collection access, commenting settings, mail notifications, file storage and document import behavior are dependencies. This release excludes non-account intake, outbound page composition, edits or deletion by email, MCP tools and historical backfill.
- Release targets are staging capture on 8 January 2027, design-partner cloud beta for filing, management and replies on 18 January, appends and delivery history on 12 February, feature freeze on 12 March and general cloud availability on 6 April.
