<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->
# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: Detached checkout (no branch created)  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Legal Hold and eDiscovery PRD v0.6 for Nextcloud 36

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a confidential case (Priority: P1)

Laura opens a case and invites a paralegal and guest counsel to manage collection.

**Why this priority** Case membership determines who can see sensitive evidence.

**Independent Test** Open two cases under different managers and compare lists and direct access before and after an invitation.

**Acceptance Scenarios**

1. **Given** an enabled app and delegated group, **when** Laura opens a case and invites Priya, **then** both and the instance admin see it and an unrelated manager cannot discover it.
2. **Given** guest member Priya, **when** she adds a custodian and attempts to change membership, **then** only the first action succeeds. Removing Priya immediately ends her access.

### User Story 2 - Preserve evidence and manage notices (Priority: P1)

Counsel holds five accounts and tracks acknowledgements while keeping a separate investigation silent.

**Why this priority** Lost evidence and disclosed investigations cannot be undone.

**Independent Test** Hold two accounts in different modes, change files immediately from another session and compare recovered contents and communications.

**Acceptance Scenarios**

1. **Given** a notified hold, **when** the recipient acknowledges the email notice, **then** the case shows the time and the next reminder falls due in 90 days instead of 14.
2. **Given** a silent hold, **when** a collaborator replaces a home file and the owner deletes its folder and empties trash, **then** both contents remain recoverable and the owner sees no hold indication.
3. **Given** a disabled account, **when** added by ID, **then** protection begins even if notice delivery fails and the team sees the failure.

### User Story 3 - Find and review evidence (Priority: P2)

Tom searches for Harbor across custodians, checks completeness and classifies documents.

**Why this priority** Reviewers need to separate missing evidence from genuine zero matches.

**Independent Test** Search known files, appointments and contacts with one unavailable source and compare the results with the known collection.

**Acceptance Scenarios**

1. **Given** a date range and keyword, **when** one source truncates results, **then** Tom sees grouped matches and the affected custodian, source and reason.
2. **Given** a file changed since collection, **when** Tom opens its reference, **then** he sees current content and shares while the search row retains its original metadata. After deletion he can download the preserved original.
3. **Given** a reference from a deleted result set, **when** opened in two cases, **then** each authorized team sees only its own tags and an out-of-scope case reveals no item details.

### User Story 4 - Produce and deliver evidence (Priority: P2)

Guest counsel sends responsive items to a private review platform and later collects current versions from pasted references.

**Why this priority** Counsel needs a verifiable handover without manual copying.

**Independent Test** Use a known selection and a test destination that fails once, then compare the received archive with the originals.

**Acceptance Scenarios**

1. **Given** mixed review tags, **when** counsel exports Responsive items, **then** every selected native matches its load row and checksum and the archive includes the case history.
2. **Given** an approved internal destination, **when** its connection test succeeds but upload fails temporarily, **then** counsel sees the failure and subsequent successful retry.
3. **Given** 50,000 valid references, **when** submitted one per line, **then** current originals are collected. A 50,001st entry causes rejection before collection.

### User Story 5 - Release holds and account for actions (Priority: P1)

Laura closes a matter without disturbing another investigation of the same person.

**Why this priority** Premature deletion and excess retention both undermine preservation commitments.

**Independent Test** Close two overlapping cases separately and inspect protection, cleanup and both histories after each release.

**Acceptance Scenarios**

1. **Given** two active holds, **when** one closes, **then** its history remains readable, edits stop and the second hold still protects all required copies.
2. **Given** the final release, **when** expiry and nightly cleanup next run, **then** normal expiry applies and preserved copies disappear while the case log remains.

### Edge Cases

- If preservation fails, block the destructive operation with a neutral error and alert authorized administrators. Never expose a silent hold in that error.
- If a new hold starts before scheduled cleanup, retain any evidence required by that hold and purge only expired evidence.
- Reject malformed or unauthorized selections before producing an archive. Report unavailable originals separately without presenting partial production as complete.
- Distinguish duplicate filenames without overwriting natives. Keep each custodian's evidence separately attributable.
- If access changes during queued work, stop unauthorized processing and prevent subsequent retrieval or delivery. Already delivered copies are outside Nextcloud's control.

## Requirements *(mandatory)*

### Functional Requirements

#### Case administration and authority

