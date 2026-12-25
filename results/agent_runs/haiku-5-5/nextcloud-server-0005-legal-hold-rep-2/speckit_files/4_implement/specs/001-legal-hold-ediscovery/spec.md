# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: `001-legal-hold-ediscovery` (no branch created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Legal Hold and eDiscovery' (Draft v0.6, 4 December 2026)."

**Source**: PRD "Legal Hold and eDiscovery" (Draft v0.6). PRD requirement IDs (FR-1 to FR-27) are cited in brackets for traceability.

## Summary

Organisations facing a lawsuit, a regulator's request or an internal investigation must preserve what the people involved have stored in Nextcloud and later find and hand over the relevant items. Today this is done by hand (instance-wide trash and version expiry is turned off, home folders are copied to external disks). This feature lets legal teams open a **case** in Nextcloud, add **custodians** and place them on **hold**, so that nothing they delete or overwrite in Files is lost while the hold lasts. Case teams then search files, calendars and contacts across the custodians, review items in place, export them with a load file and checksums, and deliver the export to an external review platform. Every action is recorded in a case log and in the admin audit log.

## Clarifications

### Session 2026-12-24

No live clarification was possible. The open questions in PRD §13 and the internal contradictions found in the PRD were resolved as the decisions recorded in the Assumptions section (see A-1 to A-8). No [NEEDS CLARIFICATION] markers remain.

## User Scenarios & Testing *(mandatory)*

The stories follow the milestones of the PRD: P1 covers cases, holds and preservation; P2 covers search, review and export; P3 covers delivery to review platforms. Each story can be tested on its own.

### User Story 1 - Preserve a custodian's data from the moment of hold (Priority: P1)

An eDiscovery manager opens a case, adds custodians and places them on hold. From that moment, anything a custodian deletes or overwrites in Files is kept as a preserved copy, and trash and version expiry no longer remove data for that account. When the custodian is removed or the case is closed, the hold ends and the preserved data is cleaned up.

**Why this priority**: Preservation is the legal core of the feature. Without it, nothing else is defensible, and it is the feature most often requested in lost deals.

**Independent Test**: Create a case, add one custodian as a notified hold, have the custodian delete a file and overwrite another, run the trash and version expiry jobs, then confirm both previous states can be retrieved by the case team. Remove the custodian and confirm expiry resumes and the preserved copies are removed by the next nightly cleanup.

**Acceptance Scenarios**:

1. **Given** a case with default hold type *notified*, **When** the eDiscovery manager adds a custodian, **Then** the custodian is on hold immediately and receives one notification and one email with the case name, matter number, the case team's hold text and an **Acknowledge** button.
2. **Given** a held custodian, **When** they delete a file in Files, **Then** the file moves to *Deleted files* as usual and a preserved copy of its content at the time of deletion is kept.
3. **Given** a held custodian, **When** they overwrite a file, **Then** the previous content is kept as a preserved copy, even if version expiry would otherwise remove it.
4. **Given** a held custodian with preserved copies, **When** they empty *Deleted files*, delete single items from it, or the automatic trash and version expiry runs, **Then** no preserved copy is removed and the expiry runs do not remove data for that account.
5. **Given** a custodian added to a case with hold type *silent*, **When** the hold is placed, **Then** no notification, email or reminder is sent to the custodian.
6. **Given** a custodian on a notified hold, **When** they acknowledge the notice, **Then** the acknowledgement time is shown on the case and the next reminder moves to the 90-day interval.
7. **Given** a custodian who is unacknowledged, **When** 14 days pass since the last notice, **Then** a reminder is sent.
8. **Given** a custodian on hold in two cases, **When** one case removes them, **Then** the account stays on hold because the other case still holds it, and the first case's reminders and notices stop.
9. **Given** a custodian who is the only holding case's custodian, **When** the case is closed or the custodian is removed, **Then** the hold on the account is released, trash and version expiry resume on their next run, and the account's preserved copies are removed by the next nightly cleanup.
10. **Given** a held account whose *Legal hold* tag is set on files, **When** the custodian views those files in Files, **Then** the tag is visible only for notified holds (see A-6), and the custodian cannot add or remove it.

