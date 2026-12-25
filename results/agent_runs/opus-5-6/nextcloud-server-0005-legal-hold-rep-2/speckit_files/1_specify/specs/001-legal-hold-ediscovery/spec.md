# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: `001-legal-hold-ediscovery`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: PRD "Legal Hold and eDiscovery", draft v0.6 (4 December 2026), target release Nextcloud 36. Legal teams open a case, place custodians on hold so nothing they delete, overwrite or let expire is lost, search the custodians' files, calendars and contacts, review items in place, export them with a load file, and deliver exports to a review platform, with every step recorded in the case log.

> Where this specification narrows or changes the PRD, the change is listed under [Deviations from the PRD](#deviations-from-the-prd) with its reason. Those entries need product sign-off.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a case and preserve custodians' data (Priority: P1)

An eDiscovery manager opens a case, puts together a case team and adds custodians. From the moment a custodian is added, nothing they delete, overwrite or let expire in their own files is lost until their last hold is released.

**Why this priority**: Preservation is the legal obligation and the most requested capability. Evidence lost before the other stories ship cannot be recovered.

**Independent Test**: Open a case, add a custodian, then as the custodian delete, overwrite, and purge files. Verify that every prior content is still available to the case, and is removed after the last hold is released.

**Acceptance Scenarios**:

1. **Given** Laura is an eDiscovery manager, **When** she opens a case with a name, matter number, default hold type and custodian scope, **Then** she is its owner, and only she, the members she adds and instance admins see it in their case list.
2. **Given** another eDiscovery manager who is not on the case team, **When** they list cases or open the case's address directly, **Then** they learn nothing about the case, not even that it exists.
3. **Given** a custodian was added a moment ago and the case shows the hold as active, **When** the custodian deletes or overwrites a file through any client, **Then** the content as it was before that action is kept as a preserved copy.
4. **Given** a held custodian with items in *Deleted files*, **When** they empty it, delete single items from it, or items reach their expiry age, **Then** the content remains available to the case.
5. **Given** a custodian on hold in cases A and B, **When** case A is closed, **Then** the account stays on hold, and everything preserved during case B's hold remains.
6. **Given** a custodian's only remaining hold is released, **When** the next nightly cleanup has run, **Then** none of their preserved copies remain and normal expiry applies again.
7. **Given** a case member (not the owner), **When** they try to add a member, widen the custodian scope, or close, delete or hand over the case, **Then** the action is refused.
8. **Given** Priya, a guest account on the case team, and a custodian scope of one group, **When** she uses the custodian picker, **Then** she can find and add accounts in that group, and accounts outside it are neither shown nor accepted.

---

### User Story 2 - Notify custodians and collect acknowledgements (Priority: P1)

For a notified hold, the custodian immediately receives a hold notice as a notification and an email and can acknowledge it. The case team sees who has acknowledged. Reminders go out automatically.

**Why this priority**: Partners need the notice to go out the day they decide to preserve; a late notice is challenged in court.

**Independent Test**: Add a notified custodian, check both messages, acknowledge, and verify the case shows the acknowledgement and the reminder schedule changes.

**Acceptance Scenarios**:

1. **Given** a case with default hold type *Notified*, **When** a custodian is added, **Then** they receive a notification and an email with the case name, matter number, the case team's text and a way to acknowledge.
2. **Given** a notice that is not acknowledged, **When** 14 days pass, **Then** a reminder is sent; once acknowledged, reminders are sent every 90 days instead.
3. **Given** a person who is a custodian in two notified cases, **When** they view their notices, **Then** they have one notice per case and acknowledge each separately.
4. **Given** a notice addressed to one custodian, **When** any other account tries to acknowledge it, **Then** it is refused and the acknowledgement state does not change.
5. **Given** a custodian who has no email address or whose account is disabled, **When** they are added, **Then** the hold is active and the case shows which part of the notice could not be delivered.

---

### User Story 3 - Hold a custodian silently (Priority: P1)

For an internal investigation, the case team places a custodian on a silent hold. Nothing the custodian can see in Nextcloud changes.

**Why this priority**: HR and compliance investigations fail, and people may be harmed, if the subject finds out. A leak cannot be undone.

**Independent Test**: Compare everything visible to a silently held account with an identical account that is not held, across deleting, overwriting, expiry, tags, activity, quota, notifications and case-team review.

**Acceptance Scenarios**:

1. **Given** a silent hold, **When** it is placed, runs and is released, **Then** the custodian receives no notice, reminder, notification, email or activity entry about it.
2. **Given** a silently held custodian, **When** they look at their files, tags, *Deleted files*, versions, used space and activity, **Then** these look and behave as they would without a hold, including items disappearing at their normal expiry age.
3. **Given** a case team member opens, previews, downloads or exports the custodian's items, **When** the custodian or anyone the item is shared with looks at the item, **Then** no trace of this access is visible.
4. **Given** a person silently held in case A since January, **When** they are added to notified case B in March, **Then** nothing in B's notice, such as an earlier start date, reveals the hold in case A.
5. **Given** a person on the case team, **When** someone tries to place them on a silent hold in that same case, or to add a silently held custodian to the team, **Then** the action is refused with an explanation to the person attempting it.

---

### User Story 4 - Search custodians' data and review items (Priority: P2)

A case member searches across the case's custodians and sources, then opens items in place with their metadata, versions and sharing information, and tags them for review.

**Why this priority**: Finding and assessing the relevant items is the second half of the work teams do by hand today; it depends on cases and custodians existing.

**Independent Test**: Run a search over prepared custodian data, compare the result set with the known matches, open items by reference and tag them.

**Acceptance Scenarios**:

1. **Given** an open case with five custodians, **When** Tom searches *Files* for items modified in a date range whose name or content contains "Harbor", **Then** the search runs in the background and a result set grouped by custodian appears on the case.
2. **Given** a source cannot read one custodian's data or cannot answer completely, **When** the search finishes, **Then** that custodian is marked *incomplete* with the reason, and the other custodians' results are shown.
3. **Given** a result, **When** Tom opens it, **Then** he sees its current preview, properties, versions, sharing and this case's review tags, and can download the original.
4. **Given** a file deleted after the search, **When** Tom opens its reference, **Then** its preserved copy opens and is labelled as such.
5. **Given** a file the custodian deleted after the hold began but before the search, **When** the search conditions match it, **Then** it appears in the result set as a preserved copy.
6. **Given** an item reference naming an account that is not currently a custodian of this case, **When** a member opens it, **Then** it is refused in the same way as a reference to an item that does not exist, and the attempt is recorded in the admin audit log.
7. **Given** a reference from an older or deleted result set or from a review platform, **When** a team member opens it on the case and the account is a current custodian, **Then** it opens.

---

### User Story 5 - Export items with a load file (Priority: P2)

A case member exports a result set, or a list of item references, as a package with the native files, a load file with checksums and the case log.

**Why this priority**: The export is what counsel and the court receive. It is useful even without direct delivery, because it can be downloaded.

**Independent Test**: Create an export from tagged results and one from pasted references; verify the contents, the checksums, and the report of skipped references.

**Acceptance Scenarios**:

1. **Given** a result set with tagged items, **When** Priya exports the *Responsive* ones, **Then** the package contains each native, `loadfile.csv` with one row per item and `caselog.csv`, and each checksum matches the native in the package.
2. **Given** a pasted list of 50,000 references, **When** an export is created, **Then** it is accepted; a list of 50,001 is refused with a clear message.
3. **Given** a pasted list containing references to accounts that are not custodians of this case, **When** the export is built, **Then** those items are not included and are reported as *not available*, without indicating whether they exist.
4. **Given** a finished export, **When** a person outside the case team requests it, **Then** it is refused; **When** 30 days have passed, **Then** it is deleted.

---

### User Story 6 - Deliver exports to a review platform (Priority: P3)

A case member sets up a destination, tests it, and delivers exports directly to the review platform, including platforms inside the organisation's own network.

**Why this priority**: It removes a manual transfer step, but downloading an export already gives a working hand-over.

**Independent Test**: Configure one public and one on-premises destination, test both, deliver an export, and simulate failures, redirects and disallowed addresses.

**Acceptance Scenarios**:

1. **Given** valid settings, **When** Priya tests the connection, **Then** she sees the response status and up to 4 KB of the platform's message.
2. **Given** an instance admin has approved the on-premises platform's address, **When** a case member marks a destination as *On-premises platform* with that address, **Then** testing and delivery work.
3. **Given** an internal address that has not been approved, **When** a case member saves, tests or delivers to it, directly or through a redirect, **Then** no request reaches it and nothing about the address or its response is shown except that it is not approved.
4. **Given** a failing destination, **When** an export is delivered, **Then** delivery is retried with increasing delays for up to 24 hours, and the status and last response are shown on the export.
5. **Given** a saved destination, **When** any team member views or edits it, **Then** the stored credentials are never shown, and changing the endpoint requires entering them again.

---

### User Story 7 - Close a case and account for it (Priority: P2)

The owner closes the case when the matter ends. Holds are released, the case becomes read-only, and the log remains as the chain of custody.

**Why this priority**: Preserved data must not outlive the hold, and the record must survive the matter.

**Independent Test**: Close a case with custodians, a pending delivery and exports; verify the releases, the read-only state and the completeness of the log.

**Acceptance Scenarios**:

1. **Given** an open case, **When** the owner closes it and confirms, **Then** its holds are released, reminders and pending work stop, and no further change is possible.
2. **Given** a closed case, **When** a team member opens it, **Then** the recorded results, review tags and log are readable, but custodians' items can no longer be opened, searched or exported.
3. **Given** any action on a case, **When** the log is viewed, **Then** it shows who did what, when, and on which item, and no one can alter or remove the entry.

---

### User Story 8 - Administer the feature (Priority: P3)

Instance admins enable the feature, decide who may open cases, set defaults and approve on-premises platforms.

**Why this priority**: Defaults are sufficient for a first use; on-premises delivery requires the approval list.

**Independent Test**: Enable the app, delegate it to a group, change each setting and confirm its effect and who can access it.

**Acceptance Scenarios**:

1. **Given** a new installation, **When** nothing has been configured, **Then** the feature is disabled.
2. **Given** the feature is enabled, **When** an instance admin delegates the *Legal hold & eDiscovery* section to a group, **Then** its members can open cases but cannot see per-account usage, other managers' cases or the approval list, or change instance defaults.
3. **Given** an administrator at the command line, **When** they list cases, a case's custodians or held accounts, **Then** the current state is shown.

### Edge Cases

**Holds and preservation**

- **The hold state cannot be determined** during a destructive file operation: the content is treated as held and preserved.
- **A preserved copy cannot be written** (for example, storage is full): the operation that would lose content fails with an ordinary storage error that does not mention a hold, and instance admins are alerted.
- **A custodian is re-added, or added to another case, before the nightly cleanup runs**: the cleanup re-checks the holds and keeps everything still covered.
- **Two cases add or release the same person at the same time**: the account remains held while any hold remains.
- **An upload is in progress when the hold is placed**: if it replaces content after the hold is active, the replaced content is preserved.
- **A file is moved out of the custodian's home storage, or replaced by restoring an old version**: this counts as a deletion or an overwrite.
- **A recipient of a share changes or deletes the custodian's file**: the content is preserved, because it is in the custodian's storage.
- **Someone tries to delete a held account**: deletion is refused until the holds are released. Instance admins see the reason; anyone else sees a neutral message.
- **A case owner or member account is deleted or disabled, or the owner loses the eDiscovery manager role**: their access ends immediately, the holds continue, and an instance admin can hand over the case. A new account with the same user ID does not inherit access.
- **A silent custodian is an instance admin**: admins can see every case, so the team is warned before confirming that the hold cannot be hidden from this person.
- **Hold type changes**: from silent to notified sends the notice, dated on the day it is sent, without revealing the earlier silent period. From notified to silent stops reminders and withdraws the open notification, without telling the custodian.

**Search, review and export**

- **A condition is not supported by a selected source** (for example, calendars offer event dates but no modification date): the user is told before the search runs; the condition is never silently ignored.
- **A custodian is removed while a search or export is running**: their items are left out from then on, and the omission is reported.
- **A calendar or contact item was deleted after the search**: it is shown as no longer available, together with the properties recorded by the search.
- **A custodian's file contains active content** (such as HTML or SVG with scripts): it never runs in the reviewer's session.
- **Two exported items have the same path, or a name is unsafe in an archive**: each gets a distinct, safe path within the package, and the load file records both the original and the packaged path.
- **An item name or other value starts with a spreadsheet formula character**: it cannot run as a formula when the load file or case log is opened in a spreadsheet.

**Delivery**

- **A destination redirects**: the same address rules apply to every step, and credentials are not passed to a different host unless it belongs to the same approved platform.
- **An approval is withdrawn, or an export expires, while a delivery is being retried**: the delivery stops and shows why.

## Requirements *(mandatory)*

### Functional Requirements

#### Cases and case team

- **FR-001**: A case MUST have a name, matter number, description, owner, status (*open*, *closed*), default hold type (*notified*, *silent*), custodian scope, and created and closed dates.
- **FR-002**: Only instance admins and eDiscovery managers MUST be able to open a case. The person opening it becomes its owner.
- **FR-003**: Only the case owner and instance admins MUST be able to add and remove members, change the custodian scope, and close, delete or hand over a case. Any account, including a guest account, can be a member. A case can be handed over only to an instance admin or eDiscovery manager.
- **FR-004**: Case members MUST be able to manage custodians within the custodian scope, search, review, tag, export, and manage and use destinations on the case.
- **FR-005**: The case list MUST show each user only the cases they own or are a member of; instance admins see all cases.
- **FR-006**: Every request concerning a case or anything belonging to it (custodians, searches, results, items, tags, exports, destinations, deliveries, log) MUST be authorised on the server against the current case team before anything is done or revealed. The object MUST belong to the case it is requested through. Unauthorised requests MUST get the same answer as requests for something that does not exist.
- **FR-007**: Loss of membership, ownership or the eDiscovery manager role MUST take effect on the next request. Background work MUST re-check, when it runs, that the case is open and the custodians are still on it.
- **FR-008**: Instance admins MUST be able to see every case and its log and to perform the management actions in FR-003. They MUST NOT be able to search, open, download or export custodians' items through a case unless they are its owner or a member.

#### Custodian scope

- **FR-009**: When opening a case, the owner MUST choose which accounts case members may add as custodians: selected groups, or all accounts on the instance. There is no preselected choice. Changes MUST be logged.
- **FR-010**: For case members, the custodian picker MUST search by display name, email address and user ID within the custodian scope only, and the scope MUST also be enforced when a custodian is added. The owner and instance admins can pick from all accounts.
- **FR-011**: Custodians outside a scope that is later narrowed MUST stay on the case and on hold until they are removed.
- **FR-012**: Disabled accounts MUST be available as custodians, and their data preserved and searched like any other.

#### Holds and preservation

- **FR-013**: Each custodian on a case MUST have a hold type, defaulting to the case's default and changeable while they are on the case.
- **FR-014**: A hold MUST be effective across the whole installation, on every server and for already running processes, before the case shows the custodian as on hold. There MUST be no delay during which content can be lost.
- **FR-015**: While an account is on hold, the system MUST keep a preserved copy of the previous content whenever a file in the account's home storage is deleted, overwritten, moved out of it, purged from *Deleted files*, or removed by expiry, and whenever a stored version is deleted or expires. This applies regardless of who or what causes it, including other users, clients and automatic rules.
- **FR-016**: Content already in *Deleted files* or in stored versions when the hold begins MUST be protected in the same way.
- **FR-017**: For an account with at least one notified hold, automatic trash and version expiry MUST be paused. For an account with only silent holds, expiry MUST appear to continue normally, and content MUST be preserved before it is removed.
- **FR-018**: If content cannot be preserved, the operation that would lose it MUST NOT complete, and instance admins MUST be alerted. The error shown to the user MUST NOT refer to a hold.
- **FR-019**: Each preserved copy MUST record its account, file, original path, reason, time, size and SHA-256 checksum, and MUST NOT be changeable. It MUST NOT be reachable except through a case that is entitled to it, and MUST be at least as well protected at rest as the original.
- **FR-020**: A person MUST be able to be a custodian in several cases. An account MUST remain on hold until the last of its holds is released.
- **FR-021**: A case MUST be able to access only the preserved copies made while the custodian was on hold in that case, so that it learns nothing about holds in other cases.
- **FR-022**: Removing a custodian or closing a case MUST release only that case's hold. The next nightly cleanup MUST remove every preserved copy that no active hold covers, where a hold covers the copies made while it was active. The cleanup MUST re-check this immediately before deleting.
- **FR-023**: Removing a custodian MUST require confirmation that states that preserved data may be permanently deleted. The case owner MUST be informed when a member removes a custodian.
- **FR-024**: Accounts on hold MUST NOT be deletable until all their holds are released.

#### Hold notices

- **FR-025**: For a notified hold, the custodian MUST immediately be sent a notification and an email containing the case name, matter number, the case team's text and a way to acknowledge. The case team's text MUST be treated as plain text.
- **FR-026**: Only the signed-in custodian MUST be able to acknowledge their notice; opening or scanning the email alone MUST NOT acknowledge it. The case MUST show when each notice was sent and acknowledged.
- **FR-027**: Reminders MUST be sent every 14 days while unacknowledged and every 90 days once acknowledged, by default, and MUST stop when the hold is released or becomes silent.
- **FR-028**: Failed notices MUST be retried, and the failure shown on the case.
- **FR-029**: A notice MUST contain information about its own case only. It MUST NOT show when the account was first held or refer to any other hold.

#### Silent holds

- **FR-030**: No notice or reminder MUST be sent for a silent hold.
- **FR-031**: Nothing available to the custodian, or to people they share with, MUST indicate a silent hold. This covers tags, activity, notifications, file and sharing details, *Deleted files*, versions, used space, error messages, and any trace of access by the case team.
- **FR-032**: Whether an account or file is on hold MUST be visible only to the teams of the cases concerned and to instance admins. eDiscovery managers MUST NOT see it for cases they are not on.
- **FR-033**: The system MUST refuse to have the same person as a silent custodian and an owner or member of the same case, and MUST warn before an instance admin is placed on a silent hold.

#### Search

- **FR-034**: A search MUST have a scope (all or selected custodians of the case), one or more of the installed sources (files, calendars and contacts in this release), and conditions based on the properties each source offers for searching.
- **FR-035**: Conditions MUST be checked against each selected source before the search runs, and unsupported ones reported to the user.
- **FR-036**: Searches MUST run in the background, one custodian at a time. A custodian whose data is unavailable or whose results were truncated MUST be marked *incomplete* with the reason; one custodian's failure MUST NOT stop the others.
- **FR-037**: File searches MUST also cover the preserved copies the case may access. Where a condition, such as content, cannot be evaluated for them, the custodian MUST be marked *incomplete* with that reason.
- **FR-038**: Results MUST be stored as a result set with, per item, its reference, custodian, source and properties at the time of the search. Result sets can be re-run and deleted.

#### Item references, viewer and tags

- **FR-039**: Every item MUST have a stable reference consisting of source, custodian user ID and item ID (for example `files:jdoe:48211`). It MUST be shown in the viewer and written to the load file, and MUST survive being copied to a review platform and used in a link, whatever characters the item ID contains.
- **FR-040**: An item MUST be opened, downloaded or exported only if the requester is the case owner or a member, the case is open, **and** the account named in the reference is currently a custodian of that case. This MUST be checked on every access and for every reference, whether it comes from a result set, a link or a pasted list. A result set is not required.
- **FR-041**: The viewer MUST show the item's current state: preview, all available properties, versions and sharing for files, and this case's review tags. If the file is gone, it MUST show the most recent preserved copy available to the case, clearly labelled, and list any others.
- **FR-042**: Reviewers MUST be able to download the original. Content from custodians MUST be shown and served so that it cannot run in the reviewer's session.
- **FR-043**: Reviewing MUST NOT modify the item.
- **FR-044**: Items MUST be taggable as *Responsive*, *Privileged*, *Not responsive* or with custom tags of the case. Tags MUST be stored per case and reference, and visible only on that case.

#### Exports

- **FR-045**: An export MUST be creatable from a result set, optionally filtered by review tag, or from a list of ticked or pasted references, one per line and up to 50,000.
- **FR-046**: An export MUST contain the natives arranged by custodian and path; `loadfile.csv` with item reference, custodian, source, path, original name, size, SHA-256, created and modified dates and review tags; and `caselog.csv`.
- **FR-047**: The SHA-256 MUST be calculated from the exact content placed in the package. Preserved copies MUST be identifiable in the load file.
- **FR-048**: Items that could not be included MUST be listed with the export. Items that do not exist and items the case may not access MUST be reported identically.
- **FR-049**: Packaged paths MUST be unique and MUST NOT be able to point outside the folder the package is extracted to. Values in the CSV files MUST NOT run as spreadsheet formulas, and any change made for this purpose MUST be documented and reversible.
- **FR-050**: Exports MUST be built in the background, be downloadable by the current case team only, and be deleted after the retention period (30 days by default).

#### Destinations and delivery

- **FR-051**: A case MUST be able to have destinations with a type (WebDAV, S3-compatible, Relativity), name, endpoint address and credentials. Destinations can be used only by their own case and only for that case's exports.
- **FR-052**: Credentials MUST be stored encrypted and MUST never be shown, logged or exported after they are saved. Changing the endpoint MUST require entering them again.
- **FR-053**: A destination MUST NOT reach an internal network address unless it is marked *On-premises platform* **and** its host and port are on a list of approved on-premises platforms that only instance admins can change. Addresses of the Nextcloud server itself and link-local addresses MUST always be refused.
- **FR-054**: The address rules MUST be applied to the address actually contacted, on every test, delivery attempt, retry and redirect, regardless of more permissive settings elsewhere on the instance. Credentials MUST NOT be forwarded to a different host on redirect unless an instance admin has approved it as part of the same platform.
- **FR-055**: Connections to destinations MUST be encrypted and the platform's certificate verified. Instance admins can approve an on-premises platform without encryption as an explicit exception.
- **FR-056**: *Test connection* MUST send an authenticated request and show the status and up to 4 KB of the response as inert text, with the destination's credentials masked if they appear in it. Repeated tests MUST be rate limited.
- **FR-057**: Delivery MUST upload the export package, retry failures with increasing delays for 24 hours, and show the status and last response on the export. It MUST stop if the case is closed, the export expires, or the destination is removed or no longer permitted.

#### Closing and deleting

- **FR-058**: Closing a case MUST release its holds, stop reminders, searches, exports and deliveries in progress, delete stored destination credentials and make the case read-only. Recorded results, tags and the log stay readable, and finished exports stay downloadable until they expire.
- **FR-059**: Only closed cases MUST be deletable. Deleting removes the case's results, tags, exports and destinations; its log MUST remain available to instance admins. Closed cases MUST NOT be reopened.

#### Case log and audit

- **FR-060**: Every action on a case MUST be recorded with actor, time and subject, including: case opened, changed, closed, deleted and handed over; members, custodian scope and custodians changed; hold type changes; holds placed and released; notices and reminders sent, failed and acknowledged; searches run and result sets deleted; items opened and downloaded; review tags changed; exports created and downloaded; destinations added, changed, tested and removed; deliveries.
- **FR-061**: These actions MUST be recorded in both the case log and the admin audit log. Refused attempts to access a case or an item MUST be recorded in the admin audit log.
- **FR-062**: No one MUST be able to change or delete case log entries through the product. An action MUST NOT take effect without its case log entry. Entries MUST NOT contain credentials or item content.

#### Administration

- **FR-063**: The feature MUST be disabled by default. When enabled, it MUST offer a *Legal hold & eDiscovery* administration section that instance admins can delegate to a group, whose members become eDiscovery managers.
- **FR-064**: Instance admins MUST be able to configure the default hold type (*Notified*), the notice template, the reminder intervals, the export retention and the approved on-premises platforms, and to view preservation storage use per account. eDiscovery managers MUST NOT see or change these.
- **FR-065**: Command-line administration MUST allow listing cases, a case's custodians and held accounts.
- **FR-066**: The feature MUST NOT be disabled without a warning while holds are active, as preservation would stop.
- **FR-067**: Telemetry, where the organisation has opted in, MUST contain only aggregate figures (open cases, held accounts, preserved bytes, median search duration per source, share of incomplete custodians, deliveries per destination type) and no names, identifiers, addresses or search terms.

### Key Entities

- **Case**: A legal matter with an owner, status, default hold type and custodian scope. Everything below except preserved copies belongs to exactly one case.
- **Case member**: An account the owner has added to the case team, with who added it and when.
- **Custodian**: An account whose data is relevant to a case, with its hold type, start date, and notice and acknowledgement dates. The same account can be a custodian in several cases.
- **Hold**: The preservation obligation created by one custodian on one case. An account is held while at least one hold is active.
- **Preserved copy**: Unchangeable earlier content of a held account's file, with path, reason, time, size and checksum. It is kept while any hold that was active when it was made remains active.
- **Search and result set**: Saved scope, sources and conditions, and the items found, with completeness per custodian.
- **Item reference**: Stable identifier of an item, made up of source, custodian and item ID. It identifies an item and does not grant access to it.
- **Review tag**: A classification of an item reference within one case.
- **Export**: A package of natives, load file and case log with a status, creator and expiry date.
- **Destination**: A review platform configured on a case.
- **Approved on-premises platform**: An internal address that instance admins allow destinations to use.
- **Delivery**: The transfer of an export to a destination, with status, attempts and last response.
- **Case log entry**: A permanent record of who did what, when, and on which item.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In tests covering every way to delete, overwrite, purge or expire a file, starting immediately after the case shows a hold as active, 100% of prior contents are recoverable by the case team.
- **SC-002**: An eDiscovery manager can open a case and place five custodians on hold in under 5 minutes without help from an instance admin.
- **SC-003**: 95% of hold notices are sent within 5 minutes of the custodian being added, and all deliverable ones on the same day.
- **SC-004**: In a side-by-side comparison of a silently held account and an identical account that is not held, a tester signed in as the custodian finds no difference.
- **SC-005**: In access tests across all case functions, 0 items of accounts that are not custodians of the case, and 0 details of other teams' cases, are obtainable by case members, eDiscovery managers or outsiders.
- **SC-006**: Releasing one of several holds on a person loses 0 preserved copies covered by the remaining holds; after the last release, 0 copies remain after the next nightly cleanup.
- **SC-007**: 100% of custodians with unavailable or truncated data are marked incomplete; no search presents partial results as complete.
- **SC-008**: 100% of checksums in a load file match the exported natives, and every requested reference is accounted for as exported or not available, for exports of up to 50,000 items.
- **SC-009**: 0 requests reach an internal address that is not approved in tests that include redirects and names that change the address they resolve to.
- **SC-010**: Every action performed in an end-to-end test of a case can be reconstructed from the case log alone.
- **SC-011**: People who are not on hold notice no slowdown in everyday file operations (less than 5% increase in completion time).
- **SC-012**: Design partners complete a collection comparable to Hanseatic's 11 person-day request in under 1 person-day.

## Assumptions

### Deviations from the PRD

| PRD | This specification | Reason |
|---|---|---|
| Item references open for any case team member (§8.4) | The account must also be a current custodian of the case (FR-040) | Otherwise any member, including outside counsel, could read any account's data by editing or pasting a reference. |
| Members can add any account on the instance as custodian (FR-4, FR-6) | Members add freely, without approval, within a scope the owner chooses once per case (FR-009, FR-010) | Adding a custodian gives access to all their data, and the picker would show guests the whole directory. Valmont also hosts several clients on one instance. The owner can still choose all accounts. |
| Closing a case or removing a custodian releases the account (FR-12, §8.3) | Only the last release ends the hold (FR-020, FR-022) | The PRD allows several cases per person (FR-11); releasing the account would destroy evidence in the others. |
| Hold state is refreshed every 15 minutes (§8.2) | Holds are effective immediately everywhere (FR-014) | Goal G1 promises preservation "from the moment of hold". |
| Files are tagged *Legal hold*; managers can filter on it (§8.2) | No hold marker is visible outside the case team and instance admins (FR-031, FR-032) | A visible tag reveals silent holds to custodians, and other managers' cases to managers (G5, G6). Automatic retention rules may still delete such files, because a preserved copy is kept. |
| Expiry is paused for all held accounts (FR-10) | Paused for notified holds only; for silent holds content is preserved as it expires (FR-017) | Old items remaining in *Deleted files* would reveal a silent hold. No content is lost either way. |
| The notice shows the start of the account's first hold (§9) | The notice covers its own case only (FR-029) | An earlier date would reveal a silent hold in another case. |
| Any member can mark a destination as on-premises and thereby reach internal addresses (FR-25, §8.5) | The address must also be approved by an instance admin (FR-053, FR-054) | Otherwise guests could use the server to probe internal systems and read their responses. Approval is needed once per platform, and troubleshooting still needs no admin. |
| Instance admins pass the item access check (§8.4) | Admins see cases and logs, but open items only as owner or member (FR-008) | This follows the PRD's own permissions table (§10) and need-to-know. |
| Search covers what the sources return (§8.4) | File search also covers preserved copies (FR-037) | The existing file source finds only files that still exist, so files deleted after the hold but before the search would be preserved yet impossible to find. |
| Source named `calendars`; one "modified" condition for files and calendars (§6.3, FR-13) | Uses the source's real identifier, `calendar`; conditions are checked per source (FR-035) | The shipped calendar source has that identifier and offers event start and end dates, not a modification date. |

### Decisions on the PRD's open questions

- Reminders are not delayed by an out-of-office period. The first notice never waits.
- The load file is CSV only in this release; Concordance DAT is a candidate for a later one.
- Closed cases stay read-only until the owner or an instance admin deletes them. There is no automatic deletion.
- The user-facing term is "Case"; the matter number field serves teams that say "matter".

### Other assumptions

- Closing a case ends the authority to access custodians' live data, so "read-only" means the recorded case material, not the custodians' accounts.
- Exports already created may contain items of a custodian released later. They are kept as case work product until their normal expiry.
- Custodians are not sent a message when a notified hold is released; the case team does this outside Nextcloud if needed.
- Silence is guaranteed towards accounts without administrative access. People with instance admin or server access can see holds.
- eDiscovery managers are trusted to choose custodians from the whole instance; delegating the role is therefore a decision about sensitive access, and the administration section says so.
- Preserved copies do not count towards the custodian's quota. The organisation provides the additional storage.
- Items that were already in *Deleted files* when the hold began are protected, but become searchable only once they are preserved copies.

### Scope boundaries

- Preservation covers files in custodians' home storage. Calendars and contacts are searchable but not preserved. Group folders, external storage, files others share with the custodian, and accounts on other servers are not preserved in this release, although a search may find items there that the custodian can access.
- Mail, Talk and Deck data, retention policies that delete data, redaction, de-duplication, near-duplicate detection and AI-assisted review are out of scope.
- Content that Nextcloud cannot decrypt, such as end-to-end encrypted files, is preserved as stored and cannot be searched or previewed by content.

### Dependencies

- The account-scoped search sources for files, calendars and contacts that are already in Nextcloud 36. They are marked experimental and may change.
- Searching file content requires an installed full-text search index; its completeness limits apply (see FR-036).
- Guest accounts for outside counsel require the separate guests app.
- Email notices require a working mail configuration, and reminders, searches, exports, deliveries and cleanup require working background jobs.
- Milestones: cases, holds and preservation 13 January 2027; search, viewer and exports 20 January; design-partner beta 28 January; feature freeze 18 February; release 25 March 2027.
