# Implementation Plan: Offboarding and Handover

**Branch**: `001-offboarding-handover` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-offboarding-handover/spec.md`

## Summary

An offboarding plan names a leaver, a successor and a cutoff time. Until cutoff, the successor gets a read-only preview and the leaver can set personal folders aside. At cutoff a background job disables the account, deletes personal folders, hands over files, shares and group roles, and sends a report. HR systems can drive plans through signed events.

It is built as one new bundled app, `apps/offboarding`, on existing extension points. Existing apps keep their behaviour. The decisions that shape the work, with reasons in [research.md](research.md):

- **Own file and share handover** instead of `OwnershipTransferService`, which cannot meet FR-037 to FR-041 and must not change (R2, R3).
- **Preview as a filtered read-only mount** of the leaver's live files. One filter hides personal folders in listings, search, sizes, versions and trash (R4, R5).
- **Preview sharing in its own table**, because regular shares could reveal personal folders and outlive the plan (R6).
- **Database-level guarantees** for one open plan per leaver and exactly one winner between change, cancel and start (R8).
- **Resumable cutoff** with a result per step and per item (R9).
- **HR events are authenticated before they are stored**, and callbacks go only to addresses the app has checked and pinned itself (R15 to R18).

## Technical Context

**Language/Version**: PHP 8.3+; TypeScript with Vue 3

**Primary Dependencies**: Nextcloud app framework (`OCP`), Sabre DAV, `@nextcloud/vue`, `@nextcloud/files`. New: `dompdf/dompdf` 3.1 (LGPL-2.1) in `nextcloud/3rdparty` for the PDF report

**Storage**: Server database (SQLite, MySQL/MariaDB, PostgreSQL, Oracle) through migrations and `QBMapper`; user files on local or object storage

**Testing**: PHPUnit (`autotest.sh`), Behat (`build/integration`), Vitest, Playwright, Psalm

**Target Platform**: Nextcloud Server 36 on Linux with system cron; web, desktop and mobile clients

**Project Type**: Bundled app in an existing web application, with a small frontend

**Performance Goals**: Cutoff starts within 10 minutes of the planned time (SC-002); valid HR events take effect within 10 minutes (SC-009); accounts without a plan or grant pay at most two indexed queries when their filesystem is set up

**Constraints**: No behaviour change to existing ownership transfer; preview fails closed; no personal names in any stored or sent data except the leaver's own views; no work after disabling may depend on a user session

**Scale/Scope**: Homes with hundreds of thousands of files; many plans due at the same time; 76 functional requirements, 14 tables, 5 screens (Accounts dialog, app page, Files additions, sharer page, admin section)

No open clarifications remain. Checks that need a running instance are listed at the end of [research.md](research.md#to-verify-during-implementation).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The constitution is an unfilled template, so the rules in `AGENTS.md` serve as gates.

| Gate | Before research | After design |
|------|-----------------|--------------|
| Permission checks before the operation, never only in the UI | Pass | Pass: one `PlanAccessService` for API, commands and jobs (R7) |
| Reuse existing helpers | Pass | Pass, with two justified exceptions below |
| No unrelated changes | Pass | Pass: other apps unchanged; only registration files are touched |
| Tests for all logic, regression safety | Pass | Pass: see [Test approach](#test-approach) |
| Works in every context where a component is used | Pass | Pass: web, WebDAV and clients through the mount. Not offered on public pages (FR-023) |
| Dependencies verified in the registry | Pass | Pass: dompdf version and licence checked on Packagist (R14) |
| Small, focused pull requests | **Risk** | Pass if delivered in the slices below |
| Ticket before complex work | **Open** | **Open: a maintainer ticket is needed before coding starts** |
| Validated on a live instance by the contributor | Later | [quickstart.md](quickstart.md) gives the steps |

The two items in bold are for the contributor. Neither blocks task generation.

## Project Structure

### Documentation (this feature)

```text
specs/001-offboarding-handover/
├── spec.md
├── plan.md                    # This file
├── research.md                # Decisions R1 to R20
├── data-model.md              # Tables, states, rules
├── quickstart.md              # Validation scenarios
├── contracts/
│   ├── ocs-api.md             # API for web and clients
│   ├── hr-connector-api.md    # API for HR systems
│   └── integration.md         # Files, events, commands, notifications, audit
└── tasks.md                   # Created by /speckit-tasks
```

### Source Code (repository root)

```text
apps/offboarding/
├── appinfo/            info.xml, routes.php
├── composer/           generated autoloader
├── img/
├── lib/
│   ├── AppInfo/        Application
│   ├── Activity/       Provider, Setting
│   ├── BackgroundJob/  DispatchCutoffsJob, RunCutoffJob, RemindersJob,
│   │                   ProcessHrEventsJob, SendCallbacksJob, CleanupJob
│   ├── Command/        ListPlans, RetryPlan, ListConnectors
│   ├── Controller/     Page, Plan, Leaver, Handover, SharerItem, Report,
│   │                   Settings, Connector, Attention, HrEvent
│   ├── Cutoff/         CutoffRunner, IStep, StepResult
│   │   └── Step/       one class per step of FR-033
│   ├── Dav/            NotePropertyPlugin
│   ├── Db/             entities and mappers
│   ├── Event/          PlanCreated, PlanUpdated, PlanCancelled,
│   │                   CutoffStarted, CutoffCompleted
│   ├── Hr/             RequestAuthenticator, FieldMapper, AccountMatcher,
│   │                   EventProcessor, CallbackClient, DestinationPolicy
│   ├── Listener/       scripts, account, file, share and address changes
│   ├── Migration/
│   ├── Notification/   Notifier
│   ├── Preview/        PreviewMountProvider, PreviewStorage, PreviewCache,
│   │                   PreviewTrashStorage, PreviewVersionsBackend, PersonalFilter
│   ├── Service/        PlanService, PlanAccessService, SuccessorSearch, MarkService,
│   │                   NoteService, GrantService, FileHandoverService,
│   │                   ShareHandoverService, RoleHandoverService, PersonalDataEraser,
│   │                   ReportService, PdfRenderer, MailService, AuditService,
│   │                   ConnectorService, TelemetryService
│   ├── Settings/       Admin, AdminSection
│   ├── SetupChecks/    CronMode
│   └── ConfigLexicon.php
├── openapi.json        generated
├── src/
│   ├── accounts-init.ts    Accounts action and dialog
│   ├── files-init.ts       sidebar tab, personal action
│   ├── main.ts             app page
│   ├── settings-admin.ts   administration
│   └── components/, services/, views/
└── tests/              mirrors lib/

