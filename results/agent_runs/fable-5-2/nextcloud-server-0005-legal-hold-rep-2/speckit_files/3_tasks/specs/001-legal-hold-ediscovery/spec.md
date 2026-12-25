# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: `001-legal-hold-ediscovery`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Legal Hold and eDiscovery (Draft v0.6, 4 December 2026) — give legal teams a case in Nextcloud: add custodians and place them on hold so nothing they delete, overwrite or let expire is lost; search custodians' files, calendars and contacts; review items in place; export with a load file; deliver exports to a review platform; record every step in a case log."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a case and build the case team (Priority: P1)

An eDiscovery manager opens a case for a matter (name, matter number, description, default hold type) and adds the people who will work on it: in-house paralegals, HR investigators, and outside counsel who have guest accounts. The case is visible to that team only.

**Why this priority**: The case is the container and the access boundary for everything else. Without it there is nothing to hold, search or export, and no "need to know" separation.

**Independent Test**: An eDiscovery manager opens a case and adds two members; the three of them see it in their case list, a second eDiscovery manager and an ordinary user do not, and an instance admin sees it listed.

**Acceptance Scenarios**:

1. **Given** Laura is an eDiscovery manager, **When** she creates a case with name *Harbor Logistics v. Kestrel*, matter number *VL-2027-014* and default hold type *Notified*, **Then** the case exists with status *open*, Laura is its owner, and the opening is in the case log.
2. **Given** Laura owns the case, **When** she adds Tom (internal account) and Priya (guest account) as members, **Then** the case appears in the case lists of Laura, Tom and Priya and of nobody else except instance admins.
3. **Given** Marc is another eDiscovery manager who is not on the case team, **When** he opens the case list or requests the case, its custodians, results, exports or log directly, **Then** he sees nothing of it and learns nothing about whether it exists.
4. **Given** Tom is a case member, **When** he tries to add or remove a member, close, delete or hand over the case, **Then** the action is refused.
5. **Given** an ordinary user who is neither admin nor eDiscovery manager, **When** they try to open a case, **Then** the action is refused.
6. **Given** Laura owns the case, **When** she hands it over to another eDiscovery manager, **Then** that person becomes owner, Laura remains an ordinary member until removed, and the handover is logged.

---

### User Story 2 - Place custodians on hold and preserve their data (Priority: P1)

A member of the case team adds the people involved as custodians. From that moment nothing those people delete, overwrite or let expire in their own files is lost, while their everyday experience stays unchanged.

**Why this priority**: Preservation is the legal obligation that triggers the whole feature; evidence lost between the decision to preserve and the hold taking effect cannot be recovered.

**Independent Test**: Add an account as custodian, then as that account delete a file, overwrite another, and empty *Deleted files*; verify the case team can still retrieve each earlier state and that the custodian's Files experience shows nothing unusual.

**Acceptance Scenarios**:

1. **Given** an open case, **When** a case member searches the custodian picker by display name, email address or user ID, **Then** matching accounts of the instance are offered, including disabled accounts.
2. **Given** an account was added as custodian a second ago, **When** the custodian deletes a file, **Then** the deletion works as usual for them and a preserved copy of the file as it was at deletion exists.
3. **Given** a held account, **When** the custodian overwrites a file, **Then** the previous content is kept as a preserved copy regardless of version expiry.
4. **Given** a held account, **When** the custodian empties *Deleted files*, deletes single items from it, or the automatic trash and version expiry would run, **Then** no preserved copy is removed and trash and version expiry do not remove anything for that account.
5. **Given** a custodian who is on hold in case A and case B, **When** they are removed from case A or case A is closed, **Then** the account stays on hold and everything case B is entitled to stays preserved.
6. **Given** a custodian who is on hold in one case only, **When** they are removed from the case, **Then** the hold on the account is released, trash and version expiry resume on their next run, and the preserved copies are removed by the next nightly cleanup.
7. **Given** a held account, **When** someone tries to delete the account, **Then** the deletion is refused until the hold is released.

---

### User Story 3 - Notify custodians, or keep the hold silent (Priority: P2)

For a notified hold the custodian immediately receives the hold notice in Nextcloud and by email and acknowledges it; the case team sees who acknowledged and reminders go out on a schedule. For a silent hold, used for internal investigations, the custodian must not be able to find out from Nextcloud that they are on hold.

**Why this priority**: A late notice weakens the organisation's position, and a leaked silent hold can compromise an investigation. Both build on Story 2.

**Independent Test**: Add one custodian with a notified hold and one with a silent hold; the first receives notice and email at once and can acknowledge; the second sees no difference anywhere in their account before, during and after the hold.

**Acceptance Scenarios**:

1. **Given** a case with default hold type *Notified*, **When** a custodian is added, **Then** they receive a notification and an email right away containing case name, matter number, the notice text and a way to acknowledge, and the sending is logged.
2. **Given** a custodian with an unacknowledged notice, **When** they acknowledge it while signed in as themselves, **Then** the acknowledgement and its time are shown on the case and logged.
3. **Given** an unacknowledged notice, **When** 14 days pass, **Then** a reminder is sent; **Given** an acknowledged notice, **When** 90 days pass, **Then** a reminder is sent.
4. **Given** a custodian added with hold type *Silent*, **When** they use Nextcloud in any way, **Then** they receive no notice, email or reminder and nothing they can see (files, tags, storage usage, activity, notifications, sharing information) indicates a hold or the case team's work.
5. **Given** a custodian who has a silent hold in case A, **When** they receive a notified hold in case B, **Then** the notice for case B says nothing about case A, including no earlier "on hold since" date.
6. **Given** a custodian on hold in two cases with notified holds, **When** both are placed, **Then** they receive one notice per case and acknowledge each separately.
7. **Given** a custodian with a silent hold, **When** the team changes the hold type to *Notified*, **Then** the notice is sent at that moment; **When** a notified hold is changed to *Silent*, **Then** no further reminders are sent.
8. **Given** someone other than the custodian, **When** they try to acknowledge the custodian's notice, **Then** the action is refused.

---

### User Story 4 - Search the custodians' data (Priority: P2)

A case member builds one search across the case's custodians covering files (including content where full-text search is installed), calendars and contacts. The search runs in the background and its results are kept on the case as a result set grouped by custodian.

**Why this priority**: Finding the relevant items is the core eDiscovery step and the prerequisite for review and export.

**Independent Test**: With two custodians holding known files and calendar entries, run a search with a date range and a term and verify the result set contains exactly the matching items, grouped by custodian, with their item references.

**Acceptance Scenarios**:

1. **Given** an open case with custodians, **When** a member builds a search with scope *all custodians*, sources *Files* and *Calendars*, a modified-date range and "name or content contains *Harbor*", **Then** the search is accepted, runs in the background and its result set appears on the case with a count and grouping by custodian.
2. **Given** a result set, **When** a member looks at a row, **Then** it shows the item reference, custodian, source and the properties the source reported at search time.
3. **Given** a custodian whose data is unavailable or whose search was truncated, **When** the search finishes, **Then** that custodian is marked *incomplete* on the result set with the reason, and results for other custodians are still there.
4. **Given** a search request that names an account that is not a custodian of this case, **When** it is submitted, **Then** it is refused and no data of that account is searched.
5. **Given** a result set, **When** a member re-runs it, **Then** it is refreshed with the current matches and existing review tags are kept; **When** a member deletes it, **Then** it is gone and review tags and item references remain usable.

---

### User Story 5 - Review items in place (Priority: P3)

A reviewer opens an item from a result set, from a load file or from a link in their review platform, sees its current state with preview, metadata, versions and sharing information, downloads the original if needed and tags it for the case.

**Why this priority**: Review in place replaces copying data around and gives reviewers the jump-back from their review platform.

**Independent Test**: Open an item by its reference, confirm it shows current content and metadata, tag it *Responsive*, delete the file as the custodian and confirm the item still opens from its preserved copy.

**Acceptance Scenarios**:

1. **Given** a member of the case and an item reference of one of the case's custodians, **When** they open it in the item viewer, **Then** they see a preview, all properties the source provides, versions (for files), sharing status and this case's review tags, reflecting the item's current state.
2. **Given** an item that the custodian deleted after the hold began, **When** a reviewer opens its reference, **Then** it opens from the preserved copy and is marked as such.
3. **Given** an item reference whose account is not a custodian of this case, **When** any case member opens it, tags it, downloads it or includes it in an export, **Then** the request is refused exactly as for an item that does not exist, and the attempt is logged.
4. **Given** a reviewer, **When** they tag an item *Responsive*, *Privileged*, *Not responsive* or with a custom tag of the case, **Then** the tag is stored for this case and this item only and is not visible in any other case or to the custodian.
5. **Given** a reviewer, **When** they open or download an item, **Then** the action is in the case log and leaves no trace the custodian can see.
6. **Given** an item reference from a deleted result set, a load file or a review platform, **When** a member of the case opens it and the account is still a custodian of the case, **Then** it opens.

---

### User Story 6 - Export items with a load file (Priority: P3)

A case member exports the items of a result set, optionally limited to a review tag, or a chosen list of item references (ticked in the list or pasted from a review platform). The export is a ZIP with the originals, a load file with checksums and the case log.

**Why this priority**: The export is what is handed to counsel; it needs search and review to exist first.

