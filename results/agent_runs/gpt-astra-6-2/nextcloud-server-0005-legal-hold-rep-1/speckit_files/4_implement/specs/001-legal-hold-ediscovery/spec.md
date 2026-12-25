<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Legal Hold and eDiscovery PRD v0.6, targeting Nextcloud 36.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a confidential case (Priority: P1)

A delegated manager opens a case and invites a paralegal and a guest account belonging to outside counsel. Membership gives counsel the authority to collect evidence for this matter.

**Why this priority**: Collection requires a named owner and a defined audience.  
**Independent test**: Open a case with two members and compare their access with that of a second manager and an instance admin.

**Acceptance scenarios**

1. **Given** the legal group has delegated authority, **when** Laura opens a case, **then** she becomes its owner and can admit both local and guest accounts.
2. **Given** another manager has no role in Laura's case, **when** they list cases or follow its direct link, **then** neither route reveals the case.
3. **Given** a guest member and an instance admin, **when** each views the case, **then** both can review evidence and only the admin of those two can change the team.

### User Story 2 - Preserve a custodian's files (Priority: P1)

Outside counsel adds five custodians and tracks their notices. In a separate HR case, an investigator silently preserves one of the same accounts.

**Why this priority**: Losing an original at the first overwrite defeats the purpose of the hold.  
**Independent test**: With known file contents, place overlapping holds, replace and delete files, empty trash and run expiry. Compare the surviving originals after each release.

**Acceptance scenarios**

1. **Given** a newly confirmed hold, **when** another session immediately replaces a file and deletes its replacement, **then** both generations are recoverable with their original bytes.
2. **Given** one notified and one silent case, **when** a custodian acknowledges the notice, **then** the notified team sees the acknowledgement and the custodian learns nothing about the silent case.
3. **Given** both holds, **when** one case closes, **then** the other still protects the account. After the final release, ordinary expiry resumes on its next run and the next nightly cleanup removes preserved copies.

### User Story 3 - Find and review evidence (Priority: P2)

A paralegal searches across custodians, opens the current original and tags responsive items. The search record shows what matched at collection time.

**Why this priority**: Reviewers need to distinguish a missing match from an incomplete collection.  
**Independent test**: Search a case with known matches across three sources and one unavailable source, then change a file and revisit its reference.

**Acceptance scenarios**

1. **Given** a date range and a name or supported content filter, **when** the search finishes, **then** matching rows are grouped by custodian and any truncation or unavailability carries a reason.
2. **Given** a result whose file changes, **when** a reviewer opens it, **then** the viewer shows current content and sharing while the result retains the earlier metadata. After deletion the reviewer can download the preserved original.
3. **Given** two cases reviewing the same item, **when** one team marks it Privileged, **then** only that case records the tag.

### User Story 4 - Produce and deliver a collection (Priority: P2)

Counsel exports responsive items to a review platform. Later a reviewer returns selected references to collect current versions.

**Why this priority**: Counsel needs verifiable originals and a way to repeat a production.  
**Independent test**: Deliver a known collection to a configured destination, reconcile its checksums and repeat collection using its load file after deleting the search results.

**Acceptance scenarios**

1. **Given** tagged results, **when** counsel exports Responsive items, **then** the ZIP includes each selected native, a matching load-file row and the case log.
2. **Given** an approved internal platform, **when** a member tests the connection and delivers an export, **then** they see the response status and delivery outcome. A temporary failure is retried within the retry window.
3. **Given** references returned by counsel, **when** a member pastes them into Export selected, **then** valid in-scope references resolve independently of the old result set. References outside the case confer no access.

### User Story 5 - Close and account for a matter (Priority: P2)

The owner ends collection and retains the record that explains how evidence reached counsel.

**Why this priority**: Closure ends preservation obligations and keeps the chain of custody reviewable.  
**Independent test**: Close a case with an outstanding notice and inspect its log, reminders and available actions.

**Acceptance scenario**

1. **Given** an open case, **when** its owner closes it, **then** each case hold ends, reminders cease, the closure date is visible and the team can inspect the read-only case and its log.

### Edge Cases

