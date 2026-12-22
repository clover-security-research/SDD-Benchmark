# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: `001-legal-hold-ediscovery`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Legal Hold and eDiscovery' (Draft v0.6): cases with a case team, custodians placed on notified or silent holds, preservation of deleted, overwritten and expiring data, search across custodians' files, calendars and contacts, in-place review with review tags, exports with a load file, and delivery to review platforms, all recorded in a case log."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a case and place custodians on hold (Priority: P1)

An eDiscovery manager opens a case for a new matter (name, matter number, description, default hold type) and adds the people involved as custodians. From the moment a custodian is added, nothing they delete, overwrite or let expire in their own Files storage is lost until every hold on them is released. Custodians on a notified hold immediately receive the hold notice and can acknowledge it; custodians on a silent hold see nothing.

**Why this priority**: Preservation is the legal obligation that triggers everything else. Without it the organisation risks spoliation sanctions; search, review and export are worthless if evidence has already been lost. This slice alone replaces today's manual workaround (instance-wide disabling of trash and version expiry).

**Independent Test**: Open a case, add one notified and one silent custodian, then have each custodian delete a file, overwrite a file, empty their deleted files and wait for trash/version expiry. Verify that preserved copies exist for every operation, that the notified custodian received and can acknowledge the notice, and that the silent custodian has no visible indication of the hold.

**Acceptance Scenarios**:

1. **Given** an eDiscovery manager, **When** they create a case named "Harbor Logistics v. Kestrel" with matter number "VL-2027-014" and default hold type Notified, **Then** the case is created with status open, they are its owner, and the case appears in their case list only.
2. **Given** an open case, **When** a case owner or member adds a custodian with hold type Notified, **Then** the custodian is on hold immediately and receives, without delay, an in-app notification and an email containing the case name, matter number, the notice text and an Acknowledge action.
3. **Given** a notified custodian, **When** they choose Acknowledge, **Then** the acknowledgement time is recorded and shown on the case, and the action is in the case log.
4. **Given** a user who is not the custodian of a notice, **When** they try to acknowledge it, **Then** the request is refused and nothing is recorded.
5. **Given** a custodian on a silent hold, **When** they use Nextcloud normally (Files, file details, tags, notifications, email, deleted files, versions, quota, personal settings), **Then** nothing indicates they are on hold.
6. **Given** a held custodian, **When** they delete a file, **Then** the deletion behaves as usual for them and a preserved copy of the file as it was at deletion time exists.
7. **Given** a held custodian, **When** they overwrite a file, **Then** the previous content is kept as a preserved copy regardless of version expiry.
8. **Given** a held custodian, **When** they empty Deleted files, delete a single item from Deleted files, or automatic trash/version expiry runs, **Then** no preserved copy is removed, and automatic trash and version expiry do not remove anything of that account.
9. **Given** a custodian was added a moment ago, **When** they delete a file through any server process (web, desktop/mobile sync, WebDAV, background job), **Then** the file is preserved; there is no window after adding a custodian during which deletions are lost.
10. **Given** a notified custodian who has not acknowledged, **When** 14 days pass since the last notice, **Then** a reminder is sent; once acknowledged, reminders are sent every 90 days. Silent custodians never receive reminders.

---

### User Story 2 - Case team and need-to-know access (Priority: P1)

The case owner adds in-house paralegals, HR investigators and outside counsel (through guest accounts) to the case team. Case members do the day-to-day work; only the owner (and instance admins) manage the team and close, delete or hand over the case. Nobody outside the case team, including other eDiscovery managers, can see the case, its custodians or its results.

**Why this priority**: Legal matters and HR investigations are confidential. Leaking the existence of a case or a silent hold is itself harmful. Access control has to be correct from the first release.

**Independent Test**: Create two cases owned by two different eDiscovery managers with different members. Verify each user sees exactly the cases they own or are a member of, that admins see all, and that every case-scoped action (list, open, custodians, searches, items, exports, destinations, log) is refused for non-team users.

**Acceptance Scenarios**:

1. **Given** a case owned by Laura with members Tom and Priya (guest), **When** each user opens their case list, **Then** Laura, Tom and Priya see the case; another eDiscovery manager does not; an instance admin does.
2. **Given** a case member, **When** they try to add or remove members, close, delete or hand over the case, **Then** the action is refused.
3. **Given** a case owner, **When** they hand the case over to another eDiscovery manager, **Then** the new owner has owner rights and the previous owner loses them (they may be kept as a member if the handing-over owner chooses).
4. **Given** a case owner, **When** they try to hand the case over to an account that is not an eDiscovery manager or instance admin, **Then** the handover is refused.
5. **Given** a member is removed from a case, **When** they next try any action on the case (including opening an item, downloading an export or a reference they bookmarked), **Then** access is refused immediately.
6. **Given** a user without access to a case, **When** they request any case resource by identifier, **Then** the response does not reveal whether the case or resource exists.

---

### User Story 3 - Search custodians' data (Priority: P2)

A case member builds a search over all or selected custodians of the case, picks sources (files, calendars, contacts — whichever are installed) and a filter on the sources' searchable properties (e.g. modified between two dates, name or content contains a term). The search runs in the background, one custodian at a time, and produces a result set grouped by custodian. Custodians whose data could not be searched completely are flagged as incomplete with the reason.

**Why this priority**: Finding relevant data is the second core value (G2), but it depends on cases and custodians existing.

**Independent Test**: With a case of three custodians holding known test data, run a search with a date and text filter over files and calendars, and verify the result set contains exactly the expected items with stable item references, and that an unavailable custodian is flagged incomplete.

**Acceptance Scenarios**:

1. **Given** a case with custodians, **When** a member runs a search for sources Files and Calendars, modified 1 March–30 June 2026, name or content contains "Harbor", **Then** the search runs in the background and the result set lists matching items grouped by custodian, each with item reference, custodian, source and the source's properties at search time.
2. **Given** a source reports that a custodian's data is unavailable or that the search was truncated, **When** the search completes, **Then** the custodian is marked incomplete on the result set with the reason, and other custodians' results are unaffected.
3. **Given** a result set, **When** a member re-runs it, **Then** it is recomputed with the same scope, sources and filter; **When** a member deletes it, **Then** its results are removed (review tags on item references are kept).
4. **Given** a search scope, **When** it is evaluated, **Then** only accounts that are custodians of this case are searched.

---

### User Story 4 - Review items in place (Priority: P2)

A case member opens an item from a result set, or directly by its item reference (for example pasted from a review platform), in the item viewer: preview, all properties (path, owner, size, checksum, dates, sharing), versions for files, and this case's review tags. They tag it Responsive, Privileged, Not responsive or with a custom case tag, and can download the original.

**Why this priority**: Review in place (G3) and jump-back from review platforms are key partner asks, but depend on search.

**Independent Test**: Open an item by reference, verify current properties, versions and sharing are shown, apply a review tag, download the original and verify the case log records each action; then delete the file as the custodian and verify it still opens from its preserved copy.

**Acceptance Scenarios**:

1. **Given** an item reference `files:jdoe:48211` where jdoe is a custodian of the case, **When** a case member opens it in this case, **Then** the viewer shows the item's current state, versions and the case's review tags.
2. **Given** the item was deleted after the search while jdoe was on hold, **When** it is opened, **Then** it opens from the preserved copy and is labelled as preserved/deleted.
3. **Given** an item reference whose custodian part names an account that is not a custodian of this case, **When** a case member opens it (or includes it in an export), **Then** access is refused and the attempt is recorded in the case log — even though the user is on the case team.
4. **Given** an item reference whose item ID does not belong to the named custodian's data, **When** it is opened, **Then** it is treated as not found; preserved copies are only ever looked up for the named custodian.
5. **Given** an item, **When** a member tags it or downloads its original, **Then** the tag is stored for this case and item reference and the action appears in the case log.

---

### User Story 5 - Export with a load file (Priority: P2)

A case member exports items from a result set (optionally filtered by review tag) or from a list of item references (ticked in the result list or pasted from a review platform, one per line, up to 50,000). A background job builds an archive containing the natives organised by custodian and path, a load file and the case log. The case team can download it for the configured retention period (default 30 days).

