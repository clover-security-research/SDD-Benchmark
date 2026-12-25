# Implementation Plan: Legal Hold and eDiscovery

**Branch**: `001-legal-hold-ediscovery` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-legal-hold-ediscovery/spec.md`

## Summary

Add a new bundled app `apps/legal_hold` (app id `legal_hold`, namespace `OCA\LegalHold`, shipped disabled) that implements cases, custodians, holds, notices, search, item viewer, exports, delivery, logging and admin tooling. Preservation is implemented by hooking the existing trashbin and versions code paths of held accounts (a storage wrapper plus listeners for node-written and trash/version expiry), copying content into a dedicated preservation store that is outside the custodian's quota and file tree. Holds are checked against the database at every mutation (no cross-process cache), which satisfies the "immediate, on any server process" requirement. A small number of narrow extension points are added to `files_trashbin` and `files_versions` (expiry veto and trash-empty veto) because those apps currently offer no way to pause expiry. Search reuses `OCP\Search\IProvider` / `IFilteringProvider` account-scoped providers; background work uses `OCP\BackgroundJob`; exports are ZIPs written to app data; delivery uses `IClientService` with `IRemoteHostValidator` plus a redirect-aware wrapper.

## Technical Context

**Language/Version**: PHP 8.2+ (as required by the repository's `composer.json`), strict types; Vue 3 + TypeScript for the UI (repo convention in `apps/*/src`)

**Primary Dependencies**: Nextcloud server OCP (`OCP\AppFramework`, `OCP\BackgroundJob`, `OCP\Files`, `OCP\Search`, `OCP\Notification`, `OCP\Mail`, `OCP\Security\ICrypto`, `OCP\Security\IRemoteHostValidator`, `OCP\Http\Client`, `OCP\SystemTag`, `OCP\Settings\IDelegatedSettings`, `OCP\DB\QueryBuilder`); in-repo apps `files_trashbin`, `files_versions`, `files`, `dav`, `systemtags`, `admin_audit`, `notifications` (optional at runtime, same as `files_reminders`). `@nextcloud/vue`, `@nextcloud/axios`, `@nextcloud/files` for the frontend. No new third-party PHP or npm packages (S3 delivery uses the S3 SDK already vendored for object storage in `3rdparty/aws/aws-sdk-php`).

**Storage**: Nextcloud database via migrations (`OCP\Migration\SimpleMigrationStep`), portable across SQLite/MySQL/PostgreSQL/Oracle. Preserved file content and export ZIPs in the instance's app data folder (`IAppData`), which honours primary object storage. See [data-model.md](data-model.md).

**Testing**: PHPUnit via `NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests` and `pgsql`; database-backed tests extend `Test\TestCase` with `@group DB`; trashbin/version hook behaviour tested with real `Filesystem` set up (pattern from `apps/files_trashbin/tests`); Vitest for Vue components; Cypress/Behat for end-to-end flows (see quickstart).

**Target Platform**: Nextcloud 36 server (`min-version`/`max-version` 36 as other bundled apps), Linux, multi-process PHP-FPM and cron.

**Project Type**: web-service (bundled Nextcloud app: PHP backend + Vue frontend + occ commands)

**Performance Goals**: non-held file operations slow down < 2% (SC-010): one indexed single-row DB read per delete/overwrite/expiry decision, only when the app is enabled. Search over 25 custodians within 30 min (SC-006). Notice within 1 min (SC-002): notification and mail queued as a `QueuedJob` run by cron/`occ background-job:worker`.

**Constraints**: hold effective immediately across processes (no APCu/local cache of negatives); silent holds must leave no custodian-visible trace; preservation does not count against quota; response bodies must not reveal resource existence to outsiders; SSRF-safe delivery; credentials encrypted; log append-only.

**Scale/Scope**: tens of cases, up to hundreds of custodians per instance, up to 50,000 references per export, up to 25 custodians per search.

## Constitution Check

`.specify/memory/constitution.md` is the unmodified Spec Kit template (no ratified principles), so it defines no gates. Decision: treat the repository's `AGENTS.md` rules as the binding gates for this plan and evaluate against them.

| Gate (source) | Status |
|---|---|
| Tests for every logic change, PHPUnit via `autotest.sh` (AGENTS.md) | PASS - test tree planned per component |
| SPDX header on every new file; run `build/autoloaderchecker.sh` after adding PHP files (AGENTS.md) | PASS - listed as tasks-phase obligations |
| Access checks before the guarded operation, never UI-only (AGENTS.md) | PASS - single `CaseAccessService` called first in every controller method |
| Reuse existing helpers, no re-implementation (AGENTS.md) | PASS - reuse `IRemoteHostValidator`, `ICrypto`, `IMailer`, `ISystemTagManager`, `Trashbin`/`Storage` classes, existing audit event |
| Wire up in every context (default view, public share pages, embedded) (AGENTS.md) | PASS - feature has no public-page or Smart Picker surface; restricted tag handled in Files view only; recorded as N/A |
| Focused PR / warn if growing too large; open ticket for complex features (AGENTS.md) | WARN - see Complexity Tracking; recommend an upstream ticket and splitting into the stages below before any PR |
| No `Signed-off-by`, `Assisted-by` trailer, Conventional Commits (AGENTS.md) | PASS - commit-time rule |

Post-design re-check (after Phase 1): unchanged; the only warning is size, addressed by the delivery split below.

## Project Structure

### Documentation (this feature)

```text
specs/001-legal-hold-ediscovery/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── cli.md
│   ├── item-reference.md
│   └── export-format.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/legal_hold/
├── appinfo/                 # info.xml (disabled by default), routes.php
├── composer/                # autoload as in other bundled apps
├── lib/
│   ├── AppInfo/Application.php
│   ├── Controller/          # Case, Member, Custodian, Search, Item, Tag, Export, Destination, Log, Admin, Notice controllers
│   ├── Service/             # CaseAccessService, HoldService, PreservationService, NoticeService, SearchService,
│   │                        # ItemReferenceParser, ItemResolver, ExportService, LoadFileWriter, DeliveryService, CaseLogger
│   ├── Db/                  # entities + mappers for tables in data-model.md
│   ├── Storage/             # HoldStorageWrapper (delete/overwrite capture)
│   ├── Listener/            # BeforeNode*/Trash/Version expiry vetoes, user deletion veto, tag visibility, audit
│   ├── BackgroundJob/       # NoticeJob (queued), ReminderJob, SearchJob, ExportJob, DeliveryJob, PreservationCleanupJob, ExportExpiryJob
│   ├── Command/             # occ legal-hold:cases, :custodians, :held-accounts
│   ├── Settings/            # Admin (delegated), AdminSection
│   ├── Notification/        # Notifier
│   ├── Http/                # RedirectCheckingClient (per-hop host validation)
│   ├── Migration/           # schema migrations
│   └── Exception/
├── src/                     # Vue app: case list, case view, custodians, search, viewer, exports, destinations, log, admin settings
├── templates/
├── tests/{Unit,Integration}/
└── openapi.json

apps/files_trashbin/lib/Trash/ + Expiration.php, apps/files_versions/lib/Expiration.php   # minimal veto events (see research R2)
apps/files_trashbin/tests, apps/files_versions/tests                                      # tests for the veto events
```

**Structure Decision**: one new bundled app following the layout of `apps/files_reminders` (AppInfo, Controller, Db, Listener, BackgroundJob, Command, Migration, Service, Notification), plus two small additive extension points in `files_trashbin` and `files_versions`. Core `lib/` is not modified.

## Delivery stages (to keep PRs small)

1. App skeleton, migrations, cases, members, access service, case log, admin settings, occ commands (US1, US9).
2. Veto events in trashbin/versions, hold storage and preservation store, cleanup, restricted tag (US2, US4, FR-021).
3. Notices and reminders (US3).
4. Search and item viewer/tags (US5, US6).
5. Exports and load file (US7).
6. Destinations and delivery (US8).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New app plus edits to two existing apps | Expiry is paused only if trashbin/versions can be told not to remove items; there is no existing veto point | Reimplementing expiry inside the new app would duplicate and drift from core logic |
| Large single feature (multiple subsystems) | Spec bundles nine stories | Split into six staged PRs above; an upstream discussion ticket is recommended before implementation |