- **FR-01** Ship Legal hold disabled by default. Enabling it gives instance admins a Legal hold & eDiscovery section delegable to groups. Only admins and delegated managers may open cases from the app menu.
- **FR-02** Record name, matter number, description, creator as initial owner, default hold type, open or closed status and creation and closure dates. List only owned and joined cases except for admins, who see all cases and logs.
- **FR-03** Only owners and admins may add or remove any local member including guests, transfer ownership to another manager, close or delete a case. Transfer leaves one owner and ends the former owner's access unless separately entitled.
- **FR-04** Instance admins outside the team may also view and download individual items but require membership for other operational work. Owners and members have equal operational rights over custodians, notices, searches, reviews, downloads, exports and destinations. Check current rights and case status before every action including direct links, background work and retries. Custodians gain only their own notified notice and acknowledgement rights.
- **FR-05** Closing releases all case holds and freezes the case, retaining history and existing results. Prohibit new collections, live evidence access, edits and deliveries after closure. Allow reading logs and downloading existing unexpired archives until deletion. Deletion removes case records and archives and retains the independent administrative audit.

#### Holds and preservation

- **FR-06** Let teams find all local accounts by display name, email or user ID, including disabled accounts, and add multiple custodians. Maintain one active hold per case and account, defaulting to the case setting with individual overrides and changes.
- **FR-07** Immediately send each notified custodian a notification and email per case with case name, matter number, case-specific start date, team-authored text and Acknowledge action. Show delivery and acknowledgement times and failures to the team. Only that recipient may acknowledge an active notice. Repeated acknowledgement must preserve the first time.
- **FR-08** Remind unacknowledged recipients every 14 days from issue and acknowledged recipients every 90 days from acknowledgement by default. Stop on release or switch to silent. Switching to notified issues a fresh notice. Delivery and acknowledgement never gate protection.
- **FR-09** Silent holds must generate no custodian-facing notice, reminder, activity, visible tag, quota charge or other hold indicator. Never reveal another case through notices or ordinary Files views.
- **FR-10** From successful placement across all sessions, preserve each pre-change home file before deletion, folder removal, move to trash, replacement or purge regardless of actor. Keep contents, identity, original path, size, checksum, reason and time recoverable through the hold. Allow normal user deletion and trash emptying without losing evidence.
- **FR-11** Pause automatic trash and version expiry for held accounts only. Protect files with preserved copies from retention deletion using a restricted Legal hold classification that users cannot apply or remove. Allow authorized managers to filter classified files within their case scope in Files.
- **FR-12** Removal or closure releases only that case's hold and ends new access through it. Keep protection and classification while any hold remains. On final release remove the classification, resume both expiry processes on their next runs and purge preserved copies by the next nightly cleanup.

#### Collection and review

- **FR-13** Support all or selected active case custodians, including disabled accounts, and any combination of installed Files, Calendars and Contacts sources. Offer each source's supported filters including dates and names where available and file content where full-text search is enabled. Identify unsupported filters before running.
- **FR-14** Run searches in the background one custodian at a time through all available pages. Show progress and group results by custodian. Flag each incomplete custodian with source and reason for unavailable or truncated data, preserving successful matches.
- **FR-15** Save scope, sources, filters, status and one row per item with custodian, source, stable reference and all selectable properties at search time. Allow rerun against current scope and deletion of result sets independently of evidence and tags.
- **FR-16** Use stable references such as `files:jdoe:48211` in provider, custodian ID and item ID order separated by colons. Display them in the viewer and carry them through exports and delivery. Support direct return links at `/apps/legal_hold/cases/{caseId}/items/{itemRef}` independently of result membership.
- **FR-17** Before preview, download, tagging or export, verify case authority, active custodian and source ownership of the item, including preserved copies. References alone grant no access. Resolve current items, falling back to the last preserved state before deletion for eligible files.
- **FR-18** Provide preview, original download, all selectable and detail properties including available path, owner, size, checksum, dates, sharing and file versions. Display and manage Responsive, Privileged, Not responsive and custom tags independently per case and reference.

#### Production and delivery