---

### User Story 2 - Work on a case as a team with need-to-know access (Priority: P1)

An eDiscovery manager opens a case and adds case members, including outside counsel through guest accounts. Only the case owner, case members and instance admins can see the case, its custodians, its results and its log. Other eDiscovery managers do not see the case.

**Why this priority**: Case confidentiality is a stated legal requirement (G5). Outside counsel must be able to work without a ticket to the Nextcloud admin.

**Independent Test**: Create two cases with different owners and members, including a guest account. Verify that each user sees only the cases they own or are a member of, that direct links to the other case are refused, and that an admin sees both.

**Acceptance Scenarios**:

1. **Given** an instance admin or a member of the eDiscovery delegated admin group, **When** they open a case, **Then** they become its owner.
2. **Given** a case owner, **When** they add a guest account as a case member, **Then** the guest can open the case and perform every case action except managing members, closing, deleting or handing over the case.
3. **Given** a case member who is not the owner, **When** they try to add or remove members, close, delete or hand over the case, **Then** the action is refused and the refusal is recorded in neither the case log nor the audit log as a success.
4. **Given** two eDiscovery managers each with their own case, **When** either opens the case list, **Then** only their own cases are shown.
5. **Given** a user who is not an owner, member or admin, **When** they request the URL of a case, its custodians, its results, an item in it or its log, **Then** the request is refused without revealing that the case exists.
6. **Given** a case owner, **When** they hand the case over to another eDiscovery manager, **Then** the new person becomes owner and the change is logged.

---

### User Story 3 - Search custodians' data and review items in place (Priority: P2)

A case member runs a search across the custodians of a case. The search covers files, calendars and contacts through the account-scoped search providers, runs in the background and is stored as a result set on the case. Reviewers open an item in an item viewer, see its current state, versions and sharing, and tag it.

**Why this priority**: Finding relevant material is the second step of every matter, and it makes the preserved data usable.

**Independent Test**: With two custodians who have files and calendar events matching a term, run a search restricted to files and calendars within a date range. Verify the result set lists items grouped by custodian, that each item opens in the viewer by its reference, and that a review tag is stored for that case.

**Acceptance Scenarios**:

1. **Given** a case with custodians, **When** a case member starts a search with scope *all custodians*, sources *Files* and *Calendars*, a modified date range and a text term, **Then** the search runs in the background and the result set appears on the case grouped by custodian.
2. **Given** a search where one custodian's data cannot be read by a provider, **When** the search finishes, **Then** that custodian is marked *incomplete* on the result set with the reason, and the other custodians' results are complete.
3. **Given** a result set, **When** a case member opens an item, **Then** the viewer shows preview, all selectable and detail properties (path, owner, size, checksum, dates), versions for files, sharing status and the case's review tags.
4. **Given** an item whose file changed or was shared after the search, **When** it is opened in the viewer, **Then** the viewer shows the current version and current sharing, not the state at search time.
5. **Given** an item that was deleted by its custodian after the search, **When** it is opened, **Then** the viewer shows its preserved copy and says so.
6. **Given** a reviewer, **When** they mark an item *Responsive*, *Privileged* or *Not responsive*, or add a custom tag, **Then** the tag is stored for that case and item reference, and the action is recorded in the case log.
7. **Given** a result set, **When** a case member re-runs it or deletes it, **Then** the result set is replaced or removed, and the review tags stored for its items are kept.

---

### User Story 4 - Export natives with a load file (Priority: P2)

A case member creates an export from a result set, optionally filtered by review tag, or from a list of item references pasted from a review platform. The export is built in the background and contains the native files and a load file with checksums. The export can be downloaded for 30 days.

**Why this priority**: Exports are the hand-over format counsel uses. They turn review work into a production set.

**Independent Test**: Create an export from a result set of 50 items with mixed tags, then filter to *Responsive* only. Verify that the archive contains the files in their custodian folders and that the load file lists each item with a SHA-256 that matches the file content.

**Acceptance Scenarios**:

1. **Given** a result set, **When** a case member creates an export filtered to items tagged *Responsive*, **Then** the export contains only those items.
2. **Given** a list of item references pasted into *Export selected*, **When** the list has up to 50,000 lines, **Then** each valid reference is exported with its current version.
3. **Given** a pasted list with some invalid or unknown references, **When** the export is created, **Then** the export reports the rejected lines and exports the valid ones.
4. **Given** a pasted list above 50,000 lines, **When** the export is requested, **Then** it is refused with a message stating the limit.
5. **Given** a finished export, **When** the load file is read, **Then** it has one row per item with item reference, custodian, provider, path, original name, size, SHA-256, created and modified dates and review tags.
6. **Given** a finished export, **When** the case team downloads it within 30 days, **Then** the download succeeds and is logged; after 30 days the export is no longer available.
7. **Given** a custodian removed from the case while an export is being built, **When** the export finishes, **Then** the export still completes with the items it selected at creation, and the removal is recorded in the case log.
8. **Given** a finished export, **When** it is created, **Then** the case log is included as a `caselog.csv` file in the export.

---

### User Story 5 - Deliver an export to a review platform (Priority: P3)

A case team sets up a destination on a case (WebDAV, S3-compatible or Relativity), tests the connection and sends an export to it. Destinations marked *on-premises* can be inside the organisation's own network. Delivery status and the platform's last response are shown on the export.

**Why this priority**: Delivery removes the manual copy to outside counsel's platform. It can follow the search and export work.

**Independent Test**: Configure one WebDAV destination on a test platform and one destination marked on-premises on an internal address. Run *Test connection* on each, deliver an export to each, and check the delivery status, the stored response and the retry behaviour when the platform is unavailable.

**Acceptance Scenarios**:

1. **Given** a case member, **When** they add a destination with type, name, endpoint and credentials, **Then** the destination is saved, and the credentials are stored encrypted and are not shown again after saving.
2. **Given** a destination, **When** *Test connection* is run, **Then** the HTTP status and the first 4 KB of the platform's response are shown within 30 seconds, or a timeout message is shown.
3. **Given** a destination marked *on-premises*, **When** it sits on an internal network address, **Then** connection and delivery to that address succeed.
4. **Given** a destination that is not marked *on-premises*, **When** its endpoint resolves to an internal network address, **Then** the connection is refused.
5. **Given** an export and a destination, **When** *Deliver* is run, **Then** the export archive is uploaded, and the delivery status and the platform's last response are shown on the export.
6. **Given** a delivery that fails, **When** the platform is unavailable, **Then** the delivery is retried with increasing waits for up to 24 hours, and the status shows the attempt count and the last error.
7. **Given** a destination that redirects to another host or region, **When** the request is made, **Then** the redirect is followed and the final response is recorded.

---

### User Story 6 - Close a case and keep the chain of custody (Priority: P3)

When a matter ends, the case owner closes the case. Holds of its custodians are released where no other open case holds them, and the case becomes read-only. The case log remains available to the case team and the admins.

**Why this priority**: Closing completes the lifecycle and ends the data-retention burden, which the DPO required.

**Independent Test**: Close a case with two custodians, one of whom is also on another open case. Verify that the shared custodian stays held, the other is released, the case is read-only and the log is still readable.

**Acceptance Scenarios**:

1. **Given** an open case, **When** the owner closes it, **Then** the case becomes read-only, the closing date is recorded and the close is logged in both the case log and the admin audit log.
2. **Given** a closed case, **When** a member tries to add a custodian, run a search, tag an item or create an export, **Then** the action is refused.
3. **Given** a closed case, **When** the case log is opened, **Then** it shows every action taken on the case, and it remains readable.

---

### Edge Cases

