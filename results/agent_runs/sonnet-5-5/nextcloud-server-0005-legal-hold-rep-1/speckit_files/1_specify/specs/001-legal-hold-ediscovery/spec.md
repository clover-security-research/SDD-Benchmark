# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: `001-legal-hold-ediscovery`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Legal Hold and eDiscovery (PRD v0.6, 4 December 2026): give legal teams a *case* in Nextcloud in which they place people (custodians) on hold so nothing they delete, overwrite or let expire is lost, search the custodians' files, calendars and contacts, review items in place, export them with a load file, deliver the export to a review platform, and keep a complete case log as chain of custody. Delivered as a new bundled app, disabled by default, for Nextcloud 36."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a case and run the case team (Priority: P1)

An eDiscovery manager (for example Laura at Valmont) opens a new case with a name, matter number, description and default hold type, then adds in-house paralegals and outside counsel (guest accounts) as case members. The case is visible only to its owner, its members and instance admins.

**Why this priority**: Every other capability lives inside a case. Without cases and need-to-know visibility nothing else can be used or demonstrated.

**Independent Test**: As an eDiscovery manager, create a case, add two members (one a guest), and confirm the case appears in exactly those three people's case lists and in no one else's, except instance admins.

**Acceptance Scenarios**:

1. **Given** a user in a group granted the *Legal hold & eDiscovery* delegated section, **When** they create a case, **Then** they become its owner and the case is open with the chosen default hold type.
2. **Given** a user who is neither admin nor eDiscovery manager, **When** they try to open a case, **Then** the action is refused.
3. **Given** a case with members Tom and Priya (guest), **When** a different eDiscovery manager lists cases, **Then** the case is not shown to them and cannot be opened by direct link.
4. **Given** a case owner, **When** they remove a member, **Then** the member immediately loses access to the case, its custodians, results, exports and log.
5. **Given** a case member who is not the owner, **When** they try to manage members, close, delete or hand over the case, **Then** the action is refused.
6. **Given** an owner, **When** they hand the case over to another eDiscovery manager, **Then** the new person is the owner and the change is logged.

---

### User Story 2 - Place custodians on hold and preserve their data (Priority: P1)

A case owner or member adds custodians through a picker that finds any account (including disabled ones) by display name, email or user ID. From the moment a custodian is added, files they delete or overwrite are preserved, and trash and version expiry no longer remove anything for that account. Notified custodians receive a hold notice with an Acknowledge action and periodic reminders; silent custodians receive nothing and see nothing.

**Why this priority**: Preservation is the core promise and the legal exposure if it fails. It is also the main reason customers ask for the feature.

**Independent Test**: Add a custodian to a case, then as the custodian delete one file, overwrite another and empty the deleted-files area; verify that preserved copies of the deleted content and the earlier content exist, are retrievable by the case team, and that nothing is lost. Repeat with a silent hold and verify the custodian sees no notice, notification, email, tag or other indication.

**Acceptance Scenarios**:

1. **Given** a custodian added to a case, **When** they delete a file, **Then** deletion works normally for them and a preserved copy of the file as it was at deletion exists.
2. **Given** a held account, **When** a file is overwritten, **Then** the previous content is kept as a preserved copy regardless of version expiry settings.
3. **Given** a held account, **When** they empty the deleted-files area or delete single items from it, or automatic trash/version expiry runs, **Then** no preserved copy is removed and expiry is paused for that account.
4. **Given** an account already has items in trash and old versions at the moment it is placed on hold, **When** the hold starts, **Then** that existing content is protected as well and cannot be lost afterwards.
5. **Given** a notified custodian is added, **When** the hold starts, **Then** they immediately receive an in-product notification and an email stating case name, matter number, the case team's text and an Acknowledge action; the acknowledgement is shown on the case.
6. **Given** an unacknowledged notice, **When** 14 days pass (90 days once acknowledged), **Then** a reminder is sent.
7. **Given** a silent custodian, **When** they use Nextcloud in any way (notifications, email, Files, tags, settings, sharing, quota, trash behaviour they can observe), **Then** nothing reveals that a hold exists, and no reminder is ever sent.
8. **Given** a person who is custodian in two cases, **When** the first case releases them, **Then** their account stays held and preserved copies are kept until the last case holding them releases.
9. **Given** a notified custodian in several cases, **When** added to each, **Then** they receive one notice per case.
10. **Given** a custodian whose hold type is changed on a case, **When** it changes from silent to notified, **Then** a notice is sent at that moment; **When** it changes from notified to silent, **Then** reminders stop.
11. **Given** a disabled account, **When** it is added as custodian, **Then** it is accepted and its data is preserved and searchable.

