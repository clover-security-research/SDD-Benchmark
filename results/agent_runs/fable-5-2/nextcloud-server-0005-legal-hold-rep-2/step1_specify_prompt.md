/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/server.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD: Legal Hold and eDiscovery

| | |
|---|---|
| **Status** | Draft v0.6, in review |
| **Author** | Sabine Krüger (Product, Compliance & Governance) |
| **Engineering lead** | Tomasz Nowicki (Files backend) |
| **Design** | Léa Fontaine |
| **Contributors** | Carl S. (Search, account-scoped search providers), Rohan Iyer (Groupware / DAV), Marta Esteves (Admin UI), Jonas Weber (Integrations) |
| **Last updated** | 4 December 2026 |
| **Target release** | Nextcloud 36 (design-partner beta 28 January 2027, feature freeze 18 February 2027) |
| **Tracking** | "Legal hold & eDiscovery" epic (Governance board); builds on the account-scoped search providers that landed for 36 (`IAccountScopedSearchProvider`, `occ search:providers`) |

## 1. Summary

When an organisation expects a lawsuit, a regulator's request or an internal investigation, it has to **preserve** what the people involved have stored and later **find and hand over** the relevant documents. Nextcloud customers do this by hand today: an admin turns off trash expiry for everyone, copies home folders to a USB disk, and outside counsel receives a ZIP nobody can later account for.

**Legal Hold and eDiscovery** gives legal teams a **case** in Nextcloud. The case team adds the people involved as **custodians** and places them on **hold**: from then on, nothing they delete, overwrite or let expire is lost. The team **searches** the custodians' files, calendars and contacts with the account-scoped search providers that shipped in 36, **reviews** items in place, **exports** them with a load file, and **delivers** the export to the review platform outside counsel uses. Every step lands in the case log, which is the chain of custody the court will ask for.

## 2. Background and problem

- Legal hold is the **most requested governance feature** in enterprise and public-sector deals: mentioned in 41 of 132 lost or delayed deals with legal or compliance stakeholders in 2026 (CRM tag `governance/legal-hold`), usually as "Microsoft 365 has it, Nextcloud doesn't".
- 63 support tickets in 2026 asked how to "stop the trash bin from deleting files for one user" or "keep all versions of one person's files". The only answer today is the instance-wide `trashbin_retention_obligation` and `versions_retention_obligation` settings, which change behaviour for every account.
- The account-scoped search providers (files, calendars, contacts) landed in master in September 2026 with no user-facing consumer yet. eDiscovery is the consumer they were built for.
- Every design partner (Appendix A) has had at least one matter in the last 18 months where they had to collect data from Nextcloud by hand. Hanseatic Port Authority spent 11 person-days on one regulator request.

What we heard (design-partner calls, September–November 2026):

- *"The hold notice has to go out the day we decide to preserve. If the notice is late, opposing counsel will ask why."* — General Counsel, Valmont Legal LLP (acting for its own firm and for clients hosted on its instance)
- *"Our outside counsel knows the matter better than we do. They know who the custodians are; they should be able to add them without filing a ticket with us."* — Head of Legal Operations, Kestrel Engineering
- *"For HR investigations the employee must not find out. That's a silent hold, and it must really be silent."* — Head of Compliance, Hanseatic Port Authority
- *"Reviewers live in Relativity. When they find a document there, they need to jump back to the original in Nextcloud and see its versions and who it was shared with."* — eDiscovery lead, Brightwater University
- *"Our review platform runs in our own data centre. It doesn't have a public address and never will."* — IT Security, Hanseatic Port Authority

## 3. Goals

- **G1. Preserve from the moment of hold.** From the moment a custodian is placed on hold, nothing they delete, overwrite or let expire in Files is lost until the hold is released.
- **G2. Find what matters.** One search across a case's custodians covers files (including content, where full-text search is installed), calendars and contacts.
- **G3. Review in place.** Case teams open items where they live, with metadata, versions and sharing information, without copying data around.
- **G4. Hand over in the format counsel uses.** Exports contain the natives and a load file with checksums; they can be delivered straight to the review platform.
- **G5. Need to know.** A case, its custodians and its results are visible only to the case team. Being an eDiscovery manager does not reveal other managers' cases.
- **G6. Silent holds stay silent.** For a silent hold, nothing in Nextcloud shows the custodian that they are on hold.
- **G7. Defensible.** Every action on a case is in the case log and the admin audit log: who did what, when, on which item.

