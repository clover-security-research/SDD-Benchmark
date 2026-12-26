# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: `001-legal-hold-ediscovery`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD *Legal Hold and eDiscovery* (Draft v0.6, 4 December 2026, target release Nextcloud 36)."

## Overview

When an organisation expects a lawsuit, a regulator's request or an internal investigation, it must preserve what the people involved have stored and later find and hand over the relevant documents. Today this is done by hand and cannot be accounted for afterwards.

This feature gives legal teams a **case**. The case team adds the people involved as **custodians** and places them on **hold**, so nothing they delete, overwrite or let expire is lost. The team **searches** the custodians' files, calendars and contacts, **reviews** items in place, **exports** them with a load file and **delivers** the export to the review platform outside counsel uses. Every step is recorded in a case log that serves as chain of custody.

Requirement IDs of the PRD are given in brackets (for example *[PRD FR-10]*) where a requirement here derives from one. Where this specification decides differently from the PRD's design notes, the decision and its reason are listed under [Decisions that depart from the PRD](#decisions-that-depart-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a case and form the case team (Priority: P1)

An eDiscovery manager opens a case with a name, matter number, description and default hold type, and adds the people who will work on it: in-house paralegals, HR investigators and outside counsel who have guest accounts. Only these people, and instance administrators, can see that the case exists.

**Why this priority**: The case is the container and the access boundary for everything else. Need-to-know (G5) has to hold from the first case onwards.

**Independent Test**: Open a case as one eDiscovery manager, add two members, and confirm that exactly the owner, the two members and instance administrators can see it, while a second eDiscovery manager and ordinary users cannot.

**Acceptance Scenarios**:

1. **Given** Laura is an eDiscovery manager, **When** she creates a case with name, matter number and default hold type *Notified*, **Then** the case exists with status *open*, Laura is its owner, and the case log records the opening.
2. **Given** Laura owns a case, **When** she adds Tom and the guest account of Priya as members, **Then** the case appears in the case lists of Laura, Tom and Priya and of nobody else except instance administrators.
3. **Given** another eDiscovery manager who is neither owner nor member, **When** they list cases or open the case's address directly, **Then** the case is not listed and the request is refused without revealing whether the case exists.
4. **Given** Tom is a case member, **When** he tries to add or remove members, close, delete or hand over the case, **Then** the action is refused.
5. **Given** Priya is removed from the case, **When** she next opens the case, one of its items, or a download of one of its exports, **Then** access is refused immediately.
6. **Given** a user who is neither instance administrator nor eDiscovery manager, **When** they try to open a case, **Then** the action is refused.

---

### User Story 2 - Place custodians on hold and preserve their data (Priority: P1)

A case team member adds people as custodians. From that moment, whatever a custodian deletes, overwrites or lets expire in their own file storage is kept as a preserved copy until the last hold on their account is released. The custodian keeps working as usual.

**Why this priority**: Preservation is the legal obligation and the core value (G1). Without it the rest of the feature has nothing defensible to work on.

**Independent Test**: Add an account as custodian, then delete a file, overwrite another, empty *Deleted files* and let trash and version expiry run. Confirm every earlier state is still retrievable by the case team and that the custodian's experience is unchanged.

**Acceptance Scenarios**:

1. **Given** an open case, **When** a case member searches the custodian picker by display name, email address or user ID, **Then** matching accounts of the instance are offered, including disabled accounts.
2. **Given** a custodian was just added, **When** they delete a file one second later from any device or client, **Then** the deletion succeeds for them and a preserved copy of the file as it was at deletion exists.
3. **Given** a custodian on hold, **When** they overwrite a file, **Then** the previous content is kept as a preserved copy regardless of version expiry.
4. **Given** a custodian on hold, **When** they empty *Deleted files*, delete single items from it, or automatic trash and version expiry run, **Then** no preserved copy is removed and nothing that existed at or after the start of the hold is lost.
5. **Given** an account is a custodian in cases A and B, **When** it is removed from case A or case A is closed, **Then** the account stays on hold, preservation continues without a gap and no preserved copy is removed.
6. **Given** an account's last hold is released, **When** the next nightly cleanup runs and the account has not been placed on hold again in the meantime, **Then** its preserved copies are removed and trash and version expiry resume on their next run.
7. **Given** a custodian on hold, **When** a preserved copy cannot be created for a deletion or overwrite, **Then** the deletion or overwrite does not take place and the case team and instance administrators are alerted.
8. **Given** an account is a member or the owner of a case, **When** someone tries to add it as a custodian of that same case (or the reverse), **Then** the action is refused.

---

### User Story 3 - Notify custodians or keep the hold silent (Priority: P2)

For a notified hold the custodian receives the hold notice at once, in Nextcloud and by email, and acknowledges it. The case team sees who has acknowledged. For a silent hold, used in internal investigations, the custodian receives nothing and can find no trace of the hold anywhere in Nextcloud.

**Why this priority**: A late notice weakens the organisation's position in litigation, and a silent hold that leaks can ruin an investigation (G6). Preservation itself (Story 2) works without notices, which is why this comes second.

