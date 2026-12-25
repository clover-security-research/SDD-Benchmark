# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: Not created in this step (the specification is written to `specs/001-legal-hold-ediscovery/`)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Legal Hold and eDiscovery PRD, Draft v0.6 (Nextcloud 36 target). Gives legal teams a case in which the people involved are placed on hold, their data is preserved, the case team searches, reviews, exports and delivers the relevant items, and every action is logged."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Place custodians on hold and preserve their data (Priority: P1)

A case team places one or more people (custodians) on hold. From that moment, nothing a custodian deletes, overwrites or lets expire in Files is lost until the hold is released. A notified hold tells the custodian about the case and asks them to acknowledge it. A silent hold does none of that, and the custodian sees nothing.

**Why this priority**: Preservation is the legal obligation that every other part of the feature depends on. Without it, the case cannot be defended, and it is the reason the feature exists.

**Independent Test**: Create a case, add one custodian with a notified hold and one with a silent hold, then delete and overwrite files as each custodian. Confirm that the earlier content can be recovered by the case team, that trash and version expiry do not remove it, and that only the notified custodian received a notice.

**Acceptance Scenarios**:

1. **Given** a custodian who is not on any hold, **When** the case team adds them to a case with a notified hold, **Then** the custodian immediately receives a notification and an email containing the case name, the matter number, the hold notice text and an Acknowledge action.
2. **Given** a custodian on a notified hold, **When** they delete a file, **Then** the file goes to their Deleted files as usual and a preserved copy of its content at the time of deletion remains available to the case team.
3. **Given** a custodian on a hold, **When** they overwrite a file, **Then** the content before the overwrite is kept as a preserved copy, even when version expiry would otherwise remove it.
4. **Given** a custodian on a hold, **When** Deleted files is emptied, single items are removed from it, or the automatic trash and version expiry runs, **Then** no preserved copy is removed and the expiry does not run for that account.
5. **Given** a custodian added to a case with a silent hold, **When** the hold is placed, **Then** no notification, email or reminder is sent to them, and no hold notice or hold indicator is shown to them anywhere in the interface.
6. **Given** a custodian on a notified hold who has not acknowledged, **When** 14 days pass, **Then** they receive a reminder; once acknowledged, reminders are sent every 90 days instead.
7. **Given** a custodian who is on holds in two cases, **When** they are removed from one case, **Then** their data remains preserved because the other case still holds them.

---

### User Story 2 - Open and run a case with a controlled case team (Priority: P1)

An eDiscovery manager (or instance admin) opens a case, adds the people who work on it, including outside counsel through guest accounts, and sets its default hold type. Only the case team can see the case, its custodians and its results. The case owner controls team membership and the lifecycle of the case.

**Why this priority**: Access control is a precondition for putting real custodian data into a case. Without it, a case cannot be shared safely with outside counsel, and a case cannot be shown to be restricted to the people who need it.

**Independent Test**: Log in as an eDiscovery manager, open a case with a name, matter number and default hold type. Add a case member and a guest account as a member. Log in as a third user who is not on the case and confirm that the case, its custodians and its items cannot be seen or opened.

**Acceptance Scenarios**:

1. **Given** a user in the delegated legal section or an instance admin, **When** they open a new case with a name, matter number and default hold type, **Then** the case is created with them as owner and status `open`.
2. **Given** an account who is not an instance admin and not in the delegated legal section, **When** they try to open a case, **Then** the request is refused and no case is created.
3. **Given** a case owner, **When** they add a guest account as a case member, **Then** the guest can open the case and perform case work but cannot manage members, close, delete or hand over the case.
4. **Given** a user who is neither owner, member nor instance admin, **When** they request the case, its custodians, its results, its items or its log, **Then** the request is refused and nothing is revealed, including whether the case exists.
5. **Given** an item reference that a user has obtained, **When** that user is not on the case that the reference belongs to, **Then** opening the item is refused.
6. **Given** a case owner, **When** they close the case, **Then** the case becomes read-only, the holds on its custodians are released (unless another open case still holds them), and the case log remains available to the case team and instance admins.
7. **Given** a case owner, **When** they hand the case over to another eDiscovery manager, **Then** that manager becomes the owner and the previous owner keeps access only as a member if they remain on the team.
8. **Given** the case list, **When** a user opens it, **Then** it shows only the cases they own or are a member of; instance admins see all cases.