- A folder deletion preserves each affected home file. If preservation fails, the destructive operation cannot complete with the only copy lost.
- Releasing a custodian and placing a new hold before nightly cleanup must leave the newly held account protected, including during concurrent expiry or cleanup.
- Removing a member while collection or delivery is queued revokes their access immediately. Pending work must recheck case scope and authority before reading or sending evidence.
- A malformed, unavailable or out-of-scope reference must be reported without revealing another account's data. A partial collection must never be reported as complete.
- Two natives with the same export path must both survive and be individually identifiable from the load file.
- A disabled account remains searchable and protected even when it cannot acknowledge a notice.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required observable behavior |
| --- | --- |
| FR-001 | Record the case name, matter number, description, owner, open or closed status, default hold type, creation date and closure date. |
| FR-002 | Instance admins and delegated eDiscovery managers may open cases. The opener owns the case. |
| FR-003 | Owners and instance admins may add or remove any local account, including guests, transfer ownership to an eDiscovery manager, close a case or delete an eligible closed case. |
| FR-004 | Members, including guests, may manage custodians, notices, searches, review, exports and destinations for their cases. Reserve team management and case lifecycle decisions for the owner and instance admins. |
| FR-005 | Instance admins can access every case. Everyone else sees only cases they own or belong to, including case lists, logs, links, search results and downloads. Custodians may separately view and acknowledge their own notified holds. |
| FR-006 | Within an open case, authorized collectors can find any local account by display name, email or user ID, including disabled accounts, and add it as a custodian. |
| FR-007 | Apply the case default unless the collector specifies notified or silent for that custodian. Allow later changes. Preservation begins at successful placement across all sessions, independent of notice delivery. |
| FR-008 | On notified placement, immediately issue both an in-app notification and email with case name, matter number, team-authored notice and acknowledgement action. Record dispatch and acknowledgement per case. Only the addressed custodian may acknowledge. Remind every 14 days until acknowledgement and every 90 days thereafter by default. |
| FR-009 | A silent hold produces no notice, reminder or custodian-visible indicator, including tags, activity, metadata and shared or embedded views. Switching to notified issues a notice immediately. Switching to silent cancels future communications. |
| FR-010 | Preserve the prior bytes on every overwrite and the last bytes on deletion from the custodian's own home storage, regardless of who performs the operation. Normal deletion, manual single or bulk trash purge, retention rules and version cleanup cannot destroy held evidence. Pause automatic trash and version expiry for held accounts only. |
| FR-011 | Track each case hold independently. Each notified case issues its own notice. Internal retention protection and any authorized Files hold filtering must respect case visibility and silent holds. |
| FR-012 | Removal or closure releases only that case's hold. After the last active hold, remove hold restrictions, resume expiry on its next run and purge preserved copies by the next nightly cleanup. Closing freezes case records and ends collection. |
| FR-013 | A search selects all or selected case custodians, one or more installed Files, Calendars or Contacts sources, and filters using their advertised searchable properties. Support file content matching where full-text search is available. |
| FR-014 | Run searches in the background, one custodian at a time, collecting all available pages. Flag incomplete custodians with the affected source and reason if data is unavailable or truncated. |
| FR-015 | Store one row per matched item in a case result set, including custodian, source, reference and selectable properties at search time. Teams can rerun searches and delete result sets. |
| FR-016 | Use stable references of the form `<provider>:<custodian user ID>:<item ID>` across results, viewer, load files and deliveries. A reference survives result-set deletion. Every resolution checks case access, custodian scope and item ownership, including for pasted lists and preserved files. |
| FR-017 | Open `/apps/legal_hold/cases/{caseId}/items/{itemRef}` with preview where supported, all selectable and detail properties, current sharing, file versions and case review tags. Show path, owner, size, checksum and dates where applicable. |
| FR-018 | Resolve the current item for review and production. For a deleted home file, use its preserved state at deletion. Identify unavailable items explicitly. |
| FR-019 | Authorized reviewers may download the original from the viewer. |
| FR-020 | Support Responsive, Privileged, Not responsive and case-defined tags per case and item reference. |
| FR-021 | Export a result set, optionally filtered by review tag, checked rows, or up to 50,000 pasted references, one per line. Reject over-limit input before starting collection. |
| FR-022 | Package native items under `<custodian>/<path>` in a ZIP with `caselog.csv` and `loadfile.csv`. For every native record its reference, custodian, provider, packaged path, original name, size, SHA-256 of exported bytes, creation and modification dates and case review tags. |
| FR-023 | Build exports in the background, report status, keep completed packages in app-managed storage and allow authorized downloads for a configurable period, default 30 days. Expired packages cease to be available for download or delivery. |
| FR-024 | Members may configure named case-specific WebDAV, S3-compatible and Relativity destinations with endpoint and appropriate credentials (username/password, access key/secret or API token). Protect stored credentials and exclude secrets from diagnostics, logs and exports. |
| FR-025 | Allow an On-premises platform designation for approved internal review services. Instance administrators control which internal endpoints are eligible. Connection tests, uploads and redirects must respect the same destination restrictions and credential scope. |
| FR-026 | Test connection performs an authenticated check and shows HTTP status if received and up to 4 KB of safe platform response text. Report connection failures even if no response arrives. |
| FR-027 | Deliver the case export ZIP to its selected destination. Show delivery status, latest response status and bounded response message. Retry failures with increasing delays for up to 24 hours, then show terminal failure. |
| FR-028 | Ship the bundled app disabled by default in Nextcloud 36. When enabled, expose the Legal hold & eDiscovery delegated admin section. Instance admins configure delegated groups, default hold type (initially Notified), notice template, both reminder intervals and export retention, and inspect preservation usage per account. |
| FR-029 | Provide administrative listings through `occ legal-hold:cases`, `occ legal-hold:custodians <caseId>` and `occ legal-hold:held-accounts`. |
| FR-030 | Record actor (including automated actions), timestamp, action, case, subject/item and outcome in the case log and admin audit log for case and team changes, holds, notices, reminders, acknowledgements, searches, item views/downloads, tagging, export creation/download, destination changes/tests and delivery attempts. Preserve case history on closure and administrative deletion history after case deletion. |
| FR-031 | With telemetry enabled, report aggregate open cases, held accounts, preserved bytes, median search duration per provider, fraction of incomplete custodians and deliveries by destination type. With telemetry disabled, send none of these metrics. |