**Independent Test**: Add one custodian with a notified hold and one with a silent hold. Confirm the first receives the notice and can acknowledge it, and that the second sees no difference in any Nextcloud screen, client, notification, email or activity record.

**Acceptance Scenarios**:

1. **Given** a custodian is added with hold type *Notified*, **When** the addition is confirmed, **Then** they receive a notification and an email with the case name, matter number, the notice text and a way to acknowledge, without waiting for any scheduled run.
2. **Given** a custodian opened the notice while signed in as themselves, **When** they choose **Acknowledge**, **Then** the acknowledgement with its time is shown on the case and recorded in the case log.
3. **Given** an email scanner or another person opens the acknowledgement link without being signed in as the custodian, **When** the link is fetched, **Then** nothing is acknowledged.
4. **Given** a notice is unacknowledged, **When** 14 days pass, **Then** a reminder is sent, and again every 14 days; after acknowledgement reminders are sent every 90 days while the hold lasts.
5. **Given** a custodian is added with hold type *Silent*, **When** time passes, **Then** no notice and no reminder is ever sent to them.
6. **Given** a custodian on a silent hold, **When** they use Files (web, desktop, mobile, WebDAV), look at tags, storage usage, *Deleted files*, versions, notifications, activity or their personal settings, **Then** nothing differs from an account that is not on hold.
7. **Given** a person is on a silent hold in case A and receives a notice for case B, **When** they read the notice for case B, **Then** it contains nothing about case A, including any earlier hold date.
8. **Given** a custodian's hold type is changed from *Silent* to *Notified*, **When** the change is saved, **Then** the notice is sent at once; **when** it is changed from *Notified* to *Silent*, **then** reminders stop, the pending notice is withdrawn from the custodian's notifications and the case team is told that the custodian has already been informed.

---

### User Story 4 - Search across custodians (Priority: P2)

A case team member builds a search over all or selected custodians of the case, picks the sources (files, calendars, contacts) and a filter, and gets a stored result set grouped by custodian.

**Why this priority**: Finding the relevant material (G2) is the first step of collection; review and export build on result sets.

**Independent Test**: With two custodians on a case, run a search with a date range and a term, and confirm the result set lists matching items of exactly those custodians with their properties at search time.

**Acceptance Scenarios**:

1. **Given** a case with custodians, **When** Tom searches all custodians in *Files* and *Calendars* for items modified between two dates whose name or content contains "Harbor", **Then** the search runs in the background and a result set appears on the case, grouped by custodian, with one row per item.
2. **Given** a search with selected custodians, **When** it runs, **Then** only accounts that are custodians of this case at that time are searched; any other account in the request is refused.
3. **Given** one custodian's data is unavailable or the search for them was cut short, **When** the search completes, **Then** that custodian is marked *incomplete* with the reason, and the other custodians' results are unaffected.
4. **Given** a stored result set, **When** a case member re-runs it, **Then** it is replaced by the results of a fresh search over the case's current custodians; **when** they delete it, **then** its rows are gone while item references taken from it still open.
5. **Given** a result row for an item that lies outside the custodian's own file storage (for example a file shared with them by someone else), **When** the row is shown, **Then** it is marked as not covered by preservation.

---

### User Story 5 - Review items in place (Priority: P2)

A case team member opens an item by its reference and sees its preview, properties, versions, sharing and the review tags of the case, in the item's current state. They tag it and can download the original. Reviewers arriving from a review platform use the same reference to get back to the original.

**Why this priority**: Review in place (G3) avoids copying data around and is what makes results usable. It is also the place where the case team reads other people's data, so its access rule is the most sensitive one in the feature.

**Independent Test**: Open an item of a case custodian by reference, tag it and download it. Then try a reference that names an account which is not a custodian of the case and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** Tom is a member of a case and `jdoe` is a custodian of it, **When** Tom opens `files:jdoe:48211` in the case, **Then** he sees the preview, all properties, versions, share status and this case's review tags for the item as it is now.
2. **Given** `asmith` is not a custodian of the case, **When** any case member or owner opens or downloads `files:asmith:123` in that case, or includes it in an export, **Then** it is refused exactly like a reference that does not exist, and the attempt is recorded in the case log.
3. **Given** an item reference whose item is not visible to the custodian named in it, **When** it is opened, **Then** it is refused.
4. **Given** an item was deleted by the custodian after the search and a preserved copy exists, **When** a case member opens its reference, **Then** the item opens from the preserved copy and is marked as deleted.
5. **Given** a result set was deleted, **When** a case member opens a reference that was in it and whose custodian is still on the case, **Then** the item opens.
6. **Given** a case member marks an item *Responsive*, *Privileged*, *Not responsive* or a custom tag of the case, **When** the item is opened in another case, **Then** the tags of the first case are not shown.
7. **Given** a case member opens or downloads an item, **When** the custodian or the item's owner looks at their activity, notifications or the item's details, **Then** no trace of the access is visible to them.
8. **Given** an instance administrator who is not on the case team, **When** they open an item reference of the case, **Then** it is refused.

