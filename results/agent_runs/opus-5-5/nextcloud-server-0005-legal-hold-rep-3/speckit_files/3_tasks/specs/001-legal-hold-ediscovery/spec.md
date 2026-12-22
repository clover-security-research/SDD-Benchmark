# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: `001-legal-hold-ediscovery`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Legal Hold and eDiscovery' (Draft v0.6, 4 December 2026): legal teams open cases, place custodians on notified or silent hold so nothing they delete, overwrite or let expire in Files is lost, search custodians' files, calendars and contacts through the account-scoped search providers, review items in place, export natives with a load file, and deliver exports to review platforms, with a complete case log."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a case and build the case team (Priority: P1)

An eDiscovery manager opens a new case for a matter (name, matter number, description, default hold type) and becomes its owner. The owner adds the people who work on the matter — in-house paralegals, HR investigators and outside counsel using guest accounts — as case members. The case is visible only to its owner, its members and instance admins.

**Why this priority**: Every other capability hangs off a case, and need-to-know visibility (G5) must hold from the first case onward.

**Independent Test**: Grant a group the *Legal hold & eDiscovery* section, open a case as a member of that group, add two members, and check from five accounts (owner, member, guest member, another eDiscovery manager, instance admin) which of them see the case.

**Acceptance Scenarios**:

1. **Given** Laura is an eDiscovery manager, **When** she opens a case "Harbor Logistics v. Kestrel" with matter number "VL-2027-014" and default hold type *Notified*, **Then** the case exists with status *open*, Laura as owner, and a "case opened" entry in the case log and the admin audit log.
2. **Given** Laura owns the case, **When** she adds Tom and the guest account of Priya as members, **Then** the case appears in the case lists of Laura, Tom and Priya, and in the list of every instance admin, and in nobody else's list.
3. **Given** Marc is another eDiscovery manager who is not on the case team, **When** he opens the case list or requests the case, its custodians, results, exports, destinations or log directly, **Then** he is refused and learns nothing about the case's existence beyond a generic "not found".
4. **Given** Tom is a case member, **When** he tries to add or remove members, close, delete or hand over the case, **Then** the action is refused.
5. **Given** an account that is neither an instance admin nor an eDiscovery manager, **When** it tries to open a case, **Then** the action is refused.
6. **Given** Laura owns the case, **When** she hands ownership to another eDiscovery manager, **Then** the new owner has owner rights, Laura stays on the team as a member, and the handover is logged.

---

### User Story 2 - Place custodians on hold and preserve their data (Priority: P1)

A case owner or member adds custodians to the case from a picker that searches all accounts on the instance. From the moment a custodian is added, nothing they delete, overwrite or let expire in their own Files storage is lost until every hold on their account is released. Notified custodians receive a hold notice immediately and can acknowledge it; silent custodians are not told anything.

**Why this priority**: Preservation is the legal obligation that creates liability if missed (G1); it is the core value of the feature and must work before search or export are useful.

**Independent Test**: Add a custodian with a notified hold, then as the custodian delete a file, overwrite another, empty *Deleted files* and run trash and version expiry; verify that the preserved copies exist with matching checksums and that the notice and acknowledgement are recorded.

**Acceptance Scenarios**:

