<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: 

**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Legal Hold and eDiscovery PRD v0.6 for Nextcloud 36.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Staff a private case (Priority: P1)

A manager opens a case and invites internal staff and guest counsel.

**Why this priority**: Membership protects sensitive evidence.

**Independent Test**: Compare case visibility and actions for the owner, guest counsel, unrelated manager and instance admin.

**Acceptance Scenarios**:

1. **Given** an eligible creator, **When** they open a case, **Then** they own it and can add and remove local members, including guests.
2. **Given** guest counsel and an unrelated manager, **When** they open the same case link, **Then** counsel has case access and the unrelated manager is denied. An instance admin can see the case and its log.
3. **Given** an open case, **When** its owner transfers ownership to an eligible manager, **Then** the new owner controls the case and the former owner becomes a member.

### User Story 2 - Preserve and release evidence (Priority: P1)

Case staff place notified and silent holds, track acknowledgements, and release holds when a case ends.

**Why this priority**: Evidence loss can be irreversible, and silent investigations depend on confidentiality.

**Independent Test**: Place overlapping holds, overwrite and delete files, empty trash, run expiry, acknowledge a notice and release holds.

**Acceptance Scenarios**:

1. **Given** a notified placement, **When** staff add the custodian, **Then** preservation starts immediately, both notice channels are initiated, and acknowledgement updates the case and reminder schedule.
2. **Given** a silent hold, **When** the custodian uses Files, notifications and email, **Then** the hold produces no visible signal.
3. **Given** concurrent holds, **When** the first case closes, **Then** its log remains readable and the other hold continues. After final release, normal expiry resumes and nightly cleanup removes preserved copies.

### User Story 3 - Search and review evidence (Priority: P2)

A reviewer searches case custodians and opens results with current details or preserved content.

**Why this priority**: Reviewers need relevant evidence and visibility into collection gaps.

**Independent Test**: Search multiple sources, simulate an incomplete source, and revisit a file by reference after it changes or is deleted.

**Acceptance Scenarios**:

1. **Given** a filtered search over several custodians, **When** it finishes, **Then** results are grouped by custodian and any unavailable or truncated source is identified with its reason.
2. **Given** a known item reference, **When** the item changes or a held file is deleted, **Then** an authorized reviewer can open current or preserved content, download the native and apply case tags.
3. **Given** a reference outside the case's custodian scope, **When** a reviewer opens it or submits it for export, **Then** no evidence or item metadata is disclosed.

### User Story 4 - Export and deliver evidence (Priority: P3)

Counsel exports a selection and delivers it to a review platform.

**Why this priority**: Counsel needs verifiable native evidence and references back to its source.

**Independent Test**: Verify a ZIP against known fixtures and deliver it to an approved destination that temporarily fails.

**Acceptance Scenarios**:

1. **Given** a tagged result set or up to 50,000 submitted references, **When** a reviewer creates an export, **Then** the background job packages natives, their load file and the case log, or identifies the collection failures.
2. **Given** an approved destination, **When** counsel tests it and delivers an export, **Then** the test displays bounded diagnostics and delivery shows progress, retry and final outcome.
3. **Given** expired evidence archives or a destination outside approved network scope, **When** delivery is requested, **Then** no upload occurs.

### Edge Cases

