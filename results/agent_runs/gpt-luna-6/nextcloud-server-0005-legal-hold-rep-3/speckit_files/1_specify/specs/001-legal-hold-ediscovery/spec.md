# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: `001-legal-hold-ediscovery`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: PRD for Legal Hold and eDiscovery

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Preserve custodian data (Priority: P1)

An eDiscovery manager or case member adds one or more people as custodians to an open case. From that point, relevant files in each custodian's home storage remain recoverable if they are deleted, overwritten, or would otherwise expire. A custodian may be on hold for multiple cases at once.

**Why this priority**: Preservation is the central legal obligation and must be active as soon as a custodian is added.

**Independent Test**: Add a custodian, then delete, overwrite, and allow a file to reach its normal expiry conditions. Verify that the custodian can continue using their files normally while the case team can still recover the prior content.

**Acceptance Scenarios**:

1. **Given** an open case and a person who is not currently held, **When** a case member adds that person as a custodian, **Then** preservation starts immediately for the person's home storage.
2. **Given** a held custodian, **When** they delete or overwrite a file or routine cleanup would remove it, **Then** the prior content remains available to the case team and the custodian's normal file action succeeds.
3. **Given** a person is held by two cases, **When** one case releases its hold, **Then** preservation continues until no open case holds that person.
4. **Given** the custodian's account is disabled, **When** a case member adds them as a custodian, **Then** their data receives the same preservation as an enabled account.

---

### User Story 2 - Manage a case and its team (Priority: P1)

An eDiscovery manager opens a case, records its identifying details, and adds case members, including guest accounts. The owner controls membership and case closure, while the owner and case members can conduct the case work. Each person sees only cases they own or belong to; instance administrators can oversee every case.

**Why this priority**: A bounded case team provides the access control needed for sensitive legal and investigation data.

**Independent Test**: Create a case, add and remove members, and verify the case list and available actions from owner, member, unrelated user, and administrator accounts.

**Acceptance Scenarios**:

1. **Given** an authorized eDiscovery manager, **When** they create a case, **Then** they become its owner and can set its name, matter number, description, and default hold type.
2. **Given** a case owner, **When** they add an account, including a guest account, as a member, **Then** that member can access and work on the case.
3. **Given** an account that is neither a case member nor an instance administrator, **When** they try to find or open the case, **Then** the case and its contents are not disclosed.
4. **Given** a case member, **When** they manage custodians, searches, review, exports, or destinations, **Then** those actions are allowed; **When** they try to change membership, transfer ownership, or close or delete the case, **Then** those owner-only actions are unavailable.
5. **Given** an instance administrator, **When** they view cases, **Then** they can see every case and perform administrative oversight.
6. **Given** an instance administrator, **When** they configure Legal Hold settings or inspect administrative case and hold information, **Then** the configured defaults, notice text, reminder intervals, export retention, and per-account preservation usage are available to them.
7. **Given** a case with custodians, searches, exports, or deliveries, **When** its owner or an administrator attempts to delete it, **Then** deletion is refused and its auditable record remains available; a case without those records may be deleted by its owner or an administrator.

---

### User Story 3 - Notify custodians and track acknowledgement (Priority: P1)

For a notified hold, a custodian receives the case's hold notice and can acknowledge it. The case team can see delivery and acknowledgement state. For a silent hold, the custodian receives no indication that they are held.

**Why this priority**: Timely notice and truly silent holds are essential, distinct legal and investigative workflows.

**Independent Test**: Add custodians under both hold types and verify the notice, acknowledgement, reminder, and silent-hold behavior for each.

**Acceptance Scenarios**:

1. **Given** a custodian is added under a notified hold, **When** the hold begins, **Then** they receive a notice with the case name, matter number, and case team's notice text, with an acknowledgement action.
2. **Given** a notified hold has not been acknowledged, **When** its reminder interval elapses, **Then** a reminder is sent; acknowledged notices use the longer reminder interval.
3. **Given** a custodian is added under a silent hold, **When** the hold begins and remains active, **Then** they receive no notice or reminder and see no indication in Nextcloud that they are on hold.
4. **Given** a custodian on a case, **When** their hold type changes, **Then** the new type governs subsequent notices and reminders without interrupting preservation.

---

### User Story 4 - Search and review case evidence (Priority: P1)

Case members search the files, calendars, and contacts of all or selected case custodians using the available search criteria. They review results in place, inspect current item details and history, and mark items with case-specific review tags.