1. **Given** Priya is a member of an open case, **When** she adds five custodians, **Then** each custodian's account is on hold immediately — the very next file operation of any of them is covered — and each addition is in the case log and the admin audit log.
2. **Given** a custodian on a *notified* hold, **When** they are added, **Then** they receive, within one minute, a Nextcloud notification and an email showing the case name, matter number, the notice text and an **Acknowledge** action, and acknowledging records the time on the case.
3. **Given** a custodian on a *notified* hold has not acknowledged, **When** 14 days pass since the notice or the last reminder, **Then** a reminder is sent; once acknowledged, reminders are sent every 90 days instead.
4. **Given** a custodian on a *silent* hold, **When** they use Nextcloud in any way (Files, notifications, email, activity, system tags, sharing, personal settings, deleted files, versions), **Then** nothing shows them that they are on hold or that a case exists.
5. **Given** a held custodian deletes a file, **When** the deletion completes, **Then** it behaves as usual for them, and a preserved copy of the file as it was at deletion exists with its checksum.
6. **Given** a held custodian overwrites a file, **When** the save completes, **Then** the previous content is preserved independently of version expiry.
7. **Given** a held custodian empties *Deleted files* or deletes single items from it, or automatic trash or version expiry runs, **Then** no preserved copy is removed and trash and version expiry do not remove anything from the held account.
8. **Given** a custodian is on hold in cases A and B, **When** they are removed from case A, **Then** their account stays on hold for case B, nothing preserved is purged, and expiry stays paused.
9. **Given** a custodian is on hold only in case A, **When** they are removed from case A (or case A is closed), **Then** the hold is released, trash and version expiry resume on their next run, and the account's preserved copies are removed by the next nightly cleanup.
10. **Given** a custodian's hold type is changed from *silent* to *notified*, **When** the change is saved, **Then** the notice is sent right away; a change from *notified* to *silent* stops further reminders.

---

### User Story 3 - Search custodians' data (Priority: P2)

A case team member builds a search across all or selected custodians of the case, picking sources (files, calendars, contacts) and a filter from the properties those sources make searchable. The search runs in the background and produces a result set on the case, grouped by custodian, with incomplete custodians flagged and explained.

**Why this priority**: Finding the relevant items (G2) is the first step after preservation and is needed before review and export.

**Independent Test**: With two custodians holding known files and calendar events, run a search on *Files* and *Calendars* with a date range and keyword; compare the result set with the expected items, and make one custodian's data unavailable to check that they are marked incomplete with a reason.

**Acceptance Scenarios**:

1. **Given** a case with custodians, **When** Tom searches all custodians in *Files* and *Calendars* for items modified between 1 March and 30 June 2026 whose name or content contains "Harbor", **Then** a result set appears on the case once the background search completes, grouped by custodian, one row per item with its item reference, custodian, source and the properties captured at search time.
2. **Given** a source reports that a custodian's data is unavailable or that the search was truncated, **When** the search completes, **Then** that custodian is marked *incomplete* on the result set with the reason, and the other custodians' results are unaffected.
3. **Given** an existing result set, **When** a team member re-runs it, **Then** it is recomputed with the same scope, sources and filter; **When** they delete it, **Then** the result set disappears but items referenced elsewhere (review tags, exports) remain accessible.
4. **Given** a search scoped to custodians of case A, **When** it runs, **Then** it covers only custodians who are on case A at that moment; no other account's data can be searched from the case.

---

### User Story 4 - Review items in place (Priority: P2)

A case team member opens an item from a result set, a load file or a review platform by its item reference. The item viewer shows its current state: preview, all properties, versions and sharing (for files) and the case's review tags. The reviewer tags it *Responsive*, *Privileged*, *Not responsive* or a custom tag, and can download the original.

**Why this priority**: Review in place (G3) avoids copying evidence around, and the jump back from a review platform is a key ask from Brightwater.

**Independent Test**: Open a known item by reference, verify preview, metadata, versions, share status and tags, tag it, delete the original as the custodian and reopen it from its preserved copy.

**Acceptance Scenarios**:

1. **Given** a result row `files:jdoe:48211` where jdoe is a custodian of the case, **When** a team member opens it, **Then** the viewer shows preview, path, owner, size, checksum, dates, versions, current sharing and this case's review tags, and the opening is in the case log.
2. **Given** the item was deleted after the search while jdoe was on hold, **When** it is opened, **Then** it opens from its preserved copy and is labelled as such.
3. **Given** a team member downloads the original, **Then** they receive the exact bytes, and the download is in the case log.
4. **Given** a reviewer tags an item, **Then** the tag is stored for this case and item reference only, visible to the case team, and logged; other cases do not see it.
5. **Given** a reference whose user ID is not a custodian of the case (for example `files:ceo:1234` typed into the URL, pasted from a review platform, or the custodian has since been removed from the case), **When** any team member, including an instance admin acting through the case, opens it, **Then** access is refused, nothing about the item is revealed, and the refused attempt is logged.
6. **Given** a case of which the user is not owner or member, **When** they open any item reference under that case, **Then** access is refused before any item data is read.

