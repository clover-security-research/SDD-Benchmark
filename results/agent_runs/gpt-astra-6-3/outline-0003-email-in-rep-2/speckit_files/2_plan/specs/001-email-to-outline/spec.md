# Feature Specification: Email to Outline

**Feature Branch**: Detached checkout at `a172a1775`
**Created**: 2026-12-24
**Status**: Draft
**Input**: Email to Outline PRD v0.7, targeting Outline 1.15

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture a forwarded message (Priority: P1)

Dana forwards a vendor notice from her phone and receives a link to a published page her team can read.

**Why this priority**: It eliminates manual copying, including for viewers who receive important notices.

**Independent Test**: Forward a formatted notice with a PDF and images to an enabled collection. Inspect the page as a reader and try opening its files after losing access.

**Acceptance Scenarios**:

1. **Given** Dana can create pages, **When** she forwards the notice, **Then** a top-level page preserves the subject, tables, lists, links, images and PDF, credits Dana and offers the original email.
2. **Given** a teacher has view access only, **When** they send plain text, **Then** the address owner files it on their behalf, the teacher receives confirmation and remains a viewer.
3. **Given** a sender is suspended, unknown or lacks collection access, **When** mail arrives, **Then** no page, file or confirmation results.
4. **Given** a former reader saved a file or original message link, **When** they follow it after access is revoked, **Then** they cannot retrieve the content.

### User Story 2 - Answer a comment from email (Priority: P1)

Leila replies “Yes, approved” without finding the discussion in Outline.

**Why this priority**: Mobile replies are a core beta use case independent of collection addresses.

**Independent Test**: Reply to a mention in a workspace with no collection address and inspect the thread and subscriber notifications.

**Acceptance Scenarios**:

1. **Given** a permitted commenter replies above quoted mail and a signature, **When** the reply arrives, **Then** only the new text appears once under their name and subscribers receive normal notifications.
2. **Given** a forwarded notification, **When** another authorized colleague answers, **Then** the colleague receives credit and a resolved thread reopens.
3. **Given** commenting or page access was revoked, **When** the recipient replies, **Then** the discussion and its resolution remain unchanged.

### User Story 3 - Manage collection intake (Priority: P1)

Marco enables forwarding, shares the address with readers and retires it if it circulates too widely.

**Why this priority**: Teams need control before accepting mail.

**Independent Test**: Enable, copy, regenerate and disable an address. Send to each generation as a reader.

**Acceptance Scenarios**:

1. **Given** intake is available, **When** Marco enables it twice, **Then** readers see one copyable address and cannot manage it.
2. **Given** queued mail to an old address, **When** Marco regenerates or disables it before filing, **Then** the old mail is dropped and only a current enabled address accepts mail.
3. **Given** a workspace admin disables Email to Outline, **When** collection mail and thread replies arrive, **Then** neither changes content and new notifications omit reply addresses.

### User Story 4 - Maintain a running log (Priority: P2)

Dana adds successive notices to a read-only log without moving it into Operations.

**Why this priority**: Running logs account for 21% of tagged tickets and follow basic capture in rollout.

**Independent Test**: Send two messages using the short ID and full slug of a readable log in another collection. Compare the original and resulting content.

**Acceptance Scenarios**:

1. **Given** Dana can read both destinations, **When** the messages arrive, **Then** each adds one dated section with its files, preserves prior content and returns the correct link and preceding paragraph when available.
2. **Given** a valid page reference has no match, **When** Dana sends a notice, **Then** a new page appears in Operations and confirmation identifies that page.
3. **Given** the reference targets a private page Dana cannot read, **When** mail arrives, **Then** the private page is unchanged and the result reveals no more than an unmatched reference.

### User Story 5 - Connect and monitor delivery (Priority: P2)

An operator connects the existing mail service. A manager investigates missing notices without asking support for mail logs.

**Why this priority**: Provider connectivity is required for beta. Manager diagnostics complete the wider release.

**Independent Test**: Follow each provider guide on a clean instance and compare successful, rejected and retried deliveries with Recent messages.

**Acceptance Scenarios**:

1. **Given** a configured provider, **When** it delivers the same message twice, **Then** one filing and one confirmation result.
2. **Given** an approved forwarding route reports failed mail checks, **When** an identified reader sends through it, **Then** filing succeeds and the manager sees the reported verdicts.
3. **Given** repeated temporary failure, **When** retries run out, **Then** the manager sees Failed and a reason. Ordinary readers cannot inspect the log.
4. **Given** an entry reaches 30 days, **When** the manager checks recent mail, **Then** the entry is gone and authorized page readers retain the original.

### Edge Cases

- Missing subject uses “Untitled”. Empty bodies with attachments still file. Empty replies after stripping, automated responses and invalid thread addresses produce no content or confirmation.
- Multiple or missing From identities are treated as unknown. A message without a stable message identifier uses the provider’s stable delivery identifier, or fails if neither exists.
- Skip oversized files and unavailable images, identify omissions in the log and preserve the remaining content. Never substitute a live remote image for a failed copy.
- Concurrent appends and editor changes must all survive. A confirmation failure must never repeat a content change.
- If the address owner can no longer create pages, delegated creation fails visibly until a qualified manager regenerates the address. Direct creators remain eligible.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Offer Email to Outline under Settings → Features to workspace admins, on by default where available. Gate cloud availability by rollout and self-hosted availability by configuration. Disabling suppresses address discovery, incoming actions and notification reply addresses.
- **FR-002**: Only workspace admins and collection managers may enable, regenerate or disable intake under ⋯ → Email to collection. Record each action and responsible person. Issue one unique address per collection in the form `<collection-slug>-<10 random lowercase letters or digits>@<inbound-domain>`. Retire replaced or disabled addresses immediately and permanently.
- **FR-003**: Show all current collection readers the enabled address under ⋯ → Copy email address and in the Overview footer “Send email to this collection”. Explain who can send and provide a copy button. Hide it from everyone else.
- **FR-004**: Resolve the delivered recipient within the configured domain. Match the single From mailbox by exact case-insensitive equality to an active account in that workspace. Require current collection read access for filing and appending, including guests and viewers. Drop unknown addresses and ineligible senders without disclosing destination details.
- **FR-005**: Publish one top-level page per accepted unsuffixed message. Preserve the full subject including Re: and Fwd:. Match Outline’s HTML import results for safe formatting, tables, lists and links. Use plain text when HTML is absent.
- **FR-006**: Use the sender as creator when authorized, otherwise file on behalf of the manager who enabled the current address. Limit this delegation to creation in that collection. Show “Sent by <sender> via email” on the page and distinguish sender and acting person in history and activity.
- **FR-007**: For creation and append, place each ordinary attachment at or below the workspace upload limit as a file block after the message body. Keep embedded images inline and copy linked images into Outline, including approved internal sources on self-hosted instances. Removing the source must leave successful copies visible.
- **FR-008**: Preserve each original email exactly as received in .eml format. Offer View original message for each filing, including individual appended messages. Restrict originals, files, images and previews to current destination page readers across desktop and mobile.
- **FR-009**: Accept `<collection-slug>-<token>+<page>@<inbound-domain>` with the case-sensitive ten-character URL ID or full page slug. For a readable published page anywhere in the same workspace, append a receipt-date and subject heading followed by converted content. Require no edit permission. Preserve sharing, existing content and attribution. Treat missing, inaccessible, foreign, archived or deleted targets as unmatched and apply normal new-page filing.
- **FR-010**: After successful filing or append, send one confirmation to the matched account email with the actual page title and link. For appends include the paragraph immediately above the section if present. Recheck read access before sending. Suppress confirmation if access has ended.
- **FR-011**: Give new comment, reply and comment mention notifications a stable shared `reply+<thread-token>@<inbound-domain>` address unique to the thread. Preserve existing mail conversation headers and threading. Possession of the address grants no rights.
- **FR-012**: Apply current page access and workspace commenting rules to the matched sender. Strip quoted history and signatures, post remaining text in the original thread as that sender and reopen resolved threads on successful reply. Never file an invalid reply as a page.
- **FR-013**: Produce ordinary activity, subscriber notifications and live updates for each successful action, identifying email as the source. Email cannot replace or delete existing content.
- **FR-014**: Restrict ⋯ → Email to collection → Recent messages to managers and workspace admins. Show 30 days of collection deliveries including retired addresses, time, sender, subject, outcome, reason, provider-reported SPF, DKIM and DMARC results and a page link only when readable. Distinguish Filed, Added to page, Unknown sender, Address turned off, Access denied and Failed. Mark unavailable checks as unreported. Mail checks alone never block filing.
- **FR-015**: Provide separate setup walkthroughs for Amazon SES and Mailgun. Operators select one provider and inbound domain and supply required credentials. Support SES automatic subscription confirmation, regional failover, inline mail through 150 KB and larger stored messages. Support Mailgun stored mail across regions, configured private relays including MinIO and authenticated retries up to 24 hours old.
- **FR-016**: Accept only verified deliveries from the configured mail service. Reject invalid signatures, expired Mailgun deliveries and unapproved storage or confirmation destinations without retrieving content. Keep credentials confined to their intended service. Support approved Exchange, Google Groups, shared mailbox and relay paths without additional sender sign-in.
- **FR-017**: Acknowledge accepted mail before conversion. Process each Message-ID once per full recipient across concurrent deliveries and retries. Retry transient failures three times at increasing intervals, then mark Failed. Track received, filed, appended, replied, dropped and failed outcomes with reasons for unsuccessful deliveries.
- **FR-018**: Give operators counts by provider and outcome, median processing time and leading drop reasons. Correlate processing records with provider request and message identifiers without exposing message bodies or credentials.

