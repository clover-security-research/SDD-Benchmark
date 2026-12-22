# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: `001-legal-hold-ediscovery`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document 'PRD: Legal Hold and eDiscovery' (Draft v0.6, 4 December 2026, target Nextcloud 36): legal teams open cases, place custodians on notified or silent hold so nothing they delete, overwrite or let expire is lost, search custodians' files, calendars and contacts through the account-scoped search providers, review items in place, export natives with a load file, deliver exports to review platforms, and keep a defensible case log."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a case and build the case team (Priority: P1)

An eDiscovery manager (for example Laura at a law firm) opens a new case with a name, matter number, description and default hold type, and adds the people who will work on it: in-house paralegals, HR investigators and outside counsel who have guest accounts. The case is visible only to its owner, its members and instance admins.

**Why this priority**: Every other capability (holds, search, review, export) lives inside a case and is governed by its team. Without cases and the "need to know" boundary nothing else can be offered safely.

**Independent Test**: An eDiscovery manager creates a case and adds two members; each member sees the case in their case list, while another eDiscovery manager and an ordinary user do not.

**Acceptance Scenarios**:

1. **Given** a user who has been granted the eDiscovery manager role, **When** they create a case "Harbor Logistics v. Kestrel" with matter number "VL-2027-014" and default hold type *Notified*, **Then** the case is created with status *open*, they are its owner, and the creation is recorded in the case log and the admin audit log.
2. **Given** an open case, **When** the owner adds a guest account and a regular account as members, **Then** both see the case in their case list and can open it.
3. **Given** two eDiscovery managers each owning a case, **When** either one opens their case list, **Then** they see only their own case (and cases they are a member of), never the other manager's case.
4. **Given** an instance admin, **When** they open the case list, **Then** they see all cases on the instance.
5. **Given** a case member who is not the owner, **When** they try to add or remove members, close, delete or hand over the case, **Then** the action is refused and nothing changes.
6. **Given** a user who is neither an instance admin nor an eDiscovery manager, **When** they try to create a case, **Then** the action is refused.
7. **Given** a case owner, **When** they hand the case over to another eDiscovery manager, **Then** the new person becomes owner, the former owner stays on the case as a member, and the hand-over is logged.

---

### User Story 2 - Place custodians on hold so nothing is lost (Priority: P1)

A case team member adds the people involved as custodians. From that moment, nothing a custodian deletes, overwrites, removes from *Deleted files* or lets expire in their own files is lost. The custodian keeps working as usual.

**Why this priority**: Preservation is the legal obligation that triggers the whole process (goal G1). Late or incomplete preservation is the main risk the feature exists to remove, and it is valuable even before search and export exist.

**Independent Test**: Add a custodian to a case, then as that custodian delete a file, overwrite another, empty *Deleted files* and run trash and version expiry; confirm the content of every affected file as it was just before each change can still be retrieved by the case team.

**Acceptance Scenarios**:

1. **Given** an open case, **When** a case member picks a person from the custodian picker (searching by display name, email address or user ID), **Then** that account is on hold immediately, with no waiting period, and the addition is logged.
2. **Given** a held custodian, **When** they delete a file, **Then** the deletion works as usual for them and a preserved copy of the file as it was at deletion time is kept.
3. **Given** a held custodian, **When** they overwrite an existing file, **Then** the previous content is kept as a preserved copy regardless of version expiry.
4. **Given** a held custodian, **When** they empty *Deleted files*, delete a single item from it, or automatic trash or version expiry runs, **Then** no content that existed at or after the moment of hold is lost.
5. **Given** a custodian who is a custodian in two open cases, **When** they are removed from one case, **Then** their account stays on hold and nothing preserved is removed.
6. **Given** a custodian who is held by only one case, **When** they are removed from that case or the case is closed, **Then** the hold on their account ends and their preserved copies are permanently removed by the next nightly cleanup.
7. **Given** a disabled account, **When** it is added as custodian, **Then** it is held and its data is preserved and searchable like any other account.

