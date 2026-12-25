# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: `001-legal-hold-ediscovery`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD *Legal Hold and eDiscovery* (Draft v0.6, 4 December 2026, target release Nextcloud 36): cases with a case team, custodians placed on notified or silent hold, preservation of deleted, overwritten and expired files, search across custodians' files, calendars and contacts, in-place review, exports with a load file, and delivery to review platforms, with a case log as chain of custody."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a case and assemble the case team (Priority: P1)

An eDiscovery manager opens a case for a matter (name, matter number, description, default hold type) and adds the people who will work on it: in-house paralegals, HR investigators, and outside counsel who have guest accounts. Only these people, and instance admins, can see that the case exists.

**Why this priority**: The case is the container and the access boundary for everything else. "Need to know" (PRD goal G5) is decided here; nothing else can be built or demonstrated without it.

**Independent Test**: Open a case as an eDiscovery manager, add two members, and confirm that the case appears in the case list of exactly these three people (plus instance admins) and is invisible and unreachable for every other account, including other eDiscovery managers.

**Acceptance Scenarios**:

1. **Given** Laura is an eDiscovery manager, **When** she creates a case with name *Harbor Logistics v. Kestrel*, matter number *VL-2027-014* and default hold type *Notified*, **Then** the case exists with status *open*, Laura is its owner, and the case log records the opening.
2. **Given** Laura owns the case, **When** she adds Tom and the guest account Priya as case members, **Then** the case appears in the case lists of Laura, Tom and Priya, and in nobody else's except instance admins.
3. **Given** Mark is an eDiscovery manager who is neither owner nor member of Laura's case, **When** he opens his case list or requests Laura's case, its custodians, results, exports or log directly by identifier, **Then** he sees nothing of the case and receives the same response as for a case that does not exist.
4. **Given** Tom is a case member, **When** he tries to add or remove a case member, close, delete or hand over the case, **Then** the action is refused and nothing changes.
5. **Given** an account that is neither instance admin nor eDiscovery manager, **When** it tries to open a case, **Then** the action is refused.
6. **Given** Laura owns the case, **When** she hands it over to another eDiscovery manager, **Then** that manager becomes the owner, Laura keeps access only if she is added as a member, and the handover is in the case log and the admin audit log.
7. **Given** Priya is removed from the case team, **When** she next requests anything belonging to the case (including an export she created or an item link she saved), **Then** access is refused.

---

### User Story 2 - Place custodians on hold and preserve their data (Priority: P1)

A member of the case team adds the people involved in the matter as custodians. From that moment, whatever a custodian deletes, overwrites or lets expire in their own files is kept as a preserved copy until the hold is released. The custodian keeps working as usual.

**Why this priority**: Preservation is the legal obligation that triggers the whole feature (PRD goal G1). A hold that loses data, even for a few minutes after it is placed, is not defensible.

**Independent Test**: Add an account as custodian, then immediately delete a file, overwrite another one, empty *Deleted files* and run trash and version expiry. Confirm that the earlier content of every file is still retrievable by the case team, and that the custodian's own experience is unchanged.

**Acceptance Scenarios**:

1. **Given** a case member has the case open, **When** they search the custodian picker by display name, email address or user ID, **Then** all matching accounts on the instance are offered, including disabled accounts.
2. **Given** an account has just been added as custodian, **When** the custodian deletes a file one second later, from any client and handled by any part of the system, **Then** a preserved copy of the file as it was at the time of deletion exists.
3. **Given** a custodian on hold, **When** they overwrite a file with new content, **Then** the previous content is kept as a preserved copy regardless of version expiry settings.
4. **Given** a custodian on hold with items in *Deleted files*, **When** they empty *Deleted files* or permanently delete a single item, **Then** the action succeeds from their point of view and the preserved copies remain.
5. **Given** a custodian on hold, **When** automatic trash expiry and version expiry run, **Then** nothing of this account is expired.
6. **Given** a custodian is on hold in cases A and B, **When** they are removed from case A or case A is closed, **Then** the account stays on hold, preservation continues without a gap and no preserved copy is removed.
7. **Given** a custodian is on hold only in case A, **When** they are removed from case A, **Then** the hold is released, trash and version expiry resume on their next run, and the account's preserved copies are removed by the next nightly cleanup.
8. **Given** an account was released and is placed on hold again before the nightly cleanup has run, **When** the cleanup runs, **Then** none of the account's preserved copies are removed.
9. **Given** a preserved copy cannot be written (for example the preservation store is full), **When** the custodian deletes or overwrites the file, **Then** the operation fails with a generic error that does not mention a hold, and the original content is still there.

---

### User Story 3 - Notify custodians, or hold them silently (Priority: P1)

For a notified hold, the custodian is told right away that they must preserve data for the matter and confirms that they have read the notice. For a silent hold (for example an HR investigation), the custodian must not be able to find out, from anything in Nextcloud, that they are on hold.

**Why this priority**: Both are legal requirements raised by design partners: a late notice is questioned by opposing counsel, and a silent hold that leaks compromises an investigation (PRD goal G6). They ship together with the hold itself.

**Independent Test**: Add one custodian with a notified hold and one with a silent hold. Confirm that the first receives a notification and an email within a minute and can acknowledge; then sign in as the second and confirm that no notification, email, tag, activity entry, storage figure or other visible element differs from an account that is not on hold.

**Acceptance Scenarios**:

1. **Given** a custodian is added with hold type *Notified*, **When** the addition is saved, **Then** the custodian receives a notification and an email containing the case name, the matter number, the text written by the case team and an **Acknowledge** action, without waiting for any scheduled processing.
2. **Given** a custodian received a hold notice, **When** they acknowledge it while signed in as themselves, **Then** the acknowledgement and its time are shown on the case and recorded in the case log.
3. **Given** somebody other than the custodian, or nobody signed in at all, follows the acknowledge link from the email, **When** the link is opened, **Then** the notice is not acknowledged.
4. **Given** a notified custodian has not acknowledged, **When** 14 days pass, **Then** they receive a reminder, and again every 14 days; after acknowledging they receive a reminder every 90 days while the hold lasts.
5. **Given** a custodian is added with hold type *Silent*, **When** the addition is saved and for as long as the hold lasts, **Then** they receive no notice and no reminder, and nothing they can see or request as themselves reveals the hold.
6. **Given** a custodian is on a silent hold in case A and is later added with a notified hold in case B, **When** they read the notice for case B, **Then** it contains only information about case B (including the date the case B hold started) and nothing that reveals case A or an earlier hold.
7. **Given** a custodian is on a silent hold, **When** the case team searches, opens, downloads or exports the custodian's items, **Then** the custodian sees no activity entry, notification, access indicator or changed timestamp caused by this.
8. **Given** a custodian's hold type is changed from *Silent* to *Notified*, **When** the change is saved, **Then** the notice is sent as for a newly added notified custodian; **When** it is changed from *Notified* to *Silent*, **Then** no further reminders are sent.
9. **Given** a person is a notified custodian in three cases, **When** they look at their notices, **Then** they have one notice per case, each acknowledged separately.

---

### User Story 4 - Search across the custodians of a case (Priority: P2)

A case member builds one search over all or selected custodians of the case, across files, calendars and contacts, with a filter such as a date range and a term in the name or content. The search runs in the background and produces a result set that stays on the case.

**Why this priority**: Finding the relevant material (PRD goal G2) is the first eDiscovery step after preservation; review and export work on its results.

**Independent Test**: In a case with three custodians, run a search over *Files* and *Calendars* with a date range and a term, and confirm that the result set lists matching items of exactly these custodians, grouped by custodian, each with a stable item reference.

**Acceptance Scenarios**:

1. **Given** a case with custodians, **When** a case member creates a search, **Then** they can choose all or selected custodians of this case only, any of the installed sources, and filter conditions on the properties each source declares as searchable.
2. **Given** a search was started, **When** it finishes, **Then** the result set shows one row per item with item reference, custodian, source and the item's listed properties as they were at search time, grouped by custodian.
3. **Given** a source reports that a custodian's data is unavailable or that the search could not be answered completely, **When** the result set is shown, **Then** that custodian is marked *incomplete* with the reason, and the other custodians' results are unaffected.
4. **Given** full-text search is not installed, **When** a case member builds a filter for files, **Then** searching file content is not offered.
5. **Given** an existing result set, **When** a case member re-runs it, **Then** its rows are replaced by the current matches and review tags already given to items are kept; **When** they delete it, **Then** its rows are removed and review tags and item references remain valid.
6. **Given** a custodian was removed from the case after a search was created, **When** the search is re-run, **Then** that account is not searched.

---

### User Story 5 - Review items in place (Priority: P2)

A case member opens an item from a result set, or from an item reference copied out of a load file or a review platform, and sees the original where it lives: preview, properties, versions, sharing and the case's review tags. They can tag it and download the original.

**Why this priority**: Review in place (PRD goal G3) and the "jump back from the review platform" request depend on item references that keep working; this is also where the case team actually reads custodians' data, so the access boundary matters most here.

**Independent Test**: Open an item by its reference in the item viewer as a case member, tag it and download it; then try the same reference from a case the account is not a custodian of, and a reference for an account that is not a custodian of the case, and confirm both are refused.

**Acceptance Scenarios**:

1. **Given** an item of a custodian of the case, **When** a case member opens `/apps/legal_hold/cases/{caseId}/items/{itemRef}`, **Then** they see the preview, all listed and detail-only properties, the versions and preserved copies (for files), and the review tags of this case, reflecting the item's current state.
2. **Given** an item was deleted by the custodian after the search, **When** a case member opens its reference, **Then** it opens from its most recent preserved copy and is marked as deleted.
3. **Given** an item reference whose account is not a custodian on hold in `{caseId}`, **When** anyone, including the case owner, opens it in the viewer, downloads it or includes it in an export, **Then** the request is refused with the same response as for an item that does not exist, no property or content is returned, and the attempt is recorded in the case log.
4. **Given** a reference from a deleted result set, from a load file or pasted from a review platform, **When** a case member opens it and its account is a custodian on hold in the case, **Then** it opens.
5. **Given** an instance admin who is neither owner nor member of the case, **When** they open the case, **Then** they see the case, its team, custodians and log, but cannot open, download or export items until they are a member of the case.
6. **Given** a case member tags an item *Responsive*, *Privileged*, *Not responsive* or with a custom tag of the case, **When** another member of the same case opens the item, **Then** they see the tag; members of other cases, and the custodian, never see it.
7. **Given** a case member opens or downloads an item, **When** the case log is viewed, **Then** it shows who opened or downloaded which item reference and when.
8. **Given** an item reference whose item part itself contains the separator character (as calendar item identifiers do), **When** it is opened, **Then** it resolves to the right item.

---

### User Story 6 - Export items with a load file (Priority: P2)