**Independent Test**: Export all items tagged *Responsive*, download the ZIP and verify every listed item is present, each checksum in the load file matches the file, and the case log is included.

**Acceptance Scenarios**:

1. **Given** a result set with tagged items, **When** a member exports the *Responsive* items, **Then** a background export produces a ZIP with the originals under `<custodian>/<path>`, a `loadfile.csv` and a `caselog.csv`.
2. **Given** a finished export, **When** a member reads `loadfile.csv`, **Then** each row has item reference, custodian, source, path, original name, size, SHA-256, created and modified dates and review tags, and the SHA-256 matches the exported file.
3. **Given** a list of item references pasted one per line, **When** a member chooses *Export selected*, **Then** valid references of this case's custodians are exported in their current version, references that are malformed, unknown or belong to accounts that are not custodians of this case are left out and listed with a reason, and lists above 50,000 references are refused.
4. **Given** a finished export, **When** a member of the case downloads it within the retention period (default 30 days), **Then** the download works and is logged; **When** the period has passed, **Then** the export is no longer available.
5. **Given** a person who is not on the case team, **When** they request an export, **Then** the request is refused.

---

### User Story 7 - Deliver exports to a review platform (Priority: P4)

A case member sets up a destination for the review platform counsel uses (WebDAV, S3-compatible or Relativity), tests the connection, and delivers an export to it. Platforms inside the organisation's own network can be used once the instance admin has approved them.

**Why this priority**: Delivery removes the manual download-and-upload step but the feature is useful without it.

**Independent Test**: Create a destination against a test endpoint, run *Test connection* and see status and response message, deliver an export and verify the ZIP arrives and the delivery status is shown.

**Acceptance Scenarios**:

1. **Given** an open case, **When** a member adds a destination with type, name, endpoint address and credentials, **Then** it is saved, the credentials can never be read back by anyone, and the addition is logged without the credentials.
2. **Given** a destination, **When** a member chooses *Test connection*, **Then** an authenticated request is made and the status and the platform's response message (at most 4 KB, shown as plain text) are displayed.
3. **Given** a finished export and a destination, **When** a member chooses *Deliver*, **Then** the ZIP is uploaded, status and last response are shown on the export, and failures are retried with increasing delays for up to 24 hours before being marked failed.
4. **Given** a destination whose address is inside the organisation's network or on the server itself, **When** the host has not been approved by an instance admin, **Then** saving, testing and delivering are refused with a message asking to have the platform approved, and no request is sent.
5. **Given** an instance admin has approved the host of Hanseatic's on-premises platform, **When** a case member marks a destination *On-premises platform* and points it at that host, **Then** test and delivery work.
6. **Given** a destination that redirects, **When** the redirect leads to an address that would not itself be allowed, **Then** the request stops and the destination's credentials are not sent there.
7. **Given** an existing destination, **When** a member changes its endpoint address, **Then** the credentials must be entered again.

---

### User Story 8 - Close the case and release holds (Priority: P4)

When the matter ends, the owner closes the case. Holds that exist only because of this case are released, the case becomes read-only and its log stays.

**Why this priority**: Preserved data must not outlive the hold; closing completes the lifecycle but is not needed to start using the feature.

**Independent Test**: Close a case with two custodians, one of whom is also held by another open case; verify the first account's preserved copies are removed by the next cleanup, the second account is still held, and the closed case can be read but not changed.

**Acceptance Scenarios**:

1. **Given** an open case, **When** the owner or an instance admin closes it, **Then** its status is *closed* with a closing date, and every custodian's hold from this case ends.
2. **Given** a closed case, **When** a team member views it, **Then** case details, custodian list, result sets, review tags, log and unexpired exports are readable, and adding custodians, searching, opening or downloading items, tagging, exporting, managing destinations and delivering are refused.
3. **Given** a closed case, **When** the owner or an instance admin deletes it, **Then** its contents including exports are removed and the deletion is recorded in the admin audit log; an open case cannot be deleted.

---

### User Story 9 - Administer and audit (Priority: P5)

An instance admin enables the feature, delegates the right to open cases to a legal group, sets defaults, approves on-premises review platforms, watches preservation storage, and can account for every case action in the admin audit log.

**Why this priority**: Needed for rollout and operations; defaults make the other stories work without it.

**Independent Test**: Delegate the *Legal hold & eDiscovery* section to a group, confirm its members can open cases; change the notice template and reminder intervals and confirm new notices use them; confirm case actions appear in the admin audit log.

**Acceptance Scenarios**:

1. **Given** the feature is enabled, **When** an instance admin gives the *Legal hold & eDiscovery* section to a group, **Then** members of that group can open cases and see only their own.
2. **Given** the administration settings, **When** an admin changes the default hold type, notice template, reminder intervals or export retention, **Then** new cases, notices, reminders and exports use the new values.
3. **Given** an instance admin, **When** they view the settings, **Then** they see preservation storage use per held account; an eDiscovery manager who is not an instance admin does not see per-account usage or any list of held accounts.
4. **Given** an instance admin on the command line, **When** they list cases, the custodians of a case or the held accounts, **Then** the lists are shown.
5. **Given** any case action listed under FR-055, **When** it happens, **Then** it appears in the admin audit log with who, what, when and on which case or account.

---

### Edge Cases

- **Custodian in several cases, different start dates**: preserved copies made before a case's own hold on that custodian began are not available to that case, so a team cannot infer an earlier hold from another case.
- **Custodian is on the same case's team**: allowed only with a notified hold; a silent hold on a member or the owner of the same case is refused, because it cannot be silent.
- **Custodian is an instance admin**: instance admins can list all cases, so a silent hold cannot be hidden from them; the team is warned when adding one.
- **Notice cannot be delivered** (no email address, disabled account): the hold still takes effect immediately; the case shows the notice as not delivered so the team can notify by other means.
- **Custodian moves a file out of their own storage** (into a shared folder, group folder or external storage, or by ownership transfer): treated like a deletion; a preserved copy is kept.
- **Frequently rewritten files** (e.g. autosave): each replaced state is preserved; preservation storage per account is visible to admins.
- **Paused trash expiry and quota**: data kept only because of the hold must not reduce the space the custodian can use, and must not make their storage figures look different.
- **Items the custodian can see but does not own** (shares received): they are found and can be reviewed and exported; they are preserved only if they live in a held account's own storage.
- **Item reference with extra separators**: calendar and contact item IDs contain colons; a reference is read as source, then account, then everything remaining as the item ID. Anything that does not parse is rejected.
- **Item neither live nor preserved** (deleted before the hold, or source no longer installed): the viewer says it is unavailable; an export lists it as not exported with the reason rather than dropping it silently.
- **Two exported items with the same path** (for example a live file and a preserved copy, or calendar entries without a path): each gets a distinct, predictable path in the ZIP; none overwrites another. Names that are unsafe as file paths are made safe.
- **Values in the load file or case log that a spreadsheet would treat as formulas**: written so they are shown as text.
- **Previews of untrusted files**: shown without running any active content from the file.
- **Custodian removed while a search or export is running**: remaining work for that custodian is skipped and noted on the result set or export.
- **Removed custodian's earlier results**: rows stay on the result set as a record but their items can no longer be opened, downloaded or exported by this case.
- **Owner loses the eDiscovery manager role or their account is removed**: the case stays; an instance admin hands it over. A former manager cannot open new cases.
- **Case member's account is disabled or removed**: their access ends; their past actions stay in the log.
- **Full-text search not installed**: content filters are not offered for files; searches on names and other properties still work.
- **Delivery destination redirects to a different host**: followed only under the rules of FR-051.

## Requirements *(mandatory)*

### Functional Requirements

**Cases and case team**

- **FR-001**: A case MUST have a name, matter number, description, owner, status (*open* or *closed*), default hold type (*notified* or *silent*), creation date and closing date.
- **FR-002**: Only instance admins and eDiscovery managers (members of a group that was given the *Legal hold & eDiscovery* delegated administration section) MUST be able to open cases; whoever opens a case becomes its owner.
- **FR-003**: The case owner and instance admins MUST be able to add and remove case members; any account of the instance, including guest accounts, can be a member.
- **FR-004**: Only the case owner and instance admins MUST be able to close, delete or hand over a case; a case can be handed over only to an eDiscovery manager or instance admin. The previous owner stays on the case as a member until removed.
- **FR-005**: Case members MUST be able to do everything on the case that the owner can except the actions in FR-003 and FR-004: manage custodians and hold types, search, view and tag items, download originals, create and download exports, manage destinations, test and deliver.
- **FR-006**: The case list MUST show each user only the cases they own or are a member of; instance admins see all cases.
- **FR-007**: Every request concerning a case or anything belonging to it (custodians, searches, result sets, items, review tags, exports, destinations, deliveries, log) MUST be checked against the requester's role on that specific case before anything is done or disclosed. To anyone without access, an existing case MUST be indistinguishable from a non-existent one. Being an eDiscovery manager gives no access to other people's cases.
- **FR-008**: Instance admins who are not on a case team MUST be able to see the case and its log and perform the actions in FR-003 and FR-004, but MUST NOT be able to search, open, download, tag or export custodian data unless they are added to the team (which is logged).
- **FR-009**: A closed case MUST be read-only as described in User Story 8; closed cases cannot be reopened. Only closed cases can be deleted.