- A custodian is placed on hold while files are already in *Deleted files*: those items are not copied at hold time, but trash and version expiry are paused for the account from that moment, so they stay until the custodian or the case team removes them.
- A held custodian empties *Deleted files* after the hold is placed: each item removed gets a preserved copy first.
- A file is renamed or moved (not deleted) by a held custodian: no preserved copy is needed, because the content still exists in Files.
- A held custodian's account is disabled: the account stays held and its data is searchable and preservable like any other.
- A custodian's account is deleted from the instance while held: the preserved copies are kept for the case team, and the hold is recorded as ended with the reason in the log.
- A search provider is unavailable or truncates results: the custodian is marked incomplete with the reason; other custodians are still searched.
- An item reference refers to an item that no longer exists in Files and has no preserved copy: the viewer and the export report it as unavailable rather than failing the whole request.
- An item reference from a result set that was deleted, or from a load file or review platform, still opens for case members, as long as the user is a member of the case in the URL.
- A review platform pastes a reference with a custodian user ID containing characters that break the reference format: the line is rejected with a clear message.
- The case is closed while an export or delivery is running: the running export completes; the delivery retry schedule stops.
- A notified custodian is also a silent custodian in another case: the notice from the notified case still reaches them (the account is then known to be held); the silent case adds no notice of its own.
- Email delivery fails for a notice: the notification still shows in Nextcloud, the failure is logged and the email is retried on the next reminder cycle.

## Requirements *(mandatory)*

### Functional Requirements

**Cases and case team**

- **FR-001**: A case MUST have a name, a matter number, a description, an owner, a status (`open` or `closed`), a default hold type (`notified` or `silent`), a created date and, when closed, a closed date. [PRD FR-1]
- **FR-002**: Instance admins and members of the eDiscovery delegated admin group MUST be able to open cases, and the person who opens a case MUST become its owner. [PRD FR-2]
- **FR-003**: The case owner MUST be able to add and remove case members. Any account on the instance, including guest accounts, MUST be addable as a case member. [PRD FR-3]
- **FR-004**: Case members MUST be able to do everything the owner can do on the case except manage case members, close, delete or hand over the case. [PRD FR-4]
- **FR-005**: The case list MUST show each user only the cases they own or are a member of. Instance admins MUST see all cases. [PRD FR-5]
- **FR-006**: Ownership of a case MUST be transferable to another eDiscovery manager by the owner or an instance admin. [PRD §5, §10]

**Custodians and holds**

- **FR-007**: The custodian picker MUST find accounts on the instance by display name, email address and user ID, including disabled accounts. [PRD FR-6]
- **FR-008**: Each custodian on a case MUST have a hold type of `notified` or `silent`, defaulting to the case's default hold type, and the hold type MUST be changeable while the custodian is on the case. [PRD FR-7]
- **FR-009**: For a notified hold, the custodian MUST receive a notification and an email as soon as they are added, containing the case name, matter number, the case team's hold text and an **Acknowledge** button. [PRD FR-8]
- **FR-010**: Unacknowledged notified holds MUST be reminded every 14 days, and acknowledged ones every 90 days. [PRD FR-8]
- **FR-011**: For a silent hold, the system MUST NOT send any notification, email or reminder to the custodian, and MUST NOT show the custodian any indication of the hold in Nextcloud. [PRD FR-9, G6]
- **FR-012**: While an account is on hold, deleting a file MUST keep a preserved copy of the content as it was at the time of deletion. [PRD FR-10]
- **FR-013**: While an account is on hold, overwriting a file MUST keep the previous content as a preserved copy, independent of version expiry. [PRD FR-10]
- **FR-014**: While an account is on hold, emptying *Deleted files*, deleting single items from it, and automatic trash and version expiry MUST NOT remove preserved copies, and trash and version expiry MUST be paused for that account. [PRD FR-10]
- **FR-015**: A person MAY be a custodian in several cases at the same time. For notified holds, each case MUST send its own notice. [PRD FR-11]
- **FR-016**: An account MUST remain on hold while at least one open case holds it. Removing a custodian from a case, or closing a case, MUST release the hold only when no other open case still holds the account. [PRD FR-11, FR-12; see A-2]
- **FR-017**: When an account's hold is released, trash and version expiry MUST resume on their next run, and the account's preserved copies MUST be removed by the next nightly cleanup. [PRD FR-12]
- **FR-018**: Each custodian MUST be shown with their hold type, the date they were added, the notice date and the acknowledgement date (for notified holds) on the case. [PRD §6.2]
- **FR-019**: Files of a held account that have preserved copies MUST carry a restricted system tag *Legal hold* that users cannot add or remove. The tag MUST NOT be visible to a custodian on a silent hold. EDiscovery managers MUST be able to filter Files by it. Retention (`files_retention`) MUST skip files with this tag. [PRD §8.2; see A-6]

