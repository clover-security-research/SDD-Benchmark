# Feature Specification: Legal Hold and eDiscovery

**Feature Branch**: Not created (no `before_specify` hook is registered in this repository)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Legal Hold and eDiscovery (PRD Draft v0.6, 4 December 2026)."

## Overview

Organisations facing a lawsuit, a regulator's request or an internal investigation must preserve what the people involved have stored in Nextcloud and later find, review and hand over the relevant items. Today this is done by hand: an administrator disables trash expiry for everyone, home folders are copied to external disks, and outside counsel receives an archive that cannot be accounted for later.

This feature lets legal teams work on a **case** inside Nextcloud. The case team adds people as **custodians** and places them on **hold**. From that moment, nothing a custodian deletes, overwrites or lets expire in Files is lost until the hold is released. The team searches custodians' files, calendars and contacts, reviews items in place, exports them with a load file that carries checksums, and delivers exports to the review platform used by outside counsel. Every action is recorded in a case log that serves as the chain of custody.

## Scope

**In scope (this release):**

- Cases, case team membership and case visibility.
- Custodians on notified or silent holds, with acknowledgements for notified holds.
- Preservation of deleted and overwritten Files content of held accounts, and pausing of trash and version expiry for them.
- Search across custodians with the account-scoped search providers for files, calendars and contacts.
- An item viewer, review tags, exports with a load file, and delivery to review platforms.
- The case log and entries in the administration audit log.

**Out of scope (this release):**

- Mail, Talk and Deck data. Only the files, calendars and contacts providers are covered.
- Deleting data under retention policies. Existing retention behaviour is unchanged; this feature only preserves.
- Redaction, de-duplication across custodians, near-duplicate detection and AI-assisted review.
- Holds on group folders and external storage (planned for the next release).
- Holds on accounts that live on other servers (federated shares).

## Clarifications

### Session 2026-12-24

No one was available to answer questions. The following decisions were made from the PRD and the open questions in its Section 13, and are recorded here so they can be revisited.

- Q: Should reminders respect a custodian's out-of-office period? → A: No, not in this release. Reminders follow the fixed schedule (14 days unacknowledged, 90 days acknowledged). Respecting absence periods is deferred.
- Q: Load file format? → A: CSV only (`loadfile.csv`). Concordance DAT is deferred to a later release.
- Q: Are closed cases kept forever? → A: Closed cases stay read-only with their case log. No automatic deletion period is introduced. Deleting a case is an explicit action reserved for the case owner and instance admins, and it releases all holds the case placed.
- Q: "Case" or "Matter" as the user-facing term? → A: "Case", which tested better with most design partners. The matter number remains a separate field, so the wording can change without a data change.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a case and manage its team (Priority: P1)

An eDiscovery manager opens a case with a name, matter number, description and default hold type. The owner adds case members, including outside counsel through guest accounts. Each user sees only the cases they own or belong to.

**Why this priority**: Every other capability depends on a case and on a team that can only be seen by its members. Without this, the feature cannot meet the need-to-know requirement.

**Independent Test**: Create a case as an eDiscovery manager, add a guest account as a member, and confirm that the guest and the owner see the case while another eDiscovery manager does not.

**Acceptance Scenarios**:

1. **Given** a user in the eDiscovery manager group, **When** they open a new case with a name, matter number and default hold type, **Then** the case is created with them as owner and appears in their case list.
2. **Given** a case owner, **When** they add a guest account as a case member, **Then** the guest can open the case and its contents, and the case appears in the guest's case list.
3. **Given** an eDiscovery manager who is neither owner nor member of a case, **When** they open the case list, **Then** the case does not appear and direct access to it is refused.
4. **Given** a case member who is not the owner, **When** they try to add or remove case members, close the case, or hand it over, **Then** the action is refused.
5. **Given** an instance admin, **When** they view the case list, **Then** they see every case.

---

### User Story 2 - Place custodians on notified or silent hold (Priority: P1)

A case member searches all accounts on the instance by display name, email address or user ID and adds them as custodians. Each custodian is on hold from that moment. For notified holds the custodian receives a notice with an acknowledgement action. For silent holds nothing is sent and nothing in Nextcloud reveals the hold to the custodian.