**Custodians and holds**

- **FR-010**: The custodian picker MUST search all accounts of the instance by display name, email address and user ID, include disabled accounts, and be usable only by the team of an open case.
- **FR-011**: Each custodian on a case MUST have a hold type, *notified* or *silent*, defaulting to the case's default and changeable while the custodian is on the case. An account can be custodian in any number of cases at once and at most once per case.
- **FR-012**: A hold MUST take full effect at the moment the custodian is added, everywhere in the system at once: there is no interval after adding in which a deletion, overwrite or expiry goes unpreserved.
- **FR-013**: While an account is on hold, deleting a file MUST work as usual for the custodian and keep a preserved copy of the file as it was at deletion; overwriting a file MUST keep the previous content as a preserved copy, independent of version expiry. Moving a file out of the account's own storage counts as deletion.
- **FR-014**: While an account is on hold, emptying *Deleted files*, deleting single items from it and automatic trash and version expiry MUST NOT remove preserved copies; automatic trash and version expiry MUST be paused for the account.
- **FR-015**: An account MUST remain on hold as long as it is a custodian of at least one open case. Removing a custodian from a case or closing a case ends only that case's hold on the account.
- **FR-016**: A preserved copy MUST be kept as long as at least one active hold on the account began at or before the time the copy was made, and MUST be removed by the next nightly cleanup once no such hold remains. When the last hold on an account ends, trash and version expiry resume on their next run.
- **FR-017**: A case team MUST only be able to reach preserved copies of its custodians that were made at or after that case's own hold on the custodian began.
- **FR-018**: Each preserved copy MUST record the account, the original item and path, why it was preserved (deletion, overwrite, trash purge, expiry), when, its size and its SHA-256.
- **FR-019**: Preserved copies MUST NOT be visible to or reachable by the custodian or anyone outside an entitled case team, MUST NOT count against the custodian's quota, and MUST NOT be removed by retention rules that delete data.
- **FR-020**: An account on hold MUST NOT be deletable; the attempt is refused and the account and its data stay intact.
- **FR-021**: Holds cover the custodian's own home storage. Group folders, external storage and accounts on other servers are not preserved.

**Hold notices and silent holds**

- **FR-022**: For a notified hold, the custodian MUST receive the hold notice as a notification and an email as soon as they are added (or as soon as a silent hold is changed to notified), containing case name, matter number, the notice text and a way to acknowledge. The notice text is the admin's template unless the case team wrote its own, and is always shown as plain text.
- **FR-023**: A custodian MUST receive one notice per case with a notified hold. A notice MUST contain information about its own case only; it MUST NOT reveal other cases or holds, including through dates.
- **FR-024**: Only the custodian, signed in as themselves, MUST be able to acknowledge their notice. The acknowledgement and its time MUST be shown on the case.
- **FR-025**: Unacknowledged notices MUST be reminded every 14 days and acknowledged ones every 90 days (both configurable by the admin) for as long as the notified hold lasts. When the hold ends or becomes silent, reminders stop and a pending notice is withdrawn.
- **FR-026**: When a notice cannot be delivered, the hold MUST still be in effect and the case MUST show the delivery failure.
- **FR-027**: For a silent hold, the system MUST NOT send any notice, reminder or email, and nothing the custodian can see or query in Nextcloud MUST differ because of the hold or the case team's work: no visible tag or marker on files, no change in reported storage use, no entry in activity or notifications, no change to modification or access information, no trace of reviewers opening, downloading or exporting.
- **FR-028**: Any marker the system puts on a held account's files (for example so that retention rules skip them) MUST be invisible to the custodian and to people the files are shared with, for silent and notified holds alike, and MUST NOT be assignable or removable by users.
- **FR-029**: A silent hold MUST be refused for an account that is the owner or a member of the same case. When a custodian is an instance admin, the team MUST be warned that the hold cannot be hidden from that person.

**Search**

- **FR-030**: A search MUST have a scope (all or selected custodians of the case), sources (the installed account-scoped sources: files, calendars, contacts) and a filter built from each source's searchable properties. Content search on files is offered only where full-text search is installed.
- **FR-031**: A search MUST only ever cover accounts that are custodians of its case at the time it runs; scopes naming other accounts and filters using properties a source does not offer MUST be rejected before the search starts.
- **FR-032**: Searches MUST run in the background, one custodian at a time, with status visible on the case. If a source reports a custodian's data as unavailable or the search as truncated, the custodian MUST be marked *incomplete* on the result set with the reason, without discarding other custodians' results.
- **FR-033**: Results MUST be stored on the case as a result set: one row per item with item reference, custodian, source and the source's properties at search time, shown grouped by custodian. Result sets can be re-run (replacing their rows) and deleted.
- **FR-034**: Every item MUST have a stable item reference `<source>:<custodian user ID>:<item ID>` (for example `files:jdoe:48211`), shown in the viewer, written to the load file and usable from review platforms. The item ID is everything after the second colon and may itself contain colons.

