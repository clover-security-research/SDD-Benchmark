<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: Detached checkout at `f8338cb584e`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Legal Hold and eDiscovery PRD v0.6, 4 December 2026, Nextcloud 36

Legal teams need to preserve evidence immediately, collect it across accounts and demonstrate exactly what they handed to counsel without changing retention for everyone else.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a confidential case (Priority: P1)

A delegated manager opens a case and invites a paralegal and guest counsel.

**Why this priority**: Confidentiality governs every subsequent action.

**Independent Test**: Create two cases with different owners and compare lists and direct access before and after removing a guest.

**Acceptance Scenarios**:

1. **Given** an enabled app and a delegated group, **when** Laura creates a case and invites Tom and Priya, **then** only those three and instance admins see it, even if another manager knows its address.
2. **Given** Priya is a guest member, **when** she tries to invite someone or close the case, **then** both actions are denied. **When** Laura removes her, **then** existing links cease to work immediately.
3. **Given** a handover to another manager, **when** it completes, **then** the new owner controls membership and both logs identify the transfer.

### User Story 2 - Preserve and release evidence (Priority: P1)

Counsel places several accounts on hold while employees continue working normally.

**Why this priority**: Lost content and disclosed investigations cannot be undone.

**Independent Test**: Hold one account in two cases, leave a control account unheld and compare known file contents across overwrites, deletion, trash emptying and expiry.

**Acceptance Scenarios**:

1. **Given** five notified custodians, **when** counsel adds them, **then** each receives a personal notice through both channels and acknowledging one updates only that person's case record and reminder schedule.
2. **Given** a silent hold, **when** a collaborator immediately replaces a file and the owner deletes its folder and empties trash, **then** both original and replacement survive and no hold indicator appears to the owner.
3. **Given** overlapping holds, **when** one case closes, **then** its log remains readable and the other hold continues uninterrupted. **When** the final hold ends, **then** normal expiry resumes at its next run and nightly cleanup removes preserved copies.

### User Story 3 - Find and review relevant items (Priority: P2)

A paralegal searches across custodians and labels relevant evidence in place.

**Why this priority**: Reviewers need to distinguish missing coverage from an empty search.

**Independent Test**: Seed matching and unrelated files, appointments and contacts across two accounts, including a disabled account. Compare results and current details after editing and deleting files.

**Acceptance Scenarios**:

1. **Given** a March–June 2026 search for Harbor, **when** one calendar returns partial results, **then** matching rows remain grouped by custodian and the affected group explains the gap.
2. **Given** a saved result, **when** the file changes, **then** the row retains its earlier properties while the viewer shows current sharing and content. After deletion the viewer offers the preserved original.
3. **Given** a reference from a deleted result set, **when** an authorized member follows it, **then** the item opens with this case's tags alone. A reference outside the case scope reveals nothing.

### User Story 4 - Produce and deliver evidence (Priority: P2)

Guest counsel exports responsive documents and later collects a revised selection from a review platform.

**Why this priority**: Counsel needs verifiable originals and a record of delivery.

**Independent Test**: Compare a tagged export and a pasted selection with known originals, then simulate a temporary delivery failure and recovery.

**Acceptance Scenarios**:

1. **Given** mixed review tags, **when** Priya exports Responsive items, **then** every selected original matches its load-file checksum and the archive includes the case history.
2. **Given** an approved on-premises platform, **when** a connection test succeeds but upload initially fails, **then** Priya sees the last response and subsequent successful retry on the export.
3. **Given** 50,000 valid references from counsel, **when** Priya submits them, **then** collection runs in the background using current versions. A 50,001-line selection is rejected before collection.

### Edge Cases

- If preservation fails, refuse the destructive operation without revealing a silent hold. Record the failure for authorized staff.
- If a new hold starts before scheduled cleanup, retain protected evidence and keep expiry paused. Concurrent releases must produce the same outcome as sequential releases.
- If a notice cannot reach a disabled account, preserve immediately and show the delivery problem separately from acknowledgement.
- If a source disappears or an item becomes unavailable, identify the gap to the team. Never substitute a different item at the same path or claim a complete production.
- If access changes during queued work, stop affected processing before further access or transfer. An expired archive cannot be delivered by a pending retry.

## Requirements *(mandatory)*

### Functional Requirements

#### Administration and cases