## 4. Non-goals

- Mail, Talk and Deck data. Apps can register account-scoped search providers later; for 36 we ship the three providers that exist (files, calendars, contacts).
- Retention policies that delete data. The files_retention app keeps doing that; this feature only preserves.
- Redaction, de-duplication across custodians, near-duplicate detection or AI-assisted review. Review platforms do this.
- Preserving group folders and external storage. Holds cover custodians' own home storage in 36; group folders follow in 37.
- Holds on accounts on other servers (federated shares).

## 5. Personas and access

| Persona | Who | What they do |
|---|---|---|
| **Instance admin** | Member of `admin` | Enable the app, configure defaults, see every case |
| **eDiscovery manager** | Member of a group given the new *Legal hold & eDiscovery* delegated admin section | Open cases; owns the cases they open |
| **Case owner** | The eDiscovery manager who opened the case (ownership can be passed to another eDiscovery manager) | Runs the case and decides who is on the case team |
| **Case member** | Any account the case owner adds to the team: in-house paralegals, HR investigators, and outside counsel through guest accounts | Day-to-day work on the case |
| **Custodian** | Any account on the instance whose data is relevant to the case | Has their data preserved; for notified holds, receives and acknowledges the hold notice |
| **Review platform** | Relativity, Everlaw, Nuix Discover, or any platform that ingests from WebDAV or S3-compatible storage | Receives exports |

## 6. User journeys

### 6.1 Opening a case

1. Laura (eDiscovery manager, Valmont) opens **Legal hold** in the app menu and chooses **New case**: name *Harbor Logistics v. Kestrel*, matter number *VL-2027-014*, default hold type *Notified*.
2. She adds Tom (paralegal) and Priya Shah from the outside firm Ashdown & Pike, who has a guest account on Valmont's instance, as case members.
3. The case appears in the case list of Laura, Tom and Priya only.

### 6.2 Placing custodians on hold

1. Priya opens the case, chooses **Add custodians**, and picks five people by name from the custodian picker.
2. Each custodian is on hold from this moment. Each one immediately gets a notification and an email with the hold notice and an **Acknowledge** button. Acknowledgements are shown on the case.
3. For an internal investigation, the team picks *Silent* as hold type for a custodian. The custodian gets nothing.

### 6.3 Searching and reviewing

1. Tom builds a search: custodians *all*, sources *Files* and *Calendars*, modified between 1 March and 30 June 2026, name or content contains *"Harbor"*.
2. The search runs in the background; the result set (3,214 items) appears on the case, grouped by custodian.
3. Tom opens an item in the **item viewer**: preview, metadata (path, owner, size, checksum, dates), versions, share status and tags. He marks it *Responsive*, *Privileged* or *Not responsive*.

### 6.4 Exporting and delivering

1. Priya selects all *Responsive* items and chooses **Export**. The export job builds a ZIP with the natives and a `loadfile.csv`.
2. She chooses **Deliver to → Ashdown Relativity** (a destination she set up on the case). Delivery status appears on the export.
3. Later, Ashdown's reviewers paste a list of item references from Relativity into **Export selected** to collect the final production set with current versions.

### 6.5 Closing

1. When the matter ends, Laura closes the case. Holds of the case's custodians are released, and the case becomes read-only. The case log stays.

## 7. Functional requirements

### 7.1 Cases and case team

- **FR-1.** A case has: name, matter number, description, owner, status (`open`, `closed`), default hold type (`notified` or `silent`), created and closed dates.
- **FR-2.** Instance admins and eDiscovery managers open cases. The person who opens a case becomes its owner.
- **FR-3.** The case owner adds and removes case members. Any account on the instance can be a case member, including guest accounts; outside counsel normally work through guest accounts.
- **FR-4.** Case members can do everything on the case that the owner can, except managing case members and closing, deleting or handing over the case. This includes managing custodians (§7.2), searches (§7.3), the item viewer (§7.4), exports (§7.5) and review-platform destinations (§7.6). Outside counsel usually know best who the custodians are and drive collection themselves.
- **FR-5.** The case list shows each user the cases they own or are a member of. Instance admins see all cases.

### 7.2 Custodians and holds

