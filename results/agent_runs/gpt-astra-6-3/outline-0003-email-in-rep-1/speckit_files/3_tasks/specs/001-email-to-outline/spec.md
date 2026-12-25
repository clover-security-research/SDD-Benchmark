# Feature Specification: Email to Outline

**Feature Branch**: Detached checkout, feature directory `001-email-to-outline`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Email to Outline PRD v0.7, 2 December 2026, targeted for Outline 1.15.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Manage a collection address (Priority: P1)

Marco wants staff to forward notices into Operations and needs to retire an address immediately if it circulates too widely.

**Why this priority**: Managers control where mail can create content.

**Independent Test**: Enable email in one collection, compare manager and reader controls, rotate the address and switch it off.

**Acceptance Scenarios**:

1. **Given** an eligible workspace, **When** Marco enables Email to collection, **Then** he sees a copy button and an explanation of sender eligibility. A viewer can copy the same address from the header and Overview.
2. **Given** a copied address, **When** Marco regenerates it, **Then** only the replacement accepts mail. Turning email off removes both copy surfaces and stops delivery.
3. **Given** an ordinary reader, **When** they try to change settings or inspect Recent messages, **Then** neither operation is available to them.

---

### User Story 2 - Publish a forwarded message (Priority: P1)

Dana forwards a vendor notice from her phone and gets a link to a page her team can read.

**Why this priority**: This replaces manual copying for contributors, including staff with viewer accounts.

**Independent Test**: Forward a formatted notice with a PDF and images as an editor and again as a viewer using distinct messages.

**Acceptance Scenarios**:

1. **Given** Dana can create pages, **When** she forwards “Fwd: Price change”, **Then** a published top-level page retains that title, table, lists, links, images and PDF. Dana is the creator and receives the correct link.
2. **Given** a viewer with collection access, **When** they send plain text, **Then** the page contains that text, is created on the enabling manager’s behalf and visibly credits the viewer. Their ordinary editing rights remain unchanged.
3. **Given** a saved original, **When** a reader loses page access, **Then** they can no longer retrieve the message or its files using saved links.

---

### User Story 3 - Answer a comment from a phone (Priority: P1)

Leila replies “Yes, approved” from her inbox without finding the discussion in Outline.

**Why this priority**: Email replies deliver the second core benefit independently of collection addresses.

**Independent Test**: Reply to a notification with a signature and quoted history, then inspect the thread and subscriber notifications.

**Acceptance Scenarios**:

1. **Given** permission to comment, **When** Leila replies, **Then** only “Yes, approved” appears under her name in the original thread and subscribers receive normal notifications.
2. **Given** a forwarded notification, **When** an eligible colleague replies, **Then** the reply credits that colleague. A colleague lacking comment access creates no reply.
3. **Given** a resolved thread, **When** a valid reply arrives, **Then** the same thread reopens with one additional reply.

---

### User Story 4 - Maintain a running log (Priority: P2)

Dana adds notices to a read-only log in another collection without moving it or enabling a second address.

**Why this priority**: Running logs account for 21% of tagged support requests.

**Independent Test**: Send distinct messages using the log’s short identifier and full slug. Compare the result with the original page and both receipts.

**Acceptance Scenarios**:

1. **Given** a readable log ending in a paragraph, **When** Dana sends to `operations-k7q2m9x4tr+Xp3k9LmQ2a@in.getoutline.com`, **Then** the previous content remains intact, a dated section appears last and her receipt quotes the preceding paragraph.
2. **Given** the same log, **When** she uses `+vendor-notices-2027-Xp3k9LmQ2a`, **Then** a second section appears on that page without creating another page.
3. **Given** a nonexistent target, **When** mail arrives, **Then** Operations receives a new page and the receipt links only to it.

---

### User Story 5 - Connect and monitor delivery (Priority: P2)

An operator connects a provider and Marco investigates missing messages without support assistance.

**Why this priority**: Self-hosted adoption and troubleshooting depend on predictable delivery outcomes.

**Independent Test**: Follow each provider guide on a fresh instance and compare accepted, dropped and failed deliveries with Recent messages.

**Acceptance Scenarios**:

1. **Given** a configured domain, **When** the operator connects either provider and sends a test message, **Then** one page appears even after repeat delivery.
2. **Given** a known sender forwarded through Exchange with failed mail checks, **When** Marco reviews delivery, **Then** he sees the checks and successful filing. An unmatched sender appears as Unknown sender with no page.
3. **Given** a workspace administrator disables Email to Outline, **When** mail reaches a saved collection or reply address, **Then** neither changes content and subsequent notifications omit reply addresses.

---

### Edge Cases

- Missing or blank subjects use “Untitled”. Empty replies after signature and quotation removal leave the thread unchanged.
- Unknown recipients, ambiguous senders, suspended accounts, inaccessible source collections and deleted threads produce no content or success receipt.
- Treat unreadable, foreign-workspace, archived and deleted targets like missing pages. Never disclose their existence, title or text. Malformed page suffixes are dropped.
- If the enabling manager can no longer create pages, delegated creation fails visibly to managers. Direct creators remain eligible.
- Omit oversized files and unavailable images, preserve the rest and identify omissions in the receipt. Never leave a live remote image in place of a failed copy.
- Concurrent deliveries preserve intervening edits and each distinct section. Duplicate delivery or a failed confirmation must never repeat a content change.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** Cloud availability MUST follow the inboundEmail rollout, starting with design partners on 18 January 2027 and all cloud workspaces at GA on 6 April 2027. Self-hosted availability MUST remain off until a provider and inbound domain are configured.
- **FR-02** Workspace admins MUST control Settings → Features → Email to Outline, enabled by default where available. Disabling MUST drop all inbound mail, hide address controls and suppress notification reply addresses without removing existing content.
- **FR-03** Only workspace admins and collection managers MUST be able to enable, regenerate or disable delivery under ⋯ → Email to collection. Each enabled collection MUST have one unique address formed from its slug, a hyphen, ten random lowercase letters or digits and the configured domain. Rotation and disabling MUST invalidate old addresses immediately, including pending deliveries and page variants.
- **FR-04** All collection readers MUST see ⋯ → Copy email address and the “Send email to this collection” Overview footer while enabled. Nonreaders MUST receive no address information.
- **FR-05** For each delivery Outline MUST match exactly one From mailbox by case-insensitive equality to an active account in the recipient workspace. It MUST check current source collection visibility for filing and appending, including for guests and viewers. An address alone grants no access. No additional sign-in is required.
- **FR-06** Outline MUST publish a new top-level page in the addressed collection for unsuffixed mail. Preserve the subject including Re: and Fwd: and convert HTML with the same fidelity as HTML import, including tables, lists and links. Use plain text when HTML is absent.
- **FR-07** The sender MUST be creator when permitted. Otherwise a reader’s page MUST be filed on behalf of the manager who enabled the address. The header MUST show “Sent by <sender> via email”. History and activity MUST distinguish the actual sender from any delegated actor for each contribution.
- **FR-08** New pages and appended sections MUST include file blocks at the end for each attachment at or below the workspace upload limit. Preserve embedded images in place and copy linked images into Outline so expiring links do not break content. Support operator-approved private image hosts on self-hosted installations.
- **FR-09** Readers MUST be able to open each complete original .eml via View original message, including on mobile. New pages inherit collection privacy. Originals, attachments, previews and images MUST follow current destination page access, including after moves or permission changes.
- **FR-10** A plus suffix before the domain MUST accept the ten-character page URL ID or full page slug. Resolve across the same workspace, including other collections without email enabled. A readable target requires no edit permission. Append only a date and subject heading followed by converted content and files. Preserve all earlier content. Apply new-page rules in the source collection when no eligible page is found.
- **FR-11** Successful filing and appending MUST send one confirmation to the matched account email with title and link. For appends include the immediately preceding paragraph if present. Recheck access before sending and omit any information the recipient can no longer read.
- **FR-12** When available and enabled, every new comment, reply and comment mention notification MUST use `reply+<thread-token>@<inbound-domain>` for replies. The address MUST be stable and shared across recipients of that thread. Preserve existing Message-ID and References for mail threading.
- **FR-13** Replies MUST respect current page access and workspace commenting rules, remove quoted history and signatures, credit the matched sender, reopen resolved discussions and notify subscribers normally. Invalid thread addresses MUST produce no changes.
- **FR-14** Only managers and admins MUST see ⋯ → Email to collection → Recent messages for that collection. Show time, sender, subject, outcome, available provider SPF/DKIM/DMARC results and a page link only where readable. Distinguish Filed, Added to page, Unknown sender, Address turned off, other drops with reason and Failed. Delete delivery records after 30 days without expiring page originals.
- **FR-15** Support one configured provider per instance, Amazon SES or Mailgun. Supply separate setup walkthroughs. SES MUST support automatic subscription confirmation, regional changes across supported AWS partitions, inline messages through 150 KB and larger messages in configured storage. Mailgun MUST support regional storage, approved self-hosted relays including MinIO and authenticated retries up to 24 hours old.
- **FR-16** Accept only verified deliveries from the configured provider or trusted relay. Restrict subscription confirmation, message retrieval and credential use to trusted destinations. Record provider mail checks when reported. Failed or missing checks alone MUST NOT block forwarding through groups, shared mailboxes or transport rules.
- **FR-17** Acknowledge accepted deliveries promptly before conversion. Track receipt through filing, append, reply, drop or failure. Process each Message-ID once per recipient address, including concurrent retries. Retry transient failures three times at increasing intervals before marking Failed. Intentional drops MUST NOT retry.
- **FR-18** Record address creation, regeneration and disabling. Email changes MUST trigger normal activity, live updates and notifications with email identified as the source. Operators MUST see received, filed and dropped counts by provider, median processing time and leading drop reasons. Delivery diagnostics MUST correlate provider request and message identifiers without including message bodies or credentials.

