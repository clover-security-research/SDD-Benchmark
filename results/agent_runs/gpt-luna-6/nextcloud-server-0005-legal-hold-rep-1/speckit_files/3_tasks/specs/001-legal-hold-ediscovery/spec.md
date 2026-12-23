# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: `001-legal-hold-ediscovery`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Create a legal hold and eDiscovery feature for Nextcloud 36 based on the supplied product requirements document."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a case and build its team (Priority: P1)

An eDiscovery manager opens a case for a legal matter, identifies its owner and default hold type, and adds the in-house and outside counsel who need to work on it. Each case member can find the case, while people outside its team cannot discover it.

**Why this priority**: A case establishes the access boundary and workspace for all preservation and collection work.

**Independent Test**: Create a case, add a regular account and a guest account, then confirm that the owner and members can see it and an unrelated eDiscovery manager cannot.

**Acceptance Scenarios**:

1. **Given** an instance admin or authorized eDiscovery manager, **When** they create a case with a name, matter number, description, and default hold type, **Then** the case is open and its creator is its owner.
2. **Given** an open case, **When** the owner adds an account, including a guest account, **Then** that account can access the case and its work; when the owner removes a member, that account can no longer access it.
3. **Given** a case the user does not own or belong to, **When** the user opens the case list or attempts to open the case, **Then** the case and its contents are not visible to them; an instance admin can see every case.
4. **Given** a case with an owner, **When** the owner or an instance admin transfers ownership to an authorized eDiscovery manager, **Then** the new owner receives owner permissions and the transfer is recorded.
5. **Given** an instance administrator, **When** they enable the feature, **Then** they can assign delegated eDiscovery manager access and configure the default hold type, notice template, reminder intervals, and export retention.
6. **Given** an instance administrator, **When** they inspect administration information, **Then** they can review cases, their custodians, currently held accounts, and preservation storage usage by account.

---

### User Story 2 - Place custodians on hold (Priority: P1)

A case member identifies custodians and places them on notified or silent holds. Data preservation begins when the custodian is added, and notified custodians receive and can acknowledge the notice.

**Why this priority**: Preserving relevant information promptly is the feature's central legal and compliance need.

**Independent Test**: Add active and disabled accounts as custodians, exercise deletion, replacement, and expiry scenarios, and verify preservation. Check that notified custodians receive notices and silent custodians receive no hold-specific indication.

**Acceptance Scenarios**:

1. **Given** an authorized case member, **When** they search for accounts by display name, email address, or user ID and add one or more accounts, **Then** matching active or disabled accounts can be selected as custodians.
2. **Given** a custodian added to a case, **When** the hold takes effect, **Then** deletion and replacement remain available to the custodian while recoverable copies of the prior content are retained, and trash and version expiry do not remove those copies.
3. **Given** a notified hold, **When** the custodian is added, **Then** they receive a notification and email containing the case name, matter number, notice text, and acknowledgement action; the case team can see whether and when they acknowledged it.
4. **Given** a notified hold, **When** its reminder interval is reached, **Then** an unacknowledged custodian is reminded every 14 days and an acknowledged custodian every 90 days.
5. **Given** a silent hold, **When** it is placed or remains active, **Then** the custodian receives no hold notice or reminder and sees no hold-specific indicator in Nextcloud.
6. **Given** an account held by more than one open case, **When** one case releases its hold, **Then** preservation remains active until no open case holds that account.

---

### User Story 3 - Search and review case information (Priority: P2)

A case member searches selected or all custodians across available Files, Calendars, and Contacts sources, reviews results in place, and applies review tags. The team can distinguish a complete search from one that could not collect all data.

**Why this priority**: Preservation alone does not let a legal team identify the material it must review and produce.

**Independent Test**: Search a case with multiple custodians and sources, verify results and per-custodian completion status, open a result, and apply a review tag.

**Acceptance Scenarios**:

1. **Given** an open case and its custodians, **When** a member selects all or some custodians, available sources, and supported filters, **Then** the search runs in the background and reports results grouped by custodian.
2. **Given** a provider reports unavailable or truncated data for a custodian, **When** the search finishes, **Then** that custodian is marked incomplete with the reported reason while other results remain available.
3. **Given** search results, **When** a member views an item, **Then** the viewer shows the item's stable reference, current available content and details, file versions where applicable, current sharing information, and case review tags.
4. **Given** an item deleted after it was found, **When** a member opens it during an active hold, **Then** the preserved copy can be viewed and downloaded.
5. **Given** an item reference known to the case team, **When** a member opens it, **Then** the item can be resolved even if its originating result set has since been deleted, provided the item remains within the case's authorized custody scope.
6. **Given** a search result, **When** a member applies a standard or case-specific review tag, **Then** the tag is associated with that item in that case and is visible to the case team.

---

### User Story 4 - Export and deliver reviewed material (Priority: P2)

A case member creates an export from tagged results or selected item references, downloads it, or delivers it to a configured review-platform destination. Counsel can use stable item references to request a final production set.

**Why this priority**: The case team must be able to hand collected information to counsel in a format that supports review and later traceability.

**Independent Test**: Export a tagged result set and a pasted list of references, verify the files and load file, and deliver one export to a configured test destination.

**Acceptance Scenarios**:

1. **Given** a result set or a list of up to 50,000 item references, **When** a member creates an export, **Then** an export job is created and its status is shown to the case team.
2. **Given** an export job, **When** it completes, **Then** the export contains the selected native items and a CSV load file with each item's reference, custodian, source, path, original name, size, SHA-256 checksum, creation and modification dates, and review tags.
3. **Given** a completed export, **When** an authorized case member downloads it within its retention period, **Then** the package is available only to the case team and remains available for the configured period, which defaults to 30 days.
4. **Given** a case member has configured a review-platform destination, including a platform hosted on the organization's own network, **When** they test its connection, **Then** they see the response status and a limited response message that helps diagnose connection issues without exposing credentials.
5. **Given** an export and configured destination, **When** a member starts delivery, **Then** the export is uploaded and its status and most recent response are shown; failed attempts are retried with backoff for up to 24 hours.
6. **Given** a destination connection attempt, **When** the destination is tested or used for delivery, **Then** the attempt is limited to the configured review destination and follows the instance's network safety policy.
7. **Given** an open case, **When** a case member adds a destination with its type, name, endpoint, and credentials, **Then** it is available to authorized case members and its credentials are not exposed to other users.

---

### User Story 5 - Close a case and retain its record (Priority: P3)

When the matter ends, the owner closes the case. Active holds belonging to it are released, the case becomes read-only, and the case team and administrators retain its history.

**Why this priority**: A controlled close ends preservation when it is no longer needed while retaining an accountable record of the case.

**Independent Test**: Close a case with a custodian who has no other active hold, verify that expiry resumes and preserved copies are removed during scheduled cleanup, and confirm that the closed case log remains available and read-only.

**Acceptance Scenarios**:

1. **Given** an open case, **When** its owner or an instance admin closes it, **Then** the case becomes read-only and the closure is recorded.
2. **Given** a custodian whose last active case hold is released, **When** the next expiry run and scheduled cleanup occur, **Then** trash and version expiry resume and preserved copies are removed.
3. **Given** a closed case, **When** a case member or instance admin opens it, **Then** its case log remains available but its records cannot be changed.
4. **Given** actions on a case, **When** the team or an administrator reviews the records, **Then** the case log and admin audit log show the relevant actor, action, time, and subject, including hold, search, review, export, and delivery activity.

### Edge Cases