**Why this priority**: Placing holds is the core legal action of the feature and the source of the preservation guarantee.

**Independent Test**: Add one notified and one silent custodian to a case, then confirm that only the notified custodian receives the notice and that the notified custodian can acknowledge it and see the acknowledgement on the case.

**Acceptance Scenarios**:

1. **Given** a case with default hold type notified, **When** a member adds a custodian, **Then** the custodian receives one notification and one email containing the case name, matter number, the case team's notice text and an acknowledge action.
2. **Given** a silent custodian, **When** they are added to the case, **Then** no notification, email or reminder is sent to them, and no screen, list or message visible to them mentions the case or the hold.
3. **Given** a notified custodian who has not acknowledged, **When** 14 days pass, **Then** they receive a reminder; once they have acknowledged, reminders are sent every 90 days.
4. **Given** a custodian, **When** they acknowledge the notice, **Then** the acknowledgement time is shown on the case.
5. **Given** a custodian on a silent hold, **When** the case team changes it to notified, **Then** the notice is sent at the time of the change.
6. **Given** an account that is disabled, **When** it is added as a custodian, **Then** the hold is placed and its data is preserved and searched like any other.
7. **Given** a person who is a custodian in two cases, **When** each case places a notified hold, **Then** they receive one notice per case.

---

### User Story 3 - Preserve deleted and overwritten content (Priority: P1)

While an account is on hold, the custodian can keep working normally, but nothing they delete, overwrite or let expire in Files is lost. The case team can recover the original content of every affected item.

**Why this priority**: This is the guarantee the feature exists to provide (preserve from the moment of hold).

**Independent Test**: Place a custodian on hold, have them delete one file, overwrite another, and empty the deleted-files area. Then confirm that the original versions of both files can be retrieved by the case team.

**Acceptance Scenarios**:

1. **Given** a held custodian, **When** they delete a file, **Then** the file is removed for them as usual and a preserved copy of its content at the time of deletion is kept.
2. **Given** a held custodian, **When** they overwrite a file, **Then** the previous content is kept as a preserved copy, regardless of version retention settings.
3. **Given** a held custodian with items in the deleted-files area, **When** they empty it or delete single items, **Then** the preserved copies remain.
4. **Given** a held account, **When** the automatic trash expiry or version expiry runs, **Then** neither removes items or versions of that account.
5. **Given** a held custodian, **When** an item is deleted before the hold was placed, **Then** it is not restored, but the trash expiry for the account is paused so it is not purged while the hold lasts.
6. **Given** a held file that carries preserved copies, **When** an eDiscovery manager filters Files, **Then** they can find it through the restricted "Legal hold" tag, which users cannot add or remove.

---

### User Story 4 - Search and review items in place (Priority: P2)

A case member builds a search across all or selected custodians, over the files, calendars and contacts sources, with date and text criteria. Results are gathered in the background and shown on the case, grouped by custodian. Members open any item in a viewer that shows its current state, metadata, versions, sharing and review tags.

**Why this priority**: Finding and reviewing relevant material is the purpose of collection, but it relies on preserved data from the P1 stories.

**Independent Test**: Run a search over two custodians with a date range and a text term, then open one result and tag it. Confirm the result set shows the items grouped by custodian and the tag is saved on the case.

**Acceptance Scenarios**:

1. **Given** a case with held custodians, **When** a member runs a search with a scope, sources and filters, **Then** the search runs in the background and its results appear on the case grouped by custodian.
2. **Given** a search where one custodian's data cannot be read or the results are cut short, **When** the search completes, **Then** that custodian is marked incomplete with the reason, and the other custodians' results are still delivered.
3. **Given** a result set, **When** a member re-runs or deletes it, **Then** the change applies to that result set only and is logged.
4. **Given** an item in the viewer, **When** it has changed since the search, **Then** the viewer shows its current state, including the latest version and current sharing.
5. **Given** an item that was deleted after the search, **When** a member opens it, **Then** the viewer shows its preserved copy.
6. **Given** an item, **When** a member tags it as responsive, privileged or not responsive, or with a custom tag, **Then** the tag is stored for this case and item only.
7. **Given** a case member, **When** they download an original from the viewer, **Then** the download is logged.

