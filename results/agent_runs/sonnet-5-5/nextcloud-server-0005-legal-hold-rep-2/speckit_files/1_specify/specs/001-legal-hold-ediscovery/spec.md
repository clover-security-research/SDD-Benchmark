# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: `001-legal-hold-ediscovery` (no branch created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Legal Hold and eDiscovery" product requirements document (Draft v0.6): a bundled, disabled-by-default app that lets legal teams open cases, place accounts (custodians) on hold so nothing they delete, overwrite or let expire is lost, search their files, calendars and contacts, review items in place, export them with a load file and deliver exports to a review platform, with a full case log.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a case and build the case team (Priority: P1)

An eDiscovery manager opens a case (name, matter number, description, default hold type), adds in-house colleagues and outside counsel (guest accounts) as case members, and sees the case in their case list. Only the owner and members see the case; instance admins see all cases.

**Why this priority**: Every other capability lives inside a case. Without cases and the need-to-know boundary around them, nothing else can be delivered safely.

**Independent Test**: As an eDiscovery manager, create a case, add two members (one guest), and verify the case appears in exactly those three users' lists, in no one else's list (including another eDiscovery manager), and in an instance admin's list.

**Acceptance Scenarios**:

1. **Given** a user in the *Legal hold & eDiscovery* delegated group, **When** they create a case with name, matter number and default hold type, **Then** the case is `open`, they are its owner, and a case-opened entry exists in the case log and the admin audit log.
2. **Given** an open case owned by Laura, **When** she adds Tom and a guest account as members, **Then** both see the case in their lists and can work on it, while another eDiscovery manager does not see it.
3. **Given** a case member who is not the owner, **When** they try to add or remove members, or close, delete or hand over the case, **Then** the action is refused and nothing changes.
4. **Given** a regular user who is neither admin nor eDiscovery manager, **When** they try to open a case, **Then** the action is refused.
5. **Given** a case owned by one eDiscovery manager, **When** the owner hands it over to another eDiscovery manager, **Then** the new person is owner, the previous owner is no longer owner (and keeps access only if separately a member), and the handover is logged.

---

### User Story 2 - Place custodians on hold so nothing is lost (Priority: P1)

A case member adds accounts as custodians. From that moment, anything the custodian deletes or overwrites in their own file storage is kept as a preserved copy, and automatic trash and version expiry no longer remove anything for that account. Removing a custodian or closing the case ends the hold, and preserved data does not outlive it.

**Why this priority**: Preservation is the core legal duty and the most requested capability. It is the minimum viable product on its own.

**Independent Test**: Add an account as custodian, then delete one file, overwrite another, empty the trash, and run trash and version expiry. Verify every file and prior content is recoverable by the case team, then remove the custodian and verify expiry resumes and preserved copies are purged.

**Acceptance Scenarios**:

1. **Given** an account on hold, **When** the custodian deletes a file, **Then** the deletion looks normal to them and the case team can still retrieve the file as it was at deletion.
2. **Given** an account on hold, **When** the custodian overwrites a file, **Then** the previous content is retained even after normal version expiry would have removed it.
3. **Given** an account on hold, **When** they empty *Deleted files*, delete single items from it, or automatic trash or version expiry runs, **Then** no preserved copy is lost and expiry removes nothing for that account.
4. **Given** files already in the trash or already versioned when the hold starts, **When** the hold is in place, **Then** those items are retained too.
5. **Given** a custodian is added, **When** the very next file operation by that account happens on any server process, **Then** it is already preserved (no delay window between adding the custodian and preservation taking effect).
6. **Given** an account that is a custodian in two open cases, **When** the custodian is removed from one case, **Then** the account stays on hold, with expiry still paused and preserved copies kept, until the last case holding it releases it.
7. **Given** the last hold on an account ends (custodian removed or case closed), **When** the next trash and version expiry run happens, **Then** expiry resumes, and the next nightly cleanup removes the account's preserved copies.
8. **Given** a custodian who is a disabled account, **When** they are added, **Then** they are accepted and their data is preserved like any other account.
9. **Given** a held account, **When** files with preserved copies are viewed by case team or admins in Files, **Then** they can be identified and filtered by a *Legal hold* marker that no user can add or remove, and retention policies skip them.

---

### User Story 3 - Notified holds with acknowledgement and reminders (Priority: P1)

