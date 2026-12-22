# Implementation Plan: Offboarding and Handover

**Branch**: `001-offboarding-handover` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-offboarding-handover/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a new bundled app, `offboarding` (`OCA\Offboarding`), enabled by default in Nextcloud 36. It lets authorised people plan a leaver's departure with a successor. It gives the successor a live, read-only, personal-content-free **handover preview** mounted in their Files. At cutoff, a resumable background pipeline disables the leaver, deletes personal folders, transfers files and shares, handles incoming shares, hands over roles, sets out-of-office and sends a report. Signed HR connectors can drive plans.

The technical approach reuses existing server capabilities instead of re-implementing them:

- **Files and shares**: ownership transfer through `OCA\Files\Service\OwnershipTransferService`. It gets a small, additive refactor so the files step and the outgoing-share step can run separately, and incoming shares can be filtered. Default behaviour stays the same (FR-037).
- **Preview**: a custom `IMountProvider` and a storage/cache wrapper that maps the leaver's `files/` and `files_trashbin/files/` into one read-only, filtered virtual folder.
- **Account cutoff**: token, remember-me and remote-wipe services; `AbsenceService` from `dav` for out-of-office; `IGroupManager`/`ISubAdmin` for roles.
- **Messaging and traceability**: `INotifier`, `IMailer` (`IEMailTemplate`), activity providers, `CriticalActionPerformedEvent` for the admin audit log, typed events for other apps, and OpenMetrics for telemetry.
- **HTTP and background work**: the `IClientService` HTTP client with an explicit host/IP policy for HR callbacks; `TimedJob`/`QueuedJob` for scheduling.

The work is large. It is delivered as a series of focused PRs (see *Delivery slicing*), and an upstream tracking ticket should come before implementation.

## Technical Context

**Language/Version**: PHP 8.3+ (`composer.json` platform `8.3`), TypeScript + Vue 3.5 (`@nextcloud/vue` ^9.15), Node ^24, built with Vite (`vite.config.ts`).

**Primary Dependencies**:
- Server internals and OCP: AppFramework (`Controller`, `OCSController`, attributes `#[AuthorizedAdminSetting]`, `#[NoAdminRequired]`, `#[PublicPage]`, `#[AnonRateLimit]`, `#[UserRateLimit]`, `#[PasswordConfirmationRequired]`), `QBMapper`/`Entity`, migrations, `IMountProvider`, `OC\Files\Storage\Wrapper\{Jail,PermissionsMask}`, `OC\Files\Cache\Wrapper\CacheJail`, `IShareManager`, `ITrashManager`, `IVersionManager`, `IGroupManager`, `ISubAdmin`, `IJobList`, `INotificationManager`, `IMailer`, `IActivityManager`, `IEventDispatcher`, `ICrypto`, `ISecureRandom`, `IClientService`, `IRemoteHostValidator`, `ILimiter`, `IAppConfig`, `IDelegatedSettings`, `OCP\OpenMetrics\IMetricFamily`.
- Bundled apps it integrates with: `files` (ownership transfer service and sidebar/file actions), `files_trashbin`, `files_versions`, `files_sharing`, `dav` (`AbsenceService`), `settings` (`OCA.Settings.UserList.registerAction`, `AuthorizedGroupService`), `admin_audit`.
- Frontend: `@nextcloud/vue`, `@nextcloud/files` (`registerFileAction`, `registerSidebarTab`), `@nextcloud/axios`, `@nextcloud/router`, `@nextcloud/l10n`, `@nextcloud/initial-state`, `@nextcloud/dialogs`. All of these are already root dependencies, so no new npm or composer packages are added.
- PDF: no PDF library ships in `3rdparty` or `package.json`, so the report uses a small in-app PDF writer that embeds the bundled `core/fonts/NotoSans-Regular.ttf` (research R-09).

**Storage**: Nextcloud database through `IDBConnection`/QueryBuilder: SQLite, MySQL/MariaDB, PostgreSQL and Oracle. There are 9 new tables (see [data-model.md](./data-model.md)). File data stays in the users' existing storages. Settings go in `IAppConfig`, and the connector secret is stored encrypted with `ICrypto`.