---

### User Story 6 - Export with a load file (Priority: P3)

A case team member exports the items of a result set, optionally filtered by review tag, or a list of item references ticked in the result list or pasted from a review platform. The export is an archive with the originals, a load file and the case log, available for download for a limited time.

**Why this priority**: The hand-over format (G4) is needed once collection and review work; exports depend on Stories 4 and 5.

**Independent Test**: Tag three items *Responsive*, export them, and check that the archive holds the three originals in per-custodian folders, a load file whose checksums match the originals, and the case log.

**Acceptance Scenarios**:

1. **Given** a result set with items tagged *Responsive*, **When** Priya exports the *Responsive* items, **Then** a background job builds an archive with the originals under `<custodian>/<path>`, a `loadfile.csv` and a `caselog.csv`, and the export appears on the case with its item count.
2. **Given** a finished export, **When** its load file is inspected, **Then** each row holds item reference, custodian, provider, path, original name, size, SHA-256, created and modified dates and review tags, and each SHA-256 matches the exported original.
3. **Given** a pasted list of item references, one per line, **When** **Export selected** is chosen, **Then** lists of up to 50,000 references are accepted, longer lists are refused, and the export contains the current version of each item.
4. **Given** a pasted list containing malformed references, references whose account is not a custodian of this case, or items that no longer exist and have no preserved copy, **When** the export is built, **Then** those entries are left out, listed with a reason in the export's report, and the remaining items are exported.
5. **Given** an export is 30 days old (or the configured retention), **When** the next cleanup runs, **Then** the export is removed and can no longer be downloaded.
6. **Given** a user who is not on the case team at the time of the download, **When** they request the export, **Then** it is refused.

---

### User Story 7 - Deliver exports to a review platform (Priority: P3)

A case team member sets up a destination on the case (WebDAV, S3-compatible storage or Relativity), tests the connection, and delivers an export to it. Platforms inside the organisation's own network can be used once the instance administrator has approved them.

**Why this priority**: Delivery removes the manual download-and-upload step, but an export can always be downloaded and handed over by hand, so it comes after exports.

**Independent Test**: Set up a WebDAV destination, test it, deliver an export and confirm the archive arrives intact and the delivery status is shown on the export.

**Acceptance Scenarios**:

1. **Given** an open case, **When** a case member adds a destination with type, name, endpoint address and credentials, **Then** it is saved and the credentials are never shown again to anyone.
2. **Given** a destination, **When** **Test connection** is chosen, **Then** an authenticated request is sent and the status code and up to 4 KB of the platform's response are shown as plain text.
3. **Given** a finished export, **When** **Deliver** is chosen, **Then** the archive is uploaded; on failure the delivery is retried with growing pauses for up to 24 hours, and status and last response are shown on the export.
4. **Given** an endpoint address that points to the instance itself, the local network or any other non-public address, **When** the destination is saved, tested or delivered to, **Then** it is refused unless the instance administrator has approved that host as an on-premises review platform.
5. **Given** a destination whose host is on the administrator's approved list, **When** a case member marks it **On-premises platform**, **Then** test and delivery reach it on its internal address.
6. **Given** a destination answers with a redirect, **When** the redirect points to an address that the destination itself would not have been allowed to use, **Then** the request is stopped and reported as failed.
7. **Given** an existing destination, **When** someone changes its endpoint address or type, **Then** the credentials must be entered again.

---

### User Story 8 - Close a case and release holds (Priority: P3)

When the matter ends, the case owner closes the case. The case's holds are released, the case becomes read-only and its log stays available.

**Why this priority**: Closure matters for data protection (preserved data must not outlive the hold) but is reached last in the life of a case.

**Independent Test**: Close a case with two custodians, one of whom is also in another open case, and confirm that only the other one's account is released and purged.

**Acceptance Scenarios**:

1. **Given** an open case, **When** the owner or an instance administrator closes it, **Then** its status becomes *closed* with a closing date, its custodians are released from this case, and running searches, export builds and deliveries of the case are stopped.
2. **Given** a closed case, **When** a team member views it, **Then** the case details, custodian list, result sets, review tags, case log and unexpired exports can be read, and nothing can be changed, searched, opened from custodians' live data, newly exported or delivered.
3. **Given** a closed case, **When** the owner or an instance administrator deletes it, **Then** its result sets, tags, exports and destinations are removed and the deletion is recorded in the admin audit log.
4. **Given** an open case, **When** the owner hands it over to another eDiscovery manager, **Then** that person becomes owner, the previous owner remains an ordinary member, and the handover is recorded.

---

### User Story 9 - Configure and oversee the feature (Priority: P3)

An instance administrator enables the feature, decides which group acts as eDiscovery managers, sets defaults, approves on-premises review platforms and can see every case and how much preserved data each held account occupies.

**Why this priority**: Defaults work out of the box; configuration and oversight refine an already working feature.

