# Implementation Plan: Legal Hold and eDiscovery

**Branch**: `001-legal-hold-ediscovery` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-legal-hold-ediscovery/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Legal teams open **cases**, put **custodians** on notified or silent **hold**, search the custodians' files, calendars and contacts through the existing account-scoped search providers (`NCU\Search\IAccountScopedSearchProvider`, ids `files`, `calendar`, `contacts`), review items, export natives with a CSV load file, deliver exports to review platforms, and keep an append-only case log.

The feature ships as a new bundled app, **`legal_hold`** (`OCA\LegalHold`), under `apps/legal_hold/`. It is listed in `core/shipped.json` but not enabled by default (FR-047). It follows the structure of `apps/webhook_listeners`, which already offers an admin-delegation-only section, and `apps/files_reminders`, which already uses notifications and background jobs.

Main design decisions (details in [research.md](./research.md)):

- **Preservation** happens in a storage wrapper on every home storage (`Filesystem::addStorageWrapper` in `BeforeFileSystemSetupEvent`). Before any operation destroys content under `files/`, `files_trashbin/` or `files_versions/` of a held account (unlink, rmdir, overwrite, rename over a file, rename out of `files/`), the wrapper streams the current bytes into a content-addressed **preservation store** in app data. The capture computes SHA-256 while copying. This covers delete, overwrite, emptying the trash, deleting one trash item, trash expiry, version expiry and ownership transfer at a single choke point. Trash and versions behave exactly as before, which keeps silent holds silent (FR-011 to FR-014). Expiry is never paused, not even for notified holds.
- **Hold state** is stored per (case, custodian) in the database. The "is this account held?" check reads a distributed-cache entry that the hold service writes *after* the database commit, and falls back to an indexed database query. No per-process memo is kept, so a hold takes effect in every process the moment it is confirmed (FR-010).
- **Item access** goes through a single `ItemAccessGuard`. For every resolve, open, download, tag or export it checks, in order: team membership or admin role, case open, custodian of this case, source permitted, and for files, owned by the custodian. Any failure returns one generic "not found" (FR-030, FR-031).
- **Outbound delivery** uses `IClientService` with the built-in local-address protection. On-premises destinations get it lifted only when the host matches the admin allowlist. Even then a custom redirect middleware re-validates every hop and strips credentials when the host changes (FR-038, FR-039).
- **Audit**: the case log is an append-only table. Admin-audit entries are emitted as `OCP\Log\Audit\CriticalActionPerformedEvent`, which `admin_audit` already consumes.

## Technical Context

**Language/Version**: PHP 8.2+ (server minimum; `declare(strict_types=1)`), TypeScript + Vue 3 (`vue ^3.5`, `@nextcloud/vue`) for the frontend, built by the root `vite.config.ts`

**Primary Dependencies**: Nextcloud AppFramework (`OCP\AppFramework`, OCS controllers, `QBMapper`/`Entity`), `NCU\Search\IAccountScopedSearchProviderRegistry`, `OCP\Files` storage wrappers (`OC\Files\Storage\Wrapper\Wrapper`), `OCP\Files\IAppData`, `OCP\BackgroundJob\{QueuedJob,TimedJob}`, `OCP\Notification\{IManager,INotifier}`, `OCP\Mail\IMailer`, `OCP\Security\ICrypto`, `OCP\Http\Client\IClientService` + `OCP\Security\IRemoteHostValidator`, `OCP\Settings\IDelegatedSettings`, `OCP\Log\Audit\CriticalActionPerformedEvent`, `OCP\ICacheFactory` (distributed cache), `OCP\IUserManager`/`IGroupManager`, PHP `ZipStreamer` (`OC\Streamer`/`ZipStreamer\ZipStreamer` already in `3rdparty`). No new third-party packages.

**Storage**: Server database (MySQL/MariaDB, PostgreSQL, SQLite, Oracle) through app migrations in `apps/legal_hold/lib/Migration/`. Binary data (preserved copies, export ZIPs) goes into app data (`IAppData`, `appdata_<instanceid>/legal_hold/`), which lies outside every user's home, quota and activity stream, and which the server-side encryption wrapper of the root storage covers.