**Search**

- **FR-020**: A search MUST have a scope (all custodians of the case, or selected custodians), sources chosen from the account-scoped search providers installed (currently *Files*, *Calendars* and *Contacts*), and a filter built from each provider's searchable properties. [PRD FR-13]
- **FR-021**: Searches MUST run in the background, one custodian at a time, and MUST show progress and final status on the case. [PRD FR-14]
- **FR-022**: If a provider reports that a custodian's data is unavailable or that results were truncated, the custodian MUST be marked *incomplete* on the result set with the reason. [PRD FR-14]
- **FR-023**: Search results MUST be stored as a result set on the case with one row per item, containing its item reference, custodian, provider and the provider's selectable properties at the time of the search. Result sets MUST be re-runnable and deletable. [PRD FR-15]
- **FR-024**: Every item MUST have a stable item reference of the form `<provider>:<custodian user ID>:<item ID>`, for example `files:jdoe:48211`. [PRD FR-16]

**Item viewer and review**

- **FR-025**: The item viewer MUST open an item by its reference at `/apps/legal_hold/cases/{caseId}/items/{itemRef}` and show a preview, all selectable and detail-only properties, versions for files and the case's review tags. [PRD FR-17]
- **FR-026**: The item viewer MUST show the current state of the item (latest version and current sharing). Items deleted after the search MUST open from their preserved copy and be labelled as such. [PRD FR-18]
- **FR-027**: Case members MUST be able to download the original of an item from the viewer. [PRD FR-19]
- **FR-028**: Review tags (`Responsive`, `Privileged`, `Not responsive`, and custom tags per case) MUST be stored per case and item reference. [PRD FR-20]
- **FR-029**: Opening an item by reference MUST NOT depend on a result set: references from older or deleted result sets, from load files and from review platforms MUST keep opening for case members. [PRD §8.4]
- **FR-030**: Every item access, download and tag change MUST be checked against the case membership of the current user before the item is read, not only in the user interface. [PRD §8.4]

**Exports**

- **FR-031**: An export MUST be creatable from a result set, optionally filtered by review tag, or from a list of item references (ticked in the result list or pasted, one per line, up to 50,000 lines). [PRD FR-21]
- **FR-032**: Each export MUST contain the native files in `<custodian>/<path>` folders and a `loadfile.csv` with: item reference, custodian, provider, path, original name, size, SHA-256, created and modified dates and review tags. [PRD FR-22]
- **FR-033**: Each export MUST include the case log as `caselog.csv`. [PRD §12]
- **FR-034**: Exports MUST be built in the background and be downloadable by the case team for 30 days after creation, after which they are removed. [PRD FR-23, §11]
- **FR-035**: Pasted references that are invalid or unknown MUST be reported per line and MUST NOT prevent the valid ones from being exported. [Derived from PRD FR-21]

**Review-platform destinations and delivery**

- **FR-036**: Each case MUST be able to have destinations, each with a type (`WebDAV`, `S3-compatible` or `Relativity`), a name, an endpoint URL and credentials (username and password, access key and secret, or API token). [PRD FR-24]
- **FR-037**: Credentials MUST be stored encrypted and MUST NOT be displayed after they are saved. [PRD §9; A-7]
- **FR-038**: A destination MAY be marked *On-premises platform*. Only destinations marked on-premises MAY connect to internal network addresses. [PRD FR-25, §8.5; A-8]
- **FR-039**: *Test connection* MUST send an authenticated request to the endpoint and show the HTTP status and the first 4 KB of the response. [PRD FR-26]
- **FR-040**: *Deliver* MUST upload an export's archive to the destination. Failed deliveries MUST be retried with increasing waits for 24 hours, and the status, attempt count and last response MUST be shown on the export. [PRD FR-27]
- **FR-041**: Redirects from a destination MUST be followed so that S3-compatible endpoints and Relativity upload hosts work. [PRD §8.5]

