---

description: "Task list for Legal Hold and eDiscovery"
---

# Tasks: Legal Hold and eDiscovery

**Input**: Design documents from `/specs/001-legal-hold-ediscovery/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The repository's `AGENTS.md` requires tests for every logic change (PHPUnit in `apps/legal_hold/tests/Unit` and `tests/Integration`, Behat for multi-user flows, Vitest for Vue). Within a story, write the tests first and see them fail.

**Organization**: Tasks are grouped by user story (US1–US8, as in spec.md) so each can be implemented and tested independently.

**Delivery note (AGENTS.md)**: The work is large. Open a discussion ticket first and deliver it as a series of PRs: (1) Setup + Foundational + US2 preservation core, (2) US1 cases + log, (3) US3/US4 search and viewer, (4) US5 export, (5) US6 delivery, (6) US7/US8 release, admin, CLI. Every commit carries the `Assisted-by` trailer and no `Signed-off-by`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1…US8)
- Every new file gets the SPDX AGPL-3.0-or-later header.
- Table and field names refer to [data-model.md](data-model.md) as `data-model.md` `table.field`. Constraints are defined there and are not repeated here.

## Path Conventions

Bundled app at `apps/legal_hold/` (namespace `OCA\LegalHold`), with narrow edits in `apps/files_trashbin`, `apps/files_versions`, `apps/admin_audit`, `core/shipped.json`, `build/integration` and `.github/workflows`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the app skeleton and register it as a bundled, disabled-by-default app.

- [X] T001 Create `apps/legal_hold/appinfo/info.xml` (id `legal_hold`, Nextcloud 36, dependencies on `files_trashbin`, `files_versions`, `notifications`; background jobs, commands, delegated settings, repair steps) and an empty `apps/legal_hold/appinfo/routes.php`
- [X] T002 [P] Create `apps/legal_hold/lib/AppInfo/Application.php` with the bootstrap `register()`/`boot()` skeleton, plus `apps/legal_hold/img/app.svg`
- [X] T003 [P] Register the app in `core/shipped.json` under shipped apps only (not `alwaysEnabled`), so it stays disabled by default (FR-036)
- [X] T004 [P] Add Vue 3 + TypeScript + Vite scaffolding: `apps/legal_hold/package.json` entry in the root workspace, `apps/legal_hold/vite.config.ts`, `apps/legal_hold/src/main.ts`, following `apps/files_reminders`
- [X] T005 [P] Add `apps/legal_hold/tests/bootstrap.php`, `apps/legal_hold/tests/Unit/` and `tests/Integration/` skeletons and a PHPUnit config consistent with other bundled apps
- [X] T006 [P] Register the Behat suite directory `build/integration/legal_hold_features/` (with a `legal_hold.feature` stub) and add it to `.github/workflows/integration-sqlite.yml` like `files_reminders`
- [X] T007 Run `build/autoloaderchecker.sh` to generate `apps/legal_hold/composer/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, hold registry, case access, case log and admin-audit plumbing that every story needs.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T008 Write migration `apps/legal_hold/lib/Migration/Version001000Date20261224000000.php` creating all tables of `data-model.md` (`lh_cases`, `lh_members`, `lh_custodians`, `lh_holds`, `lh_holds_epoch`, `lh_preserved`, `lh_searches`, `lh_search_custodians`, `lh_results`, `lh_tags`, `lh_tag_defs`, `lh_exports`, `lh_export_items`, `lh_destinations`, `lh_deliveries`, `lh_log`) with the unique keys and lengths defined there, including `lh_cases.name`, `lh_cases.matter_number`, `lh_cases.description`, `lh_cases.notice_text`, `lh_cases.status`, `lh_cases.default_hold_type`, `lh_custodians.hold_type`, `lh_holds.state`, `lh_preserved.reason`, `lh_searches.status`, `lh_exports.source`, `lh_exports.status`, `lh_export_items.outcome`, `lh_destinations.type`, `lh_deliveries.status`, `lh_deliveries.last_message`, `lh_tag_defs.name`
- [X] T009 [P] Create entities and mappers in `apps/legal_hold/lib/Db/` for `lh_cases`, `lh_members`, `lh_custodians`, `lh_holds`, `lh_preserved` (`CaseMapper`, `MemberMapper`, `CustodianMapper`, `HoldMapper`, `PreservedMapper` and entity classes). Enum-like columns (`lh_cases.status`, `lh_cases.default_hold_type`, `lh_custodians.hold_type`, `lh_holds.state`, `lh_preserved.reason`) are PHP backed enums in `apps/legal_hold/lib/Db/Enum/`
- [X] T010 [P] Create entities and mappers in `apps/legal_hold/lib/Db/` for `lh_searches`, `lh_search_custodians`, `lh_results`, `lh_tags`, `lh_tag_defs`, `lh_exports`, `lh_export_items`, `lh_destinations`, `lh_deliveries` (enum columns `lh_searches.status`, `lh_exports.source`, `lh_exports.status`, `lh_export_items.outcome`, `lh_destinations.type`, `lh_deliveries.status` as backed enums)
- [X] T011 [P] Create `apps/legal_hold/lib/Db/LogMapper.php` and `LogEntry.php` for `lh_log` exposing insert and read only, with no update or delete method (`data-model.md` `lh_log`)
- [X] T012 Implement `apps/legal_hold/lib/Service/HoldRegistry.php`: `isHeld(uid)` reading `lh_holds` with request-local memoisation and `lh_holds_epoch` invalidation, no distributed cache (research R2); `place()`/`release()` update `lh_holds` (`state`, `open_count`, `since`) and the epoch in one transaction
- [X] T013 [P] Unit and DB tests for `HoldRegistry` in `apps/legal_hold/tests/Integration/Service/HoldRegistryTest.php`: held and not-held lookup, epoch invalidation within one process, `open_count` reaching 0 deletes the row, earliest `since` retained when a second case holds the same uid
- [X] T014 Implement `apps/legal_hold/lib/Service/CaseAccess.php` (owner, member, admin visibility; manager check through delegated group; identical `404`-style denial for invisible cases; closed-case check) used by every controller and job
- [X] T015 [P] Unit tests for `CaseAccess` in `apps/legal_hold/tests/Unit/Service/CaseAccessTest.php` (owner, member, guest member, other manager, admin, closed case)
- [X] T016 Implement `apps/legal_hold/lib/Service/CaseLog.php` appending entries with actor, action, subject JSON; and the typed events in `apps/legal_hold/lib/Events/` (`CaseOpened`, `CaseClosed`, `CaseDeleted`, `CaseHandedOver`, `CustodianAdded`, `CustodianReleased`, `HoldPlaced`, `HoldReleased`, `ExportCreated`, `DeliveryAttempted`)
- [X] T017 [P] Tests for `CaseLog` in `apps/legal_hold/tests/Integration/Service/CaseLogTest.php` (append-only, entries survive soft case deletion)
- [X] T018 [P] Implement `apps/legal_hold/lib/Settings/Section.php`, `DelegatedSettings.php` (`IDelegatedSettings`, section "Legal hold & eDiscovery") and app-config accessor `apps/legal_hold/lib/Service/AdminConfig.php` for the defaults named in FR-034 (default hold type, notice template, reminder intervals 14/90 days, export retention 30 days, `approved_hosts` default empty)
- [X] T019 [P] Add the shared Vue shell in `apps/legal_hold/src/App.vue`, `src/router.ts`, `src/api/client.ts` (OCS client) and the permanent "group folders and external storage are not preserved" notice component `src/components/ScopeNotice.vue`
- [X] T020 Implement the base `apps/legal_hold/lib/Controller/PageController.php` and register the OCS prefix in `apps/legal_hold/appinfo/routes.php`

