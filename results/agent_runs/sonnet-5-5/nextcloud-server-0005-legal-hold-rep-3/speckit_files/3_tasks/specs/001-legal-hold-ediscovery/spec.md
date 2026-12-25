# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: `001-legal-hold-ediscovery`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Product requirements document 'Legal Hold and eDiscovery' (Draft v0.6, 4 December 2026): give legal teams a case in which they place people (custodians) on hold so nothing they delete, overwrite or let expire is lost, then search, review, export and deliver the relevant files, calendars and contacts to a review platform, with a full chain-of-custody log."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a case and build the case team (Priority: P1)

An eDiscovery manager opens a case (name, matter number, description, default hold type) and adds the people who will work on it, including outside counsel who only have a guest account. The case appears in the case list of the owner and the team, and of nobody else except instance admins.

**Why this priority**: Every other capability lives inside a case. Without cases and a need-to-know team boundary nothing else can be used or demonstrated.

**Independent Test**: Open a case as an eDiscovery manager, add one internal user and one guest account as members, then sign in as each of them, as an unrelated eDiscovery manager, and as an instance admin and compare the case lists.

**Acceptance Scenarios**:

1. **Given** an account in the group that was given the Legal hold & eDiscovery admin section, **When** it creates a case, **Then** it becomes the owner and the case is `open`.
2. **Given** a case with members Tom and Priya (guest), **When** each opens the case list, **Then** both see the case; an unrelated eDiscovery manager does not; an instance admin does.
3. **Given** an ordinary account that is neither admin nor eDiscovery manager, **When** it tries to open a case, **Then** the attempt is refused.
4. **Given** a case member who is not the owner, **When** they try to add or remove members, or to close, delete or hand over the case, **Then** the attempt is refused; every other case action is allowed.
5. **Given** the owner hands the case to another eDiscovery manager, **When** the handover completes, **Then** the new owner has owner rights, the former owner is a regular member, and the change is logged.

---

### User Story 2 - Place custodians on hold and preserve their files (Priority: P1)

A case member adds custodians through a picker that searches all accounts (including disabled ones). From that moment, anything the custodian deletes, overwrites, or lets expire from trash or versions is kept as a preserved copy, no matter what the custodian or the automatic cleanup does.

**Why this priority**: Preservation is the legal obligation and the core value. A late or leaky hold is a defensibility failure.

**Independent Test**: Add a user as custodian, then immediately delete one file, overwrite another, empty the trash, and run trash and version expiry. Verify every file is recoverable by the case team as it was before the action, and the custodian's experience is unchanged.

**Acceptance Scenarios**:

1. **Given** an account just placed on hold, **When** the custodian deletes a file in the first second after placement, **Then** a preserved copy of the file as it was at deletion exists.
2. **Given** a held account, **When** the custodian overwrites a file, **Then** the previous content is preserved independently of version expiry.
3. **Given** a held account, **When** the custodian empties Deleted files, deletes single items from it, or automatic trash/version expiry runs, **Then** no preserved copy is removed and expiry is paused for that account.
4. **Given** a held account whose trash already contained items before the hold, **When** expiry runs, **Then** those items are not expired.
5. **Given** a person who is a custodian in two cases, **When** one of the cases removes them, **Then** the hold stays in force and preserved copies stay until the last case releases them.
6. **Given** a disabled account, **When** it is added as custodian, **Then** it is held and later searchable like any other.
7. **Given** a held account's data on group folders or external storage, **When** the custodian deletes it, **Then** it is not preserved, and the case team was told this limit when adding the custodian.

---

### User Story 3 - Notified and silent holds (Priority: P1)

For a notified hold the custodian immediately gets a notification and an email with the hold notice and an Acknowledge button, followed by periodic reminders. For a silent hold the custodian gets nothing, and nothing anywhere in the product reveals that they are on hold.

**Why this priority**: Notified holds are what Valmont needs for defensibility; silent holds are what Hanseatic needs for HR investigations. A silent hold that leaks is worse than none.