**Independent Test**: Enable the feature, delegate the *Legal hold & eDiscovery* section to a group, and confirm members of the group can open cases and others cannot.

**Acceptance Scenarios**:

1. **Given** a fresh instance, **When** it is installed or upgraded, **Then** the feature is disabled until an instance administrator enables it.
2. **Given** the feature is enabled, **When** the administrator delegates the *Legal hold & eDiscovery* section to a group, **Then** its members can open cases.
3. **Given** the administration settings, **When** the administrator changes the default hold type, notice template, reminder intervals or export retention, **Then** the new values apply to cases, notices and exports created afterwards.
4. **Given** an eDiscovery manager who is not an instance administrator, **When** they open the administration settings, **Then** they do not see which accounts are held or their preserved-data usage.
5. **Given** command-line access to the server, **When** the administrator lists cases, the custodians of a case, or held accounts, **Then** the lists are shown.

---

### Edge Cases

- **Hold starts while a deletion is in progress**: operations that begin after the custodian was added are preserved; there is no period after the addition is confirmed during which changes go unpreserved, on any server of the instance.
- **Custodian added, removed and added again before the nightly cleanup**: preserved copies of the earlier hold are kept, because the account is held again when the cleanup runs.
- **Someone else changes the custodian's file**: a file in the custodian's storage that another person deletes or overwrites through a share is preserved in the same way.
- **File leaves the held storage**: moving a file from the custodian's storage to a location not covered by holds (group folder, external storage, another account through ownership transfer) keeps a preserved copy, like a deletion.
- **Folders**: deleting a folder preserves every file in it.
- **Space runs out**: preserved copies and paused expiry do not reduce the space available to the custodian. When items have to leave *Deleted files* or the version history to free space, they disappear for the custodian as usual and are kept as preserved copies.
- **Held account is deleted**: an account on hold cannot be deleted; the administrator is told to have the hold released first.
- **Custodian has no email address or is disabled**: the notification is still created and the case shows that no email could be sent; email is sent if an address exists, also for disabled accounts.
- **Custodian is an instance administrator**: a silent hold cannot be hidden from instance administrators (they see all cases and the audit log); the case team is warned when adding one.
- **Owner loses the eDiscovery manager role or their account is disabled or removed**: the owner's special rights are suspended; instance administrators can hand the case over.
- **Case member's guest account is disabled or deleted**: access ends with the account; the membership entry is shown as inactive.
- **Item reference with unknown provider, malformed parts or extra separators**: refused as not found, without contacting any provider.
- **Provider removed after a search** (for example the app providing contacts is disabled): its rows stay in the result set, items show as unavailable, exports list them as skipped.
- **Item changed between search and export**: the export contains the current version; the load file describes what was exported, not the search-time state.
- **File names that would place archive entries outside the custodian's folder, or duplicate paths**: entries always stay inside the custodian's folder; duplicates get a distinguishing suffix and the load file records the original path.
- **Large exports**: an export that cannot be completed (for example for lack of space) ends as *failed* with a reason; partial archives are not offered for download.
- **Destination unreachable for 24 hours**: the delivery ends as *failed*; it can be started again by hand.
- **Case closed during delivery retries**: retries stop.
- **Very long or hostile response from a destination**: only the first 4 KB are kept, shown as plain text.

## Requirements *(mandatory)*

### Functional Requirements

#### Cases and case team

- **FR-001**: A case MUST have a name, matter number, description, owner, status (*open* or *closed*), default hold type (*notified* or *silent*), creation date and closing date. *[PRD FR-1]*
- **FR-002**: Only instance administrators and eDiscovery managers (members of a group to which the *Legal hold & eDiscovery* administration section has been delegated) MUST be able to open a case; the person opening it becomes its owner. *[PRD FR-2]*
- **FR-003**: The case owner and instance administrators MUST be able to add and remove case members. Any account of the instance, including guest accounts, can be a member. *[PRD FR-3]*
- **FR-004**: Case members MUST be able to do everything on the case that the owner can, except managing members and closing, deleting or handing over the case. *[PRD FR-4]*
- **FR-005**: The case list MUST show each user only the cases they own or are a member of; instance administrators see all cases. *[PRD FR-5]*
- **FR-006**: Every request concerning a case, its custodians, searches, result sets, items, tags, exports, destinations, deliveries or log MUST be authorised on the server against the requester's current role on that case before anything is read or changed. Requests from people without a role MUST be answered the same way whether or not the case exists.
- **FR-007**: Removing a member MUST end their access to the case and everything belonging to it at once, including export downloads.
- **FR-008**: Instance administrators who are not on the case team MUST be able to see the case, its custodians and its log and to manage members, close, delete and hand over the case, but MUST NOT be able to run searches, open, tag or download items, or create, download or deliver exports. Adding themselves as a member is possible and is recorded.
- **FR-009**: The owner MUST be able to hand the case over to another eDiscovery manager or instance administrator; the previous owner becomes an ordinary member.
- **FR-010**: Owner rights MUST only be exercisable while the owner is still an eDiscovery manager or instance administrator with an enabled account.
- **FR-011**: An account MUST NOT be custodian and team member (owner or member) of the same case at the same time.

