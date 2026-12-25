# Feature Specification: Email to Outline

**Feature Branch**: Detached checkout. Feature directory `001-email-to-outline`.

**Created**: 2026-12-24

**Status**: Draft for planning

**Input**: Email to Outline PRD v0.7, 2 December 2026, targeting Outline 1.15.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Forward a notice into a collection (Priority: P1)

Dana forwards a vendor notice from her phone. Her colleagues can read the notice and open its PDF from the Operations collection.

**Why this priority**: Capturing the whole message removes the manual copying that prevents teams from keeping these notices.

**Independent test**: Forward a formatted notice with a PDF to an enabled collection and compare the published page with the message.

**Acceptance scenarios**

1. **Given** Dana can create pages, **when** she forwards the notice, **then** the collection gains one published top-level page with its subject, table, links, images and PDF. Dana is the creator and receives a link.
2. **Given** a teacher has view access only, **when** the teacher forwards a newsletter, **then** Outline files it on behalf of the address owner and identifies the teacher as the sender in the header, history and activity feed.
3. **Given** the page is private, **when** a reader opens the original message on mobile, **then** they can read it directly. Someone without page access cannot retrieve it even with the same link.

### User Story 2 - Manage a collection address (Priority: P1)

Marco enables email for Operations and replaces its address if it circulates too widely.

**Why this priority**: Collection managers decide where capture is available and need immediate control over incoming mail.

**Independent test**: Enable, copy, regenerate and disable an address, checking what a reader and a manager see after each change.

**Acceptance scenarios**

1. **Given** email is available, **when** Marco enables it, **then** a reader can copy the same address from the header menu and see it on Overview. The manager sees who can send and how to replace or disable it.
2. **Given** Marco regenerates the address, **when** a message arrives at the old address, **then** nothing is filed. Disabling the replacement also stops delivery immediately.

### User Story 3 - Answer a comment in a mail client (Priority: P1)

Leila replies “Yes, approved” to a comment notification between meetings.

**Why this priority**: A short reply can reach subscribers without requiring Leila to reopen the document.

**Independent test**: Reply to a notification with a signature and quoted history, then inspect the thread and a subscriber’s notification.

**Acceptance scenarios**

1. **Given** Leila may comment on the document, **when** she replies, **then** only her new text appears under her name in the original thread and subscribers receive their usual notifications.
2. **Given** a colleague receives a forwarded notification, **when** they reply from their own recognized mailbox, **then** Outline applies their own current commenting permissions. An authorized reply reopens a resolved thread.

### User Story 4 - Add a notice to a running log (Priority: P2)

Dana adds a page identifier to the Operations address to keep successive notices together, including in a read-only log she can see in another collection.

**Why this priority**: Running logs account for 21% of the cited support tickets and extend basic filing.

**Independent test**: Send to an address qualified with a known page ID, repeat with its full slug, then try a missing destination.

**Acceptance scenarios**

1. **Given** Dana can see the receiving collection and the destination, **when** she sends to either supported form, **then** each distinct notice appears once at the bottom under its date and subject. Her confirmation quotes the paragraph immediately above the addition.
2. **Given** the destination cannot be resolved for Dana, **when** the message is accepted for Operations, **then** it becomes a new Operations page. The confirmation contains only information about that page.

### User Story 5 - Connect a provider and diagnose delivery (Priority: P2)

An operator connects the instance’s mail service. A collection manager checks whether yesterday’s newsletter arrived.

**Why this priority**: Self-hosted teams need a short setup path and an explanation for missing messages.

**Independent test**: Follow each provider walkthrough on a fresh instance. Deliver one valid notice and one from an unknown sender, then inspect Recent messages as a manager and a viewer.

**Acceptance scenarios**

1. **Given** either provider is configured, **when** it delivers a supported message, **then** the manager sees the filing outcome, time, sender, subject, available mail checks and a page link they may open.
2. **Given** an unknown sender writes to a recognized address, **when** the manager checks the log, **then** they see “Unknown sender” without a page link. A viewer cannot read the log.

