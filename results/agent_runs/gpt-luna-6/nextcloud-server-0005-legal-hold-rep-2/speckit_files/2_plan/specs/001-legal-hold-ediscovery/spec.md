# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: `001-legal-hold-ediscovery`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: “Legal Hold and eDiscovery” (Draft v0.6, 4 December 2026)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open and control access to a case (Priority: P1)

An instance administrator or authorized eDiscovery manager opens a case for a legal matter, adds the case team, and assigns work. The owner can transfer ownership to another eDiscovery manager. Only case team members and instance administrators can see the case and its information.

**Why this priority**: A case provides the controlled workspace for preservation and collection. Its access rules protect sensitive investigations and outside-counsel work.

**Independent Test**: Open a case, add an internal account and a guest account, and verify that both can access it while an unrelated account and an eDiscovery manager who is not on the team cannot.

**Acceptance Scenarios**:

1. **Given** an authorized eDiscovery manager, **When** they open a case, **Then** they become its owner and can see it in their case list.
2. **Given** an open case, **When** its owner adds an account, **Then** that account can access the case and its case log, including when the account is a guest.
3. **Given** a case member or unrelated eDiscovery manager, **When** they request a case they do not belong to, **Then** no case details, custodians, search results, or item information are disclosed.
4. **Given** an owner, **When** they transfer ownership to another eDiscovery manager, **Then** the new owner receives owner privileges and the transfer is recorded.
5. **Given** a case member, **When** they try to manage the team, transfer or close the case, **Then** the action is denied. Instance administrators can see every case and perform owner-level administrative actions.
6. **Given** an instance administrator, **When** they configure legal hold settings, **Then** they can set the default hold type, notice template, reminder intervals, and export retention, review preservation usage by account, and delegate eDiscovery manager access to a group.
7. **Given** an instance administrator, **When** they request an operational overview, **Then** they can list cases, custodians for a case, and currently held accounts.
8. **Given** usage metrics are not enabled for the instance, **When** case activity occurs, **Then** no usage metrics are collected. After an administrator opts in, only aggregate metrics are collected and item content is excluded.

---

### User Story 2 - Place custodians on hold and preserve their files (Priority: P1)

A case team member finds an account by display name, email address, or user ID and adds it as a custodian. The account's files are preserved from that point while the custodian continues ordinary file work. The team can choose a notified or silent hold for each custodian.

**Why this priority**: Preserving evidence before it is lost is the core legal and compliance need. Search and production are not defensible if relevant data can expire first.

**Independent Test**: Add active and disabled accounts as custodians, then exercise file deletion, overwrite, trash emptying, and expiry while the holds are active. Confirm users retain normal file access and the case team can retrieve the prior contents.

**Acceptance Scenarios**:

1. **Given** an open case, **When** a case member adds an account as a custodian, **Then** its hold takes effect immediately and the action is recorded.
2. **Given** an active hold, **When** the custodian deletes a file or folder, or replaces a file, **Then** the custodian's normal action succeeds and all affected prior file contents remain available to the case team.
3. **Given** an active hold, **When** the custodian or an expiry process empties or removes items from deleted files or expires prior file versions, **Then** held evidence remains available.
4. **Given** a disabled account, **When** a case member adds it as a custodian, **Then** the account's home files are preserved and included in searches in the same way as other custodians.
5. **Given** a notified hold, **When** a custodian is added, **Then** the custodian receives a notification and an email with the case name, matter number, case-team text, and an acknowledgement action. The case team can see whether it was acknowledged.
6. **Given** an unacknowledged notified hold, **When** 14 days pass without acknowledgement, **Then** a reminder is sent. After acknowledgement, reminders recur every 90 days while the hold remains active.
7. **Given** a silent hold, **When** the hold is placed or remains active, **Then** the custodian receives no notice or reminder and sees no indication in Nextcloud that the hold exists.
8. **Given** a custodian on multiple active cases, **When** one case releases its hold, **Then** preservation continues while any other case still holds that account. Once the last active hold is released, preserved copies are removed by the next nightly cleanup and normal expiry resumes on its next run.
9. **Given** a custodian on a case, **When** a case member removes them from that case, **Then** that case's hold is released, but other active case holds on the same account remain in force.
10. **Given** an account held by multiple cases with notified holds, **When** each case places its hold, **Then** the custodian receives a separate notice for each case.