- **FR-001**: Nextcloud 36 MUST bundle Legal hold disabled by default. Enabling it MUST expose the Legal hold & eDiscovery delegated admin section and allow instance admins to designate manager groups.
- **FR-002**: Admins MUST be able to set the new-case hold default (initially Notified), notice template, both reminder intervals and export lifetime, inspect preserved bytes per account and list cases, case custodians and distinct held accounts using `occ legal-hold:cases`, `occ legal-hold:custodians <caseId>` and `occ legal-hold:held-accounts`.
- **FR-003**: Only admins and managers MAY open cases from Legal hold. Each case MUST record name, matter number, description, creator as initial owner, open or closed status, default hold type, creation date and closure date when closed.
- **FR-004**: Only owners and instance admins MAY add or remove local members including guests, transfer ownership to another manager, close or delete cases. Lists, logs and direct access MUST be restricted to owners, members and instance admins. Delegation alone grants no visibility into others' cases.
- **FR-005**: Owners and members, including guests, MUST have equal operational rights over custodians, notices, searches, review, downloads, exports and destinations. Each action MUST check current authority before execution, including queued work and retries.
- **FR-006**: Closing MUST release the case's holds, stop reminders and pending production work, preserve the log and make the case read-only until explicitly deleted. Deletion MUST retain the administrative audit history.

#### Custodians and preservation

- **FR-007**: Teams MUST be able to find all local accounts including disabled ones by display name, email or user ID, add multiple custodians, remove them and override or change each case-default hold type. Repeated addition MUST NOT duplicate a hold.
- **FR-008**: Each notified placement MUST immediately issue one notification and one email with case name, matter number, case-specific start date, team-authored notice based on the template and Acknowledge action. Only the addressed custodian MAY acknowledge. Teams MUST see send and acknowledgement times per case.
- **FR-009**: Active notified holds MUST remind every 14 days before acknowledgement and every 90 days afterwards by default. Switching to notified MUST issue a fresh notice. Switching to silent MUST cancel pending messages and reminders.
- **FR-010**: Silent holds MUST produce no custodian-facing indication through messages, activity, tags, search, storage usage, errors or shared views. Notices for other cases MUST disclose no silent case information.
- **FR-011**: From confirmed placement, every deletion and overwrite on the held owner's home storage MUST preserve the preceding bytes, identity, original path, reason, time, size and SHA-256, including folder contents, shared edits and moves to trash. Ordinary successful deletion MUST still appear normal.
- **FR-012**: Single and bulk trash purges MUST preserve affected content. Automatic trash and version expiry MUST pause for held accounts only. Preserved copies MUST survive version removal and retention processing. The restricted Legal hold designation MUST exclude affected files from retention deletion, resist manual changes and support filtering by authorized managers within case scope.
- **FR-013**: Each case MUST maintain its own hold and notices. Only final release MAY end account protection, remove hold designations, resume expiry on the next run and purge preserved copies at the next nightly cleanup, subject to continued absence of holds.

#### Discovery and review

- **FR-014**: Teams MUST select all or specific case custodians and one or more installed account-scoped sources among Files, Calendars and Contacts. Filters MUST reflect each source's searchable properties as listed by `occ search:providers`, including date ranges and name where supported and file content when full-text search is available.
- **FR-015**: Background searches MUST process one custodian at a time through all available pages, group results by custodian and flag unavailable or truncated coverage with source and reason, including when no rows return.
- **FR-016**: Teams MUST be able to rerun and delete saved sets. Each set MUST retain scope, sources, filters, status and one row per item with custodian, provider, stable reference and selectable properties captured at search time.
- **FR-017**: The viewer at `/apps/legal_hold/cases/{caseId}/items/{itemRef}` MUST accept stable `<provider>:<custodian user ID>:<item ID>` references such as `files:jdoe:48211` independently of result-set existence. Viewer, download, tagging and export MUST verify case access, current case custodian, supported source and item association before disclosing data. A reference alone grants no access.
- **FR-018**: The viewer MUST show the reference, preview where available, all selectable and detail-only properties, including applicable path, owner, size, checksum, dates, sharing, tags and file versions. Viewing and original download MUST use current data or the last preserved state before deletion for deleted files.
- **FR-019**: Teams MUST be able to apply and remove Responsive, Privileged, Not responsive and custom labels independently per case and item reference.

#### Production and delivery

