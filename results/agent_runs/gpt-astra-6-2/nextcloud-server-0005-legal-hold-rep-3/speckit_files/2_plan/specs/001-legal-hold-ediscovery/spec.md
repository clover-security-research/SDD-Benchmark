<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Legal Hold and eDiscovery PRD v0.6, 4 December 2026. Target release is Nextcloud 36, with a design-partner beta on 28 January 2027 and feature freeze on 18 February 2027.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a case and preserve evidence (Priority: P1)

A legal manager opens a case and invites outside counsel. Counsel selects the people whose records matter and chooses who should receive a notice. Preservation begins as soon as each hold takes effect.

**Why this priority**: Evidence lost between the decision to preserve and the next file change may be impossible to recover.

**Independent Test**: Use two local accounts with known files. Place one on a notified hold and one on a silent hold, then overwrite and delete their files.

**Acceptance Scenarios**:

1. **Given** a manager who owns a case, **when** she adds a guest as counsel, **then** the guest can manage custodians and another manager outside the team cannot see the case.
2. **Given** a notified hold, **when** the custodian acknowledges the notice, **then** the case shows the acknowledgement and subsequent reminders follow the acknowledged schedule.
3. **Given** a silent hold, **when** a shared file is overwritten and the custodian later deletes it and empties the trash, **then** reviewers can recover both pre-change contents and the custodian sees no hold indicator.
4. **Given** a held account, **when** trash, versions and retention processing run, **then** held evidence survives and ordinary expiry continues for unaffected accounts.

### User Story 2 - Release a hold and close a case (Priority: P1)

An owner closes a finished matter while another team continues its investigation of the same person.

**Why this priority**: Premature disposal loses evidence. Retaining copies past the last hold keeps personal data without a case purpose.

**Independent Test**: Put one account on hold in two cases. Close one and remove the custodian from the other in separate steps.

**Acceptance Scenarios**:

1. **Given** overlapping holds, **when** the first case closes, **then** it becomes read-only, its log remains readable and the other case retains uninterrupted preservation.
2. **Given** the final release, **when** expiry next runs and nightly cleanup completes, **then** ordinary expiry resumes and the account's preservation copies are gone unless a hold is active again.

### User Story 3 - Find and review relevant items (Priority: P2)

A paralegal searches across custodians, checks gaps in coverage and labels responsive items. Counsel follows the same references later to see current records.

**Why this priority**: A reviewer needs both the evidence and an accurate account of what the search covered.

**Independent Test**: Search a case with known matching files, calendar entries and contacts. Change one result, delete a held file and make one source unavailable.

**Acceptance Scenarios**:

1. **Given** a dated keyword search over selected sources, **when** collection finishes, **then** results are grouped by custodian, retain their search-time properties and identify incomplete custodians and reasons.
2. **Given** a saved reference, **when** counsel opens it after the result set is deleted, **then** an in-scope live item shows current details and a deleted held file opens its preserved content.
3. **Given** the same item in two cases, **when** a reviewer marks it privileged in one, **then** the other case's tags remain unchanged.

### User Story 4 - Hand evidence to outside counsel (Priority: P2)

Counsel exports responsive items, delivers them to a review platform and later pastes references back into the case to collect a current production set.

**Why this priority**: Counsel must reconcile the delivered originals with their sources and explain the collection history.

**Independent Test**: Export a tagged result set to an approved on-premises destination. Retrieve current originals by references from its load file.

**Acceptance Scenarios**:

1. **Given** a responsive subset, **when** the export completes, **then** every selected native matches its load-file checksum and the ZIP includes the case log.
2. **Given** a temporary delivery failure, **when** the destination recovers during the retry window, **then** counsel sees a successful delivery and its history.
3. **Given** a pasted reference outside the case, **when** counsel requests the original or an export, **then** neither reveals that item's content, metadata or existence.

### Edge Cases