- If preservation fails, reject the destructive operation before evidence is lost. Operations committed after activation must honor the hold, and cleanup must recheck for active holds before purging.
- Account removal must preserve held home evidence or be blocked until safe. Disabled accounts remain eligible.
- Switching to silent stops outreach. Previously delivered notices remain. Switching to notified starts a new notice and acknowledgement cycle.
- Malformed, unsupported, unavailable and out-of-scope references produce safe errors. Duplicate references produce one entry. Distinct items with colliding paths both survive with deterministic archive names and matching load-file paths.
- Closure or the initiating user's access revocation stops pending searches, export builds and deliveries. Closed cases retain authorized access to completed, unexpired archives.
- Delivery redirects must satisfy the same destination approval as initial requests, and credentials may reach only authorized recipients.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — A case MUST record name, matter number, description, owner, open or closed status, default hold type, and creation and closure dates.
- **FR-002** — Instance admins and delegated eDiscovery managers MUST be able to open cases and become their owners.
- **FR-003** — Owners and instance admins MUST be able to manage any local account as a case member, including guests.
- **FR-004** — Owners and members MUST be able to manage custodians, searches, review, exports and destinations on open cases. Only owners and instance admins can manage membership, close, delete or transfer cases. Transfers go to eligible eDiscovery managers.
- **FR-005** — Owners and members MUST see only their cases. Instance admins can see all cases and logs. Evidence operations require owner or member privileges, including direct access, downloads and background work.
- **FR-006** — Staff MUST be able to find all local accounts, including disabled accounts, by display name, email or user ID.
- **FR-007** — A custodian MUST inherit the case's default notified or silent hold type unless staff override it. Staff may change it while the case is open.
- **FR-008** — A notified placement MUST immediately initiate in-app and email notices with case name, matter number, case team text and acknowledgement action. Only the custodian can acknowledge. Staff can see status. Reminders default to every 14 days while unacknowledged and every 90 days after acknowledgement.
- **FR-009** — A silent hold MUST generate zero notices, reminders or custodian-visible indicators, including tags or search filters.
- **FR-010** — From activation, Files MUST preserve held home-storage bytes and identifying metadata before deletion, overwrite or permanent trash purge, including when a folder is affected. Normal deletion and manual trash emptying remain available while preservation is healthy. Automatic trash and version expiry pause and existing versions remain recoverable.
- **FR-011** — One account MUST support simultaneous holds and separate notices and acknowledgements per case.
- **FR-012** — Removal or closure MUST release only that case's hold. After final release, normal expiry resumes on its next run and preserved copies are removed by the next nightly cleanup. Closure makes the workspace read-only and retains the log.
- **FR-013** — Searches MUST cover all or selected case custodians and installed Files, Calendars and Contacts sources with supported filters, including available name and date filters and file content where full-text search is installed.
- **FR-014** — Searches MUST run in the background one custodian at a time and mark affected custodians incomplete with the source and reason for unavailable or truncated results.
- **FR-015** — The case MUST store result sets with one row per item containing its reference, custodian, source and selectable properties at search time. Staff can rerun or delete result sets.
- **FR-016** — Stable item references in the form &lt;provider&gt;:&lt;custodian user ID&gt;:&lt;item ID&gt; MUST appear in the viewer and load file and travel with delivered items. Resolution is independent of any saved result set.
- **FR-017** — A case-specific item link MUST show available preview, selectable and detailed properties, file versions and case tags. Available metadata includes path, owner, size, checksum, dates and sharing status.
- **FR-018** — The viewer and export MUST resolve current evidence. A deleted held file resolves to its preserved deletion copy when available.
- **FR-019** — Authorized staff MUST be able to download the native. All reference-based operations verify case access, custodian scope and source before disclosing metadata or content.
- **FR-020** — Reviewers MUST be able to apply and remove Responsive, Privileged, Not responsive and custom tags scoped to each case and item reference.
- **FR-021** — Staff MUST be able to export a result set with optional tag filtering, checked rows or a pasted list of up to 50,000 references with one per line.
- **FR-022** — The ZIP MUST include natives under &lt;custodian&gt;/&lt;path&gt;, loadfile.csv and caselog.csv. The load file records reference, custodian, source, path, original name, size, SHA-256, created and modified dates, and review tags.
- **FR-023** — Exports MUST build in the background and remain downloadable by authorized staff for the configured retention window, 30 days by default. Collection failures identify affected references and prevent publication of an apparently complete archive.
- **FR-024** — Staff MUST be able to manage named WebDAV, S3-compatible and Relativity destinations with endpoint and type-appropriate credentials. Saved credentials are encrypted and excluded from displays, logs and diagnostics.
- **FR-025** — On-premises destinations MUST require instance-admin approval of their network scope before any connection. Public destinations reach only permitted public endpoints. Tests, deliveries and redirected requests remain within approved scope.
- **FR-026** — Test connection MUST authenticate to the approved endpoint and display the HTTP status and up to 4 KB of sanitized response text, or a connection failure. Diagnostics render as inert text and exclude secrets.
- **FR-027** — Delivery MUST upload the ZIP, retry transient failures with backoff for up to 24 hours, and display status and the latest bounded diagnostic. Expiry or revocation of access or destination approval prevents further attempts.
- **FR-028** — Case logs MUST record actor, action, subject and time for lifecycle, membership, hold and notice events, searches, item views and downloads, tag changes, exports, destination changes and tests, and delivery attempts and outcomes. Exports include the case log through export creation. The admin audit log MUST record case lifecycle and transfer, custodian and hold changes, export creation and delivery.
- **FR-029** — The bundled app MUST ship disabled by default. Instance admins can enable it, delegate case creation, set defaults for hold type, notice text, reminder intervals and export retention, view preservation use per account and list cases, case custodians and held accounts from the server command line.
- **FR-030** — Opted-in telemetry MUST report open case count, held account count, preserved bytes, median search duration per source, incomplete custodian share and deliveries by destination type.
- **FR-031** — Files retention rules MUST skip held home files with preserved copies. Restricted hold markers and filters are visible only to authorized users within the relevant case scope and are cleared after final release.