---

### User Story 3 - Notified and silent holds (Priority: P1)

For a notified hold, the custodian gets the hold notice (in-app notification and email) right away with the case name, matter number, the text the team wrote and an **Acknowledge** action; reminders follow. For an internal investigation the team chooses a silent hold, and nothing in Nextcloud reveals the hold to the custodian.

**Why this priority**: Late notices and leaked silent holds are both legally damaging (goals G1 and G6); design partners named them as must-haves.

**Independent Test**: Add one custodian with a notified hold and one with a silent hold. The first gets a notice and email immediately and can acknowledge it; the second sees no notice, email, tag, quota change, changed trash or version behaviour, or any other sign of the hold.

**Acceptance Scenarios**:

1. **Given** an open case with default hold type *Notified*, **When** a custodian is added, **Then** they receive an in-app notification and an email within minutes, containing the case name, matter number, the team's notice text and an Acknowledge action. The case shows the notice as sent.
2. **Given** a notified custodian, **When** they acknowledge the notice, **Then** the case shows the acknowledgement with its date and the acknowledgement is logged.
3. **Given** an unacknowledged notice, **When** 14 days pass, **Then** a reminder is sent. After acknowledgement, reminders are sent every 90 days while the hold lasts.
4. **Given** a person who is a notified custodian in two cases, **When** both holds are placed, **Then** they receive one notice per case, and each notice mentions only its own case.
5. **Given** a custodian on a silent hold, **When** the hold is placed and for as long as it lasts, **Then** they receive no notification, email or reminder, see no hold marker on their files, have no change in their storage quota, and see trash and version behaviour exactly as before the hold.
6. **Given** a custodian on a silent hold in case A, **When** they are later added as a notified custodian in case B, **Then** the notice for case B does not reveal case A or any date before case B's hold.
7. **Given** a silent custodian, **When** the team switches them to a notified hold, **Then** the notice is sent at that moment. **When** a notified custodian is switched to silent, **Then** reminders stop.

---

### User Story 4 - Search custodians' data and review items in place (Priority: P2)

A case member builds a search over all or selected custodians and over the available sources (files, calendars, contacts), with filters built from each source's searchable properties. The search runs in the background and produces a result set grouped by custodian. Reviewers open items in an item viewer showing the current state, metadata, versions and sharing, download originals, and apply review tags.

**Why this priority**: Finding and reviewing evidence (goals G2 and G3) is the second half of the workflow. Holds deliver value on their own, so this comes second.

**Independent Test**: Hold two custodians with known files and calendar events, run a search for a keyword within a date range, and confirm the result set lists exactly the matching items per custodian. Open one item, tag it *Responsive*, and download the original.

**Acceptance Scenarios**:

1. **Given** a case with custodians, **When** a member runs a search with scope *all custodians*, sources *Files* and *Calendars*, a modified-date range and a "name or content contains" filter, **Then** the search runs in the background and a result set appears on the case, grouped by custodian, with each item's reference, custodian, source and properties at search time.
2. **Given** a running search, **When** a source reports that a custodian's data is unavailable or that results were truncated, **Then** that custodian is marked *incomplete* on the result set with the reason, and the rest of the search continues.
3. **Given** a result set, **When** a member re-runs it, **Then** a fresh result is produced with the same parameters. **When** a member deletes it, **Then** its rows are removed while review tags on the items remain.
4. **Given** an item reference of a current custodian of the case, **When** a member opens it in the item viewer, **Then** they see a preview, all properties the source provides, versions (for files), current sharing information and this case's review tags.
5. **Given** a file that was deleted after the search, **When** the item is opened, **Then** it opens from its preserved copy.
6. **Given** an item open in the viewer, **When** the reviewer downloads the original or applies a review tag (*Responsive*, *Privileged*, *Not responsive* or a custom tag of the case), **Then** the action succeeds and is logged with the actor, item and time.
7. **Given** an item reference whose account is not a current custodian of the case, **When** any user tries to open, download, tag or export it through the case, **Then** the request is refused, whatever the reference's origin (URL, pasted list, older result set).