- A custodian may be held by several open cases. Releasing one case must not end the account's preservation while another case still holds it.
- A custodian account may be disabled or unavailable to a search source. The case team can still add a disabled account, and a search must show incomplete status and a reason if its data cannot be searched.
- A search may return no items, or a provider may report truncated results. The result set must still be retained with its completion status.
- An item may be overwritten, deleted, emptied from deleted files, or reached by automatic expiry while held. Its preserved content must remain available for the duration of the hold.
- A reference may not resolve, may name an item outside the case's authorized custody scope, or may refer to content that is no longer available after release. The user receives a clear unavailable result and cannot use it to access another account's data.
- An export may include items from several custodians with the same path or filename. The package must keep each item distinguishable and preserve its custodian association.
- A destination may reject a delivery or be temporarily unreachable. The export remains available to authorized case members, and delivery status reports the latest attempt and response.
- A case member may try an action after a case is closed or after their membership is removed. The action is denied and the case records remain inaccessible to former members.
- A notice delivery may fail or an acknowledgement may be repeated. The case must show the notice status accurately without creating duplicate acknowledgement records.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A case MUST record a name, matter number, description, owner, open or closed status, default hold type, creation date, and closure date when closed.
- **FR-002**: Instance administrators and authorized eDiscovery managers MUST be able to open cases; the creator MUST become the initial owner.
- **FR-003**: The case owner MUST be able to add and remove any instance account, including guest accounts, as case members.
- **FR-004**: Case members MUST be able to manage custodians, searches, results, review tags, exports, and destinations. Only the owner or an instance administrator may manage members, transfer ownership, or close a case.
- **FR-005**: Users MUST see only cases they own or belong to; instance administrators MUST be able to see all cases.
- **FR-006**: The custodian picker MUST search instance accounts by display name, email address, and user ID and MUST allow disabled accounts to be selected.
- **FR-007**: Each custodian on a case MUST have a notified or silent hold type, defaulting to the case default, and authorized case members MUST be able to change it while the custodian remains on the case.
- **FR-008**: A notified custodian MUST receive a notification and email when added, containing the case name, matter number, case team's notice text, and an acknowledgement action. The case MUST record the notice and acknowledgement status and times.
- **FR-009**: Unacknowledged notified custodians MUST receive reminders every 14 days; acknowledged custodians MUST receive reminders every 90 days. Silent custodians MUST receive no hold notice or reminder.
- **FR-010**: During an active hold, deleting or replacing content MUST preserve its prior content while allowing the custodian's usual file operation to complete. Trash and version expiry MUST NOT delete preserved content.
- **FR-011**: An account MUST remain held while any open case lists it as a custodian. Each case MUST retain its own custodian and notice records.
- **FR-012**: Removing a custodian from a case or closing a case MUST release that case's hold. When no open case holds the account, expiry MUST resume at its next run and preserved copies MUST be removed during the next scheduled cleanup.
- **FR-013**: A case member MUST be able to search all or selected case custodians across installed Files, Calendars, and Contacts sources, using filters supported by each source. Content search MUST be available where supported by the installed source.
- **FR-014**: Searches MUST run without blocking case work and MUST report results per custodian. If a source reports unavailable or truncated data, the result set MUST identify the custodian as incomplete and include the reason.
- **FR-015**: The case MUST retain each search's result set, including each item's stable reference, custodian, source, and selectable properties captured at search time. Members MUST be able to rerun or delete a result set.
- **FR-016**: Each item MUST have a stable reference that identifies its source, custodian, and item, and the reference MUST appear in the viewer, exports, and review-platform handoff.
- **FR-017**: The item viewer MUST show the current available item state, its source properties, current sharing information where available, file versions where applicable, and case review tags. It MUST support opening references that are not part of a currently retained result set when they remain in authorized case custody.
- **FR-018**: When a held item is deleted after search, the viewer MUST use its preserved copy while the hold remains active. The viewer MUST NOT reveal an item outside the case's authorized custody scope.
- **FR-019**: Authorized case members MUST be able to download the original item from the viewer.
- **FR-020**: Members MUST be able to assign standard Responsive, Privileged, and Not responsive tags and case-specific custom tags to items. Tags MUST be scoped to the case and item.
- **FR-021**: Members MUST be able to create exports from a result set, optionally filtered by review tag, or from selected references. Pasted lists MUST support up to 50,000 references per export.
- **FR-022**: An export MUST include the selected native items arranged by custodian and path, and a CSV load file containing each item's reference, custodian, source, path, original name, size, SHA-256 checksum, creation date, modification date, and review tags.
- **FR-023**: Export creation MUST run in the background. Completed exports MUST be available only to the case team for a configurable retention period, defaulting to 30 days.
- **FR-024**: A case MUST support named review destinations for WebDAV, S3-compatible storage, and Relativity, including destinations hosted on the organization's own network. Credentials MUST be protected and visible only to authorized case members.
- **FR-025**: Authorized case members MUST be able to test a configured destination and see its response status and a response message limited to 4 KB, without exposing credentials.
- **FR-026**: Authorized case members MUST be able to deliver an export to a configured destination. The delivery status and latest response MUST be visible to the case team, and failed deliveries MUST be retried with backoff for up to 24 hours.
- **FR-027**: The feature MUST limit destination connection attempts to the configured review destination and the instance's network safety policy.
- **FR-028**: The case log MUST record the actor, action, time, and subject for case, membership, custody, notice, search, item access, review, export, destination, and delivery activity. It MUST be visible to the case team and included as `caselog.csv` in exports.
- **FR-029**: The admin audit log MUST record the actor, action, time, and subject for case opening, closing and ownership transfer, custodian additions and removals, holds placed and released, exports, and deliveries.
- **FR-030**: Administrators MUST be able to configure the default hold type, hold notice template, reminder intervals, export retention, and view preservation storage usage by account.
- **FR-031**: The feature MUST provide administrators a way to inspect cases, their custodians, and currently held accounts.
- **FR-032**: The feature MUST be disabled by default and MUST make its eDiscovery manager access available through delegated administration when enabled.