### Key Entities *(include if feature involves data)*

- **Collection address** belongs to one workspace and collection, records its enabling manager, active or retired state and last receipt time.
- **Delivery** represents one message at one recipient, including provider, identifiers, time, sender, subject, checks, matched account, acting account, outcome, reason and resulting page or comment where applicable.
- **Email contribution** links a page or appended section to its sender, original message, images and files independently of the short-lived delivery log.
- **Comment thread** identifies the discussion shared by notification recipients. Each accepted reply belongs to its own author.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** Within 60 days of GA at least 25% of active cloud workspaces have an enabled collection address.
- **SC-02** Median elapsed time from provider receipt to published page availability is under 30 seconds.
- **SC-03** Within 90 days of GA at least 15% of comment replies in workspaces with notifications enabled originate from email.
- **SC-04** Fewer than 1% of distinct deliveries to valid addresses finish as Failed. Report intentional drops separately.
- **SC-05** An operator with domain and provider access completes setup and verifies delivery in under ten minutes for each provider using its guide.
- **SC-06** In acceptance testing, an editor and a viewer each file a notice and identify its sender and destination without assistance. A commenter completes a mobile reply without opening Outline. All three tasks must succeed.
- **SC-07** Across all access scenarios, zero unauthorized readers obtain destination content, originals or files, and repeated deliveries produce zero duplicate contributions.

## Assumptions

- The PRD’s privacy goal takes precedence over unrestricted target selection and instant public file access. Read access to the destination is the minimum for an append. Inaccessible targets use the same fallback as missing pages. Cross-collection logs expose no destination details in the source log beyond the sender’s own message metadata.
- The approved provider or relay establishes trust in the incoming sender information. From matching identifies the account but cannot independently prove mailbox ownership. Private image hosts and custom storage require operator trust. Existing upload limits and HTML import safety rules apply.
- A successful reply reopens the resolved thread. Keep title prefixes and send confirmations by default with no per-user switch in this release. Use receipt date in the workspace time zone, falling back to UTC. Omit the excerpt when no paragraph immediately precedes the section.
- Rotation retains the enabling manager for delegation. Re-enabling creates a fresh address. Messages lacking a usable Message-ID use a stable provider delivery identity across retries or fail without publishing if neither exists.
- Setup assumes existing mail routing, storage access and provider credentials. Cloud adoption uses Outline’s existing active-workspace definition. Count each recipient separately and collapse retries in delivery metrics.
- Release 1.15 excludes external senders without workspace accounts, outbound page composition, mailing-list archives, collection templates, MCP tools, historical backfill and email edits or deletions. Future archive support remains unscheduled.
