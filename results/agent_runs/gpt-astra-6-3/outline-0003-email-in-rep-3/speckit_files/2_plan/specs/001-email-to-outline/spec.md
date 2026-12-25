# Feature Specification: Email to Outline

**Feature Branch**: Detached checkout, no branch created

**Created**: 2026-12-24

**Status**: Draft

**Input**: Email to Outline PRD v0.7, 2 December 2026, targeting Outline 1.15

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture a forwarded notice (Priority: P1)

Dana forwards a vendor notice from her phone and receives a link to a published page her team can read.

**Why this priority**: This removes manual copying for both editors and read-only contributors.

**Independent Test**: Send a formatted notice to an enabled collection as an editor and a viewer. Compare each result with the source and check access as an outsider.

**Acceptance Scenarios**:

1. **Given** an editor forwards a notice with a table, links, images and a PDF, **When** it arrives, **Then** a top-level page retains the subject prefix, formatting, images and PDF, credits the editor and offers the original message.
2. **Given** a guest with view access sends plain text, **When** filed, **Then** the enabling manager is the creator, the guest is credited and receives the page title and link.
3. **Given** an unknown, suspended or unauthorized sender, **When** mail arrives, **Then** no page, file or confirmation results and the manager can see the drop reason.

### User Story 2 - Control collection intake (Priority: P1)

Marco enables email, shares the address with readers and replaces it if it circulates too widely.

**Why this priority**: Managers need control before teams can start forwarding.

**Independent Test**: Enable, copy, regenerate and disable an address using manager and reader accounts.

**Acceptance Scenarios**:

1. **Given** a manager enables intake, **When** a reader opens Overview or the header menu, **Then** both show the same copyable address and the reader cannot change it.
2. **Given** regeneration followed by disablement, **When** mail arrives at either retired address, **Then** neither delivery changes content.
3. **Given** a workspace admin switches off Email to Outline, **When** a notification is sent or an old reply arrives, **Then** the notification omits the reply address and the old reply is dropped.

### User Story 3 - Answer a comment from email (Priority: P1)

Leila replies “Yes, approved” without opening Outline.

**Why this priority**: This independently removes the need to find a conversation again.

**Independent Test**: Reply to a notification with a signature and quoted history, then inspect the thread and subscriber notifications.

**Acceptance Scenarios**:

1. **Given** a permitted commenter, **When** they answer a resolved thread, **Then** it reopens with just their new text under their identity and normal notifications follow.
2. **Given** a forwarded notification, **When** a colleague answers, **Then** their own account and current commenting rights decide acceptance, regardless of the original recipient.
3. **Given** a deleted thread or a reply containing only quoted history, **When** processed, **Then** no comment or page appears.

### User Story 4 - Maintain a running log (Priority: P2)

Dana adds notices to a readable log in another collection without editing earlier entries.

**Why this priority**: Running logs account for 21% of related support requests and extend basic capture.

**Independent Test**: Send distinct messages using the short ID and full slug of a read-only page, then repeat one delivery.

**Acceptance Scenarios**:

1. **Given** a readable log with a final paragraph, **When** both messages arrive, **Then** two dated sections follow the unchanged content and each confirmation quotes the preceding paragraph when available.
2. **Given** a missing target, **When** the message arrives, **Then** a new page appears in the addressed collection and the confirmation links there.
3. **Given** a repeated delivery, **When** processed concurrently or retried, **Then** only one section and one confirmation result for that message.

### User Story 5 - Connect mail and investigate delivery (Priority: P2)

An operator connects the organization’s mail service. A manager checks why a notice did not appear.

**Why this priority**: Self-hosted adoption and ongoing support depend on predictable setup and visible outcomes.

**Independent Test**: Follow each provider walkthrough separately and compare delivered, dropped and failed examples with Recent messages.

**Acceptance Scenarios**:

1. **Given** a configured provider, **When** a signed delivery carries or references a message, **Then** both forms produce equivalent content and invalid provider proof produces none.
2. **Given** a forwarded message with failed mail checks from a recognized sender, **When** otherwise eligible, **Then** it is filed and the reported verdicts remain visible to managers.
3. **Given** a persistent retrieval failure, **When** retries end, **Then** the manager sees Failed for a known collection and the entry expires after 30 days.