---

### User Story 3 - Search case custodians' information (Priority: P2)

A case team member creates a search across all or selected custodians and chooses installed file, calendar, and contact sources and their searchable filters. The search runs in the background and presents results grouped by custodian, clearly identifying unavailable or incomplete data.

**Why this priority**: Search lets the team find relevant material across custodians without manually collecting whole home folders.

**Independent Test**: Search a case with multiple custodians across available sources, apply a date and text filter, and verify the matching results and incomplete-custodian reasons.

**Acceptance Scenarios**:

1. **Given** an open case with custodians, **When** a case member searches selected custodians or all custodians, **Then** they can choose installed file, calendar, and contact sources and the searchable properties those sources provide, including file content when the source supports full-text search.
2. **Given** a submitted search, **When** it is still running, **Then** its status is visible and the case member can continue other case work.
3. **Given** a provider cannot search a custodian's data or reports truncated results, **When** the result set is shown, **Then** that custodian is marked incomplete with the reported reason.
4. **Given** a completed search, **When** the case member views its results, **Then** each result has a stable reference, custodian, source, and the selected properties as they were when searched.
5. **Given** a saved result set, **When** a case member reruns or deletes it, **Then** the requested action is completed and recorded in the case log.

---

### User Story 4 - Review items in context (Priority: P2)

A case team member opens an item from a result or by its stable reference, reviews its current content and context, and applies a case review tag. Items removed after a search remain reviewable from preserved copies while a hold is active.

**Why this priority**: Reviewing items in their original context lets legal teams assess responsiveness and privilege without losing the connection to the source.

**Independent Test**: Open file, calendar, and contact items from a result set, inspect their available details, apply review tags, and reopen a file after its custodian deletes it during an active hold.

**Acceptance Scenarios**:

1. **Given** a valid item reference and case access, **When** a team member opens the item, **Then** the viewer shows its current content, path, owner or custodian, size, checksum, created and modified dates, and other available properties, with file versions, sharing information, and tags where applicable.
2. **Given** an item that was deleted after search while its custodian remains held, **When** a team member opens it, **Then** the preserved content is available in the viewer and for download.
3. **Given** an item reference in the form `<provider>:<custodian user ID>:<item ID>`, **When** it is opened after its result set has been deleted, **Then** it still resolves if the item is available to the case.
4. **Given** a case item, **When** a reviewer applies or changes a standard or case-specific review tag, **Then** the tag is saved for that case and item and the change is recorded.
5. **Given** a valid item reference but no access to its case, **When** a user attempts to open or download it, **Then** access is denied without disclosing item details.

---

### User Story 5 - Export and deliver evidence (Priority: P2)

A case team member selects responsive items from a result set or pastes item references from an external review platform, creates an export, and downloads it or delivers it to an approved destination. The export includes original files and a load file that lets reviewers trace each item back to Nextcloud.

**Why this priority**: Counsel and review platforms need a complete, traceable production set in order to review and act on collected evidence.

**Independent Test**: Export a tagged result set and a pasted list of references, verify the contents and metadata, and deliver one export to an approved test destination.

**Acceptance Scenarios**:

1. **Given** a result set or a list of up to 50,000 item references, **When** a case member creates an export, **Then** the export job runs in the background and its status and item count are shown.
2. **Given** selected items for export, **When** the export completes, **Then** it contains available native items organized by custodian and path, plus a CSV load file with item reference, custodian, source, path, original name, size, SHA-256 checksum, created and modified dates, and review tags.
3. **Given** a completed export, **When** the case team downloads it within its retention period, **Then** it is available for 30 days by default and its download is recorded.
4. **Given** an approved destination, **When** a team member tests the connection using its configured credentials, **Then** they see the response status and a safe, limited response message to diagnose the connection.
5. **Given** an export and approved destination, **When** a team member delivers it, **Then** the upload status is shown, failures are retried with backoff for up to 24 hours, and the latest response status and limited message are available to the case team.
6. **Given** an endpoint or redirect that is not permitted by the instance's outbound destination policy, **When** a connection test or delivery attempts to reach it, **Then** the request is rejected. Access to private-network destinations requires explicit instance-administrator authorization, including for on-premises review platforms.

---

### User Story 6 - Close a case with an auditable record (Priority: P1)

When the matter ends, the case owner closes the case. Its holds are released when no other active case holds the same custodians, the closed case becomes read-only, and its activity history remains available to authorized users.

**Why this priority**: Correct release prevents preservation from outliving its legal purpose, while retaining the case record supports accountability.

**Independent Test**: Close a case with custodians, verify that its holds are released only where no other case remains active, and confirm that the case is read-only and its history can still be reviewed.

**Acceptance Scenarios**:

1. **Given** an open case, **When** its owner or an instance administrator closes it, **Then** its active custodians are released subject to other active holds, and the closure is recorded.
2. **Given** a closed case, **When** a team member attempts to change membership, custodians, searches, review tags, destinations, or exports, **Then** the case remains read-only.
3. **Given** any case action covered by the case log, **When** the action occurs, **Then** the case log records the actor, action, subject, and time. The relevant administrative actions are also recorded in the instance audit log.
4. **Given** a completed export, **When** it is produced, **Then** it includes the case log as a CSV file.

### Edge Cases