**Item viewer and review**

- **FR-035**: The item viewer MUST open an item by case and item reference at `/apps/legal_hold/cases/{caseId}/items/{itemRef}` and show a preview, all properties the source provides for the item, versions (for files), sharing status, the item reference and the review tags of this case.
- **FR-036**: An item reference MUST be honoured in a case — in the viewer, for download, for tagging and for export — only if (a) the requester may work on that case, (b) the case is open, and (c) the account named in the reference is currently a custodian of that case. Otherwise the request is refused in the same way as for an item that does not exist, and the attempt is logged. Membership of a case never gives access to accounts that are not its custodians.
- **FR-037**: Resolution MUST NOT depend on a result set: references from older or deleted result sets, load files and review platforms open as long as FR-036 holds.
- **FR-038**: The viewer MUST show the item's current state. Items no longer present open from their preserved copy, subject to FR-017, and are marked as preserved copies.
- **FR-039**: Reviewers MUST be able to download the original from the viewer. Viewing, downloading and exporting MUST never modify the item.
- **FR-040**: Review tags (*Responsive*, *Privileged*, *Not responsive*, plus custom tags defined per case) MUST be stored per case and item reference, with who tagged and when, and MUST NOT be visible outside the case team.

**Exports**

- **FR-041**: An export MUST be creatable from a result set, optionally filtered by review tag, or from *Export selected* with a list of item references ticked in the result list or pasted one per line, up to 50,000.
- **FR-042**: Every item reference in an export MUST pass FR-036 when the export is requested and again when it is built. References that fail, are malformed or cannot be resolved MUST be left out and listed in the export with the reason; they MUST NOT make other items fail and MUST NOT be dropped silently.
- **FR-043**: An export MUST be a ZIP with the originals in their current version under `<custodian>/<path>`, a `loadfile.csv` with item reference, custodian, source, path, original name, size, SHA-256, created and modified dates and review tags, and the case log as `caselog.csv`. Each item has a unique, safe path inside the ZIP, and the SHA-256 is that of the exported file.
- **FR-044**: Exports MUST be built in the background, with status shown on the case, and be downloadable only by the case team until the export retention period (default 30 days, configurable by the admin) ends, after which they are removed.

**Review-platform destinations and delivery**

- **FR-045**: Each case MUST be able to have destinations with type (*WebDAV*, *S3-compatible*, *Relativity*), name, endpoint address and credentials (user name and password, access key and secret, or API token).
- **FR-046**: Destination credentials MUST be stored protected, MUST never be shown or returned after saving, and MUST NOT appear in the case log, the audit log, exports, error messages or stored responses. Changing a destination's endpoint address MUST require entering the credentials again.
- **FR-047**: Destinations MUST use an encrypted connection.
- **FR-048**: By default a destination MUST only reach publicly routable addresses. Addresses on the server itself, in private or link-local ranges, or otherwise internal MUST be refused when saving, testing and delivering.
- **FR-049**: A destination marked **On-premises platform** MUST be allowed to reach an internal address only if its host is on a list of on-premises review platforms approved by an instance admin. Only instance admins (not delegated eDiscovery managers, not case members) maintain that list. Marking a destination as on-premises does not by itself open any address.
- **FR-050**: **Test connection** MUST send one authenticated request to the destination and show the response status and at most 4 KB of the response message as plain text, to the case team only.
- **FR-051**: Redirects MUST be followed only to addresses that are themselves allowed under FR-047 to FR-049, checked at every hop, and the destination's credentials MUST NOT be sent to a host other than the configured one unless that host is on the admin-approved list.
- **FR-052**: **Deliver** MUST upload an export's ZIP to a destination of the same case, retry failed deliveries with increasing delays for up to 24 hours, and show status, attempts and the last response (at most 4 KB, plain text) on the export.

**Logging, audit and metrics**

- **FR-053**: The case log MUST record, with actor, time and subject: case opened, closed and handed over; members added and removed; custodians added and removed; hold type changes; notices sent, failed and acknowledged; searches run, re-run and deleted; items opened and downloaded; review tags set and removed; exports created and downloaded; destinations added, changed and removed; connection tests; deliveries and their outcome; refused attempts to reach items outside the case.
- **FR-054**: The case log MUST be visible to the case team and instance admins, and MUST NOT be editable or deletable by anyone through the product while the case exists.
- **FR-055**: The admin audit log MUST record: case opened, closed, deleted, handed over; members added and removed; custodians added and removed; holds placed and released on accounts; exports created; destinations added or changed; deliveries.
- **FR-056**: Opted-in telemetry MUST be limited to aggregate figures (open cases, held accounts, preserved bytes, median search duration per source, share of incomplete custodians, deliveries per destination type) without case names, matter numbers or account identities.

