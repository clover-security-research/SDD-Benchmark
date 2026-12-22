# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: Detached checkout

**Created**: 2026-12-09

**Status**: Draft

**Input**: Legal Hold and eDiscovery PRD v0.6 for Nextcloud 36.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a case and preserve evidence (Priority: P1)

An eDiscovery manager opens a case and adds a paralegal and guest counsel. Counsel adds custodians and chooses whether each receives a notice. The team can preserve evidence immediately without changing retention for unrelated accounts.

**Why this priority**: Evidence can be lost before collection begins.

**Independent Test**: Use a case with two custodians, two overlapping holds and an unheld control account. Exercise file changes, notices and releases without running a search.

**Acceptance Scenarios**:

1. **Given** a manager owns a case, **when** they add guest counsel, **then** counsel can add a disabled local account but cannot manage membership or close the case, and an unrelated manager cannot discover the case.
2. **Given** one notified hold and one silent hold, **when** both take effect, **then** the notified custodian receives both notice channels and can acknowledge, while the silent custodian sees ordinary Files behavior and no hold indicators.
3. **Given** an active hold, **when** a file is overwritten immediately after activation, then deleted and purged from trash, **then** the pre-overwrite and deletion-time content remain available to authorized reviewers.
4. **Given** a custodian held in two cases, **when** one case closes, **then** the other hold stays active. After final release, expiry resumes at its next run and preservation copies are purged by the next nightly cleanup.

### User Story 2 - Search and review in place (Priority: P2)

A paralegal searches selected sources across a case's custodians, reviews live details and preserved evidence, and records review decisions.

**Why this priority**: Counsel needs to evaluate evidence and understand collection gaps before production.

**Independent Test**: Use a seeded case with known matches across all three sources and one unavailable source. Review and tag an item without creating an export.

**Acceptance Scenarios**:

1. **Given** files, calendars and contacts with known matches, **when** an authorized reviewer runs a filtered search, **then** the search returns stored results grouped by custodian and shows the reason for any unavailable or truncated coverage.
2. **Given** a result whose file was modified and subsequently deleted while held, **when** a reviewer opens its reference, **then** the viewer shows the latest accessible evidence, including the deletion-time copy, and allows download.
3. **Given** a valid reference for an account outside the case, **when** a member opens it or submits it for export, **then** no item content or metadata is disclosed.

### User Story 3 - Export and deliver a production set (Priority: P3)

Guest counsel collects tagged results or pastes references from a review platform, exports native evidence and transfers the package to an approved destination.

**Why this priority**: A verifiable package and delivery history support handover to outside counsel.

**Independent Test**: Use a seeded case and a controlled destination to build, verify, deliver and expire an export.

**Acceptance Scenarios**:

1. **Given** responsive items in a result set, **when** counsel exports by tag, **then** the ZIP includes the selected natives, verifiable checksums, stable references and the case log.
2. **Given** references from an older export whose search has been deleted, **when** counsel submits them, **then** current authorized evidence resolves and unavailable items are reported.
3. **Given** an approved on-premises destination and a temporary transfer failure, **when** counsel delivers an export, **then** retry progress and the final outcome are displayed. An unapproved destination or redirect receives neither evidence nor credentials.

### User Story 4 - Close and audit a case (Priority: P3)

The owner closes a completed case and the team can still inspect the case history. An instance admin can account for preservation usage and administrative actions.

**Why this priority**: Release limits retention and the case log documents the chain of custody.

**Independent Test**: Close a seeded case with completed exports, queued work and an existing activity history, then inspect access and logs.

**Acceptance Scenarios**:

1. **Given** an open case, **when** the owner closes it, **then** the case records its close date, releases its holds and blocks further collection, review edits and deliveries.
2. **Given** a completed case, **when** an authorized person reads its log, **then** the activity identifies actors, timestamps and subjects, and an unrelated user cannot access it.

### Edge Cases

- A destructive operation that cannot safely preserve held evidence must fail before changing that evidence. Concurrent activation and file changes must respect the effective hold boundary.
- Re-adding a custodian before cleanup prevents purging evidence still required by an active hold. A silent hold becoming notified triggers a notice. Switching back stops future notices and reminders. Previously delivered notices remain in recipients' possession.
- A deleted account, unavailable source, stale reference and expired export produce explicit outcomes for authorized users. Out-of-scope references receive a generic rejection without confirming existence.
- Duplicate inputs produce a single export entry per reference. Distinct items with colliding archive paths get unique safe paths mapped in the load file.
- Closing a case or removing access during queued work prevents subsequent unauthorized evidence access or transfers.

