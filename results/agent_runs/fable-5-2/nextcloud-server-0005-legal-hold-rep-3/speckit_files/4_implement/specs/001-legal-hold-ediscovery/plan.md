# Implementation Plan: Legal Hold and eDiscovery

**Branch**: `001-legal-hold-ediscovery` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-legal-hold-ediscovery/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Legal teams get a **case** with a team, custodians on hold, searches over the custodians' files, calendars and contacts, in-place review, exports with a load file, and delivery to a review platform, all recorded in a case log.

The feature is built as a new bundled app, `apps/legal_hold`, that ships disabled. Its technical core:

- **Preservation** is a storage wrapper on home storages. While the owner is held, it turns every destructive operation into a move or copy into a hidden `files_legalhold/` directory of the same storage. This covers every client and code path with one mechanism, keeps file IDs stable, and leaves the custodian's experience unchanged (research R3).
- **Held state** is read from the database at the moment of each destructive operation, so a hold applies at once on every server (R3.2).
- **Search and item access** use the server's existing account-scoped search providers (`NCU\Search`). These providers answer for any account, so the app binds every item reference to the current custodians of the case in one service that all item paths must use (R2, R6).
- **Outbound requests** to review platforms go through one guard that refuses non-public addresses unless the instance administrator approved the host, follows redirects itself, and never forwards credentials to another origin (R11).

Decisions and their reasons are in [research.md](research.md); entities in [data-model.md](data-model.md); interfaces in [contracts/](contracts/); validation in [quickstart.md](quickstart.md).

## Technical Context

**Language/Version**: PHP 8.3+ (server), TypeScript with Vue 3.5 (frontend)

**Primary Dependencies**: Nextcloud server 36 public API (`OCP\*`) and the experimental `NCU\Search` account-scoped search API; `files_trashbin`, `files_versions`, `dav` (bundled apps); `@nextcloud/vue` 9, Pinia, `vue-router`, `@nextcloud/axios`; `ZipStreamer` and the AWS SDK (presigning only), both already vendored. No new Composer or npm dependency.

**Storage**: Database tables through `QBMapper` and migrations (SQLite, MySQL/MariaDB, PostgreSQL, Oracle); preserved copies in each account's home storage under `files_legalhold/`; export archives in app data (`OCP\Files\IAppData`); settings in `IAppConfig`.

**Testing**: PHPUnit through `./autotest.sh <db> apps/legal_hold/tests` (unit tests, and integration tests against a real file system setup, `#[Group('DB')]`); Vitest for the frontend; Playwright for the two or three end-to-end flows; Psalm, php-cs-fixer, ESLint, the autoloader and OpenAPI checkers.

**Target Platform**: Nextcloud server on Linux with any supported database and primary storage (local or object store). Not supported in this release: server-side encryption (R3.5).

**Project Type**: Bundled Nextcloud app (PHP backend with OCS API, `occ` commands and background jobs; Vue single-page frontend), plus two small extension events in existing bundled apps.

**Performance Goals**: A hold is in force when the add-custodian request returns (SC-001). 95% of notices out within one minute (SC-006). Search over 10 custodians × 100,000 files complete or reported incomplete within 30 minutes (SC-008). Preserved copies purged within 24 hours of the last release (SC-010).

**Constraints**: One indexed query per destructive file operation on a home storage, and none on reads or trash moves. No byte copying on delete. Nothing visible to custodians for silent holds or for case-team access (FR-035, FR-036). Credentials never leave the server. Outbound requests only through the endpoint guard.

**Scale/Scope**: Instances with tens of thousands of accounts, tens of open cases, up to hundreds of custodians per case, result sets of up to about a million rows, exports of 50,000 listed references and archives limited only by free space. 75 functional requirements, 9 user stories; roughly 12 tables, 12 controllers, 7 background jobs, 3 commands, about 10 frontend views.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: no principles have been ratified for this project. No gates can be derived from it. So that the plan is still held to something, the binding rules of the repository (`AGENTS.md`, which `CLAUDE.md` includes) are used as gates. **Decided without confirmation**; running `/speckit-constitution` would replace this list.