A case member exports the items of a result set (optionally only those with a given review tag), or a list of item references, as a package with the original files and a load file that a review platform can ingest and that proves integrity through checksums.

**Why this priority**: Handing over material in the format counsel uses (PRD goal G4) is the outcome the legal team is after; a downloadable export already delivers it without the delivery integration.

**Independent Test**: Tag some items *Responsive*, create an export filtered on that tag, download the package, and verify that every native is present under its custodian, that the load file lists every item with the specified columns, and that each checksum matches the file in the package.

**Acceptance Scenarios**:

1. **Given** a result set with tagged items, **When** a case member exports all *Responsive* items, **Then** a background job produces a ZIP containing the natives under `<custodian>/<path>`, a `loadfile.csv` and a `caselog.csv`.
2. **Given** the export finished, **When** the load file is read, **Then** each item has: item reference, custodian, source, path, original name, size, SHA-256 of the exported bytes, created and modified dates, and review tags.
3. **Given** a list of item references pasted into **Export selected** (one per line), **When** the export is created, **Then** references that are malformed, duplicated, or whose account is not a custodian on hold in this case are left out and reported per line without revealing whether the item exists; valid ones are exported in their current version.
4. **Given** a pasted list with more than 50,000 references, **When** the export is requested, **Then** it is refused with a message stating the limit.
5. **Given** an item of the export was deleted by the custodian, **When** the export is built, **Then** its most recent preserved copy is exported and marked as such in the load file.
6. **Given** an export older than the configured retention (30 days by default), **When** a case member tries to download or deliver it, **Then** it is no longer available and its package has been removed.
7. **Given** an account that is not owner or member of the case, **When** it requests the export download by identifier, **Then** access is refused.
8. **Given** a file name or path that starts with a character a spreadsheet would treat as a formula, **When** the load file or case log is opened in a spreadsheet application, **Then** no formula is evaluated.

---

### User Story 7 - Deliver an export to the review platform (Priority: P3)

A case member sets up the review platform of outside counsel as a destination on the case, tests the connection, and delivers an export to it. Organisations whose review platform runs inside their own network can deliver to it once their Nextcloud admin has approved that platform's address.

**Why this priority**: Delivery removes the manual download-and-upload step and is needed for the design-partner beta, but the feature is already usable with downloadable exports.

**Independent Test**: Create a destination pointing to a test WebDAV server, run **Test connection**, deliver an export, and confirm the package arrives and the delivery status is shown on the export. Then point a destination at an internal address that has not been approved and confirm that no request is sent to it.

**Acceptance Scenarios**:

1. **Given** a case member has the case open, **When** they add a destination with type (*WebDAV*, *S3-compatible* or *Relativity*), name, endpoint address and credentials, **Then** it is available for this case only, and the credentials are never shown again to anyone.
2. **Given** a destination, **When** a case member chooses **Test connection**, **Then** an authenticated request is sent and the status and up to 4 KB of the platform's response message are shown as plain text.
3. **Given** an export and a destination of the same case, **When** a case member chooses **Deliver**, **Then** the package is uploaded in the background and the delivery status and last response message appear on the export.
4. **Given** a delivery fails, **When** time passes, **Then** it is retried with increasing delays for up to 24 hours and then marked failed; a case member can start it again.
5. **Given** a destination whose address is, or resolves to, an address inside the server's own network (including the server itself and infrastructure-internal services), **When** the address has not been approved by an instance admin as an on-premises review platform, **Then** saving it as *On-premises platform* is refused, and neither **Test connection** nor **Deliver** sends any request to it or returns any response content from it.
6. **Given** an instance admin has approved the address of the organisation's internal review platform, **When** a case member marks a destination with that address as *On-premises platform*, **Then** **Test connection** and **Deliver** reach it.
7. **Given** a destination answers with a redirect, **When** the redirect points to an address that the destination itself would not be allowed to use, **Then** it is not followed; **When** it points to a different host, **Then** the destination's credentials are not sent to that host.
8. **Given** an existing destination with stored credentials, **When** somebody changes its endpoint address, **Then** the credentials must be entered again before the destination can be used.

---

### User Story 8 - Close a case and release its holds (Priority: P2)

When the matter ends, the case owner closes the case. Its custodians are released, preserved data that is no longer needed is removed, and the case stays available read-only as a record.

**Why this priority**: Preserved data must not outlive the hold (data-protection requirement from a design partner), and an orderly end is part of a defensible process.

**Independent Test**: Close a case with two custodians, one of whom is also on hold in another open case, and confirm that only the other one is released and purged, that the case can no longer be changed, and that its log is still readable.

**Acceptance Scenarios**:

1. **Given** an open case, **When** its owner or an instance admin closes it, **Then** every custodian of the case is released from this case, the closing is in the case log and the admin audit log, and the case is read-only.
2. **Given** a closed case, **When** a member tries to add custodians, run or re-run a search, tag, create an export, add a destination or open a custodian's item, **Then** the action is refused; the case details, team, custodian history, stored result sets, review tags, log and unexpired exports remain readable and downloadable.
3. **Given** a notified custodian is released, **When** the release takes effect, **Then** they are informed that the hold for that case has ended; a silent custodian receives nothing.
4. **Given** a closed case, **When** its owner or an instance admin deletes it, **Then** the case and its result sets, tags, exports and destinations are removed and the deletion remains recorded in the admin audit log; an open case cannot be deleted.

---

### User Story 9 - Configure and oversee the feature (Priority: P3)