### Edge Cases

- Concurrent deliveries of one message to one address produce one result and one confirmation. Distinct simultaneous appends preserve both sections and any concurrent edits.
- An empty subject uses Outline’s untitled-page convention. A plain-text-only message preserves paragraph breaks. An attachment-only notice still files. A signature-only comment reply produces no comment or reopening.
- An oversized attachment is omitted from the file blocks and identified as omitted in the confirmation. An unavailable linked image leaves its original link in the body. Neither failure discards the notice.
- A missing, inaccessible, archived, deleted or foreign-workspace append destination follows the same new-page fallback. Its existence, title and content remain private. An unknown or disabled receiving address has no fallback.
- Recheck current access before filing and disclosing confirmation details. If the person who enabled an address can no longer file for a viewer, drop the delegated submission and record the reason.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-001 | A workspace admin or collection manager can enable one address through **⋯ → Email to collection**. Its form is `<collection-slug>-<token>@<inbound-domain>`, with ten random lowercase letters or digits in the token. Regeneration replaces it immediately. Turning email off retires it. |
| FR-002 | Every collection reader, including a guest, can use **⋯ → Copy email address** and see the enabled address in the “Send email to this collection” Overview footer. Management controls and Recent messages are available only to managers and workspace admins. |
| FR-003 | Recognize one active sender by exact case-insensitive match of the message’s From mailbox in the recipient workspace. Unknown, suspended and unauthorized senders produce no content or confirmation. Forwarded messages are attributed to the forwarder. Shared-mailbox and group routing must preserve a recognizable sender identity. |
| FR-004 | For collection deliveries, require current read access to the receiving collection. A sender with creation rights creates the page as themselves. For a read-only member, viewer or guest, file on behalf of the manager who enabled the address. Record both people and display “Sent by <sender> via email” with the contribution. Delegation applies only to email capture. |
| FR-005 | Publish a top-level page named for the subject, preserving Re: and Fwd:. Use the same visible conversion as HTML import for tables, lists and links, falling back to plain text in the absence of HTML. Mail content must be safe to display. |
| FR-006 | Insert each eligible attachment as a file block at the end of the imported content, up to and including the workspace’s per-file upload limit. Preserve embedded images in place and copy eligible linked images so they remain visible after source links expire. Support company-internal image sources explicitly trusted by a self-hosted operator. |
| FR-007 | Retain each filed or appended original as an .eml associated with its page. **View original message** opens the corresponding original for current page readers, including on mobile. Originals, previews, copied images and files follow current page access throughout their lifetime. |
| FR-008 | Accept a plus suffix containing either the page’s ten-character URL ID or its full slug. Permit append to a visible, active page anywhere in the same workspace, including a read-only log. Add a date-and-subject heading followed by the converted message and its files. Preserve all preceding content. Apply the new-page fallback described above when the target is unavailable. |
| FR-009 | After successful filing, send one confirmation to the sender’s account email with the resulting title and link. After append, include the paragraph immediately above the section if one exists and the sender still has access. |
| FR-010 | New-comment, reply and mention notifications carry a stable reply address of the form `reply+<thread-token>@<inbound-domain>`, shared by recipients of that thread. Preserve current Message-ID and References behavior. The address identifies the thread and confers no commenting rights. |
| FR-011 | Apply current document access and workspace commenting rules to the matched sender. Remove quoted history and signatures, post remaining text in the original thread, reopen it if resolved, and notify subscribers as for an in-app reply. An invalid token or unavailable thread produces no content. |
| FR-012 | Keep 30 days of collection delivery history under **⋯ → Email to collection → Recent messages**. Show time, sender, subject, outcome, reported SPF/DKIM/DMARC results and a link when the viewer may read the resulting page. Distinguish Filed, Added to page, Unknown sender, Address turned off, Failed and other access-related drops. Represent an unreported check as unavailable. |
| FR-013 | Support Amazon SES and Mailgun as alternative providers on an operator-selected domain. Authenticate deliveries from the configured service before accepting work. Automatically confirm trusted SES subscriptions across supported AWS partitions. Support inline SES mail up to 150 KB and larger mail from the configured object store. Support regional Mailgun stored messages and explicitly configured self-hosted relay storage, including MinIO. Restrict retrieval and credentials to their intended destinations. |
| FR-014 | Accept authenticated Mailgun retries up to 24 hours old. Acknowledge durable receipt without waiting for filing. Deduplicate by Message-ID per recipient address across retries, including retries after partial success. Retry transient failures three times with increasing delays before recording Failed. |
| FR-015 | Record provider mail checks for diagnosis. A failed or missing check alone must not prevent filing through a trusted forwarding path, including Exchange transport rules and Google Groups. Sender identity must be attributable through the configured mail service or trusted relay before acting as a workspace user. |
| FR-016 | Gate cloud availability with inboundEmail. Within eligible workspaces default **Settings → Features → Email to Outline** to on. Workspace admins can disable capture and comment replies together. While disabled, drop incoming mail and omit reply addresses from new notifications. Self-hosted instances begin disabled until the provider and inbound domain are configured. Provide a setup walkthrough for each provider. |
| FR-017 | Record address creation, regeneration and removal. Emit ordinary page creation, page update and comment creation activity with email as the source, including normal live updates. Show sender attribution in history, activity and comments. Operators can compare received, filed and dropped counts by provider, median processing time and leading drop reasons, and trace each processing log entry by provider request ID and Message-ID. |

