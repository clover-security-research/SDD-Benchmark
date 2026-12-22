# Implementation Plan: Offboarding and Handover

**Branch**: `001-offboarding-handover` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-offboarding-handover/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a new shipped app, **`offboarding`** (`apps/offboarding`, namespace `OCA\Offboarding`), that lets authorised actors create one open offboarding plan per leaver (successor, last working day, cutoff time). While the plan is open, the successor gets a live, read-only, personal-folder-filtered **handover preview** mount in their Files root. The leaver can mark owned home folders as **Personal**, download them as a ZIP and leave plain-text notes. A background job runs an ordered, resumable, single-run-per-plan **cutoff** (disable + sign out + remote wipe, purge personal folders, transfer files, transfer outgoing shares, handle incoming shares, role handover, out of office, report). **HR connectors** create, update and cancel plans through HMAC-signed events, report status changes back through restricted callbacks and support signed polling.

The app reuses what the server already has: the account-disable permission rule (`ISubAdmin::isUserAccessible`, `IGroupManager::isAdmin`/`isDelegatedAdmin`), token revocation and `RemoteWipe`, `OCA\Files\Service\OwnershipTransferService` (extended only with backward-compatible options), `ITrashManager::pauseTrash()`, `OCA\DAV\Service\AbsenceService`, `INotificationManager`, `IMailer`, Activity, `CriticalActionPerformedEvent` (admin audit), `IJobList`, `IClientService` (DNS-pinned, local-address protected), `ICrypto`, delegated admin settings and the Accounts page `OCA.Settings.UserList.registerAction` extension point. Details: [research.md](./research.md).

## Technical Context

**Language/Version**: PHP 8.3+ (server `composer.json` platform `8.3`), TypeScript with Vue 3 (`vue ^3.5`) for the frontend

**Primary Dependencies**: Nextcloud server 36 OCP/AppFramework (QBMapper entities, OCS controllers, `IMountProvider`, storage wrappers `Jail`/`PermissionsMask`, `IJobList`, `INotifier`, Activity, `IMailer`, `IClientService`, `ICrypto`, `IDelegatedSettings`), bundled apps `files` (`OwnershipTransferService`), `files_sharing`, `files_trashbin` (`ITrashManager`), `files_versions` (`IVersionManager`), `dav` (`AbsenceService`), `settings` (Accounts `registerAction`, `BeforeTemplateRenderedEvent`), `admin_audit` (through `CriticalActionPerformedEvent`). Frontend: `@nextcloud/vue`, `@nextcloud/files`, `@nextcloud/axios`, `@nextcloud/router`, `@nextcloud/l10n`, `@nextcloud/dialogs`, built by the root `vite.config.ts`. No new PHP or npm packages, except an optional PDF renderer (see research R-14).

**Storage**: Nextcloud database (SQLite, MySQL/MariaDB, PostgreSQL, Oracle) through `IDBConnection`/`QBMapper` and migrations. Seven new tables (see [data-model.md](./data-model.md)). App settings in `IAppConfig` with a lexicon. File content stays in the existing storage. Nothing new is stored on disk.