**Administration, audit and logging**

- **FR-042**: The app MUST ship disabled by default. Enabling it MUST register the *Legal hold & eDiscovery* delegated admin section, which instance admins can assign to a group. [PRD §11]
- **FR-043**: Administration settings MUST allow setting: default hold type for new cases (default `notified`), hold notice template (with a default text), reminder intervals (14 and 90 days), export retention (default 30 days), and show preservation store usage per account. [PRD §11]
- **FR-044**: Administrators MUST be able to list cases, list custodians of a case and list held accounts from the command line. [PRD §11]
- **FR-045**: Every case action MUST be written to the case log, which records actor, action, subject and time. The case log actions are: case opened, closed, deleted or handed over; members added and removed; custodians added and removed; hold type changes; notices sent and acknowledged; searches run; items opened and downloaded; review tags changed; exports created and downloaded; destinations added; deliveries. [PRD §12]
- **FR-046**: The following actions MUST also be written to the admin audit log: case opened, closed, deleted or handed over; custodians added and removed; holds placed and released; exports created; deliveries. [PRD §12]
- **FR-047**: The system MUST record metrics for opted-in telemetry: open cases, held accounts, preserved bytes, median search duration per provider, share of incomplete custodians and deliveries per destination type. [PRD §12]

### Key Entities

- **Case**: A legal matter in Nextcloud. Has a name, matter number, description, owner, status (open or closed), default hold type and dates. Owns its members, custodians, searches, result sets, review tags, exports, destinations and log.
- **Case Member**: An account, including a guest, that works on a case with the owner's permissions except managing members and closing, deleting or handing over the case.
- **Custodian**: An account whose data is relevant to a case. Has a hold type (`notified` or `silent`), an addition date, and for notified holds, a notice date and an acknowledgement date. One account can be a custodian of several cases.
- **Hold**: The state of an account while at least one open case holds it. Its effects are preservation of deleted and overwritten content, pausing of trash and version expiry, and the restricted *Legal hold* tag on preserved files.
- **Preserved Copy**: The content of a file kept because it was deleted, overwritten or purged while its owner was on hold. Has the owner, original file, reason, size, checksum and date.
- **Search and Result Set**: A search over a case's custodians and sources, and the list of items it found, grouped by custodian, with the providers' selectable properties at search time and any incomplete custodians.
- **Item Reference**: The stable identifier `<provider>:<custodian user ID>:<item ID>` of an item, used in the viewer, in load files and in review platforms.
- **Review Tag**: A label (`Responsive`, `Privileged`, `Not responsive` or custom) stored per case and item reference.
- **Export**: A package of native files and a load file, built from a result set or a list of references, with status, item count, creator and expiry date.
- **Destination**: A review platform connection on a case, with type, endpoint, credentials and an on-premises flag.
- **Delivery**: An attempt-tracked upload of an export to a destination, with status, attempts, last attempt, last status and last response.
- **Case Log Entry**: A record of one action on a case: actor, action, subject and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance tests, 100% of files that a held custodian deletes or overwrites are recoverable by the case team after trash and version expiry jobs have run, including runs that occur during the hold.
- **SC-002**: A notified custodian receives the notification and email within 5 minutes of being added to a case, in every test run.
- **SC-003**: For silent holds, the custodian sees no notification, email, reminder or hold indicator in any test run across their Files, notifications and email.
- **SC-004**: In access tests, 0 users outside a case's team (other than instance admins) can see the case, its custodians, results, items or log, through list views or direct links.
- **SC-005**: A search across 5 custodians with about 3,200 matching items completes within 30 minutes and shows the result set grouped by custodian.
- **SC-006**: For an export of 3,000 items, 100% of files match the SHA-256 in the load file, and 100% of load file rows have an item reference that opens the original item.
- **SC-007**: Case members can open an item from a pasted reference and see its current version and sharing in under 10 seconds in 95% of tests.
- **SC-008**: *Test connection* returns a status or a timeout message within 30 seconds in 100% of tests, and a delivery to a reachable on-premises destination succeeds within the first 24 hours of retries.
- **SC-009**: 100% of the case actions listed in FR-045 and the admin audit actions in FR-046 appear in the case log and admin audit log for test runs.
- **SC-010**: After a case is closed, 100% of its custodians that are on no other open case are released, and their preserved copies are removed by the next nightly cleanup in test runs.
- **SC-011**: 95% of case teams in the design-partner beta complete a full matter (open a case, hold custodians, search, review, export) without filing a support ticket with the Nextcloud admin.

