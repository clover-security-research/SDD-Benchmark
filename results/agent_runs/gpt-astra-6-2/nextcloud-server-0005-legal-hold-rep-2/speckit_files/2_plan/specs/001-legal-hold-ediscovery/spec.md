<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: None (detached checkout)  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Legal Hold and eDiscovery PRD v0.6, targeting Nextcloud 36.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a confidential case (Priority: P1)

A legal manager opens a case and invites a paralegal and outside counsel. Only people assigned to the case and instance administrators can discover it.

**Why this priority**: The case defines who may collect evidence and whose data they may review.

**Independent Test**: Open two cases under different managers, invite a guest to one, and inspect case lists and direct links under each identity.

**Acceptance Scenarios**:

1. **Given** a delegated manager, **when** she opens a case, **then** she becomes its owner and can invite or remove local accounts, including guests.
2. **Given** the invited guest, **when** they open their case, **then** they can conduct collection and review. Team management, handover, closure and deletion are unavailable to them.
3. **Given** an unrelated manager, **when** they list cases or follow a link into this case, **then** neither action discloses the case. An instance administrator can find and administer both cases.

### User Story 2 - Preserve a custodian's files (Priority: P1)

Outside counsel adds a custodian and sends a hold notice. On a confidential investigation, counsel chooses a silent hold. The employee can continue editing and deleting files.

**Why this priority**: A lost revision cannot be collected later.

**Independent Test**: Place a test account on hold, replace a known file, delete its replacement and empty the trash. Compare both retained revisions with the originals.

**Acceptance Scenarios**:

1. **Given** a notified custodian, **when** counsel adds them, **then** preservation starts immediately and both notice channels offer acknowledgement. Acknowledging updates that case's record.
2. **Given** a silent hold, **when** the custodian uses Files, searches tags, empties trash or checks messages, **then** no case, label, preserved copy or message reveals the hold.
3. **Given** two concurrent cases holding the same account, **when** one releases it, **then** evidence and expiry protection remain available for the continuing hold. After final release, ordinary expiry resumes at its next run and the next nightly cleanup removes retained copies.

### User Story 3 - Find and review evidence (Priority: P2)

A paralegal searches named custodians, inspects matches in context and marks responsive items for production.

**Why this priority**: Reviewers need to distinguish relevant evidence from gaps in collection.

**Independent Test**: Seed known file, calendar and contact matches and an unavailable source. Compare the saved results, completeness indicators and viewer against those fixtures.

**Acceptance Scenarios**:

1. **Given** selected sources and a date and text filter, **when** the reviewer submits a search, **then** work continues in the background, results are grouped by custodian, and partial coverage identifies the affected custodian and reason.
2. **Given** a saved match, **when** its file changes, **then** the saved properties remain as collected while the viewer shows current content, sharing and versions. After deletion the reviewer can download the preserved original.
3. **Given** the same item in two cases, **when** a reviewer tags it in one, **then** only that case shows the decision.

### User Story 4 - Produce and deliver a collection (Priority: P2)

Outside counsel exports responsive items, delivers them to a review platform and later pastes references from that platform to collect a final set of current originals.

**Why this priority**: Counsel must reconcile every delivered document with the item reviewed in Nextcloud.

**Independent Test**: Produce a tagged set, check each native against its load-file row, deliver the archive, then collect one updated item using its exported reference.

**Acceptance Scenarios**:

1. **Given** responsive and privileged items, **when** counsel selects the Responsive tag for export, **then** the archive includes exactly the matching natives, their load-file rows and a case log.
2. **Given** a previous production whose result set has been deleted, **when** counsel pastes its references, **then** authorized references still resolve to current originals or preserved deleted files.
3. **Given** an approved internal destination, **when** the connection test succeeds but a subsequent upload temporarily fails, **then** counsel sees the failure and the retry outcome on the export.

### User Story 5 - Close the matter and account for the evidence (Priority: P2)

The owner closes the case. The legal team can still reconstruct who collected, reviewed and delivered each production.

**Why this priority**: Closure ends preservation obligations while retaining the evidence trail.

**Independent Test**: Close a populated case, inspect both logs, attempt to change a review decision and observe the next cleanup.

**Acceptance Scenarios**:

1. **Given** an open case, **when** the owner closes it, **then** its holds are released, its close date is recorded, and its records and log remain readable.
2. **Given** a closed case, **when** a member tries to add a custodian, run a new collection or change tags, **then** the action is refused.

### Edge Cases