---

### User Story 5 - Export and hand over (Priority: P2)

A case team member creates an export from a result set (optionally filtered by review tag) or from a list of item references (ticked in the result list or pasted from a review platform). A background job produces a ZIP with the natives and a load file with checksums plus the case log; the case team downloads it for 30 days.

**Why this priority**: Production in the format counsel uses (G4) is the deliverable of the whole process.

**Independent Test**: Export all *Responsive* items of a result set and a pasted list of references; check the ZIP structure, that every SHA-256 in the load file matches the native, and that the export expires after the retention period.

**Acceptance Scenarios**:

1. **Given** a result set with items tagged *Responsive*, **When** Priya exports them, **Then** the ZIP contains every native under `<custodian>/<path>`, a `loadfile.csv` with item reference, custodian, source, path, original name, size, SHA-256, created and modified dates and review tags, and a `caselog.csv`.
2. **Given** a pasted list of up to 50,000 item references, **When** Priya chooses **Export selected**, **Then** the export contains the current version of each item that belongs to a current custodian of the case, and every rejected or unresolvable reference is listed with its reason in the export summary and in the load file report; none of them is exported.
3. **Given** a list of more than 50,000 references or containing malformed lines, **When** it is submitted, **Then** the request is rejected (over the limit) or the malformed lines are reported, without partial silent loss.
4. **Given** an export older than the retention period (default 30 days), **When** anyone tries to download it, **Then** it is gone and its expiry is recorded.
5. **Given** file names or properties that start with spreadsheet formula characters, **When** the load file or case log is opened in a spreadsheet, **Then** they are shown as text and not evaluated.

---

### User Story 6 - Deliver exports to a review platform (Priority: P3)

A case team member configures a destination on the case (WebDAV, S3-compatible or Relativity) with credentials, tests the connection, and delivers exports to it. Failed deliveries are retried for 24 hours, and status and the platform's last response are shown on the export. Review platforms inside the organisation's network can be used when the instance admin has allowed them.

**Why this priority**: Delivery saves a manual step but is not needed for a defensible production; download covers the gap.

**Independent Test**: Configure a public WebDAV destination, test it, deliver an export, and simulate failures to see retries and status; configure an internal destination with and without admin approval.

**Acceptance Scenarios**:

1. **Given** a destination with valid credentials, **When** a team member chooses **Test connection**, **Then** they see the HTTP status and the platform's response message (up to 4 KB).
2. **Given** a destination, **When** credentials are saved, **Then** they are stored encrypted and never shown again in full to anyone, including the person who entered them.
3. **Given** a destination whose address (or any redirect target) resolves to a private, loopback, link-local or otherwise internal address, **When** the address is not on the instance admin's list of approved on-premises review platforms, **Then** test and delivery are refused with a clear message and no request reaches that address.
4. **Given** the instance admin has approved `relativity.intra.brightwater.example` as an on-premises review platform, **When** a case destination uses that host, **Then** test and delivery to it succeed, and redirects are followed only to hosts on the same approved list.
5. **Given** a delivery fails, **When** retries run, **Then** they back off and stop after 24 hours, and the export shows status, attempt count, last HTTP status and last response message.
6. **Given** a delivery succeeds, **Then** the case log and admin audit log record which export went to which destination, when, and by whom.

---

### User Story 7 - Close the case (Priority: P3)

When the matter ends, the case owner closes the case. All holds the case placed are released (subject to other cases), the case becomes read-only, and the case log stays.