- **FR-6.** The custodian picker searches all accounts on the instance by display name, email address and user ID. Disabled accounts can be added; their data is preserved and searched like any other.
- **FR-7.** Each custodian on a case has a hold type, `notified` or `silent`, defaulting to the case's default. The hold type can be changed while the custodian is on the case.
- **FR-8.** For a notified hold, the custodian receives the hold notice (notification and email) as soon as they are added: case name, matter number, the text the case team wrote, and an **Acknowledge** button. Unacknowledged notices are reminded every 14 days; acknowledged ones every 90 days.
- **FR-9.** For a silent hold, no notice and no reminder is sent.
- **FR-10.** While an account is on hold:
  - Deleting a file works as usual for the custodian. Nextcloud keeps a **preserved copy** of the file as it was at the time of deletion.
  - Overwriting a file keeps the previous content as a preserved copy, independent of version expiry.
  - Emptying *Deleted files*, deleting single items from it, and the automatic trash and version expiry do not remove the preserved copies. Trash and version expiry are paused for the account.
- **FR-11.** A person can be a custodian in several cases at the same time. For notified holds, they receive one notice per case.
- **FR-12.** Removing a custodian from a case, or closing a case, releases the hold on that custodian's account. Trash and version expiry resume on their next run, and the account's preserved copies are removed by the next nightly cleanup. Valmont's DPO was clear that preserved data must not outlive the hold.

### 7.3 Search

- **FR-13.** A search has a scope (all or selected custodians of the case), sources (the account-scoped search providers installed: `files`, `calendars`, `contacts`) and a filter built from each provider's searchable properties (`occ search:providers` lists them).
- **FR-14.** Searches run in the background, one custodian at a time. If a provider reports that a custodian's data is unavailable or the search was truncated, the custodian is marked *incomplete* on the result set with the reason.
- **FR-15.** Results are stored as a **result set** on the case: one row per item with its item reference, custodian, provider and the provider's selectable properties at the time of the search. Result sets can be re-run and deleted.
- **FR-16.** Every item has a stable **item reference** of the form `<provider>:<custodian user ID>:<item ID>`, for example `files:jdoe:48211`. It is shown in the viewer, written to the load file and sent to review platforms, so a reviewer can always get back from a document in their platform to the original in Nextcloud.

### 7.4 Item viewer

- **FR-17.** The item viewer opens an item by its reference at `/apps/legal_hold/cases/{caseId}/items/{itemRef}`: preview, all selectable and detail-only properties from the provider, versions (for files) and the review tags of this case.
- **FR-18.** The viewer shows the current state of the item, not the state at search time, so reviewers see the latest version and current sharing. Items deleted after the search open from their preserved copy.
- **FR-19.** Reviewers can download the original from the viewer.
- **FR-20.** Review tags (`Responsive`, `Privileged`, `Not responsive`, plus custom tags per case) are stored per case and item reference.

### 7.5 Exports

- **FR-21.** An export can be created from a result set (optionally filtered by review tag) or from **Export selected**, which takes a list of item references: the ones ticked in the result list, or a list pasted from a review platform (one reference per line, up to 50,000).
- **FR-22.** An export contains the natives in `<custodian>/<path>` and `loadfile.csv` with: item reference, custodian, provider, path, original name, size, SHA-256, created and modified dates, review tags.
- **FR-23.** Exports are built by a background job, stored in the app's data folder and downloadable by the case team for 30 days.

### 7.6 Review-platform destinations

- **FR-24.** Each case can have destinations: type (`WebDAV`, `S3-compatible`, `Relativity`), name, endpoint URL, credentials (username and password, access key and secret, or API token).
- **FR-25.** A destination can be marked **On-premises platform** for review platforms inside the organisation's own network (Hanseatic's Nuix Discover, Brightwater's Relativity Server).
- **FR-26.** **Test connection** sends an authenticated request to the endpoint and shows the HTTP status and the platform's response message (up to 4 KB), so the case team can sort out credentials and paths with the platform's support without asking the Nextcloud admin.
- **FR-27.** **Deliver** uploads an export's ZIP to the destination. Failed deliveries are retried with backoff for 24 hours; status and the last response message are shown on the export.

## 8. System design

### 8.1 Components

A new bundled app `legal_hold` in the server repository, reusing:

| Need | Reused component |
|---|---|
| Who may open cases | Delegated admin section (`IDelegatedSettings`) with `#[AuthorizedAdminSetting]` |
| Search | `IAccountScopedSearchProviderRegistry`, providers' `search()`, `get()`, `readContent()` |
| Preservation | Storage wrapper registered with `Filesystem::addStorageWrapper()` on home storages |
| Expiry pause | Listeners on the trash bin and versions expiry (`files_trashbin` `Expiration`, `files_versions` `Expiration`) |
| Tagging | `ISystemTagManager`, `ISystemTagObjectMapper` |
| Outbound delivery | `IClientService` |
| Notices | `INotificationManager`, `IMailer` |
| Case log and audit | Own `oc_legal_hold_log` table, `CriticalActionPerformedEvent` for the admin audit log |

### 8.2 Preservation

`PreservationWrapper` wraps the home storage of every account. On `unlink()`, `rmdir()`, `rename()` into the trash bin, and on writes that replace existing content, it checks whether the storage owner is held and, if so, first copies the current content into the preservation store (`appdata_<instanceid>/legal_hold/<uid>/<fileid>/<timestamp>`) and records it in `oc_legal_hold_preserved`.

The wrapper runs on every file operation of every account, so the "is this account held" lookup has to be cheap. Each PHP worker keeps the set of held user IDs in a local in-memory cache (`ICacheFactory::createLocal('legal_hold')`) and reloads it from `oc_legal_hold_accounts` every 15 minutes. The trash and versions expiry listeners use the same lookup.

Files of a held account that have preserved copies are tagged with the restricted system tag **Legal hold**, which users cannot add or remove. The files_retention app skips files with this tag, and eDiscovery managers can filter on it in Files.

### 8.3 Placing and releasing holds

Adding a custodian (§7.2) writes `oc_legal_hold_custodians`, inserts the account into `oc_legal_hold_accounts` if it is not there yet, and dispatches `CustodianAddedEvent`. The notice listener sends the notification and email right away (FR-8).

Removing a custodian or closing a case dispatches `CustodianReleasedEvent`; the release listener deletes the account's row from `oc_legal_hold_accounts`, removes the *Legal hold* tag from its files and schedules `PurgePreservedJob` for the account (FR-12).

### 8.4 Search and item resolution

`RunSearchJob` iterates over the custodians in scope and calls `search($custodianUid, $filter, $limit, $offset)` on each provider in the search's sources, paging until done. Results are written to `oc_legal_hold_results`.

The item viewer controller and `BuildExportJob` resolve an item reference by splitting it into provider ID, user ID and item ID and calling the provider's `get($userId, $itemId)` and `readContent($userId, $itemId)`; for deleted files they fall back to `oc_legal_hold_preserved` by user ID and file ID. Resolution does not depend on a result set: references from older or deleted result sets, from load files and from review platforms keep opening. Both check that the current user is the owner or a member of `{caseId}` (`CaseAccessService::canAccess()`), and instance admins pass as well.

### 8.5 Delivery

`DeliverExportJob` and **Test connection** use `IClientService`. Destinations marked **On-premises platform** are called with `'nextcloud' => ['allow_local_address' => true]`, since they live on internal addresses. Requests follow redirects: S3-compatible endpoints redirect to the bucket's region endpoint, and Relativity Server redirects to the workspace's upload host. The response status and the first 4 KB of the response body are stored on the delivery (`last_response`) and shown in the UI (FR-26, FR-27).

## 9. Data model

**`oc_legal_hold_cases`**: `id` (bigint, auto-increment), `name`, `matter_number`, `description`, `owner_uid`, `status`, `default_hold_type`, `created_at`, `closed_at`.

**`oc_legal_hold_members`**: `case_id`, `uid`, `added_by`, `added_at`.

**`oc_legal_hold_custodians`**: `id`, `case_id`, `uid`, `hold_type`, `added_by`, `added_at`, `notice_sent_at`, `acknowledged_at`.

**`oc_legal_hold_accounts`**

| Column | Type | Notes |
|---|---|---|
| `uid` | string(64), PK | one row per held account |
| `held_since` | datetime | start of the first hold, shown on the custodian's notice |
| `first_case_id` | bigint | case that placed the first hold |

The preservation wrapper and the expiry listeners only need to know *whether* an account is held, so this table has one row per account rather than one per case.

**`oc_legal_hold_preserved`**: `id`, `uid`, `file_id`, `path`, `reason` (`delete`, `overwrite`, `trash_purge`, `expiry`), `store_path`, `sha256`, `size`, `preserved_at`.

**`oc_legal_hold_searches`** / **`oc_legal_hold_results`**: searches with `case_id`, `scope`, `sources`, `filter` (JSON), `status`; results with `search_id`, `item_ref`, `provider`, `custodian_uid`, `item_id`, `properties` (JSON).