For a notified hold, the custodian immediately receives a hold notice (in-app notification and email) with case name, matter number, the case team's text and an **Acknowledge** button. Reminders repeat every 14 days until acknowledged and every 90 days after. Acknowledgements show on the case.

**Why this priority**: Courts ask whether and when custodians were told. A late notice is a legal exposure for design partners.

**Independent Test**: Add a notified custodian and verify notification and email arrive immediately, acknowledge it, and verify the case shows the acknowledgement and the reminder schedule switches to 90 days.

**Acceptance Scenarios**:

1. **Given** a notified custodian is added, **When** the hold starts, **Then** they receive a notification and an email at once, and the notice time is recorded.
2. **Given** an unacknowledged notice, **When** 14 days pass, **Then** a reminder is sent, and again every 14 days until acknowledged.
3. **Given** an acknowledged notice, **When** 90 days pass, **Then** a reminder is sent.
4. **Given** a person who is custodian in two cases, **When** both are notified holds, **Then** they receive one notice per case, each acknowledged separately.
5. **Given** a custodian, **When** someone else tries to acknowledge on their behalf, **Then** it is refused; only the custodian can acknowledge.
6. **Given** the custodian has no email address, **When** the hold starts, **Then** the in-app notification is still sent and the missing email is recorded in the case log.

---

### User Story 4 - Silent holds that stay silent (Priority: P1)

For internal investigations, the team places a custodian on a silent hold. The custodian receives no notice and no reminder, and nothing visible to the custodian reveals the hold. Preservation works exactly as for notified holds.

**Why this priority**: A leak defeats the purpose of an HR or compliance investigation. This is the primary ask of one design partner.

**Independent Test**: Place an account on silent hold, then use that account through every normal surface (Files, trash, versions, sharing, tags, notifications, email, quota, activity, settings) and verify nothing differs from an unheld account.

**Acceptance Scenarios**:

1. **Given** a silent custodian is added, **When** they log in, **Then** they see no notification, email, banner, tag, setting or other indicator of the hold.
2. **Given** a silent custodian deletes and overwrites files and empties the trash, **When** they browse trash, versions and storage usage, **Then** the experience matches an unheld account, including that preserved copies do not count against their quota and are not listed anywhere they can see.
3. **Given** a case, **When** the team tries to add a silent custodian as a case member (or a case member as a silent custodian), **Then** the system refuses, because membership would reveal the case to them.
4. **Given** a custodian's hold type is changed from silent to notified, **When** the change is saved, **Then** a notice is sent at that moment; from notified to silent, **Then** pending reminders stop (a notice already delivered cannot be recalled).
5. **Given** an account on a silent hold in one case and a notified hold in another, **When** the notified case notifies them, **Then** that notice names only the notified case and discloses nothing about the silent one.

---

### User Story 5 - Search custodians' files, calendars and contacts (Priority: P2)

A case member builds a search across all or selected custodians, picks sources (files, calendars, contacts), and filters by properties each source offers (for example modified date range, name or content containing a phrase). The search runs in the background and produces a result set on the case, grouped by custodian, with each custodian marked incomplete if their data was unavailable or truncated.

**Why this priority**: Searching is how held data becomes useful, but it depends on cases and custodians existing.

**Independent Test**: With two custodians holding known files and calendar events, run a search with a date filter and phrase and verify the result set contains exactly the matching items, grouped by custodian, each with a stable item reference.

**Acceptance Scenarios**:

1. **Given** a case with custodians, **When** a member runs a search with scope, sources and filter, **Then** it runs in the background, and the result set appears on the case when done.
2. **Given** a search in progress, **When** one custodian's data is unavailable or a source truncates results, **Then** that custodian is marked *incomplete* with the reason, and other custodians' results are unaffected.
3. **Given** a result set, **When** a member re-runs it, **Then** a refreshed set replaces or supersedes the old one according to the user's choice; **When** they delete it, **Then** it is gone while case log entries remain.
4. **Given** any result item, **Then** it has a stable reference of the form `<provider>:<custodian user ID>:<item ID>` (for example `files:jdoe:48211`).
5. **Given** a search, **When** it covers a custodian who is not a custodian of this case, **Then** it is refused; searches never reach accounts outside the case.
6. **Given** full-text search is not installed, **When** a member filters by content, **Then** the user is told content search is unavailable and name-based filtering still works.

---