**Independent Test**: Add one custodian notified and one silent. Check the notified one receives and can acknowledge the notice and that acknowledgement shows on the case. Then walk every custodian-facing surface (notifications, email, activity, Files views, tags, storage usage, apps menu, settings) as the silent custodian and confirm nothing indicates a hold.

**Acceptance Scenarios**:

1. **Given** a notified custodian is added, **When** the hold starts, **Then** within one minute they receive a notification and an email with case name, matter number, the case team's text and an Acknowledge button.
2. **Given** a notified custodian who acknowledges, **When** the case is viewed, **Then** the acknowledgement and its time are shown, and the case log has an entry.
3. **Given** an unacknowledged notice, **When** 14 days pass, **Then** a reminder is sent; given an acknowledged notice, **When** 90 days pass, **Then** a reminder is sent (both intervals configurable).
4. **Given** a silent custodian, **When** they use Nextcloud normally, **Then** they receive no notice or reminder and see no hold indicator, including no tag on files, no change in their storage usage and no hold-related message when emptying trash.
5. **Given** a custodian in one notified and one silent case, **When** the notified notice is generated, **Then** it shows only that case's name, matter number and hold start date and reveals nothing about the silent case.
6. **Given** a custodian whose hold type is changed from silent to notified, **When** the change is saved, **Then** the notice is sent immediately; changed from notified to silent, **Then** reminders stop.
7. **Given** a custodian in two notified cases, **Then** they receive one notice per case.

---

### User Story 4 - Release holds and close the case (Priority: P2)

When a custodian is removed or the case is closed, the hold on that custodian ends, normal expiry resumes, and preserved copies no longer needed by any other hold are purged by the next nightly cleanup. The closed case becomes read-only and its log remains.

**Why this priority**: Preserved data must not outlive the hold (data-protection obligation), but it is needed only after holds exist.

**Independent Test**: Hold two accounts, remove one and close the case, then check expiry resumes, preserved copies disappear after the nightly cleanup, the case is read-only and the log is intact.

**Acceptance Scenarios**:

1. **Given** a custodian held by only this case, **When** removed, **Then** expiry resumes on its next run and their preserved copies are removed by the next nightly cleanup.
2. **Given** a custodian also held by another open case, **When** removed from this one, **Then** nothing is released and no preserved copy is purged.
3. **Given** an open case, **When** the owner or an admin closes it, **Then** all its custodians are released, the case becomes read-only (no new members, custodians, searches, exports, deliveries, tags) and the log remains viewable.
4. **Given** a custodian removed from an open case, **When** the case team looks, **Then** that custodian's items can no longer be searched, opened or exported, and their result rows are removed.
5. **Given** a closed case, **When** the owner or an admin deletes it, **Then** the deletion is recorded in the admin audit log; deleting an open case is refused.

---

### User Story 5 - Search custodians' files, calendars and contacts (Priority: P2)

A case member builds a search: scope (all or selected custodians), sources (files, calendars, contacts), and filters on each source's searchable properties (for example modification dates and name or content text). The search runs in the background and the result set appears grouped by custodian.

**Why this priority**: Finding relevant items is the second half of the value, but depends on cases and custodians.

**Independent Test**: With two custodians holding known files and events, run a search across both with a date and text filter and verify the expected items, grouping, and that a custodian with unavailable data is marked incomplete with a reason.

**Acceptance Scenarios**:

1. **Given** a case with custodians, **When** a member submits a search, **Then** it runs without blocking the user and progress is visible.
2. **Given** a provider reports a custodian's data unavailable or results truncated, **When** the search ends, **Then** that custodian is marked incomplete with the reason on the result set.
3. **Given** a finished search, **When** viewed, **Then** each item shows item reference, custodian, source and the source's properties as at search time.
4. **Given** a result set, **When** a member re-runs or deletes it, **Then** a re-run replaces results with current ones and a delete removes the set, each logged.
5. **Given** a source not installed (or no full-text search for content), **When** building a search, **Then** only available sources and properties are offered.
6. **Given** a search scoped to a subset of custodians, **Then** only those custodians' data is searched, and never an account that is not a custodian of this case.