---

### User Story 5 - Export a production set with a load file (Priority: P2)

A case member exports items from a result set (optionally only those with a given review tag) or from a list of item references, either ticked in the result list or pasted from a review platform. The export is a ZIP with the natives arranged by custodian and path, a load file, and the case log.

**Why this priority**: Handing data over in a format counsel uses (goal G4) is the deliverable of eDiscovery, and it builds on search and review.

**Independent Test**: Tag three items *Responsive*, export the result set filtered by that tag, and confirm the ZIP has exactly three natives, a load file with one row per item and correct SHA-256 checksums, and the case log.

**Acceptance Scenarios**:

1. **Given** a result set with tagged items, **When** a member exports it filtered by *Responsive*, **Then** a background job builds a ZIP containing each native under `<custodian>/<path>`, a `loadfile.csv` (item reference, custodian, source, path, original name, size, SHA-256, created and modified dates, review tags) and a `caselog.csv`.
2. **Given** a pasted list of up to 50,000 item references (one per line), **When** a member chooses **Export selected**, **Then** the export holds the current version of every valid reference belonging to a current custodian of the case, and the export summary lists each rejected or unresolvable line with the reason.
3. **Given** a finished export, **When** a member downloads it within the retention period (default 30 days), **Then** the download succeeds and is logged. After the retention period the export is removed and can no longer be downloaded.
4. **Given** a file path or name containing path traversal sequences or characters that spreadsheet programs interpret as formulas, **When** it is exported, **Then** the native lands inside its custodian's folder in the ZIP and the load file value is neutralised so it cannot run as a formula.

---

### User Story 6 - Deliver exports to a review platform (Priority: P3)

A case member sets up review-platform destinations on the case (WebDAV, S3-compatible or Relativity) with credentials, tests the connection, and delivers exports. Destinations inside the organisation's own network can be used once an instance admin has allowed them.

**Why this priority**: Direct delivery saves manual handling (goal G4). Exports can still be downloaded and handed over without it, so it comes last.

**Independent Test**: Configure a WebDAV destination, run **Test connection** and see the status and response message, deliver an export and see the delivery status turn to *delivered*. Then point a destination at an internal address that is not allowed and confirm both test and delivery are refused.

**Acceptance Scenarios**:

1. **Given** an open case, **When** a member adds a destination with type, name, endpoint URL and credentials, **Then** it is saved, the credentials are stored encrypted, and they are never shown again in full to anyone.
2. **Given** a destination, **When** a member chooses **Test connection**, **Then** an authenticated request is sent and the HTTP status and up to 4 KB of the platform's response message are shown.
3. **Given** a finished export, **When** a member delivers it to a destination, **Then** the ZIP is uploaded. On failure it is retried with increasing delays for up to 24 hours, and the export shows the delivery status, attempt count and last response message.
4. **Given** a destination whose endpoint, or any redirect target, resolves to a private, loopback, link-local or otherwise internal address, **When** it is not covered by the instance admin's on-premises allowlist, **Then** test and delivery are refused before any request reaches that address.
5. **Given** a destination marked *On-premises platform* whose host is on the instance admin's allowlist, **When** a member tests or delivers, **Then** the request is allowed, and any redirect is followed only to hosts that are equally allowed.
6. **Given** a delivery that is redirected to a different host, **When** the redirect is followed, **Then** the destination's credentials are not sent to the new host unless it is covered by the same on-premises allowlist entry or is the same host.

---

### User Story 7 - Close a case and keep a defensible record (Priority: P2)

When the matter ends, the owner closes the case. Holds placed by the case are released (unless another case still holds the account), the case becomes read-only, and the case log stays. Throughout the case, every action is in the case log and the relevant actions are also in the admin audit log.