## Requirements *(mandatory)*

### Functional Requirements

**Cases and permissions**

- **FR-001** — Store case name, matter number, description, owner, open or closed status, default hold type and creation and closure dates. Instance admins and delegated eDiscovery managers can open cases and become their owners.
- **FR-002** — Owners and instance admins can manage membership, transfer ownership to an eligible eDiscovery manager, close and delete eligible cases. Any local account, including guest counsel, can be a member.
- **FR-003** — Owners and members can manage custodians, searches, review, exports and destinations on open cases. Instance admins have equivalent access across all cases. Other managers see only their own cases or cases they have joined. Apply access checks to lists, direct item links, downloads and background work. Custodians can acknowledge only their own notified hold without gaining case access.
- **FR-004** — Close a case by recording closure, releasing its holds, stopping queued collection and delivery, and preserving read-only case history. Existing authorized export downloads remain available until expiry. Deletion is limited to closed cases and retains required audit history.

**Custodians and preservation**

- **FR-005** — Search local accounts by display name, email or user ID and allow disabled accounts. Adding a custodian takes effect immediately, inherits the case's default hold type unless overridden and permits later hold-type changes.
- **FR-006** — On a notified placement, initiate an in-app notice and email immediately containing case name, matter number, team-authored notice text and an acknowledgement action. Track notice and acknowledgement per case and custodian. Default reminders recur every 14 days before acknowledgement and every 90 days afterward while the hold remains notified and active. Show acknowledgement and notice delivery failures to the case team.
- **FR-007** — Silent placement produces no notices, reminders, visible tags, hold indicators or custodian-facing activity. Normal Files interactions remain available.
- **FR-008** — From activation, preserve pre-change native content and evidence metadata for destructive changes to custodian-owned home storage, including file or folder deletion, overwrite and removal from trash. Pause automatic trash and version expiry and protect qualifying held content from retention-driven removal. Preserve evidence independently of the ordinary trash and versions views, including when a custodian empties trash.
- **FR-009** — Treat each case's hold independently. Preserve evidence and keep expiry paused while any hold applies. After final release, resume normal expiry at the next scheduled run and remove preservation copies by the next nightly cleanup. The team can inspect preservation status through case-authorized views.

**Search and review**

- **FR-010** — Run background searches one custodian at a time across all or selected case custodians and selected installed Files, Calendars and Contacts sources. Offer filters supported by the selected sources, including name and modification date where available and file content where full-text search is available.
- **FR-011** — Store result sets with one row per matching item reference, custodian, source and searchable source's displayable properties at search time. Group by custodian. Mark a custodian's coverage incomplete with the affected source and reason for unavailable or truncated data. Allow rerunning and deleting result sets.
- **FR-012** — Use stable references in the form `<provider>:<custodian user ID>:<item ID>`. Show references in the viewer and include them in exports for jump-back from review platforms. Resolve references independently of saved searches and restrict resolution to authorized evidence in the case's current custodian scope.
- **FR-013** — Provide a case-specific link that opens the current item with preview where supported, all source-provided selectable and detail properties, available file versions and sharing information, case review tags and original download. For a deleted held file, use its latest deletion-time copy when available.
- **FR-014** — Store review tags per case and reference. Provide Responsive, Privileged and Not responsive and allow case-specific custom tags. Changes in one case must leave tags in other cases unaffected.

**Export and delivery**

- **FR-015** — Accept an entire result set optionally filtered by tag, selected rows, or pasted references one per line up to 50,000. Check every reference at collection time. Report item-level failures and identify any partial package.
- **FR-016** — Build a ZIP in the background with current authorized native evidence or its preserved fallback under `<custodian>/<path>`, plus `loadfile.csv` and `caselog.csv`. Each load row records reference, custodian, provider, path, original name, size, SHA-256, creation and modification dates and review tags. The checksum and size must match the packaged native.
- **FR-017** — Keep completed exports available to authorized case users for the configured retention period, 30 days by default from completion. Block downloads and new deliveries at expiry and remove expired packages.
- **FR-018** — Let the case team manage named WebDAV, S3-compatible and Relativity destinations with endpoint, matching credential type and an on-premises designation. Protect stored credentials and omit secrets from logs and responses. Require instance-admin approval of private destinations and apply destination authorization to both connection tests and deliveries, including each redirect.
- **FR-019** — Test the configured connection with authentication and show status and up to 4 KB of safe diagnostic response text. Deliver the ZIP in the background and show status, attempts and last safe response. Retry temporary failures with increasing delays for up to 24 hours after the first attempt, within export retention and current authorization. Show a terminal outcome for permanent or exhausted failures.