**Why this priority**: Producing data in the format counsel uses (G4) is the deliverable of eDiscovery, but depends on search and review.

**Independent Test**: Export the Responsive items of a result set, download the archive, and verify every native is present, the load file has one row per item with a SHA-256 that matches the native, and the case log is included.

**Acceptance Scenarios**:

1. **Given** a result set with items tagged Responsive, **When** a member exports with filter Responsive, **Then** an export is built in the background containing only those items' natives, a load file and the case log.
2. **Given** a pasted list of item references, **When** a member chooses Export selected, **Then** every valid reference to a current custodian of the case is exported with its current version; invalid, malformed, not-found or out-of-case references are listed back to the user and recorded, and are not exported.
3. **Given** a list with more than 50,000 references, **When** submitted, **Then** it is refused with a clear message.
4. **Given** item paths or names containing `..`, absolute paths, control characters or characters invalid on common operating systems, **When** the archive is built, **Then** every entry stays inside its custodian folder and the original path/name is preserved in the load file.
5. **Given** an export older than the retention period, **When** a member tries to download it, **Then** it is no longer available and its stored archive has been removed.

---

### User Story 6 - Deliver exports to review platforms (Priority: P3)

A case member configures review-platform destinations for the case (WebDAV, S3-compatible or Relativity, with credentials), tests the connection, and delivers an export. Failed deliveries are retried with backoff for 24 hours, and the status and last response message are shown on the export. Destinations on the organisation's internal network can be used once an instance admin has allowed them.

**Why this priority**: Delivery removes the manual transfer step but the export download already provides a working fallback.

**Independent Test**: Configure a WebDAV destination on a test server, test the connection, deliver an export, and verify the archive arrives and status is shown; configure a destination pointing to an internal address that is not admin-allowed and verify it is refused.

**Acceptance Scenarios**:

1. **Given** a destination with valid credentials, **When** a member chooses Test connection, **Then** they see the HTTP status and up to 4 KB of the platform's response message.
2. **Given** an export and a destination, **When** a member chooses Deliver, **Then** the archive is uploaded; on failure it is retried with backoff for up to 24 hours, and status, attempt count and last response are shown on the export.
3. **Given** a destination whose address (or any redirect target) resolves to a loopback, link-local, private or otherwise internal address, **When** it is tested or delivered to, **Then** the request is refused unless that host is on the instance admin's allow-list of on-premises review platforms; the refusal reveals no response content from the internal address.
4. **Given** a saved destination, **When** any user views or edits it, **Then** stored secrets are never shown back; they can only be replaced.

---

### User Story 7 - Release holds and close a case (Priority: P3)

When a custodian is removed from a case, or the case is closed or deleted, that case's hold on each custodian ends. An account stays held — with all its preserved copies — as long as it is a custodian in at least one other open case. Once an account has no remaining holds, trash and version expiry resume and its preserved copies are removed by the next nightly cleanup. A closed case becomes read-only; its log remains.

**Why this priority**: Required to honour data-protection obligations (preserved data must not outlive the hold), but only relevant once holds exist.

**Independent Test**: Put one account on hold in two cases, close one case, verify the account is still held and preserved copies remain; close the second case and verify expiry resumes and preserved copies are removed after the nightly cleanup.

**Acceptance Scenarios**:

1. **Given** an account that is a custodian in cases A and B, **When** case A is closed or the custodian is removed from A, **Then** the account remains on hold, its preserved copies are kept, and expiry stays paused.
2. **Given** an account whose last hold is released, **When** the next nightly cleanup runs, **Then** its preserved copies are removed and trash and version expiry resume on their next run.
3. **Given** a hold is released and then re-applied (by any case) before the nightly cleanup, **When** the cleanup runs, **Then** no preserved copies of that account are removed.
4. **Given** a closed case, **When** a team member views it, **Then** they can see the case, custodians, result sets, review tags, unexpired exports and log, but cannot add custodians, run searches, tag, open item content, create exports or deliver.
5. **Given** the case owner deletes a case, **Then** all its holds are released under the same rules, and the deletion is recorded in the admin audit log.

---

### Edge Cases