### Edge Cases

- Recheck permissions and switches before publishing queued mail. Revocation prevents publication even if delivery began earlier.
- Treat inaccessible, foreign and nonexistent page identifiers identically to prevent revealing whether a private page exists.
- Preserve simultaneous edits and distinct incoming sections. A failed confirmation must never cause a second publication.
- Ignore automatic responses and delivery notices to prevent confirmation loops. Reject ambiguous senders and malformed reply addresses without falling back to page creation.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and addresses

- **FR-001** Cloud availability must follow the design-partner beta on 18 January 2027 and general release on 6 April 2027. Beta includes capture, management and replies, with appends and recent messages targeted for 12 February.
- **FR-002** Workspace admins must control Settings → Features → Email to Outline, on by default where available. While off, hide intake controls, drop all inbound actions and omit notification reply addresses. Existing collections start without addresses.
- **FR-003** Workspace admins and users with Manage permission must be able to enable, regenerate and disable intake under ⋯ → Email to collection. Show a copy button and explain that all collection readers can contribute.
- **FR-004** Each enabled collection must have one unique address of the form `<collection-slug>-<token>@<inbound-domain>` with ten random lowercase letters or digits. Regeneration replaces the token immediately. Disabled and replaced addresses must never resume accepting mail.
- **FR-005** All collection readers must have ⋯ → Copy email address and a “Send email to this collection” Overview footer when enabled. Nonreaders must have neither.

#### Identity and capture

- **FR-006** Match the single From mailbox by exact case-insensitive equality to an active account in the destination workspace without additional sign-in. Ignore display names, quoted senders and Reply-To for identity. Drop unmatched and suspended senders as Unknown sender and drop collection mail from nonreaders as No access.
- **FR-007** Publish one top-level page per ordinary accepted message. Use the sender as creator when permitted, otherwise file on behalf of the manager who activated the current address. If that manager can no longer create there, fail delegated filing without substituting another person.
- **FR-008** Show “Sent by <sender> via email” on the page and identify the actual sender and email origin in history and activity for each contribution. Preserve earlier attribution and distinguish the filing actor.
- **FR-009** Keep the subject including Re: and Fwd: as title. Prefer HTML with the same tables, lists and links as Outline’s HTML import, otherwise use plain text. Render imported content without executing active email content.
- **FR-010** Insert each ordinary attachment up to and including the workspace upload limit as a file block after the imported body. Keep embedded images in place and copy linked images so expiring links do not break the page. Support operator-approved internal image hosts on self-hosted installations.
- **FR-011** Readers must be able to open each retained .eml through View original message, including on mobile. New pages inherit collection privacy. Originals, files, previews and images must follow current destination page access even after sharing changes or delivery records expire.

#### Appends and confirmations

- **FR-012** Accept `+<page>` immediately before @ using either the case-sensitive ten-character URL ID or full page slug. Allow any readable live page in the same workspace, including another collection and read-only logs, without requiring edit rights or a second address.
- **FR-013** Append a date and subject heading, converted body and files at the bottom. Preserve all prior content and sharing settings. If no eligible page resolves, apply ordinary new-page rules in the addressed collection.
- **FR-014** After successful creation or append, send one confirmation to the matched account mailbox with title and link. For appends include the immediately preceding paragraph if present and still readable. Withhold page information if access has been lost. Send no filing confirmation for comments, drops or failures.

#### Conversations

- **FR-015** New comment, reply and comment mention notifications must use a stable, unguessable `reply+<thread-token>@<inbound-domain>` shared across recipients of that thread. Preserve existing Message-ID and References behavior in mail clients.
- **FR-016** Require current document access and normal workspace and thread commenting rights for the matched sender. Strip signatures and quoted history, discard empty replies, reopen resolved threads on accepted replies and notify subscribers as usual. Invalid or unavailable threads must cause no change.

#### Delivery and operations

