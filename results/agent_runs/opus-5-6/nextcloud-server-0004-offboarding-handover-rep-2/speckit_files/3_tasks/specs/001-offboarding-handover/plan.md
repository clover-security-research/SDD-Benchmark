# Implementation Plan: Offboarding and Handover

**Branch**: `001-offboarding-handover` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-offboarding-handover/spec.md`

## Summary

People leaving an organisation get a planned handover. A manager or an HR system names a successor and a last working day. The leaver sets personal folders aside, the successor previews the rest read-only, and at cutoff the account is locked and files, shares and permitted roles pass on, followed by a report.

This is built as a new bundled app, `apps/offboarding`, with small changes to existing apps. Main design choices ([research.md](./research.md) has the reasons):

- **Cutoff is a resumable eight-step run.** Each step and item is recorded, so a retry continues where it stopped. All due accounts are locked before any files move.
- **The preview is its own read-only mount**, filtered for personal folders, with its own root identity so other apps do not send the successor file names from it. Helpers get the same filtered mount, not a normal share.
- **File transfer extends the existing `OwnershipTransferService`** with operations that move into a new folder and report each share. Current callers are unaffected.
- **Roles pass on only if the person who chose the successor could grant them.**
- **HR messages need a valid signature in every state**, and callbacks go only to approved, address-checked destinations.

## Technical Context

**Language/Version**: PHP 8.3 to 8.6 (`composer.json`, `lib/versioncheck.php`); TypeScript with Vue 3.5, Node 24

**Primary Dependencies**: Nextcloud `OCP` APIs and app framework; `files`, `files_sharing`, `files_trashbin`, `files_versions`, `dav`; `@nextcloud/vue` 9, `@nextcloud/files` 4, Pinia, Vite. One new library: `dompdf/dompdf` for the PDF report, through `nextcloud/3rdparty`

**Storage**: Nextcloud database (SQLite, MySQL/MariaDB, PostgreSQL, Oracle) with 13 new tables; files stay in the users' home storages (local or object store)

**Testing**: PHPUnit via `NOCOVERAGE=0 ./autotest.sh <sqlite|pgsql> <path>`, Behat in `build/integration`, Vitest, Playwright, Psalm, `build/openapi-checker.sh`

**Target Platform**: Nextcloud Server 36, with system cron or webcron

**Project Type**: Bundled Nextcloud app (PHP back end, Vue front end) in the server monorepo

**Performance Goals**: Cutoff starts within 10 minutes; 99% of leavers locked out within 15 minutes; 95% of valid HR events applied within 10 minutes; 100,000 files and 1,000 shares handed over without intervention

**Constraints**: No personal name or content disclosed by the feature; existing ownership transfer unchanged; background steps must survive interruption; the mount provider runs on file requests of all users, so for people without a plan it may cost at most one indexed or cached lookup

**Scale/Scope**: 88 functional requirements, 7 user stories, about 45 API operations, 3 commands, 1 app page, 1 admin section, Files and Accounts integration

No open clarifications remain. The spec's decisions D1 to D14 still await confirmation by Product and Engineering.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template and sets no rules. The gates below come from the repository's binding `AGENTS.md`.

| Gate | Before research | After design |
|---|---|---|
| Permission checks before the operation, never only in the interface | Pass | Pass: `PlanAccessService` is used by every route, job, command and mount |
| Reuse existing helpers | Pass | Pass: ownership transfer, absence, audit, trash, user-list actions. Exceptions under Complexity Tracking |
| Tests for every logic change; live validation | Pass | Pass: planned per work package; [quickstart.md](./quickstart.md) has the live scenarios |
| Works in every context of an affected component | Pass | Pass: research R20 names contexts, including those deliberately left out |
| Dependencies verified in their registry | Pass | Pass: `dompdf/dompdf` 3.1.6 checked on Packagist |
| One concern per pull request; warn if large | **At risk** | Pass with the split under [Delivery](#delivery) |
| Discuss complex changes in a ticket first | **Open** | **Open: the contributor should open a ticket before implementation**, including D1 to D14 |
| SPDX headers, autoloader check, `Assisted-by` trailer, no agent sign-off | Pass | Pass: part of every work package |

No gate is violated. The open ticket is a step for the contributor; agents do not open issues on their own.

## Project Structure

### Documentation (this feature)

```text
specs/001-offboarding-handover/
├── spec.md
├── plan.md                    # This file
├── research.md                # Decisions R1 to R21
├── data-model.md              # Tables, states, validation
├── quickstart.md              # Validation scenarios
├── contracts/
│   ├── ocs-api.md             # Web and programmatic API
│   ├── hr-connector-api.md    # Events, polling, callbacks
│   ├── files-preview.md       # Mounts and WebDAV
│   └── occ-events-audit.md    # Commands, events, audit, notifications
├── checklists/requirements.md
└── tasks.md                   # Created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/offboarding/
├── appinfo/info.xml
├── composer/                    # generated autoloader
├── img/
├── openapi.json                 # generated
├── lib/
│   ├── AppInfo/Application.php
│   ├── Activity/                # provider, filter, setting
│   ├── BackgroundJob/           # DispatchDuePlans, RunCutoff, OpenPreviews, SendReminders,
│   │                            # CheckOpenPlans, ProcessHrEvents, SendCallbacks, Cleanup
│   ├── Command/                 # ListPlans, RetryPlan, ListConnectors
│   ├── ConfigLexicon.php
│   ├── Controller/              # Page, Plan, Leaver, Preview, Helper, Report, Reshare,
│   │                            # Settings, Connector, HrEvent
│   ├── Cutoff/                  # CutoffRunner, ICutoffStep, StepResult
│   │   └── Step/                # one class per step
│   ├── Dav/                     # properties for the leaver's folders
│   ├── Db/                      # entities and mappers
│   ├── Events/
│   ├── Exception/
│   ├── Hr/                      # SignatureVerifier, EventIntake, PayloadMapper, AccountMatcher,
│   │                            # EventProcessor, DestinationPolicy, CallbackClient
│   ├── Listener/
│   ├── Migration/
│   ├── Notification/Notifier.php
│   ├── Preview/                 # MountProviders, HandoverMount, HandoverStorage,
│   │                            # HandoverCache, PersonalFilter
│   ├── Report/                  # ReportBuilder, PdfRenderer
│   ├── ResponseDefinitions.php
│   ├── Service/                 # AccountPrivilege, PlanAccess, Plan, PersonalFolder, Note,
│   │                            # Helper, RoleHandover, ReshareOffer, Mail, Audit, Telemetry
│   ├── Settings/                # Admin (delegated), AdminSection
│   └── SetupChecks/             # cron mode, notifications app
├── src/
│   ├── accounts-action.ts       # Accounts page
│   ├── files-init.ts            # file actions
│   ├── files-sidebar.ts
│   ├── main.ts                  # app page
│   ├── settings-admin.ts
│   ├── components/  services/  store/  views/
├── templates/
└── tests/                       # PHPUnit; *.spec.ts lie beside their sources