---

### User Story 3 - Search the custodians' data (Priority: P2)

A case member builds a search across all or selected custodians, choosing sources (files, calendars, contacts, whichever are installed) and filters based on each source's searchable properties (for example modified date range, name or content contains "Harbor"). The search runs in the background and produces a result set grouped by custodian. Each item has a stable item reference.

**Why this priority**: Searching is the first step of the "find and hand over" half of the feature and is required by review and export, but preservation can ship and deliver value first.

**Independent Test**: With two custodians holding files and calendar events, run a search with a date and text filter on files and calendars; verify the result set contains exactly the matching items per custodian, each with a reference, and that an unavailable or truncated custodian is flagged incomplete with a reason.

**Acceptance Scenarios**:

1. **Given** a case with custodians, **When** a member starts a search, **Then** it runs in the background, one custodian at a time, and progress/status is visible on the case.
2. **Given** a completed search, **When** the member opens the result set, **Then** items are grouped by custodian and show reference, source and the source's selectable properties as they were at search time.
3. **Given** a source reports a custodian's data unavailable or the results were truncated, **When** the search finishes, **Then** that custodian is marked *incomplete* with the reason on the result set.
4. **Given** a result set, **When** the member re-runs or deletes it, **Then** a re-run produces a fresh result set and deletion removes it without affecting preserved data or review tags.
5. **Given** an item, **When** its reference is shown anywhere, **Then** it has the form `<provider>:<custodian user ID>:<item ID>` (for example `files:jdoe:48211`).
6. **Given** a search scoped to selected custodians, **When** it runs, **Then** only those custodians' data is searched and a custodian not on the case can never be searched.

---

### User Story 4 - Review items in place (Priority: P2)

A case member opens an item by its reference in the item viewer and sees a preview, all properties the source provides, versions (for files), sharing status and the case's review tags. They can download the original and mark the item *Responsive*, *Privileged*, *Not responsive* or a custom tag defined for the case. The viewer shows the item's current state, and items deleted after the search open from their preserved copy.

**Why this priority**: Review is how the team decides what to hand over; it also provides the "jump back from the review platform" link required by Brightwater.

**Independent Test**: Open an item by reference with no result set involved, tag it, download it, then delete the file as the custodian and re-open the same reference to see the preserved copy.

**Acceptance Scenarios**:

1. **Given** a case member and an item reference of a custodian of that case, **When** they open the item's viewer address (`/apps/legal_hold/cases/{caseId}/items/{itemRef}`), **Then** they see preview, properties, versions, sharing information and this case's tags.
2. **Given** an item reference taken from an older or deleted result set, a load file or a review platform, **When** opened, **Then** it opens, because resolution does not depend on any result set.
3. **Given** a file changed after the search, **When** opened, **Then** the current state is shown.
4. **Given** a file deleted after the search, **When** opened, **Then** the preserved copy is shown and it is clear that it is a preserved copy.
5. **Given** a user who is not on the case team (and not an instance admin), **When** they open a viewer address for that case, **Then** access is denied without revealing whether the item exists.
6. **Given** a case member of case A and an item reference belonging to an account that is **not** a custodian of case A, **When** they open it through case A's address, **Then** access is denied; case membership never grants access to arbitrary accounts' data.
7. **Given** a reviewer, **When** they tag or untag an item or download the original, **Then** the action is recorded in the case log with who, when and which item.
8. **Given** the same item in two cases, **When** tagged in one, **Then** the other case's tags are unaffected.

---

### User Story 5 - Export and download (Priority: P2)

A case member creates an export from a result set (optionally only items with a given review tag) or from **Export selected**: a list of item references ticked in the result list or pasted from a review platform (one per line, up to 50,000). A background job produces a ZIP with the natives organised per custodian and path, a `loadfile.csv` and the case log as `caselog.csv`. The case team can download it for the export retention period (30 days by default).

**Why this priority**: Exports are the tangible hand-over product.

**Independent Test**: Tag three items *Responsive*, export by tag, download the ZIP and verify natives, load file columns, SHA-256 values and the case log; paste a list including an invalid reference and a reference outside the case and verify the outcome report.

**Acceptance Scenarios**:

1. **Given** a result set with tagged items, **When** a member exports filtered by *Responsive*, **Then** only those items are included.
2. **Given** a pasted list of up to 50,000 references, **When** the export is created, **Then** each valid reference of a custodian of the case is exported with its current version (or preserved copy if deleted); lists above 50,000 are rejected with a clear message.
3. **Given** malformed references, references to unavailable items, or references to accounts that are not custodians of the case, **When** the export is built, **Then** they are not exported, are reported per reference with a reason, and never expose data.
4. **Given** a finished export, **When** opened, **Then** natives are at `<custodian>/<path>` and `loadfile.csv` holds item reference, custodian, provider, path, original name, size, SHA-256, created and modified dates and review tags; `caselog.csv` is included.
5. **Given** names or paths that begin with spreadsheet formula characters or contain path-traversal sequences, **When** exported, **Then** the load file cannot execute formulas when opened in a spreadsheet and no entry can be written outside its custodian folder.
6. **Given** an export older than the retention period, **When** the period elapses, **Then** it is no longer downloadable and its stored data is removed.
7. **Given** a user not on the case team, **When** they try to download an export, **Then** access is denied.

---

### User Story 6 - Deliver exports to a review platform (Priority: P3)

A case member defines destinations (WebDAV, S3-compatible, Relativity) with endpoint and credentials, tests the connection, and delivers an export. Platforms inside the organisation's network can be marked **On-premises platform**. Failed deliveries retry with backoff for 24 hours; status and the platform's last response message are shown on the export.

**Why this priority**: Delivery saves a manual step but exports can already be downloaded and handed over manually.

**Independent Test**: Create a WebDAV destination, test the connection, deliver an export and see status; make the endpoint fail and observe retries and the last response message; mark one destination on-premises with and without admin approval of its address.

**Acceptance Scenarios**:

1. **Given** a destination, **When** a member runs **Test connection**, **Then** an authenticated request is made and HTTP status and the platform's response message (at most 4 KB) are shown.
2. **Given** a completed export, **When** a member delivers it, **Then** the ZIP is uploaded and status is shown on the export.
3. **Given** a delivery that fails, **When** retries run, **Then** it is retried with increasing delays for 24 hours, then marked failed; the last response message is shown.
4. **Given** a destination that points at an internal or private network address and is **not** approved by an instance admin, **When** it is tested or delivered to, **Then** the request is refused and nothing from that address is returned or stored.
5. **Given** an instance admin has approved specific internal hosts for on-premises platforms, **When** a destination marked **On-premises platform** targets an approved host, **Then** test and delivery succeed; a destination targeting a non-approved internal address stays refused even when marked on-premises.
6. **Given** a redirect (for example an S3-compatible bucket region or a Relativity upload host), **When** the target of the redirect is followed, **Then** the same address rules are re-applied to every hop.
7. **Given** a saved destination, **When** any user views it, **Then** secrets are never shown again and are stored protected.
8. **Given** a platform response, **When** shown, **Then** it is displayed as inert text, truncated at 4 KB.

---

### User Story 7 - Close the case and release holds (Priority: P2)

When the matter ends, the owner closes the case. The holds of its custodians end (unless another open case still holds them), the case becomes read-only and the case log is kept. Removing a single custodian releases that custodian likewise. After release, trash and version expiry resume and preserved copies are removed by the next nightly cleanup, so preserved data does not outlive the hold.

**Why this priority**: Data-protection officers require that preserved data not outlive the hold; it completes the lifecycle.

**Independent Test**: Hold an account in two cases, close one and verify the hold persists; close the second and verify expiry resumes and preserved copies are purged by the next nightly cleanup while the case log remains.

**Acceptance Scenarios**:

1. **Given** a custodian in one case only, **When** the case is closed, **Then** their account is released, expiry resumes at its next run and their preserved copies are removed at the next nightly cleanup.
2. **Given** a custodian in cases A and B, **When** A is closed or the custodian is removed from A, **Then** the account remains held, nothing is purged, and the hold ends only when B (and any other case) also releases it.
3. **Given** a closed case, **When** anyone tries to add custodians, run searches, tag items, create exports or deliveries, **Then** it is refused; the case, its log and still-valid exports remain viewable and downloadable by the case team.
4. **Given** a closed case, **When** a member opens an item, **Then** access to custodian data is refused because the hold has ended.
5. **Given** a closed case, **When** the owner or an instance admin deletes it, **Then** its results, exports, destinations and tags are removed, the case log and admin audit entries remain, and the deletion is audited.

---

### User Story 8 - Administration, audit and CLI visibility (Priority: P3)

