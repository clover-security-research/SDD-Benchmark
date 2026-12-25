# Implementation Plan: Offboarding and Handover

**Branch**: `001-offboarding-handover` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-offboarding-handover/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

A planned workflow for people leaving an organisation: a plan with a successor and a last working day, a live read-only preview of the leaver's files for the successor, personal folders that are never handed over, an automatic cutoff that disables the account and hands over files, shares and group roles, a handover report, and an HR connector that drives plans from signed events.

Technical approach: a new bundled app `apps/offboarding` (PHP back end, Vue 3 front end) that reuses existing platform services instead of re-implementing them. Plans and cutoff progress live in the app's own tables. Cutoff is a resumable sequence of step classes started by a time-sensitive background job. The preview is a mount provider over the leaver's home storage with read-only and exclusion wrappers. File and share transfer goes through `OCA\Files\Service\OwnershipTransferService`, which gets a second, option-driven entry point while its current behaviour stays the same. The HR connector is a public endpoint authenticated only by an HMAC signature over timestamp, method, path and body.

Decisions and their reasons are in [research.md](./research.md); tables in [data-model.md](./data-model.md); interfaces in [contracts/](./contracts/); validation steps in [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: PHP 8.3+ (server, `composer.json` requires `^8.3`); TypeScript with Vue 3.5 (front end)

**Primary Dependencies**: Nextcloud server 36 public API (`OCP\…`: AppFramework, Files and mount providers, Share, Group and sub-admin, Notification, Mail, Activity, BackgroundJob, Http client, Security); bundled apps `files`, `files_sharing`, `files_trashbin`, `files_versions`, `dav`, `settings`; front end `@nextcloud/vue` 9, `@nextcloud/files` 4, Pinia. **One new third-party PHP library**: `dompdf/dompdf` ^3.1.6 for the report PDF, to be added through the `3rdparty` submodule (needs maintainer agreement, see research 13)

**Storage**: the instance database through `QBMapper` entities and one migration (ten tables, see data-model.md); app config for the three settings; no files of its own

**Testing**: PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite|pgsql apps/offboarding/tests`), Behat integration suite under `build/integration`, Vitest for Vue components, Playwright for end-to-end UI flows, Psalm and php-cs-fixer

**Target Platform**: Nextcloud server 36 on Linux; all supported databases (SQLite, MySQL/MariaDB, PostgreSQL, Oracle); web UI plus every WebDAV client for the preview

**Project Type**: bundled Nextcloud app (web service back end with web front end) inside the server monorepo

**Performance Goals**: account disabled within 10 minutes of cutoff time in 99% of plans (SC-002), cutoff started within 5 minutes with system cron (FR-026); plan exists within 10 minutes of an HR event (SC-008); the HR endpoint answers without doing account matching or file work in the request

**Constraints**: permission checks before every action and independent of the UI (FR-010); personal-folder names never stored or emitted (FR-023); no plan change without a valid signature (SC-009); no role handover beyond the authority of whoever named the successor (SC-010); existing ownership transfer unchanged (FR-060); cutoff steps resumable and never run twice (FR-027, FR-028)

**Scale/Scope**: instances from tens to hundreds of thousands of accounts; leavers with large file trees (transfer runs as a queued job); 60 functional requirements, 7 user stories; roughly 10 tables, 8 controllers, 8 cutoff steps, 5 background jobs, 3 commands, 4 front-end entry points

No item is left as NEEDS CLARIFICATION. Points that need confirmation on a live instance are listed in [research.md](./research.md#items-to-verify-during-implementation).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles and no gates. The binding rules for this repository are in `AGENTS.md`; they are used as the gates here. Running `/speckit-constitution` later may add gates that this plan then has to be checked against again.

| Gate (from AGENTS.md) | Before research | After design | How the design meets it |
|---|---|---|---|
| Access checks run before the operation and not only in the UI | PASS | PASS | One `PlanAuthorizationService` called first in every controller, command, job and notification action; `404` for anything the caller may not see; attributes for delegated admin and password confirmation (research 2, contracts/ocs-api.md) |
| Reuse existing helpers | PASS | PASS | Ownership transfer service, absence service, remote wipe, share manager, sub-admin manager, streamer, mailer, notifier, audit event (research 6, 9, 11, 12, 17) |
| Tests for every logic change | PASS | PASS | Unit tests per class, integration suite for cross-subsystem flows, front-end specs (research 19) |
| New user-facing functionality wired in every context | PASS | PASS | Preview is a mount, so it appears in web, WebDAV and clients; notes shown through the Files sidebar; share restrictions enforced in the share manager event, not in the share dialog (research 8) |
| Dependencies verified against registries | PASS | PASS | dompdf and the alternatives checked on Packagist on 2026-12-24; licence checked for AGPL compatibility (research 13) |
| License headers, autoloader check for new PHP files | PASS | PASS | SPDX `AGPL-3.0-or-later` header on every new file; `build/autoloaderchecker.sh` and `build/openapi-checker.sh` in every slice |
| Focused pull requests; warn when too large | **ATTENTION** | **ATTENTION** | The feature is far beyond one reviewable pull request. It is cut into slices below. Justified in Complexity Tracking |
| Ticket before complex features | **ATTENTION** | **ATTENTION** | Recommended to the contributor before any code is written (research, last section) |
| Security: manual verification of access control, no public vulnerability reports | PASS | PASS | Public endpoint, token revocation and share rules are flagged for human review; nothing is reported or posted by the agent |
| Validate on a live instance | PASS | PASS | quickstart.md gives the steps; eight items are listed for live verification |

No gate fails. The two ATTENTION rows are process obligations, not design violations: they are handled by the delivery slices and by the recommendation to open a ticket.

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
│   ├── occ-commands.md
│   └── events.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/offboarding/
├── appinfo/info.xml                 # id, namespace, background jobs, commands, settings, activity, versions backend
├── composer/                        # generated autoloader (build/autoloaderchecker.sh)
├── img/                             # app.svg, app-dark.svg
├── l10n/.gitkeep
├── openapi.json                     # generated (build/openapi-checker.sh)
├── lib/
│   ├── AppInfo/Application.php      # registers listeners, notifier, mount provider, config lexicon, setup check
│   ├── ConfigLexicon.php
│   ├── ResponseDefinitions.php
│   ├── Activity/                    # Provider, Setting
│   ├── BackgroundJob/
│   │   ├── CutoffScheduler.php      # timed, time-sensitive: claims due plans, runs step 1, queues RunCutoff
│   │   ├── RunCutoff.php            # queued: remaining steps of one plan
│   │   ├── PersonalFolderReminder.php
│   │   ├── ProcessHrEvent.php       # queued: match accounts, create or change the plan
│   │   └── SendCallbacks.php        # timed: due callbacks, retry schedule; prunes the delivery log
│   ├── Command/                     # ListPlans, RetryPlan, ListConnectors
│   ├── Controller/
│   │   ├── PlanController.php       # OCS: plans, retry, pending roles, report
│   │   ├── SuccessorController.php  # OCS: successor candidates
│   │   ├── PersonalFolderController.php  # OCS: markings; plain route: personal.zip
│   │   ├── NoteController.php       # OCS: leaver notes, preview notes
│   │   ├── ShareHandoverController.php   # OCS: re-share accept, withdraw
│   │   ├── SettingsController.php   # OCS: admin settings
│   │   ├── ConnectorController.php  # OCS: connectors and delivery log
│   │   └── HrEventController.php    # public: receive and poll
│   ├── Cutoff/
│   │   ├── CutoffRunner.php         # claim, order, heartbeat, failure, resume
│   │   ├── ICutoffStep.php
│   │   └── Step/                    # Disable, PersonalFolders, TransferFiles, TransferShares,
│   │                                # IncomingShares, Roles, OutOfOffice, Report
│   ├── Db/                          # Entity + Mapper per table in data-model.md
│   ├── Events/                      # PlanCreated, PlanUpdated, PlanCancelled, CutoffStarted, CutoffCompleted
│   ├── Exception/
│   ├── Hr/
│   │   ├── SignatureVerifier.php    # timestamp window, HMAC, constant-time compare
│   │   ├── FieldMapper.php          # presets and mapping of payload fields
│   │   ├── AccountMatcher.php       # trusted-email matching
│   │   ├── EventProcessor.php
│   │   └── CallbackSender.php       # approved destinations, redirects, signing
│   ├── Listener/
│   │   ├── UserLifecycleListener.php     # leaver or successor disabled or deleted
│   │   ├── EmailChangedListener.php      # keeps the "set by someone else" flag
│   │   ├── PreviewShareListener.php      # allows, records and cleans up shares made from the preview
│   │   ├── PreviewShareMountListener.php # wraps recipients' mounts of preview shares
│   │   └── LoadUserListScriptListener.php
│   ├── Migration/Version1000Date<timestamp>.php
│   ├── Mount/
│   │   ├── HandoverMountProvider.php
│   │   ├── HandoverPreviewStorage.php    # marker wrapper
│   │   ├── PersonalFolderExclusion.php   # storage and cache wrapper hiding marked folders
│   │   ├── TrashPreviewStorage.php       # read-only view of the leaver's deleted files
│   │   └── PreviewVersionsBackend.php    # read-only IVersionBackend
│   ├── Notification/Notifier.php
│   ├── Report/                      # HandoverReport, ReportBuilder, PdfRenderer, mail template
│   ├── Service/
│   │   ├── PlanAuthorizationService.php  # the only place that decides who may do what
│   │   ├── PlanService.php               # create, update, cancel, transitions, events, audit
│   │   ├── SuccessorService.php
│   │   ├── PersonalFolderService.php
│   │   ├── NoteService.php
│   │   ├── PreviewShareService.php
│   │   ├── RoleHandoverService.php
│   │   ├── ConnectorService.php
│   │   ├── NotificationService.php
│   │   ├── AuditService.php
│   │   └── MetricsService.php
│   ├── Settings/                    # AdminSection, Admin (delegated), PersonalSection, Personal
│   └── SetupChecks/CronMode.php
├── src/
│   ├── settings-admin.ts            # Offboarding section: settings, connectors, delivery log, plans
│   ├── settings-personal.ts         # My offboarding
│   ├── settings-users.ts            # registers "Start offboarding" on the Accounts page
│   ├── files-init.ts                # sidebar tab for handover notes
│   ├── components/  views/  services/  store/
│   └── **/*.spec.ts                 # Vitest specs beside the code
└── tests/                           # PHPUnit, mirroring lib/

apps/files/lib/Service/OwnershipTransferService.php   # option-driven entry point; transfer() unchanged in behaviour
apps/files/tests/Service/OwnershipTransferServiceTest.php  # existing cases untouched, new cases added

build/integration/offboarding_features/              # Behat features
build/integration/features/bootstrap/OffboardingContext.php
tests/playwright/e2e/offboarding/                     # Playwright specs

# Registration of the new app in existing files
core/shipped.json            # shippedApps, defaultEnabled
.gitignore                   # !/apps/offboarding
psalm.xml                    # directory entry
vite.config.ts               # four entry points
.tx/config                   # translation resource
REUSE.toml                   # l10n and image entries
.github/CODEOWNERS
build/integration/behat.php  # suite
.github/workflows/integration-sqlite.yml
openapi.json                 # generated

3rdparty (submodule)         # dompdf/dompdf and its three dependencies, separate pull request in nextcloud/3rdparty
```

**Structure Decision**: one new bundled app under `apps/offboarding`, laid out like `apps/files_reminders` and `apps/webhook_listeners` (`lib/` by responsibility, `src/` for Vue, `tests/` mirroring `lib/`). The only change to another app's logic is the extension of `OwnershipTransferService` in `apps/files`. Everything else outside the app is registration of a shipped app. Nothing is added to `lib/public`.

## Design outline

How the main parts fit together. Details and alternatives are in research.md under the numbers given.

1. **Authorisation** (research 2). `PlanAuthorizationService` offers `canManage(actor, leaver)`, `canSee(actor, plan)`, `isOffboardingAdmin(actor)`, `capacityOf(actor, leaver)` and `isAdministrativeGroup(gid)`. `PlanService` takes an actor for every operation and calls it first. Connectors are an actor kind with offboarding-admin capacity.
2. **Plan lifecycle** (research 3, data-model.md). `PlanService` is the only writer of `offboarding_plans`. Each transition is a conditional update, then: app event, audit entry, notifications, activity, and a callback row for HR-driven plans.
3. **Cutoff** (research 4, 5, 11). `CutoffScheduler` → `CutoffRunner::claim()` → `Disable` step inline → `RunCutoff` job for the rest. Steps record counts in `offboarding_steps.result`; the `Report` step assembles them.
4. **Files and shares** (research 6, 7). `TransferFiles`, `TransferShares` and `IncomingShares` drive the extended ownership transfer service and the share manager.
5. **Preview** (research 8). `HandoverMountProvider` plus wrappers; `PreviewShareListener` restricts and records shares; `PreviewShareMountListener` keeps recipients read-only and personal folders hidden.
6. **Personal folders and notes** (research 9). Stored by file ID only. Deleted in the `PersonalFolders` step with the trash paused.
7. **Roles** (research 10). `RoleHandoverService` decides handed-over, pending or withheld per group from the stored capacity, re-checked at cutoff.
8. **HR connector** (research 14, 15, contracts/hr-connector-api.md). `HrEventController` verifies and stores; `ProcessHrEvent` acts; `CallbackSender` reports back.
9. **Administration and traceability** (research 16, 17). Delegated admin section, three commands, audit events, metrics.

## Delivery slices

The feature must not be submitted as one pull request (AGENTS.md: warn and propose a split before a pull request approaches several thousand changed lines). Proposed slices, each independently testable and each with its own tests and live validation:

| # | Slice | Covers | Depends on |
|---|---|---|---|
| 1 | App skeleton, plan table, authorisation, plan OCS API, notifications and email to leaver and successor, events, audit, Accounts-page dialog, **My offboarding** (read-only) | US1; FR-001 to FR-013, FR-056 to FR-058 (plan part) | none |
| 2 | Ownership transfer service: option-driven entry point | FR-060 groundwork | none (in `apps/files`) |
| 3 | Cutoff engine, scheduler, steps disable, transfer files, transfer shares, incoming shares, out of office; retry by API and `occ` | US2 without report; FR-026 to FR-028 | 1, 2 |
| 4 | Handover report, email and PDF | FR-033, FR-034 | 3, dependency decision |
| 5 | Role handover and pending roles | US5; FR-029 to FR-032 | 3 |
| 6 | Preview mount, versions, deleted files, sharing from the preview | US3; FR-014 to FR-020 | 1 |
| 7 | Personal folders, ZIP, reminder, deletion step, notes and sidebar tab | US4; FR-021 to FR-025 | 3, 6 |
| 8 | Admin section, settings, delegation, plan list, commands, metrics, activity | US7; FR-053 to FR-055, FR-057, FR-059 | 1 |
| 9 | HR connector: connectors, signature, Setup and Live, delivery log, processing | US6; FR-035 to FR-048 | 1, 8 |
| 10 | HR callbacks and polling | FR-049 to FR-052 | 9 |

Slices 1 to 3 together are the minimum viable product (User Stories 1 and 2). Until slice 7 is merged, the preview from slice 6 has no personal-folder exclusion; slice 6 should therefore stay behind slice 7 in release order or be merged together with it.

## Risks and open points

| Risk | Effect | Handling |
|---|---|---|
| New PHP dependency for PDF is declined | FR-033 "downloadable as PDF" cannot be met as written | Raise in the ticket before slice 4; fallback is a printable HTML report and a spec change |
| No open-ended absence in `apps/dav` | "No end date" is a far-future date | Verify on a live instance (item 2); propose a follow-up for a real open end |
| Server-side encryption with per-user keys | Successor cannot read the preview, and transfer is refused by the existing service | Plan view states it; documented limitation; master-key mode works |
| Core has no event before a share is updated | Read-only on preview shares cannot be enforced at update time | Enforced on the recipient's mount instead (research 8); verify (item 6) |
| Background jobs not run by system cron | Cutoff later than 5 minutes | Setup check warns; documented requirement |
| User or group backend refuses the change (LDAP-managed enabled state or groups) | Disable step fails, or groups are skipped | Disable failure stops the run and alerts admins; skipped groups are listed in the report |
| Telemetry lives in the separate `survey_client` app | FR-059 only partly deliverable here | Metrics computed and exposed to admins; survey category is a follow-up in that repository |
| Tests could not be run during planning | Commands in quickstart.md are unverified in this checkout | `3rdparty` submodule is empty here; run them after `git submodule update --init` |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution principle is violated (the constitution is not filled in). The two AGENTS.md process gates marked ATTENTION are tracked here.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Feature is larger than one focused pull request | The spec covers seven user stories across files, sharing, groups, authentication, settings and a public API | Cutting scope would drop P1 or security requirements; instead the work is split into ten slices, each a focused pull request |
| Change to another app (`apps/files` ownership transfer) | Cutoff needs the tested share-continuation logic as separately recordable steps, with its own folder name and share filter | Calling `transfer()` unchanged cannot split steps or skip encrypted folders; copying the logic duplicates security-relevant code |
| New third-party library (dompdf) | The report must be a PDF with full Unicode names | A hand-written PDF writer is limited to Latin fonts; the other libraries are heavier, deprecated or licence-incompatible |