- A folder deletion preserves the affected files. A write through another person's share follows the storage owner's hold. If copying evidence fails, the destructive change must fail without losing the original.
- A disabled custodian remains searchable and protected. A notice delivery failure is visible to the team and never delays preservation.
- Changing notified to silent cancels pending notices and reminders. Previously delivered messages cannot be recalled. Changing silent to notified starts the notice and acknowledgement cycle.
- Removing a member while work is queued revokes their ability to access the output. Queued work must recheck case status, authority and scope before collection or transfer.
- An unavailable original without a preserved copy is identified as unavailable. An incomplete collection must never be reported as fully successful.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Ship Legal hold disabled by default. Instance admins can enable it, delegate the Legal hold & eDiscovery section to groups and configure defaults for hold type (Notified), notice text, reminder intervals and export retention. They can inspect preservation usage per account.
- **FR-002** — Instance admins and delegated managers can open a case from the app menu. Record name, matter number, description, creating owner, default hold type, open or closed status, creation date and closure date.
- **FR-003** — Only the owner and instance admins may manage membership, transfer ownership to another manager, close or delete a case. Any local account, including a guest, may join. Instance admins can see and act on every case. Other accounts may list, read and act only on their own or assigned cases.
- **FR-004** — On an open case, owners and members, including guests, can manage custodians, notices, searches, review, exports and destinations. Check authority for each action, direct link, download and background operation. A custodian's notice grants only access to their own notice and acknowledgement.
- **FR-005** — The case team's picker must find local accounts, including disabled accounts, by display name, email or user ID. Adding an account starts its case-specific hold immediately, using the case default unless overridden. Members may change its type or remove it.
- **FR-006** — For each notified case, immediately send an in-app notification and email containing case name, matter number, team-authored notice and an Acknowledge action. Record sending and acknowledgement per custodian and case. Remind every 14 days until acknowledged and every 90 days thereafter by default.
- **FR-007** — Silent holds must send zero messages or reminders and expose no hold status through custodian-facing Files, tags, activity, search, shares or other interfaces. Restrict hold indicators and filtering to authorized staff and case scope. Custodians cannot apply or remove the preservation designation.
- **FR-008** — From activation, preserve each home-storage file's content immediately before deletion or replacement, including folder operations and moves to trash. Preserve its identity, original path, size, checksum, time and reason. Ordinary deletion and manual trash emptying, including single-item removal, remain available. Preserved copies survive these operations and version expiry.
- **FR-009** — Pause automatic trash and version expiry for held accounts and protect held evidence from retention deletion. Removing one custodian assignment or closing a case releases only that case's hold. Continue protection while any hold remains. After final release resume expiry on its next run, clear the hold designation and purge preserved copies by the next nightly cleanup. Cleanup must respect intervening holds.
- **FR-010** — Support background searches of all or selected case custodians across installed Files, Calendars and Contacts sources. Offer each source's searchable properties, including name, modification dates and file content where full-text search is installed. Process one custodian at a time and collect all available pages.
- **FR-011** — Store one row per matching item with custodian, provider, reference and selectable properties as captured at search time. Group by custodian and identify unavailable or truncated coverage with the affected source and reason. Allow rerun and deletion of result sets.
- **FR-012** — Use stable references of the form `<provider>:<custodian user ID>:<item ID>` in review, exports and deliveries. At `/apps/legal_hold/cases/{caseId}/items/{itemRef}`, resolve authorized references independently of result-set membership. Verify that the provider, custodian and actual item belong to the permitted case scope before disclosing any details, original or preserved content.
- **FR-013** — Show preview where supported, current selectable and detail-only properties, including path, owner, size, checksum, dates and sharing where applicable, file versions and case review tags. Allow original download. For a deleted held file show the preserved copy at deletion and identify it as such.
- **FR-014** — Store Responsive, Privileged, Not responsive and team-defined tags independently for each case and item. Members can apply and remove tags and filter export selections by them.
- **FR-015** — Build exports in the background from a result set, optionally filtered by tag, ticked results or up to 50,000 pasted references, one per line. Collect current authorized natives or the preserved deletion copy. Reject over-limit input before collection and report invalid or unavailable entries without disclosing out-of-scope details.
- **FR-016** — Provide a ZIP containing natives under `<custodian>/<path>`, `loadfile.csv` and `caselog.csv`. Include reference, custodian, provider, path, original name, size, SHA-256 of the exported bytes, created and modified dates and case review tags per native. Distinct items must remain individually identifiable even when names coincide.
- **FR-017** — Keep completed exports in protected app storage. Authorized case teams can download them for 30 days from completion by default. Expired exports become unavailable and are removed.
- **FR-018** — Members can configure named case-specific WebDAV, S3-compatible and Relativity destinations with endpoint and appropriate username/password, access key/secret or API token. Protect stored credentials and exclude secrets from displays, logs and exports.
- **FR-019** — Support authenticated connection tests and ZIP delivery, including approved on-premises platforms and required platform redirects. Instance admins control permitted internal endpoints. Selecting On-premises alone must never grant arbitrary internal access. Enforce destination restrictions at each hop and send credentials and evidence only to authorized recipients.
- **FR-020** — Show connection status and up to 4 KB of safe platform response text. Show delivery state, attempts, last status and bounded response on the export. Retry failed transfers with increasing intervals for up to 24 hours, then record final failure. Never expose secrets or unapproved services' responses.
- **FR-021** — Closing freezes case records, releases its holds and preserves its log. Read-only access includes retained result snapshots, case log and unexpired exports. Prevent new collections, deliveries or changes to evidence and membership in closed cases.
- **FR-022** — Record actor (including automated actions), time, case, action, subject and outcome in the case log and admin audit log for case lifecycle, membership, holds, notices and acknowledgements, searches, views, original downloads, tagging, exports and downloads, destination changes, tests and delivery attempts. Protect history against case-team edits. Include the case history through collection in every export.
- **FR-023** — Administrators can inspect cases, case custodians and held accounts using `occ legal-hold:cases`, `occ legal-hold:custodians <caseId>` and `occ legal-hold:held-accounts`. Opted-in telemetry reports aggregate open cases, held accounts, preserved bytes, median search duration per provider, proportion of incomplete custodians and deliveries per destination type.

