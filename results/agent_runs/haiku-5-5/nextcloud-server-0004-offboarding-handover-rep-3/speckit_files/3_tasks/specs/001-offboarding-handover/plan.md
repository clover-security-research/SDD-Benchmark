# Implementation Plan: Offboarding and Handover

**Branch**: `001-offboarding-handover` (spec directory name; no git branch was created by the planning step) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-offboarding-handover/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a bundled app, `offboarding`, that turns a leaver's departure into a planned, visible workflow. A plan names a leaver, a successor and a last working day. Until cutoff, the successor sees a read-only "Handover from <leaver>" folder, and the leaver marks private folders and notes. At cutoff, a background job runs eight recorded, retryable steps: disable the account, delete personal folders, move files, re-create shares, handle incoming shares, hand over group roles, set out-of-office, and send the report.

The technical approach reuses existing Nextcloud 36 subsystems rather than rebuilding them:

- Ownership transfer: `OCA\Files\Service\OwnershipTransferService`, extended with an optional target folder name.
- Out-of-office: `OCA\DAV\Service\AbsenceService`.
- Session and device wipe: the token provider (`OC\Authentication\Token\IProvider`) and `IWipeableToken`.
- Audit: `CriticalActionPerformedEvent`, which `admin_audit` consumes.
- Preview: an `IMountProvider` that wraps the leaver's home in a read-only, personal-folder-filtering storage.

Decisions behind this approach are recorded in [research.md](research.md).

## Technical Context

**Language/Version**: PHP 8.3+ (`composer.json` requires `^8.3`) for the backend; TypeScript with Vue 3 for the frontend.

**Primary Dependencies**: Nextcloud app framework (`OCP\AppFramework`, controllers, `ORM` attributes, `SimpleMigrationStep`); `@nextcloud/vue` ^9.15, `@nextcloud/router`, `@nextcloud/files` ^4.1.1 for the Vue UI (as in `apps/files_versions`). For the handover report PDF, `dompdf/dompdf` (LGPL-2.1-or-later per Packagist metadata). It is not in the repository yet and must be confirmed by the contributor before it is added (see research.md, R-09).

**Storage**: Nextcloud database, new tables prefixed `offboarding_` (see [data-model.md](data-model.md)). The leaver's files stay in the existing filecache; no new file storage. The HR connector shared secret is stored encrypted with `OCP\Security\ICrypto`.

**Testing**: PHPUnit through `NOCOVERAGE=0 ./autotest.sh <sqlite|pgsql> apps/offboarding` for backend unit and integration tests. Vitest (`npm run test`) for the Vue sidebar and settings components. Live validation on a running instance per [quickstart.md](quickstart.md).

**Target Platform**: Nextcloud 36 server (Linux, PHP-FPM or Apache), with web, desktop and mobile WebDAV clients as consumers of the preview folder.

**Project Type**: Bundled Nextcloud app (server backend, HTTP API, background jobs, CLI commands, admin and personal settings, a Files sidebar tab).

**Performance Goals**: The cutoff job must complete the steps for a typical leaver (fewer than 10,000 files, fewer than 500 shares) within the 5-minute job interval (SC-002). The preview must appear within one minute of plan save (SC-003). An HR event must be visible within one minute (SC-007). Callbacks are attempted within one minute of a status change, except when a retry is due (FR-049).

**Constraints**:
- Cutoff steps must be idempotent. A retry starts at the failed step and must not repeat completed steps (FR-022).
- Plan state changes must be atomic against concurrent cutoff runs, so the cutoff job never runs the same plan twice.
- No personal folder name or content is exposed outside the leaver (FR-019). This applies to activity, report, telemetry and API responses.
- The successor preview is read-only and allows user and group shares only (FR-013).
- HR signature verification uses `hash_equals` and a five-minute timestamp window (FR-041).
- Callbacks to local addresses are permitted (FR-048). Callback URLs are honoured only for signed events.
- Each permission check runs in the service layer before the operation, not only in the UI (AGENTS.md).

**Scale/Scope**: Up to a few hundred open plans per instance at once. Up to 50 HR connectors per instance. Delivery log of 500 events per connector (FR-051). Callback retry outbox bounded by 24 hours per callback.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it has placeholder principles (`[PRINCIPLE_1_NAME]` and so on) and no ratified rules. No constitutional gate can be evaluated, so this check applies the binding repository rules from `AGENTS.md` instead. The rules that apply are listed below, with the plan's response to each.