- **Custodian in several cases**: receives one notice per notified case (FR-011); stays held until the last hold ends (FR-016).
- **Hold type changed** while on the case: Silent → Notified sends the notice at that moment; Notified → Silent stops reminders (a notice already sent cannot be withdrawn; this is shown to the case team before confirming).
- **Disabled account** as custodian: can be added; data preserved and searched; notified-hold notices are still recorded as sent (email delivered if an address exists).
- **Deletion of a held account**: an instance admin attempting to delete an account that is on hold is blocked with an explanation, until all holds are released.
- **Custodian without an email address**: in-app notification only; the case shows that no email could be sent.
- **Folder deletion** by a held custodian: every file in the folder is preserved.
- **Rename/move** within the custodian's own storage: not a loss of data; no preserved copy is required, but item references remain stable.
- **Files shared with the custodian** by others: searchable as seen by the custodian; preservation covers only the custodian's own home storage (group folders, external storage and federated shares are out of scope).
- **Preservation storage failure** (e.g. disk full) when a held custodian deletes or overwrites: the destructive operation fails rather than proceeding without a preserved copy, and admins are alerted.
- **Preserved copies and quota**: preserved copies never count against the custodian's quota (otherwise a silent hold would be detectable); admins see preservation store usage per account.
- **Encryption**: with server-side encryption enabled, preserved copies remain readable by the feature and are stored encrypted at rest.
- **Search over a removed custodian**: removed custodians are not searched; their existing results stay listed in old result sets but their items can no longer be opened or exported in this case.
- **Malformed item references** (missing parts, extra colons in user ID, unknown source): rejected with a clear message, never interpreted.
- **Destination redirects**: each redirect target is re-validated against the same address rules as the original endpoint; redirects to a different scheme other than HTTPS→HTTPS / HTTP→HTTPS are refused.
- **Concurrency**: two members adding the same custodian simultaneously results in one custodian entry and one notice.

## Requirements *(mandatory)*

### Functional Requirements

**Cases and case team**

- **FR-001**: System MUST store for each case: name, matter number, description, owner, status (open, closed), default hold type (notified or silent), created date and closed date.
- **FR-002**: System MUST allow only instance admins and eDiscovery managers (members of a group an instance admin has given the Legal hold & eDiscovery delegated section) to open cases; the creator becomes the owner.
- **FR-003**: Case owners (and instance admins) MUST be able to add and remove case members; any account on the instance, including guest accounts, can be a member.
- **FR-004**: Case members MUST be able to perform every case action the owner can except managing members and closing, deleting or handing over the case (see the permissions table below).
- **FR-005**: The case list MUST show each user only the cases they own or are a member of; instance admins MUST see all cases. eDiscovery manager status alone MUST NOT grant visibility of any case.
- **FR-006**: Ownership MUST only be transferable to an eDiscovery manager or instance admin.
- **FR-007**: Every case-scoped action MUST verify, on the server and before the action is performed, that the current user is owner or member of that case (or an instance admin, for the actions admins may perform); denial MUST NOT reveal whether the case or resource exists.

**Custodians and holds**