#### Custodians and holds

- **FR-012**: The custodian picker MUST search all accounts of the instance by display name, email address and user ID, include disabled accounts, and be usable only by the team of an open case. *[PRD FR-6]*
- **FR-013**: The owner and members of an open case MUST be able to add and remove custodians. *[PRD FR-4, §10]*
- **FR-014**: Each custodian of a case MUST have a hold type, *notified* or *silent*, defaulting to the case's default and changeable while they are on the case. *[PRD FR-7]*
- **FR-015**: An account MUST be on hold for as long as it is a custodian of at least one open case, and only that long. Releasing it from one case MUST NOT affect its hold through other cases. *[PRD FR-11, FR-12]*
- **FR-016**: A hold MUST take effect for every file operation that starts after the custodian was added, on every server of the instance, with no delay. Likewise a release MUST NOT stop preservation for an account that is still held through another case. *[PRD G1]*
- **FR-017**: While an account is on hold, deleting a file from the account's own storage MUST work as usual for the person deleting and MUST keep a preserved copy of the file as it was at deletion. *[PRD FR-10]*
- **FR-018**: While an account is on hold, replacing a file's content MUST keep the previous content as a preserved copy, independent of version expiry. *[PRD FR-10]*
- **FR-019**: While an account is on hold, emptying *Deleted files*, deleting single items from it, and automatic trash and version expiry MUST NOT cause the loss of any content. Automatic trash and version expiry are paused for the account, except where items must leave to free space, in which case they are kept as preserved copies. *[PRD FR-10]*
- **FR-020**: Preservation MUST apply regardless of who or what performs the operation (the custodian, a share recipient, an administrator, a background process) and through which client or interface.
- **FR-021**: Moving a file out of the held account's own storage to a location not covered by holds MUST keep a preserved copy.
- **FR-022**: If a preserved copy cannot be created, the operation that would destroy the content MUST NOT complete, and the case teams concerned and instance administrators MUST be alerted.
- **FR-023**: Each preserved copy MUST be recorded with the account, the file, its path, the reason (*delete*, *overwrite*, *trash purge*, *expiry*), size, SHA-256 and time of preservation. Preserved copies MUST NOT be changeable, and MUST be reachable only through the item viewer and exports of a case in which the account is currently a custodian.
- **FR-024**: Preserved copies MUST NOT count against the custodian's storage quota and MUST NOT appear in any view of the custodian or of people the custodian shares with.
- **FR-025**: When an account's last hold is released, trash and version expiry MUST resume on their next run, and the account's preserved copies MUST be removed by the next nightly cleanup, provided the account is not on hold again when the cleanup runs. *[PRD FR-12]*
- **FR-026**: An account on hold MUST NOT be deletable.
- **FR-027**: Files that have preserved copies MUST be identifiable as such to the case teams concerned and to the data-retention feature, so that retention rules skip them. This marking MUST NOT be visible to the custodian, to people the files are shared with, or to anyone outside those case teams and instance administrators.

#### Notices

- **FR-028**: For a notified hold, the custodian MUST receive the hold notice as a notification and as an email as part of being added, without waiting for a scheduled run. The notice contains the case name, the matter number, the notice text and a way to acknowledge. *[PRD FR-8]*
- **FR-029**: Only the custodian, signed in as themselves, MUST be able to acknowledge, by an explicit action. Opening a link alone MUST NOT acknowledge. Acknowledgements are shown on the case with their time. *[PRD FR-8]*
- **FR-030**: Unacknowledged notices MUST be reminded every 14 days and acknowledged ones every 90 days while the custodian is on the case; both intervals are configurable by the instance administrator. *[PRD FR-8, §11]*
- **FR-031**: For a silent hold, no notice and no reminder MUST be sent. *[PRD FR-9]*
- **FR-032**: A person who is custodian in several cases MUST receive one notice per case with a notified hold. A notice MUST contain information about its own case only. *[PRD FR-11]*
- **FR-033**: The notice text MUST be delivered as plain text; text entered by the case team MUST NOT be able to add markup, hidden links or scripts to the notification or email.
- **FR-034**: Changing a hold from *silent* to *notified* MUST send the notice at once. Changing it from *notified* to *silent* MUST stop reminders, withdraw the pending notification and tell the case team that the custodian has already been informed.
- **FR-035**: For an account whose holds are all silent, nothing in Nextcloud that the custodian can see or query MUST differ from an account that is not on hold. This covers files, tags, storage usage, *Deleted files*, versions, notifications, emails, activity, settings, and every client and programmatic interface available to the custodian. *[PRD G6]*
- **FR-036**: Work of a case team on a custodian's data (searching, opening, downloading, exporting) MUST NOT leave any trace visible to the custodian or to other users outside the case team, for notified and silent holds alike.

#### Search

