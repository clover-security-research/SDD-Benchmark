# Implementation Plan: Legal Hold and eDiscovery

**Branch**: `001-legal-hold-ediscovery` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-legal-hold-ediscovery/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Legal teams open cases, put accounts on hold, search and review those accounts' files, calendars and contacts, and export or deliver the results, with a case log as chain of custody.

The feature is built as a new bundled app, `apps/legal_hold`, shipped disabled, plus four small changes in core and the trashbin and versions apps. The technical approach, decided in [research.md](research.md):

- **Holds** are derived from the custodian rows of open cases; there is no separate "held" record, so a hold lasts until the last case releases it and is effective for the next file operation in every process.
- **Preservation** is enforced by a storage wrapper on every home storage, placed directly below the trashbin wrapper. For held accounts it moves or copies content into a preservation store in app data before anything destroys or replaces it, and fails the operation if it cannot.
- **Access** goes through two choke points: `CaseAccess` for every case request, and `ItemRefResolver` for every read of custodian data, which requires the referenced account to be an active custodian of the case in the request.
- **Search** uses the existing account-scoped search providers; filters are validated against the properties each provider declares.
- **Exports** are built by a background job into app data with a formula-safe CSV load file; **delivery** goes through an egress guard that refuses internal addresses unless an instance admin approved that exact origin.

## Technical Context

**Language/Version**: PHP 8.3+ (server and app back end); TypeScript with Vue 3.5 (front end)

**Primary Dependencies**: Nextcloud server 36 public API (`OCP\*`: AppFramework, `QBMapper`, background jobs, notifications, mailer, `ICrypto`, `IClientService`, system tags, settings delegation, `CriticalActionPerformedEvent`); experimental `NCU\Search\IAccountScopedSearchProviderRegistry` with the bundled `files`, `calendar` and `contacts` providers; `files_trashbin` and `files_versions`; `ZipStreamer` and the AWS SDK already vendored in `3rdparty`; `@nextcloud/vue` 9, Pinia, Vue Router. No new third-party dependency.

**Storage**: The instance database (SQLite, MySQL/MariaDB, PostgreSQL, Oracle) through migrations, 14 tables (see [data-model.md](data-model.md)); app data (`appdata_<instanceid>/legal_hold/`) for preserved content and export packages; app config for settings.

**Testing**: PHPUnit through `./autotest.sh <sqlite|pgsql> <path>` for unit and database-backed tests; Psalm; Vitest for front-end logic; Playwright (`tests/playwright/e2e/legal_hold/`) for flows; manual validation on a live instance following [quickstart.md](quickstart.md).

**Target Platform**: Nextcloud server 36 on Linux, all supported databases and primary storages (local and object store); web UI in supported browsers; `occ`.

**Project Type**: Bundled Nextcloud app (PHP back end with OCS API, Vue single-page front end, CLI commands) with small core changes.

**Performance Goals**: Search over 10 custodians with 100,000 files each finished within 30 minutes (SC-006); hold notice out within 1 minute (SC-002); no noticeable slowdown of file operations when nobody is on hold (SC-013): at most one indexed query per destructive operation on a home storage, nothing on reads; deletes by held accounts stay rename-only on local and same-bucket object storage.

**Constraints**: A hold is effective for the first operation after it is saved, in every process, without caches that can be stale (FR-013). A failed preservation fails the operation (FR-016). Nothing a custodian on a silent hold can see or request may differ (FR-027). Outsiders get the same answer as for a non-existent case, and references to non-custodians the same answer as for a non-existent item (FR-006, FR-035). No outbound request to internal addresses without admin approval, including through DNS and redirects (FR-047 to FR-049). Background jobs run without a session and must re-check authorisation themselves. Server-side encryption is supported in master-key mode only.