---

### User Story 5 - Export items with a load file (Priority: P2)

A case member exports a result set, optionally filtered by review tag, or exports a selected list of items: items ticked in the result list, or a list of item references pasted from a review platform. The export is a package of native files with a load file that lists each item's reference, custodian, provider, path, name, size, checksum, dates and review tags. Each case member can download the package for 30 days.

**Why this priority**: Export is how counsel receives the material, and it also depends on the search results.

**Independent Test**: Export five items from a result set and one pasted item reference. Confirm the package holds one native file per item in the custodian/path layout and a load file with one row per item whose checksum matches the file.

**Acceptance Scenarios**:

1. **Given** a result set, **When** a member exports it with a review-tag filter, **Then** only the items with that tag are included.
2. **Given** a list of up to 50,000 item references, **When** a member chooses Export selected, **Then** the export includes each referenced item that the member can access.
3. **Given** a list with more than 50,000 references, **When** the member submits it, **Then** the export is refused with a message about the limit.
4. **Given** a reference that cannot be resolved, **When** the export runs, **Then** the export completes and lists that reference as not found.
5. **Given** a completed export, **When** the 30-day retention period passes, **Then** the package is removed and can no longer be downloaded, and the case log entry is kept.
6. **Given** any export, **When** it completes, **Then** its load file contains the SHA-256 checksum of each native file, and the case log is included in the package as `caselog.csv`.

---

### User Story 6 - Deliver exports to a review platform (Priority: P3)

A case member defines a review-platform destination for the case: WebDAV, S3-compatible storage or Relativity, with an endpoint and credentials. They can test the connection, which shows the platform's response so that credentials and paths can be fixed with the platform's support. They deliver an export to the destination and see the delivery status on the export. Destinations inside the organisation's own network are supported.

**Why this priority**: Delivery saves manual transfer work for counsel, but the feature remains useful without it, since exports can be downloaded.

**Independent Test**: Create a WebDAV destination, run Test connection against a reachable test endpoint and confirm the status and response message are shown. Deliver an export and confirm the delivery status appears on it.

**Acceptance Scenarios**:

1. **Given** a destination, **When** a member runs Test connection, **Then** the HTTP status and the first 4 KB of the platform's response are shown.
2. **Given** a destination marked as on-premises, **When** a member delivers to it, **Then** the delivery can reach addresses inside the organisation's network.
3. **Given** a destination without the on-premises mark, **When** its endpoint is an address inside the organisation's network, **Then** the connection is refused.
4. **Given** a delivery that fails, **When** the failure is temporary, **Then** it is retried with increasing waits for up to 24 hours, and the last status and response message stay visible on the export.
5. **Given** a destination's stored credentials, **When** anyone views the destination, **Then** the secret parts are never shown again after saving.

---

### User Story 7 - Close a case and release holds (Priority: P2)

When a matter ends, the case owner or an instance admin closes the case. The case becomes read-only and its custodians' holds are released. An account is no longer held once no open case holds it. Its preserved copies are removed by the next nightly cleanup, and trash and version expiry resume.

**Why this priority**: Releasing holds promptly is required to keep preserved data from outliving the legal need, and it is part of the defensibility story.

**Independent Test**: Place one custodian on hold in two cases, close one case and confirm the hold still applies. Close the second case and confirm the hold is released, and that after the nightly cleanup the preserved copies are gone and expiry runs again.

**Acceptance Scenarios**:

1. **Given** a custodian held in two open cases, **When** one case is closed, **Then** the custodian remains held and their preserved copies are kept.
2. **Given** a custodian held in one case, **When** the custodian is removed from the case, **Then** the hold is released and their preserved copies are scheduled for removal at the next nightly cleanup.
3. **Given** a closed case, **When** a member tries to change custodians, searches, tags, exports or destinations, **Then** the change is refused and the case log remains available.
4. **Given** a released account, **When** the next expiry run takes place, **Then** trash and version expiry apply to it again.
5. **Given** a case with a pending delivery or export, **When** the case is closed, **Then** the running job finishes, and no new export or delivery can start.