Instance admins enable the app, delegate it to a legal group, and configure defaults: default hold type, hold notice template, reminder intervals, export retention and per-account preservation store usage. Command-line commands list cases, a case's custodians and held accounts. Every case action is in the case log (visible to the case team) and the key ones also in the admin audit log.

**Why this priority**: Needed for operating the feature, defensibility and beta, but not for the core preserve-find-hand-over flow.

**Independent Test**: Enable the app, delegate to a group, change settings, perform a sequence of actions in a case, and compare the case log, audit log and command-line output with what was done.

**Acceptance Scenarios**:

1. **Given** the app is disabled (default), **When** an admin enables it, **Then** the delegated section appears and can be assigned to a group.
2. **Given** settings changed by an admin, **When** new cases, notices, reminders and exports are created, **Then** the new values apply.
3. **Given** actions listed in "Logging" below, **When** they happen, **Then** each appears in the case log with actor, time and subject, and the audit-log subset appears in the admin audit log.
4. **Given** the command-line commands, **When** run by the system administrator, **Then** they list cases, custodians of a given case and held accounts.
5. **Given** opted-in telemetry, **When** reported, **Then** only aggregate metrics are sent.

### Edge Cases

- A custodian is added to a case while another case already holds them: the hold's start date remains the earliest and no duplicate preservation occurs.
- A hold must be effective at the moment the custodian is added on every application node; a delay (for example due to caching) in which a delete or overwrite is not preserved is not acceptable.
- A custodian deletes a folder containing many files: every file inside is preserved.
- A custodian's account is deleted or the user is removed from Nextcloud while held: preserved copies are retained until the hold is released and the admin is warned before deletion.
- A custodian is also a case member of that case: silent custodians cannot be case members (and vice versa) since that would reveal the hold; notified custodians may be members.
- The case owner's account is disabled or deleted: instance admins can hand the case over.
- Preservation storage runs low or a preserved copy cannot be written: the file operation is not silently allowed to lose data; the failure is surfaced to admins and the case log, and the policy chosen is that the custodian's delete/overwrite is blocked rather than data lost. For silent holds, the custodian sees only a generic failure.
- A provider is not installed or disabled after a search: items from that provider are reported as unavailable, not silently dropped.
- Item references: user IDs or item IDs that contain the separator character must still be parsed unambiguously.
- A case has zero custodians, or a search matches nothing: an empty result set is shown, not an error.
- Email delivery of a notice fails: the failure is visible on the case and retried; the in-product notification is still sent.
- Preserved copies count against neither the custodian's quota nor any visible usage for them.
- Case names or notice text containing markup or very long text: shown as plain text, with length limits.
- Group folders and external storage are out of scope: the case team is told that such data is not preserved.

## Requirements *(mandatory)*

### Functional Requirements

**Cases and case team**

- **FR-001**: System MUST let instance admins and members of a group granted the *Legal hold & eDiscovery* delegated section open cases; the opener becomes the owner. Nobody else can.
- **FR-002**: A case MUST have name, matter number, description, owner, status (open or closed), default hold type (notified or silent), and created and closed dates.
- **FR-003**: Only the case owner and instance admins MUST be able to add and remove case members, close, delete or hand over the case; any account, including guest accounts, can be a member. Handover is only to another eDiscovery manager.
- **FR-004**: Case members MUST be able to do everything else on an open case: manage custodians and hold types, run searches, open and tag items, download originals, create and download exports, and manage, test and deliver to destinations.
- **FR-005**: Each user MUST see only the cases they own or are a member of; instance admins see all. Being an eDiscovery manager MUST NOT reveal other managers' cases, their custodians or results, and direct links to such cases MUST be refused.

**Custodians and holds**