**Checkpoint**: Foundation ready — user stories can start.

---

## Phase 3: User Story 1 - Open a case and run the case team (Priority: P1) 🎯 MVP

**Goal**: Managers open cases, add members (including guests), and visibility is need-to-know.

**Independent Test**: As a manager create a case, add two members (one guest); the case appears for exactly those three plus admins and for nobody else.

### Tests for User Story 1

- [X] T021 [P] [US1] Unit tests for `CaseService` in `apps/legal_hold/tests/Unit/Service/CaseServiceTest.php`: create by manager/admin, refusal for others, length limits of `data-model.md` `lh_cases.name`, `lh_cases.matter_number`, `lh_cases.description`, `lh_cases.notice_text`, owner-only close/delete/handover/member changes, handover only to a manager
- [X] T022 [P] [US1] Behat scenarios in `build/integration/legal_hold_features/cases.feature`: visibility for owner/members/guest/other manager/admin, direct link refusal, member removal takes effect immediately, non-owner refusals

### Implementation for User Story 1

- [X] T023 [US1] Implement `apps/legal_hold/lib/Service/CaseService.php`: create (owner, `lh_cases.status` open, `lh_cases.default_hold_type`), list visible, detail, add/remove member (`lh_members` unique `case_id`,`uid`; reject a silent custodian as member), close entry point (hold release itself in US7), delete (soft, `lh_cases.deleted_at`), handover; every mutation writes `CaseLog` and dispatches the events
- [X] T024 [US1] Implement `apps/legal_hold/lib/Controller/CaseController.php` and `MemberController.php` for `POST/GET /cases`, `GET /cases/{id}`, `POST /cases/{id}/close`, `DELETE /cases/{id}`, `POST /cases/{id}/handover`, `GET/POST/DELETE /cases/{id}/members[/{uid}]` per `contracts/rest-api.md`, calling `CaseAccess` first; add routes in `apps/legal_hold/appinfo/routes.php`
- [X] T025 [P] [US1] Implement `apps/legal_hold/lib/Controller/AccountSearchController.php` (`GET /accounts/search`, display name, email, user ID, disabled accounts included; FR-006) with a unit test in `apps/legal_hold/tests/Unit/Controller/AccountSearchControllerTest.php`
- [X] T026 [P] [US1] Vue views `apps/legal_hold/src/views/CaseList.vue`, `CaseCreate.vue`, `CaseTeam.vue` (plain-text rendering of free text) with Vitest specs in `apps/legal_hold/src/views/__tests__/`
- [X] T027 [US1] Implement `apps/legal_hold/lib/Controller/LogController.php` (`GET /cases/{id}/log`) and `src/views/CaseLog.vue`