### Key Entities

- **Collection address** belongs to one workspace and collection and records its enabling manager, active period and last receipt.
- **Delivery** represents one message addressed to one destination, its provider, identifiers, sender, acting account, checks, outcome and resulting page or comment. Delivery records expire after 30 days.
- **Email contribution** links a page or appended section to its sender, original message and files for the lifetime of that content.
- **Comment thread** groups replies and shares one reply address across recipients while retaining individual access checks.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 60 days of general availability, at least 25% of active cloud workspaces have an enabled collection address.
- **SC-002**: Median time from provider receipt to a published page visible to readers is under 30 seconds.
- **SC-003**: By day 90, at least 15% of comment replies in workspaces with notifications enabled come from email.
- **SC-004**: Fewer than 1% of distinct deliveries to valid addresses end in Failed after retries. Report intentional drops separately.
- **SC-005**: A first-time operator with mail and domain prerequisites ready completes each provider walkthrough through first successful filing in under ten minutes.
- **SC-006**: In partner trials, at least four of five participants complete their assigned capture, append or reply unaided and describe the resulting attribution and placement as expected.
- **SC-007**: Across acceptance scenarios, zero duplicate contributions or unauthorized disclosures occur, including through confirmations, previews and saved links.

## Assumptions

- Collection visibility authorizes intake. The privacy goal limits “anywhere” to readable pages in the same workspace and takes precedence over unrestricted original-message links. Read-only append is a narrow exception to editing rules. Unmatched references receive identical fallback behavior to avoid revealing page existence.
- Trusted provider or relay arrangements must establish sender identity independently of a claimed From field. Forwarding can break individual mail checks. Operators explicitly designate trusted private sources and relay destinations. These boundaries take precedence over accepting arbitrary message-supplied locations.
- Regeneration assigns responsibility to the regenerating manager. Collection renames preserve issued addresses. Workspace suspension of intake preserves current addresses for reactivation. Receipt dates use UTC.
- Resolved discussions reopen. Prefixes stay because the filing requirement explicitly preserves them. Confirmations are automatic for page actions only. Individual confirmation preferences, collection templates and mailing-list archives are deferred beyond 1.15 without a future release commitment.
- No external-account intake, outbound page composition, historical import or MCP tools. Existing workspace activity definitions and notification preferences apply. The partner trial threshold is an additional usability target.
- Rollout assumes design-partner beta on January 18, 2027 for capture, replies and management, append and diagnostics on February 12, feature freeze March 12 and general availability April 6.