**Testing**: PHPUnit (`apps/legal_hold/tests/`, run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests` and `pgsql`), Behat integration features under `build/integration/legal_hold_features/` for the OCS API, Vitest for frontend units, Psalm (`build/psalm-checker.sh`), OpenAPI generation (`build/openapi-checker.sh`), `build/autoloaderchecker.sh` for new PHP files.

**Target Platform**: Nextcloud server 36 on Linux (Apache/nginx + PHP-FPM, cron background jobs, optional Redis/memcached distributed cache).

**Project Type**: Bundled Nextcloud app (server-side web service + OCS API + Vue SPA) inside the server monorepo, plus small hooks into `files_trashbin` and `files_versions` (none required, see research R-03) and core user deletion.

**Performance Goals**: Search over 10 custodians and ~50,000 items in ≤ 15 min (SC-007). Hold notice in ≤ 5 min in ≥ 99% of cases (SC-002). Under 5% extra latency on delete/overwrite for non-held accounts (SC-009). Preserved copies purged ≤ 24 h after the last release (SC-010).

**Constraints**: Hold effective immediately in every process (FR-010). Zero user-visible signals for silent holds (SC-003). Zero cross-custodian or cross-case data access (SC-004). Zero SSRF to non-allowlisted internal addresses (SC-005). Exports up to 50,000 references. Response messages capped at 4 KB. The app must work with server-side encryption and object-store primary storage.

**Scale/Scope**: Hundreds of cases per instance, tens of custodians per case, result sets of hundreds of thousands of rows, exports up to 50,000 natives (multi-GB ZIPs built in the background and streamed to disk/app data).

All Technical Context items are resolved. No `NEEDS CLARIFICATION` remains (see [research.md](./research.md)).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, so it defines no project principles. The binding rules for this repository are in `AGENTS.md` (Nextcloud contribution and AI policy), which serves as the gate set:

| Gate (from AGENTS.md) | Pre-research | Post-design | Notes |
|---|---|---|---|
| Use existing languages, frameworks and conventions; reuse existing helpers | PASS | PASS | AppFramework, QBMapper, OCS, IAppData, IClientService, notifications, admin_audit event, delegated settings, account-scoped search registry. No new dependencies. |
| Access-control checks run server-side, before the operation, also in background jobs | PASS | PASS | `CaseAccessService` + `ItemAccessGuard` are called by every controller action and re-run inside every job (FR-006, FR-030). See [contracts/ocs-api.md](./contracts/ocs-api.md). |
| Every logic change has behaviour tests; regression tests for the PRD defects the spec corrects | PASS | PASS | Test plan per component in [quickstart.md](./quickstart.md). Required tests cover reference tampering, SSRF and redirects, multi-case hold release, immediate hold, and silent-hold invisibility. |
| SPDX headers on new files; `build/autoloaderchecker.sh` after adding PHP files | PASS | PASS | Recorded as an implementation rule. |
| Wire user-facing functionality into every context the component is used in | PASS | PASS | The UI is a standalone app page plus an admin/delegated settings page. No public-share or Smart Picker context exposes cases, which is deliberate (need-to-know). Notifications are rendered by the notifications app and by email. |
| Focused PRs; warn when approaching several thousand lines | **WARN** | **WARN** | The whole feature is far larger than one PR. See the PR split below, which is a recommendation for `/speckit-tasks`. |
| Open a ticket for discussion before complex, multi-subsystem work | **WARN** | **WARN** | The feature touches files (storage wrapper), user deletion, notifications, the HTTP client and admin audit. The contributor should open a design ticket that links this plan before the first PR. |
| No commits with `Signed-off-by` by the agent; `Assisted-by` trailer; Conventional Commits | N/A | N/A | Planning step only. Applies at implementation. |
| Security findings go to HackerOne, not public issues | PASS | PASS | The spec's corrections of PRD security gaps are design requirements here, not vulnerability reports on shipped code. |

No gate fails. The two WARN items are process advisories, not design violations, so Complexity Tracking stays empty.

**Recommended PR split** (each one is independently reviewable and testable):

1. App skeleton, migrations, cases/team, delegated section, case log, admin-audit events, occ list commands (US1, part of US7).
2. Hold registry, preservation storage wrapper and store, user-deletion guard, nightly purge (US2).
3. Notices, reminders and acknowledgement (US3).
4. Search jobs, result sets, item access guard, item viewer, review tags (US4).
5. Exports and the load file (US5).
6. Destinations, SSRF-safe delivery client, deliveries (US6).
7. Close/delete flows and frontend polish (US7).

## Project Structure

### Documentation (this feature)

```text
specs/001-legal-hold-ediscovery/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── ocs-api.md
│   ├── item-reference.md
│   ├── export-package.md
│   ├── occ-commands.md
│   └── notifications-and-audit.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/legal_hold/
├── appinfo/
│   ├── info.xml                 # id legal_hold, admin-delegation section, background jobs, commands
│   └── routes.php               # page route; OCS routes via attributes
├── lib/
│   ├── AppInfo/Application.php  # register notifier, listeners, storage wrapper, nav entry
│   ├── BackgroundJob/
│   │   ├── RunSearchJob.php         # QueuedJob, one result set
│   │   ├── BuildExportJob.php       # QueuedJob, one export
│   │   ├── DeliverExportJob.php     # QueuedJob, re-queued with backoff ≤ 24 h
│   │   ├── SendRemindersJob.php     # TimedJob, hourly
│   │   ├── PurgePreservedJob.php    # TimedJob, nightly: released accounts + orphan blobs
│   │   └── ExpireExportsJob.php     # TimedJob, daily
│   ├── Command/                     # occ legal-hold:case:list, :custodian:list, :held:list
│   ├── Controller/
│   │   ├── PageController.php
│   │   ├── CaseController.php, MemberController.php, CustodianController.php
│   │   ├── NoticeController.php      # acknowledge (custodian only)
│   │   ├── SearchController.php, ItemController.php, TagController.php
│   │   ├── ExportController.php, DestinationController.php
│   │   ├── CaseLogController.php, AdminSettingsController.php
│   ├── Db/                          # Entities + QBMapper per table (see data-model.md)
│   ├── Exception/                   # NotFound/Forbidden/CaseClosed/HeldAccount…
│   ├── Listener/
│   │   ├── BeforeFileSystemSetupListener.php  # adds the preservation storage wrapper
│   │   ├── BeforeUserDeletedListener.php      # refuses deletion of held accounts
│   │   └── UserDeletedListener.php            # team cleanup and owner-less case marker
│   ├── Notification/Notifier.php
│   ├── Preservation/
│   │   ├── PreservationStorageWrapper.php
│   │   ├── PreservationStore.php    # content-addressed blobs in IAppData + preserved_copies rows
│   │   └── HoldRegistry.php         # isHeld(uid): distributed cache + DB
│   ├── Search/
│   │   ├── ItemReference.php        # parse/format <source>:<uid>:<id>
│   │   ├── FilterBuilder.php        # UI filter JSON → ISearchOperator
│   │   └── SearchRunner.php
│   ├── Export/
│   │   ├── ExportBuilder.php        # ZIP + loadfile.csv + caselog.csv
│   │   └── CsvSanitizer.php
│   ├── Delivery/
│   │   ├── SafeHttpClientFactory.php  # allowlist, redirect re-validation, credential stripping
│   │   └── Transport/{WebDav,S3,Relativity}Transport.php
│   ├── Service/
│   │   ├── CaseService.php, CaseAccessService.php, RoleService.php
│   │   ├── CustodianService.php (holds), NoticeService.php
│   │   ├── ItemAccessGuard.php, ItemService.php, TagService.php
│   │   ├── ExportService.php, DestinationService.php
│   │   ├── CaseLogService.php, AuditService.php
│   ├── Settings/{Admin.php, AdminSection.php}   # IDelegatedSettings, "Legal hold & eDiscovery"
│   └── Migration/Version1000Date2026121200000.php
├── src/                          # Vue 3 SPA: case list, case view, custodian picker, search
│   ├── main.ts                   # builder, results, item viewer, exports, destinations, log
│   ├── settings-admin.ts
│   ├── views/, components/, services/, store/
├── templates/{main.php, settings-admin.php}
├── tests/                        # PHPUnit, mirrors lib/
├── openapi.json                  # generated
└── composer/                     # autoloader (generated like other bundled apps)

build/integration/legal_hold_features/   # Behat scenarios for OCS API
core/shipped.json                        # add "legal_hold" to shippedApps (not defaultEnabled)
.gitignore                               # add !/apps/legal_hold
vite.config.ts                           # add legal_hold entries
```

Changes outside `apps/legal_hold` are limited to registration (`core/shipped.json`, `.gitignore`, `vite.config.ts`, `build/integration` config, CODEOWNERS if used). Trashbin, versions and core user deletion need no code changes (research R-03, R-07).

**Structure Decision**: a new bundled app in the existing `apps/<app>` layout, which matches how `webhook_listeners` and `files_reminders` are organised. All feature logic stays out of `lib/private`, the feature can be disabled cleanly, and the dependency on `NCU\Search` (an unstable server API) stays explicit.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. (Process advisories on PR size and on opening a discussion ticket are listed under Constitution Check.)