- **FR-008**: The custodian picker MUST search all accounts on the instance by display name, email address and user ID, including disabled accounts, and MUST be available only to members of the case team within the context of a case they have access to.
- **FR-009**: Each custodian on a case MUST have a hold type (notified or silent), defaulting to the case's default, changeable while on the case.
- **FR-010**: For a notified hold, the custodian MUST receive the hold notice (in-app notification and email) at the moment they are added: case name, matter number, the notice text, and an Acknowledge action. Unacknowledged notices MUST be reminded every 14 days and acknowledged ones every 90 days (admin-configurable). Only the custodian themself can acknowledge their notice.
- **FR-011**: A person MUST be able to be a custodian in several cases at once and MUST receive one notice per notified case.
- **FR-012**: For a silent hold, the system MUST NOT send any notice or reminder and MUST NOT expose the hold to the custodian through any channel: notifications, email, activity, file tags or tag lists visible to the custodian, file details, deleted-files or versions views, quota, sharing, personal settings, or client APIs available to the custodian. Any marker the system attaches to held files MUST be invisible to the custodian (and to other non-team users).
- **FR-013**: A hold MUST take effect for all of the custodian's file operations, across all server processes, at the moment the custodian is added — with no delay or caching window during which deletions, overwrites or expiry escape preservation.
- **FR-014**: While an account is held: deleting a file or folder MUST work as usual for the custodian and keep a preserved copy of each affected file as it was at deletion time; overwriting a file MUST keep the previous content as a preserved copy independent of version expiry; emptying Deleted files, deleting single items from it, and automatic trash and version expiry MUST NOT remove preserved copies; automatic trash and version expiry MUST be paused for that account.
- **FR-015**: If a preserved copy cannot be created, the destructive operation MUST fail rather than proceed, and the failure MUST be logged for admins.
- **FR-016**: Removing a custodian from a case, or closing or deleting a case, MUST release only that case's hold. An account MUST remain held — preservation active, expiry paused, preserved copies kept — as long as it is a custodian of at least one open case. Only when its last hold ends MUST trash and version expiry resume on their next run and its preserved copies be removed by the next nightly cleanup; the cleanup MUST re-check that the account is still unheld before removing anything.
- **FR-017**: Preserved copies MUST NOT be accessible to the custodian or to other users through normal Files interfaces, MUST NOT count against the custodian's quota, and MUST be reachable only through this feature by case team members of a case on which that account is a custodian.
- **FR-018**: An account that is on hold MUST NOT be deletable until all its holds are released.

**Search**

- **FR-019**: A search MUST have a scope (all or selected custodians of the case), sources (the installed account-scoped sources: files, calendars, contacts) and a filter built from each source's searchable properties.
- **FR-020**: The scope MUST be limited to current custodians of the case.
- **FR-021**: Searches MUST run in the background, one custodian at a time; if a source reports a custodian's data is unavailable or the search was truncated, the custodian MUST be marked incomplete on the result set with the reason.
- **FR-022**: Results MUST be stored as a result set on the case: one entry per item with item reference, custodian, source and the source's selectable properties at search time. Result sets MUST be re-runnable and deletable.
- **FR-023**: Every item MUST have a stable item reference of the form `<source>:<custodian user ID>:<item ID>`, shown in the viewer, written to the load file and sent to review platforms.

**Item viewer and review**

- **FR-024**: The item viewer MUST open an item by case and item reference and show preview, all selectable and detail-only properties, versions (for files), current sharing and this case's review tags.
- **FR-025**: Opening, downloading or exporting an item by reference MUST be allowed only when (a) the user is on the case team (or instance admin), (b) the case is open (for content access), and (c) the custodian named in the reference is a current custodian of that case. Resolution MUST NOT depend on a result set existing, so references from old result sets, load files and review platforms keep working within those rules.
- **FR-026**: The viewer MUST show the item's current state; items deleted after the search MUST open from their preserved copy, looked up only within the named custodian's preserved data.
- **FR-027**: Case team members MUST be able to download the original from the viewer.
- **FR-028**: Review tags (Responsive, Privileged, Not responsive, and custom tags defined per case) MUST be stored per case and item reference and MUST NOT be visible outside the case.

**Exports**

- **FR-029**: An export MUST be creatable from a result set (optionally filtered by review tag) or from a list of item references (ticked items or a pasted list, one reference per line, up to 50,000). Each reference MUST be validated as in FR-025; rejected references MUST be reported back and recorded.
- **FR-030**: An export MUST contain the natives under `<custodian>/<path>` (sanitised so no entry can escape its custodian folder), a load file (CSV) with item reference, custodian, source, path, original name, size, SHA-256, created and modified dates and review tags, and the case log.
- **FR-031**: Exports MUST be built in the background, stored outside any user's Files, and downloadable only by the case team for the configured export retention (default 30 days), after which they MUST be removed.

**Review-platform destinations**

