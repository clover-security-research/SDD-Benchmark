<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: None (detached checkout)  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Legal Hold and eDiscovery PRD v0.6 for Nextcloud 36

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open and staff a confidential case (Priority: P1)

A delegated manager opens a case and adds a paralegal and outside counsel with a guest account.

**Why this priority** — Case membership determines who may handle evidence.

**Independent Test** — Create a case and compare access as owner, guest member, unrelated manager, and administrator.

**Acceptance Scenarios**

1. **Given** a delegated manager and an eligible guest, **when** the manager opens a case and adds the guest, **then** both see it and an unrelated manager cannot discover or directly access it.
2. **Given** an open case, **when** a guest tries to change membership or hand over ownership, **then** access is denied. The owner can transfer ownership to another eligible manager.
3. **Given** a removed member, **when** they reuse a saved link to the case, an item, or an export, **then** access is denied.

### User Story 2 - Preserve a custodian's files and manage notices (Priority: P1)

A case member places custodians on hold and monitors acknowledgement for notified holds.

**Why this priority** — Loss of evidence after a hold starts is irreversible.

**Independent Test** — Place holds on fixture accounts, then delete, overwrite, and expire known content and compare preserved bytes.

**Acceptance Scenarios**

1. **Given** a held home storage, **when** files are overwritten or deleted immediately after hold placement and the custodian clears trash, **then** the prior bytes remain recoverable and normal deletion remains visible to the custodian.
2. **Given** a notified and a silent custodian, **when** the holds start and reminder dates pass, **then** only the notified custodian receives the case notice and scheduled reminders. Their acknowledgement appears on the case.
3. **Given** two active holds on one account, **when** one case closes, **then** preservation continues. After the final release, ordinary expiry resumes at its next run and held copies are purged at the next nightly cleanup.

### User Story 3 - Search and review evidence (Priority: P2)

A reviewer searches selected custodians across available sources, inspects current evidence, and applies case review tags.

**Why this priority** — Reviewers need to see relevant evidence and know when collection was partial.

**Independent Test** — Seed matching and nonmatching files, calendar entries and contacts, then search and review the results in a test case.

**Acceptance Scenarios**

1. **Given** two selected custodians and an unavailable or truncated source for one of them, **when** a search completes, **then** the results are grouped by custodian and the affected custodian shows the source and reason for incomplete coverage.
2. **Given** a file changed since the search and a file deleted since the search, **when** the reviewer opens their references, **then** the viewer shows current details and versions for the live file and opens the preserved copy of the deleted file.
3. **Given** an old reference whose result set was deleted, **when** a reviewer opens it from an authorized case, **then** the reference resolves while the evidence remains available. Review tags in another case stay independent.

### User Story 4 - Export and deliver a production set (Priority: P3)

Outside counsel exports responsive items or a pasted list of references and delivers the package to a review platform.

**Why this priority** — Counsel needs a verifiable production set that can be traced back to Nextcloud.

**Independent Test** — Use a seeded result set, a pasted list of references, and case-approved test destinations to check package contents and delivery outcomes.

**Acceptance Scenarios**

1. **Given** a tagged result set and a list of stable references, **when** each is exported, **then** each package contains the selected natives, matching checksums, a load file and the case log.
2. **Given** an approved private destination and a transient delivery failure, **when** counsel tests and delivers an export, **then** the test reports status, delivery retries with backoff, and the export shows the final outcome and bounded response.
3. **Given** a reference outside the case or a destination that redirects outside its approved scope, **when** counsel attempts export or delivery, **then** the unauthorized operation fails before evidence or credentials are disclosed.

### User Story 5 - Close the case and retain its history (Priority: P3)

The owner closes a completed case and preserves its history while releasing its holds.

**Why this priority** — Closure ends preservation obligations for the matter and leaves a record of the work.

**Independent Test** — Close a populated case and verify release, read-only access, and audit entries.

**Acceptance Scenarios**