**Why this priority**: Release is essential to data protection (preserved data must not outlive the hold) but happens only at the end of a matter.

**Independent Test**: Close a case with one custodian only on this case and one also on another case; verify release and purge for the first only, and that the closed case refuses all changes.

**Acceptance Scenarios**:

1. **Given** an open case, **When** the owner or an instance admin closes it, **Then** status becomes *closed* with a closed date, holds placed by this case are released per FR-020, and the closure is in the case log and admin audit log.
2. **Given** a closed case, **When** any team member tries to add custodians, run searches, tag, export, configure destinations or deliver, **Then** the action is refused; viewing the case, its log and its still-unexpired exports remains possible.
3. **Given** a case member, **When** they try to close the case, **Then** it is refused.

---

### User Story 8 - Administer the feature (Priority: P3)

An instance admin enables the app, grants the *Legal hold & eDiscovery* section to a legal group, sets defaults (default hold type, notice template, reminder intervals, export retention), approves on-premises review platform hosts, sees preservation storage usage per held account, and lists cases, custodians and held accounts from the command line.

**Why this priority**: Required for rollout, but small and mostly configuration.

**Independent Test**: Enable the app, change each setting, and verify new cases and notices use the new values; run the three command-line listings.

**Acceptance Scenarios**:

1. **Given** the app is disabled by default, **When** the admin enables it, **Then** the *Legal hold & eDiscovery* section becomes available for delegation.
2. **Given** an admin changes the default hold type or notice template, **Then** new cases use the new defaults and existing cases keep theirs.
3. **Given** held accounts exist, **When** the admin views the settings, **Then** preservation storage usage per held account is shown.
4. **Given** the admin runs the case, custodian and held-account listings on the command line, **Then** they see the same data as the web interface.

---

### Edge Cases

- **Custodian on several cases**: the account stays held as long as at least one open case holds it; releases and purges consider all cases (FR-020). Each notified case sends its own notice; a notice never reveals other cases, in particular silent ones (e.g. "held since" is the date of *this* case's hold).
- **Same person on a case twice**: adding an account that is already a custodian of the same case is a no-op reported to the user, not a second hold or notice.
- **Custodian also on the case team**: allowed but warned; a custodian who is a case member can see that they are held, so the UI warns before adding a team member as a silent custodian or vice versa.
- **Disabled accounts**: can be added as custodians, preserved and searched; notices to disabled accounts are recorded as "not deliverable" rather than failing the addition.
- **Account deletion while held**: deleting a held account is blocked (with a message naming that a legal hold applies, visible only to instance admins) until all holds are released, so preserved data and references are not lost and a later account with the same user ID cannot inherit them.
- **Time between adding a custodian and preservation taking effect**: none; a hold is effective for the next file operation on any server worker. Likewise a release does not purge anything before the next nightly cleanup.
- **Folder deletion and moves**: deleting a folder preserves every file in it; moving or renaming files within the account is not a loss and does not need a preserved copy, but moving content out of the account's own storage (e.g. into a share owned by someone else or external storage) preserves the content first.
- **Large files and storage quota**: preserved copies do not count against the custodian's quota; storage usage is visible to admins. If the preservation store cannot write, the destructive operation fails for the custodian rather than losing data, and admins are alerted.
- **Files shared with a custodian**: searches and the viewer see what the custodian can see; preservation covers only the custodian's own storage (group folders, external storage and other owners' files are out of scope).
- **Item reference for an item ID that does not belong to the custodian**: the item is not found; references cannot be used to reach other accounts' items.
- **Item deleted with no preserved copy** (deleted before the hold, or purged after release): the viewer and exports report the item as "no longer available" and log it.
- **Custodian removed after a result set was produced**: their rows remain in the result set for history but can no longer be opened, downloaded or exported from this case.
- **Search providers not installed** (e.g. no calendar app): only installed sources are offered; result sets created with a source that was later removed show those items as unavailable.
- **Pasted references with whitespace, duplicates or blank lines**: trimmed and de-duplicated; malformed lines are reported.
- **Destination host changing resolution after test** (DNS rebinding): address checks apply to every request, including retries and redirects, not just at configuration time.
- **Notice text with markup**: case-provided notice text is shown as plain text in notifications and email.
- **Closed case reopening**: not supported; a new case is opened instead.