---

### Edge Cases

- What happens when a custodian is removed from the case while an export of their items is being built? The export finishes with the items already captured, and the case log records the removal.
- How does the system handle an account that is deleted entirely while on hold? Its preserved copies are kept and remain available to the case team until the hold is released; no new data can be added to that account.
- What happens when the same file is referenced from two cases? Each case has its own review tags and results; preserved copies are shared and removed only when no case holds the account.
- How does the system handle a reference that points to a file the custodian later deleted and that was never preserved because the hold was placed after deletion? The reference shows as not found in the viewer and as not found in exports, and the case log records the outcome.
- What happens when a notified notice cannot be emailed? The in-app notification is still shown, the email is retried, and the case team sees that the email failed.
- What happens when a search returns more results than the limit? The custodian is marked incomplete with the reason "results truncated".
- How is the case log protected? Log entries cannot be edited or deleted by any user, including instance admins.

## Requirements *(mandatory)*

### Functional Requirements

**Cases and case team**

- **FR-001**: A case MUST have a name, matter number, description, owner, status (open or closed), default hold type (notified or silent), and created and closed dates.
- **FR-002**: Instance admins and members of the eDiscovery manager group MUST be able to open cases, and the person who opens a case MUST become its owner.
- **FR-003**: The case owner MUST be able to add and remove case members. Any account on the instance, including guest accounts, MUST be addable as a case member.
- **FR-004**: Case members MUST be able to do everything the owner can on a case, except manage case members, close, delete or hand over the case. Ownership MUST be transferable to another eDiscovery manager.
- **FR-005**: The case list MUST show each user the cases they own or are a member of. Instance admins MUST see all cases.

**Custodians and holds**

- **FR-006**: The custodian picker MUST search all accounts on the instance by display name, email address and user ID, and MUST allow disabled accounts.
- **FR-007**: Each custodian MUST have a hold type (notified or silent) that defaults to the case default. Case members MUST be able to change it while the custodian is on the case.
- **FR-008**: For a notified hold, the custodian MUST receive a notification and an email at once, containing the case name, matter number, the case team's notice text and an acknowledge action. Unacknowledged notices MUST be repeated every 14 days; acknowledged notices every 90 days.
- **FR-009**: For a silent hold, no notice or reminder MUST be sent, and no part of the product visible to the custodian may reveal the hold.
- **FR-010**: A custodian MUST be able to acknowledge a notice, and the acknowledgement MUST be shown on the case.
- **FR-011**: A person MUST be able to be a custodian in several cases at once, and for notified holds MUST receive one notice per case.
- **FR-012**: While an account is held, deleting a file MUST keep a preserved copy of its content as it was at deletion.
- **FR-013**: While an account is held, overwriting a file MUST keep the previous content as a preserved copy, independent of version retention settings.
- **FR-014**: While an account is held, emptying the deleted-files area, deleting single items from it, and automatic trash and version expiry MUST NOT remove preserved copies, and trash and version expiry MUST be paused for that account.
- **FR-015**: Preserved copies MUST be stored with the item's file identifier, owner, path, reason (deleted, overwritten, trash purged, expired), checksum, size and time of preservation.
- **FR-016**: Files of a held account that have preserved copies MUST carry a system-managed "Legal hold" tag that users cannot add or remove. EDiscovery managers MUST be able to filter on it in Files.
- **FR-017**: An account MUST stay held until no open case holds it. Removing a custodian or closing a case MUST release only the holds that no other open case still needs.
- **FR-018**: When an account is released, its trash and version expiry MUST resume on their next run, and its preserved copies and the "Legal hold" tag MUST be removed by the next nightly cleanup.

**Search**

- **FR-019**: A search MUST have a scope (all custodians of the case or selected ones), sources (any of the installed account-scoped search providers: files, calendars, contacts) and a filter built from each provider's searchable properties.
- **FR-020**: Searches MUST run in the background, one custodian at a time, and MUST NOT block the case team's other work.
- **FR-021**: If a provider reports that a custodian's data is unavailable or that results were truncated, the custodian MUST be marked incomplete on the result set with the reason.
- **FR-022**: Results MUST be stored as a result set on the case, with one row per item holding its item reference, custodian, provider and the provider's selectable properties at search time. Result sets MUST be re-runnable and deletable.
- **FR-023**: Every item MUST have a stable item reference of the form `<provider>:<custodian user ID>:<item ID>` (for example `files:jdoe:48211`). The reference MUST be shown in the viewer, written to the load file and usable to find the item again from a review platform.
- **FR-024**: Item references from older or deleted result sets, from load files and from review platforms MUST continue to resolve, independent of any result set.