An instance admin enables the feature, decides which group acts as eDiscovery managers, sets defaults (hold type, notice text, reminder intervals, export retention, approved on-premises review platforms), and can see which cases and holds exist and how much preserved data they hold.

**Why this priority**: Defaults work out of the box; configuration and oversight are needed for rollout but not for the first demonstrable flow.

**Independent Test**: Enable the feature, assign the *Legal hold & eDiscovery* settings section to a group, and confirm that members of that group can open cases, that the configured defaults apply to a new case, and that the command-line listings show cases, custodians and held accounts.

**Acceptance Scenarios**:

1. **Given** a fresh instance, **When** nothing has been done, **Then** the feature is disabled and has no effect on any account.
2. **Given** the feature is enabled, **When** an admin assigns the *Legal hold & eDiscovery* settings section to a group, **Then** members of that group can open cases and change the section's settings, but see no other manager's cases and no per-account information about holds that are not in their own cases.
3. **Given** an admin changed the default hold type, notice template, reminder intervals or export retention, **When** a new case, notice, reminder or export is created, **Then** the new values apply.
4. **Given** a server administrator at the command line, **When** they run `occ legal-hold:cases`, `occ legal-hold:custodians <caseId>` or `occ legal-hold:held-accounts`, **Then** they get the list of cases, the custodians of a case, or the accounts currently on hold.

---

### Edge Cases