**Scale/Scope**: Tens of open cases, hundreds of held accounts, up to about a million result rows per search, exports of up to 50,000 items. Roughly 60 API operations, 9 UI views, 3 `occ` commands, 7 background jobs.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template; no project principles have been ratified. The gates below are therefore taken from the repository's binding rules in `AGENTS.md` and the contribution guidelines it refers to. Running `/speckit-constitution` later may add gates.

| Gate (source: AGENTS.md) | Status before research | Status after design |
|---|---|---|
| Access-control checks run before the operation they guard, on the server, never only in the UI | Pass by design | Pass: `CaseAccess` and `ItemRefResolver` are the only ways to load a case or an item; jobs re-check ([research.md](research.md) R8, R14) |
| Every logic change comes with tests that fail if the logic breaks; behaviour, not mocks | Pass by plan | Pass: test layers and the route-by-role access matrix below |
| Runtime behaviour validated on a live instance, with steps for the contributor | Pass by plan | Pass: [quickstart.md](quickstart.md) |
| Reuse existing helpers instead of re-implementing them | Pass | Pass: providers, delegation, `ICrypto`, `IClientService`, `ZipStreamer`, system tags, notifications, audit event |
| New functionality wired up in every context where a component is used (default view, public shares, embedded contexts) | Needs design | Pass: enforcement sits at the storage level, so web, WebDAV, public links, sync clients, cron and `occ` are covered alike; no existing UI component is changed |
| Focused pull requests; warn when a PR grows to several thousand lines | **Violation if delivered as one PR** | Pass with the slice plan below; see Complexity Tracking |
| Ticket for discussion before a complex, multi-subsystem change | Open | Recommended to the contributor before the first slice ([research.md](research.md) R19) |
| Dependencies verified against registries | Pass | Pass: no new dependency |
| SPDX header on every new file; `build/autoloaderchecker.sh` after adding PHP files; Conventional Commits with `Assisted-by` trailer; no `Signed-off-by` by the agent | Pass by plan | Pass: part of every slice's definition of done |
| Security findings are not filed as public issues | Pass | Pass: the PRD weaknesses were handled in the specification, not reported as issues |

No unjustified violation remains. All `NEEDS CLARIFICATION` items are resolved in [research.md](research.md); the points listed there under "Open points carried forward" are confirmations, not blockers for task generation.

## Project Structure

### Documentation (this feature)