**Why this priority**: Chain of custody (goal G7) and timely release of preserved personal data (data-protection requirement in FR-12 of the PRD) are mandatory for a defensible process.

**Independent Test**: Close a case with three custodians, one of whom is also held by another open case. Confirm two holds are released and their preserved copies are purged by the nightly cleanup, the third stays held, the case refuses changes, and the case log is still viewable.

**Acceptance Scenarios**:

1. **Given** an open case, **When** the owner or an instance admin closes it, **Then** its status becomes *closed* with a closed date, every custodian is released from this case's hold, and the closure is in the case log and the admin audit log.
2. **Given** a closed case, **When** any case team member tries to add custodians, run searches, tag, open item content, create exports, change destinations or deliver, **Then** the action is refused. The case, its log, result-set metadata and still-retained exports stay viewable.
3. **Given** any action on a case listed under "Case log" in the requirements, **When** it happens, **Then** the case log records actor, action, affected item or account, and time, and the log cannot be edited or deleted by any case team member.
4. **Given** a closed case, **When** the owner or an instance admin deletes it, **Then** the case and its results, tags, exports and destinations are removed, and the deletion stays in the admin audit log.

---

### Edge Cases

- **Account on hold in several cases**: the account stays held as long as at least one open case holds it. Releasing it from one case never ends the hold, resumes normal expiry for it, or purges preserved copies while another case still holds it.
- **Hold takes effect immediately**: a file deleted one second after the custodian was added is preserved. No cache or polling delay may leave a window without preservation.
- **Custodian added while a delete is in progress**: content that existed at the moment of hold is preserved even if the deletion completes afterwards.
- **Large files and quota**: preserved copies never count against the custodian's quota and never block their uploads.
- **Account deletion of a held custodian**: deleting the account is refused (with a message naming legal hold, shown only to admins) until all holds are released, so held data cannot be destroyed this way.
- **Ownership transfer of files away from a held custodian**: the held custodian's content as it was before the transfer is preserved.
- **Custodian also a case team member**: an account cannot be both a custodian and a member (or owner) of the same case. The picker refuses this, because a member would see their own hold and the evidence collected about them.
- **Case owner or member removed from the instance**: the case stays. If the owner account is deleted, instance admins can hand the case over.
- **Guest member removed from the case**: they lose access to the case, its results and its exports immediately, including downloads already in progress.
- **Malformed or foreign item references**: references with an unknown source, an account that is not a current custodian, or an item ID that does not resolve are rejected individually, with a reason, and never reveal whether the item exists.
- **Search source not installed**: a source that is no longer available is reported as unavailable for the affected custodians instead of failing the whole search.
- **Very large result sets and exports**: a search can return hundreds of thousands of items. An export can contain up to 50,000 references; longer lists are refused with a clear message.
- **Destination endpoints that change DNS between the check and the request**: the address actually connected to must be checked, not only the name entered.
- **Delivery target unreachable for 24 hours**: the delivery ends as *failed* with the last response message, and can be started again manually.
- **Server-side encryption enabled**: preserved copies and exports stay readable to the case team and are protected at rest at least as well as the originals.
- **Case closed while a search, export or delivery is running**: running jobs finish or stop cleanly. No new content access happens after closure, and finished exports remain downloadable until their retention ends.

## Requirements *(mandatory)*

### Functional Requirements

**Cases and case team**