**Testing**: PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests`, plus pgsql) for unit and DB-backed integration tests. Vitest for frontend units (`apps/offboarding/src/**/*.spec.ts`). Behat integration features under `build/integration/offboarding_features/` for the OCS API, HR event endpoint and preview WebDAV behaviour. Manual validation on a live instance by following [quickstart.md](./quickstart.md).

**Target Platform**: Nextcloud server 36 on Linux. System cron recommended (cutoff latency SC-003). All Nextcloud clients (web, desktop, mobile, WebDAV) see the preview because it is a regular mount.

**Project Type**: Web application. A shipped Nextcloud app inside the server monorepo (PHP backend + Vue frontend).

**Performance Goals**: Cutoff starts within 10 minutes of the planned time (`CutoffSchedulerJob` runs every 5 minutes, time-sensitive). A cutoff for up to 50,000 files completes unattended in at least 95% of plans. File transfer uses the move-based `OwnershipTransferService` path, so no copies are made. HR event endpoint p95 under 500 ms excluding the plan side effects that are queued.

**Constraints**: Permission checks run in services before any read or mutation, for every interface (OCS, CLI, jobs, events). Personal-folder data is never exposed to anyone but the leaver (SC-004). Unsigned HR events never change plans (SC-005). The cutoff runs without a session (background job) and only one run per plan at a time (atomic status claim). Secrets are stored encrypted and never logged. Outbound callbacks are restricted (https, allowlisted host, no local addresses unless opted in, same-destination redirects only). The existing `occ files:transfer-ownership` command and its behaviour must not change (non-goal).

**Scale/Scope**: Instances up to roughly 100k accounts. Plans: tens to low thousands per year. Delivery log capped at 500 events per connector. Roughly 6 user stories, 42 functional requirements. Estimated about 9–11k changed lines including tests and frontend, so the implementation must be split into several PRs (see Project Structure → Delivery slices).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template and defines no principles. The binding project rules are in `AGENTS.md` (Nextcloud agent guidelines) and `.github/CONTRIBUTING.md`, so the gates below come from those rules.

| # | Gate (source: AGENTS.md) | Pre-research | Post-design |
|---|---|---|---|
| G1 | Use the repository's languages, frameworks and conventions (shipped app layout, OCP APIs, QBMapper, OCS, Vue/Vite, `core/shipped.json`) | PASS. New app follows the `files_reminders` / `webhook_listeners` layout | PASS. See Project Structure |
| G2 | Permission and access-control checks run on the server before the operation they guard, never only in the UI | PASS. `PlanPermissionService` is called first in every service entry point | PASS. Contracts list the check per endpoint. CLI and jobs use the same service |
| G3 | Every logic change has behaviour tests (unit plus regression). New and changed code is covered | PASS. Test plan per module | PASS. quickstart + tests layout |
| G4 | Reuse existing helpers. No re-implementation | PASS. Reuses ownership transfer, disable rule, RemoteWipe, AbsenceService, IClientService | PASS. `OwnershipTransferService` gets only additive optional parameters |
| G5 | SPDX AGPL-3.0-or-later headers on new files. Run `build/autoloaderchecker.sh` for new PHP files | PASS. Planned as a task requirement | PASS |
| G6 | Wire user-facing functionality in every context the component is used (Files web, public pages, Smart Picker, all clients). Every emitted event has handled consumers | PASS. Preview is a mount, so it works in every client. Public share pages are unaffected because preview public links are forbidden. Events are documented in contracts/events.md | PASS |
| G7 | Focused PRs. Warn when a PR approaches several thousand lines | **WARN**. The whole feature is about 9–11k lines | Mitigated. Split into 6 delivery slices, each one focused PR |
| G8 | Complex, multi-subsystem change: recommend opening a ticket first | **WARN**. It touches files, sharing, trashbin, versions, dav, settings and auth | Recorded. A maintainer discussion ticket is recommended before slice 1. This planning step does not open it |
| G9 | No new unverified dependencies | PASS. None required | PASS. The optional PDF renderer is gated behind a maintainer decision (R-14). The fallback uses no dependency |
| G10 | Security: no vulnerable patterns (SSRF, signature bypass, unauthenticated mutation) | PASS. Spec already hardens Setup mode, polling and callbacks | PASS. See research R-9 to R-12 |
| G11 | Non-goal: the existing ownership transfer command and setting do not change | PASS | PASS. The command keeps its defaults. The new parameters default to the current behaviour |

No unjustified violations. G7 and G8 are process warnings, handled in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-offboarding-handover/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── ocs-api.md           # Authenticated OCS endpoints (plans, personal, notes, preview, connectors, settings)
│   ├── hr-connector-api.md  # Public signed HR event and poll endpoints, callback format
│   ├── events.md            # Typed events emitted for other apps, audit and activity
│   └── occ.md               # Command-line interface
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/offboarding/                         # NEW shipped app (namespace OCA\Offboarding)
├── appinfo/info.xml                      # background jobs, commands, settings, navigation-less
├── composer/                             # app autoloader (generated like other shipped apps)
├── img/app.svg, img/app-dark.svg
├── openapi.json                          # generated by build/openapi-checker.sh
├── lib/
│   ├── AppInfo/Application.php           # IBootstrap: mount provider, listeners, notifier, settings
│   ├── BackgroundJob/
│   │   ├── CutoffSchedulerJob.php        # TimedJob 5 min, TIME_SENSITIVE: finds due plans, queues ExecuteCutoffJob
│   │   ├── ExecuteCutoffJob.php          # QueuedJob: claims plan atomically, runs CutoffRunner
│   │   ├── PersonalReminderJob.php       # TimedJob hourly: 3-day personal-folder reminder
│   │   └── CallbackDeliveryJob.php       # TimedJob 1 min: sends due HR callbacks with backoff
│   ├── Command/
│   │   ├── PlanList.php                  # offboarding:plan:list
│   │   ├── PlanRetry.php                 # offboarding:plan:retry
│   │   └── ConnectorList.php             # offboarding:connector:list
│   ├── Controller/                       # OCS controllers (attributes, OpenAPI types)
│   │   ├── PlanController.php
│   │   ├── PersonalFolderController.php  # mark/unmark/list/zip (leaver only)
│   │   ├── NoteController.php
│   │   ├── PreviewController.php         # preview metadata, note lookup, opened ping
│   │   ├── ReshareController.php         # one-click "Re-share with successor"
│   │   ├── ConnectorController.php       # admin CRUD, rotate, test event, delivery log
│   │   ├── HrEventController.php         # #[PublicPage] signed events + polling
│   │   ├── ReportController.php          # report JSON and PDF
│   │   └── SettingsController.php
│   ├── Cutoff/
│   │   ├── CutoffRunner.php              # ordered, resumable step execution
│   │   ├── ICutoffStep.php
│   │   └── Step/{DisableStep,DeletePersonalStep,TransferFilesStep,TransferSharesStep,
│   │            IncomingSharesStep,RoleHandoverStep,OutOfOfficeStep,ReportStep}.php
│   ├── Db/                               # Entities + QBMappers
│   │   ├── Plan.php, PlanMapper.php
│   │   ├── PlanStep.php, PlanStepMapper.php
│   │   ├── PersonalFolder.php, PersonalFolderMapper.php
│   │   ├── PersonalTrace.php, PersonalTraceMapper.php
│   │   ├── Note.php, NoteMapper.php
│   │   ├── PreviewShare.php, PreviewShareMapper.php
│   │   ├── Connector.php, ConnectorMapper.php
│   │   └── HrEvent.php, HrEventMapper.php
│   ├── Event/                            # public typed events (contracts/events.md)
│   ├── Exception/
│   ├── Listener/                         # node rename/delete, share-create veto, user deleted,
│   │                                     # settings Accounts page script, activity/audit bridge
│   ├── Migration/Version1000Date2026121200000.php
│   ├── Notification/Notifier.php
│   ├── Activity/{Provider,Setting}.php
│   ├── Preview/
│   │   ├── HandoverMountProvider.php     # IMountProvider for successors
│   │   ├── PersonalFilterStorage.php     # storage wrapper hiding personal paths
│   │   ├── PersonalFilterCache.php       # cache wrapper filtering get/listing/search
│   │   └── TrashFilter.php               # personal filter for the "Deleted files" sub-mount
│   ├── Service/
│   │   ├── PlanPermissionService.php     # FR-006 single source of truth
│   │   ├── PlanService.php               # create/update/cancel/retry, open-plan uniqueness
│   │   ├── PersonalFolderService.php
│   │   ├── NoteService.php
│   │   ├── PreviewService.php
│   │   ├── NotificationService.php       # notifications + mail + activity
│   │   ├── AuditService.php              # CriticalActionPerformedEvent wrapper
│   │   ├── ReportService.php
│   │   ├── ConnectorService.php
│   │   ├── HrEventService.php            # signature, idempotency, matching, mapping
│   │   ├── SignatureVerifier.php
│   │   ├── CallbackService.php           # destination policy + delivery
│   │   ├── SettingsService.php
│   │   └── MetricsService.php
│   ├── Settings/{AdminSection,Admin,PersonalSection,Personal}.php  # Admin implements IDelegatedSettings
│   └── ConfigLexicon.php
├── src/                                  # Vue 3 + TypeScript
│   ├── accounts-action.ts                # registers "Start offboarding" via OCA.Settings.UserList.registerAction
│   ├── files-init.ts                     # "Mark as personal" action, notes sidebar tab, preview banner
│   ├── settings-admin.ts / settings-personal.ts
│   ├── components/ views/ services/ (api clients)  + *.spec.ts (vitest)
├── templates/                            # settings mount points, report PDF/HTML template
└── tests/
    ├── Unit/                             # services, steps, signature, callback policy, permission matrix
    ├── Integration/                      # DB mappers, preview mount filtering, cutoff end-to-end
    └── stubs/ (if needed)

apps/files/lib/Service/OwnershipTransferService.php   # CHANGED: additive optional parameters (target folder
                                                      # name, skip incoming shares). Defaults unchanged
apps/files/tests/Service/OwnershipTransferServiceTest.php  # CHANGED: tests for the new parameters
build/integration/offboarding_features/*.feature      # NEW Behat features
build/integration/features/bootstrap/OffboardingContext.php  # NEW
core/shipped.json, .gitignore, vite.config.ts         # CHANGED: register shipped app and frontend entries
```