- A custodian is held by more than one open case; removing them from one case must not stop preservation while another case still holds them.
- A case member submits duplicate, malformed, or unknown item references; the system identifies invalid references and does not silently substitute another item.
- A provider is missing, unavailable, or returns a truncated search; affected custodians are identified as incomplete, and available results remain distinguishable from missing data.
- An item is overwritten or deleted while a search or export is running; the viewer and export use the current item or its preserved copy while the hold remains active.
- A case is closed while a search, export, or delivery is queued; no new changes may be made to the case, and the final status of queued work remains visible and logged.
- A destination is unavailable, rejects credentials, redirects to a different host, or returns a large response; delivery status remains visible, response text is limited, and requests outside the instance's approved destination policy are rejected.
- A silent hold is changed to notified or a notified hold is changed to silent; the current notification preference applies immediately, with no retroactive disclosure or retraction of notices already sent.
- A custodian is disabled after being placed on hold; their preserved data remains available to authorized case members while the hold is active.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST let instance administrators and authorized eDiscovery managers open a case. The opener MUST become its owner.
- **FR-002**: A case MUST include a name, matter number, description, owner, open or closed status, default notified or silent hold type, and created and closed dates where applicable.
- **FR-003**: The case owner MUST be able to add and remove case members, including guest accounts, and transfer ownership to another eDiscovery manager.
- **FR-004**: Case members MUST be able to perform case work, including managing custodians, searches, review, exports, and destinations. Only the owner or an instance administrator may manage the team, transfer ownership, or close a case.
- **FR-005**: Users MUST see only cases they own or belong to, except that instance administrators can see every case. All case items, results, logs, and actions MUST enforce the same case access boundary.
- **FR-006**: The custodian picker MUST search all instance accounts by display name, email address, and user ID, and MUST allow disabled accounts to be added.
- **FR-007**: Each custodian MUST have a notified or silent hold type that defaults to the case default and can be changed while the custodian remains on the case.
- **FR-008**: Adding a custodian MUST activate preservation immediately. A notified hold MUST send both a notification and an email containing the case name, matter number, case-team text, and an acknowledgement action.
- **FR-009**: For notified holds, the system MUST show acknowledgement status to the case team and send reminders every 14 days until acknowledgement and every 90 days thereafter while the hold remains active. Instance administrators MUST be able to configure the reminder intervals.
- **FR-010**: A silent hold MUST send no notice or reminder and MUST not reveal the hold to the custodian through Nextcloud.
- **FR-011**: While a custodian is held, deleting a file or folder or replacing a file MUST preserve the prior file contents without preventing the custodian's normal action. Manual removal from deleted files and automatic trash or version expiry MUST NOT remove held evidence or expire the custodian's held files or versions.
- **FR-012**: An account MUST remain held for as long as at least one active case holds it. Removing a custodian from one case or closing one case MUST NOT release another case's hold on that account.
- **FR-013**: When the last active hold on an account is released, normal trash and version expiry MUST resume on their next run, and preserved copies MUST be removed by the next nightly cleanup.
- **FR-014**: A search MUST let a case member select all or selected case custodians, installed file, calendar, and contact sources, and filters based on each source's searchable properties, including file content where full-text search is available.
- **FR-015**: Searches MUST run asynchronously and report completion, unavailability, or truncation for each affected custodian, including a reason when the source provides one.
- **FR-016**: A result set MUST retain one row per found item with its stable item reference, custodian, source, and selected source properties at search time. Case members MUST be able to rerun and delete result sets.
- **FR-017**: Each item reference MUST use the stable form `<provider>:<custodian user ID>:<item ID>` and MUST remain usable independently of a result set while the item is available to the case.
- **FR-018**: The item viewer MUST show the current item state, path, owner or custodian, size, checksum, created and modified dates, and available source properties. For files it MUST include available versions and sharing information; deleted files under active hold MUST resolve to preserved content.
- **FR-019**: Case members MUST be able to download an item's original content and apply standard or case-specific review tags to an item reference. Tags MUST be scoped to the case.
- **FR-020**: An export MUST be creatable from a result set, optionally filtered by review tag, or from a pasted list of up to 50,000 item references. Malformed, unknown, or unavailable references MUST be reported individually and MUST NOT be silently substituted or omitted.
- **FR-021**: An export MUST contain available native items organized by custodian and path and a CSV load file containing each item's reference, custodian, source, path, original name, size, SHA-256 checksum, created and modified dates, and review tags.
- **FR-022**: Export jobs MUST run asynchronously, be downloadable by the case team, and remain available for 30 days by default. Administrators MUST be able to configure export retention.
- **FR-023**: A case MUST support WebDAV, S3-compatible, and Relativity delivery destinations with a name, endpoint, and credentials appropriate to the destination. A destination may be marked as on-premises when the instance administrator has authorized its endpoint.
- **FR-024**: The system MUST apply the instance's outbound destination policy to connection tests, deliveries, and every redirect. Private-network access MUST require explicit instance-administrator authorization, including for destinations marked on-premises.
- **FR-025**: A case member MUST be able to test an approved destination using its configured credentials and see its response status and no more than 4 KB of response text.
- **FR-026**: A case member MUST be able to deliver an export to an approved destination. Failed deliveries MUST retry with backoff for up to 24 hours, with status and the latest limited response message visible to the case team.
- **FR-027**: Closing a case MUST release its custodians subject to other active holds and make the case read-only. Closed cases and their logs MUST remain available to authorized users indefinitely.
- **FR-028**: The case log MUST record case creation and closure, ownership and membership changes, custodian and hold changes, notices and acknowledgements, searches, item opens and downloads, review tags, exports, destination changes, and deliveries, including actor, action, subject, and time.
- **FR-029**: The instance audit log MUST record case creation and closure, ownership transfers, custodian additions and removals, holds placed and released, export creation, and deliveries.
- **FR-030**: Every export MUST include the case log as a CSV file.
- **FR-031**: Administration settings MUST provide a default hold type of notified, hold notice template, configurable reminder intervals, export retention, and preservation usage by account. Instance administrators MUST be able to grant the delegated eDiscovery manager role to a group.
- **FR-032**: Instance administrators MUST be able to list cases, list a case's custodians, and list held accounts for operational review.
- **FR-033**: Usage metrics MUST be disabled by default and collected only after the instance administrator opts in. Collected metrics MUST be aggregate case counts, held accounts, preserved storage, search durations and incompleteness, and delivery counts, without item content.