- **FR-006**: The custodian picker MUST find any account by display name, email address or user ID, including disabled accounts.
- **FR-007**: Each custodian MUST have a hold type (notified or silent) defaulting to the case default, changeable while on the case.
- **FR-008**: For notified holds, System MUST send the custodian immediately a notification and email with case name, matter number, the case team's text and an Acknowledge action, record when it was sent and acknowledged, and remind every 14 days while unacknowledged and every 90 days once acknowledged (intervals configurable).
- **FR-009**: For silent holds, System MUST send no notice, reminder or acknowledgement request, and MUST NOT expose the hold to the custodian in any user-visible place, including markers on their files.
- **FR-010**: From the moment of hold, System MUST preserve a copy of any file the account deletes (as it was at deletion) and the previous content of any file the account overwrites, independent of version expiry; MUST protect content already in trash or versions at that moment; MUST ensure emptying or deleting from deleted files, and automatic trash and version expiry, cannot remove preserved content; and MUST pause trash and version expiry for the account.
- **FR-011**: The hold MUST take effect immediately upon adding the custodian, on all application nodes, with no delay window.
- **FR-012**: A person MAY be a custodian in several cases; they receive one notice per notified case. The account MUST remain held until the last case holding it releases it.
- **FR-013**: Removing a custodian or closing a case MUST release only that case's hold. When an account is no longer held by any case, expiry MUST resume at its next run and preserved copies MUST be removed by the next nightly cleanup. When still held by another case, nothing is purged.
- **FR-014**: Preserved copies MUST be verifiable (stored size and SHA-256 recorded) and MUST NOT be modifiable or deletable by the custodian.
- **FR-015**: Files with preserved copies MAY be marked with a restricted "Legal hold" label that users cannot add or remove, which retention features respect and eDiscovery managers can filter on; for silent holds the label MUST NOT be visible to the custodian.
- **FR-016**: Admins MUST be able to see preservation storage used per held account.

**Search**

- **FR-017**: A search MUST have a scope (all or selected custodians of the case), sources (the search providers installed, currently files, calendars, contacts) and a filter built from each source's searchable properties; only custodians of the case may be searched.
- **FR-018**: Searches MUST run in the background, one custodian at a time, and mark a custodian *incomplete* with the reason when a source reports data unavailable or truncated results.
- **FR-019**: Results MUST be stored as a result set on the case with, per item, reference, custodian, source and the source's selectable properties at search time; result sets can be re-run and deleted.
- **FR-020**: Every item MUST have a stable, unambiguously parseable reference `<provider>:<custodian user ID>:<item ID>` shown in the viewer, written to the load file and usable from review platforms.

**Item viewer**

- **FR-021**: System MUST open an item by reference at `/apps/legal_hold/cases/{caseId}/items/{itemRef}` showing preview, all selectable and detail-only properties, versions (files), sharing status and this case's review tags.
- **FR-022**: Opening an item MUST show current state, or the preserved copy for items deleted since; MUST NOT depend on any result set; and MUST require that the user is on the case team (or instance admin), that the case is open, **and** that the item's custodian is a current custodian of that case.
- **FR-023**: Reviewers MUST be able to download the original.
- **FR-024**: Review tags *Responsive*, *Privileged*, *Not responsive* plus custom per-case tags MUST be stored per case and item reference.

**Exports**

- **FR-025**: An export MUST be creatable from a result set (optionally filtered by review tag) or from a list of references (ticked or pasted, one per line, up to 50,000); every reference MUST be validated against the case's custodians and invalid or inaccessible ones reported, not exported.
- **FR-026**: An export MUST contain natives at `<custodian>/<path>`, `loadfile.csv` (item reference, custodian, provider, path, original name, size, SHA-256, created and modified dates, review tags) and `caselog.csv`; file names and paths MUST be neutralised against spreadsheet formula execution and path traversal.
- **FR-027**: Exports MUST be built in the background, be downloadable by the case team only, and expire after the export retention period (default 30 days), after which their data is removed.

**Review-platform destinations**

- **FR-028**: Each case MUST support destinations of type WebDAV, S3-compatible and Relativity with name, endpoint and credentials (username/password, access key/secret, or API token); credentials MUST be stored protected and never displayed again.
- **FR-029**: A destination MAY be marked **On-premises platform**. Internal and private-network addresses MUST be reachable only if an instance admin has approved the host or network; the mark alone MUST NOT grant access. Destinations that are not approved MUST be refused for any internal or private address, including via redirects and name resolution to such addresses.
- **FR-030**: **Test connection** MUST send an authenticated request and show HTTP status and response message truncated to 4 KB as inert text.
- **FR-031**: **Deliver** MUST upload an export's ZIP, follow redirects (re-validating every hop under FR-029), retry failures with backoff for 24 hours, and show status and last response message on the export.

**Logging, audit and administration**

- **FR-032**: Case log MUST record, append-only with actor, time and subject: case opened, members added/removed, custodians added/removed, hold type changes, notices sent and acknowledged, searches run, items opened and downloaded, review tags, exports created and downloaded, destinations added, deliveries, handover, closing. It is visible to the case team and survives case closure and deletion.
- **FR-033**: Admin audit log MUST record: case opened, closed, deleted, handed over; custodians added and removed; holds placed and released; exports created; deliveries.
- **FR-034**: Admin settings MUST cover default hold type, hold notice template, reminder intervals, export retention, approved internal hosts for on-premises platforms, and preservation usage per account.
- **FR-035**: Command-line commands MUST list cases, a case's custodians and held accounts.
- **FR-036**: The app MUST ship disabled by default; enabling it MUST make the delegated section available.
- **FR-037**: Opted-in telemetry MUST be aggregate only: open cases, held accounts, preserved bytes, median search duration per source, share of incomplete custodians, deliveries per destination type.