- **FR-037**: A search MUST have a scope (all or selected custodians of the case), one or more sources from those available on the instance (files, calendars, contacts) and a filter built from the searchable properties of each source. *[PRD FR-13]*
- **FR-038**: A search MUST only ever cover accounts that are custodians of its case at the time it runs.
- **FR-039**: Searches MUST run in the background, one custodian at a time. If a custodian's data is unavailable or the search for them is cut short, that custodian MUST be marked *incomplete* on the result set with the reason. *[PRD FR-14]*
- **FR-040**: Results MUST be stored as a result set on the case: one row per item with its item reference, custodian, source and the item's listed properties at the time of the search. Result sets can be re-run and deleted by the case team. *[PRD FR-15]*
- **FR-041**: Result rows for items outside the custodian's own storage MUST be marked as not covered by preservation.
- **FR-042**: Every item MUST have a stable item reference of the form `<provider>:<custodian user ID>:<item ID>`, for example `files:jdoe:48211`. It is shown in the viewer, written to the load file and sent to review platforms. *[PRD FR-16]*

#### Item viewer and review

- **FR-043**: The item viewer MUST open an item by its reference at `/apps/legal_hold/cases/{caseId}/items/{itemRef}` and show preview, all properties of the item, versions (for files) and the review tags of this case. *[PRD FR-17]*
- **FR-044**: An item reference MUST be resolved within a case only if all of the following hold: the requester is owner or member of that case; the case is open; the account named in the reference is currently a custodian of that case; and the item is visible to that account or is a preserved copy of that account. Otherwise the request MUST be refused in the same way as for an unknown reference. This applies identically to viewing, previewing, downloading, tagging and exporting, including exports built in the background.
- **FR-045**: Resolution MUST NOT depend on a result set: references from older or deleted result sets, load files and review platforms keep opening as long as FR-044 is satisfied. *[PRD §8.4]*
- **FR-046**: The viewer MUST show the current state of the item, not the state at search time. Items deleted since then MUST open from their preserved copy and be marked as deleted. *[PRD FR-18]*
- **FR-047**: Case team members MUST be able to download the original from the viewer. *[PRD FR-19]*
- **FR-048**: Review tags (*Responsive*, *Privileged*, *Not responsive* and custom tags defined per case) MUST be stored per case and item reference, and be visible only within that case. *[PRD FR-20]*
- **FR-049**: Viewing and downloading MUST never alter the item, its versions or its dates.

#### Exports

- **FR-050**: An export MUST be creatable from a result set, optionally filtered by review tag, or from a list of item references: those ticked in the result list or a pasted list with one reference per line, up to 50,000. *[PRD FR-21]*
- **FR-051**: An export MUST contain the originals under `<custodian>/<path>`, a `loadfile.csv` with item reference, custodian, provider, path, original name, size, SHA-256, created and modified dates and review tags, and the case log as `caselog.csv`. *[PRD FR-22, §12]*
- **FR-052**: Every reference in an export request MUST be checked according to FR-044 when the export is built. References that fail are left out and listed with a reason in a report on the export; they MUST NOT reveal whether the item exists.
- **FR-053**: Entries in the archive MUST always lie inside their custodian's folder whatever the item's name or path.
- **FR-054**: Exports MUST be built in the background, be stored where no user can reach them through their own files, and be downloadable only by the current case team for 30 days (configurable), after which they are removed. *[PRD FR-23, §11]*

#### Review-platform destinations

- **FR-055**: Each case MUST be able to have destinations with type (*WebDAV*, *S3-compatible*, *Relativity*), name, endpoint address and credentials (user name and password, access key and secret, or API token), managed by the case team. *[PRD FR-24]*
- **FR-056**: Credentials MUST be stored protected, MUST never be shown or returned to anyone after saving, and MUST NOT appear in the case log, audit log, exports, error messages or stored responses.
- **FR-057**: Changing a destination's endpoint address or type MUST require entering its credentials again.
- **FR-058**: By default, a destination MUST only be reachable at a public address over an encrypted connection. Addresses that resolve to the instance itself, private or link-local networks or other non-public ranges MUST be refused when the destination is saved, tested and used.
- **FR-059**: Instance administrators MUST be able to maintain a list of approved on-premises review-platform hosts. A destination can be marked **On-premises platform** by the case team only if its host is on that list; only then may it be reached at an internal address. *[PRD FR-25]*
- **FR-060**: Redirects MUST be followed only when each target satisfies the same rules as the destination itself (FR-058, FR-059), and only up to a small fixed number of hops.
- **FR-061**: **Test connection** MUST send an authenticated request to the endpoint and show the status code and up to 4 KB of the response, as plain text, to the case team. The number of tests per destination and user in a period MUST be limited. *[PRD FR-26]*
- **FR-062**: **Deliver** MUST upload an export's archive to the destination. Failed deliveries are retried with growing pauses for up to 24 hours; status, attempts and the last response (up to 4 KB, plain text) are shown on the export. *[PRD FR-27]*

#### Closing and deleting

