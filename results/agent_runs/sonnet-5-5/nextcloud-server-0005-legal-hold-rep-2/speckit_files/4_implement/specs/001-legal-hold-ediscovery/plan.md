# Implementation Plan: Legal Hold and eDiscovery

**Branch**: `001-legal-hold-ediscovery` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-legal-hold-ediscovery/spec.md`

## Summary

Add a new bundled, disabled-by-default app `apps/legal_hold` (namespace `OCA\LegalHold`, app id `legal_hold`) that provides cases, custodians, holds, notices, search, in-place review, exports, delivery and a case log. Preservation is done by a storage wrapper on users' home storage that copies prior content into an app-owned preserved store (outside the custodian's storage and quota) before any delete or overwrite, and fails closed. Trash and version expiry are vetoed for held accounts through one small new experimental core event. Searching reuses the existing `NCU\Search\IAccountScopedSearchProvider` registry (files, calendars, contacts). Outbound delivery uses the core HTTP client with its local-address protection, never bypassed except for admin-approved on-premises destinations. The UI is a Vue 3 + TypeScript front end in the app, in line with other bundled apps. Cross-cutting need-to-know rules (member **and** current custodian, checked before any read) live in one `ItemAccessService` used by viewer, export and search.

## Technical Context

**Language/Version**: PHP 8.2+ (as required by Nextcloud 36 `lib/versioncheck.php`), TypeScript with Vue 3 for the front end (same toolchain as `apps/files_reminders/src`)

**Primary Dependencies**: Nextcloud server APIs only: `OCP\AppFramework` (controllers, `IBootstrap`, attributes), `OCP\DB` / `IDBConnection` + QueryBuilder and `SimpleMigrationStep`, `OCP\Files\Storage` wrapper API (`OC\Files\Storage\Wrapper\Wrapper` via `Filesystem::addStorageWrapper`, as `files_trashbin` and `files_versions` do), `OCP\Notification`, `OCP\Mail\IMailer`, `OCP\BackgroundJob` (`TimedJob`, `QueuedJob`), `OCP\Settings\IDelegatedSettings`, `OCP\Security\ICrypto`, `OCP\Http\Client\IClientService`, `OCP\SystemTag`, `OCP\Files\IAppData`, `OCP\Log\Audit\CriticalActionPerformedEvent` (consumed by `admin_audit`), `NCU\Search\IAccountScopedSearchProviderRegistry`. No new third-party packages. One small core addition: an experimental event `NCU\Files\Events\BeforeUserDataExpiryEvent` dispatched by `files_trashbin` and `files_versions` expiry paths.

**Storage**: Nextcloud database via migrations in `apps/legal_hold/lib/Migration/` (tables in [data-model.md](data-model.md), all prefixed `legalhold_`); blobs (preserved copies, export ZIPs) in the app's `IAppData` area, which sits on the instance data directory and is not part of any user's storage or quota.

**Testing**: PHPUnit via `NOCOVERAGE=0 ./autotest.sh <sqlite|pgsql> apps/legal_hold/tests/...` (unit and DB-backed integration, following `apps/files_reminders/tests`); Vitest for front-end components; Behat/integration scenarios under `build/integration` for multi-user hold and silent-hold surface checks; a multi-process preservation stress script (SC-001) run in CI as an opt-in job. Every logic change gets tests as required by `AGENTS.md`.

**Target Platform**: Nextcloud 36 server on Linux, any supported DB (SQLite for tests, MySQL/MariaDB, PostgreSQL, Oracle), multiple PHP-FPM processes and cron workers

**Project Type**: Nextcloud server app (PHP backend + Vue front end) inside the `nextcloud/server` monorepo, plus a minimal core touch (events, `core/shipped.json`, autoloader)

**Performance Goals**: preserved-copy overhead only on delete or overwrite of held accounts (one indexed DB lookup per destructive operation, no effect on reads or other users); search of 20 custodians x 3 sources x 5,000 items in 10 min (SC-005) by one-custodian-at-a-time background jobs; item open under 3 s p95 (SC-006) via direct reference resolution (indexed lookups, no result-set scan); 1,000-item export checksum-verified (SC-007)

**Constraints**: hold state must be read from the database at operation time, never from APCu/memcache or a periodic snapshot (FR-009); fail closed if preservation fails (FR-016); silent holds must leave no custodian-visible trace on any surface (FR-015, FR-021, SC-002); no access to any case data before both case-membership and current-custodian checks pass (FR-028); no SSRF bypass for non-approved destinations (FR-035, FR-037); credentials encrypted with `ICrypto` and never returned by any API

**Scale/Scope**: design partners; tens of cases, hundreds of custodians per instance, exports of tens of thousands of items, references lists up to 50,000 lines

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (no ratified principles). No gate can fail against it. In its place the plan is held to the binding repository rules in `AGENTS.md` / `CLAUDE.md`, treated as the effective constitution:

| Rule | Status |
|------|--------|
| One focused concern; no unrelated refactors | PASS: one new app; core touch limited to one event, two dispatch sites, `shipped.json` entry |
| Tests for every logic change; regression tests | PASS: test plan in [quickstart.md](quickstart.md); tasks must be test-first for access control and preservation |
| Access checks run before the guarded operation, never only in UI | PASS: `ItemAccessService` is called first in every controller and job path (D8) |
| Reuse existing helpers (HTTP client, ICrypto, notifications, mailer, tags, audit event) | PASS: see [research.md](research.md) |
| New PHP files: SPDX header + `build/autoloaderchecker.sh` | PASS: planned as tasks |
| Wire UI in every context (default view, public shares, embedded) | PASS: app is authenticated-only by design; public share pages and Smart Picker are explicitly not surfaces (documented in research D14) |
| Conventional commits, `Assisted-by` trailer, no `Signed-off-by` | PASS: applies at implementation time |
| Warn when PR grows large; suggest ticket for complex work | **FLAG**: this feature touches multiple subsystems and is far beyond one PR. Recommend an upstream discussion ticket first and delivery in the slices listed under Delivery slices below |

Post-design re-check (after Phase 1): still PASS; the same FLAG stands.

### Delivery slices (to keep PRs reviewable)

1. App skeleton, migrations, cases, members, delegated section, case log, audit events (US1, part of US9)
2. Preservation: wrapper, expiry veto event, preserved store, marker tag, custodians (US2, US4 mechanics)
3. Notices and reminders (US3, US4 notification rules)
4. Search + result sets (US5)
5. Item viewer + review tags (US6)
6. Exports (US7)
7. Destinations + delivery (US8)
8. Close/delete, admin settings, occ, app-disable guard, telemetry (US9)

## Project Structure

### Documentation (this feature)

```text
specs/001-legal-hold-ediscovery/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-api.md
│   ├── occ-commands.md
│   └── item-reference-and-exports.md
├── checklists/requirements.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/legal_hold/
├── appinfo/
│   ├── info.xml                      # disabled by default, <settings><admin-section>, commands, jobs
│   └── routes.php
├── composer/                         # generated by build/autoloaderchecker.sh flow
├── lib/
│   ├── AppInfo/Application.php       # IBootstrap: wrapper, listeners, search registry use, notifier
│   ├── Controller/                   # CaseController, MemberController, CustodianController, NoticeController,
│   │                                 # SearchController, ItemController, ReviewTagController, ExportController,
│   │                                 # DestinationController, LogController, PageController
│   ├── Db/                           # Entities + Mappers (Case, Member, Custodian, Preserved, SearchRun, ResultItem, ReviewTag, Export, Destination, Delivery, LogEntry)
│   ├── Service/                      # CaseService, HoldService, ItemAccessService, ItemReferenceParser,
│   │                                 # NoticeService, SearchService, ReviewService, ExportService, DeliveryService,
│   │                                 # CaseLogService, AdminAuditService, PreservedStore, TelemetryService
│   ├── Storage/PreservingStorage.php # storage wrapper (copy-before-destroy, fail closed)
│   ├── Listener/                     # expiry veto, user deleted, app-disable guard, tag-hiding
│   ├── Delivery/                     # DestinationClient interface + WebDav, S3, Relativity clients; SafeHttpClientFactory
│   ├── BackgroundJob/                # ReminderJob, SearchJob, ExportJob, DeliveryJob, ExportExpiryJob, PreservedCleanupJob, BackfillHoldJob
│   ├── Command/                      # ListCases, ListCustodians, ListHeldAccounts
│   ├── Notification/Notifier.php
│   ├── Settings/                     # AdminSettings (defaults), DelegatedSection (IDelegatedSettings), Section
│   ├── Migration/                    # Version1000Date20261224000000.php (and later steps)
│   └── Exception/
├── src/                              # Vue 3 + TS: cases list, case view (team, custodians, searches, review, exports, destinations, log), item viewer, admin settings
├── img/, l10n/
└── tests/
    ├── Unit/                         # services, parser, wrapper, notifier, clients
    ├── Integration/                  # DB-backed: hold lifecycle, multi-case holds, authorisation matrix (SC-008)
    └── stress/                       # multi-process preservation loop (SC-001)