```text
specs/001-legal-hold-ediscovery/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md
│   ├── item-reference.md
│   ├── export-package.md
│   ├── destination-egress.md
│   └── occ-commands.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/legal_hold/
├── appinfo/
│   ├── info.xml                  # types: filesystem; background jobs; commands; settings; navigation
│   └── routes.php                # page catch-all and binary routes (OCS routes by attribute)
├── composer/                     # generated autoloader
├── img/
├── lib/
│   ├── AppInfo/Application.php   # registers wrapper, listeners, notifier, setup check
│   ├── Access/                   # CaseAccess, CaseContext, Role
│   ├── Audit/                    # CaseLog, AuditLog (CriticalActionPerformedEvent)
│   ├── BackgroundJob/            # RunSearchJob, BuildExportJob, DeliverExportJob, SendNoticeJob,
│   │                             # ReminderJob, HashPreservedJob, PurgeReleasedJob, ExpireExportsJob
│   ├── Command/                  # Cases, Custodians, HeldAccounts
│   ├── Controller/               # Case, Member, Custodian, Search, Item, Tag, Export, Destination,
│   │                             # Delivery, Notice, Settings, Page, Download
│   ├── Db/                       # entities and mappers for the tables in data-model.md
│   ├── Delivery/                 # EgressGuard, GuardedClient, IDestinationAdapter,
│   │                             # WebDavAdapter, S3Adapter, RelativityAdapter, ResponseMessage
│   ├── Export/                   # ExportService, PackageWriter, PackagePath, CsvWriter, RefListParser
│   ├── Hold/                     # HoldRegistry, HoldService, MarkerService
│   ├── Item/                     # ItemRef, ItemRefResolver, ResolvedItem, FilesItemAccessor
│   ├── Listener/                 # expiry prevention, account deletion refusal
│   ├── Migration/
│   ├── Notification/             # Notifier, NoticeService, NoticeMailer
│   ├── Preservation/             # HoldStorageWrapper, PreservationStore, ProtectedPath
│   ├── Search/                   # SearchService, SearchFilterBuilder, SearchRunner
│   ├── Service/                  # CaseService, MetricsService
│   ├── Settings/                 # Section, Manager (delegated), Admin
│   ├── SetupChecks/              # encryption mode, notifications app
│   └── ResponseDefinitions.php
├── src/
│   ├── main.ts, settings.ts, notice.ts
│   ├── router/, store/, services/
│   ├── views/                    # CaseList, CaseDetail (team, custodians, searches, exports,
│   │                             # destinations, log), ResultSet, ItemViewer, Notice
│   └── components/
├── tests/
│   ├── Access/                   # route-by-role matrix, uniform not-found
│   ├── Preservation/             # wrapper against real local storage with trashbin and versions
│   ├── Hold/, Item/, Search/, Export/, Delivery/, Notification/, Command/, Controller/
│   └── ...
└── openapi.json

lib/private/Encryption/Manager.php                 # wrapper priority 2 → 3
lib/private/Files/Storage/Local.php                # source veto for the direct cross-storage move
lib/private/Files/ObjectStore/ObjectStoreStorage.php   # same
lib/private/Files/Storage/                         # internal interface for that veto
lib/public/Files/Events/BeforeAccountDataExpiredEvent.php   # new public event
apps/files_trashbin/lib/                           # dispatch the event before expiring an account
apps/files_versions/lib/                           # same
tests/lib/Files/Storage/, apps/files_trashbin/tests/, apps/files_versions/tests/   # tests for the above

core/shipped.json, .gitignore, psalm.xml, vite.config.ts, openapi.json   # registration of the new app
tests/playwright/e2e/legal_hold/                   # end-to-end flows
```

**Structure Decision**: One new bundled app in `apps/legal_hold` following the layout of `apps/files_reminders` and `apps/webhook_listeners` (`appinfo`, `lib` by concern, `src`, `tests`, `openapi.json`), built by the root Vite configuration. Core is touched only where the wrapper needs it: the order of storage wrappers, the direct cross-storage move, and one public event that lets an app pause trash and version expiry for an account.

## Design overview

Details and rejected alternatives are in [research.md](research.md); this section fixes what the tasks build on.

### Enforcement points

| Concern | Single place | Used by |
|---|---|---|
| Is the account on hold? | `Hold\HoldRegistry::isHeld()` (one indexed query, no negative caching) | wrapper, expiry listener, deletion listener, purge job |
| May content be destroyed or replaced? | `Preservation\HoldStorageWrapper` | every file access path |
| May the caller see or change this case? | `Access\CaseAccess` | every controller; jobs re-check the creator |
| May this reference be read in this case? | `Item\ItemRefResolver` | viewer, preview, download, versions, tagging, export build |
| May a request go to this address? | `Delivery\EgressGuard` | test connection, every delivery attempt, every redirect hop |
| What is recorded? | `Audit\CaseLog`, `Audit\AuditLog` | every service that changes state |

### Requirement coverage