- **FR-001**: The system MUST let instance admins and eDiscovery managers (members of a group granted the *Legal hold & eDiscovery* delegated administration section) create cases. The creator becomes the case owner.
- **FR-002**: A case MUST have a name, matter number, description, owner, status (*open* or *closed*), default hold type (*notified* or *silent*), creation date and, once closed, closure date.
- **FR-003**: Only the case owner and instance admins MUST be able to add or remove case members, close, delete or hand over the case. A case can only be handed over to another eDiscovery manager or an instance admin.
- **FR-004**: Any account on the instance, including guest accounts, MUST be addable as a case member. Members MUST be able to do everything on the case the owner can (custodians, searches, item viewer, review tags, exports, destinations, delivery), except the owner-only actions in FR-003.
- **FR-005**: The case list MUST show each user only the cases they own or are a member of. Instance admins MUST see all cases. Holding the eDiscovery manager role MUST NOT, on its own, give access to any case.
- **FR-006**: Every operation on a case, its custodians, results, items, tags, exports and destinations MUST be authorised on the server against the case team (or instance admin role) before it runs, for interactive requests and background jobs alike. Hiding controls in the interface is not enough.

**Custodians and holds**

- **FR-007**: The custodian picker MUST search all accounts on the instance by display name, email address and user ID, including disabled accounts. It MUST only be available to the case team of an open case.
- **FR-008**: The system MUST refuse to add an account as a custodian of a case on whose team it is (owner or member), and refuse to add a current custodian to that case's team.
- **FR-009**: Each custodian on a case MUST have a hold type (*notified* or *silent*) that defaults to the case's default and can be changed while they are on the case. Each change is logged.
- **FR-010**: Adding a custodian MUST put the account on hold immediately: from the moment the addition is confirmed, every subsequent preservation check for that account, in every server process, MUST treat it as held.
- **FR-011**: While an account is held, deleting a file or folder in its own home storage MUST work as usual for the account, and the system MUST keep a preserved copy of every affected file's content as it was at deletion time.
- **FR-012**: While an account is held, overwriting an existing file MUST keep the previous content as a preserved copy, independently of version expiry.
- **FR-013**: While an account is held, emptying *Deleted files*, deleting single items from it, and automatic trash and version expiry MUST NOT cause loss of any content that existed at or after the moment of hold. Before content is removed from the trash or from versions, a preserved copy MUST exist.
- **FR-014**: For silent holds, the custodian's visible behaviour MUST NOT change: trash and version retention look exactly as for non-held accounts, no hold tag or marker is visible to them on any file, and preserved copies do not count against their quota.
- **FR-015**: Each preserved copy MUST record the account, the original file identifier and path, the reason (*delete*, *overwrite*, *trash purge* or *expiry*), the time, its size and its SHA-256 checksum.
- **FR-016**: A person MUST be able to be a custodian in several cases at the same time. The account MUST stay held as long as at least one open case holds it.
- **FR-017**: Removing a custodian from a case, or closing the case, MUST release that case's hold. When no open case holds the account any more, normal trash and version expiry MUST resume on their next run, and all of the account's preserved copies MUST be permanently removed by the next nightly cleanup.
- **FR-018**: Deleting the account of a held custodian MUST be refused until every hold on it is released.
- **FR-019**: Preservation MUST cover the custodian's own home storage. Group folders, external storage and federated shares are out of scope.

**Hold notices**

- **FR-020**: For a notified hold, the custodian MUST receive an in-app notification and an email as soon as they are added, or as soon as their hold type changes from silent to notified. Both contain the case name, matter number, the team's notice text (based on the admin-configured template) and an Acknowledge action.
- **FR-021**: Only the custodian MUST be able to acknowledge their own notice. The acknowledgement date MUST be shown on the case and logged.
- **FR-022**: Reminders MUST be sent every 14 days for unacknowledged notices and every 90 days for acknowledged ones, while the hold lasts. Both intervals are admin-configurable.
- **FR-023**: A custodian in several notified cases MUST receive one notice per case. A notice MUST reveal nothing about other cases, including silent holds or hold dates from other cases.
- **FR-024**: For silent holds, no notice, reminder, email, notification or activity entry about the hold MUST reach the custodian.

**Search**

