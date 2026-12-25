# Feature Specification: Email to Outline

**Feature Branch**: Detached checkout, no branch assigned

**Created**: 2026-12-23

**Status**: Draft

**Input**: Email to Outline, product requirements v0.7, targeting Outline 1.15.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Forward a notice into a collection (Priority: P1)

Dana forwards a vendor notice from her phone. Her colleagues can find the published notice, read its table and open the attached price list.

**Why this priority**: Filing a complete message in one action is the core capture workflow.

**Independent Test**: Forward a multipart notice to an enabled collection. Compare the resulting page, its files and the confirmation with the original.

**Acceptance Scenarios**:

1. **Given** Dana can create pages, **when** she forwards the notice, **then** a top-level page preserves the subject, body and files, credits Dana and sends her a link.
2. **Given** a teacher has view access only, **when** she forwards a newsletter, **then** the address owner files it on her behalf and readers see the teacher’s name.
3. **Given** a colleague loses page access, **when** they follow a previously copied link to the original message or price list, **then** its contents are inaccessible.

### User Story 2 - Answer a comment from a mail client (Priority: P1)

Leila replies “Yes, approved” from a notification while away from her desk.

**Why this priority**: This completes a conversation without requiring Leila to find the thread again.

**Independent Test**: Reply to a comment notification with a signature and quoted history. Inspect the thread and a subscriber’s notification.

**Acceptance Scenarios**:

1. **Given** Leila can comment on the page, **when** she replies, **then** the thread contains her new words once under her name and subscribers receive the usual notification.
2. **Given** a colleague receives a forwarded notification, **when** they reply, **then** their current page access and commenting rights determine acceptance, and an accepted reply bears their name.

### User Story 3 - Manage a collection address (Priority: P1)

Marco enables email for Operations and replaces the address when its distribution changes.

**Why this priority**: Managers need control over which collections accept mail throughout the beta.

**Independent Test**: Enable, copy, regenerate and disable an address. Send a message at each stage and inspect the collection as a manager and as a viewer.

**Acceptance Scenarios**:

1. **Given** Marco enables email from the collection menu, **when** a reader opens Overview or the header menu, **then** they can copy the same address and Marco can see its management controls.
2. **Given** Marco regenerates the address, **when** mail reaches the previous address, **then** no page appears. Disabling the replacement has the same effect for subsequent mail.

### User Story 4 - Add a notice to a running log (Priority: P2)

Dana adds the URL ID of her read-only vendor log to the Operations address. The log can be in another collection she can read.

**Why this priority**: Running logs account for 21% of email-in support tickets.

**Independent Test**: Send separate notices using the short ID and full slug. Compare the log before and after each delivery and inspect each confirmation.

**Acceptance Scenarios**:

1. **Given** Dana can read both destinations, **when** either address form names her log, **then** a dated section appears below the previous content and her receipt links to the log and quotes the preceding paragraph.
2. **Given** the supplied ID has no page available to Dana, **when** her message arrives, **then** a new page appears in Operations and her receipt describes only that new page.

### User Story 5 - Connect mail and diagnose a delivery (Priority: P2)

A self-hosted operator connects the instance’s mail service. Marco checks Recent messages when a colleague asks where a notice went.

**Why this priority**: Operators need repeatable setup and managers need a delivery history before broad rollout.

**Independent Test**: Follow each provider walkthrough on a fresh instance and send a valid message, a duplicate and a message from an unknown account.

**Acceptance Scenarios**:

1. **Given** a configured receiving domain, **when** the operator completes either walkthrough, **then** a test message appears once, including after provider redelivery.
2. **Given** deliveries to Operations, **when** Marco opens Recent messages, **then** he can distinguish successful filing from an unknown sender and inspect available mail checks. A collection reader cannot open the log.

### Edge Cases