| Rule (AGENTS.md / contribution policy) | Plan response | Status |
|---|---|---|
| Every logic change has tests that fail without it | Unit tests per service, plus integration tests for cutoff steps (see Project Structure) | PASS (planned) |
| SPDX header on every new file | All new PHP, TS and XML files carry the AGPL-3.0-or-later header | PASS (planned) |
| Run `build/autoloaderchecker.sh` when adding PHP files | Listed in quickstart.md and the implementation phase | PASS (planned) |
| Permission checks before the operation, in the service layer | `PlanPermissionService` is called from every plan-changing service method (research R-05) | PASS (planned) |
| Wire user-facing features into every context | Files (WebDAV, web, desktop, mobile) through the mount; Files sidebar tab; admin and personal settings. Decision: the spec defines no public-share page or Smart Picker or reference-widget surface, so none is planned. The contributor should confirm this before PR 2 | PASS with note |
| Validate runtime behaviour on a live instance | quickstart.md gives the steps the contributor runs | PASS (planned) |
| Warn if the PR is large; suggest a split before opening | Split proposed below (Phased PR plan) | FLAGGED: see below |
| Recommend a ticket before complex implementation | Multi-subsystem feature with architectural decisions; recommend an issue for maintainer alignment first | FLAGGED: see below |
| Dependencies verified against registries | `dompdf/dompdf` verified on Packagist metadata (LGPL-2.1-or-later). The contributor confirms it before adding it | FLAGGED: needs confirmation |
| No `Signed-off-by` from the agent; `Assisted-by` on commits | Left to the contributor and the commit workflow | PASS (planned) |

**Flags, not violations**:

- **Size**: The full feature is many thousands of lines. It must not ship as one PR. See Phased PR plan.
- **Ticket first**: The feature touches the files, shares, user, group, absence, notification, audit and HR subsystems and makes architectural choices (new app, cross-app service reuse, mount-based preview). Open a discussion ticket before implementation. Do not open it without the contributor's go-ahead.
- **Contract change**: FR-041 changes the partner-facing signature scheme (timestamp covered by the HMAC). The spec already requires partner confirmation before the design review. This is a blocker for the HR connector phase, not for the others.

**Post-design re-check**: Repeated after Phase 1. The design adds no unjustified complexity. Complexity that exceeds existing patterns is listed in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-offboarding-handover/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan command output)
├── research.md              # Phase 0 output (decisions R-01 to R-12)
├── data-model.md            # Phase 1 output (tables, entities, state machine)
├── quickstart.md            # Phase 1 output (live validation guide)
├── contracts/
│   ├── hr-connector-api.md  # HR event endpoint, status endpoint, callback payload
│   └── occ-commands.md      # occ commands for plans, connectors, retry
├── checklists/
│   └── requirements.md
└── tasks.md                 # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

The feature lives in one new bundled app. Existing apps are reused through their public or documented service interfaces; the only change to an existing app is the small extension to `OwnershipTransferService` described in research R-02.

```text
apps/offboarding/
├── appinfo/
│   ├── info.xml                        # id offboarding, namespace Offboarding, min-version 36
│   └── routes.php                      # HR event, status, plan, connector, personal folder routes
├── composer/                           # generated by composer dump-autoload (app autoload)
├── composer.json                       # dompdf/dompdf (pending confirmation, R-09)
├── img/                                # app icon (SVG)
├── l10n/
├── lib/
│   ├── AppInfo/
│   │   └── Application.php             # IBootstrap: services, listeners, notifier, mount provider, jobs
│   ├── BackgroundJob/
│   │   ├── CutoffRunnerJob.php         # TimedJob, every 5 minutes: runs due plans
│   │   ├── CallbackDispatcherJob.php   # TimedJob, every minute: sends due callbacks
│   │   └── ReminderJob.php             # TimedJob, daily: 3-day personal-archive reminder
│   ├── Command/
│   │   ├── ListPlans.php               # occ offboarding:plan:list
│   │   ├── RetryPlan.php               # occ offboarding:plan:retry
│   │   └── ListConnectors.php          # occ offboarding:connector:list
│   ├── Controller/
│   │   ├── PlanController.php          # plan CRUD and leaver/successor views (OCS and AppFramework)
│   │   ├── PersonalFolderController.php # mark, unmark, archive download
│   │   ├── NoteController.php          # handover note read and write
│   │   ├── HrEventController.php       # public: POST event, GET status (signature-authenticated)
│   │   └── ConnectorController.php     # admin: connector CRUD, pause, rotate, test event, delivery log
│   ├── Db/                             # entities and mappers per data-model.md
│   ├── Exception/                      # PlanRefusedException, CutoffStepException, EventRejectedException
│   ├── Listener/
│   │   └── BeforeShareCreatedListener.php  # refuses public links from preview nodes (R-04)
│   ├── Migration/
│   │   └── Version1000Date20261224000000.php  # creates offboarding_* tables
│   ├── Model/                          # value objects: PlanStatus, CutoffStep, ConnectorState, EventType
│   ├── Mount/
│   │   ├── HandoverMountProvider.php   # IMountProvider: "Handover from <leaver>" for successors
│   │   └── PersonalFilterWrapper.php   # storage wrapper hiding personal folders and their trash/versions
│   ├── Notification/
│   │   └── Notifier.php                # in-app notifications: plan, cutoff, re-share, report
│   ├── Service/
│   │   ├── PlanService.php             # plan save, update, cancel; open-plan uniqueness; validation
│   │   ├── PlanPermissionService.php   # who may start, edit, cancel, view, retry, confirm (R-05)
│   │   ├── CutoffService.php           # ordered step runner, state recording, retry from failed step
│   │   ├── Step/                       # one class per step: Disable, DeletePersonal, TransferFiles,
│   │   │                               #   TransferShares, IncomingShares, Roles, OutOfOffice, Report
│   │   ├── PersonalFolderService.php   # mark, unmark, archive; no names leave the service
│   │   ├── NoteService.php
│   │   ├── HrEventService.php          # store, dedupe, match, apply create/update/cancel
│   │   ├── ConnectorService.php        # create (secret once), pause, delete, rotate, state transitions
│   │   ├── SignatureVerifier.php       # HMAC-SHA256 over timestamp and body, hash_equals, 5-minute window
│   │   ├── CallbackService.php         # enqueue, send, retry schedule, delivery log
│   │   ├── ReportService.php           # counts, sizes, dropped shares; HTML and PDF rendering
│   │   └── AuditService.php            # wraps CriticalActionPerformedEvent dispatch
│   └── Settings/
│       ├── Admin.php                   # IDelegatedSettings: Offboarding section
│       ├── Personal.php                # leaver's plan, personal folders, archive download
│       └── Section.php                 # IIconSection
├── src/
│   ├── admin/                          # connector list, delivery log, settings form
│   ├── personal/                       # leaver personal-folder controls
│   ├── sidebar/                        # handover note tab for the Files sidebar
│   └── main.ts
├── tests/
│   ├── Unit/                           # service, permission, signature, retry-schedule, mount filter tests
│   └── Integration/                    # cutoff step ordering, idempotency, retry, share carry-over
└── openapi.json                        # generated when routes are documented

apps/files/lib/Service/OwnershipTransferService.php   # R-02: optional target folder name
apps/files/tests/Service/OwnershipTransferServiceTest.php # regression test for the new parameter
```