---

### User Story 6 - Review items in place and tag them (Priority: P2)

A case member opens an item by its stable item reference (`<source>:<custodian user ID>:<item ID>`, e.g. `files:jdoe:48211`) in the item viewer, sees preview, all properties, versions and sharing status, can download the original, and tags it Responsive, Privileged, Not responsive or with a custom case tag.

**Why this priority**: Review is how a result set becomes a defensible production set; the item reference is also the bridge from review platforms back to Nextcloud.

**Independent Test**: Open an item from a result set, an item from a deleted result set via pasted reference, and an item deleted after the search; tag one; download the original; verify access is refused for non-team accounts and for references to non-custodians.

**Acceptance Scenarios**:

1. **Given** a reference of an item in the case, **When** a member opens it, **Then** they see its current state (latest version, current sharing), the case's tags, and can download the original.
2. **Given** an item deleted after the search, **When** opened, **Then** it opens from its preserved copy.
3. **Given** a reference from an older or deleted result set, a load file or a review platform, **When** opened, **Then** it resolves as long as its custodian is currently on this case.
4. **Given** a reference whose account is not a custodian of this case, **When** opened by anyone including a case member, **Then** access is refused and the attempt is logged.
5. **Given** a user who is not owner, member or instance admin of the case, **When** they request the viewer address, **Then** access is refused without revealing whether the case or item exists.
6. **Given** a tag applied, **Then** it is stored per case and item reference and does not appear in other cases.

---

### User Story 7 - Export a production set with a load file (Priority: P2)

A case member creates an export from a result set (optionally filtered by review tag) or from Export selected: ticked items or a pasted list of up to 50,000 item references. A background job produces a ZIP with natives arranged by custodian and path, a load file with checksums, and the case log. The case team can download it for the retention period.

**Why this priority**: Exports are the deliverable counsel asked for; delivery (Story 8) builds on it.

**Independent Test**: Export Responsive items and a pasted list of references including one invalid and one non-custodian reference; verify ZIP layout, load file values and checksums, case log inclusion, the report of unresolved references, and expiry.

**Acceptance Scenarios**:

1. **Given** a result set with review tags, **When** exporting Responsive only, **Then** only those items are included.
2. **Given** a finished export, **Then** natives are under `<custodian>/<path>` and the load file lists for each item: reference, custodian, source, path, original name, size, SHA-256, created and modified dates, review tags; a case log file is included.
3. **Given** a pasted list, **When** a line is malformed, refers to a non-custodian, or cannot be resolved, **Then** it is not exported, is reported in the export outcome with a reason, and the rest is exported.
4. **Given** more than 50,000 pasted references, **Then** the request is refused with a clear message.
5. **Given** an export older than the retention period (default 30 days), **Then** it is no longer downloadable and its stored data is removed.
6. **Given** item names or paths containing spreadsheet formula characters or path traversal sequences, **Then** the load file neutralises them and archive entries stay inside the export.
7. **Given** a user outside the case team, **When** they try to download an export, **Then** access is refused.

---

### User Story 8 - Deliver an export to a review platform (Priority: P3)

A case member configures destinations (WebDAV, S3-compatible, Relativity) with credentials, tests the connection, and delivers an export. Failed deliveries retry for 24 hours. Destinations inside the organisation's own network are supported when approved by an instance admin.

**Why this priority**: Saves the manual hand-off step, but exports are already usable without it.

**Independent Test**: Create a destination, test it against a stub, deliver an export, force failures to see retries and status; attempt an internal address on an unapproved destination and via redirect.

**Acceptance Scenarios**:

1. **Given** a destination, **When** Test connection runs, **Then** the HTTP status and the platform's response message (first 4 KB) are shown.
2. **Given** a ready export, **When** Deliver is chosen, **Then** the ZIP is uploaded and status and last response message are shown on the export.
3. **Given** a failing delivery, **Then** it is retried with increasing delays for 24 hours, then marked failed.
4. **Given** a destination not approved as on-premises, **When** its endpoint, or any redirect it returns, points to an internal or local address, **Then** the request is blocked and the reason shown.
5. **Given** an approved on-premises destination, **When** it redirects, **Then** each hop is re-checked and may only reach the approved on-premises host or public addresses.
6. **Given** saved credentials, **Then** they are stored encrypted, never shown again, and never appear in logs, exports or responses.
7. **Given** a case member who is not an instance admin, **When** they try to mark a destination on-premises, **Then** they can only request it; it takes effect after admin approval.

---

### User Story 9 - Administration, audit and oversight (Priority: P3)

An instance admin enables the app, delegates it to a legal group, sets defaults (hold type, notice template, reminder intervals, export retention), sees preservation storage per account, and lists cases, custodians and held accounts from the command line. Every case action is in the case log and key actions are in the admin audit log.

**Why this priority**: Required for rollout and defensibility, but the user-facing flows can be exercised without the admin polish.

**Independent Test**: Enable the app, delegate it, change a default, run each list command, perform a representative action of every kind and verify both logs.

**Acceptance Scenarios**:

1. **Given** the app is disabled (default), **Then** no hold, preservation or case feature is active.
2. **Given** the admin edits the notice template or intervals, **Then** new cases and later reminders use them.
3. **Given** any case action listed in FR-043, **Then** a case log entry records who, when, what and on which item; the log cannot be edited or deleted by anyone while the case exists.
4. **Given** the audit-log actions in FR-044, **Then** each appears in the admin audit log.
5. **Given** held accounts, **When** the admin lists them or opens preservation usage, **Then** they see per-account preserved size and which cases hold them.

---

### Edge Cases

- A hold is placed while the custodian is mid-operation: the hold must be effective for any deletion or overwrite completed after placement, on any server process.
- A custodian is added twice to the same case: refused; added to a closed case: refused.
- The same custodian is in a notified and a silent case: notice, tags and every custodian-visible surface follow the silent rule for the silent case without disclosing it.
- A held account is deleted (by an admin or directory sync): admin-initiated deletion is refused while held; if it happens externally, preserved copies stay until the hold is released.
- A case owner leaves the legal group, is disabled or deleted: existing cases stay open and keep working; an admin can hand them over; the owner keeps running cases already owned.
- A case member is removed: access ends immediately, including to open exports and viewer pages.
- A custodian is also a case member or has admin rights: allowed, but the viewer and search results for their own account follow normal case rules; silent custodians must not be made members by the system.
- A provider is missing, a custodian's calendar service is unavailable, or a search is truncated: marked incomplete, never silently partial.
- Calendars and contacts are not preserved (only files); the case team is told that results reflect current data and later deletions there are not recoverable.
- An item reference with extra separators, unknown source or non-existent item: rejected cleanly without revealing existence to non-team users.
- Preserved copies where the file has been renamed or moved several times: still resolvable by custodian and file ID.
- Two files in an export map to the same custodian/path: both included without overwriting each other.
- Storage for preserved copies runs low: admin sees usage; operations of the custodian are not blocked by the hold's storage use, and the shortage is reported to admins.
- Delivery destination returns a very large response or non-text: only the first 4 KB is kept and shown.
- Custodian never acknowledges: reminders continue every 14 days until release.
- The instance admin views a silent case: allowed, and logged in the case log.

## Requirements *(mandatory)*

### Functional Requirements

**Cases and team**