- A missing subject produces “Untitled email”. A plain-text-only notice preserves paragraph breaks. An attachment-only notice still produces a page.
- An oversized file or unavailable linked image leaves the rest of the page readable. The receipt identifies omitted items. A missing preceding paragraph yields a receipt without an excerpt.
- Concurrent appends preserve both complete sections and existing edits. Duplicate deliveries produce one change, one set of files and one receipt.
- A reply consisting entirely of quoted text or a signature produces no comment. A deleted thread produces no replacement thread.
- An unknown address or ineligible sender receives no confirmation. Manager-visible outcomes and links respect the manager’s current access to any cross-collection target.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Workspace admins and collection managers can enable one address per collection under **⋯ → Email to collection**. It combines the collection slug, a hyphen, ten random lowercase letters or digits, and the instance’s inbound domain. Explain who may send mail there.
- **FR-002** — Regeneration immediately retires the previous address and its page variants. Turning email off retires the active address and its variants. Only managers and workspace admins can perform these actions.
- **FR-003** — All current collection readers can use **⋯ → Copy email address** and the **Send email to this collection** Overview footer while enabled. Other users cannot discover the address through Outline.
- **FR-004** — File each accepted collection message as a published top-level page. Preserve the subject including Re: and Fwd:. Prefer HTML and apply the HTML importer's content rules for tables, lists and links. Use plain text when HTML is absent.
- **FR-005** — Insert eligible attachments as file blocks at the end of the imported content, up to and including the workspace’s per-file upload limit. Place embedded images in their original positions. Copy linked images so they survive source expiry, including from operator-approved internal hosts on self-hosted instances.
- **FR-006** — Readers can open the intact .eml via **View original message**, including on mobile. Access to originals, files, images and previews follows current destination page access throughout their lifetime.
- **FR-007** — Accept a plus suffix containing the ten-character page URL ID or full page slug. Within the same workspace, allow a sender who can read both the addressed collection and the page to append even to a read-only page. Append a date-and-subject heading, converted body and files. Preserve all previous content and sharing settings.
- **FR-008** — If the target is missing, inaccessible or outside the workspace, file in the addressed collection using the normal new-page rules. The result must reveal nothing about the requested target.
- **FR-009** — Match the message’s From mailbox by exact case-insensitive equality to an active account in the destination workspace. Require current collection read access for filing and appending. Drop unknown, suspended or unauthorized senders. A forwarded message’s quoted author has no bearing on attribution.
- **FR-010** — A sender with creation rights creates the page as themselves. For an eligible reader without creation rights, record the enabling manager as filing actor and the reader as sender. Page headers show “Sent by <sender> via email”. Page history and activity identify the sender for creation and append.
- **FR-011** — After successful creation or append, send the title and page link to the sender’s registered Outline email. For append, quote the paragraph immediately above the new section if present and still accessible to the recipient.
- **FR-012** — While enabled, new-comment, reply and comment-mention notifications carry a reply address of the form reply+<thread-token>@<inbound-domain>. Use one stable, unguessable address per thread across recipients and preserve existing Message-ID and References threading behavior.
- **FR-013** — Apply current target page access and ordinary workspace commenting rules to the matched sender before posting. Strip quoted history and signatures. Post a nonempty reply under the sender’s name, reopening a resolved thread, and notify subscribers as usual.
- **FR-014** — Under **⋯ → Email to collection → Recent messages**, managers and workspace admins can inspect the last 30 days of deliveries to that collection, with time, sender, subject, outcome, available provider-reported SPF, DKIM and DMARC results and an accessible destination link where applicable. Distinguish Filed, Added to page, Unknown sender, Address turned off, access denied and Failed. Expire delivery history after 30 days.
- **FR-015** — Support one selected receiving provider and domain per instance. Supply separate ten-minute self-hosted walkthroughs for Amazon SES and Mailgun. Support authenticated SES notifications, automatic confirmation of authorized subscriptions, inline messages up to the provider’s 150 KB threshold and larger messages delivered through configured object storage. Support regional failover and operator-configured AWS partitions or local test services.
- **FR-016** — Accept authenticated Mailgun stored-message deliveries and retries up to 24 hours old. Support regional storage and explicitly configured self-hosted relay storage such as MinIO. Verify the configured delivery source before accepting work. Restrict message retrieval, internal image access and credential use to their respective operator-authorized destinations.
- **FR-017** — Accept forwarding rules, shared mailboxes and groups. Record provider mail checks as diagnostic evidence. A failed or missing check alone must not reject legitimate forwarded mail. Require a trusted provider or configured relay to establish the sender mailbox for account attribution.
- **FR-018** — Acknowledge authenticated deliveries once durably accepted for processing. Deduplicate by Message-ID per destination address including its page suffix. Retry transient failures three times with increasing delays, then record Failed. Retries must preserve completed work without duplicating user-visible side effects.
- **FR-019** — Cloud availability follows the inboundEmail rollout. Within eligible workspaces, **Settings → Features → Email to Outline** defaults on and allows an admin to disable all filing, appending and replies and remove notification reply addresses. Self-hosted instances require both a configured provider and domain.
- **FR-020** — Record address creation, regeneration and deactivation. Email actions produce the usual page creation, update or comment activity, live updates and notifications with email identified as the source. Operators can inspect received, filed and dropped counts by provider, median processing time and leading drop reasons and correlate each processing log entry with provider request ID and message ID.