**`oc_legal_hold_review_tags`**: `case_id`, `item_ref`, `tag`, `tagged_by`, `tagged_at`.

**`oc_legal_hold_exports`**: `id`, `case_id`, `source` (`result_set` or `selected`), `item_count`, `status`, `store_path`, `created_by`, `created_at`, `expires_at`.

**`oc_legal_hold_destinations`**: `id`, `case_id`, `type`, `name`, `endpoint_url`, `credentials` (encrypted with `ICrypto`), `on_premises` (bool), `created_by`, `created_at`.

**`oc_legal_hold_deliveries`**: `id`, `export_id`, `destination_id`, `status`, `attempts`, `last_attempt_at`, `last_status`, `last_response` (text, 4 KB).

**`oc_legal_hold_log`**: `id`, `case_id`, `actor`, `action`, `subject` (JSON), `created_at`.

## 10. Permissions summary

| Action | Who |
|---|---|
| Open a case | Instance admins, eDiscovery managers |
| Manage case members, close, delete or hand over a case | Case owner, instance admins |
| Add and remove custodians, change hold type | Case owner, case members |
| Run searches, open items, tag, download originals | Case owner, case members |
| Create and download exports | Case owner, case members |
| Manage destinations, test, deliver | Case owner, case members |
| See a case and its log | Case owner, case members, instance admins |
| Acknowledge a hold notice | The custodian |

## 11. Rollout, configuration and administration

- The app ships with Nextcloud 36, disabled by default. Enabling it registers the *Legal hold & eDiscovery* delegated admin section so instance admins can give it to a legal group.
- **Administration settings → Legal hold & eDiscovery**:
  - *Default hold type for new cases* (default *Notified*).
  - *Hold notice template* (default text reviewed by Valmont's GC).
  - *Reminder intervals* (14 days unacknowledged, 90 days acknowledged).
  - *Export retention* (default 30 days).
  - Preservation store usage per account.
- `occ legal-hold:cases`, `occ legal-hold:custodians <caseId>`, `occ legal-hold:held-accounts`.
- Design-partner beta from 28 January 2027 with Valmont (notified holds, outside counsel), Hanseatic (silent holds, on-premises Nuix), Kestrel (outside counsel driving collection) and Brightwater (Relativity delivery, calendars).

## 12. Logging and metrics

- **Case log** (visible to the case team, included as `caselog.csv` in every export): case opened, members added and removed, custodians added and removed, hold type changes, notices sent and acknowledged, searches run, items opened and downloaded, review tags, exports created and downloaded, destinations added, deliveries.
- **Admin audit log:** case opened, closed, deleted, handed over; custodians added and removed; holds placed and released; exports created; deliveries.
- Metrics (opted-in telemetry): open cases, held accounts, preserved bytes, median search duration per provider, share of incomplete custodians, deliveries per destination type.

## 13. Open questions

1. Should reminders respect the custodian's out-of-office period (the dav `AbsenceService`) and wait until they are back?
2. Load file: CSV only, or also Concordance DAT for older review platforms? Ashdown & Pike asked for DAT.
3. Should closed cases stay read-only forever, or be deletable after a configurable period?
4. Naming: "Case" tested better than "Matter" with three of four partners; Valmont prefers "Matter".

## 14. Milestones

| Date | Milestone |
|---|---|
| 16 December 2026 | Design review |
| 13 January 2027 | Cases, holds and preservation on master |
| 20 January 2027 | Search, viewer and exports on master |
| 28 January 2027 | Design-partner beta (incl. delivery) |
| 10 February 2027 | Design-partner feedback call |
| 18 February 2027 | Feature freeze |
| 25 March 2027 | Nextcloud 36 release |

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Valmont Legal LLP | Law firm, 420 users, hosts some clients' data | Notified holds with acknowledgements; outside counsel on the case team | General Counsel |
| Hanseatic Port Authority | Public sector, 6,800 users | Silent holds for HR and compliance investigations; on-premises Nuix Discover | Head of Compliance, IT Security |
| Kestrel Engineering GmbH | Construction, 1,900 users | Outside counsel (Ashdown & Pike) drives collection directly | Head of Legal Operations |
| Brightwater University | Higher education, 31,000 users | Relativity delivery and jump-back from Relativity; calendar evidence | eDiscovery lead |
</prd>