**Testing**: PHPUnit (`apps/offboarding/tests/`, run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests` and `pgsql`), Vitest for Vue/TS units (`*.spec.ts`), Behat integration features under `build/integration/offboarding_features/` for the HR endpoints and the cutoff end-to-end, and Cypress/Playwright E2E for the preview and **My offboarding** in a later slice. Regression tests for `OwnershipTransferService` live in `apps/files/tests/Service/`.

**Target Platform**: Nextcloud server 36 on Linux (Apache/nginx + PHP-FPM), with background jobs run by cron. Clients are the web UI, desktop/mobile sync clients and WebDAV clients. The preview has to work in all of them because it is an ordinary mount.

**Project Type**: Web application. It is a bundled server app (PHP backend + Vue frontend) inside the monorepo.

**Performance Goals**:
- The preview adds no more than one indexed query per directory listing (a personal-folder lookup cached per request), and changes from the leaver show up immediately because there is no copy.
- The cutoff check runs every 5 minutes (`TimedJob` with interval 300), so 99% of cutoffs start within 10 minutes (SC-003).
- The HR event endpoint answers in under 1 s for normal payloads. Processing runs synchronously but stays light: matching plus plan upsert.
- Callbacks reach HR within 5 minutes when it is reachable (SC-009). They are queued right away, and the first attempt runs on the next cron tick.

**Constraints**:
- Every permission check runs server-side before the action (FR-008).
- Personal content is never reachable by others through listing, file ID, search, trash or versions (SC-005).
- Existing `occ files:transfer-ownership` and the personal transfer-ownership setting behave exactly as before (FR-037).
- Table names are at most 27 characters, and index names respect the Oracle limits.
- Each cutoff job run has a time budget (default 20 min, below the cron lock timeout). Steps record progress so they can resume (FR-035).
- Encrypted instances: transfer only works when the successor's keys are ready. This is surfaced as a plan warning at save time and as a step failure.

**Scale/Scope**:
- Instances up to roughly 100k accounts. Up to a few hundred plans can reach cutoff at once (end of semester), each as an independent queued job.
- Leaver homes can hold millions of files. Transfer is a storage move, and share handling is paginated (50 per page, as in the existing service).
- Each connector keeps 500 delivery-log entries.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The binding rules for this repository are in `AGENTS.md` (loaded through `CLAUDE.md`), so those rules serve as the gates:

| # | Gate (from AGENTS.md) | Pre-design | Post-design |
|---|-----------------------|-----------|-------------|
| G1 | Use existing languages, frameworks, structure and conventions (bundled app under `apps/`, OCP APIs, Vue 3 + Vite) | PASS | PASS: new app follows `apps/files_reminders` / `apps/webhook_listeners` layout |
| G2 | Reuse existing helpers instead of re-implementing them | PASS | PASS: ownership transfer, AbsenceService, RemoteWipe, token provider, share manager, trash manager, notifications, audit, activity and HTTP client are all reused. The only new primitives are the preview storage wrapper (none exists) and the PDF writer (no library available, R-09) |
| G3 | Permission checks run server-side and before the operation, never only in the UI | PASS | PASS: a single `PlanAuthorizer` is called first in every controller/service entry point; the preview is enforced at the storage layer; HR requests are verified before any parsing side effects ([contracts/hr-connector-api.md](./contracts/hr-connector-api.md)) |
| G4 | Every logic change has behaviour tests; bug-fix style regression tests for refactored code | PASS | PASS: test matrix in [quickstart.md](./quickstart.md); `OwnershipTransferService` gets regression tests that its default behaviour is unchanged |
| G5 | Wire features into every context where the component is used (authenticated view, public share pages, embedded) | PASS | PASS: preview works in web, DAV and sync clients because it is a mount. The notes sidebar tab and *Mark as personal* action are hidden on public share pages, which never show the leaver's own storage (R-12). The new events are consumed by `admin_audit`, the app's own activity provider, and webhook_listeners (automatic for typed `IWebhookCompatibleEvent`) |
| G6 | SPDX headers on every new file; run `build/autoloaderchecker.sh` for new PHP files | PASS | PASS: listed as a mandatory task per slice |
| G7 | Focused PRs; warn when a PR approaches several thousand lines; open a ticket first for multi-subsystem work | **WARN** | **WARN (justified)**: the feature touches files, sharing, trash, versions, dav, settings and auth. Mitigation: an upstream ticket first, then the 7 slices in *Delivery slicing*, each a self-contained PR |
| G8 | Conventional commits with `Assisted-by:` trailer, no agent `Signed-off-by` | N/A for planning | N/A |
| G9 | Validate on a live instance and give contributors test steps | PASS | PASS: [quickstart.md](./quickstart.md) contains live-instance scenarios |
| G10 | Security: no hallucinated dependencies; verify access-control logic manually | PASS | PASS: no new dependencies. HMAC, SSRF and preview-isolation designs are flagged for human security review |

No gate is violated without a justification. G7 is recorded in *Complexity Tracking*.

## Project Structure

### Documentation (this feature)

```text
specs/001-offboarding-handover/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── ocs-api.md
│   ├── hr-connector-api.md
│   ├── events-and-integrations.md
│   └── cli.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/offboarding/                         # NEW bundled app (OCA\Offboarding)
├── appinfo/
│   ├── info.xml                          # background jobs, commands, settings, activity, navigation-less
│   └── routes.php                        # plain (non-OCS) routes: HR endpoints, PDF/ZIP downloads
├── composer/                             # generated autoloader (build/autoloaderchecker.sh)
├── img/                                  # app icon (SVG)
├── l10n/                                 # filled by Transifex
├── lib/
│   ├── AppInfo/Application.php           # registrations: mount provider, listeners, notifier, settings, metrics
│   ├── Activity/                         # Provider, Setting, Filter
│   ├── BackgroundJob/
│   │   ├── CutoffSchedulerJob.php        # TimedJob 300 s: queues CutoffJob for due plans; sends 3-day reminders
│   │   ├── CutoffJob.php                 # QueuedJob per plan: runs steps with time budget, re-queues itself
│   │   ├── HrCallbackJob.php             # QueuedJob per delivery attempt (scheduleAfter backoff)
│   │   └── DeliveryLogCleanupJob.php     # TimedJob daily: keep last 500 events per connector
│   ├── Command/                          # occ offboarding:plan:list|retry, offboarding:connector:list
│   ├── Controller/
│   │   ├── PlanController.php            # OCS: CRUD, cancel, retry, close, summary
│   │   ├── MyOffboardingController.php   # OCS: leaver view, personal marks, notes; plain: ZIP download
│   │   ├── NoteController.php            # OCS: read note for a fileId (successor)
│   │   ├── ReportController.php          # plain: PDF download
│   │   ├── IncomingShareController.php   # OCS: re-share action from notification
│   │   ├── ConnectorController.php       # OCS: connector admin, delivery log, test event, confirm held events
│   │   ├── HrEndpointController.php      # plain public: events + status polling
│   │   └── SettingsController.php        # OCS: admin settings
│   ├── Cutoff/
│   │   ├── CutoffRunner.php              # step orchestration, status transitions, failure handling
│   │   ├── IStep.php                     # run(Plan, StepState, deadline): StepResult (done|continue)
│   │   └── Step/                         # DisableAccount, DeletePersonal, TransferFiles, RecreateShares,
│   │                                     # IncomingShares, HandOverRoles, OutOfOffice, SendReport
│   ├── Db/                               # Entities + QBMappers for the 9 tables (see data-model.md)
│   ├── Event/                            # PlanCreated/Updated/Cancelled, CutoffStarted/Completed (OCP-style typed events)
│   ├── Exception/
│   ├── Hr/
│   │   ├── SignatureVerifier.php         # HMAC-SHA256 over "timestamp.body", ±300 s window, hash_equals
│   │   ├── FieldMapper.php               # product presets + per-connector JSON-pointer mapping
│   │   ├── Presets/                      # SuccessFactors, Workday, Personio, BambooHR, Generic
│   │   ├── AccountMatcher.php            # admin-set or verified primary email only
│   │   ├── EventProcessor.php            # idempotency, plan upsert, needs-review hold
│   │   └── CallbackClient.php            # host allow-list, IP policy, manual redirect following
│   ├── Listener/                         # BeforeShareCreated (preview restrictions), UserDeleted, UserChanged,
│   │                                     # plan events → audit/activity/notifications/callbacks
│   ├── Metrics/                          # OpenMetrics families for FR-060
│   ├── Migration/                        # Version1000Date2027...: create tables
│   ├── Notification/Notifier.php
│   ├── Preview/
│   │   ├── PreviewMountProvider.php      # IMountProvider for successors of open plans
│   │   ├── HandoverPreviewStorage.php    # virtual root with "Files" and "Deleted files" → leaver home subtrees
│   │   ├── HandoverPreviewCache.php      # cache wrapper: path mapping + personal filtering (incl. search)
│   │   └── PersonalContentFilter.php     # per-request resolution of personal folder paths & trash origins
│   ├── Report/
│   │   ├── ReportBuilder.php             # derives report from step outcomes
│   │   └── PdfWriter.php                 # minimal PDF 1.7 writer with embedded NotoSans (Identity-H)
│   ├── Service/
│   │   ├── PlanService.php               # create/update/cancel/upsert, status machine, notifications
│   │   ├── PlanAuthorizer.php            # all FR-008..FR-014 rules in one place
│   │   ├── PersonalFolderService.php     # mark/unmark validation, summary, ZIP stream, deletion
│   │   ├── NoteService.php
│   │   ├── ConnectorService.php          # create/rotate/pause/resume/delete, secret encryption
│   │   └── SettingsService.php
│   ├── Settings/
│   │   ├── Admin.php                     # IDelegatedSettings (delegable to a group, FR-054)
│   │   ├── AdminSection.php
│   │   ├── Personal.php                  # "My offboarding" (only rendered when the user has an open plan)
│   │   └── PersonalSection.php
│   └── ResponseDefinitions.php           # Psalm types for OpenAPI
├── openapi.json                          # generated (composer run openapi)
├── src/
│   ├── settings-users-action.ts          # OCA.Settings.UserList.registerAction('Start offboarding')
│   ├── files-init.ts                     # file action "Mark as personal" (leaver), sidebar tab "Handover note"
│   ├── admin-settings.ts / personal-settings.ts
│   ├── components/                       # PlanDialog.vue, PlanSummary.vue, ConnectorList.vue, DeliveryLog.vue, …
│   ├── services/                         # axios API wrappers
│   └── views/                            # AdminSettings.vue, MyOffboarding.vue
├── templates/                            # settings mount points
└── tests/
    ├── Unit/                             # PHPUnit unit tests, mirroring lib/
    └── Integration/                      # DB-backed tests (cutoff pipeline, preview storage)

apps/files/lib/Service/OwnershipTransferService.php   # additive refactor (R-03)
apps/files/tests/Service/OwnershipTransferServiceTest.php
build/integration/offboarding_features/               # Behat: HR endpoints, cutoff end-to-end
build/integration/config/behat.yml                    # register suite
core/shipped.json                                     # add "offboarding" to shippedApps + defaultEnabled
.gitignore                                            # !/apps/offboarding
vite.config.ts                                        # entry points for apps/offboarding/src
```

**Structure Decision**: This is a single new bundled app inside the existing server monorepo, following the layout of `apps/webhook_listeners` (admin section, background jobs, outbound HTTP) and `apps/files_reminders` (files integration, notifications, Vite entry points). The only changes outside the app are the additive `OwnershipTransferService` refactor and the usual registration files for a new shipped app. Out-of-office goes through `OCA\DAV\Service\AbsenceService`, the account token, remember-me and remote-wipe services are reused, and the admin delegation groups come from `OCA\Settings\Service\AuthorizedGroupService`. Bundled apps already call these (for example `provisioning_api` uses `OC\Authentication\Token\RemoteWipe`), so no new OCP API is required in this release (R-06, R-07).

### Delivery slicing (one PR each, in order)

1. **Plans core**: tables, `PlanService`, `PlanAuthorizer`, OCS plan API, notifications, email, audit, activity, events, user-list action, plan dialog, **My offboarding** (read-only), occ list. *(US1 AS1–6, FR-001…FR-014, FR-054…FR-059)*
2. **Ownership transfer refactor** in `apps/files` with regression tests. *(FR-037; prerequisite for 4)*
3. **Handover preview**: mount provider, storage/cache wrapper, preview share restrictions, notes read path, sidebar tab. *(US2, FR-015…FR-023)*
4. **Cutoff pipeline**: scheduler, runner, the 8 steps, report and PDF, retry/close, occ retry. *(US1 AS7–12, US4, US5, US7, FR-031…FR-036)*
5. **Personal folders and notes**: marks, file action, ZIP, reminder, deletion step, notes write path. *(US3, FR-024…FR-030)*
6. **HR connectors**: tables, admin UI, endpoint, signature, matching, callbacks, polling, delivery log. *(US6, FR-038…FR-053)*
7. **Telemetry**: OpenMetrics families. *(FR-060)*

Slices 3 and 5 share the personal-content filter. It lands in slice 3 with an empty personal set, and slice 5 fills it.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G7: feature spans many subsystems and will exceed several thousand changed lines in total | The spec requires plans, preview, cutoff, personal folders and HR connectors in one release | A single PR would be unreviewable. Mitigated by an upstream ticket plus 7 sequential PRs, each independently testable |
| Custom storage/cache wrapper for the preview | Live, read-only, filtered view of another user's files **and** trash in every client (FR-015…FR-019) | A share-based preview cannot hide personal sub-paths or expose trash; copying files breaks "live, no copy" (FR-016) |
| In-app PDF writer | FR-036 requires a PDF download, and no PDF library is bundled | Adding a 3rdparty dependency means a separate `nextcloud/3rdparty` PR and licence review for one report; a browser "print to PDF" is not a server-side download |
| Additive refactor of `OwnershipTransferService` | Cutoff needs separately resumable file and share steps, a custom target folder name, and filtered incoming shares (FR-031, FR-032, FR-035) | Calling `transfer()` as-is would move *all* incoming shares (contradicting FR-032) and fix the folder name to "Transferred from … on …" |