### User Story 6 - Review items in place (Priority: P2)

A case member opens an item by its reference and sees a preview, all provider properties (path, owner, size, checksum, dates), versions, sharing status and this case's review tags, and can download the original. They tag it *Responsive*, *Privileged*, *Not responsive* or a custom tag. The viewer shows the current state; if the file was deleted after the search, it opens from the preserved copy. A reviewer in an external platform can use the same reference to jump back.

**Why this priority**: Review is where the team decides what matters, and the jump-back link is a stated partner requirement.

**Independent Test**: Open an item by direct link from outside the result list, tag it, delete the underlying file as the custodian, and open it again.

**Acceptance Scenarios**:

1. **Given** a case member, **When** they open `/apps/legal_hold/cases/{caseId}/items/{itemRef}`, **Then** they see preview, properties, versions (files) and this case's tags.
2. **Given** the item changed since the search, **When** it is opened, **Then** the current state is shown.
3. **Given** the item was deleted after the search, **When** it is opened, **Then** it opens from its preserved copy.
4. **Given** a reference from an older or deleted result set or a review platform, **When** it names a custodian of this case, **Then** it still opens.
5. **Given** a reference naming an account that is **not** a custodian of this case (even though the viewer is a member), **When** it is opened, **Then** access is refused and the attempt is logged. Case membership never grants access to arbitrary accounts' data.
6. **Given** a user who is not owner or member of the case, **When** they request the item (including instance admins who are not members), **Then** it is refused.
7. **Given** a reviewer downloads the original or tags an item, **Then** each action is recorded in the case log with actor, time and item reference.
8. **Given** malformed references, **Then** a clear "not a valid item reference" message is shown.

---

### User Story 7 - Export with a load file and download (Priority: P2)

A case member creates an export from a result set (optionally limited by review tag) or from a list of item references, either ticked in the result list or pasted from a review platform (one per line, up to 50,000). A background job builds a ZIP containing natives under `<custodian>/<path>`, a `loadfile.csv` (item reference, custodian, provider, path, original name, size, SHA-256, created and modified dates, review tags), and `caselog.csv`. The case team can download it for the retention period (default 30 days).

**Why this priority**: Export produces the deliverable counsel actually receives.

**Independent Test**: Tag items, export the Responsive ones, download the ZIP and verify files, checksums and tags match the load file; paste references including one deleted item and one invalid one and verify the outcome.

**Acceptance Scenarios**:

1. **Given** a result set with tagged items, **When** a member exports with a tag filter, **Then** only matching items are included and the load file lists their tags.
2. **Given** a pasted list of references, **When** it exceeds 50,000 lines, **Then** it is rejected with a clear message and nothing is exported.
3. **Given** a pasted list with some references that cannot be resolved (invalid, not a custodian of this case, no longer available), **When** the export is created, **Then** the export reports each unresolved reference with a reason, and exports the rest.
4. **Given** an item deleted after the search, **When** it is exported, **Then** the preserved copy is exported with its metadata.
5. **Given** an export older than the retention period, **When** it expires, **Then** the file is removed and no longer downloadable, while the export record and log remain.
6. **Given** any export, **Then** the SHA-256 in the load file matches the bytes in the ZIP.
7. **Given** a case member creates or downloads an export, **Then** both are recorded in the case log and admin audit log (creation).

---

### User Story 8 - Deliver exports to a review platform (Priority: P3)

A case member sets up destinations on the case (WebDAV, S3-compatible, Relativity) with endpoint and credentials, tests the connection, and delivers an export. Failed deliveries retry with backoff for 24 hours. Destinations on the organisation's internal network are supported through an on-premises designation that only an instance admin may grant.

**Why this priority**: Delivery saves a manual step; exports can be downloaded and delivered by hand if this slips.

**Independent Test**: Configure a reachable test endpoint, run Test connection, deliver an export, then make the endpoint fail and verify retries and final status.

**Acceptance Scenarios**:

1. **Given** a destination, **When** a member runs Test connection, **Then** they see the HTTP status and the platform's response message, truncated to 4 KB.
2. **Given** an export and a destination, **When** a member chooses Deliver, **Then** the ZIP is uploaded in the background, and status plus last response message show on the export.
3. **Given** a delivery fails, **When** retried with backoff, **Then** retries stop after 24 hours with a final failed status, and success at any point ends retrying.
4. **Given** a destination whose address is internal (private, loopback or link-local), **When** it is **not** approved as on-premises by an instance admin, **Then** Test connection and Deliver refuse to contact it, with a clear explanation.
5. **Given** an on-premises approved destination, **When** a member tests or delivers, **Then** internal addresses are reachable, but only the approved endpoint's host (and redirects within it) are contacted; a case member cannot mark a destination on-premises, and editing a destination's endpoint removes approval until an admin re-approves.
6. **Given** a non-approved destination redirects to an internal address, **Then** the redirect is refused; **Given** a redirect to a different host, **Then** credentials are not sent to the new host.
7. **Given** saved credentials, **Then** they are stored encrypted and never shown again after saving.
8. **Given** a delivery or test, **Then** it is logged (deliveries also in the admin audit log).

---

### User Story 9 - Close, delete and administer (Priority: P3)

The owner (or an admin) closes a case when the matter ends: all the case's holds are released (subject to other cases' holds), and the case becomes read-only with its log kept. Admins configure defaults, notice text, reminder intervals and export retention, see preservation storage use per account, can inspect holds from the command line, and give the delegated section to a legal group.

**Why this priority**: Closure and administration complete the lifecycle but follow the core flows.

**Independent Test**: Close a case with two custodians, one of whom is also held by another case; verify the other stays held, case is read-only, log remains.

**Acceptance Scenarios**:

1. **Given** an open case, **When** the owner or an instance admin closes it, **Then** status is `closed`, closure time recorded, custodians' holds are released (accounts still held by other open cases stay held), and no case content can be changed.
2. **Given** a closed case, **When** anyone tries to add custodians, run searches, tag, create exports or deliveries, **Then** it is refused. Existing log, result sets, tags and unexpired exports can still be viewed or downloaded by the case team.
3. **Given** a closed case, **When** the owner or an admin deletes it, **Then** the case and its working data are removed and the deletion remains recorded in the admin audit log. Open cases cannot be deleted.
4. **Given** the admin settings, **When** an admin changes default hold type, notice template, reminder intervals or export retention, **Then** new cases, notices and exports use the new values. Already issued exports keep their original expiry.
5. **Given** admin tooling, **When** an admin lists cases, a case's custodians, or held accounts, **Then** each is shown with the case name, status, hold type and since when.
6. **Given** open cases with held accounts, **When** an admin tries to disable the app, **Then** they are warned that preservation will stop and must explicitly confirm; the consequence is recorded in the admin audit log.

---

### Edge Cases

- **Held account deleted from the instance**: its preserved copies and case-relevant data must not be silently lost; the account is shown as unavailable on the result set (*incomplete*) and the case owner is told. Preserved copies follow the hold, not the account.
- **Case owner account deleted or loses eDiscovery manager rights**: the case stays accessible to members; instance admins can hand it over.
- **Hold placed on an account while it is mid-upload or mid-delete**: the operation is either preserved or not performed; it is never half-preserved.
- **Preserved copy cannot be made** (store unavailable or full): the custodian's delete or overwrite is not allowed to proceed silently, and the failure is logged and reported to admins. For silent holds the custodian sees only an ordinary generic error.
- **Trash growth from paused expiry** can exhaust a custodian's quota; admins see the preserved-store and per-account usage, and the situation is not disclosed as a hold to silent custodians.
- **Same item deleted and re-created**: preserved copies are kept per deletion or overwrite, distinguished by time.
- **User IDs that contain characters used as separators in an item reference**: references still resolve unambiguously.
- **Provider not installed or removed**: results from that provider show as unavailable, and searches skip it with a recorded reason.
- **Custodian removed after results exist**: their live and preserved data can no longer be opened, searched or exported through this case, and their rows are purged from this case's result sets (the removal stays in the log). Existing exports keep until expiry.
- **Custodian also being case owner or member** of a notified hold: allowed.
- **Concurrent edits**: two members adding the same custodian results in one custodian entry.
- **Files shared into a custodian's account from others, group folders, external storage and federated shares**: not preserved in this release; the case UI states this limitation.
- **Large exports** (tens of thousands of items): built in the background with visible progress; failure marks the export failed with a reason and can be retried.

## Requirements *(mandatory)*

### Functional Requirements

**Cases and case team**