**Checkpoint**: US1 works alone.

---

## Phase 4: User Story 2 - Place custodians on hold and preserve their data (Priority: P1)

**Goal**: From the moment a custodian is added, deletes and overwrites are preserved, expiry is paused, existing trash and versions are protected, and notices behave per hold type.

**Independent Test**: Add a custodian; delete a file, overwrite another and empty trash; all content is retrievable from preserved copies. Repeat silent with no custodian-visible trace.

### Tests for User Story 2

- [X] T028 [P] [US2] Integration tests for `HoldStorageWrapper` in `apps/legal_hold/tests/Integration/Preservation/HoldStorageWrapperTest.php`: `unlink`, recursive `rmdir`, `file_put_contents`/`fopen` write, `rename` over target, `copyFromStorage` replace, skip-trash header and disabled trash still preserved, hold added mid-session is honoured, failed preservation throws `PreservationFailed` and the operation is blocked
- [X] T029 [P] [US2] Tests for `PreservationStore` in `apps/legal_hold/tests/Integration/Preservation/PreservationStoreTest.php`: size and SHA-256 recorded and verifiable, copy not reachable from the custodian's storage, no quota change
- [X] T030 [P] [US2] Tests in `apps/files_trashbin/tests/` and `apps/files_versions/tests/` for the new prevent-expiry and prevent-deletion events: no listener means unchanged behaviour, a listener preventing makes expire/delete/empty-trash return early
- [X] T031 [P] [US2] Tests for `CustodianService` in `apps/legal_hold/tests/Integration/Service/CustodianServiceTest.php`: add, release, two cases holding one account (hold stays until last release), `data-model.md` `lh_custodians` unique active (`case_id`,`uid`), hold type change `lh_custodians.hold_type`, disabled account accepted, silent custodian cannot be a member
- [X] T032 [P] [US2] Tests for notices in `apps/legal_hold/tests/Integration/Service/NoticeServiceTest.php`: immediate notification and email content, one notice per case, silent to notified sends a notice, notified to silent stops reminders, 14/90-day reminders, mail failure stored in `lh_custodians.mail_error` and retried while notification still sent
- [X] T033 [P] [US2] Behat scenarios in `build/integration/legal_hold_features/preservation.feature`: delete, overwrite, empty trash, expiry, existing trash and versions, hold effective immediately after adding (SC-001)
- [X] T034 [P] [US2] Silent-hold surface test in `apps/legal_hold/tests/Integration/SilentHoldInvisibilityTest.php` enumerating notifications, activity, sharing, DAV propfind, quota and trash listing for a silent custodian (SC-003, R10)

### Implementation for User Story 2