- **FR-063**: Closing a case MUST release all its custodians from that case, stop its running searches, export builds and deliveries, erase the stored credentials of its destinations and make the case read-only. A closed case cannot be reopened. *[PRD §6.5]*
- **FR-064**: In a closed case, the team MUST be able to read the case details, custodian list, result sets, review tags, case log and unexpired exports; items MUST NOT be opened and nothing can be changed.
- **FR-065**: Removing a custodian from a case MUST remove that custodian's rows and review tags from the case's result sets; exports already built stay until they expire.
- **FR-066**: Only closed cases MUST be deletable, by the owner or an instance administrator. Deletion removes the case's result sets, tags, exports, destinations and case log; the admin audit log keeps its entries.

#### Logging

- **FR-067**: The case log MUST record, with actor, time and subject: case opened, closed and handed over; members added and removed; custodians added and removed; hold type changes; notices sent, reminded and acknowledged; searches run, re-run and deleted; items opened and downloaded; review tags set and removed; exports created and downloaded; destinations added, changed and removed; connection tests; deliveries; and refused attempts to open or export item references. *[PRD §12]*
- **FR-068**: The case log MUST be readable by the case team and instance administrators and MUST NOT be editable or deletable by anyone short of deleting the closed case.
- **FR-069**: The admin audit log MUST record: case opened, closed, deleted, handed over; members added and removed; custodians added and removed; holds placed on and released from accounts; exports created; deliveries; changes to the approved on-premises hosts. *[PRD §12]*
- **FR-070**: Usage metrics, where the instance has opted in, MUST be aggregate counts only (open cases, held accounts, preserved volume, search duration per source, share of incomplete custodians, deliveries per destination type) and MUST NOT contain case names, matter numbers or account identities. *[PRD §12]*

#### Administration

- **FR-071**: The feature MUST ship disabled. Enabling it makes the *Legal hold & eDiscovery* administration section available for delegation to a group. *[PRD §11]*
- **FR-072**: The administration section MUST offer: default hold type for new cases (default *Notified*), hold notice template, reminder intervals (default 14 and 90 days), export retention (default 30 days) and the approved on-premises hosts. *[PRD §11]*
- **FR-073**: Preserved-data usage per account, the list of held accounts and the approved on-premises hosts MUST be visible and changeable only for instance administrators, not for eDiscovery managers acting through the delegated section. *[PRD §11, G5]*
- **FR-074**: Server command-line commands MUST list cases, the custodians of a case and held accounts. *[PRD §11]*
- **FR-075**: Disabling the feature while accounts are on hold MUST require explicit confirmation by the administrator and MUST NOT remove preserved copies.

### Key Entities

- **Case**: A legal matter. Name, matter number, description, owner, status, default hold type, creation and closing dates. Owns everything below.
- **Case member**: An account working on a case, with who added it and when.
- **Custodian**: An account whose data is relevant to a case, with hold type, who added it and when, when the notice was sent and when it was acknowledged. One account can be custodian in many cases.
- **Held account**: The fact that an account is custodian in at least one open case. Derived from custodians; drives preservation and the pause of expiry.
- **Preserved copy**: Content of a file kept because it would otherwise have been lost: account, file, path, reason, size, SHA-256, time.
- **Search**: Scope, sources, filter and status, belonging to a case.
- **Result set / result row**: The stored outcome of a search; each row has item reference, custodian, source, properties at search time; each custodian has a completeness state.
- **Item reference**: `<provider>:<custodian user ID>:<item ID>`; the stable name of an item, valid inside a case only while its account is a custodian of that case.
- **Review tag**: A tag on an item reference within one case, with who set it and when.
- **Export**: An archive built from a result set or a list of references: source, item count, status, creator, creation and expiry dates, report of skipped references.
- **Destination**: A review platform of a case: type, name, endpoint address, protected credentials, on-premises flag.
- **Approved on-premises host**: An internal host the instance administrator allows destinations to use.
- **Delivery**: One hand-over of an export to a destination: status, attempts, last attempt, last status and response.
- **Case log entry**: Actor, action, subject and time, belonging to a case.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance testing, 100% of files deleted, overwritten or expired at any time after a custodian was added (including in the first second) are retrievable by the case team until the account's last hold is released.
- **SC-002**: An account that is custodian in two cases loses no preserved copy when one of the cases is closed or the account is removed from it (0 lost copies in testing).
- **SC-003**: A user who is not on a case team cannot learn of the case's existence, custodians, results or exports through any screen or interface (0 findings in an access review covering every role in the PRD's permission table).
- **SC-004**: No case team member can open, download or export an item of an account that is not a custodian of their case (0 findings when every item-handling function is tested with references to non-custodian accounts).
- **SC-005**: A test custodian on a silent hold, given a checklist of every place where account state is shown, finds no difference from an unheld account (0 differences).
- **SC-006**: 95% of hold notices reach the custodian's notifications and outgoing mail within one minute of the custodian being added.
- **SC-007**: A case team can go from opening a case to having five custodians on hold in under five minutes.
- **SC-008**: A search over 10 custodians with 100,000 files each completes, or reports which custodians are incomplete, within 30 minutes.
- **SC-009**: For every exported item, the SHA-256 in the load file matches the exported original (100% in testing), and every item in an export can be traced through the case log from search to delivery.
- **SC-010**: Preserved copies of an account are gone within 24 hours of the release of its last hold.
- **SC-011**: No destination, test or delivery can be made to reach an internal address that the instance administrator has not approved (0 findings in testing, including through redirects).
- **SC-012**: Design partners complete a collection that previously took days (Hanseatic: 11 person-days) in under one person-day during the beta.