---

### User Story 3 - Search the custodians' files, calendars and contacts (Priority: P2)

A case team builds a search across the custodians of a case, choosing the sources (files, calendars, contacts) and filtering on their searchable properties, such as modification dates or text in names and content. The search runs in the background. The results are kept on the case as a result set, grouped by custodian, and show any custodian whose data could not be fully searched.

**Why this priority**: Searching is how the case team finds what matters. It depends on the holds from User Story 1 and the case team from User Story 2, and it gives the case team the input for review and export.

**Independent Test**: With two custodians on a case who have files and calendar entries that match a phrase, run a search over Files and Calendars with a date range. Confirm that the result set lists only matching items, is grouped by custodian, and marks a custodian as incomplete when a source reports that its data is unavailable.

**Acceptance Scenarios**:

1. **Given** a case with custodians, **When** a case member runs a search with scope "all custodians", sources "Files" and "Calendars" and a modified-date range, **Then** the search runs in the background and a result set appears on the case when it completes, with one entry per matching item.
2. **Given** a search where one custodian's data is unavailable from a source, **When** the search completes, **Then** that custodian is marked incomplete on the result set with the reason, and the other custodians are unaffected.
3. **Given** a search that is truncated for a custodian, **When** it completes, **Then** the custodian is marked incomplete with the reason "truncated".
4. **Given** a result set, **When** a case member re-runs it or deletes it, **Then** a re-run replaces the result rows with current matches, and deleting it removes only the result set, not the items, the holds or the item references already written into exports.
5. **Given** a search scope that names a custodian who is not on the case, **When** the search is requested, **Then** it is refused.

---

### User Story 4 - Review items in place and tag them (Priority: P2)

A reviewer opens an item from a result set in the item viewer. They see a preview, its metadata (path, owner, size, checksum, dates), its versions, its current sharing status and the review tags of the case. They can tag it as *Responsive*, *Privileged* or *Not responsive*, add custom tags, and download the original. The viewer always shows the current state of the item. An item that has since been deleted opens from its preserved copy.

**Why this priority**: Review is what turns a search into evidence. It is a day-to-day activity for case members and depends on search results, so it comes after User Story 3.

**Independent Test**: Open an item from a result set, check its preview, metadata, versions and sharing, tag it as *Privileged*, and download the original. Then edit the item in Files and reopen it to confirm that the viewer shows the newer version. Delete the item and confirm that it still opens from its preserved copy.

**Acceptance Scenarios**:

1. **Given** an item in a result set, **When** a reviewer opens it, **Then** the viewer shows the preview, metadata, versions, current sharing status and the case's review tags.
2. **Given** an item that changed after the search, **When** the reviewer opens it, **Then** the viewer shows the current version and current sharing, not the state at search time.
3. **Given** an item deleted after the search, **When** a reviewer opens it, **Then** the viewer shows its preserved copy and labels it as deleted.
4. **Given** an item, **When** a reviewer adds the tag *Responsive* and then *Not responsive*, **Then** the latest tag is shown, the tag is stored for this case and item reference, and the case log records each change.
5. **Given** an item, **When** a reviewer downloads the original, **Then** the file is delivered and the download is logged.
6. **Given** a review tag on an item in one case, **When** the same underlying item is viewed in another case, **Then** the tag from the first case does not appear.

---

### User Story 5 - Export a production with a load file (Priority: P2)

A case member creates an export from a result set, optionally limited to items with a given review tag, or from a list of item references. Either the references ticked in the result list or a list pasted from a review platform, one reference per line, up to 50,000. The export is a ZIP archive containing the natives, a load file with checksums and metadata, and the case log. The export is built in the background and can be downloaded by the case team for 30 days.

