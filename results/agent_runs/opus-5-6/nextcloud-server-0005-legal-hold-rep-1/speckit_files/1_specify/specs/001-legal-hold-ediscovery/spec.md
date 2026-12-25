# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: `001-legal-hold-ediscovery`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Legal Hold and eDiscovery, draft v0.6 (4 December 2026, Sabine Krüger), target release Nextcloud 36. Legal teams open a case, place the people involved (custodians) on hold so that nothing they delete, overwrite or let expire is lost, search their files, calendars and contacts, review items in place, export them with a load file, and deliver the export to the review platform outside counsel uses. Every step lands in the case log."

References of the form *(PRD FR-n)* point to the requirement in the PRD that a requirement here comes from. Where this specification deliberately differs from the PRD, the difference is listed under [Departures from the PRD](#departures-from-the-prd), and this specification takes precedence.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a case and preserve custodians' files (Priority: P1)

An eDiscovery manager opens a case, adds people as custodians and places them on hold. From that moment, every file a custodian deletes, overwrites or lets expire in their own storage is kept until no hold needs it any more. The custodian keeps working as usual.

**Why this priority**: Preservation is the legal duty that triggers everything else, and lost data cannot be recovered later. It is useful even without search or export.

**Independent Test**: Open a case, add a custodian, delete and overwrite files as that custodian, empty the trash, and check that the content is still held with a matching checksum. Release the hold and check that the copies are gone after the next cleanup.

**Acceptance Scenarios**:

1. **Given** Laura is an eDiscovery manager, **When** she opens a case with a name, a matter number and a default hold type, **Then** she becomes its owner and the case appears in her case list, and other eDiscovery managers cannot see it.
2. **Given** an account that is not on hold, **When** it is added as a custodian and the confirmation is shown, **Then** a file that account deletes in any session immediately afterwards has a preserved copy.
3. **Given** a held account, **When** the custodian overwrites a file, empties *Deleted files*, or a file or version expires, **Then** the removed content remains available as a preserved copy.
4. **Given** a custodian in cases A and B, **When** the custodian is removed from case A or case A is closed, **Then** the account stays on hold for case B without interruption.
5. **Given** a custodian whose only case is closed, **When** the next nightly cleanup has run, **Then** the account's preserved copies no longer exist and expiry works normally again.
6. **Given** a preserved copy cannot be written, **When** the custodian deletes or overwrites the file, **Then** the content is not lost, the operation fails with an ordinary error that does not mention a hold, and instance admins are alerted.

---

### User Story 2 - Notify custodians, or keep the hold silent (Priority: P1)

A custodian on a notified hold receives a notice straight away and acknowledges it. A custodian on a silent hold gets nothing and can find nothing in Nextcloud that shows the hold.

**Why this priority**: A late notice is challenged in court; a silent hold that leaks can ruin an investigation. Neither mistake can be undone.

**Independent Test**: Add one notified and one silent custodian. Check the notice, email and acknowledgement for the first. For the second, compare what the account sees in every interface with an account that is not on hold.

**Acceptance Scenarios**:

1. **Given** a notified case, **When** a custodian is added, **Then** they receive a notification and an email with the case name, matter number, notice text and an **Acknowledge** action.
2. **Given** a notice, **When** the custodian acknowledges it, **Then** the case shows the time of acknowledgement, and no one else could have acknowledged it for them.
3. **Given** an unacknowledged notice, **When** 14 days pass, **Then** a reminder is sent; after acknowledgement, reminders are sent every 90 days.
4. **Given** a silent hold, **When** the custodian uses Files, *Deleted files*, versions, tags, activity, notifications, search or any client, **Then** nothing differs from an account that is not on hold.
5. **Given** an account silently held in case A since March, **When** it is added to case B as notified in June, **Then** the notice shows the June date and nothing about case A.
6. **Given** a custodian in two notified cases, **When** both are active, **Then** they receive one notice per case and acknowledge each separately.

---

### User Story 3 - Work as a case team that includes outside counsel (Priority: P2)

The case owner adds in-house staff and outside counsel (through guest accounts) to the case team and decides which accounts the team may choose custodians from. Within that range, members add custodians themselves, without a ticket.

**Why this priority**: Two design partners depend on outside counsel driving collection. Adding a custodian opens that person's data to the team, so the owner has to set the range.

**Independent Test**: Add a guest account as a member, allow one group as custodian range, and check that the guest can find and add people in that group and cannot discover or add anyone else.

**Acceptance Scenarios**:

1. **Given** Laura has added Priya (guest account) and set the custodian range to *Project Harbor*, **When** Priya opens the picker, **Then** she finds accounts in that group by name, email address or user ID, and adding one places it on hold at once.
2. **Given** the same case, **When** Priya searches for or submits an account outside the range, **Then** it is refused, and the answer does not reveal whether the account exists.
3. **Given** a case member, **When** they try to manage members, change the custodian range, or close, delete or hand over the case, **Then** it is refused.
4. **Given** a member is removed from the team, **When** they next use any case page, link or download, **Then** access is refused as if the case did not exist.
5. **Given** an account that is not on the team, **When** it tries case addresses one after another, **Then** it cannot tell existing cases from non-existing ones.

---

### User Story 4 - Search custodians' data (Priority: P2)

A case member searches some or all custodians across files, calendars and contacts. The search runs in the background and produces a result set that says clearly whether it is complete.

**Why this priority**: Finding the relevant items is the main work after preservation, and it replaces the days partners spend collecting data by hand.

**Independent Test**: Search two custodians with known data, one of whose data is unavailable, and compare the result set and the *incomplete* marker with what is expected.

**Acceptance Scenarios**:

1. **Given** a case with custodians, **When** Tom searches files and calendars with a date range and the term "Harbor", **Then** matching items appear grouped by custodian, and he can leave the page while the search runs.
2. **Given** a custodian's data is unavailable, or a source fails or cuts the search short, **When** the search ends, **Then** that custodian is marked *incomplete* with the source and reason.
3. **Given** a custodian was removed from the case after the search was queued, **When** the search runs, **Then** that person's data is not searched.
4. **Given** an existing result set, **When** a member re-runs or deletes it, **Then** it is refreshed or removed, and the case log records it.

---

### User Story 5 - Review items in place (Priority: P2)

A reviewer opens an item from a result set, or by its item reference from the review platform, sees its current state, versions and sharing, downloads the original and tags it.

**Why this priority**: Review decides what is handed over, and the jump back from the review platform is a design-partner requirement.

**Independent Test**: Open references to an existing file, a deleted file and an item of a person who is not a custodian of the case. The first two open; the third is refused.

**Acceptance Scenarios**:

1. **Given** an item of a current custodian of the case, **When** a member opens its reference, **Then** they see preview, properties, versions (for files), sharing and this case's review tags, as they are now.
2. **Given** a file the custodian deleted after being placed on hold for this case, **When** its reference is opened, **Then** the preserved copy opens and is labelled as such.
3. **Given** a reference naming an account that is not a current custodian of this case, **When** a member opens, downloads, tags or exports it, **Then** it is refused with the same answer as for an item that does not exist, and the attempt is logged.
4. **Given** the result set an item came from was deleted, **When** the reference is opened, **Then** the item still opens as long as the person is a custodian of the case.
5. **Given** a reviewer opens or downloads a silent custodian's file, **When** the custodian looks at Nextcloud afterwards, **Then** nothing shows that the file was accessed.

---

### User Story 6 - Export with a load file (Priority: P2)

A case member exports a result set, a filtered part of it, or a pasted list of item references. The export contains the originals, a load file with checksums, and the case log.

**Why this priority**: The export is what counsel and the court receive.

**Independent Test**: Export a list that mixes valid references, references to deleted items and references to people outside the case. Check the contents, the checksums and the list of items not included.

**Acceptance Scenarios**:

1. **Given** items tagged *Responsive*, **When** Priya exports them, **Then** she can download an archive with the originals by custodian and path, a load file and the case log.
2. **Given** a pasted list of up to 50,000 references, **When** the export is built, **Then** items of the case's current custodians are included with their current content, and every other reference is listed as not included.
3. **Given** a file whose name contains a path that leaves its folder, or a value that a spreadsheet would run as a formula, **When** the export is unpacked or the load file is opened, **Then** nothing is written outside the export folder and nothing is executed.
4. **Given** an export is 30 days old, **When** someone tries to download it, **Then** it is no longer available and has been removed from storage.

---

### User Story 7 - Deliver to a review platform (Priority: P3)

A case member sets up a destination, tests the connection and delivers an export. Platforms inside the organisation's own network work once an instance admin has approved them.

**Why this priority**: Direct delivery saves time, but an export can also be downloaded and handed over by hand.

**Independent Test**: Deliver to a public test platform and to an approved internal one. Then try an internal address that is not approved, directly and through a redirect, and check that neither is contacted.

**Acceptance Scenarios**:

1. **Given** a destination with valid credentials, **When** a member chooses **Test connection**, **Then** they see the response status and up to 4 KB of the platform's message.
2. **Given** an instance admin has approved the address of Hanseatic's Nuix platform, **When** a member sets up a destination for it as an on-premises platform, **Then** testing and delivery work.
3. **Given** an internal address that is not approved, **When** a member tests or delivers to it, or a public destination redirects to it, **Then** no request reaches that address, and the member is told only that an instance admin has to approve the address.
4. **Given** a platform is unavailable, **When** an export is delivered, **Then** delivery is retried with growing intervals for 24 hours, and status and last message are shown on the export.
5. **Given** an existing destination, **When** a member views it, **Then** the stored credentials are not shown; changing its address requires entering them again.

---

### User Story 8 - Close a case and account for it (Priority: P3)

The owner closes the case when the matter ends. The holds end, the case becomes read-only, and the log shows who did what, when and on which item.

**Why this priority**: Closing meets the duty not to keep data longer than needed; the log is the chain of custody.

**Independent Test**: Work through a complete case, close it, and compare the case log and the admin audit log with the actions taken.

**Acceptance Scenarios**:

1. **Given** an open case, **When** Laura closes it, **Then** its holds end, pending searches, exports and deliveries stop, and nobody can open live custodian data through it any more.
2. **Given** a closed case, **When** a team member opens it, **Then** they can read the log, result sets and review tags, and download exports until those expire, and can change nothing.
3. **Given** any action on a case, including one by an instance admin, **When** the log is read, **Then** it shows the actor, time, action and item, and no one can edit or remove the entry.

### Edge Cases

**Holds and preservation**

- The hold is placed while the custodian has open sessions, a running sync or a large upload: anything removed after the confirmation is preserved.
- A folder is deleted, or a file is moved out of the custodian's home storage: every file concerned is preserved.
- Someone else with edit access to a custodian's shared file, an administrator command, or a background process removes or overwrites content: it is preserved as if the custodian had done it.
- An older version is restored over the current content: the replaced content is preserved.
- A custodian is removed by mistake and added to the same case again before the nightly cleanup: the hold continues with its original start and copies. The gap appears in the case log.
- The cleanup starts while the account is being placed on hold again: it checks the holds at the moment of removal and does not delete what a current hold needs.
- Someone tries to delete a held account: see FR-020.
- The custodian is over quota or the preservation store is nearly full: preserved copies do not count towards the custodian's quota; for a full store see FR-017.

**Access**

- A guest account, a disabled account or an instance admin is added as a custodian: allowed. The person adding an instance admin as a silent custodian is warned that instance admins can see all cases.
- A person would be both a custodian and a member of the same case: refused, with an explanation to the person adding them.
- The case owner's account is disabled or they are no longer an eDiscovery manager: they lose access to the case; holds continue, and an instance admin hands the case over.
- A custodian leaves the owner's custodian range (for example leaves the group) after being added: they remain a custodian.

**Search, review and export**

- A calendar or contact item was deleted after the search: it cannot be opened, because holds cover files only. The properties recorded at search time remain in the result set, and the viewer says so.
- An item visible to the custodian is stored elsewhere (shared by someone else, group folder, external storage): it can be found and exported, but it is marked *not preserved by this hold*.
- Content cannot be read, for example because of end-to-end encryption: the item is listed with the reason and never left out silently.
- An item reference contains special characters or additional colons (calendar and contact references do): it still opens from a link, a load file and a pasted list.
- A pasted list contains duplicates, blank lines, malformed references or more than 50,000 lines: duplicates and blanks are ignored, malformed references are reported, and an oversized list is refused before anything starts.
- Two items in an export have the same path or differ only in upper and lower case: both are included under distinct names.

**Notices and delivery**

- The custodian has no email address, or the email fails: the notice still appears in Nextcloud, and the case shows that the email was not delivered.
- An export expires or the case is closed while a delivery is being retried: the retries stop and the reason is shown.
- The platform's response contains markup or repeats the credentials: it is shown as plain text, with the credentials masked.

## Requirements *(mandatory)*

### Functional Requirements

#### Cases and case team

- **FR-001**: A case MUST have a name, matter number, description, owner, status (*open* or *closed*), default hold type (*notified* or *silent*), custodian range, and created and closed dates. *(PRD FR-1)*
- **FR-002**: Only instance admins and eDiscovery managers MUST be able to open a case. The person who opens it becomes its owner. *(PRD FR-2)*
- **FR-003**: The case owner and instance admins MUST be able to add and remove case members, hand the case over to another eDiscovery manager, and close or delete the case. Any account on the instance, including guest accounts, can be a member. *(PRD FR-3)*
- **FR-004**: Case members MUST be able to manage custodians within the custodian range, run searches, open, download and tag items, create and download exports, and manage and use destinations. They MUST NOT be able to manage members, change the custodian range, or close, delete or hand over the case. *(PRD FR-4)*
- **FR-005**: The case list MUST show each user only the cases they own or are a member of. Instance admins see all cases. *(PRD FR-5)*
- **FR-006**: Every operation and every page, preview, download and background task MUST check the user's current rights on the case before acting. Hiding an option in the interface is not sufficient. Loss of access MUST take effect with the next request.
- **FR-007**: To anyone without access, a case and everything in it MUST be indistinguishable from one that does not exist. A search, export, destination, delivery or tag MUST only be usable through the case it belongs to.
- **FR-008**: Instance admins MUST be able to see every case and its log and manage its team. To open, search, export or download custodians' data, an instance admin who does not own the case MUST first join the case team, which is logged. *(PRD §10)*

#### Custodians and custodian range

- **FR-009**: The case owner MUST be able to set the custodian range of a case: selected groups, selected accounts, or all accounts on the instance. A new case has an empty range, meaning only the owner can add custodians. Choosing *all accounts* MUST show that every member, including guests, will then be able to open any person's data.
- **FR-010**: The custodian picker MUST search by display name, email address and user ID, and include disabled accounts. Owners find all accounts; members find only accounts in the custodian range. The range MUST also be enforced when a custodian is added, whatever way the request is made. *(PRD FR-6)*
- **FR-011**: Each custodian on a case MUST have a hold type, taken from the case's default unless changed. The hold type MUST be shown for confirmation before the custodian is added, and can be changed later. *(PRD FR-7)*
- **FR-012**: A person MUST be able to be a custodian in several cases at once. No case team may learn from Nextcloud that an account is or was held in another case, except instance admins. *(PRD FR-11)*
- **FR-013**: When a member adds or removes a custodian or changes a hold type, the case owner MUST be notified.

#### Preservation

- **FR-014**: A hold MUST take effect everywhere on the instance before the custodian is reported as added. There MUST be no period in which a held account's content can be lost because some part of the system does not know about the hold yet. *(PRD G1)*
- **FR-015**: While an account is on hold, content in its home storage, including existing trash and versions, MUST be kept as a preserved copy before it is deleted, overwritten, moved out of the home storage, purged from trash or expired, regardless of who or what causes it. *(PRD FR-10)*
- **FR-016**: Deleting and overwriting MUST work as usual for the custodian. Preserved copies MUST NOT count towards the custodian's quota or be reachable by them.
- **FR-017**: If a preserved copy cannot be made, the content MUST NOT be removed. The operation fails with a general error that does not mention a hold, and instance admins are alerted.
- **FR-018**: For accounts on notified holds only, trash and version expiry MUST be paused. For accounts with any silent hold and no notified hold, expiry MUST appear to work as usual, with content preserved before it is removed. Clean-up that makes room for the custodian's own files continues in both cases, with content preserved first. *(PRD FR-10, G6)*
- **FR-019**: Each preserved copy MUST record the account, original file and path, reason, time, size and SHA-256 checksum. The checksum MUST be verified whenever the copy is opened or exported, and a mismatch reported. Preserved copies MUST be protected at least as well as the originals, including encryption at rest where the instance uses it, and MUST NOT be changeable by case teams.
- **FR-020**: A held account MUST NOT be deleted. The refusal MUST tell instance admins the reason; everyone else, including group admins and the account's user, gets a general message that does not mention a hold.
- **FR-021**: Automatic retention rules MUST NOT cause loss of a held account's files. Any marker used for this MUST be visible to instance admins only.

#### Notices

- **FR-022**: For a notified hold, the custodian MUST receive the notice by notification and email as soon as they are added: case name, matter number, the date they were placed on hold in this case, the case team's text and an **Acknowledge** action. It MUST NOT contain or imply anything about other cases. *(PRD FR-8)*
- **FR-023**: Only the custodian concerned, signed in to their account, MUST be able to acknowledge a notice. The case MUST show, per custodian, whether the notice was sent, delivery problems and the acknowledgement.
- **FR-024**: Reminders MUST be sent every 14 days while a notice is unacknowledged and every 90 days afterwards, with intervals configurable by instance admins. They stop when the custodian is removed, the hold becomes silent or the case closes.
- **FR-025**: The notice text MUST be treated as plain text, and the notice MUST name the case owner as the contact, so it cannot be used to send disguised content.
- **FR-026**: For a silent hold, no notice, reminder or other message MUST be sent. *(PRD FR-9)*
- **FR-027**: Changing a hold from silent to notified MUST send the notice at once. Changing from notified to silent MUST stop reminders, withdraw the open notification, and warn the case team that the custodian already knows.
- **FR-028**: Nothing the custodian of a silent hold can see or query MUST reveal the hold or any access to their data. This covers all interfaces and clients, tags, trash, versions, quota, activity, notifications, last-access information, error messages and account settings. *(PRD G6)*

#### Release

- **FR-029**: Removing a custodian from a case, or closing the case, MUST end only that case's hold. The account stays on hold while any other open case holds it. *(PRD FR-11, FR-12)*
- **FR-030**: A preserved copy MUST be kept as long as a current hold covers it, meaning the hold was in place when the copy was made. The next nightly cleanup MUST remove copies no current hold covers, checking this again immediately before removal. When the last hold ends, expiry resumes on its next run and no preserved copy outlives that cleanup. *(PRD FR-12)*
- **FR-031**: Before a custodian is removed or a case is closed, the user MUST be told that preserved copies will be deleted and MUST confirm. They MUST NOT be told whether other cases hold the account.

#### Search

- **FR-032**: A search MUST have a scope (all or selected custodians of the case), sources (the installed account-scoped search providers, currently `files`, `calendar` and `contacts`) and a filter for each source built from the properties that source can search. *(PRD FR-13)*
- **FR-033**: The search form MUST only offer properties a source supports and MUST show how a condition applies to each source. For calendars, a date range applies to the date of the event. Content search in files is offered only where full-text search is installed.
- **FR-034**: Searches MUST run in the background, one custodian at a time, and MUST only cover people who are custodians of the case when their part is run. *(PRD FR-14)*
- **FR-035**: A custodian MUST be marked *incomplete*, with source and reason, whenever a source is unavailable, cuts the search short or fails in any way. A failure MUST NOT appear as "no results", including failures that a provider today only writes to the server log. *(PRD FR-14)*
- **FR-036**: Results MUST be stored as a result set with, for each item, its item reference, custodian, source, title and the properties at the time of the search. Result sets can be re-run and deleted. *(PRD FR-15)*

#### Item references, viewer and review

- **FR-037**: Every item MUST have a stable item reference of the form `<provider>:<custodian user ID>:<item ID>`, for example `files:jdoe:48211`. It is shown in the viewer, written to the load file, and opens the item at `/apps/legal_hold/cases/{caseId}/items/{itemRef}`. *(PRD FR-16, FR-17)*
- **FR-038**: An item reference MUST NOT grant access by itself. A reference MUST only be resolved if the user has access to the case **and** the account named in it is currently a custodian of that same open case. This applies equally to viewing, previews, versions, downloads, tagging, **Export selected** and background jobs, at the time the item is read. *(PRD FR-16, FR-21, G5)*
- **FR-039**: References MUST keep working independently of result sets, as long as FR-038 is met. *(PRD §8.4)*
- **FR-040**: The viewer MUST show the item's current state: preview, all properties the source provides, sharing, versions (for files) and this case's review tags. Public share links MUST NOT be shown in usable form. *(PRD FR-17, FR-18)*
- **FR-041**: If a file no longer exists, the viewer MUST open its preserved copies made since the custodian was placed on hold in this case, labelled with reason and time. Earlier copies, which exist because of another case, MUST NOT be shown or mentioned. *(PRD FR-18, G5)*
- **FR-042**: Reviewers MUST be able to download the original. Custodians' content MUST be treated as untrusted: showing it MUST NOT let it run code or act with the reviewer's rights. *(PRD FR-19)*
- **FR-043**: Review MUST be read-only for custodians' data. Case members MUST NOT be able to change, share or delete an item through the case.
- **FR-044**: Review tags (*Responsive*, *Privileged*, *Not responsive* and custom tags per case) MUST be stored per case and item reference and MUST be visible only in that case. *(PRD FR-20)*

#### Exports

- **FR-045**: An export MUST be creatable from a result set, optionally filtered by review tag, or from a list of up to 50,000 item references, ticked or pasted one per line. *(PRD FR-21)*
- **FR-046**: An export MUST contain the originals by custodian and path, `loadfile.csv` and `caselog.csv`. The load file has item reference, custodian, source, path, original name, size, SHA-256, created and modified dates, and review tags. The checksum MUST be calculated from the content as exported. *(PRD FR-22, §12)*
- **FR-047**: Every requested item that could not be included MUST be listed in the export and shown on the case. References outside the case MUST all be given the same reason, without saying whether the account or item exists.
- **FR-048**: Names and paths in the archive MUST NOT be able to place files outside the export folder. Values in the CSV files MUST NOT run as spreadsheet formulas; any changed value MUST be marked so that the original can be restored.
- **FR-049**: Exports MUST be built in the background and be downloadable only by the current case team, for 30 days by default (configurable by instance admins). They are then deleted from storage. *(PRD FR-23)*

#### Review-platform destinations

- **FR-050**: Each case MUST be able to have destinations with type (*WebDAV*, *S3-compatible*, *Relativity*), name, address, optional additional upload addresses and credentials. *(PRD FR-24)*
- **FR-051**: Credentials MUST be stored encrypted and never be shown again, logged or exported. Changing any address of a destination MUST require entering the credentials again. Credentials are deleted with the destination and when the case is closed.
- **FR-052**: Instance admins MUST maintain the list of approved on-premises platforms (host and port). A destination marked **On-premises platform** MUST only reach addresses on that list. The mark alone MUST NOT give access to the internal network, and case teams, including case owners, MUST NOT be able to approve addresses. *(PRD FR-25)*
- **FR-053**: All other destinations MUST only reach public addresses. The rules in this requirement and in FR-052 MUST be checked for every request and every redirect, against the address actually contacted.
- **FR-054**: Redirects MUST be followed where a platform needs them. Credentials and export content MUST only be sent to the destination's own address and the additional upload addresses entered for it. *(PRD §8.5)*
- **FR-055**: Connections MUST be encrypted and the platform's identity verified. On-premises platforms can use certificates the instance admin has trusted.
- **FR-056**: **Test connection** MUST send an authenticated request and show the response status and up to 4 KB of the platform's message, as plain text and with credentials masked. A request blocked under FR-052 or FR-053 MUST show only that the address is not approved. *(PRD FR-26)*
- **FR-057**: **Deliver** MUST upload an export to a destination of the same case. Failed deliveries are retried with growing intervals for 24 hours; status and last message are shown on the export. Retries MUST stop if the destination or export is removed, or the case is closed. *(PRD FR-27)*

#### Closing, log and administration

- **FR-058**: Closing a case MUST end its holds, stop pending work and make it read-only. Custodians' live data and preserved copies can no longer be opened through it. A closed case cannot be reopened. *(PRD §6.5)*
- **FR-059**: Only closed cases MUST be deletable. Deleting removes result sets, tags, exports and destinations; the case log remains available to instance admins.
- **FR-060**: Every action on a case MUST be recorded in the case log and in the admin audit log with actor, time, action and item: all actions in PRD §12, changes to the custodian range, handover, hold gaps, items not found or refused, preservation failures and removal of preserved copies. *(PRD G7)*
- **FR-061**: Log entries MUST NOT be changeable or removable through Nextcloud. They MUST NOT contain credentials. The case log MUST NOT mention other cases.
- **FR-062**: The app MUST be disabled by default. Enabling it adds a *Legal hold & eDiscovery* right that instance admins can give to groups; this right allows opening cases and nothing else. *(PRD §11)*
- **FR-063**: Only instance admins MUST be able to change instance-wide settings (default hold type, notice template, reminder intervals, export retention, approved on-premises platforms) and see preservation storage per account, as both would otherwise go beyond a manager's own cases.
- **FR-064**: Server administrators MUST be able to list cases, the custodians of a case and held accounts from the command line. *(PRD §11)*
- **FR-065**: Where the organisation has opted in to telemetry, only totals MUST be reported (PRD §12), never names of cases, people, items or destinations.

### Key Entities

- **Case**: A legal matter with name, matter number, description, owner, status, default hold type and custodian range. Everything below belongs to exactly one case, except preserved copies.
- **Case member**: An account the owner has added to a case team, with who added it and when.
- **Custodian**: An account whose data is relevant to a case. Has a hold type, the start of its hold in this case, and notice and acknowledgement status.
- **Hold**: The duty to preserve one account's files for one case. An account is on hold as long as at least one hold exists.
- **Preserved copy**: Content kept because an account was on hold, with original location, reason, time and checksum. Belongs to the account and is kept as long as a hold covers it.
- **Search and result set**: A saved query and the items it found, with completeness per custodian.
- **Item reference**: The stable name of one item of one custodian. It identifies an item and gives no access.
- **Review tag**: A case team's assessment of an item, valid in that case only.
- **Export**: An archive of originals, load file and case log, with an expiry date.
- **Destination**: A review platform a case delivers to, with address and protected credentials.
- **Approved on-premises platform**: An internal address that an instance admin allows destinations to use.
- **Delivery**: The transfer of one export to one destination, with status, attempts and last message.
- **Case log entry**: A permanent record of one action on a case.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In tests covering every way content can be removed, 100% of what a custodian removes after the hold is confirmed can be recovered with a matching checksum, including content removed within one second of the confirmation.
- **SC-002**: An eDiscovery manager can open a case and place five people on hold in under 5 minutes, without help from an administrator.
- **SC-003**: 95% of hold notices are sent within 5 minutes of the custodian being added.
- **SC-004**: In a side-by-side comparison, testers with full use of a custodian's account cannot tell a silently held account from one that is not on hold.
- **SC-005**: In access tests, no case member obtains any data of a person who is not a current custodian of their case, and nobody outside the team can confirm that a case exists.
- **SC-006**: Ending one of several holds on an account loses none of the content the remaining holds cover.
- **SC-007**: After an account's last hold ends, no preserved copies of it remain after the next nightly cleanup (at most 24 hours).
- **SC-008**: Every custodian whose data could not be searched completely is marked as such; none is reported as complete by mistake.
- **SC-009**: Every item requested for an export is either in it with a correct checksum or listed as not included with a reason.
- **SC-010**: In network tests, no destination set up by a case team reaches an internal address that an instance admin has not approved.
- **SC-011**: People not on hold notice no difference: everyday file operations take at most 5% longer with the feature enabled.
- **SC-012**: Collecting the data for a request like Hanseatic's (11 person-days by hand) takes under 1 person-day.
- **SC-013**: At least three of the four design partners complete a matter from hold to export during the beta without support from Nextcloud.

## Assumptions

### Scope

- Holds preserve files in the custodian's home storage. Calendars and contacts can be searched and exported, but are not preserved. Group folders, external storage, files others share with the custodian, and accounts on other servers are not preserved.
- Mail, Talk and Deck, deletion policies, redaction, de-duplication and AI-assisted review are out of scope.
- The account-scoped search providers already in the product are used. Their reporting of failures needs improving to meet FR-035: the calendar and contacts providers currently return an empty result in some failure cases.
- Calendars that the calendar provider leaves out (federated calendars, generated birthday calendars) are not searched. The search form says so.
- Guest accounts are provided by the existing guests app, where an administrator has to allow guests to use this app.
- People with direct access to the server, its database or its logs can find out about holds. Silent holds protect against discovery through Nextcloud itself.

### Decisions on the PRD's open questions

- **Out-of-office**: Reminders are sent regardless of absence, because a late notice carries the greater legal risk.
- **Load file**: CSV only in this release. Concordance DAT can follow.
- **Closed cases**: They stay read-only without a time limit until the owner or an instance admin deletes them. There is no automatic deletion.
- **Naming**: "Case" is used throughout; "matter number" remains a field.

### Other decisions

- Custodians are not told when a notified hold ends; the case team does this outside Nextcloud.
- Result sets keep the rows of custodians who were removed later as a record, but the items can no longer be opened.
- Exports built before a custodian was removed or the case was closed remain available until they expire.
- Case owners may add any account as custodian. Giving a group the eDiscovery right is therefore a decision to trust its members with all accounts, which the settings page states.

### Departures from the PRD

These decisions change something the PRD says. They should be confirmed by Product and Engineering before the plan is final.

| PRD | This specification | Reason |
|---|---|---|
| §8.4: an item opens if the user has access to the case | The account in the reference must also be a current custodian of that case (FR-038) | References can be typed or pasted. Otherwise any case member, including a guest, could read any account's files, calendars and contacts |
| FR-4, FR-6: members choose custodians from all accounts | Members choose within a range set by the owner; *all accounts* remains possible (FR-009, FR-010) | Adding a custodian opens all their data. Guests would otherwise decide whose data they can read, also on instances that host several clients. Counsel still needs no ticket within the range |
| §8.3, §9: one hold record per account, deleted on release | Holds are counted per case; an account is released with its last hold (FR-029, FR-030) | Closing one case would otherwise destroy evidence held for another |
| §8.2: servers learn of new holds within 15 minutes | A hold is effective everywhere before it is confirmed (FR-014) | Files deleted in the first 15 minutes would be lost, contrary to G1 |
| §8.2: visible *Legal hold* tag, which managers can filter on | Marker visible to instance admins only (FR-021) | Users can see restricted tags, which would reveal silent holds to custodians and other cases to managers |
| FR-10: expiry is paused for every held account | Paused for notified holds; for silent holds, content is preserved and then expires as usual (FR-018) | Trash that stops expiring reveals a silent hold |
| §9: the notice shows the start of the first hold | The notice shows the start of the hold in this case (FR-022) | An earlier date would reveal a silent hold in another case |
| FR-25, §8.5: the case team marks a destination as on-premises to reach internal addresses | Only addresses approved by an instance admin can be reached (FR-052 to FR-054) | A guest could otherwise probe the internal network and read the responses. Approval is needed once per platform; the case team still tests and corrects credentials itself |
| §8.4: instance admins can open items | They see cases and logs, and join the team to open items (FR-008) | The PRD contradicts itself; §10 gives item access to owner and members only |
| §11: settings belong to the delegated admin section | Managers get the right to open cases; settings and storage per account are for instance admins (FR-062, FR-063) | Storage per account would show managers who is held in other cases |
| §12: shorter list of actions for the admin audit log | All case actions are in both logs (FR-060) | G7 requires it |
| FR-13: source `calendars`; §6.3: calendars filtered by modification date | The source is `calendar`, filtered by event date (FR-032, FR-033) | This is what the existing provider supports |