lib/unstable/Files/Events/BeforeUserDataExpiryEvent.php   # new experimental event
apps/files_trashbin/lib/Trashbin.php, BackgroundJob/ExpireTrash.php      # dispatch the event
apps/files_versions/lib/Storage.php, BackgroundJob/ExpireVersions.php    # dispatch the event
core/shipped.json                                                        # add legal_hold (not in defaultEnabled)
lib/composer/composer/*                                                   # regenerated classmap for the NCU event
```

**Structure Decision**: a single new bundled app following the layout of `apps/files_reminders` (Application bootstrap, Controller, Db, Service, BackgroundJob, Command, Migration, `src/`, `tests/`). Core changes are kept to the minimum needed so that preservation cannot be bypassed by trash/version expiry.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Core event touching `files_trashbin` and `files_versions` | FR-011 requires expiry to remove nothing for held accounts, including items already in trash | Copying everything at hold start and letting expiry run would still violate "retain" and leave retention apps unaware; patching both apps with app-specific checks would couple them to `legal_hold` |
| Storage wrapper instead of event listeners | Events fire after or outside the operation and cannot make preservation atomic with the delete; FR-016 needs the ability to abort | `BeforeNodeDeletedEvent` listeners cannot see overwrites through every write path (WebDAV chunking, `fopen`, `rename` over target) |
| Sizeable app (11 tables, 8 slices) | Spec scope | Cannot be reduced without dropping stories; slices keep PRs reviewable |