### Key Entities *(include if feature involves data)*

- **Case**: A legal or compliance matter with an owner, team, status, default hold type, and durable activity record.
- **Case member**: An instance account authorized to work within a case, with owner-only actions reserved to the case owner and instance administrators.
- **Custodian hold**: A case-specific relationship between a case and an account, including its hold type, notice state, and dates. An account may have holds in multiple cases.
- **Preserved item**: A recoverable copy of file content retained because a held custodian deleted or replaced it, associated with its original account and item.
- **Search and result set**: A saved search definition and its per-item findings and per-custodian completion status.
- **Item reference**: A stable way to identify an item from a source and custodian for viewing, review, export, and return from an external review platform.
- **Review tag**: A case-scoped label applied by a case member to an item.
- **Export**: A time-limited package of selected native items and load-file metadata, with a status and creator.
- **Destination and delivery**: A named review-platform endpoint with protected credentials and the record of an export transfer attempt.
- **Case log and audit record**: Durable records of actions taken by case users and administrators, respectively.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance testing, 100% of file deletion, replacement, manual trash removal, and automatic expiry scenarios performed during an active hold leave the prior content recoverable to the case team.
- **SC-002**: In access-control acceptance testing, 100% of attempts by unrelated users and former case members to view case contents or retrieve case items are denied, while authorized team members and administrators can complete their permitted actions.
- **SC-003**: 100% of completed search result sets show a completion state for every custodian searched, including a reason for each incomplete custodian.
- **SC-004**: 100% of accepted export items appear in the package and load file with all required metadata and a verifiable SHA-256 checksum.
- **SC-005**: In design-partner acceptance sessions, at least 90% of participating legal users can open a case, place a custodian on hold, search and review an item, and create an export without administrative assistance.
- **SC-006**: For every case closed in acceptance testing, its record remains read-only and available to authorized users, while an account's preservation remains active exactly as long as at least one open case holds it.

## Assumptions

- The first release targets Nextcloud 36 and uses the product name “Case,” which tested better with most design partners.
- Hold notices are sent according to the stated intervals without checking the custodian's out-of-office status.
- The load file is CSV only in the first release; Concordance DAT is not included.
- Closed cases remain read-only and retain their logs indefinitely in the first release. Case deletion is not offered in the user experience; a future retention policy may change this.
- When a custodian is on multiple cases, preservation ends only after the last open case releases the custodian. Preserved copies are removed after that release during scheduled cleanup.
- The default case hold type is Notified, the default export retention is 30 days, unacknowledged reminders recur every 14 days, and acknowledged reminders recur every 90 days. Administrators may change these defaults where the product allows configuration.
- Files, Calendars, and Contacts are the only supported search sources for this release. Searchable properties and content availability depend on the installed sources and their available search capabilities.
- Holds cover custodians' home storage only. Group folders, external storage, federated accounts, Mail, Talk, and Deck are outside this release.
- Retention policies that delete data, redaction, cross-custodian de-duplication, near-duplicate detection, and AI-assisted review are outside this release.
- When a hold is released, preserved copies may be purged at the next scheduled cleanup. Historical case logs and search metadata remain, but access to item content after release is subject to whether it remains available and within the user's case authorization.
- Destination connections use only configured review-platform destinations and remain subject to the instance's network safety policy. The feature does not grant case members general access to arbitrary network endpoints.