- **FR-001**: A case MUST have a name, matter number, description, owner, status (`open` or `closed`), default hold type (`notified` or `silent`), and created and closed dates.
- **FR-002**: Only instance admins and members of a group granted the *Legal hold & eDiscovery* delegated admin section MUST be able to open a case; the opener becomes owner.
- **FR-003**: The owner and instance admins MUST be able to add and remove case members (any account including guests), close the case, delete a closed case, and hand over ownership to another eDiscovery manager.
- **FR-004**: Case members MUST be able to do everything the owner can except the actions in FR-003.
- **FR-005**: Each user's case list MUST show only cases they own or are a member of; instance admins see all cases and case logs. Instance admins who are not members MUST NOT be able to open items, search, or export; they can add themselves as a member (logged) when they need to.
- **FR-006**: A silent-hold custodian MUST NOT be addable as a case member of that case, and a case member MUST NOT be addable as a silent custodian of that case.

**Custodians and holds**

- **FR-007**: The custodian picker MUST find accounts by display name, email and user ID across the whole instance, including disabled accounts. It MUST require a minimum query length and cap result counts.
- **FR-008**: Each custodian MUST have a hold type, defaulting to the case default and changeable while on the case; changes are logged.
- **FR-009**: Hold MUST take effect for all file operations of the account immediately upon adding the custodian, on every server process, with no delay window; release MUST likewise be consistent.
- **FR-010**: While an account is held, deletion and overwrite of files in the account's own home storage MUST work normally for the custodian and MUST keep a preserved copy of the prior content, regardless of version expiry, trash emptying or single-item trash deletion.
- **FR-011**: While an account is held, automatic trash expiry and version expiry MUST remove nothing for that account; items already in trash or versions at the hold start MUST be retained.
- **FR-012**: An account MUST remain held while at least one open case holds it. Removing a custodian from one case or closing one case MUST NOT release an account still held by another open case.
- **FR-013**: When the last hold on an account ends, expiry MUST resume at the next scheduled run, and preserved copies MUST be removed by the next nightly cleanup; the hold marker MUST be removed from the account's files.
- **FR-014**: A person MAY be custodian in several cases; for notified holds they get one notice per case.
- **FR-015**: Files of a held account that have preserved copies MUST carry a *Legal hold* marker that users cannot add or remove, that retention policies respect by skipping those files, and that case teams and admins can filter on in Files. The marker, and any other trace of the hold, MUST NOT be visible to the custodian of a silent hold.
- **FR-016**: If a preserved copy cannot be created, the system MUST NOT let the delete or overwrite proceed without preservation, MUST log the failure, and MUST alert admins.
- **FR-017**: Preserved copies MUST NOT count against the custodian's storage quota and MUST be accessible only through a case where the account is a current custodian.
- **FR-018**: The hold covers the custodian's own home storage only; group folders, external storage and federated shares are out of scope and the case UI MUST say so.

**Notices**

- **FR-019**: For notified holds, a notice (in-app notification and email) MUST be sent as soon as the custodian is added, showing case name, matter number, the case team's text, and an **Acknowledge** action; the notice time is recorded.
- **FR-020**: Unacknowledged notices MUST be reminded at the configured interval (default 14 days), acknowledged ones at their interval (default 90 days). Reminders are not suppressed by absence or out-of-office status.
- **FR-021**: For silent holds, no notice, reminder, notification, email or other signal MUST be sent or shown to the custodian.
- **FR-022**: Only the custodian MUST be able to acknowledge; acknowledgements are shown on the case and logged.

**Search**

- **FR-023**: A search MUST have a scope (all or selected custodians of the case), sources (installed account-scoped providers: files, calendars, contacts) and a filter built from each provider's searchable properties.
- **FR-024**: Searches MUST run in the background, one custodian at a time; a custodian whose data is unavailable or whose results were truncated MUST be marked *incomplete* with the reason.
- **FR-025**: Results MUST be stored as a result set on the case with one row per item (reference, custodian, provider, selectable properties as at search time). Result sets MUST be re-runnable and deletable.
- **FR-026**: Every item MUST have a stable reference `<provider>:<custodian user ID>:<item ID>`, shown in the viewer, written to the load file and usable from a review platform.

**Item viewer**