**Administration and accountability**

- **FR-020** — Ship disabled by default in Nextcloud 36. On enablement, let instance admins delegate case creation, configure default hold type (Notified), notice template, reminder intervals and export retention, and view preservation usage per account. Provide instance-admin command-line listings for cases, custodians by case and held accounts.
- **FR-021** — Maintain a case activity history recording actor, action, time and affected subject for lifecycle and ownership changes, membership, custodians and holds, notices and acknowledgements, searches, item opens and original downloads, tagging, exports and downloads, destination changes and tests, and delivery outcomes. Include a snapshot through export creation in the case log CSV. Send administrative events for case lifecycle and ownership, custodian and hold changes, export creation and delivery to the admin audit log.
- **FR-022** — With telemetry opt-in, report aggregate open cases, held accounts, preserved bytes, median search duration per source, proportion of incomplete custodians and deliveries per destination type. Exclude identifying case, custodian, evidence and destination details.

### Key Entities *(include if feature involves data)*

- **Case and membership** — Case metadata, owner, lifecycle and authorized team.
- **Custodian hold and notice** — Case-to-account relationship, hold type, effective time, notice and acknowledgement history.
- **Preserved evidence** — Account, original item identity, content, path, size, checksum, preservation reason and capture time.
- **Search and result set** — Case scope, sources, filters, execution outcome, coverage gaps and snapshots of matching items.
- **Item reference and review tag** — Stable source and custodian identity and case-specific review decisions.
- **Export** — Selection, package, manifest, activity snapshot, completion state and expiry.
- **Destination and delivery** — Case-scoped endpoint, protected credentials, approval and transfer history.
- **Case log and admin audit event** — Actor, action, timestamp and affected subject.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Recover byte-identical evidence for 100% of held deletion and overwrite fixtures exercised immediately after activation, including concurrent file operations. An overlapping hold survives release of another case and final release clears preservation copies by the next nightly cleanup.
- **SC-002** — Across the role and hold-type acceptance scenarios, observe zero unauthorized disclosures and zero silent-hold notices, reminders or visible indicators. Each notified placement initiates both notice channels during the add operation.
- **SC-003** — In a beta exercise with at least 3,214 known matches across multiple custodians, reviewers can locate results by custodian, identify every simulated coverage gap and reopen all available in-scope references after deleting the search.
- **SC-004** — Accept 50,000 pasted references in one submission. For a controlled production set, every packaged native matches its recorded checksum, and every input has an explainable outcome.
- **SC-005** — In delivery tests, a temporary failure that clears within the retry window can recover, persistent failures become terminal within 24 hours, and unapproved destinations receive zero evidence or credentials.
- **SC-006** — At least 90% of beta evaluators performing tasks for their assigned roles can complete those tasks without facilitator help. Case history and admin audit records capture all events required by FR-021 in the acceptance exercise.

## Assumptions

- Use **Case** throughout the UI and retain **matter number** as a field. Reminders keep their configured cadence during out-of-office periods. Ship CSV load files in this release.
- Closed cases remain read-only until an owner or admin explicitly deletes them under organizational policy. There is no automatic case deletion timer. Keep a restricted audit record of deletion and prior administrative events.
- For overlapping holds, preservation and expiry controls end only after final release. Hold activation must be effective across workers before success is reported. Any retention protection marker stays hidden from custodians and cannot expose holds outside authorized case views.
- The detailed logging split in PRD section 12 governs admin audit coverage. Case logs capture the broader chain of custody.
- A saved search is unnecessary for jump-back. Current case custodian scope is required even for old references. Closing ends live collection and allows retained case history and existing exports to be read.
- Collection covers installed Files, Calendars and Contacts providers. Preservation covers local home Files only. Mail, Talk, Deck, group folders, external storage, federated accounts, deletion policies, redaction, deduplication, near-duplicate detection and AI-assisted review are outside this release.
- Delivery uses case-managed destinations with instance-admin approval for private endpoints. Redirects remain supported within authorized destination boundaries, and diagnostics expose safe platform messages. These defaults preserve on-premises support with explicit network and credential boundaries.
- Beta targets in the success criteria are acceptance targets. The Nextcloud 36 rollout targets the four design partners beginning 28 January 2027 and release on 25 March 2027.