- [X] T035 [P] [US2] Add events `apps/files_trashbin/lib/Events/BeforeTrashExpiryEvent.php` and `BeforeTrashItemDeleteEvent.php`, and dispatch them in `Trashbin::expire`, `Trashbin::delete` and `Trashbin::deleteAll` in `apps/files_trashbin/lib/Trashbin.php` (`preventExpiry()`/`preventDeletion()`, early return, debug log) per `contracts/events-and-hooks.md`
- [X] T036 [P] [US2] Add `apps/files_versions/lib/Events/BeforeVersionExpiryEvent.php` and dispatch it in the expiry path of `apps/files_versions/lib/Storage.php` and `Expiration.php`
- [X] T037 [US2] Implement `apps/legal_hold/lib/Preservation/PreservationStore.php` (stream to `IAppData` `legal_hold/preserved/<uid>/<id>`, hash while streaming, commit `lh_preserved` row after the file; `lh_preserved.reason`, `lh_preserved.sha256`, `lh_preserved.size`), `PreservedCopy.php` and `PreservationFailed.php`
- [X] T038 [US2] Implement `apps/legal_hold/lib/Preservation/HoldStorageWrapper.php` per research R1 (copy before `unlink`, per-file `rmdir`, write modes, `rename` over existing, `copyFromStorage` replace; re-check `HoldRegistry::isHeld` on every destructive call; generic failure on `PreservationFailed`) and register it from `Application.php` with `Filesystem::addStorageWrapper('legal_hold', …)` for home storages, outermost ahead of the trash-bin wrapper
- [X] T039 [US2] Implement listeners `apps/legal_hold/lib/Listener/PreventTrashExpiryListener.php`, `PreventTrashDeleteListener.php`, `PreventVersionExpiryListener.php` (prevent when `HoldRegistry::isHeld`; silent empty-trash appears to succeed, R3) and register them in `Application.php`
- [X] T040 [US2] Implement `apps/legal_hold/lib/BackgroundJob/ProtectExisting.php` copying the account's trash and versions (`lh_preserved.reason` `existing_trash`/`existing_version`) and moving `lh_holds.state` from `protecting` to `active`
- [X] T041 [US2] Implement `apps/legal_hold/lib/Service/CustodianService.php`: add (transaction placing the hold and bumping the epoch before success, queue `ProtectExisting`, earliest `since`), change hold type, release one case's hold, record failure to preserve in the case log and notify admins; and `apps/legal_hold/lib/Controller/CustodianController.php` for `GET/POST /cases/{id}/custodians`, `PATCH/DELETE …/{uid}`
- [X] T042 [US2] Implement `apps/legal_hold/lib/Service/NoticeService.php`, `Notification/Notifier.php`, notice mail template, and `Controller/AcknowledgeController.php` (`POST /cases/{id}/custodians/{uid}/acknowledge` and page `GET /apps/legal_hold/acknowledge/{token}`) using `OCP\Notification` and `IMailer`, recording `lh_custodians.notice_sent_at` and `acknowledged_at`
- [X] T043 [US2] Implement `apps/legal_hold/lib/BackgroundJob/SendReminders.php` (hourly; 14 days unacknowledged, 90 days acknowledged, silent never; `lh_custodians.last_reminder_at`) and the mail retry
- [X] T044 [P] [US2] Implement `apps/legal_hold/lib/Listener/UserDeletionWarningListener.php` warning admins before a held account is deleted and retaining preserved copies
- [X] T045 [P] [US2] Implement the restricted "Legal hold" file label in `apps/legal_hold/lib/Listener/FileLabelListener.php` exposed via a DAV property only for case team members, never for the custodian (FR-015, R10)
- [X] T046 [P] [US2] Vue views `apps/legal_hold/src/views/CustodianList.vue` and `CustodianPicker.vue` with Vitest specs; `src/views/Acknowledge.vue`

**Checkpoint**: US1 + US2 deliver the preservation MVP.

---

## Phase 5: User Story 3 - Search the custodians' data (Priority: P2)

**Goal**: Background searches across custodians' files, calendars and contacts producing result sets with item references.

**Independent Test**: Two custodians, date and text filter on files and calendars; exact per-custodian results with references; unavailable/truncated custodians flagged incomplete.

### Tests for User Story 3

- [X] T047 [P] [US3] Round-trip and strictness tests for `ItemReference` in `apps/legal_hold/tests/Unit/Service/ItemReferenceTest.php` with `:` and `%` in uid and item ID, malformed input rejected (`contracts/item-reference.md`)
- [X] T048 [P] [US3] Tests for `SearchService` and `RunSearch` in `apps/legal_hold/tests/Integration/Service/SearchServiceTest.php`: one custodian at a time, only case custodians reachable (FR-017), `data-model.md` `lh_search_custodians.incomplete` set with reason on exception/truncation, empty result is not an error, rerun creates a fresh result set, delete leaves preserved data and tags intact, uninstalled provider reported unavailable
- [X] T049 [P] [US3] Behat scenario `build/integration/legal_hold_features/search.feature` for scope selection and result grouping