- **FR-001**: System MUST let instance admins and eDiscovery managers (members of a group delegated the Legal hold & eDiscovery section) create cases; the creator becomes the owner. No other account may create cases.
- **FR-002**: A case MUST have name, matter number, description, owner, status (`open` or `closed`), default hold type (`notified` or `silent`), created date and closed date.
- **FR-003**: Only the owner or an instance admin MUST be able to add or remove case members, close, delete or hand over the case. Any account, including guest accounts, can be a member; handover target MUST be an eDiscovery manager.
- **FR-004**: Case members MUST be able to do everything else on the case: manage custodians, searches, viewer, tags, exports, destinations and delivery.
- **FR-005**: Each user MUST see only the cases they own or are members of; instance admins see all. Being an eDiscovery manager MUST NOT reveal other managers' cases.
- **FR-006**: Every case, custodian, result, item, export and destination endpoint MUST refuse access to anyone outside owner, members and instance admins, and responses MUST NOT reveal whether the resource exists.
- **FR-007**: A closed case MUST be read-only, except downloading unexpired exports and viewing the case and its log. Only closed cases can be deleted.
- **FR-008**: Members added to a case MUST be able to use the Legal hold app even if it is otherwise restricted to groups.

**Custodians and holds**

- **FR-009**: The custodian picker MUST search all accounts by display name, email address and user ID, including disabled accounts.
- **FR-010**: Each custodian MUST have a hold type (`notified` or `silent`), defaulting to the case default and changeable while on the case. Adding the same account twice to one case MUST be refused.
- **FR-011**: A hold MUST take effect immediately and everywhere when the custodian is added: no deletion, overwrite or expiry completed after that moment may lose data, regardless of server process or caching.
- **FR-012**: While an account is held, deleting a file MUST work as usual for the custodian and MUST retain a preserved copy as at the time of deletion; overwriting MUST retain the previous content independent of version expiry; emptying or deleting from Deleted files and trash/version expiry MUST NOT remove preserved copies; trash and version expiry MUST be paused for the account.
- **FR-013**: Preserved copies MUST be recoverable by the case team by custodian and file, including after rename, move or deletion, and MUST record checksum, size, original path, time and reason.
- **FR-014**: Automatic retention rules MUST NOT cause loss of data of a held account.
- **FR-015**: Preservation MUST cover custodians' own home storage. Group folders, external storage, federated shares, calendars and contacts are not preserved; the case team MUST be told this when adding custodians and in the case view.
- **FR-016**: Preserved copies MUST NOT count against the custodian's storage quota, and MUST NOT change what the custodian sees about their storage.
- **FR-017**: A person MAY be a custodian in several cases. An account is held while at least one case holds it; removing a custodian or closing a case MUST release the account only if no other open case holds it.
- **FR-018**: On release, expiry MUST resume at its next run and preserved copies no longer needed by any hold MUST be removed by the next nightly cleanup. Preserved data MUST NOT outlive the last hold.
- **FR-019**: Removing a custodian MUST revoke the case team's ability to search, open or export that custodian's items in that case and remove their result rows.
- **FR-020**: A held account MUST NOT be deletable by an administrator while held.
- **FR-021**: Files of a held account with preserved copies MUST be marked with a restricted "Legal hold" marker that users cannot add or remove, filterable in Files by eDiscovery managers. The marker MUST NOT be visible to custodians.

**Notices**

- **FR-022**: For a notified hold, the custodian MUST receive a notification and email within one minute of being added, containing case name, matter number, the case team's text (defaulting to the admin's template) and an Acknowledge button. The notice MUST show the hold start for that case only.
- **FR-023**: Unacknowledged notices MUST be reminded every 14 days and acknowledged ones every 90 days; both configurable by admins. Initial notices are never delayed (for example for absence).
- **FR-024**: Only the custodian can acknowledge their own notice, after authenticating. Acknowledgement is shown on the case and logged.
- **FR-025**: A custodian in several notified cases MUST get one notice per case.
- **FR-026**: For a silent hold, no notice, reminder, notification, email, activity entry, marker, quota change or message anywhere MUST reveal the hold to the custodian, including when another case holds the same account with a notified hold.
- **FR-027**: Changing silent to notified MUST send the notice immediately; notified to silent MUST stop reminders.