| Gate (from `AGENTS.md`) | Before research | After design |
|---|---|---|
| Access checks run on the server, before the operation they guard, never only in the UI | Required by FR-006 | PASS: `CaseAccess` and `ItemAccess` are called first in every controller, job and export build (R6); the access-matrix and item-path tests enforce it |
| Every logic change comes with tests of behaviour; a live-instance validation exists | Planned | PASS: test layers listed above; [quickstart.md](quickstart.md) gives the live steps |
| Reuse existing helpers instead of re-implementing | Open question: which search API | PASS: `NCU\Search` providers, `IUpdater::renameFromStorage`, `ICrypto`, `ILimiter`, `IJobList::scheduleAfter`, `CriticalActionPerformedEvent`, `IDelegatedSettings` (R2, R3, R11, R13, R14) |
| Dependencies verified, none invented | Planned | PASS: no new dependency. Two vendored libraries could not be inspected because `3rdparty/` is not checked out here; their use is taken from `lib/private/Streamer.php` and `lib/private/Files/ObjectStore/S3*.php` and must be confirmed when implementation starts |
| User-facing functionality wired up in every context where a component is used | Planned | PASS: the feature adds its own app pages and settings panels and touches no shared component. It is deliberately absent from public share pages, the Smart Picker and reference widgets (R15) |
| Focused pull requests; warn when a change grows to several thousand lines; ticket first for complex work | **At risk**: the feature is far larger than one reviewable pull request | PASS with condition: one discussion ticket, then the slices under "Delivery slices"; recorded in Complexity Tracking |
| New PHP files: SPDX header, `build/autoloaderchecker.sh` | Planned | PASS: part of every slice |
| Conventional commits with `Assisted-by` trailer; no `Signed-off-by` by the agent | Applies at implementation | Noted for `/speckit-implement` |
| No security reports or issues opened by the agent | Applies | PASS: weaknesses found in the PRD's design are handled inside the spec and this plan only |

No unjustified violation. The plan proceeds.

## Project Structure

### Documentation (this feature)

```text
specs/001-legal-hold-ediscovery/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md
│   ├── item-reference.md
│   ├── export-archive.md
│   └── occ-commands.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/legal_hold/
├── appinfo/info.xml                  # type filesystem, commands, jobs, settings, delegation
├── composer/                         # app autoloader (build/autoloaderchecker.sh)
├── img/                              # app.svg, app-dark.svg
├── openapi.json                      # generated from the controllers
├── lib/
│   ├── AppInfo/Application.php       # listeners, notifier, setup check, storage wrapper
│   ├── Access/                       # CaseAccess, ItemAccess, Role, Capability, ItemReference
│   ├── Controller/                   # Cases, Members, Custodians, Notices, Searches, Items,
│   │                                 # Tags, Exports, Destinations, Deliveries, Settings, Admin, Page
│   ├── Db/                           # entities and mappers (see data-model.md)
│   ├── Migration/                    # table creation
│   ├── Service/                      # CaseService, CustodianService, HoldRegistry, NoticeService,
│   │                                 # SearchService, ReviewService, ExportService, CaseLog,
│   │                                 # AuditLogger, MetricsService, PreservationInfo
│   ├── Storage/                      # PreservationWrapper, PreservedStore
│   ├── Export/                       # ArchiveBuilder, EntryNamer, CsvWriter
│   ├── Destination/                  # EndpointGuard, GuardedHttp, IDestinationTransport,
│   │                                 # WebDavTransport, S3Transport, RelativityTransport
│   ├── BackgroundJob/                # RunSearch, BuildExport, DeliverExport, IndexPreserved,
│   │                                 # SendReminders, ExpireExports, PurgePreserved
│   ├── Command/                      # ListCases, ListCustodians, ListHeld
│   ├── Listener/                     # expiry veto, BeforeUserDeleted, app disable
│   ├── Notification/Notifier.php
│   ├── Settings/                     # AdminSection, Admin (delegated), AdminOversight
│   ├── SetupChecks/                  # encryption incompatibility
│   └── ResponseDefinitions.php       # Psalm types for OpenAPI
├── src/
│   ├── main.ts                       # case app (router, Pinia)
│   ├── settings-admin.ts
│   ├── notice.ts
│   ├── views/                        # CaseList, CaseDetail, Custodians, Search, ResultSet,
│   │                                 # ItemViewer, Exports, Destinations, CaseLog
│   ├── components/
│   ├── store/
│   └── services/                     # API client, item reference encoding
├── templates/
└── tests/
    ├── Access/                       # access matrix, item paths
    ├── Storage/                      # preservation integration tests
    ├── Destination/                  # endpoint guard
    ├── Export/
    ├── Service/  Controller/  BackgroundJob/  Command/
    └── …

apps/files_trashbin/lib/Events/BeforeTrashExpiredEvent.php        # new; dispatched in lib/Trashbin.php
apps/files_versions/lib/Events/BeforeVersionsExpiredEvent.php     # new; dispatched in lib/Storage.php
apps/files_trashbin/tests/, apps/files_versions/tests/            # tests for the two events

core/shipped.json            # shippedApps only, not defaultEnabled
vite.config.ts               # legal_hold entries
.gitignore, psalm.xml, REUSE.toml, .github/CODEOWNERS, .tx/config, openapi.json
tests/playwright/e2e/        # end-to-end flows, following the existing layout
```