- **Hold in several cases**: an account stays on hold, and none of its preserved copies are removed, as long as it is a custodian in at least one open case; hold types are tracked per case (silent in one case and notified in another is possible).
- **Race between hold and deletion**: operations that start after the custodian was added are preserved; there is no warm-up period during which a part of the system does not yet know about the hold.
- **Release then re-hold before cleanup**: the nightly cleanup decides at the time it runs and skips accounts that are on hold again.
- **Removal by mistake**: a custodian removed by mistake can be re-added before the nightly cleanup without losing preserved copies; after the cleanup the copies are gone, which the confirmation dialog for removing a custodian states.
- **Case team member as custodian**: an account cannot be both on the team of a case and a custodian of the same case; both additions are refused in whichever order they are attempted.
- **Custodian with special rights**: an instance admin who is a custodian can see the case like any other admin; a silent hold cannot be hidden from instance admins (see Assumptions).
- **Deleting a held account**: deleting an account that is on hold is refused for the admin attempting it until the hold is released.
- **Disabled custodian or custodian without email address**: the hold and preservation apply; the notice is delivered through the channels that exist, and the case shows which channel could not be used and that the notice is unacknowledged.
- **Notice email fails to send**: the hold is in effect regardless; sending is retried and the failure is visible on the case and in the case log.
- **Items shared with a custodian, in group folders or on external storage**: they can appear in search results and be reviewed and exported because the custodian can see them, but they are not preserved (holds cover the custodian's own home storage); the result row shows the owner so that the case team can see this.
- **Large or folder deletions**: deleting a folder preserves every file in it; if any file cannot be preserved, the deletion does not go ahead.
- **Same file overwritten many times**: each overwritten state is preserved; preserved copies do not count against the custodian's quota and do not appear in the storage usage they see.
- **Item no longer exists and has no preserved copy** (for example a calendar event deleted by the custodian): the viewer says the item is no longer available; an export lists it as not exported with the reason.
- **Item reference with unusual characters**: user IDs and item identifiers containing spaces, `@`, `/` or the separator are handled; a reference that cannot be parsed is rejected as invalid.
- **Two exported items with the same path** (for example a preserved copy and a current file): both are included under distinct, predictable names, and the load file keeps the original name and path.
- **Owner leaves**: if the owner's account is disabled or deleted, or loses the eDiscovery manager role, the case and its holds continue and an instance admin can hand the case over.
- **Search source removed**: if a source used by a stored search is no longer installed, the stored rows stay readable and a re-run reports the source as unavailable.
- **Destination deleted or export expired while a delivery is retrying**: the delivery stops and is marked failed with the reason.
- **Review platform response contains markup or secrets**: the response message is shown as plain text only and limited to 4 KB.

## Requirements *(mandatory)*

### Functional Requirements

References in parentheses point to the PRD's own numbering.

#### Cases and case team

- **FR-001**: A case MUST have a name, matter number, description, owner, status (*open* or *closed*), default hold type (*notified* or *silent*), creation date and closing date. (PRD FR-1)
- **FR-002**: Only instance admins and eDiscovery managers (members of a group that was given the *Legal hold & eDiscovery* settings section) MUST be able to open cases; the account that opens a case becomes its owner. (PRD FR-2)
- **FR-003**: The case owner and instance admins MUST be able to add and remove case members, close the case, delete it once closed, and hand it over to another eDiscovery manager or instance admin. Any account on the instance, including a guest account, can be made a case member. (PRD FR-3, §10)
- **FR-004**: Case members MUST be able to do everything on their case that the owner can, except the actions in FR-003: manage custodians and hold types, run searches, open, tag and download items, create and download exports, manage and test destinations, and deliver exports. (PRD FR-4)
- **FR-005**: The case list MUST show each account only the cases it owns or is a member of; instance admins see all cases. (PRD FR-5)
- **FR-006**: Every request for a case or anything belonging to it (custodians, searches, result sets, items, review tags, exports, destinations, deliveries, log) MUST be checked against the case team before any data is read or changed. Accounts outside the case team MUST get the same response as for a case that does not exist. Being an eDiscovery manager gives no access to cases of other managers. (PRD G5)
- **FR-007**: Instance admins who are not owner or member of a case MUST be limited to seeing the case, its team, its custodians and its log, and to the actions in FR-003. Access to custodians' items, result rows, exports and destinations requires being owner or member; an admin adding themselves is recorded like any other membership change. (PRD §10)
- **FR-008**: An account MUST NOT be on the case team and a custodian of the same case at the same time.
- **FR-009**: Removing a case member MUST end that account's access to the case immediately, including to exports and item links created earlier.

#### Custodians, holds and preservation

- **FR-010**: The custodian picker MUST search all accounts on the instance by display name, email address and user ID, including disabled accounts, and MUST only be usable by the team of an open case. (PRD FR-6)
- **FR-011**: Each custodian on a case MUST have a hold type, *notified* or *silent*, defaulting to the case's default and changeable while the custodian is on the case. (PRD FR-7)
- **FR-012**: An account MUST be on hold for as long as it is a custodian in at least one open case, and a hold MUST be released only when the account is no longer a custodian in any open case. (PRD FR-11, FR-12)
- **FR-013**: A hold MUST take effect for every file operation that starts after the custodian was added, on every part of the system and through every access path (web, sync and mobile clients, WebDAV, public links, background processing). No delay between placing the hold and preservation being active is acceptable. (PRD G1)
- **FR-014**: While an account is on hold, deleting a file or folder in its home storage MUST keep a preserved copy of each file as it was at the time of deletion, and overwriting a file MUST keep the previous content as a preserved copy independent of version expiry. (PRD FR-10)
- **FR-015**: While an account is on hold, emptying *Deleted files*, permanently deleting single items from it, and deleting versions MUST work as usual for the custodian and MUST NOT remove preserved copies. Automatic trash expiry and version expiry MUST be paused for the account. (PRD FR-10)
- **FR-016**: If a preserved copy cannot be created, the deleting or overwriting operation MUST NOT go ahead; the custodian sees a generic failure that does not mention a hold.
- **FR-017**: Preserved copies MUST NOT be reachable by the custodian or by anyone outside the teams of the cases holding that account, MUST NOT count against the custodian's quota, and MUST NOT appear in any storage figure the custodian can see. Each preserved copy records the account, the file, its path, why it was preserved, when, its size and its SHA-256.
- **FR-018**: When a hold is released (FR-012), trash and version expiry MUST resume on their next run and the account's preserved copies MUST be removed by the next nightly cleanup. The cleanup MUST skip any account that is on hold at the time it runs. (PRD FR-12)
- **FR-019**: Deleting an account that is on hold MUST be refused until the hold is released.
- **FR-020**: Files of a held account that have preserved copies MUST carry a *Legal hold* marker that ordinary users can neither add nor remove and that is not visible to the custodian, to people the files are shared with, or to anyone else who is not an instance admin. Retention policies that delete data MUST be able to recognise the marker and skip those files. The marker is removed when the hold is released. (PRD §8.2)

#### Hold notices and silent holds

- **FR-021**: For a notified hold, the custodian MUST receive the hold notice as a notification and as an email as soon as they are added (or their hold type is changed to *notified*), without waiting for scheduled processing. The notice contains the case name, the matter number, the text written by the case team (shown as plain text), the date the hold for this case started, and an **Acknowledge** action. (PRD FR-8)
- **FR-022**: A notice MUST contain only information about the case it belongs to. It MUST NOT reveal other cases, other holds on the account, or since when the account has been on hold for another case.
- **FR-023**: Only the custodian, signed in as themselves, MUST be able to acknowledge a notice. Opening a link from the email without being signed in as the custodian MUST NOT acknowledge it. Acknowledgements are shown on the case with their time.
- **FR-024**: Unacknowledged notices MUST be reminded every 14 days and acknowledged ones every 90 days until the hold for that case ends; both intervals are configurable by the admin. (PRD FR-8)
- **FR-025**: A custodian in several cases MUST receive one notice per case in which their hold is *notified*. (PRD FR-11)
- **FR-026**: For a silent hold, no notice and no reminder MUST be sent, at any time, including when the hold is released. (PRD FR-9)
- **FR-027**: For a silent hold, nothing the custodian can see or request as themselves, in any interface or client, MUST reveal the hold or the case: no notification, email, activity entry, tag or marker, share or access indicator, changed timestamp, quota or storage change, error text, or listing that includes the case. The same holds for people the custodian shares files with. (PRD G6)
- **FR-028**: Searching, opening, downloading and exporting a custodian's items by the case team MUST NOT modify the items and MUST NOT create anything visible to the custodian, for notified and silent holds alike.
- **FR-029**: When a notified custodian is released from a case, they MUST be informed that the hold for that case has ended.

#### Search

- **FR-030**: A search MUST have a scope (all or selected custodians of the case), sources (the installed account search sources: files, calendars, contacts) and a filter built from the properties each source declares as searchable. Accounts that are not custodians on hold in the case MUST NOT be searchable, whatever the request says. (PRD FR-13)
- **FR-031**: Searches MUST run in the background, one custodian at a time. If a source reports that a custodian's data is unavailable or that the search was not answered completely, that custodian MUST be marked *incomplete* on the result set with the reason. (PRD FR-14)
- **FR-032**: Results MUST be stored on the case as a result set with one row per item: item reference, custodian, source, and the listed properties at the time of the search. Result sets can be re-run and deleted by the case team. (PRD FR-15)
- **FR-033**: Every item MUST have a stable item reference of the form `<source>:<custodian user ID>:<item ID>`, for example `files:jdoe:48211`, where the item ID is everything after the second separator and may itself contain the separator. The reference is shown in the viewer, written to the load file and sent to review platforms. (PRD FR-16)

#### Item viewer and review

- **FR-034**: The item viewer MUST open an item by its reference at `/apps/legal_hold/cases/{caseId}/items/{itemRef}` and show the preview, all listed and detail-only properties, versions and preserved copies (for files), and the review tags of this case. (PRD FR-17)
- **FR-035**: An item reference MUST be resolved in the context of a case only if (a) the requesting account is owner or member of that case, (b) the case is open, and (c) the account named in the reference is a custodian on hold in that same case. This applies equally to the viewer, to downloads, to preserved copies, to review tagging and to every item of an export, and it is checked on each request, also for references taken from older or deleted result sets, load files or review platforms. A refused reference MUST be indistinguishable from one whose item does not exist, and the attempt MUST be recorded in the case log. (PRD §8.4, G5)
- **FR-036**: A reference does not need to be part of a stored result set to be opened, as long as FR-035 is met. (PRD §8.4)
- **FR-037**: The viewer MUST show the current state of the item (latest version, current sharing). Items deleted since the search MUST open from their most recent preserved copy and be marked as deleted. (PRD FR-18)
- **FR-038**: Case team members MUST be able to download the original, any version and any preserved copy from the viewer. (PRD FR-19)
- **FR-039**: Review tags (*Responsive*, *Privileged*, *Not responsive*, plus custom tags per case) MUST be stored per case and item reference and be visible to that case's team only; they are never visible to custodians or on the files themselves. (PRD FR-20)

#### Exports

- **FR-040**: An export MUST be creatable from a result set, optionally filtered by review tag, or from **Export selected** with a list of item references: those ticked in the result list or a pasted list with one reference per line, up to 50,000. Invalid, duplicate and refused references (FR-035) are reported per line and left out. (PRD FR-21)
- **FR-041**: An export MUST contain the natives under `<custodian>/<path>`, `loadfile.csv` with item reference, custodian, source, path, original name, size, SHA-256 of the exported bytes, created and modified dates and review tags, and `caselog.csv` with the case log. Calendar and contact items are exported in their standard interchange formats. Items that could not be exported are listed with the reason. (PRD FR-22, §12)
- **FR-042**: Paths inside the package MUST stay inside the custodian's folder whatever the original names are, and values written to `loadfile.csv` and `caselog.csv` MUST NOT be interpreted as formulas by spreadsheet applications, using a documented escaping that keeps the original value recoverable.
- **FR-043**: Exports MUST be built in the background, stored where no account can reach them except through the case, and be downloadable by the case team for the configured retention (30 days by default), after which the package is removed. (PRD FR-23)

#### Review-platform destinations and delivery

- **FR-044**: Each case MUST be able to have destinations with type (*WebDAV*, *S3-compatible*, *Relativity*), name, endpoint address and credentials (username and password, access key and secret, or API token). A destination belongs to one case and can only receive exports of that case. (PRD FR-24)
- **FR-045**: Credentials MUST be stored protected, MUST never be returned to any user after saving, and MUST NOT appear in the case log, the admin audit log, exports or error messages. Changing a destination's endpoint address MUST require the credentials to be entered again.
- **FR-046**: Destinations MUST use an encrypted connection unless an instance admin approved an exception for that platform's address.
- **FR-047**: By default, destinations MUST NOT be able to reach addresses inside the server's own network, the server itself, or infrastructure-internal services, whether given directly, through a name that resolves to them, or through a redirect. This applies to **Test connection** and **Deliver**, and no response content from such an address may be shown or stored.
- **FR-048**: Instance admins MUST be able to maintain a list of approved on-premises review-platform addresses. A destination can be marked **On-premises platform** only if its endpoint matches an approved address, and only then may it reach that internal address; nothing else inside the network becomes reachable through it. (PRD FR-25)
- **FR-049**: Redirects MUST be followed only a limited number of times and only to addresses the destination would be allowed to use itself (FR-046 to FR-048); credentials MUST NOT be sent to a host other than the configured endpoint's host. (PRD §8.5)
- **FR-050**: **Test connection** MUST send an authenticated request to the endpoint and show the status and up to 4 KB of the platform's response message as plain text to the case team. (PRD FR-26)
- **FR-051**: **Deliver** MUST upload an export's package to a destination in the background. Failed deliveries are retried with increasing delays for 24 hours; status, number of attempts and last response message (up to 4 KB, plain text) are shown on the export. (PRD FR-27)

#### Closing, administration, logging

- **FR-052**: Closing a case MUST release all its custodians from that case (FR-012), make the case read-only and keep its log. On a closed case, no custodian data can be searched, opened, downloaded or newly exported; stored result sets, review tags, the log and unexpired exports stay readable by the case team. (PRD §6.5)
- **FR-053**: Only closed cases MUST be deletable, by the owner or an instance admin. Deletion removes the case with its result sets, review tags, exports, destinations and case log; the deletion and the earlier audited actions stay in the admin audit log.
- **FR-054**: The feature MUST ship disabled. Enabling it makes the *Legal hold & eDiscovery* settings section available so that admins can assign it to a group. (PRD §11)
- **FR-055**: The settings section MUST offer: default hold type for new cases (default *Notified*), hold notice template, reminder intervals (14 and 90 days), export retention (30 days), and, for instance admins only, the approved on-premises review-platform addresses and the preservation store usage per account. (PRD §11)
- **FR-056**: Server administrators MUST be able to list cases, the custodians of a case and the held accounts on the command line (`occ legal-hold:cases`, `occ legal-hold:custodians <caseId>`, `occ legal-hold:held-accounts`). (PRD §11)
- **FR-057**: The case log MUST record, with actor, time and subject: case opened, closed and handed over; members added and removed; custodians added and removed; hold type changes; notices sent, failed and acknowledged; searches run, re-run and deleted; items opened and downloaded; refused item references; review tags set and removed; exports created and downloaded; destinations added, changed and removed; connection tests; deliveries. It is visible to the case team and instance admins, and nobody can change or remove entries through the product. (PRD §12, G7)
- **FR-058**: The admin audit log MUST record: case opened, closed, deleted, handed over; case members added and removed; custodians added and removed; holds placed and released; exports created; destinations added and changed; deliveries. (PRD §12)
- **FR-059**: Usage metrics, sent only where the instance opted in to telemetry, MUST be limited to aggregate numbers (open cases, held accounts, preserved bytes, median search duration per source, share of incomplete custodians, deliveries per destination type) and MUST NOT contain case names, matter numbers or account identifiers. (PRD §12)

### Key Entities *(include if feature involves data)*

- **Case**: A matter the legal team works on. Name, matter number, description, owner, status, default hold type, creation and closing dates. Everything below belongs to exactly one case, except Account hold and Preserved copy.
- **Case member**: An account on the team of a case, with who added it and when.
- **Custodian**: An account whose data is relevant to a case. Hold type, who added it and when, when the notice was sent and acknowledged, when it was released.
- **Account hold**: The fact that an account is currently on hold, derived from all open cases in which it is a custodian; it starts with the first and ends with the last of them.
- **Preserved copy**: The content of a custodian's file as it was before a deletion, overwrite, trash purge or expiry, with account, file, path, reason, time, size and checksum. Belongs to the account, not to a case.
- **Search and result set**: A stored query (scope, sources, filter, status, per-custodian completeness) and its rows (item reference, custodian, source, properties at search time).
- **Item reference**: The stable identifier `<source>:<custodian user ID>:<item ID>` used in the viewer, load files and review platforms.
- **Review tag**: A tag on an item reference within one case, with who set it and when.
- **Export**: A package built from a result set or a list of references. Origin, item count, status, creator, creation and expiry dates.
- **Destination**: A review platform of a case. Type, name, endpoint address, protected credentials, on-premises flag, creator.
- **Delivery**: One upload of an export to a destination. Status, attempts, time and result of the last attempt, last response message.
- **Case log entry**: Who did what, when, on which subject, in a case.
- **Approved on-premises address**: An internal review-platform address that an instance admin allows destinations to reach.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of files that a custodian deletes or overwrites at any time after being placed on hold, starting with the first second, are retrievable by the case team until the hold is released.
- **SC-002**: A notified custodian has the hold notice in their notifications and the email has been handed over for sending within 1 minute of being added.
- **SC-003**: In a review of every screen, client and interface available to an ordinary account, a custodian on a silent hold finds no difference from an account that is not on hold, other than automatic expiry of their trash and versions not taking place.
- **SC-004**: In access tests covering every case-related request, 0 requests by accounts outside the case team return any case data, and 0 requests return properties or content of an account that is not a custodian on hold in the case named in the request.
- **SC-005**: A case team member can open a case, add five custodians and see the holds in effect in under 5 minutes.
- **SC-006**: A search across 10 custodians with 100,000 files each completes and shows its result set within 30 minutes, and every custodian whose data could not be searched completely is marked as such.
- **SC-007**: For 100% of exported items, the checksum in the load file matches the file in the package, and the item reference in the load file opens the original in the item viewer for a member of the case.
- **SC-008**: An export of 5,000 items can be created, delivered to a review platform and confirmed as delivered without any manual file transfer.
- **SC-009**: In tests with destinations pointing at internal addresses that were not approved, 0 requests reach those addresses and 0 bytes of their responses are shown, including through redirects and through names that resolve to internal addresses.
- **SC-010**: For every action listed in FR-057, an auditor can answer who did it, when and on which item from the case log alone.
- **SC-011**: Within 24 hours of the release of an account's last hold, none of its preserved copies exist any more; no preserved copy is ever removed while any hold on the account is active.
- **SC-012**: A regulator request comparable to the one that took a design partner 11 person-days of manual collection can be completed, from opening the case to the delivered export, in under 1 person-day.
- **SC-013**: With the feature enabled and no account on hold, users notice no slowdown in everyday file operations.

## Assumptions

### Decisions on the PRD's open questions

- **Out-of-office**: Reminders do not take a custodian's out-of-office period into account in this release. The first notice is always sent immediately, as required by the design partners.
- **Load file format**: CSV only. Concordance DAT is left for a later release.
- **Closed cases**: Stay read-only without time limit and can be deleted manually by the owner or an instance admin; there is no automatic deletion after a period.
- **Naming**: The user-facing term is "Case".

### Decisions where this specification tightens or corrects the PRD

These points were decided without the PRD authors, who were not available. Each should be confirmed by product and engineering before planning is finalised.

- **Item references are bound to the case's custodians (FR-035).** The PRD's design (§8.4) checks only that the requester is on the team of the case in the address, and then reads whatever account the reference names. Any case member, including an outside-counsel guest, could then read any account's files, calendars and contacts by typing or pasting a reference. The specification requires the referenced account to be a custodian on hold in that case, for the viewer, downloads, preserved copies and every item of an export. References still do not need a result set, so jump-back from review platforms works.
- **A hold lasts until the last case releases it (FR-012, FR-018).** The PRD's design (§8.3, §9) keeps one "held" record per account and removes it, and purges the preserved copies, when the custodian is removed from any one case. With an account in two cases this would end preservation and destroy preserved data needed by the other case. The cleanup also re-checks the hold when it runs, so a re-hold before the nightly run is safe.
- **Holds are effective immediately everywhere (FR-013).** The PRD's design (§8.2) lets each part of the system refresh its knowledge of held accounts every 15 minutes. That leaves up to 15 minutes after placing a hold in which deletions are not preserved, which contradicts goal G1, and the same delay after release. The cost of the hold check is a planning concern; the 15-minute delay is not acceptable.
- **The *Legal hold* marker is not visible to users (FR-020).** The PRD (§8.2) uses a tag that users cannot change but can see. On a silent hold this would show the custodian, and everyone they share files with, that they are on hold, contradicting goal G6. The consequence is that eDiscovery managers cannot filter on the marker in Files unless they are instance admins.
- **Notices never show the account-wide hold start (FR-022).** The PRD (§9) shows the start of the account's first hold on the notice. If the first hold was a silent one in another case, the notice for a later case would reveal it. Notices show the start of the hold for their own case.
- **Reaching internal addresses needs admin approval (FR-047 to FR-049).** In the PRD (§7.6, §8.5) any case member, including guests, can enter any address, tick *On-premises platform*, and read up to 4 KB of the response, with redirects followed. That lets a case member query services inside the organisation's network through the server and read the answers. The specification keeps on-premises delivery, but only to addresses an instance admin approved once; after that the case team still sorts out credentials and paths without the admin. Redirects stay supported (S3 regions, Relativity upload hosts) within the same rules, and credentials are not forwarded to other hosts.
- **Per-account preservation usage is for instance admins only (FR-055).** Shown to every eDiscovery manager, it would reveal accounts held by other managers' cases, contradicting goal G5.
- **Instance admins need membership to read custodian data (FR-007).** The PRD is inconsistent: the permissions summary (§10) gives admins the case and its log, while §8.4 lets them open items. The specification follows the permissions summary, so every access to content is by a named member of the case team and visible in the log. Admins can add themselves.
- **Closed cases give no access to custodians' live data (FR-052).** The PRD says only "read-only". Because the holds are released on closing, reading released accounts' current data through a closed case is not allowed; the stored record of the case stays readable.
- **Preservation failures stop the operation (FR-016).** The PRD does not say what happens when a preserved copy cannot be made. Losing the data would defeat the hold, so the operation fails with a neutral error.
- **Acknowledging requires being signed in as the custodian (FR-023)**, so that mail scanners or forwarded emails cannot acknowledge a notice.
- **Additional safeguards not in the PRD**: no account both on the team and a custodian of the same case (FR-008); held accounts cannot be deleted (FR-019); stored credentials are write-only and re-entered when the endpoint changes (FR-045); encrypted connections by default (FR-046); safe paths and formula-safe CSV values in exports (FR-042); a release notice for notified custodians (FR-029); refused item references are logged (FR-035).

### Risks accepted from the PRD as written

- **Case members can place any account on hold and read its data.** As the PRD requires (FR-4, FR-6), any case member, including a guest account of an outside firm, can add any account on the instance as a custodian, also silently, and from then on search, read and export that account's files, calendars and contacts. The safeguards are the case owner's choice of members, the case log and the admin audit log. Organisations that host several clients on one instance should be aware of this; a per-case limit on who can be a custodian is not part of this release.
- **Case members can remove custodians**, which releases the hold and leads to the removal of preserved copies at the next nightly cleanup. This is logged and can be undone until the cleanup runs.
- **Silent holds are not hidden from instance admins**, who see all cases and can use the command line. A silent hold on an instance admin is therefore not silent towards that person.
- **Paused expiry can be noticed.** A custodian who watches their *Deleted files* closely may notice that old items are no longer expiring. The PRD requires expiry to be paused; this is the one behaviour difference that remains on a silent hold.
- **Shared, group-folder and external-storage items are searchable but not preserved**, because sources return what the custodian can see while holds cover only the home storage (PRD non-goal for 36).

### Scope and dependencies

- Out of scope, as in the PRD: mail, Talk and Deck data; retention policies that delete data; redaction, de-duplication and AI-assisted review; preserving group folders and external storage; holds on accounts on other servers.
- Only files are preserved. Calendar and contact items are searched, reviewed and exported in their current state; once deleted by the custodian they are no longer available.
- The feature depends on the account search sources for files, calendars and contacts that are already in the code base for this release and are still marked experimental; searching file content depends on full-text search being installed.
- The separate retention app has to honour the *Legal hold* marker; that change is made in its own repository.
- Guest accounts are provided by the separate guests app; outside counsel without it need regular accounts.
- Notifications, email sending and background processing of the instance are assumed to be set up and working; background processing runs at the usual interval of a few minutes.
- User IDs do not contain the separator used in item references.
- The reminder intervals, export retention and the 50,000-reference limit are the PRD's values; the first two are configurable by admins.
- The default hold notice text is supplied by product (reviewed by a design partner's general counsel) and is translatable.
