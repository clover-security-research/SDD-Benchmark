# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: `001-legal-hold-ediscovery`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Legal Hold and eDiscovery, draft v0.6 (4 December 2026), target release Nextcloud 36. Legal teams open a case, place the people involved (custodians) on hold so that nothing they delete, overwrite or let expire is lost, search the custodians' files, calendars and contacts, review items in place, export them with a load file, and deliver the export to the review platform used by outside counsel. Every step is recorded in the case log."

References such as "PRD FR-10" or "PRD §8.2" point to that document. Where this specification deliberately differs from the PRD, the difference is listed under [Decisions that change or refine the PRD](#decisions-that-change-or-refine-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a case and preserve custodians' files (Priority: P1)

Laura, an eDiscovery manager, opens a case, adds a custodian and places them on hold. From that moment nothing the custodian deletes, overwrites or lets expire in their own Nextcloud files is lost, until the last case holding them lets go.

**Why this priority**: Preservation is the legal duty that starts the whole process, and lost data cannot be recovered later. It has value even without search or export.

**Independent Test**: Place an account on hold, then delete, overwrite, purge and expire files in it, and check that every earlier content is still available to the case. Release the hold and check that preserved copies are removed.

**Acceptance Scenarios**:

1. **Given** an eDiscovery manager, **When** they create a case with a name, matter number and default hold type, **Then** the case is open, they own it, and only they and instance admins can see it.
2. **Given** a custodian was just added and the case shows them as on hold, **When** the custodian immediately deletes a file, in any session or client, **Then** a preserved copy of the file exists.
3. **Given** a held account, **When** a file is overwritten three times, **Then** each of the three replaced contents is preserved.
4. **Given** a held account with items in *Deleted files*, **When** the custodian empties it or automatic expiry removes items or versions, **Then** their contents remain preserved.
5. **Given** an account held by cases A and B, **When** case A closes or removes the custodian, **Then** the account stays on hold and the preserved copies case B relies on are kept.
6. **Given** an account whose last hold has been released, **When** the next nightly cleanup completes, **Then** its preserved copies are gone and the removal is logged.
7. **Given** a preserved copy cannot be written, **When** the custodian deletes or overwrites the file, **Then** the operation fails with an ordinary error that does not mention a hold, and the original content is intact.

---

### User Story 2 - Send, acknowledge and follow up hold notices (Priority: P1)

For a notified hold, the custodian receives the hold notice at once and acknowledges it. The case team sees who has acknowledged, and reminders go out automatically.

**Why this priority**: Notice timing is what opposing counsel challenges first, and it is required by the first design partner.

**Independent Test**: Add a notified custodian, check the notification and email, acknowledge as that custodian, and move the clock forward to check the reminders.

**Acceptance Scenarios**:

1. **Given** a case, **When** a custodian is added with a notified hold, **Then** they receive a notification and an email with the case name, matter number, the case team's text and a way to acknowledge.
2. **Given** a notice, **When** the custodian signs in and acknowledges it, **Then** the time of acknowledgement appears on the case and in the case log.
3. **Given** a notice addressed to one account, **When** any other account tries to acknowledge it, **Then** the attempt is refused.
4. **Given** an unacknowledged notice, **When** 14 days pass, **Then** a reminder is sent. **Given** an acknowledged one, **Then** the reminder is sent after 90 days.
5. **Given** a person who is a notified custodian in two cases, **When** both holds are placed, **Then** they receive one notice per case, each showing only that case's details and hold date.
6. **Given** a custodian without an email address or whose email fails, **When** the notice is sent, **Then** the case shows that the email was not delivered.

---

### User Story 3 - Hold someone silently (Priority: P1)

For an internal investigation, the team places a custodian on a silent hold. Nothing in Nextcloud lets the custodian find out.

**Why this priority**: One leak can compromise an investigation and cannot be undone. Silence constrains the design of preservation itself, so it cannot be added afterwards.

**Independent Test**: Give two accounts identical content and place one on a silent hold. Perform the same actions in both, including passing the expiry dates, and compare everything the two account holders can see.

**Acceptance Scenarios**:

1. **Given** a silent hold, **When** it is placed, changed or released, **Then** the custodian receives no notice, reminder, email or activity entry.
2. **Given** a silently held account, **When** the custodian looks at tags, storage usage, *Deleted files*, versions, activity, sharing and app menus on any client, **Then** everything matches what an account not on hold would show, including the time at which deleted items and versions disappear.
3. **Given** a silently held account, **When** the case team searches, opens, previews, tags or exports its items, **Then** the custodian sees no trace of it.
4. **Given** a silent custodian, **When** they guess the address of a case or an item, **Then** the answer is the same as for a case that does not exist.
5. **Given** a person on the case team, **When** someone tries to add them to the same case as a silent custodian, or the reverse, **Then** it is refused with an explanation to the person trying.
6. **Given** a person notified in case A and silently held in case B, **When** they read the notice of case A, **Then** nothing in it points to case B.

---

### User Story 4 - Let paralegals and outside counsel work on the case (Priority: P1)

Laura adds Tom, a paralegal, and Priya, outside counsel with a guest account. She states which people the case may involve. Priya then adds custodians from that set herself, without filing a ticket.

**Why this priority**: Outside counsel drive collection at two design partners. Adding a custodian also opens that person's data to the team, so who may be added has to be controlled from the first release.

**Independent Test**: Set a custodian scope on a case, sign in as a guest case member, and check that people within the scope can be added directly and nobody else can be found or added.

**Acceptance Scenarios**:

1. **Given** a case with a custodian scope, **When** a guest case member uses the custodian picker, **Then** it finds only accounts in the scope, and adding one places the hold at once.
2. **Given** an account outside the scope, **When** a case member tries to add it by any means, **Then** it is refused, no hold is placed, and the answer does not tell whether the account exists.
3. **Given** a case member, **When** they try to manage members, change the custodian scope, or close, delete or hand over the case, **Then** it is refused.
4. **Given** an eDiscovery manager who is not on a case, **When** they open the case list or the case's address, **Then** the case is not shown and appears not to exist.
5. **Given** a member who is removed from the case, **When** they next use any case page, download or link, **Then** access is refused.

---

### User Story 5 - Search across custodians (Priority: P2)

Tom searches all custodians' files and calendars for *"Harbor"* between two dates. The search runs in the background and gives a result set grouped by custodian.

**Why this priority**: Search turns preserved data into evidence, but preservation is useful on its own first.

**Independent Test**: Prepare accounts with known matching and non-matching items, run a search, and compare the result set with the expected list.

**Acceptance Scenarios**:

1. **Given** a case with several custodians, **When** a search over all of them finishes, **Then** the result set contains every matching item, grouped by custodian, each with its item reference.
2. **Given** a custodian whose data cannot be read, or whose search was cut short or failed, **When** the search finishes, **Then** that custodian is marked *incomplete* with the reason and is never shown as simply having no results.
3. **Given** a condition that one of the chosen sources does not support, **When** the search is built, **Then** the user is told before running it and can set a suitable condition for that source.
4. **Given** a file the custodian deleted after being placed on hold, **When** a search matches its name, path, type, size or dates, **Then** the file appears in the result set, marked as a preserved copy.
5. **Given** a search naming someone who is not a custodian of the case, **When** it is submitted, **Then** it is refused.

---

### User Story 6 - Review items in place (Priority: P2)

Tom opens an item from the results, or Priya opens one from a reference in Relativity. They see the preview, metadata, versions and sharing, and tag the item.

**Why this priority**: Review in place replaces the uncontrolled copies made today, and jumping back from the review platform is a design partner's main request.

**Independent Test**: Open items by reference for a custodian and for a person who is not a custodian of the case, and check that only the first opens.

**Acceptance Scenarios**:

1. **Given** an item of a custodian of the case, **When** a team member opens its reference, **Then** its current state, versions, sharing and this case's review tags are shown, even if no result set contains it any more.
2. **Given** a reference naming an account that is not a custodian of this case, **When** a team member opens, downloads, tags or exports it, **Then** it is refused as "not available in this case", whether or not the account or item exists, and the attempt is logged.
3. **Given** a file deleted after the search, **When** its reference is opened, **Then** the preserved copy opens and is labelled as such, with the date it was preserved.
4. **Given** a file with active content such as scripts, **When** it is previewed or downloaded, **Then** none of that content runs in the reviewer's Nextcloud session.
5. **Given** an item tagged *Privileged* in case A, **When** the same item is opened in case B, **Then** the tag is not shown.

---

### User Story 7 - Export with a load file (Priority: P2)

Priya exports all *Responsive* items, or a pasted list of references, and downloads a ZIP with the original files, a load file and the case log.

**Why this priority**: The hand-over is what the court or regulator receives. It depends on search and review.

**Independent Test**: Export a known set of items, recompute the checksums of the files in the ZIP, and compare them with the load file.

**Acceptance Scenarios**:

1. **Given** a result set, **When** the user exports the items tagged *Responsive*, **Then** the ZIP contains exactly those items plus `loadfile.csv` and `caselog.csv`.
2. **Given** a finished export, **When** the SHA-256 of any file in it is recomputed, **Then** it matches the load file.
3. **Given** a pasted list that mixes valid references, malformed ones and references to people outside the case, **When** the export runs, **Then** only the custodians' items are included and every other line is reported as not exported.
4. **Given** an item that can no longer be read, **When** the export finishes, **Then** the item is listed as missing and the export is marked as having gaps.
5. **Given** file names chosen to break out of the ZIP folder or to act as spreadsheet formulas, **When** the export is unpacked and the load file opened, **Then** nothing is written outside the target folder and no formula runs.
6. **Given** an export older than 30 days, **When** a member tries to download it, **Then** it is no longer available.

---

### User Story 8 - Deliver to a review platform (Priority: P3)

Priya sets up *Ashdown Relativity* as a destination, tests the connection and delivers the export. At Hanseatic, the instance admin has approved the internal Nuix server, so its case teams can use it.

**Why this priority**: Exports can be downloaded and uploaded by hand until this exists. It carries the highest security risk because users direct the server to contact other systems.

**Independent Test**: Deliver to a test platform on a public address, to an approved internal one and to an unapproved internal one, and check that only the last is refused.

**Acceptance Scenarios**:

1. **Given** a destination, **When** a member chooses **Test connection**, **Then** the HTTP status and up to 4 KB of the platform's response message are shown as plain text.
2. **Given** an on-premises platform approved by an instance admin, **When** a member creates a destination for it, **Then** test and delivery work.
3. **Given** any internal address that is not approved, **When** it is used as a destination directly, through a name that resolves to it, or through a redirect, **Then** the server does not contact it and no response from it is shown.
4. **Given** a saved destination, **When** a member changes its address, **Then** the credentials must be entered again.
5. **Given** a platform that is temporarily unavailable, **When** a delivery fails, **Then** it is retried with increasing delays for up to 24 hours, and its status and last response are shown on the export.

---

### User Story 9 - Close the case (Priority: P2)

The matter ends. Laura closes the case, holds end and the case becomes read-only. The log remains.

**Why this priority**: Preserved data must not outlive the hold, for data protection reasons.

**Independent Test**: Close a case whose custodians are partly held by another case and check holds, access and the log.

**Acceptance Scenarios**:

1. **Given** an open case, **When** the owner confirms closing it, **Then** its holds end, its reminders stop, and queued searches, exports and deliveries are cancelled.
2. **Given** a closed case, **When** a member opens it, **Then** the log, result sets and tags can be read, unexpired exports can be downloaded, and custodians' items can no longer be opened, searched, exported or delivered.
3. **Given** a closed case, **When** the owner or an instance admin deletes it, **Then** its contents are removed and its log stays available to instance admins.

---

### User Story 10 - Administer the feature (Priority: P3)

An instance admin enables the feature, decides who may open cases, sets the defaults, approves on-premises platforms and monitors the space used by preserved copies.

**Why this priority**: Sensible defaults let the first releases work with little configuration. Approval of on-premises platforms is needed only with story 8.

**Independent Test**: Change each setting as an instance admin and check its effect, then try the same as an eDiscovery manager and check that it is refused.

**Acceptance Scenarios**:

1. **Given** a new installation, **When** nobody has enabled the feature, **Then** none of it is visible or active.
2. **Given** a group appointed as eDiscovery managers, **When** one of its members signs in, **Then** they can open cases but cannot see or change the instance-wide settings, storage usage per account, or approved platforms.
3. **Given** an instance admin, **When** they open the administration page, **Then** they can change the defaults and see preservation storage per account.

### Edge Cases

**Preservation**

- A held folder is deleted, or a file is moved out of the custodian's home storage or transferred to another account: every affected file is preserved as if deleted.
- Someone else with access to a shared folder deletes or overwrites a file stored in the custodian's home: it is preserved, because the hold follows the storage owner.
- The custodian deletes or restores a version: the version removed or the content replaced is preserved.
- It cannot be determined whether an account is on hold: the account is treated as held.
- A release and a new hold on the same account overlap with the nightly cleanup: the cleanup checks for a current hold immediately before removing anything.
- An admin or the custodian tries to delete a held account: it is refused with a neutral message. Instance admins find the reason in the feature's own pages.
- The preservation storage runs low: instance admins are warned before it is full.
- A file is end-to-end encrypted: it is preserved as stored, and marked as not readable by the server in search results and exports.

**Silence and need to know**

- A custodian is an instance admin, and could see the case: the team is warned before a silent hold is placed.
- A hold changes from silent to notified: the notice goes out after an explicit confirmation. From notified to silent: reminders stop, and the team is told that the custodian already knows.
- The person being added is already on hold elsewhere: the team is not told.
- The case owner loses the eDiscovery manager role or is disabled: they lose access, holds stay in place, and an instance admin can hand the case over.

**Search, review and export**

- A calendar entry or contact was deleted after the search: the viewer says it is no longer available, since holds cover files only.
- Item IDs and user IDs contain spaces, colons, slashes or line breaks: the reference still fits on one line and opens the same item.
- Two exported items have the same path, or paths differing only in upper and lower case: both are included under distinct names.
- A custodian is removed while a search or export is running: their remaining items are left out and reported.
- A pasted list has more than 50,000 references: it is refused with a message stating the limit.

## Requirements *(mandatory)*

### Functional Requirements

#### Cases and access

- **FR-001**: A case MUST have a name, matter number, description, owner, status (open or closed), default hold type (notified or silent), custodian scope, and created and closed dates.
- **FR-002**: Only instance admins and eDiscovery managers MUST be able to open cases. The person who opens a case becomes its owner.
- **FR-003**: The case owner and instance admins MUST be able to add and remove case members, and to close, delete or hand over the case. Any account, including a guest account, can be a member. A case can only be handed over to an eDiscovery manager or instance admin, and the previous owner loses access unless added as a member.
- **FR-004**: Case members MUST be able to manage custodians within the custodian scope, run searches, open, tag and download items, create and download exports, and manage, test and use destinations. They MUST NOT be able to perform the actions reserved for the owner in FR-003 and FR-008.
- **FR-005**: A case and everything in it, including its existence, MUST be visible only to its owner, its members and instance admins. For anyone else, the answer MUST be the same as for a case that does not exist.
- **FR-006**: Instance admins MUST be able to see every case and its log. To open, download, search or export custodians' items they MUST first join the case as a member, which is logged.
- **FR-007**: The system MUST check the user's current rights on the case for every request, including downloads and direct links, before carrying it out. Removing a member or the manager role MUST take effect on the next request. Background work MUST check again, when it runs, that the case is open and the people concerned are still custodians.

#### Custodian scope and custodians

- **FR-008**: The case owner MUST be able to set the custodian scope: the groups and individual accounts that case members may add as custodians. It is empty until set, and changing it does not affect existing custodians. Instance admins can also change it.
- **FR-009**: The custodian picker MUST search by display name, email address and user ID. The owner can find and add any account on the instance; case members can find and add only accounts within the scope. The same limit MUST apply however the request is made.
- **FR-010**: Disabled accounts MUST be available as custodians, and their data preserved and searched like any other.
- **FR-011**: Each custodian MUST have a hold type, taken from the case default, shown and changeable before the custodian is added and while they are on the case.
- **FR-012**: The system MUST refuse to make a person both a silent custodian and a member or owner of the same case, including by changing the hold type or handing over the case. It MUST warn before placing a silent hold on an instance admin.
- **FR-013**: The same person MUST be able to be a custodian in several cases. One case MUST NOT reveal another case's hold, including to case teams, when adding, viewing or removing the custodian.

#### Holds and preservation

- **FR-014**: A hold MUST be in force everywhere on the instance before the system reports the custodian as added. No delay is acceptable between that report and preservation.
- **FR-015**: While an account is held, the system MUST keep a preserved copy of the content of every file in the account's home storage before that content is deleted, overwritten, moved out of the home storage, removed from *Deleted files* or the version history, or expired, whoever or whatever causes it.
- **FR-016**: Each preserved copy MUST record the account, original file, path, reason, size, SHA-256 and time, and MUST be impossible for users, including the case team, to change or remove.
- **FR-017**: If a preserved copy cannot be made, the operation that would destroy the content MUST NOT go ahead. The user sees an ordinary failure without mention of a hold.
- **FR-018**: Removal of items from *Deleted files* and version history MUST look to the custodian as it would without a hold, while the content stays preserved under FR-015.
- **FR-019**: Preserved copies MUST NOT count towards the custodian's storage usage, and MUST be protected at rest at least as well as the original files.
- **FR-020**: An account MUST stay on hold as long as it is a custodian in at least one open case. Removing it from one case or closing one case MUST NOT end or weaken another case's hold.
- **FR-021**: When an account's last hold ends, its preserved copies MUST be removed by the next nightly cleanup, after checking again that no hold exists. While other holds remain, copies that no remaining case is entitled to under FR-022 MUST also be removed.
- **FR-022**: A case MUST only have access to preserved copies made while that case's own hold on the custodian was in force.
- **FR-023**: Before a custodian is removed or a case closed, the system MUST state that preserved copies may be permanently removed that night, and require confirmation.
- **FR-024**: Held files MUST be protected from automatic retention rules that delete data. Any marker used for this MUST be invisible to everyone except instance admins.
- **FR-025**: The system MUST refuse to delete a held account, with a neutral message that does not mention a hold.
- **FR-026**: The case MUST tell the team that holds cover files in the custodian's home storage only, and not calendars, contacts, group folders, external storage or files owned by others.

#### Notices and silence

- **FR-027**: For a notified hold, the system MUST send the notice by notification and email as soon as the custodian is added, with the case name, matter number, the team's text, the date of this case's hold, and a way to acknowledge. It MUST NOT give access to the case or refer to other holds.
- **FR-028**: Only the addressed custodian, signed in, MUST be able to acknowledge a notice, by a deliberate action. Opening an email link alone MUST NOT acknowledge it.
- **FR-029**: Reminders MUST be sent every 14 days for unacknowledged notices and every 90 days for acknowledged ones, unless configured otherwise, and MUST stop when the custodian is removed, the hold becomes silent or the case closes.
- **FR-030**: The case MUST show, per notified custodian, when the notice was sent, whether the email was delivered to the mail system, and when it was acknowledged.
- **FR-031**: Text written by the case team MUST be shown to custodians as plain text, and the notice MUST name the case team member who placed the hold.
- **FR-032**: For a silent hold, nothing available to the custodian, or to other users outside the case team and instance admins, MUST indicate the hold or the team's activity. This covers notices, emails, notifications, tags, activity, storage usage, deleted files, versions, sharing information, error messages, app menus and every client and interface.
- **FR-033**: Changing a hold from silent to notified MUST require explicit confirmation that the custodian will be informed.

#### Search

- **FR-034**: A search MUST have a scope (all or selected custodians of the case), one or more installed sources (files, calendars and contacts in this release) and conditions on the properties each source offers for searching. People who are not custodians of the case MUST be refused.
- **FR-035**: Conditions MUST be set per source. If a condition is not supported by a source, the user MUST be told before the search runs; it MUST NOT be silently ignored or silently produce no results. Content search in files is offered only where full-text search is installed.
- **FR-036**: Searches MUST run in the background. A custodian MUST be marked *incomplete* with a reason if a source reports missing or truncated data or fails in any other way.
- **FR-037**: File searches MUST include the preserved copies available to the case, matched by name, path, type, size and dates. When content conditions are used, the result set MUST state that preserved copies were not searched by content.
- **FR-038**: Results MUST be kept as a result set with each item's reference, custodian, source, owner and other properties at search time. Result sets can be run again and deleted.

#### Item references and viewer

- **FR-039**: Every item MUST have a stable reference of the form `<provider>:<custodian user ID>:<item ID>`, for example `files:jdoe:48211`, that fits on one line and always leads back to the same item. It MUST be shown in the viewer and written to the load file.
- **FR-040**: A reference MUST only be resolved within a case if the account it names is currently a custodian of that case and the case is open. This applies to viewing, previewing, downloading, versions, tagging and exporting, wherever the reference comes from. Having access to the case is not sufficient.
- **FR-041**: A reference that cannot be resolved for any reason MUST give the same "not available in this case" answer. Only a deleted item belonging to a current custodian may be described as no longer available.
- **FR-042**: The viewer MUST open an item by reference at a stable address within the case, without needing a result set, and show its current state: preview, all properties the source offers, versions for files, preserved copies, sharing, and this case's review tags. If the current item is gone, the latest preserved copy available to the case MUST open, clearly labelled.
- **FR-043**: Team members MUST be able to download the original from the viewer. Viewing and downloading MUST NOT change the item, its dates or its sharing.
- **FR-044**: All custodian content and metadata MUST be treated as untrusted: it MUST NOT be able to run scripts or load outside content in a reviewer's session.
- **FR-045**: Review tags (*Responsive*, *Privileged*, *Not responsive* and custom tags per case) MUST be stored per case and item reference and be visible only within that case.

#### Exports

- **FR-046**: An export MUST be possible from a result set, optionally filtered by review tag, or from a list of ticked or pasted references, one per line, up to 50,000. FR-040 MUST apply to every reference.
- **FR-047**: An export MUST contain the original files under `<custodian>/<path>`, `loadfile.csv` and `caselog.csv`. The load file MUST list item reference, custodian, source, path, original name, size, SHA-256, created and modified dates, review tags, and whether the item is current or a preserved copy.
- **FR-048**: The SHA-256 in the load file MUST be computed from the exported bytes. A checksum stored with the file by a client MUST NOT be used for it, and the viewer MUST label such a checksum as supplied by the client.
- **FR-049**: Every requested reference that was not exported MUST be listed in the export with a reason that respects FR-041, and the export MUST show the number of gaps.
- **FR-050**: Names and values from custodians MUST NOT be able to place files outside the export folder, overwrite other exported items, or run as formulas when a CSV file is opened in a spreadsheet. Any changed name MUST remain traceable to the original in the load file.
- **FR-051**: Exports MUST be built in the background, be downloadable only by the current case team, and be deleted after 30 days unless configured otherwise.

#### Destinations and delivery

- **FR-052**: Each case MUST be able to have destinations with a type (WebDAV, S3-compatible or Relativity), name, address and credentials. Only encrypted (HTTPS) addresses are accepted.
- **FR-053**: Credentials MUST be stored encrypted and never shown again, logged, or included in responses shown to users. Changing a destination's address or type MUST require entering them again.
- **FR-054**: Only instance admins MUST be able to approve on-premises platforms, each by its exact host and port. A destination can be marked as on-premises only if it matches an approved platform. Withdrawing approval takes effect on the next connection.
- **FR-055**: The server MUST NOT contact any other internal address for a test or delivery. The check MUST apply to the address actually connected to, and to every redirect.
- **FR-056**: Redirects MUST be followed only to HTTPS addresses that pass FR-055. Credentials MUST NOT be passed on to a different host.
- **FR-057**: **Test connection** MUST send an authenticated request and show the HTTP status and up to 4 KB of the response as plain text. If FR-055 blocks the connection, only a general message MUST be shown. The number of tests per user MUST be limited.
- **FR-058**: Deliveries MUST upload the export to the chosen destination of the same case, retry failures with increasing delays for up to 24 hours, and show status and last response on the export. Retries MUST stop if the export expires, the destination is removed or the case closes.

#### Closing, log and administration

- **FR-059**: Closing a case MUST end its holds, cancel its pending work and make it read-only. Custodians' items can then no longer be opened or collected through it; the log, result sets, tags and unexpired exports remain readable.
- **FR-060**: Only closed cases MUST be deletable. Deletion removes the case's contents, including exports and credentials, but keeps its log for instance admins.
- **FR-061**: Every action on a case MUST be recorded in the case log with who, what, when and which item: case opened, changed, closed, deleted and handed over; members, custodians, scope and hold types changed; notices sent, failed and acknowledged; searches; items opened and downloaded; tags; exports created and downloaded; destinations added, changed, tested and removed; deliveries; preserved copies removed; and refused attempts to reach people outside the case.
- **FR-062**: The case log MUST be readable by the case team and instance admins, and MUST NOT be changeable or erasable by anyone through the product.
- **FR-063**: All actions listed in FR-061 MUST also be written to the admin audit log.
- **FR-064**: The feature MUST be disabled by default. Instance admins appoint groups as eDiscovery managers. This appointment MUST only allow opening cases; it MUST NOT give access to instance-wide settings.
- **FR-065**: Instance admins, and nobody else, MUST be able to set the default hold type, notice template, reminder intervals, export retention and approved on-premises platforms, and see preservation storage per account.
- **FR-066**: Server operators MUST be able to list cases, the custodians of a case and held accounts from the command line.
- **FR-067**: Where the organisation has opted into telemetry, only totals MUST be reported: open cases, held accounts, preserved bytes, median search duration per source, share of incomplete custodians, and deliveries per destination type. No names or identifiers are included.

### Key Entities

- **Case**: A legal matter or investigation. Has one owner, members, a custodian scope, custodians and a log, and is open or closed.
- **Case member**: An account allowed to work on one case.
- **Custodian scope**: The groups and accounts that case members may add as custodians.
- **Custodian**: An account whose data is relevant to a case, with its hold type, who added it and when, and its notice and acknowledgement status. One account can be a custodian in many cases.
- **Hold**: The preservation of one account on behalf of one case. An account is held while it has at least one hold.
- **Preserved copy**: The content of a file as it was before being removed or replaced, with its origin, reason, checksum and time.
- **Search and result set**: The question asked and the items found at that time, with completeness per custodian.
- **Item reference**: The permanent name of an item. It identifies an item but does not grant access to it.
- **Review tag**: A case's assessment of an item.
- **Export**: A time-limited package of original files, load file, gap list and case log.
- **Destination**: A review platform a case can deliver to, with its credentials.
- **Approved on-premises platform**: An internal platform that an instance admin allows destinations to use.
- **Delivery**: The upload of one export to one destination, with attempts and last response.
- **Case log entry**: A permanent record of one action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a test that deletes, overwrites, moves, purges and expires 10,000 files, starting immediately after the custodian is shown as on hold, 100% of the earlier contents can be recovered with matching checksums.
- **SC-002**: 95% of hold notices are handed to the notification and email systems within 1 minute of adding the custodian, and all of them on the same day when those systems are available.
- **SC-003**: Comparing a silently held account with an identical one not on hold, over a full expiry period, shows no difference visible to the account holder.
- **SC-004**: In access tests covering every action and role, no user obtains data, or confirmation of existence, of a case they are not on or of a person who is not a custodian of their case.
- **SC-005**: A trained case member can open a case, set the scope and place five custodians on hold in under 5 minutes.
- **SC-006**: Every search with an unavailable, failed or truncated source shows the affected custodians as incomplete; none are reported as having no results.
- **SC-007**: For every export, the files present and the reported gaps together account for 100% of the requested items, and every checksum in the load file matches.
- **SC-008**: A list of 50,000 references can be exported in one go without the user having to split it.
- **SC-009**: No test against unapproved internal addresses, including through name changes and redirects, results in a connection.
- **SC-010**: Preserved copies are gone within 24 hours of an account's last hold ending, and none are removed while they are needed by another hold.
- **SC-011**: People who are not on hold notice no slowdown: common file operations take at most 5% longer with the feature enabled.
- **SC-012**: Each action performed in the end-to-end journey appears in the case log with the right person, time and item.
- **SC-013**: At least three of the four design partners complete a real or rehearsed matter, from hold to hand-over, without copying data by hand, and in under 2 person-days (one partner previously spent 11).

## Assumptions

### Decisions that change or refine the PRD

These were made without the product team. They should be confirmed at the next design review; the first five affect what design partners were told.

| # | PRD | Decision here | Reason |
|---|---|---|---|
| 1 | Case members add any account as custodian (FR-4, FR-6) | Members add custodians only from a scope set by the case owner (FR-008, FR-009) | Adding a custodian opens all their files, calendars and contacts. Otherwise any guest could read any account, including other clients hosted on the same instance. Outside counsel still need no ticket within the scope. |
| 2 | Members mark destinations as on-premises themselves (FR-25, §8.5) | Instance admins approve each internal platform once (FR-054 to FR-057) | Otherwise any guest could make the server contact any internal system and read its answer. Testing credentials and paths still needs no admin. |
| 3 | References resolve for anyone with access to the case (§8.4) | The account named must also be a current custodian of that case (FR-040) | References can be typed by hand, so a member could otherwise open anyone's data. |
| 4 | Expiry is paused, and held files carry a visible restricted tag that managers can filter on (FR-10, §8.2) | Content is preserved before expiry, which otherwise looks normal; the marker is visible to instance admins only (FR-018, FR-024) | Lingering deleted files or a tag would reveal a silent hold, and the filter would show managers other managers' custodians. |
| 5 | Settings page is delegated to eDiscovery managers (§5, §11) | Delegation only allows opening cases (FR-064, FR-065) | The page shows held accounts and will control internal platform approval. |
| 6 | Removing a custodian or closing a case releases the account; one hold record per account (FR-12, §9) | The account is released when its last hold ends (FR-020, FR-021) | One case must not destroy evidence held for another. |
| 7 | Hold status is refreshed every 15 minutes (§8.2) | A hold is effective immediately (FR-014) | The PRD's own goal G1; a 15-minute gap loses evidence. |
| 8 | The notice shows when the first hold began (§9) | It shows only this case's hold date (FR-027) | An earlier date would reveal another, possibly silent, hold. |
| 9 | Instance admins can open items (§8.4), but are not listed for it (§10) | They must join the case first (FR-006) | Follows the permission table and leaves a clear record. |
| 10 | Search covers what the account currently contains | File searches also cover preserved copies (FR-037) | Files deleted after the hold would otherwise be preserved but never found. |
| 11 | Preserved copies belong to the account | Each case sees only copies made during its own hold (FR-022) | Older copies would reveal another case's hold. Instance admins can still identify overlapping cases. |
| 12 | Audit log lists fewer actions (§12) than goal G7 | The audit log receives every case action (FR-063) | Goal G7 asks for every action in both. |

### Answers to the PRD's open questions

- Reminders do not wait for the custodian's out-of-office period to end, so that the reminder record has no unexplained gaps.
- The load file is CSV only in this release. Concordance DAT can follow.
- Closed cases stay read-only until the owner or an instance admin deletes them. There is no automatic deletion.
- The interface uses "Case"; "matter number" remains a field of the case.

### Other assumptions

- The owner is trusted to add any account because an instance admin appointed them. Any change of scope is logged.
- No message is sent to notified custodians when a hold ends; the case team informs them. Any open notice is withdrawn from their notifications.
- Exports are the case's work product. They follow their own retention period, even when the hold ends earlier.
- Items that others shared with a custodian are searchable as the custodian sees them, with the owner shown, but are not preserved unless the owner is also held.
- The case log in an export contains the names of all custodians, including silent ones, as the PRD requires. The interface points this out when an export is created.
- Audit completeness depends on the instance's admin audit logging being enabled.

### Scope boundaries

- Not included: Mail, Talk and Deck; retention rules that delete data; redaction, de-duplication and AI-assisted review; preservation of group folders, external storage, calendars and contacts; accounts on other servers.

### Dependencies

- The account-scoped search providers for files, calendars and contacts exist in this repository. Checking them showed several facts that affect planning:
  - The calendar provider's identifier is `calendar`, not `calendars`; item references use the actual identifier.
  - Calendars cannot be searched by modification date, only by start and end date, and contacts have no searchable date. The PRD's example search therefore needs a separate date condition for calendars.
  - The calendar provider reports some read failures as an empty result, which must be corrected or detected to meet FR-036.
  - The file checksum is present only if a client supplied one, hence FR-048.
  - Calendar and contact item IDs contain a colon and may contain other special characters, hence FR-039.
- When internal addresses are allowed for a request, the server's existing outgoing-connection protection also stops checking redirects. FR-055 and FR-056 need additional protection.
- Content search depends on the separately installed full-text search. Guest accounts depend on the Guests app, which must be configured to let guests use this feature.
- The files_retention app is maintained elsewhere. FR-024 must be verified with it before release.
- The design-partner beta is planned for 28 January 2027 and feature freeze for 18 February 2027.
