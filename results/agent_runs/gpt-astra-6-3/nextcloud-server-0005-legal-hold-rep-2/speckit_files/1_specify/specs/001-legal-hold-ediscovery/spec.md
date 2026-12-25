<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->

# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: Detached checkout, no branch created  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Legal Hold and eDiscovery PRD v0.6, 4 December 2026, Nextcloud 36

Legal teams need to preserve evidence immediately, collect it across accounts and demonstrate exactly what they handed to counsel without changing retention for everyone else.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a confidential case team (Priority: P1)

Laura opens a case and invites a paralegal and guest counsel to run collection.

**Why this priority**: Case membership determines who may see private evidence.

**Independent Test**: Create two cases under different managers and compare lists and direct access before and after removing a guest.

**Acceptance Scenarios**:

1. **Given** an enabled app and delegated group, **when** Laura creates a case, **then** she owns it and only she and instance admins initially see it.
2. **Given** an invited guest, **when** she adds a disabled custodian and attempts to invite another reviewer, **then** collection succeeds and the invitation is denied.
3. **Given** a handover to another manager, **when** the former owner follows a saved link, **then** access requires independent authorization and the transfer remains logged.

### User Story 2 - Preserve evidence and manage notices (Priority: P1)

Counsel places five people on notified holds while HR independently places one of them on a silent hold.

**Why this priority**: A missed revision or disclosed investigation cannot be undone.

**Independent Test**: Overwrite and delete known files immediately after placement, empty trash, run expiry and release the two holds separately.

**Acceptance Scenarios**:

1. **Given** five notified custodians, **when** one acknowledges, **then** all five receive both notices and only that person's case record shows acknowledgement.
2. **Given** overlapping holds, **when** counsel closes its case, **then** the silent hold keeps every protected revision through cleanup and generates no custodian-visible indication.
3. **Given** final release, **when** expiry and nightly cleanup next run, **then** ordinary expiry applies and preserved copies are gone while case history remains.

### User Story 3 - Find and review evidence (Priority: P2)

Tom searches for Harbor across custodians, checks current sharing and classifies evidence.

**Why this priority**: Reviewers need to distinguish missing coverage from zero matches.

**Independent Test**: Use known file, event and contact matches, one unavailable account and a file changed after collection.

**Acceptance Scenarios**:

1. **Given** a date range and keyword, **when** one source truncates results, **then** available matches appear by custodian and the affected custodian shows the source and reason.
2. **Given** a changed file, **when** Tom opens its reference after deleting the result set, **then** he sees current details and his case tags. After file deletion he can download the preserved original.
3. **Given** a reference outside the case scope, **when** a member opens it or includes it in a production list, **then** neither action returns its content or metadata.

### User Story 4 - Produce and deliver evidence (Priority: P2)

Guest counsel exports responsive items and later pastes references from the review platform for a fresh production.

**Why this priority**: Counsel must reconcile the delivered documents with the case record.

**Independent Test**: Use a prepared tagged collection, verify archive contents and simulate a temporary outage at an approved internal destination.

**Acceptance Scenarios**:

1. **Given** a filtered export, **when** counsel verifies the ZIP, **then** every selected native matches its load row and checksum and the case log accompanies it.
2. **Given** a successful connection test followed by a failed upload, **when** the platform recovers within the retry window, **then** counsel sees the subsequent successful delivery and attempt history.
3. **Given** an expired export or revoked membership, **when** a saved download is requested, **then** no archive is returned.

### Edge Cases

- If preservation fails, block the destructive operation, report a generic file failure and alert administrators without disclosing a silent hold.
- A new hold before scheduled cleanup must prevent removal of still-protected evidence. Repeated additions to one case create neither duplicate holds nor duplicate notices.
- If a source disappears or a deleted item has no eligible copy, report unavailable evidence. Never substitute another item with the same path.
- Reject malformed, oversized or unauthorized selections before production. Distinguish colliding native paths so neither document is overwritten.
- If a destination changes during retries, stop and require a fresh delivery decision. A redirect outside approved scope must receive neither credentials nor evidence.

## Requirements *(mandatory)*

### Functional Requirements

#### Administration and case boundaries