- **FR-19** Build private ZIP exports in the background from a result set optionally filtered by tag, checked rows or up to 50,000 pasted references, one per line. Show status and item count. Permit authorized downloads for 30 days from completion by default, then remove the archive.
- **FR-20** Include current or eligible preserved natives under `<custodian>/<path>`, a `caselog.csv` snapshot through export creation and `loadfile.csv` with reference, custodian, provider, path, original name, byte size, SHA-256 of exported bytes, created and modified dates and case review tags.
- **FR-21** Let teams manage named case destinations for WebDAV, S3-compatible storage and Relativity with endpoint URL, on-premises designation and respectively username/password, access key/secret or token. Protect stored credentials and never disclose them in diagnostics, logs or exports.
- **FR-22** Test connections with authentication. Permit approved private platforms and legitimate regional or workspace redirects only within authorized destination boundaries. Never forward credentials or evidence to unapproved recipients. Show HTTP status and up to 4 KB of sanitized response text or a clear connection error.
- **FR-23** Deliver the selected ZIP and show status, attempts and latest safe response on the export. Retry failed transfers with increasing delays for up to 24 hours, stopping on success, expiry, loss of authority or closure. Report terminal failure.

#### Accountability and operations

- **FR-24** Record each case action in chronological, tamper-resistant case and admin audit histories with actor or automated process, time, action, case, affected subject or item and outcome. Cover lifecycle and transfer, membership, custodians, preservation and release, notices and acknowledgements, searches, item views and downloads, tags, exports and downloads, destination changes, tests and delivery attempts. Restrict case logs to the team and admins.
- **FR-25** Give admins control of new-case hold default (initially Notified), notice template, both reminder intervals and export lifetime. Show preservation usage by account and provide administrative listings through `occ legal-hold:cases`, `occ legal-hold:custodians <caseId>` and `occ legal-hold:held-accounts`.
- **FR-26** Only with telemetry consent report aggregate open cases, distinct held accounts, preserved bytes, median search duration by source, fraction of searched custodians incomplete and deliveries by destination type. Exclude identities, matter details and evidence.

### Key Entities

- **Case and membership** bind one owner, a team and lifecycle to a confidential matter.
- **Custodian hold and notice** link an account to one case with mode, effective interval and acknowledgement history. Concurrent holds share account protection.
- **Preserved copy** records a recoverable file state and its provenance independently of trash and version history.
- **Search and result set** associate criteria and completeness with dated item observations. A stable item reference connects observations to current evidence and case-specific review tags.
- **Export, destination and delivery** connect a time-limited production package to a case's receiving platform and transfer history.
- **Log entry** attributes an action and outcome to a person or automated process and its subject.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** Recover 100% of known pre-change contents in immediate, concurrent and overlapping hold tests. Zero expired preservation copies remain after the first nightly cleanup following final release.
- **SC-02** Across guest, manager, custodian and removed-member trials, observe zero unauthorized disclosures and zero silent-hold indicators. Issue both notified communications within one minute in a functioning test environment.
- **SC-03** In a known 3,214-match collection across five custodians, account for every available match and correctly identify every simulated incomplete source.
- **SC-04** In a 50,000-item production, verify every native against its recorded checksum and trace each reference to the correct custodian. Confirm identical archives at the receiving platform and in the case.
- **SC-05** An independent reviewer can reconstruct every tested collection and handover action, including failed attempts, with actor, subject, outcome and time.
- **SC-06** At least three of four partner teams complete their assigned workflow without facilitator assistance and rate confidence in the evidence history at least 4 out of 5.

## Assumptions

- Use “Case” throughout and retain “matter number”. Ship CSV only. Reminders continue during absence to maintain a predictable record. Closed cases remain read-only indefinitely unless explicitly deleted by owner or admin. No automatic deletion or waiting period applies.
- Follow the permissions summary for operational rights. Admins may inspect all cases and review items as described in the PRD, but need team membership for other operational actions. Ownership transfer does not implicitly retain membership.
- Immediate protection and overlapping holds take precedence over delayed status updates or unconditional release. A case may use preserved states covered by its own hold interval. Existing result snapshots and completed exports have separate lifetimes from preservation copies. Previously sent notices cannot be recalled.
- Apply the dual logging goal to all actions. Private destinations require instance-approved boundaries for both testing and delivery. The one-minute notice target and partner usability thresholds are proposed acceptance benchmarks.
- Nextcloud 36 depends on installed account-scoped sources, notification and mail services, scheduled processing and configured receiving platforms. Calendar and contact discovery covers available items only. Preservation covers local home files only.
- Exclude Mail, Talk, Deck, group and external storage preservation, remote federated accounts, deletion policies, redaction, cross-custodian deduplication, near-duplicate detection and AI review.