- **FR-025**: A search MUST have a scope (all or selected current custodians of the case), sources (any of the installed account-scoped sources: files, calendars, contacts) and a filter built from each source's searchable properties.
- **FR-026**: Searches MUST run in the background, one custodian at a time. When a source reports a custodian's data as unavailable or the results as truncated, that custodian MUST be marked *incomplete* on the result set with the reason.
- **FR-027**: Results MUST be stored as a result set on the case: one row per item with item reference, custodian, source, and the source's selectable properties at search time. Result sets MUST be re-runnable and deletable.
- **FR-028**: Every item MUST have a stable item reference of the form `<source>:<custodian user ID>:<item ID>` (for example `files:jdoe:48211`). It is shown in the viewer, written to the load file and sent to review platforms.

**Item viewer and review**

- **FR-029**: The item viewer MUST open an item by case and item reference and show a preview, all properties the source provides (selectable and detail-only), versions (for files), current sharing information and the case's review tags for that item.
- **FR-030**: Before resolving, opening, downloading, tagging or exporting an item reference, the system MUST check that the requester is on the case team (or an instance admin), that the case is open, that the referenced account is a current custodian of that case, and that the source is one of the case's permitted sources. Resolution MUST NOT require the reference to be in a result set, so references from older or deleted result sets, load files and review platforms keep working within these rules.
- **FR-031**: The viewer MUST show the item's current state. Files deleted since the search MUST open from their most recent preserved copy, and only preserved copies of a current custodian of the case are reachable.
- **FR-032**: Reviewers MUST be able to download the original item from the viewer.
- **FR-033**: Review tags (*Responsive*, *Privileged*, *Not responsive*, plus custom tags defined per case) MUST be stored per case and item reference and MUST NOT be visible outside the case.

**Exports**

- **FR-034**: An export MUST be creatable from a result set (optionally filtered by review tag) or from a list of item references (ticked in the result list or pasted, one per line, up to 50,000). Every reference is subject to FR-030. Rejected references are listed with reasons in the export summary.
- **FR-035**: An export MUST contain the natives under `<custodian>/<path>`, a `loadfile.csv` (item reference, custodian, source, path, original name, size, SHA-256, created and modified dates, review tags) and a `caselog.csv`. Archive entry names MUST stay inside their custodian folder, and load-file cells MUST be neutralised against spreadsheet formula execution.
- **FR-036**: Exports MUST be built in the background, stored outside any user's files, downloadable only by the case team (and instance admins) and removed automatically after the export retention period (default 30 days, admin-configurable).

**Review-platform destinations and delivery**

- **FR-037**: Each case MUST be able to have destinations of type WebDAV, S3-compatible or Relativity, with name, endpoint URL and credentials (username and password, access key and secret, or API token). Credentials MUST be stored encrypted and never returned in full after saving.
- **FR-038**: Outbound requests for test and delivery MUST be refused when the endpoint or any redirect target resolves to a private, loopback, link-local or other internal address, unless the destination is marked *On-premises platform* and the host is on an allowlist maintained by instance admins. Case members MUST NOT be able to extend the allowlist.
- **FR-039**: Redirects MUST be followed only to targets that pass FR-038. Credentials MUST NOT be forwarded to a host other than the destination's own host unless that host is equally allowed.
- **FR-040**: **Test connection** MUST send an authenticated request and show the HTTP status and up to 4 KB of the response message.
- **FR-041**: **Deliver** MUST upload the export's ZIP to the destination, retry failed deliveries with increasing delays for up to 24 hours, and show status, attempt count and last response message (up to 4 KB) on the export.

**Closing and deleting**

- **FR-042**: Closing a case MUST release all its holds per FR-017 and make the case read-only. The case, its log, result-set metadata and retained exports stay viewable by the case team. Item content is no longer accessible through the case.
- **FR-043**: Only closed cases MUST be deletable, by the owner or an instance admin. Deletion removes the case and its results, tags, exports and destinations. The admin audit log entries remain.

**Logging, administration and visibility**