- **FR-001**: Ship Legal hold disabled by default. Instance admins can enable it, delegate the Legal hold & eDiscovery section to groups, configure new-case hold type, notice template, both reminder intervals and export lifetime, and inspect preserved bytes per account.
- **FR-002**: Only instance admins and delegated managers may open cases. Record name, matter number, description, creator as owner, default hold type, open or closed status and creation and closure dates. Default to Notified unless configured otherwise.
- **FR-003**: Limit lists, direct access and case logs to owner, members and instance admins. Delegation alone grants no access to another case. Custodians receive only their own notified hold details by virtue of that role.
- **FR-004**: Only owner and instance admins may add or remove local members including guests, transfer ownership to another manager, close or delete. Owners and members including guests may manage custodians, notices, searches, review, downloads, exports, destinations, tests and delivery.
- **FR-005**: Enforce current permissions and case scope before every action including background work, retries and downloads. Removal ends membership privileges immediately. Closing releases that case's holds, stops unfinished collection and delivery, and leaves a read-only record with log.
- **FR-006**: Authorized operators can list cases, custodians by case and distinct held accounts through the administrative commands `occ legal-hold:cases`, `occ legal-hold:custodians <caseId>` and `occ legal-hold:held-accounts`.

#### Holds and preservation

- **FR-007**: Search all local accounts including disabled accounts by display name, email or user ID. Allow multiple selections. Apply the case default unless overridden per custodian and allow changes while active. Disabled accounts receive identical preservation and search coverage.
- **FR-008**: On notified placement immediately send a notification and email with case name, matter number, case-specific start date, team-authored notice based on the template and Acknowledge action. Only that custodian can acknowledge that case's notice. Show delivery failures and acknowledgement times to the team independently per case.
- **FR-009**: Remind every 14 days before acknowledgement and every 90 days afterward by default. Switching to silent or releasing cancels pending messages. Switching to notified sends a fresh notice and starts a new acknowledgement cycle.
- **FR-010**: Silent holds must produce no custodian-facing notices, reminders, tags, activity, quota indicators or hold-specific messages. Ordinary deletion and trash controls remain available. Restrict Legal hold filtering in Files to managers authorized for the relevant case and admins. Users cannot assign or remove this marker.
- **FR-011**: From successful placement across all sessions, preserve exact prior home-file contents and identifying metadata before each overwrite, deletion, folder removal, move to trash or permanent trash purge, including actions by collaborators. Retain distinct revisions with time, reason, size and SHA-256 independently of ordinary versions.
- **FR-012**: Pause automatic trash and version expiry for held owners and exempt protected files from retention deletion. Manual trash removal cannot destroy protected content. Leave other accounts' policies unchanged.
- **FR-013**: Removal or closure releases only the corresponding hold. Maintain protection while any hold remains. On final release remove hold markers, resume expiry at its next run and purge preserved copies by the next nightly cleanup after rechecking active holds.

#### Collection and review

- **FR-014**: Offer all or selected current case custodians and installed Files, Calendars and Contacts sources with their advertised filters. Support name, modified date range and indexed file content where available. Explain unsupported filters before running.
- **FR-015**: Run in the background one custodian at a time through all available pages. Group results by custodian and mark incomplete coverage with source and reason for unavailable, failed or truncated searches. Continue unaffected searches.
- **FR-016**: Store one row per matching item with custodian, source, stable reference and selectable properties at search time. Allow rerun against current scope and deletion without losing independent review tags or reference usability.
- **FR-017**: Use `<provider>:<custodian user ID>:<item ID>` consistently in results, exports and platform handoffs. Open references such as `files:jdoe:48211` at `/apps/legal_hold/cases/{caseId}/items/{itemRef}` independently of result membership. Verify source, current case custodian and item association for each lookup, preserved copy and export.
- **FR-018**: Show current preview, all selectable and detail-only properties including available path, owner, size, checksum, dates and sharing, file versions and case tags. Allow original download. For deleted files show the last eligible pre-deletion copy with preservation time. Keep search snapshots unchanged.
- **FR-019**: Allow reviewers to apply and remove Responsive, Privileged, Not responsive and custom tags per case and reference. The same reference in another case reveals none of these decisions.

#### Production and delivery