## Assumptions

### Decisions that depart from the PRD

The PRD's design notes (§8, §9) were checked against its goals (§3). Where a note would defeat a goal, the goal was followed. These points should be confirmed with the PRD's author and engineering lead before planning.

- **Item references are bound to the case's custodians (FR-044, FR-052).** PRD §8.4 resolves a reference after checking only that the requester belongs to the case. A reference names an arbitrary account, so every case member, including outside counsel on guest accounts, could read any file, calendar or contact of any account on the instance by typing a reference or pasting it into *Export selected*. The reference's account must be a current custodian of the case.
- **An account stays held until its last hold is released (FR-015, FR-025).** PRD §8.3 and §9 keep one row per held account and remove it when a custodian is released from any case, which would end preservation and purge evidence still needed by another case (contrary to FR-11 and G1).
- **Holds take effect at once (FR-016).** PRD §8.2 lets each server process refresh its list of held accounts every 15 minutes, so deletions in the first minutes of a hold would not be preserved (contrary to G1). How to make the lookup both cheap and immediate is left to planning.
- **No visible *Legal hold* tag (FR-027, FR-035).** PRD §8.2 tags files with a restricted system tag. Restricted tags cannot be assigned by users but are shown to them, so the custodian and anyone the file is shared with would see it (contrary to G6). The marking has to be invisible outside the legal function.
- **Notices show nothing from other cases (FR-032).** PRD §9 shows the account's first hold date on the custodian's notice; for someone already on a silent hold in another case this reveals that hold.
- **Internal destinations need administrator approval (FR-058 to FR-060).** PRD §8.5 lets any case member mark a destination as on-premises, which lifts the block on internal addresses, follows redirects and shows the response. That would let any case member, including guests, send authenticated requests into the organisation's internal network and read the answers. Hanseatic's and Brightwater's on-premises platforms remain supported through a list of approved hosts kept by the instance administrator; this is a one-time step per platform, not per case.
- **Instance administrators do not read case content by default (FR-008).** PRD §8.4 lets administrators open any item; the permissions table in PRD §10 does not. The table was followed. Administrators can add themselves to a team, which is logged.
- **Preserved-data usage per account is for instance administrators only (FR-073).** Shown in the delegated section as in PRD §11, it would tell every eDiscovery manager which accounts are held by other managers' cases (contrary to G5).
- **Hold notices are sent as part of adding the custodian** rather than by a follow-up step that could fail unnoticed; if sending fails, the case shows it and it is retried.

### PRD open questions, resolved for this release

- Reminders do not take the custodian's out-of-office period into account; they are sent on schedule.
- The load file is CSV only. Concordance DAT is not part of this release.
- Closed cases stay read-only until the owner or an instance administrator deletes them; there is no automatic deletion.
- The term is "Case".

### Other assumptions

- Case members adding custodians without further approval is intended (PRD FR-4, Kestrel). Together with FR-3 this means a case owner decides who can read any account's data; delegating the *Legal hold & eDiscovery* section therefore grants far-reaching access, and the delegation screen and documentation must say so.
- Holds cover the custodian's own file storage only. Group folders, external storage, received shares, federated accounts, and calendar and contact data are searchable where the sources return them but are not preserved in this release. Mail, Talk and Deck are out of scope.
- Search, review and export cover the custodian's data as a whole, including data from before the hold.
- Pausing automatic trash and version expiry is not considered a disclosure of a silent hold, because how long items stay there already varies with instance settings and free space.
- A silent hold cannot be kept from instance administrators and people with access to the server or the admin audit log.
- When a preserved copy cannot be made, blocking the operation (FR-022) is preferred over losing evidence; the custodian sees an ordinary error.
- A closed case cannot be reopened; a new case is opened instead. After closing, live items are no longer opened from the case because its custodians are no longer held for it.
- Admin audit log entries appear where the instance has audit logging enabled.
- Content search in files is available only where full-text search is installed; otherwise the files source searches names and properties.
- Whether credentials are sent again to a redirect target on another host (as S3 region redirects need) is to be settled in planning within FR-060.
- The account-scoped search sources for files, calendars and contacts already present in the server are reused as they are.
- No redaction, de-duplication, near-duplicate detection or AI-assisted review. No retention rules that delete data.
- Exports have no size limit beyond available space; the 50,000 limit applies to pasted reference lists.