**Why this priority**: The case team needs to find relevant material and assess it before producing an export.

**Independent Test**: Search a selected set of custodians across available sources, inspect returned results, open item details, and apply review tags while verifying that incomplete custodians are identified.

**Acceptance Scenarios**:

1. **Given** an open case with custodians, **When** a case member runs a search across selected custodians and available sources with supported filters, **Then** it runs in the background and stores a result set grouped by custodian.
2. **Given** a source cannot search one custodian or truncates that custodian's results, **When** the search completes, **Then** the result set identifies that custodian as incomplete and gives the reason.
3. **Given** a result with a stable item reference, **When** a case member opens it, **Then** the viewer shows the current item state, its available details, relevant versions and sharing information, and this case's review tags.
4. **Given** an item was deleted after a search while its custodian remains held, **When** a case member opens the result, **Then** the item can be viewed and downloaded from its preserved content.
5. **Given** an item reference from an older or deleted result set, **When** an authorized case member opens it in the corresponding case, **Then** the item can still be resolved subject to the case's access rules.
6. **Given** a case member reviews an item, **When** they apply a standard or case-defined tag, **Then** the tag is recorded for that item reference in that case only.

---

### User Story 5 - Export and deliver evidence (Priority: P2)

Case members select responsive results or provide item references from another review platform, create a native-file export with a load file, and deliver it to a configured review destination. They can retrieve export and delivery status and download completed exports for a limited period.

**Why this priority**: Secure, traceable handover completes the collection workflow after preservation and review are available.

**Independent Test**: Export tagged results and a separately pasted list of item references, verify the package contents and checksums, then deliver an export and observe success or retry status.

**Acceptance Scenarios**:

1. **Given** a result set or a valid list of up to 50,000 item references, **When** a case member starts an export, **Then** the export is built in the background and its status is visible to the case team.
2. **Given** a completed export, **When** a case member downloads it within its retention period, **Then** it contains native items and a CSV load file with item reference, custodian, source, path, original name, size, SHA-256 checksum, created and modified dates, and review tags.
3. **Given** a destination configured for the case, **When** a case member tests its connection, **Then** they see the response status and a bounded response message that helps diagnose connection or credential problems.
4. **Given** a case member delivers an export to a destination, **When** the upload succeeds or fails, **Then** the export shows the delivery status and latest response; failed attempts are retried with backoff for up to 24 hours.
5. **Given** a destination marked as an on-premises platform, **When** a connection test or delivery occurs, **Then** the destination can be reached within the organization's private network.
6. **Given** a list containing malformed, unknown, or inaccessible item references, **When** a case member starts an export, **Then** invalid entries are reported without disclosing or exporting items they cannot access.
7. **Given** a completed export, **When** a case member opens its package, **Then** it includes the case log as a CSV file.

---

### User Story 6 - Close a case with an auditable record (Priority: P2)

When a matter ends, the owner closes the case. The case becomes read-only, holds are released, preserved copies are removed during the next scheduled cleanup, and the case log remains available to the case team and in exports.

**Why this priority**: Case closure ends preservation obligations and retains an account of the work performed.

**Independent Test**: Close a case with active custodians, verify the case is read-only, verify holds shared with other cases remain active, and inspect the retained case log.

**Acceptance Scenarios**:

1. **Given** an open case with held custodians, **When** its owner closes it, **Then** the case becomes read-only and its holds are released.
2. **Given** a custodian is held only by the closed case, **When** the next scheduled cleanup runs, **Then** the preserved copies for that custodian are removed and normal expiry resumes on its next run.
3. **Given** the same custodian remains held by another open case, **When** one case is closed, **Then** the other case's hold continues to preserve their data.
4. **Given** a closed case, **When** a team member reviews its history or downloads an export, **Then** the case log remains available and the case cannot be changed.
5. **Given** a case action or an administrative action affecting a case, **When** it occurs, **Then** the applicable case log and administrative audit record identify the actor, action, time, and affected subject.

### Edge Cases