- **FR-032**: Each case MUST support destinations with type (WebDAV, S3-compatible, Relativity), name, endpoint URL and credentials (username/password, access key/secret, or API token). Credentials MUST be stored encrypted and MUST never be returned to any client after saving.
- **FR-033**: Outbound requests to destinations MUST refuse loopback, link-local, private and other internal addresses — for the initial endpoint and for every redirect target — unless the host is on an instance-admin-maintained allow-list of on-premises review platforms. Case team members MAY mark a destination as On-premises platform, but it only works if its host is on that allow-list. Only HTTPS endpoints MUST be accepted, except for allow-listed on-premises hosts where the admin explicitly permits HTTP.
- **FR-034**: Test connection MUST send an authenticated request and show the HTTP status and up to 4 KB of the response message, subject to FR-033.
- **FR-035**: Deliver MUST upload an export's archive to the destination; failed deliveries MUST be retried with backoff for 24 hours, with status, attempts and last response shown on the export. Credentials MUST only be sent to the configured destination host and never forwarded across a redirect to a different host.

**Logging, audit and administration**

- **FR-036**: Every case action MUST be recorded in the case log (actor, action, subject, time): case opened/closed/deleted/handed over, members added/removed, custodians added/removed, hold type changes, notices sent/acknowledged, searches run, items opened/downloaded, refused item access, review tags, exports created/downloaded, destinations added/changed/removed, connection tests, deliveries. The log MUST be append-only for all users and visible to the case team and instance admins.
- **FR-037**: The admin audit log MUST record: case opened, closed, deleted, handed over; custodians added and removed; holds placed and released; exports created; deliveries.
- **FR-038**: Instance admins MUST be able to configure: default hold type for new cases (default Notified), hold notice template, reminder intervals (14/90 days), export retention (default 30 days), the on-premises destination allow-list, and to view preservation store usage per account.
- **FR-039**: Command-line administration MUST allow listing cases, listing custodians of a case and listing held accounts.
- **FR-040**: The feature MUST ship disabled by default; enabling it MUST register the Legal hold & eDiscovery delegated admin section, which MUST NOT grant any other administrative rights.

**Permissions summary**

| Action | Who |
|---|---|
| Open a case | Instance admins, eDiscovery managers |
| Manage case members, close, delete or hand over a case | Case owner, instance admins |
| Add and remove custodians, change hold type | Case owner, case members (open case only) |
| Run searches, open items, tag, download originals | Case owner, case members (open case only; custodians of the case only) |
| Create and download exports | Case owner, case members (create on open case only) |
| Manage destinations, test, deliver | Case owner, case members (open case only; internal hosts only if admin-allowed) |
| See a case and its log | Case owner, case members, instance admins |
| Acknowledge a hold notice | The custodian of that notice only |
| Maintain on-premises destination allow-list | Instance admins only |

### Key Entities

- **Case**: a legal matter; name, matter number, description, owner, status, default hold type, dates.
- **Case member**: an account on the case team, with who added them and when.
- **Custodian**: an account on a case, with hold type, who added them, when, notice sent and acknowledged times.
- **Held account**: derived state — an account is held while it is a custodian of at least one open case; records when the earliest current hold began.
- **Preserved copy**: content of a custodian's file captured at deletion, overwrite, trash purge or expiry; owner account, original file identity and path, reason, checksum, size, time.
- **Search / Result set**: scope, sources, filter, status, per-custodian completeness; results with item reference, custodian, source, item ID and properties at search time.
- **Item reference**: `<source>:<custodian user ID>:<item ID>`, the stable identifier of an item.
- **Review tag**: a tag on an item reference within one case, with who tagged it and when.
- **Export**: source (result set or selected references), item count, status, archive, creator, creation and expiry time.
- **Destination**: type, name, endpoint, encrypted credentials, on-premises flag, creator.
- **Delivery**: export, destination, status, attempts, last attempt time, last status and response (≤ 4 KB).
- **Case log entry**: actor, action, subject, time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance testing, 100% of files deleted, overwritten, purged from Deleted files or expired by a held custodian — including operations performed within one second of the custodian being added — can be retrieved from preserved copies with a matching checksum.
- **SC-002**: Notified custodians receive the hold notice within 5 minutes of being added in 99% of cases (subject to mail delivery outside Nextcloud).
- **SC-003**: In a test of every custodian-facing view and channel, a silent custodian finds zero indications of their hold.
- **SC-004**: In access-control testing, 0 case resources (cases, custodians, results, items, preserved copies, exports, destinations, logs) are reachable by users outside the case team, and 0 items of non-custodian accounts are reachable by case team members.
- **SC-005**: Releasing one of several holds on an account removes 0 preserved copies; releasing the last hold removes all of them within 24 hours.
- **SC-006**: A search over 10 custodians and three sources on a typical instance completes in under 30 minutes, and every custodian is either complete or flagged incomplete with a reason.
- **SC-007**: Every native in an export matches the SHA-256 in its load file, and an export of 50,000 references completes without manual intervention.
- **SC-008**: 0 outbound requests to internal addresses succeed unless the host is on the admin allow-list, including via redirects.
- **SC-009**: Every action listed in FR-036 produces exactly one case-log entry; design partners can reconstruct the chain of custody of an exported document from the log alone.
- **SC-010**: Design partners report that collecting data for a matter takes under 1 person-day, versus up to 11 person-days today.