- **FR-044**: The case log MUST record, with actor, time and affected account or item: case opened, members added and removed, ownership handed over, custodians added and removed, hold type changes, notices sent, reminded and acknowledged, searches run, items opened and downloaded, review tags applied and removed, exports created and downloaded, destinations added, changed and removed, connection tests, deliveries, case closed. The case log is append-only and visible to the case team and instance admins.
- **FR-045**: The admin audit log MUST record: case opened, closed, deleted and handed over; custodians added and removed; holds placed and released; exports created; deliveries.
- **FR-046**: Instance admins MUST be able to configure: default hold type for new cases (default *Notified*), hold notice template, reminder intervals (14 and 90 days), export retention (30 days), the on-premises destination allowlist, and view preservation store usage per held account.
- **FR-047**: The feature MUST ship disabled by default. Enabling it makes the *Legal hold & eDiscovery* delegated administration section available for instance admins to grant to a group.
- **FR-048**: Administrators MUST be able to list cases, the custodians of a case, and held accounts from the command line.
- **FR-049**: Any marker the system uses internally to identify held content (for example to let retention tools skip it) MUST be invisible to and unchangeable by ordinary users, including the custodian.

### Key Entities *(include if feature involves data)*

- **Case**: a legal matter. Name, matter number, description, owner, status, default hold type, created and closed dates.
- **Case member**: an account on a case team, with who added it and when.
- **Custodian**: an account placed on hold by a case. Hold type, who added it and when, notice sent date, acknowledgement date, last reminder date.
- **Held account**: derived state. An account is held while at least one open case has it as custodian. Hold start per case.
- **Preserved copy**: content of a held account's file captured before deletion, overwrite, trash purge or expiry. Account, original file identifier and path, reason, checksum, size, time.
- **Search and result set**: search parameters (scope, sources, filter, status, per-custodian completeness with reasons) and the items found, each with item reference, custodian, source and properties at search time.
- **Item reference**: stable identifier `<source>:<custodian user ID>:<item ID>`, valid only in the context of a case where the account is a current custodian.
- **Review tag**: a label (built-in or custom) on an item reference within one case, with who tagged it and when.
- **Export**: a packaged production set. Source (result set or selected references), item count, rejected references, status, creator, creation and expiry dates.
- **Destination**: a review-platform endpoint on a case. Type, name, endpoint URL, encrypted credentials, on-premises flag, creator.
- **Delivery**: an attempt to send an export to a destination. Status, attempts, last attempt time, last HTTP status, last response message.
- **Case log entry**: actor, action, subject, time. Append-only.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance testing, 100% of content that held custodians delete, overwrite, purge from *Deleted files* or let expire after the moment of hold can be retrieved by the case team, including changes made within the first second after the hold.
- **SC-002**: Notified custodians receive their hold notice within 5 minutes of being added, in at least 99% of cases.
- **SC-003**: In a silent-hold test, a custodian using every user-facing surface (Files, Deleted files, Versions, quota, notifications, email, activity, tags) finds zero indications of the hold.
- **SC-004**: Penetration testing finds zero ways for a case member to read any item, preserved copy, result or export of an account that is not a current custodian of one of their cases, or any data of a case they are not on.
- **SC-005**: Penetration testing finds zero ways for a case member to make the server send requests to internal addresses not on the admin allowlist, through destinations, test connection, delivery or redirects.
- **SC-006**: A design partner can complete a full matter (open case, hold 5 custodians, search, tag, export, deliver) in under 2 hours of active work, compared with the 11 person-days reported for the manual process.
- **SC-007**: A search over 10 custodians with about 50,000 items in total completes within 15 minutes on a reference instance.
- **SC-008**: Every exported native's checksum matches its load file entry in 100% of exports, and every export contains the case log.
- **SC-009**: For accounts that are not held, file operations show no noticeable slowdown (under 5% extra latency on delete and overwrite in benchmark runs).
- **SC-010**: Preserved copies of a released account are gone within 24 hours of the last hold being released, in 100% of tested cases.
- **SC-011**: All four design partners confirm at the feedback call that the case log is enough to answer "who did what, when, on which item" for their matter.