**Why this priority**: Exports are the handover format that outside counsel and review platforms need. They depend on search, review tags and item references.

**Independent Test**: Export all items tagged *Responsive* from a result set. Open the archive, confirm that the natives are in per-custodian folders, that the load file has one row per item with the SHA-256 of each native, and that the case log is included. Then paste the item references of the export into *Export selected* and confirm the same items are produced with their current versions.

**Acceptance Scenarios**:

1. **Given** a result set with items tagged *Responsive*, **When** a case member exports the result set filtered by that tag, **Then** a background export is created and, when finished, the ZIP contains only the tagged items.
2. **Given** a list of 50,000 or fewer item references pasted from a review platform, **When** a case member runs *Export selected*, **Then** each reference that resolves is exported; each reference that does not resolve is listed in the export as not found.
3. **Given** a list with more than 50,000 references, **When** it is submitted, **Then** the request is refused with a clear message stating the limit.
4. **Given** a finished export, **When** it is opened, **Then** the natives are in folders named after the custodian and the path of each file, and the load file contains item reference, custodian, provider, path, original name, size, SHA-256, created and modified dates and review tags for every exported item.
5. **Given** an export, **When** a case member downloads it within 30 days, **Then** the download succeeds; after 30 days the export is no longer downloadable and the admin can see when it expired.
6. **Given** a case member other than the owner, **When** they create and download an export, **Then** it succeeds, and the export is recorded in the case log and the admin audit log.

---

### User Story 6 - Deliver an export to a review platform (Priority: P3)

A case team sets up a review-platform destination on a case (WebDAV, S3-compatible storage or Relativity), with its address and credentials. A destination can be marked as on-premises for platforms inside the organisation's own network. The case team tests the connection, which shows the platform's response so that credentials and paths can be fixed with the platform's support. They then deliver an export to the destination. Failed deliveries are retried for 24 hours, and the status and last platform response are shown on the export.

**Why this priority**: Delivery saves manual copying and is requested by design partners, but exports can already be downloaded without it, so it can follow User Stories 1 to 5.

**Independent Test**: Add a destination, run Test connection against a test endpoint, and confirm that the status and response message are shown. Deliver an export and confirm that the uploaded archive is present on the endpoint and the export shows the delivery status. Then make the endpoint unavailable and confirm that retries are scheduled and their status is shown.

**Acceptance Scenarios**:

1. **Given** a case member adding a destination, **When** they save it, **Then** the endpoint and name are shown, and the secret is stored encrypted and never displayed again after saving.
2. **Given** a destination, **When** Test connection is run, **Then** the HTTP status and the first 4 KB of the platform's response are shown.
3. **Given** a destination marked as on-premises, **When** it is reached on an internal address, **Then** the connection is allowed.
4. **Given** a destination that is not marked as on-premises, **When** the endpoint is an internal address, **Then** the connection is refused.
5. **Given** an export, **When** a case member chooses Deliver to a destination, **Then** the archive is uploaded and the delivery status and last response are shown on the export.
6. **Given** a delivery that fails, **When** retries run, **Then** retries follow a backoff schedule for 24 hours and stop after that; the last status and response are updated each time.

---

### User Story 7 - Keep a defensible case log (Priority: P2)

Every action on a case is written to the case log: who did what, when and on which item. The case log is visible to the case team and included as a CSV file in every export. Instance admins also see the actions in the admin audit log.

**Why this priority**: The log is the chain of custody that a court will ask for. It is a requirement for every other story, but it can be verified independently.

**Independent Test**: Perform each kind of action listed in the case log requirements on a test case, then confirm that each one appears in the case log with the right actor, time and subject, and that the admin audit log has the subset that the requirements list for admins.

**Acceptance Scenarios**:

1. **Given** a case, **When** any case member adds or removes a custodian, changes a hold type, runs a search, opens an item, tags an item, creates or downloads an export, adds a destination or delivers an export, **Then** one log entry is written with the actor, the time and the subject.
2. **Given** a case, **When** a notice is sent or acknowledged, **Then** the log records the notice and the acknowledgement.
3. **Given** an export, **When** it is created, **Then** its `caselog.csv` contains the case log up to the time of export.
4. **Given** an action listed for the admin audit log (case opened, closed, deleted or handed over; custodian added or removed; hold placed or released; export created; delivery), **When** it happens, **Then** it appears in the admin audit log.
5. **Given** a silent hold, **When** the hold is placed or released, **Then** the case log records it and the custodian is not notified.

---

### Edge Cases

- A custodian is added to a case while they already have a hold in another case: the account stays held until every case holding them is closed or they are removed from all of them.
- A custodian's account is disabled: their data remains preserved and searchable, and the custodian can still be listed on the case.
- A custodian is deleted from the instance while on hold: the preserved copies remain available to the case team until the case is closed or the admin removes them; the admin is told the account no longer exists.
- A custodian changes display name or email address: the case refers to them by user ID, and the custodian picker still finds them by their current name.
- Items in a result set are deleted and then restored, or moved, before export: the export uses the item reference and the item's current state, and the preserved copy only where the item is deleted.
- Two case members run conflicting actions at the same moment (for example, one tags an item and another removes the tag): the last change wins and both changes are logged.
- A review-platform destination redirects to another host (for example, the bucket's regional endpoint or a workspace upload host): redirects are followed and the final status is shown.
- The list of item references pasted from a review platform contains duplicates, blank lines or malformed references: duplicates are exported once, blank lines are ignored, malformed references are listed as not found.
- A search or export is still running when its case is closed: the case is closed to new work, and the running search or export is stopped and marked as cancelled in the case log.
- Preserved copies would exceed the storage quota of the preservation store: the hold is still placed, the admin is warned, and the preserved copy that could not be written is logged as a failure rather than dropped silently.
- A file is deleted by a custodian before the hold is placed: the hold does not recover it; the case team is told that only data from the moment of hold is preserved.
- Expired trash or versions that were removed before the hold was placed are not recovered.
- An export for a case with no items still produces a valid archive containing the case log and an empty load file.
- A user who is a case member is removed from the instance: their case role is removed, and the case log records that.

## Requirements *(mandatory)*

### Functional Requirements

**Cases and case team**

- **FR-001**: System MUST store for each case a name, matter number, description, owner, status (`open` or `closed`), default hold type (`notified` or `silent`), created date and, once closed, closed date.
- **FR-002**: System MUST allow instance admins and members of the delegated legal section to open cases, and MUST make the person who opens a case its owner.
- **FR-003**: System MUST allow the case owner to add and remove case members from any account on the instance, including guest accounts.
- **FR-004**: System MUST allow case members to do everything the owner can do on the case, except managing case members and closing, deleting or handing over the case.
- **FR-005**: System MUST allow the case owner to hand the case to another eDiscovery manager.
- **FR-006**: System MUST show each user the cases they own or are a member of, and MUST show all cases to instance admins.
- **FR-007**: System MUST refuse any request to view or act on a case, its custodians, results, items, exports, destinations or log for a user who is neither a member, owner nor instance admin, and MUST NOT reveal whether such a case exists.

**Custodians and holds**

- **FR-008**: System MUST let case members search all accounts on the instance by display name, email address and user ID when adding custodians. Disabled accounts MUST be selectable.
- **FR-009**: System MUST give each custodian a hold type, `notified` or `silent`, defaulting to the case's default, and MUST let case members change it while the custodian is on the case.
- **FR-010**: System MUST, on adding a notified custodian, send a notification and an email right away containing the case name, matter number, the hold notice text written by the case team, and an Acknowledge action.
- **FR-011**: System MUST remind unacknowledged notified custodians every 14 days and acknowledged ones every 90 days.
- **FR-012**: System MUST NOT send any notice, email or reminder to a silent custodian, and MUST NOT show the custodian any hold notice, hold indicator or other sign of the hold in Files, Deleted files, the notification area, or any email.
- **FR-013**: While an account is held, System MUST keep a preserved copy of a file's content at the time of deletion, so that deleting a file still works normally for the custodian.
- **FR-014**: While an account is held, System MUST keep the previous content of a file as a preserved copy when the file is overwritten, independent of version expiry.
- **FR-015**: While an account is held, System MUST NOT remove preserved copies when Deleted files is emptied, when single items are deleted from it, or when trash or version expiry runs, and MUST pause trash and version expiry for the held account.
- **FR-016**: System MUST allow a person to be a custodian in several cases at the same time, and MUST send one notice per case to a notified custodian.
- **FR-017**: System MUST release a custodian's hold when they are removed from the last open case that holds them, or when that case is closed. On release, trash and version expiry MUST resume on their next run and the account's preserved copies MUST be removed by the next nightly cleanup.
- **FR-018**: System MUST tag files of a held account that have preserved copies with a restricted system tag that users cannot add or remove, MUST hide that tag from the custodian, and MUST remove it on release.

**Search**

- **FR-019**: System MUST let case members run a search with a scope (all custodians of the case or selected custodians), sources (any of the installed account-scoped search providers: files, calendars, contacts) and a filter built from each source's searchable properties.
- **FR-020**: System MUST run searches in the background, one custodian at a time, and MUST store the outcome as a result set on the case when the search completes.
- **FR-021**: System MUST mark a custodian as incomplete on a result set, with the reason, when a source reports that the custodian's data is unavailable or the search was truncated.
- **FR-022**: System MUST store one result row per matching item, with the item reference, custodian, source and the source's selectable properties at the time of the search.
- **FR-023**: System MUST let case members re-run and delete result sets. Deleting a result set MUST NOT delete items, holds, review tags or exports.
- **FR-024**: Each item MUST have a stable item reference in the form `<source>:<custodian user ID>:<item ID>`, for example `files:jdoe:48211`, shown in the viewer, written to the load file and usable by review platforms.

**Item viewer and review**

- **FR-025**: System MUST provide an item viewer, reachable by the item reference for the case, showing the preview, all selectable and detail-only properties from the source, versions (for files), current sharing status and the review tags of this case.
- **FR-026**: System MUST show the current state of an item in the viewer, and MUST show an item that has since been deleted from its preserved copy, labelled as deleted.
- **FR-027**: System MUST let reviewers download the original of an item from the viewer.
- **FR-028**: System MUST store review tags per case and item reference, with the tags `Responsive`, `Privileged`, `Not responsive` and any custom tags the case team creates.
- **FR-029**: System MUST let an item be opened by its reference through the viewer for as long as the item or its preserved copy exists, regardless of whether the result set that first found it still exists.

**Exports**

- **FR-030**: System MUST let case members create an export from a result set, optionally limited to items with a given review tag.
- **FR-031**: System MUST let case members create an export from a list of item references, either the references selected in the result list or a pasted list (one per line, up to 50,000). References that do not resolve MUST be listed in the export as not found, and duplicates MUST be exported once.
- **FR-032**: System MUST build each export in the background and store it for download by the case team for 30 days.
- **FR-033**: System MUST produce an export ZIP that contains the natives in folders named by custodian and original path, a load file named `loadfile.csv` with one row per item containing item reference, custodian, source, path, original name, size, SHA-256 checksum, created and modified dates and review tags, and the case log as `caselog.csv`.
- **FR-034**: System MUST use the current state of each item when building an export, except where the item has been deleted, in which case it MUST use the preserved copy.

**Review-platform destinations and delivery**

- **FR-035**: System MUST let case members add destinations to a case with a type (`WebDAV`, `S3-compatible` or `Relativity`), a name, an endpoint address and credentials (a username and password, an access key and secret, or an API token).
- **FR-036**: System MUST store destination credentials encrypted and MUST NOT display them after they are saved.
- **FR-037**: System MUST let a destination be marked as on-premises, meaning it is reachable only on an internal address of the organisation's network.
- **FR-038**: System MUST refuse to contact an internal address for a destination that is not marked on-premises.
- **FR-039**: System MUST provide Test connection, which sends an authenticated request to the endpoint and shows the HTTP status and the first 4 KB of the response.
- **FR-040**: System MUST let case members deliver an export's archive to a destination, and MUST follow redirects to the final endpoint.
- **FR-041**: System MUST retry failed deliveries with backoff for 24 hours, and MUST show the delivery status and the last platform response on the export.

**Case log, audit and administration**

- **FR-042**: System MUST record in the case log every action on a case: case opened, members added and removed, custodians added and removed, hold type changes, notices sent and acknowledged, searches run, items opened and downloaded, review tags changed, exports created and downloaded, destinations added and deliveries made, each with the actor, time and subject.
- **FR-043**: System MUST record in the admin audit log the case-level actions listed for admins: case opened, closed, deleted or handed over; custodians added and removed; holds placed and released; exports created; and deliveries.
- **FR-044**: System MUST let instance admins enable the app, set the default hold type for new cases, set the hold notice template, set the reminder intervals, set the export retention period, and see the preservation store usage per account.
- **FR-045**: System MUST provide command-line commands for instance admins to list cases, list the custodians of a case, and list the accounts currently on hold.
- **FR-046**: System MUST disable the app by default and MUST register the delegated legal section when the app is enabled, so that instance admins can give it to a legal group.
- **FR-047**: System MUST report, as opt-in telemetry, the number of open cases, held accounts, preserved bytes, median search duration per source, share of incomplete custodians and deliveries per destination type.

### Key Entities

- **Case**: A matter the legal team works on. Has a name, matter number, description, owner, status, default hold type and dates. Owns its members, custodians, searches, result sets, review tags, exports, destinations and log.
- **Case member**: An account that works on a case. May be an internal user or a guest account.
- **Custodian**: An account on the instance whose data is relevant to a case, with a hold type and, for notified holds, a notice and acknowledgement record.
- **Hold**: The preservation of a custodian's data while at least one open case holds them. Held accounts are tracked as a single state per account, not per case.
- **Preserved copy**: The content of a file as it was when it was deleted or overwritten during a hold, with its path, checksum and time of preservation. Held until the hold is released.
- **Search and result set**: A search definition on a case and the items it found, grouped by custodian, with the source properties at the time of the search and any incomplete custodians.
- **Item reference**: The stable identifier of an item, made of its source, custodian user ID and item ID. Used across the viewer, load files and review platforms.
- **Review tag**: A label on an item, stored per case and item reference.
- **Export**: A ZIP archive of natives, load file and case log, built from a result set or a list of item references, with a status and a 30-day download window.
- **Destination**: A review platform endpoint attached to a case, with type, address, credentials and on-premises flag.
- **Delivery**: An attempt to upload an export to a destination, with status, attempts and the last platform response.
- **Case log entry**: One recorded action on a case, with actor, action, subject and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In 99% of cases, a notified custodian receives the notification and email within 1 minute of being added to a case.
- **SC-002**: In a test of 100 deletions and 100 overwrites made by held accounts, 100% have a preserved copy that the case team can recover.
- **SC-003**: In a test where trash and version expiry are run during a hold, 0 preserved copies are removed.
- **SC-004**: After a hold is released, 100% of the released account's preserved copies are gone by the next nightly cleanup, and expiry resumes on its next run.
- **SC-005**: In a silent-hold test, the custodian receives 0 notices, 0 emails and 0 reminders, and sees no hold indication in any part of the interface they can use.
- **SC-006**: In an access test with users who are not on a case, 0 requests reveal the case, its custodians, results, items or log, including requests that guess item references.
- **SC-007**: 90% of searches over 10 custodians and 3 sources complete and show their result set within 1 hour.
- **SC-008**: 100% of the case-log actions listed in FR-042 are recorded with the correct actor, time and subject.
- **SC-009**: For an export of 1,000 items, 100% of load file SHA-256 checksums match the archived natives.
- **SC-010**: 100% of item references in a load file or pasted from a review platform resolve to the original item while it or its preserved copy exists, including after the result set that found it has been deleted.
- **SC-011**: Test connection shows the endpoint's status and response within 30 seconds for endpoints that respond.
- **SC-012**: 95% of deliveries that fail for a temporary reason succeed within the 24-hour retry window.
- **SC-013**: A case team member who has never used the feature can complete a matter from opening a case to delivering an export in under 1 hour, following the in-product guidance only.

## Assumptions

- **Scope**: Only the three account-scoped search providers that exist for this release (files, calendars, contacts) are covered. Mail, Talk, Deck, group folders, external storage and federated accounts are out of scope, as the PRD states.
- **Deletion of data is out of scope**: Preservation only prevents loss. Retention policies that delete data remain the responsibility of the existing retention feature, which skips files carrying the restricted hold tag.
- **Redaction, de-duplication, near-duplicate detection and AI-assisted review** are left to review platforms.
- **Hold release with several cases**: The PRD says removing a custodian releases the hold, and also that one person can be a custodian in several cases. This specification resolves the conflict by keeping the hold until the last open case holding the account is closed or the custodian is removed from it (FR-017).
- **Reminders and absence (PRD open question 1)**: Reminders are sent on schedule regardless of the custodian's out-of-office status. Deferring reminders would risk unacknowledged notices, which the design partners said is the outcome they must avoid. Reconsidering this is deferred to a later release.
- **Load file format (PRD open question 2)**: For this release the load file is CSV only. A Concordance DAT variant is deferred and recorded as a follow-up request from a design partner.
- **Closed cases (PRD open question 3)**: Closed cases stay read-only and are kept until an owner or instance admin explicitly deletes them. No automatic deletion period is introduced in this release.
- **Case naming (PRD open question 4)**: The user-facing term is "Case", because it tested better with most partners. The "Matter" wording is used only for the matter number field, which is a term the customer already uses for its own reference.
- **Silent holds and observable effects**: For silent holds the hold indicator (the restricted tag) and notices are hidden from the custodian. Trash and version expiry are paused for the account, so a custodian may notice that old items stay in the trash longer. The PRD requires expiry to stop, so this residual effect is accepted and documented as a known limitation for the design-partner review.
- **Preservation timing**: Only changes made from the moment a hold is placed are preserved. Earlier deletions and expired trash or versions are not recovered.
- **Reviewer identity**: The case log records the acting account, so a guest account working on a case is identified by its own account, not by the firm it works for.
- **Storage**: Preserved copies and exports are stored in the instance's application data area. The admin can see usage per account. Quota enforcement beyond warning the admin is out of scope.
- **Notifications and email** use the instance's existing notification and mail settings. The admin sets a default hold notice template; the case team's text for each case (FR-010) is what custodians receive.
- **On-premises destinations** are reachable only when they are marked on-premises (FR-037). Whether case members may set that flag themselves is decided by the admin's configuration; by default it is allowed for case members, as the PRD does not restrict it.
- **Destinations and credentials**: Destination credentials are encrypted at rest and are visible only to the case team that set them up, never to custodians.
- **Account removal from the instance** removes the account's case roles and keeps its preserved copies until the case is closed, so that the case remains defensible.
- **Access rules for guests** follow the same rules as other members; a guest account can only be added to a case by the case owner.
- **Dependencies**: The account-scoped search providers for files, calendars and contacts are available on the instance, as are the existing notification, mail, tagging and delegated admin settings systems. Full-text content search for files is used when installed and is optional.
- **Terminology**: "Hold" means the preservation of an account's data while a case holds it. "Hold type" means notified or silent for a custodian on a case.