- **FR-020**: Teams MUST be able to export a result set optionally filtered by review tag, checked rows or up to 50,000 pasted references, one per line. Invalid or unauthorized selections MUST fail before production without confirming out-of-scope item existence.
- **FR-021**: Background production MUST show status and count, resolve originals as in the viewer and build a ZIP with natives under `<custodian>/<path>`, preserving distinct items even for colliding names. Each `loadfile.csv` row MUST identify the exact archived file by reference, custodian, provider, path, original name, size, SHA-256 of exported bytes, creation and modification dates and case review tags. Every ZIP MUST contain `caselog.csv` through collection time.
- **FR-022**: Completed archives MUST remain in private app storage for team download for 30 days by default from completion, then become unavailable and be removed. Downloads MUST respect current case access and custodian scope.
- **FR-023**: Teams MUST manage named case-specific WebDAV, S3-compatible and Relativity destinations with endpoint URL, on-premises selection and corresponding username/password, access key/secret or API token. Credentials MUST be encrypted at rest and excluded from displays, logs and exports.
- **FR-024**: Test connection MUST authenticate to the selected destination and show HTTP status and up to 4 KB of safe response text. Tests and uploads MUST allow approved internal platforms and legitimate regional or workspace redirects only within authorized destination boundaries. The on-premises flag alone MUST NOT authorize arbitrary internal access or credential forwarding.
- **FR-025**: Deliver MUST upload the selected case ZIP to a destination of that case, including stable references in the load file. The export MUST show status, attempts, last attempt time, last status and sanitized response up to 4 KB. Failed transfers MUST retry at increasing intervals for up to 24 hours from first failure and report terminal failure if unsuccessful.

#### Accountability

- **FR-026**: Every case action MUST appear in both the chronological case log and admin audit log with actor including automated actions, time, case, affected subject or item, action and outcome. Coverage MUST include case lifecycle, membership, holds, preservation and release, notices and acknowledgements, searches, views, downloads, tags, exports, destination changes, tests and delivery attempts. Teams MUST NOT edit log entries.
- **FR-027**: Only opted-in telemetry MAY report aggregate open cases, distinct held accounts, preserved bytes, median search duration per provider, incomplete custodian proportion and delivery counts per destination type. No case, person or item identifiers MAY be included.

### Key Entities

- **Case and team** — A confidential matter with one owner, members, lifecycle and notice defaults.
- **Custodianship** — One account's hold in one case, with its own notice history. All active custodianships jointly determine account protection.
- **Preserved copy** — A verifiable historical file state associated with its owner and file identity.
- **Search and result set** — A repeatable query and dated evidence inventory with coverage information.
- **Item reference and review tags** — A durable link to evidence and the team's case-specific judgments.
- **Export, destination and delivery** — A time-limited production, configured recipient and history of transfer attempts.
- **Case log** — The chronological record connecting people, actions and evidence.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a two-case exercise, reviewers recover 100% of known pre-change file contents from placement through final release. The next eligible nightly cleanup leaves zero preserved copies and control accounts follow ordinary expiry throughout.
- **SC-002**: Across owner, member, guest, unrelated manager, removed member, custodian and admin trials, zero unauthorized disclosures occur and silent custodians see zero hold indicators. All reachable notified test accounts receive both channels within five minutes under normal delivery conditions.
- **SC-003**: A known 3,214-item collection returns every available match exactly once per custodian and source. Reviewers identify every deliberately incomplete custodian and distinguish current details from saved results.
- **SC-004**: For 50,000 valid selected items, every archived original matches its recorded checksum and every reference returns to the correct authorized item. No failed delivery continues retrying beyond 24 hours.
- **SC-005**: An independent reviewer can reconstruct every scripted case action from both logs and reconcile every exported item with its collection record.
- **SC-006**: In partner trials, at least three of four teams complete their primary workflow without administrator intervention after setup and rate the workflow at least four out of five for clarity.

## Assumptions

- Use **Case** in the interface and retain matter number. Ship CSV only, deferring Concordance DAT. Reminders follow elapsed calendar days even during absence. Previous notices cannot be recalled when switching to silent.
- Closed cases remain read-only indefinitely unless the owner or admin explicitly deletes them. Only closed cases may be deleted, with no automatic deletion period. Existing exports follow their separate lifetime. Closure permits historical review of saved records and existing downloads within scope, with no new live collection.
- The permissions summary governs admin access. Admins see all cases and logs and exercise governance rights. Operational work requires team membership or ownership. A former owner retains access only through another authorized role.
- Immediate protection and overlapping holds take precedence over delayed updates or cleanup on individual release. Removing a custodian ends that case's live access and blocks downloads containing that custodian. Another case's hold never extends those rights.
- Internal destinations depend on administrator-approved network boundaries. The five-minute receipt target assumes functioning notification and mail services. The partner satisfaction target is proposed for beta validation.
- Discovery depends on installed account-scoped providers. Calendar and contact evidence is live only. Preservation covers local home files only. Group folders, external storage, remote accounts, Mail, Talk, Deck, deletion policies, redaction, cross-custodian deduplication, near-duplicate detection and AI review are outside this release.