**Structure Decision**: One new bundled app in `apps/legal_hold`, laid out like `apps/webhook_listeners` and `apps/files_reminders` (PHP under `lib/` by role, Vue sources under `src/`, PHPUnit tests under `tests/` mirroring `lib/`). Frontend tests sit next to their sources as `*.spec.ts`, as in the other apps. The only changes outside the app are the two veto events in `files_trashbin` and `files_versions` and the registration files every bundled app needs.

## Design in brief

Detail and reasoning are in [research.md](research.md). This is the map from requirements to components.

| Area | Requirements | Component | Research |
|---|---|---|---|
| Cases, team, roles | FR-001 to FR-011 | `CaseService`, `CaseAccess` | R6, R12 |
| Custodians, hold state | FR-012 to FR-016 | `CustodianService`, `HoldRegistry` | R3.2, R6 |
| Preservation | FR-017 to FR-027 | `PreservationWrapper`, `PreservedStore`, expiry listeners, `PurgePreservedJob`, user-deletion listener | R3, R4 |
| Notices | FR-028 to FR-034 | `NoticeService`, `Notifier`, `SendRemindersJob`, `NoticesController` | R8 |
| Silence | FR-035, FR-036 | property of the above; silent-hold diff test | R7 |
| Search | FR-037 to FR-042 | `SearchService`, `RunSearchJob`, `ItemReference` | R2, R5, R9 |
| Viewer and review | FR-043 to FR-049 | `ItemAccess`, `ItemsController`, `ReviewService` | R5, R6 |
| Exports | FR-050 to FR-054 | `ExportService`, `BuildExportJob`, `ArchiveBuilder` | R10 |
| Destinations | FR-055 to FR-062 | `EndpointGuard`, `GuardedHttp`, transports, `DeliverExportJob` | R11 |
| Closing, deleting | FR-063 to FR-066 | `CaseService` | R12 |
| Logging, metrics | FR-067 to FR-070 | `CaseLog`, `AuditLogger`, `MetricsService` | R13 |
| Administration | FR-071 to FR-075 | `Settings\*`, `AdminController`, commands | R14 |

### Rules the implementation must not break

These are the places where a plausible shortcut would defeat the spec. Each has a test named in [quickstart.md](quickstart.md).