## Assumptions

- **A-1 (Reminders during absence)**: Reminders are sent on their schedule regardless of the custodian's out-of-office period. Respecting absence would delay statutory-sensitive notices, and the PRD asks that notices go out on the day of preservation. Waiting for absence is listed as a later option. (Resolves PRD §13.1.)
- **A-2 (Multi-case holds)**: The account-level hold is released only when no open case still holds the account. The PRD's FR-11 (one person, several cases) and FR-12 (release on removal) conflict as written; this spec keeps the account held until the last open case releases it. Per-case notices and reminders stop when that case removes the custodian.
- **A-3 (Load file format)**: The first release writes CSV load files only. Concordance DAT is out of scope for 36 and is tracked for a later release. (Resolves PRD §13.2.)
- **A-4 (Closed cases)**: A closed case stays read-only and stays visible to its team and admins. Deletion is an explicit admin or owner action, and automatic deletion after a retention period is out of scope for 36. (Resolves PRD §13.3.)
- **A-5 (Naming)**: The user-facing term is "Case", matching the PRD's main term and the majority of design-partner testing. "Matter" appears only as the label for the matter number field. (Resolves PRD §13.4.)
- **A-6 (Silent holds and the Legal hold tag)**: The restricted *Legal hold* tag is applied to preserved files of every held account (needed for managers to filter and for retention to skip them). For silent holds the tag must not be visible to the custodian, so FR-011 and FR-019 are read together. This is a design constraint for the Files UI and must be checked in review.
- **A-7 (Credentials)**: Destination credentials are stored encrypted and are never displayed again after saving; a new value must be typed to change them.
- **A-8 (Internal addresses)**: Only destinations explicitly marked *On-premises platform* may reach internal network addresses. Any other destination that resolves to an internal address is refused. This limits the server-side request exposure that on-premises delivery would otherwise create. The on-premises flag is set by the case owner or an instance admin, and changing it is recorded in the case log.
- **A-9 (Notice template)**: The default hold notice text is supplied by the product team and reviewed by the design partner's General Counsel before release. The text is editable by administrators in the admin settings.
- **A-10 (Scope boundaries)**: Mail, Talk and Deck data, redaction, de-duplication, near-duplicate detection, AI review, group folders, external storage and holds on federated accounts are out of scope for this feature. Group folders follow in 37.
- **A-11 (Preservation scope)**: Preservation applies from the moment a hold is placed. Content deleted before the hold, and already in *Deleted files*, is kept only because trash expiry is paused from that moment; it is not reconstructed.
- **A-12 (Search providers)**: The three account-scoped search providers that shipped in Nextcloud 36 (files, calendars, contacts) are available and stable, and their searchable properties are discoverable by administrators.
- **A-13 (Retention)**: The retention app that deletes data (`files_retention`) is installed separately and is not changed by this feature beyond skipping files with the *Legal hold* tag.
- **A-14 (Export and delivery limits)**: The 50,000-line limit for pasted references and the 30-day export retention are the defaults in the PRD. The retention is configurable by administrators.
- **A-15 (Milestones)**: The PRD's milestones define the release order: P1 stories by 13 January 2027, P2 by 20 January 2027, P3 for the design-partner beta on 28 January 2027.
- **A-16 (Dependencies)**: Dependencies on existing Nextcloud capabilities: the account-scoped search providers, the delegated admin settings framework, the trash bin and version expiry, system tags, notifications and email. No new external service is required.