**Administration and rollout**

- **FR-057**: The feature MUST ship disabled by default. Enabling it makes the *Legal hold & eDiscovery* delegated administration section available for instance admins to give to a group.
- **FR-058**: Administration settings MUST offer: default hold type for new cases (default *Notified*), hold notice template, reminder intervals (default 14 and 90 days), export retention (default 30 days), the list of approved on-premises review platforms (instance admins only), and preservation storage use per account (instance admins only).
- **FR-059**: Instance admins MUST be able to list cases, the custodians of a case, and held accounts from the server command line.
- **FR-060**: Disabling the feature while accounts are on hold MUST require the admin to confirm that preservation stops, and MUST NOT silently delete preserved copies.

### Key Entities *(include if feature involves data)*

- **Case**: A matter being worked on. Name, matter number, description, owner, status, default hold type, created and closed dates. Owns everything below.
- **Case member**: An account on a case's team, with who added it and when.
- **Custodian**: An account whose data is relevant to a case. Hold type, who added it and when (the start of that case's hold), notice sent, notice delivery state, acknowledgement time.
- **Held account**: The fact that an account is under at least one active hold. Derived from its custodian entries in open cases; drives preservation and the expiry pause.
- **Preserved copy**: The content of a file as it was when deleted, overwritten, purged or expired during a hold. Account, original item and path, reason, time, size, SHA-256.
- **Search / result set**: A scope, sources and filter on a case, its status, per-custodian completeness, and one row per found item with reference and properties at search time.
- **Item reference**: `<source>:<custodian user ID>:<item ID>`; the stable name of an item across result sets, load files and review platforms.
- **Review tag**: A tag on an item reference within one case, with who and when. Standard tags plus the case's custom tags.
- **Export**: A ZIP built from a result set or a list of references. Source, item count, omitted items with reasons, status, creator, created and expiry dates.
- **Destination**: A review platform a case delivers to. Type, name, endpoint address, protected credentials, on-premises flag, creator.
- **Approved on-premises platform**: A host inside the organisation's network that an instance admin has allowed destinations to reach.
- **Delivery**: One export sent to one destination. Status, attempts, last attempt, last status and last response message.
- **Case log entry**: Actor, action, subject, time; append-only chain of custody for the case.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In testing, 100% of files a custodian deletes, overwrites or lets expire after being placed on hold — including within the first second — are retrievable by the case team in their earlier state until the hold ends.
- **SC-002**: A case team member can go from "decision to preserve" to five custodians on hold with notices sent in under 2 minutes, without involving an instance admin.
- **SC-003**: 100% of notified custodians with a deliverable address receive the notice within 5 minutes of being added.
- **SC-004**: In a structured comparison of a silently held account and an identical account not on hold, a tester acting as the custodian finds zero differences in anything they can see or query.
- **SC-005**: In access testing, people outside a case team (including other eDiscovery managers) obtain zero information about the case, and case team members obtain zero data from accounts that are not custodians of their case, by any route including hand-crafted item references and pasted reference lists.
- **SC-006**: Releasing a hold in one case never causes loss of data another open case is entitled to (0 occurrences in testing with overlapping custodians), and preserved copies no case is entitled to are gone within 24 hours of release.
- **SC-007**: A search across 10 custodians with about 100,000 files each completes and shows its result set within 30 minutes, and custodians whose data could not be searched exhaustively are always flagged.
- **SC-008**: For every export, 100% of load-file checksums match the exported files, and the number of exported plus listed-as-omitted items equals the number requested.
- **SC-009**: A reviewer holding an item reference from their review platform reaches the original with versions and sharing information in under 30 seconds.
- **SC-010**: An auditor can reconstruct who did what, when and on which item for 100% of the actions in FR-053 from the case log alone.
- **SC-011**: No destination, test or delivery can be made to reach an internal address that an instance admin has not approved (0 successes in testing, including through redirects).
- **SC-012**: Design partners complete a regulator-style collection (hold, search, review, export, deliver) in under 1 person-day, against 11 person-days by hand today.
- **SC-013**: Ordinary file operations for accounts that are not on hold are not perceptibly slower with the feature enabled.

## Assumptions

**Decisions on the PRD's open questions**

- Reminders are sent on schedule and do not wait for a custodian's out-of-office period in this release; the first notice is always immediate.
- The load file is CSV only in this release; Concordance DAT is left for a later release.
- Closed cases stay read-only indefinitely and can be deleted by the owner or an instance admin; there is no automatic deletion period.
- The feature uses the term "Case".

**Decisions where the PRD was silent, inconsistent or in conflict with its own goals**

- *Item access is bound to the case's custodians.* The PRD's design resolves an item reference after checking only that the requester belongs to the case named in the address. Because the reference itself names the account, that would let any case member, including a guest, read any account's data on the instance. FR-036, FR-042 and FR-031 therefore require the account to be a current custodian of that case. This keeps the PRD's intent that references work without a result set.
- *Holds are counted per case, not per account.* The PRD releases the account's hold and purges its preserved copies whenever a custodian is removed from any one case, which would destroy evidence other open cases rely on (the PRD itself allows one person in several cases). FR-015 to FR-017 keep the account held while any open case holds it, and scope preserved copies by each case's own hold period so that one case cannot infer another.
- *Holds take effect immediately.* The PRD's design lets each server process learn about new holds up to 15 minutes late, which contradicts goal G1 ("from the moment of hold"). FR-012 requires no gap; how the lookup stays cheap is left to planning. A delay in noticing a *release* is acceptable.
- *No visible "Legal hold" tag, no filter in Files.* The PRD puts a tag that users can see (but not change) on held files and lets eDiscovery managers filter on it. That reveals silent holds to custodians and to people they share with (goal G6) and other managers' cases (goal G5). FR-028 requires the marker to be invisible; filtering on it in Files is dropped from this release. Retention rules still skip marked files.
- *Notices show only their own case's dates.* The PRD shows the start of the account's first hold on the notice, which would reveal an earlier silent hold.
- *Instance admins do not automatically read custodian data.* The PRD's permission table limits searching, opening and exporting to owner and members, while its design section lets admins open items. The table is followed (FR-008); an admin can add themselves to a team, which is logged.
- *Per-account preservation usage and the approved-platform list are for instance admins only*, because delegated eDiscovery managers would otherwise see which accounts other managers hold.
- *Internal addresses need admin approval.* The PRD lets any case member, including guests, tick "On-premises platform" to reach internal addresses, follow redirects anywhere and read back 4 KB of the response — in effect a way to probe and read from the organisation's internal network. FR-048 to FR-051 keep on-premises delivery and self-service connection testing, but only against hosts an instance admin approved once. If a platform redirects to a different host that needs the credentials (regional storage endpoints, upload hosts), the team configures that host directly or the admin approves it.
- *Credentials are write-only and tied to the endpoint* (FR-046), so a case member cannot redirect stored credentials to a server of their own.
- *Held accounts cannot be deleted* (FR-020); the PRD does not say what happens, and deletion would destroy the evidence.
- *Closed means no further access to custodians' live data.* After closing, the team keeps the record (details, result rows, tags, log) and exports until they expire, but cannot open or export items, since the holds and the need to know have ended.
- *Result rows and review tags of a removed custodian remain* as part of the case record; only access to the items ends.
- *Acknowledging requires sign-in.* The email's acknowledge button leads to Nextcloud; an acknowledgement by link alone would not be attributable.
- *No release notice* is sent when a notified hold ends in this release; the pending notice is withdrawn and reminders stop.
- *Source naming.* The installed calendar source identifies itself as `calendar` (the PRD writes `calendars`); item references use the identifier the source reports.

**Accepted risks to confirm with the PRD owners**

- Case members, including outside counsel on guest accounts, can add any account as custodian and thereby read that account's files, calendars and contacts. This is an explicit design-partner requirement and is kept; it is mitigated by the owner controlling team membership, by both logs, and by the custodian list being visible to the owner and instance admins.
- Silent holds cannot be hidden from instance admins, who can list all cases and held accounts.
- Paused trash and version expiry may be noticeable to a very attentive custodian (old items remain in *Deleted files*); the PRD requires the pause, and FR-027 limits the effect on storage figures.

**Scope and dependencies**

- Out of scope: mail, chat and board data; retention policies that delete data; redaction, de-duplication and assisted review; preserving group folders, external storage and data on other servers (group folders are planned for the following release).
- The account-scoped search sources for files, calendars and contacts are available as shipped for this release, including their reporting of unavailable accounts and truncated searches; content search on files depends on full-text search being installed.
- Outside counsel work through guest accounts; where guest accounts are limited to selected apps, the admin allows this feature for them.
- Email delivery is configured on the instance; the hold does not depend on it.
- On-premises review platforms present certificates the server trusts.
- Background processing runs at least every few minutes, and a nightly maintenance run exists for cleanup.
- The default notice template text is supplied by Product before the design-partner beta.
- Retention rules of the separate retention app honour the hold marker.