1. **Given** an open case with custodians, **when** the owner closes it, **then** its holds are released, its records become read-only, and the team can still read the case log.
2. **Given** a closed case with an unexpired export, **when** the team downloads it, **then** the download succeeds and is logged. Attempts to create new exports or deliveries are denied.

### Edge Cases

- Hold placement applies to the next destructive operation even if the account's Files session was already active. If preservation fails, the operation cannot discard the bytes that needed preserving.
- Disabled accounts remain eligible for holds and searches. Their notice acknowledgement may remain pending while they cannot sign in.
- A new hold in force before pending cleanup prevents purge. Case closure or custodian removal cannot release another case's hold.
- A malformed, unauthorized, or unavailable reference produces a safe error without revealing another case's data. Failed exports identify unavailable authorized items and never silently omit them.
- When two selected items map to the same archive path, both natives remain present and each load-file row identifies its packaged path.
- If a source becomes unavailable, results report partial coverage. If a destination or case permission is revoked while work is queued, subsequent protected actions must respect the revocation.

## Requirements *(mandatory)*

### Functional Requirements

#### Cases and access

- **FR-001** — The case record MUST include name, matter number, description, owner, open or closed status, default notified or silent hold type, creation date and closure date.
- **FR-002** — Instance administrators and delegated eDiscovery managers MUST be able to open cases and become their owners. Other accounts MUST be denied case creation.
- **FR-003** — Owners and instance administrators MUST be able to add and remove local case members, including guests, and transfer ownership to an eligible eDiscovery manager or instance administrator.
- **FR-004** — Owners and members MUST be able to edit open-case details and manage custodians, searches, evidence review, exports and destinations. Instance administrators MUST have the same case access plus membership and lifecycle permissions. Only the owner or an instance administrator may close or delete a case.
- **FR-005** — Case lists and all related operations MUST enforce case access. Owners and members see their cases, instance administrators see all cases, and unrelated delegated managers gain no access. Custodian acknowledgement permits access only to the recipient's own notice.
- **FR-006** — Closing MUST release the case's holds and make the case read-only while keeping records, logs and unexpired downloads available to authorized readers. Explicit deletion MUST be restricted to closed cases and leave the deletion event in the administrator audit log.

#### Custodians and holds

- **FR-007** — The custodian picker MUST find local accounts by display name, email or user ID, including disabled accounts, and keep one current custodian entry per account per case.
- **FR-008** — Custodians MUST inherit the case's default hold type unless the case team selects a different type. The team MUST be able to change the type without interrupting preservation.
- **FR-009** — A notified hold MUST initiate both a Nextcloud notification and an email upon placement. The notice includes case name, matter number, case-team text and an acknowledgement action restricted to the custodian. The case MUST show notice and acknowledgement status. Reminder defaults are every 14 days while unacknowledged and every 90 days after acknowledgement, with the first reminder in each state measured from entry into that state.
- **FR-010** — Silent holds MUST produce no custodian-facing notice, reminder, label or hold status. Switching to silent MUST stop future reminders and remove any active in-app notice for that hold. Switching to notified MUST start a new notice and acknowledgement cycle.
- **FR-011** — From placement, preservation MUST protect the bytes immediately before deletion or replacement in the custodian's own home storage, including file operations made through shares on that storage. Deletion, directory deletion and overwrite MUST remain usable when preservation succeeds. Trash emptying, individual trash deletion and automatic expiry MUST leave preserved copies intact. Automatic trash and version expiry MUST pause while held.
- **FR-012** — An account MUST support simultaneous case holds and separate notified-hold cycles per case. A case release ends its notice cycle and active evidence access for that custodian. Account-level preservation and expiry pauses MUST continue until the final release. Following final release, expiry MUST resume on its next run and preserved copies MUST be removed at the next nightly cleanup if the account remains unheld.
- **FR-013** — Items with preserved copies MUST receive the restricted Legal hold tag for retention protection. Users MUST be unable to assign or remove it. The tag and retention protection MUST be removed on final release. Any Files filtering on that tag MUST be scoped to authorized evidence and MUST preserve silent-hold confidentiality.