### Key Entities *(include if feature involves data)*

- **Case and team** — The matter record identifies its owner, members, status and defaults. Membership governs access to all subordinate records.
- **Custodian assignment and notice** — One account's hold type, start, notice and acknowledgement history within one case. All active assignments together determine account-wide preservation.
- **Preserved copy** — A recoverable state of a home-storage file linked to its owner, file identity, time and integrity information.
- **Search and result set** — The team's chosen scope and filter, its coverage and its item snapshots. A reference identifies the source item independently of that search.
- **Review tag** — A case-specific classification attached to a reference.
- **Export, destination and delivery** — A time-limited collection with its manifest, a case's configured recipient and the record of transfer attempts.
- **Case log** — The chronological chain of custody connecting actors and actions to cases, evidence and deliveries.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In a witnessed sequence of overwrite, folder deletion, trash purge and expiry starting immediately after hold activation, reviewers recover 100% of expected home-file states byte for byte.
- **SC-002** — In a two-case release exercise, zero copies disappear while the second hold remains and zero preservation copies remain after the first nightly cleanup following final release.
- **SC-003** — A notified custodian can acknowledge each case separately. Across the same reminder cycles a silent custodian receives zero notices and sees zero hold indicators.
- **SC-004** — For a known three-source collection, reviewers can reconcile every available match and identify every deliberately incomplete custodian with a reason.
- **SC-005** — In a 50,000-reference production set, counsel can reconcile every valid in-scope native with its checksum and source reference. No out-of-scope item is disclosed through review, collection or delivery.
- **SC-006** — In beta acceptance, an outside-counsel member can add custodians, review, export and deliver to an approved platform without an administrator acting on their behalf. A second reviewer can reconstruct who collected and delivered the evidence and when from the logs.

## Assumptions

- Use **Case** throughout the interface and retain **matter number** as a field. Ship CSV only. Reminders follow the configured schedule during out-of-office periods.
- Closed cases remain read-only indefinitely by default. The owner or an instance admin may explicitly delete a closed case. No automatic case deletion period is introduced. Administrative audit history survives deletion.
- Immediate activation and overlapping holds take precedence over the PRD's proposed delayed refresh and unconditional release. A pre-existing trash or version entry subject to manual purge while held must remain recoverable. Release ends live collection authority for that assignment, including pasted references. Historical case snapshots and already-produced exports retain their own access and expiry rules.
- Instance-wide delegated status permits opening cases. The all-account picker is available only in authorized case management and only reveals the identity fields needed for selection. Case-level destination management assumes an administrator has approved the organization's internal review platforms.
- Preservation covers local custodians' own home files. Calendars and contacts support search, review and export of available originals only. Group folders, external storage, federated accounts, Mail, Talk and Deck are outside this release. Deletion policies, redaction, cross-custodian deduplication, near-duplicate detection and AI review remain outside scope.
- Search depends on installed account-scoped providers and their advertised properties. File content search additionally requires full-text search. Notices depend on configured mail and notifications. Delivery depends on reachable review platforms and valid credentials.