### Key Entities

- **Case and team** — A matter with one owner, authorized members and a lifecycle. A custodian is a separate role and gains no team membership through a hold.
- **Hold and notice** — A case's preservation obligation for one account, with hold type, placement, release, dispatch and acknowledgement history. An account remains held while any such obligation is active.
- **Preserved copy** — A recoverable file generation with custodian, file identity, original path, time, reason, byte count and checksum.
- **Search and result set** — A saved scope, source selection and filter with captured item properties and completeness by custodian. The stable reference also identifies the current original.
- **Review tag** — A case's classification of a referenced item.
- **Export, destination and delivery** — A time-limited production package, a case's named receiving platform, and the record of attempts to deliver that package.
- **Case log entry** — A chronological record associating a person or automated actor with an action and its subject.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In a collection exercise covering replacement, deletion, trash purge and expiry, reviewers recover 100% of expected held file generations byte-for-byte, including mutations immediately after placement.
- **SC-002** — Across two overlapping cases, release of the first loses zero held copies. Following final release, zero preserved copies remain after the next nightly cleanup.
- **SC-003** — In a role-based review exercise, unrelated managers see zero case records, and silent custodians receive zero signals identifying their hold. Each notified custodian can acknowledge their own notice and the team can verify the date.
- **SC-004** — For a known multi-custodian collection, reviewers can account for every expected match from complete sources and identify every incomplete custodian and reason without administrator assistance.
- **SC-005** — A production of 50,000 valid references yields 50,000 identifiable natives with verified checksums. Counsel can return from each sampled reference to the authorized original after deleting the originating result set.
- **SC-006** — In beta acceptance exercises, outside counsel can place holds and deliver a collection without an admin ticket once the case and destination access are available. An independent reviewer can reconstruct every sampled item's review, export and delivery from the records.

## Assumptions

- Use **Case** in the interface and retain **matter number** for counsel's external identifier. Ship CSV load files only in version 36. Keep reminder schedules during out-of-office periods.
- Keep closed cases read-only indefinitely unless an owner or instance admin explicitly deletes one. No automatic case deletion period is assumed. The log in each export is a snapshot through package creation.
- Hold-type changes apply prospectively. An already delivered notice cannot be recalled. Reminder timing starts at dispatch or acknowledgement and restarts after each reminder.
- Overlapping holds protect the account until the last release. Removal ends new reads for that custodian in the releasing case. Historical case records and already-built exports follow their own access and retention rules. Closure permits reading those records and downloading unexpired packages, without fresh collection.
- Stable references identify evidence, while the case supplies authorization. A case member may select any local custodian as specified in the PRD. Guest membership alone grants neither instance-wide evidence access nor authority to approve internal network destinations.
- Version 36 depends on the installed account-scoped Files, Calendars and Contacts search providers and their advertised capabilities (listed by `occ search:providers`). Calendar and contact records are searchable and exportable while available. File preservation covers owned home storage only.
- Mail, Talk, Deck, group-folder and external-storage preservation, remote federated accounts, deletion policies, redaction, cross-custodian deduplication, near-duplicate detection and AI review are outside this release.