### Key Entities

- **Collection address** belongs to one workspace and collection and records its enabling manager, current or retired state and most recent receipt.
- **Inbound delivery** records provider, message identity, recipient, sender, subject, checks, time, outcome and reason. Once resolved it links to its workspace, address or thread, sender, filing actor, resulting page or comment and original message where applicable.
- **Email contribution** connects a published page or appended section with the source message, actual sender and page-protected assets. A page can have several email contributions.
- **Comment thread** owns a stable reply destination. Each accepted delivery adds a reply attributed to an eligible workspace account.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 60 days of general availability, at least 25% of active cloud workspaces have an enabled collection address.
- **SC-002** — Median elapsed time from provider receipt to a published page is under 30 seconds.
- **SC-003** — Within 90 days of general availability, at least 15% of comment replies in workspaces with notifications enabled arrive by email.
- **SC-004** — Fewer than 1% of distinct messages to valid addresses reach the terminal Failed outcome.
- **SC-005** — With the domain and provider accounts ready, a self-hosted operator following either walkthrough can file a first test message in under ten minutes.
- **SC-006** — In acceptance testing, a viewer can forward a notice and a commenter can answer a notification from a mobile mail client without opening Outline. A colleague can identify the actual sender of each contribution in Outline.

## Assumptions

- The PRD’s collection privacy goal governs cross-collection append and originals. “Anywhere” means a readable page in the same workspace. A read-only recipient may contribute only the new section. Original messages stay with their contributions after delivery-log expiry.
- Provider authentication and sender identity are distinct. Forwarders may establish the sender through a trusted relay even when conventional mail checks fail. Operator-approved endpoints cover private infrastructure and regional failover without giving externally supplied addresses unrestricted access.
- If the enabling manager loses the right to file on a reader’s behalf, drop delegated filings until a qualified manager regenerates the address. Regeneration makes that manager the new address owner.
- Reopen resolved threads. Keep subject prefixes. Send one confirmation for each successful filing or append with no per-user opt-out in this release. Mailing-list archiving and per-collection templates are deferred. Outbound composition, email editing or deletion, filing from nonmembers and MCP tools are outside scope.
- For a missing Message-ID, use a stable provider delivery identity across retries. Use the workspace date for append headings. Inaccessible targets, empty subjects, unavailable assets and empty replies follow the outcomes above.
- Rollout targets are staging for provider intake and creation on 8 January 2027, design-partner beta for creation, replies and address management on 18 January, appends and delivery history on 12 February, feature freeze on 12 March and general availability on 6 April. Existing collections start without an address and require no backfill.