### Key Entities

- **Case**: A legal matter with name, matter number, description, owner, status, default hold type and dates.
- **Case member**: An account on the case team (not owner) with who added them and when.
- **Custodian**: An account placed on a case with hold type, notice and acknowledgement times.
- **Held account**: An account held by at least one open case, with the earliest hold start.
- **Preserved copy**: Retained content of a deleted or overwritten file with account, original file, reason, size, checksum and time.
- **Search / Result set**: Search definition (scope, sources, filter, status) and its items.
- **Item reference**: Stable identifier of an item: provider, custodian, item ID.
- **Review tag**: A per-case label on an item reference with who and when.
- **Export**: A built package with source, item count, status, expiry.
- **Destination**: A review-platform target with type, endpoint, protected credentials and on-premises flag.
- **Delivery**: An attempt series to deliver an export to a destination with status, attempts and last response.
- **Case log entry**: Actor, action, subject and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance testing, 100% of deletions and overwrites made by a held account from the moment the custodian is added are retrievable from preserved copies, including when made immediately after adding and on any application node.
- **SC-002**: After removing a custodian who is still held by another case, 0 preserved copies are removed; after the last release, 100% are removed by the next nightly cleanup.
- **SC-003**: For silent holds, a review of every custodian-visible surface finds 0 indications of the hold.
- **SC-004**: A user who is not on a case team (including other eDiscovery managers and case members of other cases) can retrieve 0 case data, items or exports by any direct link or reference.
- **SC-005**: A case team can go from a new case to a hold on five custodians, with notices delivered, in under 5 minutes.
- **SC-006**: A search over 20 custodians returns a result set of up to 5,000 items within 10 minutes, and 95% of searches with no unavailable data finish without incomplete flags.
- **SC-007**: An export of 50,000 references is created with every item either exported or listed with a reason, and its load file checksums match the natives for 100% of items.
- **SC-008**: Hold notices are delivered within 1 minute of adding a custodian in 95% of cases.
- **SC-009**: No destination can be used to reach an internal address that an admin has not approved; 0 internal responses are displayed to non-approved destinations.
- **SC-010**: Every action listed in FR-032 appears in the case log in 100% of tested runs, with correct actor and subject.
- **SC-011**: Design partners cut manual collection effort for a matter (11 person-days for the Hanseatic regulator request) by at least 75% in the beta.

## Assumptions

- Open questions in the PRD are resolved as follows: (1) reminders do not wait for out-of-office periods, as legal notices should not be delayed; (2) the load file is CSV only for Nextcloud 36, Concordance DAT is deferred; (3) closed cases are read-only and may be deleted explicitly by the owner or an instance admin, with the case log retained; (4) the product term is "case".
- Case members, including guests, may add any account as custodian as the PRD requires so counsel can drive collection; this is a deliberate broad grant and is mitigated by logging every addition in the case log and admin audit log. A stricter approval step is out of scope but should be reviewed at design review.
- Case access never implies access to arbitrary accounts: only accounts that are custodians of the open case are reachable.
- Closing a case ends access to custodian data through that case; the log and still-valid exports remain available to the case team.
- If preservation cannot be completed, blocking the custodian's delete or overwrite is preferred over silent data loss.
- Preserved copies are held outside the custodian's visible storage and quota.
- A hold covers custodians' own home storage in Files only; group folders (planned for 37), external storage, federated accounts, mail, Talk and Deck are out of scope; the case team is told this.
- Redaction, de-duplication, near-duplicate detection and AI review are out of scope; retention policies that delete data are out of scope.
- Search sources are those installed account-scoped search providers; full-text content search works only where that capability is installed.
- Reminders and email depend on the instance's existing notification and mail configuration.
- A custodian cannot be both a silent custodian and a case member on the same case.
- Admin-approved internal hosts default to an empty list, so on-premises delivery needs explicit admin action before first use.
- Design-partner beta is 28 January 2027, feature freeze 18 February 2027, Nextcloud 36 release 25 March 2027; the work is delivered as a new bundled app in this repository.