**Structure Decision**: One new bundled app `apps/offboarding`, following the layout of `apps/files_reminders` and `apps/webhook_listeners` (appinfo, lib with AppInfo/Application.php, controllers, services, migrations, src for Vue, tests). The app is kept out of core (`lib/private`) because it is feature-scoped and depends on several apps (`files`, `dav`, `admin_audit`), which core code should not depend on. The only change to an existing app is the optional target-folder parameter on `OwnershipTransferService` (R-02).

## Phased PR plan

The feature is too large for one pull request. Each phase is a focused PR that can be reviewed and tested alone. Each PR gets its own tests and live validation.

1. **Foundation**: app skeleton, migration, entities and mappers, `PlanService`, `PlanPermissionService`, plan REST and occ list, audit events, notifications for plan save and change, the leaver's personal settings view. No cutoff yet.
2. **Preview**: `HandoverMountProvider`, `PersonalFilterWrapper`, `BeforeShareCreatedListener`, Files sidebar notes (`src/sidebar`). Depends on PR 1.
3. **Cutoff engine and file, share and role steps**: `CutoffService`, the step classes, the `OwnershipTransferService` extension, the report without PDF, the cutoff TimedJob, retry command. Depends on PR 1. Includes the disable step with session and wipe handling.
4. **Personal folders and archive, out-of-office, handover report PDF**: `PersonalFolderService`, archive, reminder job, `AbsenceService` call, PDF rendering. The `dompdf` dependency is added only after the contributor confirms it. Depends on PR 3.
5. **HR connector (Setup, Live, Paused) and callback outbox**: `ConnectorService`, `HrEventController`, `SignatureVerifier`, `CallbackService`, status endpoint, admin connector UI and delivery log. Blocked on design-partner confirmation of FR-041, but Setup-mode event processing can proceed without that confirmation. Depends on PR 1 and PR 3.
6. **Administration polish and telemetry**: the Offboarding admin section with delegation, the CLI completion, and the telemetry hook for FR-055 (see R-11, which is a blocker for this PR). Depends on PRs 1 to 5.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

The Constitution Check has no unjustified violations. The following deviations from the simplest possible design are deliberate:

| Complexity | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| A new mount-provider storage wrapper for the preview (`PersonalFilterWrapper`) | Personal folders must be hidden in the preview, including their trash and versions (FR-016), and the preview must be live without a sync job (FR-012) | Copying files into a preview folder breaks FR-012 and duplicates data; the existing `PermissionsMask` alone cannot hide arbitrary folders |
| An outbox table and retry job for callbacks (FR-049) | Retries at 1, 5, 15 minutes and then hourly for 24 hours must survive restarts | An in-memory retry loses the schedule; a `QueuedJob` per retry is harder to inspect and cancel than a row in a table |
| A per-plan step table for cutoff | FR-022 and FR-031 require each step, its outcome and its failure to be recorded, and retry must resume at the failed step | A single status column cannot tell which steps completed |
| Reusing `OwnershipTransferService` from another app | It already handles encryption, external storage and cross-user moves, which are not safe to reimplement | A new move implementation would duplicate its edge-case handling |