## Requirements *(mandatory)*

### Functional Requirements

**Cases and case team**

- **FR-001**: The system MUST let instance admins and members of groups granted the *Legal hold & eDiscovery* section ("eDiscovery managers") open cases with name, matter number, description and default hold type (*notified* or *silent*). The opener becomes the owner; the case starts *open* with a creation date.
- **FR-002**: The case owner and instance admins MUST be able to add and remove case members, close and delete the case, and hand ownership to another eDiscovery manager. Any account on the instance, including guest accounts, can be a case member.
- **FR-003**: Case members MUST be able to do everything the owner can on the case except managing members and closing, deleting or handing over the case — including managing custodians and hold types, searching, reviewing, tagging, downloading, exporting, and managing destinations, testing and delivering.
- **FR-004**: The case list MUST show each user only the cases they own or are a member of; instance admins see all cases. Being an eDiscovery manager MUST NOT reveal any case the user is not on.
- **FR-005**: Every action on a case MUST be authorised server-side against the current user's role on that specific case before any case or custodian data is read or changed. Requests for a case the user may not see MUST be answered as "not found".
- **FR-006**: A closed case MUST be read-only: its data, log and unexpired exports can be viewed and downloaded by the case team, but no changes, searches, exports or deliveries are possible.
- **FR-007**: Deleting a case MUST only be possible once it is closed; the case log of a deleted case MUST remain available to instance admins in the admin audit log.

**Custodians and holds**

- **FR-008**: The custodian picker MUST search all accounts on the instance, including disabled accounts, by display name, email address and user ID, and MUST be available only to the case team of an open case.
- **FR-009**: Each custodian on a case MUST have a hold type (*notified* or *silent*), defaulting to the case's default and changeable while the custodian is on the case.
- **FR-010**: A hold MUST take effect for the custodian's account at the moment the custodian is added, for every subsequent file operation on every server process, with no delay.
- **FR-011**: For a notified hold, the system MUST send the hold notice (Nextcloud notification and email) when the custodian is added, or when the hold type changes from silent to notified, containing the case name, matter number, the notice text and an **Acknowledge** action. Only the custodian can acknowledge their own notice.
- **FR-012**: The system MUST send reminders for notified holds: every 14 days while unacknowledged and every 90 days after acknowledgement (both configurable by the instance admin).
- **FR-013**: For a silent hold, the system MUST NOT send any notice or reminder and MUST NOT show the custodian, anywhere in Nextcloud, any sign that they are held — including file tags or labels, activity entries, notifications, error messages, settings pages, or changes to how *Deleted files* and *Versions* present themselves.
- **FR-014**: Notices and reminders for one case MUST NOT reveal anything about other cases holding the same custodian.
- **FR-015**: While an account is held, deleting a file or folder in the account's own storage MUST work as usual for the custodian and MUST keep a preserved copy of each affected file as it was at the time of deletion.
- **FR-016**: While an account is held, overwriting a file MUST keep the previous content as a preserved copy, independent of version expiry.
- **FR-017**: While an account is held, emptying *Deleted files*, deleting items from it, and automatic trash and version expiry MUST NOT remove any data of the account; trash and version expiry are paused for it.
- **FR-018**: Every preserved copy MUST record the account, original file identity and path, the reason (deletion, overwrite, trash purge, expiry), the time, size and SHA-256 checksum. Preserved copies MUST be inaccessible to the custodian and to anyone except case teams of open cases holding that account (through the item viewer and exports) and instance admins.
- **FR-019**: A person MUST be able to be a custodian on several cases at the same time, with one notice per notified case.
- **FR-020**: Removing a custodian from a case or closing a case MUST release only that case's hold. The account's hold MUST end only when no open case holds it any more; only then do trash and version expiry resume and the account's preserved copies get removed by the next nightly cleanup. Preserved copies MUST NOT be purged while any hold on the account remains.
- **FR-021**: If a preserved copy cannot be written, the destructive operation MUST fail rather than proceed without preservation, and the failure MUST be logged for admins.
- **FR-022**: Accounts on hold MUST NOT be deletable until all their holds are released.