build/integration/offboarding_features/
build/integration/features/bootstrap/OffboardingContext.php
tests/playwright/e2e/offboarding/
```

**Changes to existing files**

| File | Change |
|---|---|
| `apps/files/lib/Service/OwnershipTransferService.php` | New public operations with typed results; `transfer()` unchanged (R6, R7) |
| `apps/dav/lib/Service/AbsenceService.php` | No "end" job for dates outside the job table's range (R13) |
| `lib/private/Log/Audit/PathRedaction.php` (new), `apps/admin_audit/lib/Actions/Action.php` | Redact paths while personal folders are deleted (R10) |
| `core/shipped.json`, `.gitignore`, `psalm.xml`, `vite.config.ts`, `.tx/config`, `REUSE.toml`, `.github/CODEOWNERS`, `build/integration/behat.php`, integration workflows, `openapi.json`, `dist/` | Register or build the app |
| `3rdparty` | Submodule update for `dompdf` (R18) |

**Structure Decision**: One new bundled app following `files_reminders` and `webhook_listeners`. Files, Accounts and settings are extended through their existing extension points.

## Design by area

### Permissions (FR-001 to FR-008)

- `AccountPrivilegeService` answers who is an instance admin, delegated admin or offboarding admin, and which groups are privileged. For targets and for stored choosers it does not depend on the current request's address (R2).
- `PlanAccessService` offers `canManage`, `canView`, `canRetry`, `canReadReport`, `canGrantRole`. Everything starts with "is the caller the leaver?".
- A plan for an instance admin is not executed until another instance admin confirms. At cutoff the last-enabled-admin check runs under a lock, so that two admins cannot be closed at the same moment.

### Plan changes (FR-009 to FR-018)

- `PlanService` is the only writer. It performs the conditional update, then sends events, audit entries and notifications.
- The Accounts page, the API and the HR processor all use it, so the rules are the same everywhere.
- `CheckOpenPlans` refreshes warnings daily and when a successor is disabled or deleted.

### Personal folders and preview (FR-019 to FR-035)

- `PersonalFilter` is the single place that decides whether an item is personal. The mount, helpers, versions, deleted items, notes and the purge all use it.
- When it cannot decide, the item stays hidden.
- The "open" state is computed per request from the plan.

### Cutoff (FR-036 to FR-055)

| Step | Reuses | Safe to repeat because |
|---|---|---|
| 1 `disable` | `IUser::setEnabled`, token provider | setting and deleting are repeatable; wipe tokens are kept |
| 2 `delete_personal` | trash manager, home storage | marks are removed last |
| 3 `transfer_files` | extended ownership transfer | recorded per top-level item; target folder fixed in advance |
| 4 `outgoing_shares` | same service | recorded per share before files move |
| 5 `incoming_shares` | share manager, notifications | one offer per share; no share is changed |
| 6 `roles` | group and sub-admin managers | current membership is checked first |
| 7 `out_of_office` | `AbsenceService` | overwrites |
| 8 `report` | stored results | sending recorded per recipient |

- The runner re-reads the plan and checks its claim before each step.
- Files move in step 3 and shares follow in step 4, so links are briefly unavailable. The report and admin documentation mention this.
- Helper shares become normal shares in step 4.

### HR connector (FR-062 to FR-082)

- `HrEventController` only checks size, signature, timestamp, state and duplicates, and stores the event. All effects happen in `ProcessHrEvents`.
- `EventProcessor` calls `PlanService` with the connector as actor. It has no route of its own to the plan table.
- `CallbackClient` is the only code that contacts an HR system. `DestinationPolicy` decides per hop and per address.

### Report and administration (FR-056 to FR-061, FR-083 to FR-088)

- The web page and PDF use the same `ReportBuilder` output, so they cannot differ.
- Settings and connectors use dedicated endpoints with their own checks. The general configuration API is not opened for them.

## Delivery

The feature is far beyond one reviewable pull request. Proposed order, each with its tests:

| # | Pull request | Stories | Depends on |
|---|---|---|---|
| 1 | `files`: separate transfer operations | US1 | |
| 2 | `dav`: absence without practical end | US1 | |
| 3 | Path redaction in `admin_audit` | US2 | |
| 4 | App skeleton, tables, permissions, plan service and API, off by default | US1 | |
| 5 | Personal folders: marks, review, deletion tracking, purge, ZIP | US2 | 3, 4 |
| 6 | Cutoff runner, steps 1 to 5 and 7, basic result page, commands | US1, US4 | 1, 2, 4, 5 |
| 7 | Accounts dialog, plan list, *My offboarding* | US1, US2 | 4, 5, 6 |
| 8 | Preview mount, notes, deleted items, versions, helpers | US3 | 5, 6 |
| 9 | Roles and re-share offers | US4 | 6 |
| 10 | HR intake, connectors, matching | US5 | 4, 6 |
| 11 | HR callbacks and polling | US5 | 10 |
| 12 | Report, PDF, activity, telemetry | US6 | 6; `3rdparty` update |
| 13 | Administration section, delegation, documentation; enable by default | US7 | all |

- Minimum useful version: 1 to 7. Personal folders come before cutoff on purpose: files must never be handed over without them.
- The app is added to `defaultEnabled` only in the last pull request.
- The settings of FR-083 use their defaults until 13; HR administration needs its connector page in 10.

## Test Strategy

| Topic | Level | Must show |
|---|---|---|
| Permission matrix (all roles × all actions, also outside `allowed_admin_ranges`) | PHPUnit | FR-001 to FR-008, no difference between missing and forbidden |
| Concurrent plans, edit against cutoff, double claim | PHPUnit with database, SQLite and PostgreSQL | one open plan, one run |
| Failure injected in every step and between items | PHPUnit, Behat | retry loses and repeats nothing |
| Leak test with marker names | Behat | SC-005 across WebDAV, search, API, mail, notifications, audit, report, callbacks |
| Each share type before and after cutoff | Behat, federation suite | same address, password, expiry, note |
| Ownership transfer regression | existing tests unchanged | FR-088 |
| Signature, replay, matching | PHPUnit, Behat | SC-007 |
| Destinations: changing DNS answers, redirects, IPv6 and mapped addresses, proxy | PHPUnit with fake resolver, local test server | nothing unapproved is contacted |
| Large account: 100,000 files, 1,000 shares | manual, on local and object storage | SC-012 |
| Interface incl. keyboard use | Vitest, Playwright | main paths of US1, US2, US3, US7 |

## Risks

| Risk | Handling |
|---|---|
| A route reveals personal items | One filter, hidden when unsure, leak test required for every pull request touching the preview |
| The preview cannot be looked up by file ID | Accepted: no thumbnails, comments or tags there (R8). Documented |
| Other apps ship their own trash or version back ends | Only home storage is in scope. An unknown back end makes step 2 fail rather than report success |
| Home storages on different file systems copy instead of rename | Recorded per item, progress signal, never merges (R6) |
| Existing shares break newer sharing policies | Continued and marked in the report (R7). Needs agreement in the ticket |
| PDF library not accepted or delayed in `3rdparty` | Only the PDF part of 12 waits; FR-056 stays unmet until then |
| Cron stopped or in AJAX mode | Setup check; late plans run at the first opportunity |
| `survey_client` is in another repository | Aggregates are provided here; sending them needs a separate change |

## Complexity Tracking

No gate is violated. These choices deviate from the simplest reuse:

| Choice | Why needed | Simpler alternative rejected because |
|---|---|---|
| Own mount and cache filter for the preview | Personal folders at any depth must stay hidden, with a waiting state | A read-only share of the root reveals nested folders |
| Helpers outside the normal share table | Same filter, immediate end | A normal share resolves through the owner's folder and bypasses the filter |
| Own callback client on top of `IClientService` | Approval per destination and per redirect | `allow_local_address` opens all internal addresses for the request |
| 13 tables | Retry safety, per-item report, HR log | One JSON column cannot enforce uniqueness or be updated safely in parallel |
| Private audit redaction service | FR-021 covers the audit log | Without it, existing listeners log the paths of deleted personal folders |