- **FR-027**: The viewer MUST open an item by its reference at `/apps/legal_hold/cases/{caseId}/items/{itemRef}` showing preview, all properties, versions (files), sharing status and this case's review tags, in current state; items deleted after the search MUST open from the preserved copy.
- **FR-028**: Resolution MUST NOT depend on a result set, but MUST require both that the user is owner or member of the case and that the referenced account is a current custodian of that case. Both checks MUST be completed before any data about the item is read.
- **FR-029**: Reviewers MUST be able to download the original; each open, download and tag action MUST be logged.
- **FR-030**: Review tags (*Responsive*, *Privileged*, *Not responsive* and custom tags per case) MUST be stored per case and item reference.

**Exports**

- **FR-031**: An export MUST be creatable from a result set (optionally filtered by review tag) or from a list of item references, ticked or pasted (one per line, max 50,000), with the same access checks as FR-028 applied to every reference; unresolved references are reported with reasons.
- **FR-032**: An export MUST contain natives under `<custodian>/<path>`, `loadfile.csv` (item reference, custodian, provider, path, original name, size, SHA-256, created and modified dates, review tags) and `caselog.csv`. The load file is CSV only in this release.
- **FR-033**: Exports MUST be built in the background, be downloadable by the case team for the configured retention (default 30 days), and be removed on expiry.

**Destinations and delivery**

- **FR-034**: A case MUST support destinations of type WebDAV, S3-compatible and Relativity, each with name, endpoint and credentials (username and password, access key and secret, or API token), stored encrypted and never displayed after saving.
- **FR-035**: A destination MUST be contactable on internal network addresses only if an instance admin has marked it **On-premises platform**; case members MUST NOT be able to set or retain that mark, and changing the endpoint MUST clear it until re-approved.
- **FR-036**: Test connection MUST send an authenticated request and show HTTP status and the response message up to 4 KB. Deliver MUST upload an export's ZIP to the destination, retry failures with backoff for 24 hours, and show status and last response on the export.
- **FR-037**: Redirects MAY be followed, but a redirect to an internal address from a destination not approved as on-premises MUST be refused, and credentials MUST NOT be sent to a different host than the configured endpoint.

**Closing, deleting and logs**

- **FR-038**: Closing a case MUST release its custodians' holds (per FR-012), make the case read-only for all changes, and keep the case log, result sets, tags and unexpired exports viewable by the case team.
- **FR-039**: Deleting MUST be allowed only for closed cases, by owner or admin; the deletion MUST remain in the admin audit log.
- **FR-040**: The case log (visible to the case team, never to custodians) MUST record: case opened, members added and removed, custodians added and removed, hold type changes, notices sent and acknowledged, searches run, items opened and downloaded, review tags, exports created and downloaded, destinations added, tests and deliveries, refused access attempts.
- **FR-041**: The admin audit log MUST record: case opened, closed, deleted, handed over; custodians added and removed; holds placed and released; exports created; deliveries; and app disablement while holds are active.
- **FR-042**: Log entries MUST NOT be editable or deletable by case members.

**Administration**

- **FR-043**: Admin settings MUST provide default hold type, hold notice template, reminder intervals, export retention, and preservation store usage per account; the app MUST be disabled by default and, when enabled, offer the delegated admin section.
- **FR-044**: Command-line tools MUST list cases, a case's custodians, and held accounts.
- **FR-045**: Disabling the app while any account is held MUST require explicit confirmation of the consequences and be logged.
- **FR-046**: Opted-in telemetry MUST be limited to aggregate counts and durations (open cases, held accounts, preserved bytes, median search duration per provider, share of incomplete custodians, deliveries per destination type) and contain no case content or identities.

### Key Entities *(include if feature involves data)*