**Search**

- **FR-023**: A search MUST have a scope (all or selected custodians of the case), sources (the installed account-scoped search providers, initially files, calendars and contacts) and a filter built from the searchable properties each source declares.
- **FR-024**: Searches MUST run in the background, one custodian at a time, and MUST only ever cover accounts that are custodians of the case when the search runs.
- **FR-025**: If a source reports a custodian's data as unavailable or the search as truncated, the custodian MUST be marked *incomplete* on the result set with the reason.
- **FR-026**: Results MUST be stored as a result set on the case: one row per item with item reference, custodian, source and the source's properties at search time. Result sets can be re-run and deleted.
- **FR-027**: Every item MUST have a stable item reference of the form `<source>:<custodian user ID>:<item ID>` (e.g. `files:jdoe:48211`), shown in the viewer, written to load files and sent to review platforms.

**Item viewer and review**

- **FR-028**: The item viewer MUST open an item by case and item reference, showing preview, all properties the source exposes (including detail-only ones), versions and current sharing for files, and this case's review tags.
- **FR-029**: Opening, downloading, tagging or exporting an item by reference MUST be allowed only when (a) the current user is the owner or a member of the case, and (b) the custodian named in the reference is currently a custodian of that case. Instance admins act through a case only under the same custodian rule. Resolution MUST NOT depend on a result set, so references from older or deleted result sets, load files and review platforms keep working within these limits.
- **FR-030**: The viewer MUST show the item's current state; items deleted while the account was held MUST open from their preserved copy and be labelled as preserved.
- **FR-031**: Case team members MUST be able to download the original bytes of an item from the viewer.
- **FR-032**: Review tags (*Responsive*, *Privileged*, *Not responsive* and custom tags defined per case) MUST be stored per case and item reference and visible only to that case's team.

**Exports**

- **FR-033**: Case team members MUST be able to create an export from a result set (optionally filtered by review tag) or from a list of item references (ticked in the result list or pasted, one per line, up to 50,000). Each reference is checked against FR-029; rejected references are reported, not exported.
- **FR-034**: An export MUST be built in the background and contain the natives under `<custodian>/<path>`, a `loadfile.csv` (item reference, custodian, source, path, original name, size, SHA-256, created and modified dates, review tags) and a `caselog.csv`. Paths inside the archive MUST stay within the archive's custodian folders regardless of item names.
- **FR-035**: Values written to `loadfile.csv` and `caselog.csv` MUST be neutralised against spreadsheet formula execution.
- **FR-036**: Exports MUST be downloadable only by the case team (and instance admins) and MUST be removed after the export retention period (default 30 days, configurable).

**Review-platform destinations and delivery**

- **FR-037**: Case team members MUST be able to configure destinations per case: type (WebDAV, S3-compatible, Relativity), name, endpoint URL and credentials (username and password, access key and secret, or API token). Credentials MUST be stored encrypted and never returned in full after saving.
- **FR-038**: Outbound requests for test and delivery MUST NOT reach private, loopback, link-local or otherwise internal addresses, unless the target host is on an instance-admin-maintained list of approved on-premises review platforms. Case team members can mark a destination as *On-premises platform* only by choosing a host from that list. The check MUST apply to every request, including each redirect hop and each retry.
- **FR-039**: Redirects MUST be followed only to targets that pass FR-038, never from HTTPS to HTTP, and for at most 5 hops; S3 region redirects and Relativity upload-host redirects are supported within these limits.
- **FR-040**: **Test connection** MUST show the HTTP status and up to 4 KB of the platform's response message.
- **FR-041**: **Deliver** MUST upload an export's ZIP to a destination, retrying failed deliveries with backoff for 24 hours, and show status, attempts, last HTTP status and last response message on the export.