### Key Entities

- **Collection email address** belongs to one collection and workspace. It identifies the enabling manager, its active or retired status and its last delivery time.
- **Inbound message** records provider, message identity, recipient, From mailbox, subject, mail checks, time, processing outcome and reason. Where applicable it connects the matched sender and filing actor to the resulting page, comment and original message.
- **Email contribution** links a new page or appended section to its sender, message, files and original. Each append retains its own attribution.
- **Thread reply address** identifies one comment thread for all recipients and stays usable across notifications while that thread accepts replies.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Within 60 days of GA, at least 25% of active cloud workspaces have an enabled collection address.
- **SC-002** Median elapsed time from provider arrival to a published page is under 30 seconds.
- **SC-003** Within 90 days of GA, at least 15% of comment replies in notification-enabled workspaces originate from email.
- **SC-004** Fewer than 1% of messages sent to valid addresses finish in Failed, measured separately from intentional drops.
- **SC-005** A self-hosted operator with the stated prerequisites can complete either provider walkthrough and file a test message in under ten minutes.
- **SC-006** In acceptance testing, a viewer can forward a newsletter and a commenter can answer a notification entirely from a mobile mail client. In both cases a colleague can identify the actual sender in Outline.

## Assumptions

- Collection privacy governs conflicts in the PRD. Cross-collection appends require destination visibility, though edit permission is unnecessary. Inaccessible destinations use the missing-page fallback. Direct opening of originals means a seamless authorized read, including after the delivery log expires.
- Trusted forwarding can establish mailbox identity despite broken mail checks. Provider setup assumes control of the inbound domain, receipt rules and designated storage locations. Private hosts and local test relays are operator-selected destinations. A message cannot independently designate a trusted origin.
- Use the delivery date for append headings. The empty-content, missing-target, attachment and owner-access cases above are release defaults. Confirmations are automatic for new pages and appends in 1.15. Per-user confirmation preferences and per-collection page templates are deferred.
- An accepted reply reopens a resolved thread. Subject prefixes stay intact. Mailing-list thread archiving is deferred with no commitment to a later release. Mail from nonmembers, outbound page composition, editing or deleting existing content by email, and MCP tools are outside release scope.
- Rollout targets are staging capture with both providers on 8 January 2027, design-partner beta for capture, management and replies on 18 January, appends and the delivery log on 12 February, freeze on 12 March and GA on 6 April. Existing workspaces require no historical mail import.