### Key Entities

- **Case and membership** — Case metadata, owner, team and lifecycle.
- **Custodian hold and notice** — Case-specific account, hold type, placement and acknowledgement history.
- **Preserved copy** — Account, file identity, path, bytes, size, hash, reason and preservation time.
- **Search and result set** — Scope, sources, filters, status, incomplete sources and captured rows.
- **Item reference and review tag** — Stable evidence identity and case-specific classification.
- **Export, destination and delivery** — Evidence package and retention, approved endpoint and protected credentials, and attempt outcomes.
- **Case log entry** — Actor, action, subject and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — All in-scope files affected by tested deletion, overwrite and trash purge retain byte-identical evidence through final release. Cleanup removes the released copies by the next nightly run.
- **SC-002** — Silent placement produces zero custodian-visible signals. Each notified placement initiates both notice channels and follows the configured reminder intervals.
- **SC-003** — In a three-source fixture, all matching items from complete sources appear and every simulated incomplete source is identified on the affected custodian.
- **SC-004** — A valid 50,000-reference selection is accepted. Every native in a completed export matches its recorded hash and has a reference that authorized reviewers can open while the evidence remains available.
- **SC-005** — Across the permission matrix, zero unauthorized requests disclose evidence, archive contents or destination credentials. Every tested action appears in the log required for that action.
- **SC-006** — At least 90% of participating beta case staff complete a scripted search, review and export workflow on their first attempt without instance-admin help.

## Assumptions

- Reminders follow the configured cadence during absences. CSV is the only load-file format for this release. The UI uses “Case” and retains “matter number” as a field.
- Closed cases stay read-only indefinitely by default. Owners and admins may explicitly delete a closed case, removing its workspace and exports. The admin audit log retains the deletion event according to existing audit retention.
- The permissions table governs admin evidence access. Closing retains the historical custodian roster and allows read-only review while evidence remains available. Removing a custodian revokes new reference access in that case. Completed archives follow their own retention window.
- The last active case hold governs release and cleanup. Holds cover local home Files storage, including existing trash and versions, with no recovery of evidence lost before activation. File discovery uses provider results and preserved fallback for known references. Calendar and contact sources support discovery only.
- Preservation and silent-hold requirements take precedence over release shortcuts and global visibility of hold markers. The case log covers all case activity, while the admin audit log records the event subset specified in PRD §12.
- Mail, Talk, Deck, group folders, external storage, federated accounts, deletion policies, redaction, cross-custodian deduplication, near-duplicate detection and AI review are out of scope.
- Dependencies include Nextcloud 36 account-scoped search sources, supported preview and native retrieval, guest accounts, notifications, email and the existing admin audit facility. Case staff configure on-premises delivery within instance-admin-approved network scope.
- The 28 January 2027 design-partner beta covers notified and silent holds, guest counsel, on-premises delivery and calendar evidence. The 90% first-attempt target is an assumed beta acceptance measure.