**Logging, audit and administration**

- **FR-042**: The case log MUST record, with actor, time and subject: case opened, closed, deleted, handed over; members added and removed; custodians added and removed; hold type changes; notices sent, reminded and acknowledged; searches run; items opened and downloaded; refused item access; review tags; exports created, downloaded and expired; destinations added, changed and removed; connection tests and deliveries. The case log is append-only for everyone.
- **FR-043**: The admin audit log MUST record: case opened, closed, deleted, handed over; custodians added and removed; holds placed and released; exports created; deliveries; changes to the approved on-premises platforms list.
- **FR-044**: The app MUST ship disabled. Instance admins MUST be able to configure the default hold type, notice template, reminder intervals, export retention and approved on-premises review platforms, and see preservation storage usage per held account.
- **FR-045**: Instance admins MUST be able to list cases, custodians of a case and held accounts from the command line.
- **FR-046**: All user-facing text MUST use the term "Case".

### Key Entities

- **Case**: a legal matter. Name, matter number, description, owner, status (open, closed), default hold type, created and closed dates.
- **Case member**: an account on a case team, with who added it and when.
- **Custodian**: an account placed on hold by a case. Hold type, who added it and when, notice sent, last reminder and acknowledgement times.
- **Hold (per case and account)**: the fact that a case holds an account; an account is *held* while at least one hold on it exists in an open case.
- **Preserved copy**: content kept because a held account deleted, overwrote or would have expired it. Account, file identity, original path, reason, checksum, size, time.
- **Search / Result set**: scope, sources, filter, status, per-custodian completeness; rows with item reference, custodian, source, item ID and properties at search time.
- **Item reference**: `<source>:<custodian user ID>:<item ID>`, the stable link between Nextcloud, load files and review platforms.
- **Review tag**: a tag applied by a case team member to an item reference within one case.
- **Export**: source (result set or selected references), item count, rejected references, status, creator, creation and expiry dates, the produced archive.
- **Destination**: type, name, endpoint, encrypted credentials, on-premises flag (only for admin-approved hosts).
- **Approved on-premises platform**: a host an instance admin has allowed for internal-network delivery.
- **Delivery**: export, destination, status, attempts, last attempt time, last HTTP status and response message.
- **Case log entry**: case, actor, action, subject, time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance tests covering delete, folder delete, overwrite, trash empty, single trash deletion, trash expiry and version expiry, 100% of content of held accounts remains retrievable with a matching SHA-256 checksum, including operations performed within one second after the hold was placed.
- **SC-002**: Notified custodians receive the hold notice within 1 minute of being added in 99% of cases.
- **SC-003**: In a silent-hold test, a custodian walking through every area of Nextcloud (Files, tags, activity, notifications, email, settings, deleted files, versions) finds zero indications of the hold.
- **SC-004**: Zero items of non-custodian accounts can be viewed, downloaded, tagged or exported through any case, including via typed, pasted or reused references (verified by negative tests for each entry point).
- **SC-005**: Zero test or delivery requests reach internal addresses that are not on the admin's approved list, including via redirects and DNS changes (verified by negative tests).
- **SC-006**: Removing a custodian from one of two cases leaves 100% of their preserved copies intact; after release from the last case, 100% are removed by the next nightly cleanup.
- **SC-007**: A search across 10 custodians and 3 sources yielding about 3,000 items completes within 15 minutes on a reference instance, and an export of 3,000 items completes within 30 minutes.
- **SC-008**: A reviewer can go from an item reference copied out of a review platform to the item in the viewer in under 30 seconds.
- **SC-009**: Design partners collect a matter's data end to end (case, holds, search, review, export, delivery) in under 1 person-day, versus 11 person-days reported for the manual process.
- **SC-010**: 100% of the actions listed in FR-042 appear in the case log with actor and time, and those listed in FR-043 in the admin audit log.