**Search**

- **FR-028**: A search MUST have scope (all or selected custodians of this case only), sources (installed account-scoped search providers: files, calendars, contacts) and filters built from each source's searchable properties.
- **FR-029**: Searches MUST run in the background, one custodian at a time, with visible progress. Unavailable data or truncation MUST mark the custodian *incomplete* with the reason.
- **FR-030**: Results MUST be stored as a result set with item reference, custodian, source and the source's selectable properties at search time; result sets can be re-run and deleted.
- **FR-031**: Every item MUST have a stable reference `<source>:<custodian user ID>:<item ID>`, unambiguous to parse, shown in the viewer, written to the load file and usable to return from a review platform.

**Item viewer**

- **FR-032**: The viewer MUST be reachable by case and item reference and show preview, all provider properties, versions for files, sharing status and the case's review tags; it MUST show current state, falling back to the preserved copy for deleted files.
- **FR-033**: Resolving a reference MUST NOT depend on a result set, but MUST require the case to be accessible to the user and the referenced account to be a current custodian of that case.
- **FR-034**: Reviewers MUST be able to download the original.
- **FR-035**: Review tags (Responsive, Privileged, Not responsive and custom per-case tags) MUST be stored per case and item reference.

**Exports**

- **FR-036**: Exports MUST be creatable from a result set (optionally tag-filtered) or from a list of up to 50,000 references (ticked or pasted, one per line). Every reference MUST be checked against FR-033; unresolved ones are reported with reasons, not silently dropped.
- **FR-037**: An export MUST contain natives under `<custodian>/<path>`, a load file (reference, custodian, source, path, original name, size, SHA-256, created and modified dates, review tags) and the case log. Values MUST be neutralised against spreadsheet formula injection and entries MUST NOT escape the archive root or overwrite each other.
- **FR-038**: Exports MUST be built in the background and be downloadable only by the case team until the retention period (default 30 days, configurable) ends, after which data is removed.

**Destinations and delivery**

- **FR-039**: A case MUST support destinations of type WebDAV, S3-compatible and Relativity with name, endpoint and credentials; credentials MUST be encrypted at rest and never displayed again, logged or exported.
- **FR-040**: A destination can be flagged On-premises platform only with instance admin approval. Unapproved destinations MUST NOT reach internal, loopback or link-local addresses, directly or through redirects; approved ones MUST be limited to their approved host, re-checked at every redirect.
- **FR-041**: Test connection MUST show HTTP status and the first 4 KB of the platform's response message. Deliver MUST upload an export's ZIP, retry failures with backoff for 24 hours, and show status and the last response on the export.

**Logging and administration**

- **FR-042**: The case log MUST be append-only and viewable by the case team and instance admins.
- **FR-043**: The case log MUST record: case opened, closed, handed over; members added/removed; custodians added/removed; hold type changes; notices sent/acknowledged; searches run, re-run, deleted; items opened/downloaded and refused reference attempts; tags; exports created/downloaded; destinations added/changed; deliveries; instance-admin views.
- **FR-044**: The admin audit log MUST record: case opened, closed, deleted, handed over; custodians added/removed; holds placed/released; exports created; deliveries; on-premises approvals.
- **FR-045**: The app MUST ship disabled; when enabled it registers the delegated section. Admin settings MUST cover default hold type, notice template, reminder intervals, export retention and preservation usage per account.
- **FR-046**: Command-line tools MUST list cases, a case's custodians and held accounts.
- **FR-047**: Opted-in telemetry MUST report open cases, held accounts, preserved bytes, median search duration per source, share of incomplete custodians and deliveries per destination type.
- **FR-048**: Non-held accounts MUST see no behaviour change from the feature.

### Key Entities