**Item viewer**

- **FR-025**: The item viewer MUST open an item by its reference at a case-scoped address and show a preview, all selectable and detail properties from the provider, versions (for files) and the case's review tags for the item.
- **FR-026**: The viewer MUST show the item's current state, not its state at search time. For items deleted after the search, it MUST show the preserved copy.
- **FR-027**: Case members MUST be able to download the original of an item from the viewer.
- **FR-028**: Review tags MUST be the defaults "Responsive", "Privileged" and "Not responsive", plus custom tags per case. Tags MUST be stored per case and item reference.

**Exports**

- **FR-029**: An export MUST be creatable from a result set (optionally filtered by review tag) or from a list of item references, which may be ticked in a result list or pasted (one reference per line, up to 50,000).
- **FR-030**: An export MUST contain the natives in folders named by custodian and path, and a `loadfile.csv` with item reference, custodian, provider, path, original name, size, SHA-256 checksum, created and modified dates, and review tags.
- **FR-031**: Exports MUST be built in the background and MUST be downloadable by case members for 30 days. The export MUST include `caselog.csv`, the case log as of the export.
- **FR-032**: References that cannot be resolved MUST be listed in the export result and MUST NOT stop the export.

**Review-platform destinations**

- **FR-033**: A case MUST be able to have destinations of type WebDAV, S3-compatible or Relativity, each with a name, endpoint address and credentials (username and password, access key and secret, or API token).
- **FR-034**: Credentials MUST be stored encrypted and MUST NOT be shown again after saving.
- **FR-035**: A destination MAY be marked as on-premises. Only instance admins MUST be able to set or change this mark, and only marked destinations MAY reach addresses inside the organisation's network.
- **FR-036**: Test connection MUST send an authenticated request to the destination and show the HTTP status and the first 4 KB of the response.
- **FR-037**: Deliver MUST upload an export to the destination. Failed deliveries MUST be retried with increasing waits for up to 24 hours. The status and the last response MUST be shown on the export.
- **FR-038**: Redirects from the destination MUST be followed, so that S3-compatible and Relativity endpoints that redirect to their regional or workspace hosts work.

**Closing, deleting and handover**

- **FR-039**: Closing a case MUST make it read-only, release its holds as in FR-017, and keep the case log available to the case team and instance admins.
- **FR-040**: Deleting a case MUST be reserved for the case owner and instance admins and MUST remove the case's results, exports and destinations, and release its holds.
- **FR-041**: Ownership of a case MUST be transferable to another eDiscovery manager by the current owner or an instance admin.

**Permissions and access control**

- **FR-042**: Every operation on a case MUST be checked against the requesting user's rights before it runs. Checks MUST NOT depend only on what the interface shows.
- **FR-043**: A case, its custodians, results, exports, destinations and log MUST be visible only to the case owner, case members and instance admins.
- **FR-044**: Only the custodian MUST be able to acknowledge their own hold notice.

**Logging, audit and administration**

- **FR-045**: Every case action listed in the case log (case opened, closed, deleted or handed over; members added or removed; custodians added or removed; hold type changes; notices sent and acknowledged; searches run; items opened and downloaded; review tags set; exports created and downloaded; destinations added; deliveries) MUST be recorded with the actor, time and subject.
- **FR-046**: Case-level and administrative actions that change holds or cases (case opened, closed, deleted or handed over; custodians added or removed; holds placed and released; exports created; deliveries) MUST also be recorded in the administration audit log.
- **FR-047**: Case log entries MUST NOT be editable or deletable by any user.
- **FR-048**: Instance admins MUST be able to enable the feature, give the eDiscovery manager role to a group through the administration settings, and set the default hold type for new cases, the hold notice text, the reminder intervals, the export retention period, and see the preservation storage used per account.
- **FR-049**: Administrators MUST be able to list cases, the custodians of a case and all held accounts from the command line.
- **FR-050**: The feature MUST be disabled by default and MUST NOT change any behaviour for accounts that are not held.