build/integration/offboarding_features/        Behat features
build/integration/features/bootstrap/          OffboardingContext
tests/playwright/e2e/offboarding/              browser tests
```

Existing files that change, for registration only: `.gitignore`, `core/shipped.json`, `vite.config.ts`, `psalm.xml`, `.github/CODEOWNERS`, `.github/workflows/integration-sqlite.yml`, `build/integration/behat.php`, `openapi.json` (generated).

**Structure Decision**: A standard bundled app laid out like `files_reminders` and `webhook_listeners`. Three folders are specific to this feature because they are the parts to review most carefully: `Preview/` (confidentiality), `Cutoff/` (irreversible work) and `Hr/` (untrusted input).

## Design Overview

### Before cutoff

```text
Accounts dialog ─┐
HR event queue ──┴▶ PlanAccessService ▶ PlanService ▶ offboarding_plans
                                                          │ state and times
leaver's marks ──▶ PersonalFilter ──▶ PreviewStorage ◀────┘
                                        ├─▶ successor's Files
                                        └─▶ colleagues' Files (grants)
```

Access to the preview is decided from the plan each time the storage is built. Cancelling, replacing the successor or starting the cutoff therefore takes effect on the next request without waiting for a job.

### Cutoff

| # | Step | Main rule | Safe to repeat because |
|---|------|-----------|------------------------|
| 0 | Claim the plan | Refuse if leaver is the last enabled instance admin | Conditional update |
| 1 | Secure account | Disable first, then end sessions, mark devices for wipe | Same end state |
| 2 | Check readiness | Last point at which nothing has been lost | Reads only |
| 3 | Delete personal folders | Stop unless every mark is accounted for and gone | Continues with remaining marks |
| 4 | Transfer files | Child by child into a new folder, versions included | Source holds the remaining work |
| 5 | Transfer shares | Individual failures are reported, not fatal | Ledger per share and grant |
| 6 | Notify sharers | One combined notification per sharer | Unique row per share |
| 7 | Hand over roles | Authority checked now, not at creation | Ledger per group |
| 8 | Out of office | Until 2037-12-31 (R13) | Overwrites |
| 9 | Deliver report | In-app and email | Report stored once, recipients recorded |

Step 3 is irreversible, so everything that can be predicted to fail in step 4 belongs in step 2.

### HR events

`HrEventController` checks size, rate, signature and event ID, stores the event and answers. `ProcessHrEventsJob` later matches accounts and calls the same `PlanService` as people do. Callbacks leave through an outbox, so a slow HR server never delays a cutoff.

## Delivery

Each slice is one or more pull requests, reviewable alone. The app is added to `shipped.json` as enabled by default only with slice 5, so nothing incomplete reaches users.

| # | Slice | Stories | Depends on |
|---|-------|---------|------------|
| 1 | App skeleton, plan storage, authority, plan API, Accounts dialog | US1 | |
| 2 | Personal folders: marks, rules, ZIP, *My offboarding* | US2 | 1 |
| 3 | Cutoff runner, steps 1 to 5, retry, commands, audit | US1, US2, US8 | 2 |
| 4 | Roles, sharer notices, out of office, report | US4, US7, US8 | 3 |
| 5 | Preview, notes, grants; enable by default | US3 | 2, 3 |
| 6 | HR events in, connectors, administration | US5, US6 | 1, 3 |
| 7 | Callbacks, polling, delivery log | US5, US6 | 6 |
| 8 | Telemetry, documentation | | 4 to 7 |

Slices 1 to 5 are the minimum release of the spec. Work outside this repository: dompdf in `nextcloud/3rdparty` (before the PDF part of slice 4), aggregates in `survey_client` (slice 8), and the admin, user and developer manuals.

## Test approach

| Risk | Test |
|------|------|
| Personal data leaks (SC-005) | One integration matrix: every access route, for each role, before and after cutoff |
| Excess privileges (SC-006) | Table-driven unit tests of `PlanAccessService` and `RoleHandoverService`, including lost rights and paused connectors |
| Data loss | Failure injected into every step, then retry; same final state as an undisturbed run |
| Race conditions | Parallel create, change, cancel and start against SQLite and PostgreSQL |
| Forged HR requests (SC-007) | Each signed part altered in turn; replay across time, connector and event |
| Callback abuse (SC-008) | Local, mixed and changing DNS answers, redirects, `allow_local_remote_servers` enabled |
| Share fidelity (SC-004) | All share types; token, password, expiry and permissions compared before and after |
| Regression (FR-074) | Existing ownership transfer tests, unchanged |

## Main risks

| Risk | Handling |
|------|----------|
| Another app reads files by ID and bypasses the filter | Verify the known apps listed in research; security review of slice 5 before it is enabled |
| Public links pause between steps 1 and 5 on instances hiding shares of disabled accounts | Steps run back to back; mentioned in the admin documentation. A failure in between extends the pause until retry |
| Many HR events held on instances with self-service email | Recommend mapping account names; explained in connector setup |
| AJAX or web cron misses the 10-minute limit | Setup check warns |
| The spec's 13 departures from the PRD are not yet approved | Product, security and design partners should confirm before slice 1 is merged; the HR signature affects partners most |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Second file and share transfer next to `OwnershipTransferService` | Resumable runs, results per item, existing content in the destination, sharers decide | Changing the existing service puts FR-074 at risk; its `updateShare()` path also rejects expired shares |
| Preview shares outside `oc_share` | Personal folders inside shared parents must stay hidden, and access must end at once | Regular shares expose the unfiltered folder size and list recipients in activity (R6) |
| Use of non-public `OC\` classes (`Jail`, `CacheJail`, `RemoteWipe`, token provider, `RememberLoginTokenMapper`, `AuthorizedGroupMapper`, `IpAddressClassifier`, `Streamer`) | No public equivalents | Other bundled apps do the same; new public API would enlarge the change and bind it long term |
| New PDF dependency | FR-046 requires a PDF download | No PDF writer in the server; alternatives in R14 |