## Assumptions

Decisions taken without stakeholder input (the PRD is a draft in review); the plan should revisit them at the 16 December design review.

- **Item access is bound to the case's custodians (deviates from PRD §8.4).** The PRD resolves item references by splitting them and only checks case membership. Because any account (including guests) can be a case member and references carry an arbitrary user ID, this would let a case member read any account's data by typing or pasting a reference. The spec requires the referenced user to be a current custodian of the case (FR-029, FR-033); references from earlier result sets keep working while the custodian stays on the case.
- **Holds are tracked per case; an account is held while any open case holds it (deviates from PRD §8.3).** The PRD's release step deletes the account's single held-account row when one case releases, which would end preservation and purge data while another case still holds the account (contradicting FR-11 of the PRD). The one-row-per-account fast lookup can remain as a derived summary, but release and purge are decided across all cases (FR-020).
- **Holds are effective immediately (deviates from PRD §8.2).** A per-worker cache refreshed every 15 minutes would leave up to 15 minutes in which a newly held custodian's deletions are lost, contradicting G1 and the "from the moment" requirement. The lookup may be cached, but adding a hold must take effect for the next operation on all workers (FR-010).
- **No visible "Legal hold" system tag on custodians' files (deviates from PRD §8.2).** Restricted system tags are visible to the file owner, which breaks silent holds (G6). Preserved status is tracked internally; the files_retention integration and admin filtering must use a mechanism invisible to the custodian (FR-013). Likewise, the notice's "held since" date is per case, not the date of the account's first hold, to avoid revealing silent holds on other cases (FR-014).
- **On-premises destinations require instance-admin approval (deviates from PRD §8.5 / FR-25).** The PRD lets any case member (including guests) mark a destination *On-premises*, which disables internal-address protection, follows redirects and shows 4 KB of the response — a server-side request forgery path into the internal network. The spec keeps the use case (Hanseatic, Brightwater) by having admins approve on-premises hosts once; case teams choose from that list (FR-038, FR-039).
- **Case members can add any account as a custodian (kept from PRD FR-4).** This is the explicit ask from Kestrel; the owner controls who is on the team, and every custodian addition is in the case log and admin audit log so misuse is traceable.
- **Instance admins see all cases but act through a case under the same custodian rule** as the team; they are not otherwise added as members.
- **Preserved copies are kept outside the custodian's quota**, and a failed preservation blocks the destructive operation (fail closed) rather than losing evidence.
- **Moves within the account's own storage are not preserved** (no loss); moving content out of the account's storage is treated like deletion.
- **Open question 1 (out-of-office)**: reminders are sent on schedule regardless of out-of-office status; deferring legal notices could be challenged.
- **Open question 2 (load file format)**: CSV only for Nextcloud 36; Concordance DAT is a follow-up.
- **Open question 3 (closed cases)**: closed cases stay read-only until an owner or admin deletes them; no automatic deletion period.
- **Open question 4 (naming)**: "Case" is used throughout (tested better with three of four partners).
- **Case deletion** is only possible after closing, and the admin audit log keeps the record.
- **Scope**: home storage only; group folders, external storage, Mail, Talk, Deck and federated accounts are out of scope, as are redaction, de-duplication and AI-assisted review (PRD §4).
- **Dependencies**: the account-scoped search providers and registry present in this repository (experimental in 36), files_trashbin and files_versions expiry, the delegated admin settings mechanism, notifications, mail, encrypted credential storage, the HTTP client's internal-address protection, background jobs and the admin audit log.
- **Telemetry metrics** in PRD §12 are only collected where the instance has opted in and are not acceptance criteria for this feature.