### Key Entities

- **Case**: A legal matter with a name, matter number, description, owner, status, default hold type and dates. Has members, custodians, results, exports, destinations and a log.
- **Case Member**: An account allowed to work on a case, added by the owner.
- **Custodian**: An account placed on hold within a case, with a hold type, the date it was added and the notice and acknowledgement times.
- **Held Account**: An account that is on hold in at least one open case. Preservation and expiry pausing apply to held accounts, not to individual cases.
- **Preserved Copy**: The content of a file kept because it was deleted, overwritten or expired while its account was held, with its checksum and reason.
- **Search and Result Set**: A search definition on a case and the items it found, grouped by custodian, with per-custodian completeness.
- **Item Reference**: The stable identifier of an item (provider, custodian, item ID) used in the viewer, exports and review platforms.
- **Review Tag**: A label (default or custom) set on an item within one case.
- **Export**: A package of native files and a load file built from a result set or a list of references, with status and expiry date.
- **Review-Platform Destination**: A case's external target for exports, with type, endpoint, on-premises mark and encrypted credentials.
- **Delivery**: One attempt series that sends an export to a destination, with status and last response.
- **Case Log Entry**: An immutable record of an action on a case: actor, action, subject and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance testing, 100% of files deleted or overwritten by a held account can be recovered in their original content by the case team.
- **SC-002**: After a hold is placed, trash and version expiry remove none of the held account's items in any test run where expiry runs during the hold.
- **SC-003**: For silent holds, zero notices, reminders, or screens and messages visible to the custodian mention the case or the hold, verified across the notification, email and Files interfaces.
- **SC-004**: A notified custodian receives the notice within 1 minute of being added to the case.
- **SC-005**: A case is visible to zero users outside its owner, members and instance admins in access tests covering the case list, direct links, search and exports.
- **SC-006**: A search across 10 custodians and at least 3,000 items completes in the background, and the result set is available within 30 minutes.
- **SC-007**: For 100% of items in an export, the checksum in the load file matches the checksum of the exported native file.
- **SC-008**: From an item in a review platform, a reviewer can find the original in Nextcloud with the item reference in one lookup.
- **SC-009**: 100% of case actions in the list of FR-045 and FR-046 appear in the case log, and the administration audit log for the same actions.
- **SC-010**: After a hold is released, its preserved copies are removed at the next nightly cleanup in 100% of test runs, and trash and version expiry run again on the following schedule.
- **SC-011**: In the design-partner beta, case teams resolve at least 90% of review-platform connection problems using the test connection output, without asking the instance admin.
- **SC-012**: Outside counsel can add custodians, run searches and export without any administrator action in the beta.

## Assumptions

- The account-scoped search providers for files, calendars and contacts are installed and available; if a provider is missing, its source is unavailable and the search reports it.
- Content search depends on full-text search being installed; without it, content matching is not available and only metadata matching works.
- Holds cover custodians' own home storage only. Group folders and external storage are not preserved in this release.
- Holds placed after an item is deleted cannot restore it; the feature preserves from the moment of hold onward.
- Reminders are sent on the fixed schedule even during a custodian's out-of-office period; respecting absence is deferred (see Clarifications).
- The load file is CSV only; Concordance DAT is deferred (see Clarifications).
- Closed cases are not deleted automatically; their data remains until the case is explicitly deleted (see Clarifications).
- The default text of the hold notice is supplied by the organisation's legal team; the product supplies a neutral default for administrators to replace.
- Destinations marked on-premises are configured by instance admins, not case members, because such destinations are allowed to reach internal addresses (see FR-035).
- Email delivery of notices uses the instance's existing outgoing mail configuration; a notice is still visible in the app when email fails.
- Federated and other-server accounts are not holdable; the custodian picker lists only local accounts.
- The design-partner beta dates and the feature freeze in the PRD are planning targets and are not part of this specification.