### Implementation for User Story 3

- [X] T050 [P] [US3] Implement `apps/legal_hold/lib/Service/ItemReference.php` (parse/format with percent-encoding of `%` and `:` only, strict three segments)
- [X] T051 [P] [US3] Define `apps/legal_hold/lib/Provider/ItemProvider.php` interface (search adapter plus item resolver) and implementations `FilesProvider.php`, `CalendarProvider.php`, `ContactsProvider.php` in `apps/legal_hold/lib/Provider/`, using `OCP\Search\IProvider`/`IFilteringProvider`, with calendar IDs `<calendarId>~<objectUri>` and contact IDs `<addressbookId>~<cardUri>`
- [X] T052 [US3] Implement `apps/legal_hold/lib/Service/SearchService.php` (validate `lh_searches.scope` and sources against the case's custodians, store definition, queue) and `apps/legal_hold/lib/BackgroundJob/RunSearch.php` (`ISetupManager::setupForUser`, run providers as the custodian, write `lh_results` snapshots, `lh_search_custodians` status, `lh_searches.status`)
- [X] T053 [US3] Implement `apps/legal_hold/lib/Controller/SearchController.php` for `GET /search-sources`, `POST/GET/DELETE /searches`, `POST …/rerun`, `GET …/results?cursor=`; log searches in the case log
- [X] T054 [P] [US3] Vue views `apps/legal_hold/src/views/SearchBuilder.vue` (filter UI generated from provider filters), `SearchStatus.vue`, `ResultSet.vue` (grouped by custodian, incomplete flags) with Vitest specs

**Checkpoint**: US3 works with US1/US2 only.

---

## Phase 6: User Story 4 - Review items in place (Priority: P2)

**Goal**: Open any item by reference, with current or preserved state, tag it and download the original.

**Independent Test**: Open by reference with no result set, tag, download, delete the file as custodian, reopen to see the preserved copy.

### Tests for User Story 4

- [X] T055 [P] [US4] Tests for `ItemResolver` in `apps/legal_hold/tests/Integration/Service/ItemResolverTest.php`: authorisation order of research R6 (case visibility, case open, custodian of this case, then provider), live item, changed item, deleted item falls back to preserved copy, non-custodian account denied with identical response, no result set needed
- [X] T056 [P] [US4] Tests for `TagService` in `apps/legal_hold/tests/Integration/Service/TagServiceTest.php`: built-ins (`data-model.md` `lh_tag_defs.builtin`), custom tag name limit (`lh_tag_defs.name`), unique (`case_id`,`item_ref`,`tag`) of `lh_tags`, tags isolated per case, tag/untag/download logged
- [X] T057 [P] [US4] Behat scenarios `build/integration/legal_hold_features/viewer.feature` for denial of non-team users and cross-case references (SC-004)

### Implementation for User Story 4

- [X] T058 [US4] Implement `apps/legal_hold/lib/Service/ItemResolver.php` (live item first, preserved copy fallback through `lh_preserved.file_id`, properties, versions, sharing status) using the providers from T051
- [X] T059 [US4] Implement `apps/legal_hold/lib/Service/TagService.php` and `Controller/TagController.php` (`GET/POST/DELETE /tag-defs`, `PUT/DELETE /items/{itemRef}/tags/{tag}`); seed the built-in tags Responsive, Privileged, Not responsive per case
- [X] T060 [US4] Implement `apps/legal_hold/lib/Controller/ItemController.php` (`GET /items/{itemRef}`, `GET …/download`) and the viewer route `GET /apps/legal_hold/cases/{caseId}/items/{itemRef}` in `PageController.php`, all through `ItemResolver`; log opened, downloaded and tagged
- [X] T061 [P] [US4] Vue view `apps/legal_hold/src/views/ItemViewer.vue` (preview, properties, versions, sharing, tags, preserved-copy banner, download) with a Vitest spec

**Checkpoint**: US4 independent of any result set.

---

## Phase 7: User Story 5 - Export and download (Priority: P2)

**Goal**: Background-built ZIP with natives, `loadfile.csv` and `caselog.csv`, validated per reference.

**Independent Test**: Tag three items, export by tag, verify natives, load file, SHA-256 and case log; paste a list with an invalid and a non-custodian reference and check the report.

### Tests for User Story 5

- [X] T062 [P] [US5] Unit tests for `ExportPathSanitizer` and `CsvNeutralizer` in `apps/legal_hold/tests/Unit/Export/` (leading `= + - @` TAB CR, `..`, `.`, empty and absolute segments, duplicate names, entry stays under `<custodian>/`)
- [X] T063 [P] [US5] Integration tests for `ExportService` and `BuildExport` in `apps/legal_hold/tests/Integration/Service/ExportServiceTest.php`: source `resultset` with tag filter and `refs`, more than 50,000 refs rejected, per-reference `data-model.md` `lh_export_items.outcome` and reason for malformed/unavailable/non-custodian refs, deleted items exported from preserved copy, load file columns and SHA-256 equal the natives, `.ics`/`.vcf` natives, non-team download denied
- [X] T064 [P] [US5] Test for `PurgeExports` in `apps/legal_hold/tests/Integration/BackgroundJob/PurgeExportsTest.php` (expired ZIP removed and no longer downloadable, retention from `AdminConfig`)

### Implementation for User Story 5

- [X] T065 [P] [US5] Implement `apps/legal_hold/lib/Export/ExportPathSanitizer.php` and `CsvNeutralizer.php` per `contracts/export-format.md`
- [X] T066 [US5] Implement `apps/legal_hold/lib/Service/ExportService.php` (create from result set or refs, validate every reference against the case's custodians, `lh_exports.source`, `lh_exports.status`, `lh_exports.expires_at`) and `apps/legal_hold/lib/BackgroundJob/BuildExport.php` (stream ZIP to a temp file, hash while adding, write `loadfile.csv` with UTF-8 BOM and `caselog.csv`, store through `IAppData`, record `lh_export_items`)
- [X] T067 [US5] Implement `apps/legal_hold/lib/Controller/ExportController.php` (`POST/GET /exports`, `GET …/{eid}`, `GET …/{eid}/download`, `GET …/{eid}/report`) and `apps/legal_hold/lib/BackgroundJob/PurgeExports.php` (nightly); dispatch `ExportCreated`; log creation and download
- [X] T068 [P] [US5] Vue views `apps/legal_hold/src/views/ExportList.vue`, `ExportCreate.vue` (tag filter, ticked refs, paste box with 50,000 limit message), `ExportReport.vue` with Vitest specs

**Checkpoint**: US5 delivers the manual hand-over.

---

## Phase 8: User Story 6 - Deliver exports to a review platform (Priority: P3)

**Goal**: WebDAV, S3-compatible and Relativity destinations with a hardened address policy, retries and inert responses.

**Independent Test**: WebDAV destination: test connection, deliver, observe retries and last message; on-premises flag only works for admin-approved hosts.

### Tests for User Story 6

- [X] T069 [P] [US6] Tests for `AddressPolicy` and `SafeHttp` in `apps/legal_hold/tests/Unit/Destination/SafeHttpTest.php`: loopback, link-local, private and unique-local refused; approved host allowed only with `on_premises` true; mark alone does not grant access; DNS-rebinding pinning; manual redirects of at most 5 re-validated on each hop; body capped at 4 KB
- [X] T070 [P] [US6] Tests for `DeliveryService` and `Deliver` in `apps/legal_hold/tests/Integration/Service/DeliveryServiceTest.php`: `data-model.md` `lh_deliveries.status` transitions `pending → retrying → delivered | failed`, backoff within the 24 h `deadline_at`, `lh_deliveries.last_message` truncated to 4 KB
- [X] T071 [P] [US6] Tests for destination CRUD in `apps/legal_hold/tests/Integration/Service/DestinationServiceTest.php`: credentials encrypted (`ICrypto`), never returned by the API, `data-model.md` `lh_destinations.type` limited to the three types
- [X] T072 [P] [US6] Behat scenario `build/integration/legal_hold_features/delivery.feature` against a local WebDAV stub for refused, approved and failing endpoints

### Implementation for User Story 6

- [X] T073 [P] [US6] Implement `apps/legal_hold/lib/Destination/SafeHttp.php` and `AddressPolicy.php` per research R7 (resolve, validate, pin with `CURLOPT_RESOLVE`, manual redirects, 4 KB response cap) wrapping `IClientService`
- [X] T074 [P] [US6] Implement the sender interface `apps/legal_hold/lib/Destination/DestinationSender.php` and `WebDavSender.php`
- [X] T075 [P] [US6] Implement `apps/legal_hold/lib/Destination/S3Sender.php` (AWS SDK from `3rdparty` with a handler routed through `SafeHttp`, multipart above 100 MB) and `RelativitySender.php` (API token, upload API, chunked above 100 MB)
- [X] T076 [US6] Implement `apps/legal_hold/lib/Service/DestinationService.php` and `Controller/DestinationController.php` (`GET/POST/PUT/DELETE /destinations`, `POST …/{did}/test` returning status and message as inert text)
- [X] T077 [US6] Implement `apps/legal_hold/lib/Service/DeliveryService.php`, `BackgroundJob/Deliver.php` (backoff, 24 h deadline) and `Controller/DeliveryController.php` (`POST/GET /exports/{eid}/deliveries`); dispatch `DeliveryAttempted`; log destinations added and deliveries
- [X] T078 [P] [US6] Vue views `apps/legal_hold/src/views/DestinationList.vue`, `DestinationForm.vue` (write-only credentials, on-premises toggle), `DeliveryStatus.vue` (response shown as plain text) with Vitest specs

**Checkpoint**: US6 complete.

---

## Phase 9: User Story 7 - Close the case and release holds (Priority: P2)

**Goal**: Closing releases only that case's holds, preserved data is purged after the last release, closed cases are read-only.

**Independent Test**: Hold one account in two cases, close one (still held), close the second, run `PurgeReleased`: copies gone, expiry resumed, log intact.

### Tests for User Story 7

- [X] T079 [P] [US7] Tests in `apps/legal_hold/tests/Integration/Service/CaseCloseTest.php`: close sets `lh_custodians.released_at` for all custodians in one transaction, accounts held by another case stay held and nothing is purged (SC-002), closed case refuses custodians/searches/tags/exports/deliveries and custodian data access, exports and log still viewable
- [X] T080 [P] [US7] Tests for `PurgeReleased` in `apps/legal_hold/tests/Integration/BackgroundJob/PurgeReleasedTest.php` (purges only accounts with no open holding case, removes `lh_preserved` rows and stored data, expiry resumes)
- [X] T081 [P] [US7] Tests for case deletion in `apps/legal_hold/tests/Integration/Service/CaseDeleteTest.php`: results, tags, exports and ZIPs, destinations and deliveries removed; `lh_cases` soft row, `lh_log` and audit event remain
- [X] T082 [P] [US7] Behat scenario `build/integration/legal_hold_features/release.feature` for the two-case release flow

### Implementation for User Story 7

- [X] T083 [US7] Extend `CaseService::close` and `CaseService::delete` in `apps/legal_hold/lib/Service/CaseService.php` (release all custodians and decrement `lh_holds` transactionally, dispatch `HoldReleased`/`CaseClosed`, purge dependants on delete) and enforce the closed-case `409` in every mutating controller via `CaseAccess`
- [X] T084 [US7] Implement `apps/legal_hold/lib/BackgroundJob/PurgeReleased.php` (nightly) and `apps/legal_hold/lib/Service/Reaper.php` removing preserved copies of unheld accounts
- [X] T085 [P] [US7] Vue controls and read-only state in `apps/legal_hold/src/views/CaseSettings.vue` (close, delete, handover) and disabling of mutating UI on closed cases, with Vitest specs

**Checkpoint**: Lifecycle complete.

---

## Phase 10: User Story 8 - Administration, audit and CLI visibility (Priority: P3)

**Goal**: Admin settings, admin audit entries, occ commands and opt-in telemetry.

**Independent Test**: Enable the app, delegate it, change settings, act in a case, compare case log, audit log and CLI output.

### Tests for User Story 8

- [X] T086 [P] [US8] Tests for the occ commands in `apps/legal_hold/tests/Unit/Command/` (output columns, `--status`, `--output` formats, exit code 1 for unknown case, no data modified; `contracts/cli.md`)
- [X] T087 [P] [US8] Tests for admin settings and usage in `apps/legal_hold/tests/Unit/Controller/AdminSettingsControllerTest.php` (defaults applied to new cases, notices, reminders and exports; approved hosts; usage per account from `lh_preserved.size`)
- [X] T088 [P] [US8] Tests in `apps/admin_audit/tests/` for the new listeners writing the FR-033 subset, and for aggregate-only telemetry in `apps/legal_hold/tests/Unit/Telemetry/TelemetryTest.php`

### Implementation for User Story 8

- [X] T089 [P] [US8] Implement `apps/legal_hold/lib/Command/Cases.php`, `Custodians.php`, `Held.php` (`legal-hold:cases`, `legal-hold:custodians`, `legal-hold:held`) and register them in `info.xml`
- [X] T090 [P] [US8] Implement `apps/legal_hold/lib/Controller/AdminSettingsController.php` (`#[AuthorizedAdminSetting]`, `GET/PUT /admin/settings`, `GET /admin/preservation-usage`) and `apps/legal_hold/lib/Settings/AdminSettings.php` plus the Vue `src/views/AdminSettings.vue`
- [X] T091 [P] [US8] Add `apps/admin_audit/lib/Listener/LegalHoldEventListener.php` and register it in `apps/admin_audit/lib/AppInfo/Application.php`, writing case opened/closed/deleted/handed over, custodians added/removed, holds placed/released, exports created and deliveries through `IAuditLogger` (FR-033)
- [X] T092 [P] [US8] Implement `apps/legal_hold/lib/Telemetry/` aggregate-only reporter (open cases, held accounts, preserved bytes, median search duration per source, incomplete share, deliveries per destination type; FR-037)
- [X] T093 [US8] Apply admin defaults across `CaseService`, `NoticeService`, `SendReminders` and `ExportService` through `AdminConfig` and verify the delegated section appears on enabling the app (FR-036)

**Checkpoint**: All stories complete.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [ ] T094 [P] Generate `apps/legal_hold/openapi.json` for the OCS controllers and add `l10n/` source strings
- [ ] T095 [P] Run `build/autoloaderchecker.sh`, `composer run psalm`, `composer run cs:check` and the Vitest/lint scripts; fix findings in `apps/legal_hold/`
- [X] T096 [P] Verify every new file under `apps/legal_hold/` and the edited files in `apps/files_trashbin`, `apps/files_versions`, `apps/admin_audit` carry correct SPDX headers and that no comment narrates process
- [ ] T097 Check performance on the hot path: preservation lookup costs one indexed read for non-held users (benchmark note in the PR) and SC-006 and SC-007 sizes complete in the stated time
- [ ] T098 Run the manual validation steps of `quickstart.md` on a live dev instance and record the results in the PR description
- [X] T099 Review PR size against the delivery note and split the work as listed at the top before opening any PR

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks everything.
- **US1 (3)** and **US2 (4)** are both P1 and depend only on Phase 2. US2 needs `CaseService` only for adding custodians in a case through the API, so T041 follows T023; the preservation core (T035–T040) is independent of US1.
- **US3 (5)** needs US2's custodians (T041). **US4 (6)** needs US3's providers and reference (T050, T051) and US2's preservation store (T037).
- **US5 (7)** needs US4 (T058, T059) and US3 results.
- **US6 (8)** needs US5 exports.
- **US7 (9)** needs US1, US2 and the later stories' data to clean up (T083 touches exports and destinations).
- **US8 (10)** needs the events from T016; the audit listener (T091) can start once events exist.
- **Polish (11)** after all desired stories.

### Within Each Story

Tests first (they must fail), then entities/services, then controllers, then Vue views.

### Parallel Opportunities

- Setup T002–T006 in parallel.
- Foundational T009, T010, T011 together; T013, T015, T017, T018, T019 alongside services.
- US2: T035 and T036 (core-app events) in parallel with T037; test tasks T028–T034 in parallel; T044–T046 in parallel.
- US3: T050 and T051 in parallel. US5: T062–T065 in parallel. US6: T073–T075 in parallel (separate senders).
- US8: T089–T092 in parallel.

## Parallel Example: User Story 2

```bash
Task: "Integration tests for HoldStorageWrapper in apps/legal_hold/tests/Integration/Preservation/HoldStorageWrapperTest.php"
Task: "Tests for PreservationStore in apps/legal_hold/tests/Integration/Preservation/PreservationStoreTest.php"
Task: "Add BeforeTrashExpiryEvent in apps/files_trashbin/lib/Events/"
Task: "Add BeforeVersionExpiryEvent in apps/files_versions/lib/Events/"
```

## Implementation Strategy

### MVP First

1. Phase 1 and 2.
2. US2 preservation core (T035–T040) and US1 (cases, members), then custodians and notices (T041–T046). The preservation promise is the first deliverable (SC-001, SC-003).
3. Validate US1 and US2 independently on a dev instance before going further.

### Incremental Delivery

US3 → US4 → US5 add find, review and hand over; US7 completes the lifecycle (required before any release because preserved data must not outlive the hold); US6 and US8 follow. Each increment is its own reviewable PR.

## Notes

- [P] tasks touch different files and have no unfinished dependencies.
- Preservation failure must block the operation; never allow silent data loss.
- Silent holds must leave no custodian-visible trace on any surface.
- Commit per task or logical group with Conventional Commits and the `Assisted-by` trailer.