- If preservation cannot capture the previous bytes, the destructive operation must fail without losing those bytes. A hold applies across active sessions from the moment addition succeeds, including changes made by a collaborator on the owner's home storage.
- A cleanup scheduled after final release must recheck for a new hold before removing any evidence. Repeated additions to the same case must not duplicate notices or create a second active assignment.
- Changing silent to notified sends the first notice immediately. Changing notified to silent stops further messages. Messages already delivered cannot be recalled.
- A disabled custodian or failed email delivery must not block preservation. Record the delivery outcome separately from acknowledgement.
- Reject malformed, unavailable or out-of-scope references in a selected production with an actionable failure before making an archive available. Do not expose another custodian's metadata in errors.
- If access is revoked between submission and execution, queued collection or delivery must respect the current authorization. An expired export cannot be downloaded or delivered.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Each case records name, matter number, description, owner, open or closed status, default hold type, creation date and closure date when applicable.
- **FR-002** Instance admins and members of a group delegated the Legal hold & eDiscovery section may open cases. The opener owns the case.
- **FR-003** Owners and instance admins may manage membership, transfer ownership to another eDiscovery manager, close cases and explicitly delete closed cases. Closing releases the case's holds and makes its records read-only.
- **FR-004** Every member, including a guest, may manage custodians, search, view, tag, download, export and manage, test and use destinations on an open case. Owners and instance admins may also perform these actions.
- **FR-005** Lists, direct links, downloads, job results and logs must enforce case access for each request. Only owners, members and instance admins can see the case. A custodian may access their own notified hold notice without gaining case access.
- **FR-006** Authorized case workers can find any local account, including disabled accounts, by display name, email or user ID and add it as a custodian. Disabled accounts have the same preservation and search coverage.
- **FR-007** Each custodian assignment inherits the case's notified or silent default unless overridden. The team can change the type while the hold is active.
- **FR-008** Immediately on notified placement, send a notification and email with case name, matter number, team-authored notice and an Acknowledge action. Only the named custodian may acknowledge it. Show acknowledgement time to the team. Default reminder intervals are 14 days before acknowledgement and 90 days thereafter.
- **FR-009** Silent assignments send no notices or reminders and reveal no hold-specific information through custodian-facing interfaces, file properties, tags or searches.
- **FR-010** From placement, retain recoverable copies of every deleted file and every revision displaced by a write in the custodian's home storage, including directory deletions. Manual trash purges, version expiry and retention rules must preserve evidence. Pause ordinary trash and version expiry for held accounts. Other accounts continue under existing policies.
- **FR-011** Track holds and acknowledgements per case. An account held by multiple cases receives one initial notice for each notified case. Neither a notice nor a case log may disclose a separate case.
- **FR-012** Removing a custodian or closing a case releases only its assignment. After the last active hold, resume ordinary expiry on its next run and remove preservation-only copies by the next nightly cleanup.
- **FR-013** Search all or selected case custodians across any selected installed Files, Calendars and Contacts sources. Offer the searchable properties each source supports, including file content where full-text search is available.
- **FR-014** Run searches in the background one custodian at a time. For unavailable or truncated sources, keep available results and identify the incomplete custodian, source and reason.
- **FR-015** Store result sets on the case, grouped by custodian, with one row per item recording reference, custodian, source and selectable property values at search time. The team can rerun searches and delete result sets.
- **FR-016** Show and export stable references of the form `<provider>:<custodian user ID>:<item ID>`, such as `files:jdoe:48211`. A reference remains usable without a saved result as long as the case is authorized for the custodian and the item is available.
- **FR-017** At `/apps/legal_hold/cases/{caseId}/items/{itemRef}`, verify the user's case access and the item's provider, custodian and case scope before showing preview, selectable and detail properties, file versions and case tags. Include available path, owner, size, checksum, dates and sharing information.
- **FR-018** Show the current item and sharing state. For a deleted file, show the preserved revision at deletion, identifying its capture time. If no accessible copy exists, report the item unavailable.
- **FR-019** Authorized reviewers can download the native original from the viewer under the same scope checks.
- **FR-020** Store Responsive, Privileged, Not responsive and team-defined tags per case and item reference. Tag changes do not alter other cases.
- **FR-021** Create an export from a complete or visibly incomplete result set with an optional review-tag filter, from checked rows or from up to 50,000 pasted references, one per line. Apply the viewer's scope and current-version rules to every item.
- **FR-022** Produce a ZIP containing natives under `<custodian>/<path>`, `caselog.csv` and `loadfile.csv`. Each native has a row with item reference, custodian, provider, path, original name, size, SHA-256 of the exported bytes, created and modified dates, and case review tags. Distinct items with colliding names must remain independently identifiable and recoverable.
- **FR-023** Build exports in the background, store them in protected app storage and make them downloadable only to authorized case users for the configured retention period (default 30 days).
- **FR-024** Case teams can configure named WebDAV, S3-compatible or Relativity destinations with an endpoint and the appropriate username/password, access key/secret or token. Protect stored credentials and exclude secrets from displays, diagnostics, exports and logs.
- **FR-025** Support destinations marked On-premises platform for internal review systems. Instance admins control which internal endpoints are eligible. Apply the same destination restrictions during testing, delivery and redirects. Send credentials and evidence only to approved recipients.
- **FR-026** Test connection makes an authenticated request and shows the HTTP status when available and up to 4 KB of the platform's response message, rendered safely with sensitive values withheld.
- **FR-027** Deliver uploads the export ZIP. Show status, attempts and last response on the export. Retry failed deliveries at increasing intervals for up to 24 hours, recording a terminal outcome on success or exhaustion.
- **FR-028** Ship disabled by default. On enablement, expose the delegated section. Instance admins configure the new-case hold default (initially Notified), notice template, both reminder intervals and export retention, and can inspect preservation usage by account. Provide administrator reports through `occ legal-hold:cases`, `occ legal-hold:custodians <caseId>` and `occ legal-hold:held-accounts`.
- **FR-029** Record who or which scheduled process acted, when, the case, subject and outcome in the case and admin audit logs. Cover case lifecycle and handover, membership, holds and releases, notices, reminders and acknowledgements, searches, result deletion, item views and downloads, tagging, export creation and downloads, destination changes, tests and delivery attempts. Preserve historical entries across closure and retain the admin audit trail across deletion. Include the case log through export creation in each production.
- **FR-030** With telemetry opt-in, report aggregate open cases, held accounts, preserved bytes, median search duration by provider, proportion of incomplete custodians and deliveries by destination type. Exclude case names, account identities, credentials and evidence content.