**Structure Decision**: Build a new shipped app in `apps/offboarding`, organised like the existing bundled apps (`files_reminders`, `webhook_listeners`): `appinfo/info.xml`, `lib/` by layer (Controller, Service, Db, BackgroundJob, Command, Listener, Settings), `src/` for Vue entry points registered in the root `vite.config.ts`, and `tests/` with PHPUnit. Changes outside the app are limited to: (1) backward-compatible options on `OwnershipTransferService`; (2) app registration (`core/shipped.json`, `.gitignore`, `vite.config.ts`); (3) Behat features. The Accounts page, Files app, admin audit and settings apps integrate through their existing extension points, so their code does not change.

**Delivery slices** (each one focused PR, in this order, to satisfy G7):

1. App skeleton, migration, entities, `PlanPermissionService`, `PlanService`, plan OCS API, occ `plan:list`, notifications, audit, events (US1 part 1: plans without cutoff).
2. Personal folders, notes, ZIP, reminder (US2), with the personal-trace listeners.
3. `OwnershipTransferService` options plus the cutoff runner and all steps except role handover and incoming-share notification, plus occ `plan:retry` and the report (US1 part 2).
4. Handover preview mount, filters, preview-share rules, notes in sidebar (US3).
5. Role handover and incoming-share handling with re-share (US4, US5).
6. HR connectors, events, callbacks, polling, delivery log, occ `connector:list`, metrics (US6).

Frontend for each slice ships with that slice.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G7: total feature size about 9–11k lines | Spec covers 6 stories and 42 FRs across several subsystems | One PR would be impossible to review. Mitigated by 6 independently testable delivery slices |
| G8: multi-subsystem change without a prior ticket | The feature is product-driven (PRD v0.7, target NC 36) | Recommend a discussion ticket with maintainers before slice 1 (files/sharing/trashbin owners), especially about R-3 (preview mount) and R-14 (PDF dependency) |
| Nested "Deleted files" mount inside the preview | FR-009 requires deleted files in the preview for every client | A Files-web-only virtual view would not reach desktop, mobile and WebDAV clients |
| Additive options on `OwnershipTransferService` | Cutoff needs a fixed target folder name and must handle incoming shares in a separate step (FR-019.3/.5) | Copying the service would duplicate fragile share-restoration logic. Changing its defaults would violate the non-goal |