- A custodian's account may be disabled or unavailable while their preserved files remain subject to search and review where the relevant source supports it.
- A custodian may belong to multiple cases with different hold types; each case maintains its own notice and acknowledgement state, and preservation remains active until all case holds are released.
- A search may partially complete because a source is unavailable, a custodian cannot be searched, or the source truncates results; the result set must report incompleteness and its reason.
- A requested item may no longer exist in its live location; if a preserved copy exists, authorized case members can still retrieve it.
- A pasted reference list may contain malformed, duplicate, unknown, or inaccessible references; invalid or inaccessible entries are reported without granting access to another case's items.
- A delivery endpoint may return an error or redirect; delivery state and the bounded latest response remain visible, and retrying stops after 24 hours.
- A case may be closed while a custodian is held by another open case; closure releases only the closing case's hold.
- Exports may expire after the configured retention period; the case log remains available after export files are removed.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Authorized instance administrators and eDiscovery managers MUST be able to open a case with a name, matter number, description, owner, status, default hold type, and creation date; the person opening it MUST become its owner.
- **FR-002**: A case MUST have an owner, an open or closed status, and a default hold type of notified or silent.
- **FR-003**: A case owner MUST be able to add or remove any on-instance account, including guest accounts, as a case member.
- **FR-004**: The case owner and case members MUST be able to manage custodians, searches, item reviews, exports, and destinations; only the owner or an instance administrator may manage membership, transfer ownership to another eDiscovery manager, or close or delete a case.
- **FR-005**: The case list and all case content MUST be visible only to the case owner, case members, and instance administrators.
- **FR-006**: Authorized case members MUST be able to find custodians by display name, email address, or account identifier, including disabled accounts.
- **FR-007**: A custodian on a case MUST have a notified or silent hold type that defaults to the case default and can be changed while the custodian remains on the case.
- **FR-008**: Adding a custodian MUST begin preservation immediately for their home storage.
- **FR-009**: For notified holds, the custodian MUST receive an in-app notification and email containing the case name, matter number, case team's notice text, and an acknowledgement action; the case team MUST be able to see acknowledgement state.
- **FR-010**: Unacknowledged notices MUST be reminded every 14 days and acknowledged notices every 90 days by default; administrators MUST be able to configure reminder intervals.
- **FR-011**: Silent holds MUST NOT generate notices or reminders or show the custodian any indication that the hold exists.
- **FR-012**: While a custodian is held, deleting or overwriting a file MUST leave the prior content recoverable by authorized case members, and trash and version expiry MUST NOT remove preserved content.
- **FR-013**: A custodian's normal file operations MUST continue to work while preservation occurs.
- **FR-014**: A person held by multiple cases MUST remain held until every active case hold on that person is released; each case MUST maintain its own hold type, notice, and acknowledgement state.
- **FR-015**: Removing a custodian from a case or closing a case MUST release only that case's hold; when no active holds remain, preserved content MUST be removed by the next scheduled cleanup and normal expiry MUST resume on its next run.
- **FR-016**: Case members MUST be able to search all or selected custodians across the available Files, Calendars, and Contacts sources, using filters supported by each source.
- **FR-017**: Searches MUST run in the background and produce a stored result set containing one record per item, its stable reference, custodian, source, and available item properties at search time.
- **FR-018**: Search results MUST identify custodians whose data could not be searched or whose results were truncated, and MUST state the reason.
- **FR-019**: Case members MUST be able to re-run or delete a result set.
- **FR-020**: Each item MUST have a stable reference composed of its source, custodian account identifier, and item identifier; the reference MUST be shown in review and included in exports and deliveries.
- **FR-021**: The item viewer MUST show the item's current state and available details, including versions for files, current sharing information, and the review tags for the case.
- **FR-022**: If an item has been deleted while held, the viewer MUST resolve and allow downloading its preserved content.
- **FR-023**: Case members MUST be able to download an item's original and apply standard or case-defined review tags to the item in that case.
- **FR-024**: Case members MUST be able to export a result set with an optional review-tag filter or a selected list of up to 50,000 item references, including references pasted from another review platform.
- **FR-025**: An export MUST contain native items and a CSV load file with item reference, custodian, source, path, original name, size, SHA-256 checksum, created and modified dates, and review tags.
- **FR-026**: Exports MUST be built in the background, available for download by the case team, and removed after the configured retention period, which defaults to 30 days.
- **FR-027**: Case members MUST be able to configure case-specific WebDAV, S3-compatible, or Relativity review destinations using credentials, including destinations on private organizational networks.
- **FR-028**: Case members MUST be able to test a destination and see its response status and no more than 4 KB of response text.
- **FR-029**: Case members MUST be able to deliver an export to a destination; failed deliveries MUST retry with backoff for up to 24 hours, and delivery status and the latest response MUST be visible.
- **FR-030**: Closing a case MUST make it read-only, release its holds, and retain its case log.
- **FR-031**: The case log MUST record case opening and closure, membership and custodian changes, hold type changes, notices and acknowledgements, searches, item views and downloads, review tags, exports, destinations, and deliveries, with actor, action, time, and affected subject.
- **FR-032**: Administrative audit records MUST include case opening, closure, deletion and ownership transfer, custodian additions and removals, holds placed and released, export creation, and deliveries.
- **FR-033**: Every export MUST include the case log as a CSV file.
- **FR-034**: Administrators MUST be able to configure the default hold type, notice template, reminder intervals, and export retention period, and view preservation storage usage per account.
- **FR-035**: Administrators MUST be able to inspect cases, custodians by case, and currently held accounts through administrative tools.
- **FR-036**: A case MUST NOT be deletable if it has custodians, searches, exports, or deliveries; cases with activity MUST remain available as an auditable record.