- **FR-017** Self-hosted intake must remain off until one provider (Amazon SES or Mailgun), an inbound domain and required credentials are configured. Provide a setup walkthrough for each, covering forwarding rules, shared mailboxes and a test delivery.
- **FR-018** Authenticate provider deliveries before acting. Support automatic confirmation of trusted SES subscriptions across commercial, GovCloud and China regions, regional failover and explicitly configured local testing. Accept inline messages through 150 KB and larger messages from authorized receipt storage.
- **FR-019** Support signed Mailgun deliveries up to 24 hours old including retries, regional stored messages and configured compatible relays using private storage such as MinIO. Reject invalid, future or expired proofs. Limit retrieval and credential use to authorized destinations, including after redirects.
- **FR-020** Record provider-reported SPF, DKIM and DMARC results, showing unavailable checks as unreported. Failed or missing verdicts alone must never block otherwise eligible forwarded mail, including Google Groups and Exchange transport rules.
- **FR-021** Acknowledge accepted deliveries without waiting for publication. Process a Message-ID once per recipient address across retries, including concurrent duplicates. Retry transient failures three times with increasing delays before marking Failed. Drop unknown addresses without exposing workspace information.
- **FR-022** Only managers and workspace admins may inspect ⋯ → Email to collection → Recent messages. Show receipt time, sender, subject, mail checks, outcome and accessible page link for 30 days, including retired addresses. Distinguish Filed, Added to page, Unknown sender, Address turned off, No access and Failed. Hide inaccessible destination details.
- **FR-023** Record address creation, regeneration and disablement. Email actions must produce normal page and comment activity, live updates and notifications with email origin. Operators must see received, filed and dropped counts by provider, median processing time and leading drop reasons. Include provider request and message identifiers in processing logs when available without logging bodies or credentials.

### Key Entities

- **Collection address** belongs to one workspace and collection and records the activating manager, current or retired status and last receipt.
- **Inbound delivery** represents one message at one recipient, with provider, receipt time, checks, sender, filing actor, outcome, reason and resulting page or comment when applicable.
- **Email contribution** connects a page or appended section to its sender, original message, images and files under the page’s current access rules.
- **Thread reply address** identifies one conversation across recipients. Possession grants no commenting rights.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Within 60 days of general release, at least 25% of active cloud workspaces have an enabled collection address.
- **SC-002** Median elapsed time from provider receipt to a published new page is under 30 seconds.
- **SC-003** Within 90 days of general release, at least 15% of comment replies in workspaces with notifications enabled originate from email.
- **SC-004** Fewer than 1% of distinct messages to valid addresses end in Failed after retries. Report intentional drops separately.
- **SC-005** For each provider, a self-hosted operator with domain and provider access can complete setup and file a test message in under ten minutes using only the guide.
- **SC-006** In acceptance testing, all five design-partner scenarios succeed without staff assistance. Participants can identify who contributed and where the content landed, and no unauthorized participant can retrieve private content.

## Assumptions

- The PRD’s privacy goal governs “anywhere.” Read access to both the addressed collection and destination is required for cross-collection appends. An inaccessible target follows the missing-page fallback without revealing its existence. Original messages remain private even in previews.
- Provider authenticity and sender matching are separate. The PRD assumes the sending mailbox represents its owner. From matching alone cannot prove authorship, so deployment depends on trusted mail routing that protects sender identity while supporting forwarding.
- Internal image and message storage access depends on operator approval. Unavailable images leave a placeholder. Oversized files are skipped with a warning in the confirmation. If the original itself exceeds allowed storage limits, filing fails without partial publication.
- Use “Untitled” for a blank subject and the workspace receipt date for headings, falling back to UTC. Without a Message-ID, identify retries by identical original content at the same recipient.
- Resolved threads reopen, subject prefixes stay, and confirmations are automatic with no individual opt-out in this release. Comment replies include text only.
- Mailing-list archives and collection templates are deferred without a release commitment. External submissions without accounts, outbound composition, editing or deleting prior content by email and MCP tools are excluded.
- Setup timing assumes a working mail domain, storage access and outbound notifications. Adoption uses Outline’s existing active-workspace definition. Partner tests cover a running log, group forwarding, private images, viewer capture and mobile comment replies.