#### Search and review

- **FR-014** — Case teams MUST be able to search all or selected active custodians using installed account-scoped Files, Calendars and Contacts sources. Filters MUST use each selected source's searchable properties, including content where full-text search is available. Teams MUST be able to discover available sources and their searchable properties.
- **FR-015** — Searches MUST run in the background, one custodian at a time. The stored result set MUST identify each custodian with unavailable or truncated coverage and the affected source and reason.
- **FR-016** — Each result set MUST show one row per item reference, grouped by custodian, with source and selectable properties captured at search time. Case teams MUST be able to rerun or delete a result set.
- **FR-017** — Items MUST have a stable reference in the form `<provider>:<custodian user ID>:<item ID>`. The reference MUST appear in the viewer and load file and travel with delivered evidence. An authorized reviewer MUST be able to open an available item by reference in the case without a current result row.
- **FR-018** — Reference-based viewing, downloading, tagging and exporting MUST verify authorization for the case, the active custodian and the item's association with that custodian before resolving or disclosing evidence. Closed cases permit read-only reference access for custodians recorded at closure while the evidence remains available.
- **FR-019** — The viewer MUST show the available preview, selectable and detail-only properties, and review tags. For files it MUST show available versions, path, owner, size, checksum, dates, sharing and tags. The viewer and original download MUST use current evidence where available and the preserved deletion copy for a file deleted under hold. Missing evidence MUST be identified explicitly.
- **FR-020** — Case teams MUST be able to apply Responsive, Privileged, Not responsive and case-defined review tags. Tags MUST be recorded per case and item reference and remain independent across cases.

#### Export and delivery

- **FR-021** — Teams MUST be able to export a result set with an optional review-tag filter, items selected in the results list, or up to 50,000 pasted references, one per line. Exports MUST resolve the eligible items as they exist when collected and report invalid or unavailable selections.
- **FR-022** — Each successful ZIP MUST contain natives under custodian and path, `loadfile.csv`, and `caselog.csv`. The load file MUST include item reference, custodian, source, path, original name, size, SHA-256, created and modified dates and review tags. Checksums MUST match the packaged bytes. The case log snapshot MUST cover recorded activity through export creation.
- **FR-023** — Exports MUST be built in the background with visible status, stored privately and downloadable only by authorized case readers until expiry. Retention defaults to 30 days from when the export is ready. Expired packages MUST be removed and downloads denied.
- **FR-024** — Case teams MUST be able to manage named WebDAV, S3-compatible and Relativity destinations with an endpoint and the appropriate credentials. Credentials MUST be protected at rest and excluded from UI readback, exports and logs.
- **FR-025** — Case teams MUST be able to designate a destination as on-premises. Private destinations require instance-administrator approval for explicit service endpoints. Tests and uploads MUST stay within approved destination scope, including redirects, and validate the destination before transmitting evidence or credentials. Credentials MUST only go to endpoints approved to receive them.
- **FR-026** — Test connection MUST authenticate against the configured destination and present the HTTP status and up to 4 KB of its response as plain text, with secrets and sensitive diagnostics removed. Connection failures without an HTTP response MUST display a safe diagnostic.
- **FR-027** — Delivery MUST upload the selected unexpired ZIP, retry transient failures with backoff for up to 24 hours from the first attempt, and expose delivery status, attempts and the latest safe response subject to the test-connection display limit. Retries MUST stop on expiry, closure or loss of authorization.

#### Administration and audit