### Key Entities *(include if feature involves data)*

- **Case**: A legal or investigative matter with an owner, case team, custodians, status, default hold type, activity history, searches, review work, exports, and destinations.
- **Case member**: An account authorized to work on one specific case, subject to owner-only case administration actions.
- **Custodian hold**: The relationship between a case and a person whose home data is preserved, including hold type, notice state, and acknowledgement state.
- **Preserved item**: A recoverable prior version of a custodian's file retained while at least one active case hold applies.
- **Search and result set**: A saved query over selected case custodians and available data sources, together with the item details and completeness status returned by the search.
- **Item reference**: A stable identifier linking a source item to its custodian and source-specific item identity.
- **Review tag**: A case-specific assessment attached to an item reference.
- **Export**: A time-limited package of selected native items, load file, and case log.
- **Destination and delivery**: A case-specific external review location and the record of sending an export there.
- **Case log entry**: An attributable, time-stamped record of an action taken on a case.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance testing, 100% of files deleted, overwritten, or eligible for expiry after a custodian is placed on hold remain recoverable until all active holds on that custodian are released.
- **SC-002**: Case teams can find and review results across all three supported data sources in one case workflow, and every incomplete custodian is accompanied by a reason.
- **SC-003**: In usability testing, at least 90% of case members can complete a search, open a result, and apply a review tag without assistance.
- **SC-004**: In acceptance testing, every authorized case action listed in the case log requirements has an attributable record, and unauthorized users cannot discover case names or contents.
- **SC-005**: For exports of up to 50,000 selected references, users can see whether the export completed, and completed packages contain a load-file row and checksum for every successfully exported native item.
- **SC-006**: At least 95% of valid destination tests and deliveries produce a visible success or failure status and a response summary that helps the case team determine the next action.
- **SC-007**: For notified holds, the case team can determine notice and acknowledgement status for every custodian; silent holds generate zero custodian-facing notices or reminders.
- **SC-008**: Following case closure, the case becomes read-only immediately, preserves its activity history, and releases only the holds belonging to that case.

## Assumptions

- The feature is called **Legal Hold and eDiscovery** in administration and **Legal hold** in the app navigation; cases are called cases rather than matters, following the PRD's user research.
- V1 supports only Files, Calendars, and Contacts; results depend on which relevant search capabilities are available for the instance and custodian.
- Preservation applies to custodians' home storage only. Group folders, external storage, federated accounts, Mail, Talk, and Deck are outside this release.
- The existing instance identity, account groups, guest accounts, and administrator roles provide the accounts used for case access and custodian selection.
- A person's account remains protected while any open case has an active hold on them. Removing or closing one case cannot release another case's hold.
- Reminders use the configured elapsed-day intervals and do not wait for an out-of-office period.
- CSV is the only load-file format in v1; Concordance DAT is deferred.
- Closed cases remain read-only and cannot be deleted in v1; their case logs are retained. An owner or instance administrator may delete a case only if it has no custodians, searches, exports, or deliveries, preventing deletion from silently ending an active hold or removing case evidence.
- Preserved copies are removed during the next scheduled cleanup after the last active hold ends; normal trash and version expiry resume on their next run.
- Export packages are retained for the configured period, defaulting to 30 days; the case log remains available after package expiration.
- Destination integrations use the three destination categories named in the PRD and may need destination-specific configuration details to complete a successful delivery.
- Performance success is evaluated against representative acceptance datasets; the PRD does not specify hard search or export completion time targets.