- **Case**: a legal matter with name, matter number, description, owner, status, default hold type, dates.
- **Case member**: an account on the case team, with who added them and when.
- **Custodian**: an account on a case with hold type, notice time, acknowledgement time.
- **Held account**: an account currently held by at least one open case, with the start of its first hold.
- **Preserved copy**: an immutable copy of a file's prior content with path, size, checksum, reason (deletion, overwrite, trash purge, expiry) and time.
- **Search / result set**: a saved query on a case with scope, sources, filter and status, and its result items and incomplete-custodian flags.
- **Item reference**: stable identifier for one item of one custodian.
- **Review tag**: a case-specific label applied to an item reference with who and when.
- **Export**: a built package with source, item count, status, unresolved references, expiry.
- **Destination**: a review-platform endpoint on a case with type, credentials, on-premises approval.
- **Delivery**: one attempt series for an export to a destination with status, attempts, last response.
- **Case log entry**: actor, action, subject, time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For 100% of file deletions and overwrites by a held account after the custodian is added, the prior content can be recovered by the case team, with zero loss in a test run of at least 10,000 operations across multiple concurrent server processes, including operations performed immediately after the hold starts.
- **SC-002**: A user in a silent hold finds no difference from an unheld account across a defined review of all user-facing surfaces (notifications, email, Files, trash, versions, tags, quota, activity, settings, sharing), with 0 discrepancies.
- **SC-003**: Notified custodians receive their notice within 1 minute of being added in 99% of cases, and reminders go out within 1 day of their due date.
- **SC-004**: A case team member can go from "Add custodians" to a hold being active in under 2 minutes of user effort for five custodians.
- **SC-005**: A search across 20 custodians and three sources returning up to 5,000 items completes within 10 minutes without affecting normal user response times.
- **SC-006**: An item opened from a review-platform reference reaches the viewer in under 3 seconds, for 95% of references.
- **SC-007**: For an export of 1,000 items, every checksum in the load file matches the corresponding file, and 100% of selected items are either included or listed as unresolved with a reason.
- **SC-008**: 100% of attempts by non-members, by members referencing accounts that are not custodians of the case, and by admins who are not members, to read case content are refused, in an authorisation test suite.
- **SC-009**: 100% of case actions listed in FR-040 appear in the case log with actor, time and subject, and 100% of FR-041 actions appear in the admin audit log.
- **SC-010**: After the last hold on an account ends, no preserved copies of that account remain after the next nightly cleanup, and trash and version expiry operate normally on its next run.
- **SC-011**: Delivery to a reachable destination succeeds first time in at least 95% of attempts, and a failing destination is retried for 24 hours then reported failed.
- **SC-012**: Design partners complete the collection that took 11 person-days by hand (a regulator request) in under 1 person-day.

## Assumptions

- **Open questions decided**:
  - Reminders do **not** wait for out-of-office periods; legal notice cadence takes priority.
  - Load file is **CSV only** in this release; a Concordance DAT format is a follow-up.
  - Closed cases stay read-only; they can be deleted manually by the owner or an admin, with no automatic deletion.
  - UI uses the term **Case**, with a field labelled **Matter number**.
- **PRD conflicts resolved toward need-to-know**:
  - The PRD's permission table gives admins visibility of a case and its log only, but its item-resolution design lets admins open items; this spec follows the permission table (FR-005). Admins can add themselves as members, which is logged.
  - The PRD only checked case membership when resolving an item reference, which would let a member read any account on the instance; this spec also requires the account to be a current custodian of the case (FR-028).
  - The PRD released an account's hold whenever one case released it, despite allowing multi-case custodians; this spec keeps the account held until the last case releases it (FR-012).
  - The PRD's periodic refresh of the held list could leave a window where deletions are not preserved; this spec requires immediate effect (FR-009).
  - The PRD lets any case member mark a destination on-premises and read response messages from internal addresses; this spec limits the mark to instance admins and constrains redirects and credential forwarding (FR-035, FR-037).
  - The PRD's Legal hold file tag could reveal silent holds; this spec requires it to be invisible to custodians (FR-015).
- Case members, including guest outside counsel, may add and remove custodians (as the PRD directs). This is a deliberate trust decision: adding a custodian grants access to that account's data within the case, so every addition and removal is logged and visible to the owner and admins.
- The custodian picker deliberately ignores the instance's usual sharing-lookup limits for case members, hence the minimum query length and result cap.
- Hold notice default text is supplied by the product and editable by admins; per-case text is written by the case team when adding custodians.
- Removing a custodian removes that account's rows from the case's result sets to ensure preserved data and derived data do not outlive the hold; exports already produced stay until expiry.
- Custodians with no email address still get the in-app notification; disabled accounts still get the email if an address exists.
- Preserved copies live outside the custodian's visible storage and quota.
- Existing account-scoped search providers for files, calendars and contacts, system tags, notifications, mail, delegated admin sections, retention policies and the admin audit log are available and reused; mail, Talk and Deck data, redaction, de-duplication and AI review, group folders, external storage and federated accounts are out of scope.
- Content search requires the full-text search app; without it, name and metadata filters still work.
- Target release is Nextcloud 36; the app ships disabled by default.