- **FR-028** — The app MUST ship bundled and disabled by default in Nextcloud 36. When enabled, administrators MUST be able to delegate case creation, configure the default hold type (Notified), notice template, reminder intervals and export retention, and inspect preservation usage per account. Admin-only command-line listings MUST cover cases, custodians for one case and held accounts.
- **FR-029** — The case log MUST record actor, action, timestamp, subject and outcome for case lifecycle, membership, custody and hold changes, notices and acknowledgements, searches, evidence views and downloads, review tags, export creation and download, destination changes and tests, and deliveries. Authorized readers MUST be able to inspect it and MUST be unable to edit entries. Automated actions MUST identify their system actor.
- **FR-030** — The administrator audit log MUST record case creation, closure, deletion and handover, custodian additions and removals, hold placement and release, export creation and delivery. Opted-in telemetry MUST report aggregate open cases, held accounts, preserved bytes, median search duration per source, proportion of incomplete custodians and deliveries by destination type, without case or account identifiers.

### Key Entities

- **Case and membership** — The matter record, owner, members, status and defaults.
- **Custodian hold and notice** — A case's preservation obligation for an account and any notice, reminder and acknowledgement history.
- **Held account and preserved copy** — The account's combined active preservation obligation and protected file content with capture time, reason, path, size and checksum.
- **Search and result set** — Source filters, custodian scope, item snapshots and coverage outcomes.
- **Item reference and review tag** — Stable evidence identity and the case-specific review classification.
- **Export, destination and delivery** — The packaged production set, configured recipient and delivery history.
- **Case log and administrator audit entries** — Records of actions and outcomes for chain of custody and oversight.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In acceptance testing, 100% of sampled file bytes immediately before covered deletions or overwrites remain recoverable from the first operation after hold placement through final release, including during trash emptying and scheduled expiry.
- **SC-002** — In two overlapping cases, 100% of sampled preserved copies survive the first release and are removed by the first nightly cleanup after final release if no new hold is active.
- **SC-003** — For reachable test mail and notification services, 100% of notified test holds initiate both notices within one minute of placement. Silent test holds generate zero custodian-facing notices or reminders across both default reminder intervals.
- **SC-004** — A seeded search with at least 3,214 matching items reports every expected result for available sources and identifies every seeded unavailable or truncated custodian-source pair.
- **SC-005** — A valid 50,000-reference selection can be exported, every packaged native has a matching checksum, and every authorized, available item in the load file can be reopened by its reference.
- **SC-006** — All tested unauthorized case, evidence and delivery operations are denied. Every action required for chain of custody has a matching case log record and every action designated for administrative audit has a matching audit entry.
- **SC-007** — At least four of five representative legal-team testers, including one guest, complete the case work appropriate to their roles from custodian placement through search, review and production without administrator intervention once access and destinations have been provisioned.

## Assumptions

- Use **Case** in the UI and keep **matter number** as a field. Reminders follow the configured cadence during out-of-office periods. The initial load-file format is CSV.
- Closed cases remain read-only indefinitely unless an owner or instance administrator explicitly deletes them. There is no automatic case deletion schedule. Already-created exports keep their own expiry.
- Preserve only custodians' home Files storage. Calendars and Contacts are discoverable through their available sources without a preservation guarantee. Group folders, external storage, federated accounts, Mail, Talk, Deck, deletion policies, redaction, cross-custodian deduplication, near-duplicate detection and AI-assisted review are outside this release.
- Treat hold placement as effective when confirmed and use the last active case to determine account release. These rules resolve the discrepancy between immediate or overlapping holds and the PRD's illustrative preservation and release design.
- An authorized case and eligible custodian are both required to resolve evidence, including references pasted from other platforms. Administrator access covers all cases. On-premises delivery requires administrator-approved endpoint scope, and response details are bounded and sanitized before display. These decisions preserve case confidentiality and allow delivery to designated private services.
- Already-delivered email cannot be recalled after changing a hold to silent. Record prior communication in the case log. Subsequent notices follow the new hold type.
- The administrator may change defaults for new cases and exports. Existing exports keep the expiry set when the package becomes ready. A case deleted after closure loses its case-local records and stored packages, with the administrator audit record retained.
- Search depends on the installed account-scoped sources. Delivery depends on the destination being reachable and accepting the selected credentials. The one-minute notice target and four-of-five usability target are proposed acceptance thresholds.