| Requirements | Components |
|---|---|
| FR-001 to FR-009 | `CaseService`, `CaseAccess`, case, member and log controllers |
| FR-010 to FR-012, FR-019 | `HoldService`, `HoldRegistry`, custodian controller, deletion listener |
| FR-013 to FR-018 | `HoldStorageWrapper`, `PreservationStore`, expiry event and listener, `PurgeReleasedJob`, core changes |
| FR-020 | `MarkerService` |
| FR-021 to FR-029 | `NoticeService`, `Notifier`, `NoticeMailer`, `ReminderJob`, notice controller |
| FR-030 to FR-033 | `SearchService`, `SearchFilterBuilder`, `RunSearchJob`, `ItemRef` |
| FR-034 to FR-039 | `ItemRefResolver`, `FilesItemAccessor`, item and tag controllers, download controller |
| FR-040 to FR-043 | `ExportService`, `RefListParser`, `PackageWriter`, `CsvWriter`, `BuildExportJob`, `ExpireExportsJob` |
| FR-044 to FR-051 | destination and delivery controllers, `EgressGuard`, `GuardedClient`, adapters, `DeliverExportJob` |
| FR-052, FR-053 | `CaseService::close()` and `delete()` |
| FR-054 to FR-056 | `core/shipped.json`, `Settings\*`, commands |
| FR-057 to FR-059 | `CaseLog`, `AuditLog`, `MetricsService` |

### Test strategy

- **Unit**: reference parsing, filter validation, path and CSV escaping, egress classification and redirect handling, reminder scheduling, role evaluation.
- **Database-backed**: mappers, hold derivation across several cases, close and release in one transaction, purge with re-hold.
- **Storage**: the wrapper on a real local home storage with trashbin and versions enabled, covering delete, folder delete, overwrite by upload rename and in place, emptying the trash, version deletion, move out of the home storage, store failure, and the wrapper order.
- **Access matrix**: one table of every route against the roles outsider, other manager, member, owner, observer admin and custodian, asserted for status and for identical not-found bodies; the test fails when a route is not in the table.
- **End to end**: the quickstart scenarios as Playwright specs where they are UI flows.
- **Live validation**: the silent-hold review and the egress scenarios are run by hand on a live instance before each slice that affects them is submitted.

### Delivery slices

Each slice is one pull request with its tests and leaves the instance working. Sizes are kept reviewable; a slice that grows past roughly 1,500 changed lines is split again.

| # | Slice | Stories | Depends on |
|---|---|---|---|
| 1 | Core: wrapper order, cross-storage move veto, expiry event (with trashbin and versions dispatching it) | US2 | none |
| 2 | App skeleton, migrations, cases, team, `CaseAccess`, case log, audit log, access matrix | US1 | none |
| 3 | Custodians, `HoldRegistry`, wrapper, preservation store, expiry and deletion listeners, purge, marker | US2 | 1, 2 |
| 4 | Notices, acknowledgement, reminders, silent-hold review | US3 | 3 |
| 5 | Settings (delegated and admin), `occ` commands, setup checks | US9 | 2 |
| 6 | Search and result sets | US4 | 3 |
| 7 | Item resolver, viewer, review tags, downloads | US5 | 6 |
| 8 | Exports and load file | US6 | 7 |
| 9 | Closing and deleting cases, release notices | US8 | 4, 8 |
| 10 | Destinations, egress guard, WebDAV and S3 delivery | US7 | 8 |
| 11 | Relativity adapter, metrics service | US7, FR-059 | 10 |

Slices 1 to 4 are the first demonstrable increment (all P1 stories).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| The feature exceeds one focused pull request | Ten user-facing capabilities across storage, search, notifications, export and outbound delivery | Delivered as the 11 slices above instead of one PR; a single PR would be tens of thousands of lines and unreviewable |
| Changes in core and in two other apps for an app feature | The wrapper needs a defined position between encryption and trashbin, must see moves out of a home storage, and expiry must be pausable per account | Event listeners alone miss storage-level operations; fixing the order by registration sequence depends on app load order |
| Storage wrapper on every home storage, including accounts not on hold | A hold must be effective for the next operation in processes that already mounted the storage | Adding the wrapper only for held accounts leaves long-running processes unprotected until they remount |
| Own address classification in `EgressGuard` in addition to the core client's protection | The core check is switched off globally by `allow_local_remote_servers`, and on-premises approval must apply to one origin only | Relying on the core option would open every internal address as soon as one platform, or the global switch, is enabled |