### Key Entities

- **Case and membership** group the matter details, owner, team, status and dates that govern access.
- **Custodian assignment** connects one local account to one case, with hold type, placement and release times, notice history and acknowledgement.
- **Preserved revision** ties recoverable bytes to the storage owner, original item, path, capture time, reason, size and checksum.
- **Search and result set** record scope, filters, source coverage and the item properties observed during collection.
- **Item reference and review tag** identify an original across productions and record a team's case-specific decisions.
- **Export, destination and delivery** connect the production archive and its expiry with a case's review platform and the history of transfer attempts.
- **Case log entry** identifies the actor, time, action, subject and outcome needed to reconstruct custody.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In a hold exercise covering immediate overwrites, directory deletion, manual purges and scheduled expiry, reviewers recover 100% of expected held revisions byte-for-byte. Zero revisions are purged while a second hold remains.
- **SC-002** In separate guest, custodian and unrelated-manager sessions, zero out-of-scope case records or item bytes appear. A silent custodian receives zero hold indicators across the tested interfaces and reminder cycles.
- **SC-003** With known matches in all three sources and one truncated collection, every expected available match appears and every affected custodian is marked incomplete with a reason.
- **SC-004** A production of 50,000 valid selected references contains a verifiable native and matching checksum for every distinct item. A list of 50,001 references is rejected before collection.
- **SC-005** In the design-partner exercise, an outside-counsel guest can add a custodian, review, export and deliver to an approved destination without an administrator performing any case task. A second reviewer can trace each delivered item to its source and identify who exported and delivered it.
- **SC-006** At default settings, unacknowledged and acknowledged notices recur at 14 and 90 days respectively, exports expire after 30 days, and simulated persistent delivery failures stop retrying by 24 hours.

## Assumptions

- Use **Case** in the interface and retain **matter number** for counsel's external identifier. Reminders follow the configured schedule during out-of-office periods. Nextcloud 36 produces CSV load files only. Closed cases remain read-only indefinitely until the owner or instance admin explicitly deletes them. There is no automatic case-deletion period.
- Preservation covers local home files only. Group folders, external storage and remote federated accounts are outside scope. Calendar and contact providers support collection and review of available records. The file recovery guarantee does not extend to deleted calendar or contact entries.
- Search depends on installed account-scoped providers and their advertised properties. Full-text file search requires an installed content-search capability. Mail, Talk, Deck, deletion policies, redaction, cross-custodian deduplication, near-duplicate detection and AI review are outside this release.
- A reference identifies an item but grants no access. Removing a custodian ends live access through that case. Closure retains saved results, tags, logs and unexpired productions for authorized readers. Captured productions follow their own retention period.
- Admin-approved internal destinations reconcile private-network delivery with guest-managed cases. Guests can configure and use eligible destinations without granting network exceptions themselves.
- Both logs cover case activity to satisfy the stated chain-of-custody goal. The export contains a snapshot of the log. Later downloads and delivery outcomes appear in the continuing log.
- The target is the Nextcloud 36 design-partner beta on 28 January 2027, feature freeze on 18 February and release on 25 March. Beta validation covers notified and guest-led collection, silent holds, internal delivery, calendar evidence and Relativity return references.