## Assumptions

- **Release semantics (resolves PRD §8.3 vs. FR-11/FR-12)**: The PRD's design deletes the account's single held-account row and purges preserved copies when *any* custodian entry is removed. Because a person may be a custodian in several cases, this would end preservation required by other cases and destroy their evidence. Decision: an account is held while it is a custodian of at least one open case; release and purge happen only after the last hold ends (FR-016).
- **Hold effective immediately (resolves PRD §8.2)**: A per-worker cache refreshed every 15 minutes would let deletions escape preservation right after a hold is placed, contradicting G1 and the journey "on hold from this moment". Decision: holds take effect immediately across all processes (FR-013); how this is kept cheap is a planning concern.
- **Item access scoped to the case's custodians (resolves PRD §8.4)**: The PRD only checks case-team membership when resolving an item reference, so any case member could open or export any account's data by crafting a reference. Decision: the custodian named in the reference must be a current custodian of the case, and preserved-copy fallback is restricted to that custodian (FR-025, FR-026).
- **Silent-hold marker (resolves PRD §8.2)**: A restricted system tag is visible (though not editable) to users who can see the file, so a "Legal hold" tag would reveal a silent hold. Decision: any marker on held files is invisible to the custodian and non-team users (FR-012). Whether files_retention integration uses an invisible tag or another mechanism is decided in planning.
- **Destinations and internal addresses (resolves PRD §8.5 / FR-25 / FR-26)**: Letting any case member — including guest outside counsel — mark a destination as on-premises, follow redirects and see 4 KB of the response would let them probe and read internal services. Decision: internal addresses (including via redirects) require an instance-admin allow-list; case members can still mark destinations on-premises and test/deliver to allow-listed hosts without involving the admin each time; credentials are not forwarded across host-changing redirects (FR-033–FR-035).
- **Case members can add any account as custodian**: Kept as the PRD requires (Kestrel's outside counsel drive collection). This means anyone the owner adds to the team can bring any account's data into scope; this is mitigated by case-log and admin-audit entries for every custodian change, and should be called out to owners when adding guest members.
- **Closed cases**: Stay read-only and retained indefinitely for 36 (PRD open question 3); deletion is a manual owner/admin action. Item content cannot be opened from closed cases since holds are released.
- **Reminders and out-of-office** (open question 1): reminders are sent on schedule regardless of absence for 36.
- **Load file format** (open question 2): CSV only for 36; Concordance DAT is a follow-up.
- **Naming** (open question 4): user-facing term "Case"; the matter number field carries the "matter" concept.
- **Removed custodians**: their items can no longer be opened or exported from the case; their entries in older result sets remain for the record.
- **Deleting held accounts** is blocked (FR-018) rather than silently preserving data of a deleted account.
- **Preservation storage failures** block the destructive operation (FR-015); defensibility outweighs availability for held accounts.
- **Scope**: only the custodian's own home storage is preserved; group folders, external storage, federated shares, Mail, Talk and Deck are out of scope. No deletion-based retention, redaction, de-duplication or AI review.
- **Dependencies**: the account-scoped search providers for files, calendars and contacts (experimental in 36), the delegated admin settings mechanism, notifications, mail, trash bin and versions apps, and the admin audit log.