### Key Entities *(include if feature involves data)*

- **Case**: A legal or compliance matter with an owner, case team, status, default hold type, custodians, searches, review decisions, exports, destinations, and an activity history.
- **Case member**: An instance account authorized to work on a case, with owner privileges reserved for the case owner and instance administrators.
- **Custodian hold**: A case-specific relationship to an account, with a hold type, notice and acknowledgement state, and active period. An account may have concurrent holds from multiple cases.
- **Preserved item**: A prior file state retained while at least one active hold applies to its custodian, including its source identity, preservation reason, size, checksum, and time preserved.
- **Search and result set**: A saved search definition and its outcome, including selected custodians and sources, search status, item references, source properties, and incomplete-custodian reasons.
- **Item reference**: A stable identifier connecting an item in Nextcloud to its custodian and source, usable in review and exports.
- **Review tag**: A standard or case-specific review decision attached to an item reference within one case.
- **Export**: A time-limited package of selected native items, a load file, and the case activity log, with creation and download status.
- **Delivery destination and delivery**: An approved review-platform endpoint and a record of an export transfer, including status, attempts, and the latest limited response.
- **Case log entry**: A time-stamped record of a case action, actor, and subject, visible to the authorized case team and included with exports.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance exercises covering deletion, overwrite, manual trash removal, and expiry, 100% of file states changed during an active hold remain retrievable to authorized case members until the last applicable hold is released.
- **SC-002**: In authorization exercises across at least 100 allowed and disallowed case, result, item, and export requests, 100% of requests from users outside the case team or instance administrators are denied without disclosing case data.
- **SC-003**: In a reference dataset of 1,000 searchable items across files, calendars, and contacts, at least 95% of searches complete within five minutes, and every simulated unavailable or truncated custodian is identified as incomplete.
- **SC-004**: In export acceptance exercises, 100% of selected, available item references are either present in the export with matching SHA-256 checksums or explicitly reported as unavailable; no item is silently omitted.
- **SC-005**: In a usability evaluation, at least 90% of legal or compliance users complete the tasks of opening a case, placing a hold, finding an item, and preparing an export without administrator assistance.
- **SC-006**: Every action listed for the case log is represented in the case log, and every required administrative action is represented in the instance audit log in all acceptance exercises.

## Assumptions

- The feature is called **Case** in user-facing surfaces because that name tested better with most design partners; a case may also display the organization's matter number and terminology in its description.
- The open questions are resolved for this release as follows: reminders do not defer for out-of-office periods; the load file is CSV only; closed cases remain read-only and retained indefinitely; and case deletion is not available in the user interface.
- A reminder repeats every 14 days before acknowledgement and every 90 days after acknowledgement until the hold is released. Changing a hold from silent to notified sends a notice immediately; changing it to silent stops future notices and reminders but cannot retract a notice already sent.
- When a custodian has overlapping holds, preservation begins with the first active hold and continues until the last is released. Preserved copies must not outlive that final release beyond the next nightly cleanup.
- Full-text file search is available only when the corresponding search capability is installed. Missing or unavailable sources must be reported as incomplete rather than represented as a complete search.
- Private or on-premises delivery endpoints require explicit administrator authorization, and redirect targets must remain within the authorized outbound destination policy.
- The measurable five-minute search target is evaluated against a representative acceptance dataset of 1,000 items; actual completion time may vary with source size and provider availability.
- Version 1 covers custodians' home storage and the installed file, calendar, and contact search sources. It excludes mail, Talk, Deck, group folders, external storage, federated accounts, retention deletion policies, redaction, de-duplication, near-duplicate detection, and AI-assisted review.