1. **No item is touched without `ItemAccess::resolve()`**, and no case without `CaseAccess::require()`. The search providers will return any account's data to any caller; the custodian check exists only in this app.
2. **The wrapper stays inside the trash wrapper** and keeps file cache sizes correct, or silent holds become visible.
3. **Negative "not held" answers are never cached.**
4. **`allow_local_address` is never passed to the HTTP client**, and no request to a destination bypasses `GuardedHttp`, including S3 calls and redirects.
5. **Credentials and response bodies never enter logs**; responses are stored truncated, with secrets replaced, and shown as text.
6. **Refusals are indistinguishable** where the spec says so: unknown case and no role; unknown item, non-custodian account and invisible item; skip reasons in export reports.
7. **Preserved copies are removed only by the purge job**, and only after re-checking that the account is not held.

## Delivery slices

The feature is too large for one pull request. Proposed order, each slice with its tests, each leaving the server releasable (the app stays disabled by default). A discussion ticket with this plan comes first.

| # | Slice | Stories |
|---|---|---|
| 0 | `BeforeTrashExpiredEvent`, `BeforeVersionsExpiredEvent` (two small pull requests to the existing apps) | supports US2 |
| 1 | App skeleton, registration, cases, team, `CaseAccess`, case log, case list and detail views, delegated settings section | US1, part of US9 |
| 2 | Custodians, `HoldRegistry`, `PreservationWrapper`, purge, account-deletion block, encryption setup check, `occ` commands | US2, US9 |
| 3 | Notices, acknowledgement, reminders | US3 |
| 4 | Search, result sets, `ItemReference`, `ItemAccess`, viewer, review tags | US4, US5 |
| 5 | Exports and archive | US6 |
| 6 | Destinations, endpoint guard, delivery, approved hosts | US7 |
| 7 | Closing, deletion, handover, oversight panel, metrics service | US8, US9 |

Slices 2 and 4 are the largest and carry the most risk; slice 2 should start with the preservation integration tests on local and object storage.

## Risks

| Risk | Effect | Mitigation |
|---|---|---|
| A storage operation that destroys content is missed by the wrapper | Evidence lost | Integration tests drive real deletes, overwrites and expiry through the public file API and assert on storage content; wrapper methods enumerated against `IStorage` so a new method fails a test |
| Wrapper order or cache handling differs on object storage | Sizes wrong or IDs lost | Run the preservation tests against the object-store test configuration as well |
| Server-side encryption instances cannot use the feature | Reduced reach | Stated up front; follow-up work identified (R3.5) |
| `NCU\Search` is experimental and may change | Rework | App pinned to server 36; only three methods used, behind `SearchService` and `ItemAccess` |
| Relativity transport does not match the platform's API | Delivery to Relativity fails | Isolated class; confirm with design partners before slice 6 |
| Search throughput misses SC-008 | Slow collections | Measure in slice 4 with the seeded data set of the quickstart; page size and time box are tunable |
| Disabling the app through app management stops preservation silently | Evidence lost after that point | Cannot be prevented by an app; audit entry, documentation, and the confirmed "Disable feature" action (R14) |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Size far above one focused pull request | The spec covers nine user stories that depend on each other | Delivered as the eight slices above after a discussion ticket, instead of one change |
| Two events added to `files_trashbin` and `files_versions` (changes outside the new app) | FR-019 requires expiry to be paused for held accounts, and neither app has an extension point | Not pausing would still lose nothing (the wrapper keeps the content) but contradicts FR-019 and US2 scenario 6 |
| Own address checks instead of the HTTP client's built-in ones | The built-in checks are switched off entirely by `allow_local_remote_servers` and by `allow_local_address`, and do not cover the AWS SDK | Relying on them would let a case member reach internal addresses on instances with that setting, and through redirects for on-premises destinations (FR-058 to FR-060) |
| Use of a few `OC\` classes that have no public equivalent (file cache updater access from a storage wrapper, wrapper base class) | Storage wrappers in this repository are built on `OC\Files\Storage\Wrapper\Wrapper` | The same is done by `files_trashbin`; there is no `OCP` base class for storage wrappers |