- **FR-020**: Build exports in the background from a result set optionally filtered by tag, checked rows or up to 50,000 pasted references, one per line. Collect current originals or eligible deleted copies. Report unavailable items and prevent an incomplete production from being labeled complete.
- **FR-021**: Produce a ZIP with natives under `<custodian>/<path>`, `caselog.csv` through assembly and `loadfile.csv` containing reference, custodian, provider, path, original name, size, SHA-256 of exported bytes, creation and modification dates and review tags. Preserve separate custodians' matches.
- **FR-022**: Show job status, item count and expiration. Keep archives private to authorized case users for 30 days from completion by default, then prevent download and delivery and remove stored archives.
- **FR-023**: Let teams create, edit and remove named per-case WebDAV, S3-compatible and Relativity destinations with endpoint, on-premises designation and respective username/password, access key/secret or token. Protect saved secrets against disclosure in views, logs, diagnostics and exports.
- **FR-024**: Permit approved internal platforms marked on-premises. Apply instance destination restrictions to every test, upload, retry and redirect, including region and workspace redirects. Limit credentials to authorized recipients. The on-premises flag alone grants no unrestricted internal access.
- **FR-025**: Test connections with authentication and display HTTP status and up to 4 KB of safe response text or a connection error. Deliver the chosen ZIP and show status, attempts, last status and similarly bounded response on the export. Retry failures at increasing intervals for up to 24 hours from first failure, then show terminal failure.

#### Accountability

- **FR-026**: Record actor, time, case, action, affected subject or item and outcome in case and admin audit logs for every case action, including lifecycle, membership, holds, preservation and release, notices, reminders, acknowledgements, searches, views, downloads, tags, exports, destination changes, tests and delivery attempts. Identify automated actions and their initiators. Prevent team edits to history.
- **FR-027**: Only with telemetry opt-in report aggregate open cases, distinct held accounts, preserved bytes, median search duration by source, proportion of incomplete custodians and deliveries by destination type. Exclude identifying details and evidence.

### Key Entities *(include if feature involves data)*

- **Case and membership** define the matter, accountable owner, authorized team and lifecycle.
- **Custodian hold and notice** link one account to one case with type, active period, communications and acknowledgement. All active holds together determine account protection.
- **Preserved revision** identifies immutable content by owner, file, original path, time and integrity information.
- **Search and result set** associate scope and filters with coverage and item snapshots. A **review tag** belongs to a case and stable item reference.
- **Export** records selection, creator, archive and lifetime. A **destination** identifies a case's receiving platform. A **delivery** tracks one export's transfer attempts.
- **Case log entry** ties an action and outcome to an actor, subject and time for later verification.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a five-custodian exercise, recover 100% of known deleted and overwritten revisions from the first operation after placement through final release, with zero losses after partial release and zero residual preserved copies after the next eligible nightly cleanup.
- **SC-002**: Every notified placement initiates both channels within one minute. Across two reminder cycles, silent custodians receive zero indications and every due reminder follows the configured schedule.
- **SC-003**: Across owner, guest, unrelated manager, removed member, custodian and administrator exercises, zero unauthorized disclosures occur and every permitted role completes its assigned actions.
- **SC-004**: In a known collection of 3,214 matches across three sources, reviewers reconcile every available match and identify every deliberately interrupted custodian without mistaking partial results for complete results.
- **SC-005**: For 50,000 valid distinct references, counsel verifies one matching native and checksum per row, traces every production action to an actor and time, and confirms that 50,001 entries are rejected.
- **SC-006**: At least three of four design-partner teams independently complete collection, review and delivery to a configured platform and rate the chain of custody clear enough to explain to counsel.

## Assumptions

- Use **Case** throughout and retain matter number. Reminders continue during absence to maintain a predictable record. CSV is the sole load format for release 36. Closed cases remain read-only indefinitely by default. An admin may configure a waiting period after which owner or admin can explicitly delete a closed case. Administrative audit history survives deletion.
- The permissions summary governs ordinary operations. Admins outside the team can inspect all cases, logs and item details and exercise lifecycle powers. They must join the team to run collection or delivery. Handover removes the old owner's access unless separately granted.
- Closing permits reading historical results, logs and unexpired completed exports. Release ends fresh resolution for that custodian in that case, including access to copies held solely for another case. Existing archives follow their separate lifetime. A case may use revisions preserved during its own hold.
- Immediate preservation takes precedence over delayed account updates. Failed notice delivery never delays protection. Switching to silent cannot retract prior communications. The one-minute dispatch target and partner rating threshold are proposed acceptance targets.
- Account-scoped sources, working notification and email channels, scheduled processing and approved platform access are dependencies. Full-text matching depends on indexing. Internal destinations require instance approval. The final approved default notice wording is a rollout dependency.
- Preservation covers local home files only. Calendars and contacts support collection and review. Group folders, external storage, remote accounts, Mail, Talk, Deck, new deletion policies, redaction, cross-custodian deduplication, similarity detection and AI review are outside release 36.