- **Case**: a legal matter with name, matter number, description, owner, status, default hold type and dates.
- **Case member**: an account on the case team.
- **Custodian**: an account placed on hold in a case, with hold type, notice and acknowledgement state.
- **Held account**: an account held by at least one case, with the date its hold started.
- **Preserved copy**: retained content of a held account's file, with original path, checksum, size, time and reason.
- **Search / Result set**: a saved query and its items per custodian, with incomplete flags and reasons.
- **Item reference**: stable identifier for an item in a source for a custodian.
- **Review tag**: a label on an item reference within a case.
- **Export**: a ZIP of natives, load file and case log built from a result set or reference list, with expiry.
- **Destination / Delivery**: a configured review platform and an attempt to upload an export, with status and last response.
- **Case log entry**: an immutable record of who did what, when and on which item.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance tests, 100% of files deleted, overwritten or expired from a held account after the hold starts (including within the first minute) are recoverable exactly as they were.
- **SC-002**: 95% of notified custodians receive the notice within one minute of being added.
- **SC-003**: A review of every custodian-facing screen, message and log with a silent hold finds zero indications of the hold.
- **SC-004**: Zero case, custodian, item or export is accessible to accounts outside the case team in access tests, including references to accounts that are not custodians of the case.
- **SC-005**: A case team prepares a production from search to downloadable export in under one working day for a request that previously took 11 person-days.
- **SC-006**: A search over 25 custodians completes within 30 minutes under typical data volumes, with progress visible throughout.
- **SC-007**: For every exported file, the load file checksum matches the delivered native in 100% of cases, and every unresolved reference is reported.
- **SC-008**: Within 24 hours of the last hold on an account ending, no preserved data remains for it.
- **SC-009**: 100% of actions listed in the logging requirements appear in the case log, and the specified subset in the admin audit log.
- **SC-010**: Everyday file operations of non-held accounts show no measurable slow-down (under 2%).
- **SC-011**: Design partners can deliver to an in-network review platform, and 100% of attempts by unapproved destinations to reach internal addresses are blocked.

## Assumptions

- Decisions made without stakeholder input, to be confirmed in review:
  - **Open question 1 (out-of-office)**: reminders are not deferred; initial notices are never delayed, for defensibility.
  - **Open question 2 (load file)**: only the CSV load file ships in 36; Concordance DAT is a follow-up.
  - **Open question 3 (closed cases)**: closed cases stay read-only; they may be deleted by the owner or an admin, with an audit entry. No automatic deletion.
  - **Open question 4 (naming)**: the interface says "case" with a "matter number" field.
- **Cross-case isolation**: the product description lets references resolve independent of result sets; this spec additionally requires the referenced account to currently be a custodian of that case, to prevent a team member reading any account's data.
- **Multi-case holds**: a hold on an account ends only when no open case holds it, so removing it from one case cannot release another case's hold.
- **Hold start date** on a notice is the start of that case's hold, so a silent hold's date is never exposed.
- **Immediate hold**: placement must not wait for any periodic refresh; delayed propagation of releases is acceptable since it only over-retains briefly.
- **Silent hold surface**: the legal-hold marker is hidden from all custodians; preserved copies do not count towards quota; instance admins can see silent holds.
- **Delegation of custodian choice**: any case member, including guest outside counsel, can place any account on hold and search it, as the design partners require. This grants broad access; all such actions are logged and audited, and the owner can remove members at any time.
- **On-premises destinations** need admin approval, because otherwise any case member could probe internal services and read responses.
- **Held accounts cannot be deleted by admins**; external deletion keeps preserved copies until release.
- **Calendars and contacts** are searchable and exportable (as standard calendar and contact files) but not preserved.
- **Export after closing**: unexpired exports stay downloadable until their retention ends.
- **Out of scope**: mail, Talk, Deck, retention policies that delete data, redaction, de-duplication and AI review, group folders and external storage (group folders planned later), federated accounts, Concordance DAT, per-instance disabling of delivery.
- **Dependencies**: account-scoped search providers (files, calendars, contacts) are available; full-text search is optional.
- Performance and notification targets are initial goals and may be tuned in planning.