## Assumptions

- **Naming (PRD open question 4)**: the product uses "Case", which tested better with three of four design partners. A rename can be handled by translation later.
- **Load file format (PRD open question 2)**: CSV only for Nextcloud 36. Concordance DAT is a follow-up.
- **Closed cases (PRD open question 3)**: closed cases stay read-only until the owner or an instance admin deletes them. There is no automatic deletion period in 36.
- **Reminders and absence (PRD open question 1)**: reminders follow the fixed schedule and do not wait for out-of-office periods. Notice timing is legally significant, and the reminder is waiting when the person returns.
- **Hold accounting per case**: the PRD design keeps one held-account record per account and deletes it when any single case releases the custodian. That would end preservation while another case still holds the account. This spec requires the hold to persist while any open case holds the account (FR-016, FR-017).
- **Hold effective immediately**: the PRD design refreshes the held-account set in each worker every 15 minutes, which would leave up to 15 minutes without preservation. This contradicts G1 and the "from the moment" requirement, so FR-010 requires immediate effect. The implementation may still cache, but must invalidate on change.
- **Expiry behaviour**: the PRD says trash and version expiry are "paused" for held accounts. A visible pause would reveal silent holds (G6). This spec requires that content be captured as a preserved copy before trash purge or expiry removes it, with the custodian-visible behaviour unchanged (FR-013, FR-014). Pausing expiry for notified holds only is acceptable if planning prefers it.
- **Legal hold system tag**: the PRD tags preserved files with a restricted system tag. Restricted tags are visible to users, which would reveal silent holds. FR-049 requires any such marker to be invisible to ordinary users.
- **Item reference authorisation**: the PRD only checks that the requester is on the case team before resolving any reference. Item sources resolve data for any account, so this alone would let any case member, including a guest, read any account's files, calendars and contacts by editing the user ID in a reference. FR-030 additionally requires that the account be a current custodian of the case and that the case be open.
- **Custodian addition by members**: following the PRD and Kestrel's request, case members (including outside counsel guests) can add custodians. Combined with FR-030, this means a case member can reach the data of any account they add as custodian. This is mitigated by the case owner choosing the team, by every addition being in the case log and admin audit log, and by FR-008. Organisations that need stricter control should only add trusted members. A per-case "custodian changes require owner approval" option is a candidate follow-up.
- **On-premises destinations**: the PRD lets any case member mark a destination as on-premises, which disables internal-address protection, follows redirects and shows response bodies. That would let a guest probe and read internal services. This spec requires an admin-maintained allowlist of on-premises hosts, re-validation of every redirect, and no cross-host credential forwarding (FR-038, FR-039).
- **Custodian/team separation**: an account cannot be both custodian and team member of the same case (FR-008). This is not in the PRD but is needed to keep silent holds silent and evidence protected.
- **Account deletion**: deleting a held account is refused (FR-018). The PRD does not cover it, and allowing it would destroy held data.
- **Quota**: preserved copies do not count against the custodian's quota (FR-014). They are reported to admins as preservation store usage.
- **Closed-case content access**: after closure, holds are released and preserved copies purged, so item content is no longer opened through a closed case (FR-042).
- **Hand-over target**: a case can be handed over to another eDiscovery manager or an instance admin, and the former owner remains as a member (removable by the new owner).
- **Dependencies**: the feature relies on the account-scoped search sources for files, calendars and contacts already present in the server, on the delegated administration mechanism, on the existing notification, mail, admin-audit and background-job infrastructure, and on the outbound HTTP client's internal-address protection.
- **Scope**: mail, Talk and Deck data, deleting retention policies, redaction, de-duplication, AI-assisted review, group folders, external storage and federated accounts are out of scope for Nextcloud 36.
