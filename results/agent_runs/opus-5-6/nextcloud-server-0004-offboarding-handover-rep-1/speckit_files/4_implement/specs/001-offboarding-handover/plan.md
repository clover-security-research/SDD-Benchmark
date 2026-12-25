# Implementation Plan: Offboarding and Handover

**Branch**: `001-offboarding-handover` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-offboarding-handover/spec.md`

## Summary

A team lead, administrator or HR system plans a leaver's last working day and names a successor. The leaver sets personal
folders aside, the successor previews the rest, and at cutoff the account is disabled and its files, shares and roles are
handed over and reported.

It is built as a new bundled app, `apps/offboarding`:

- **Plans** are database rows with a single open plan per leaver, enforced by a unique index, and conditional state changes.
- **Cutoff** is a nine-step background run that can be resumed. Access is ended for all due plans before any long transfer starts.
- **The preview** is a read-only, filtered mount of the leaver's home storage.
- **HR events** pass one verification sequence and then use the same plan service as people do.

Two changes to existing code are needed, each as its own pull request: a stricter file access check and an extracted
helper. Reasons and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: PHP 8.3+ (backend), TypeScript with Vue 3 (frontend), Node 24 for building

**Primary Dependencies**: Nextcloud public API (`OCP`), `OCA\Files`, `OCA\DAV`, `OCA\Files_Versions`, `OCA\Files_Trashbin`; `@nextcloud/vue` 9, `@nextcloud/files`. One new npm package, `jspdf` (MIT). No new PHP package.

**Storage**: Nextcloud database (SQLite, MySQL/MariaDB, PostgreSQL, Oracle) through `OCP\AppFramework\ORM`; files on any primary storage

**Testing**: PHPUnit (`autotest.sh`), Vitest, Playwright (`tests/playwright`), Behat (`build/integration`), Psalm

**Target Platform**: Nextcloud Server 36 on Linux; current browsers; existing desktop and mobile clients without changes

**Project Type**: Web application, as a bundled app in the server monorepo

**Performance Goals**: Access ended within 10 minutes of cutoff with cron every 5 minutes; HR events answered within the request; one indexed query added to file system setup

**Constraints**: No existing caller of ownership transfer changes behaviour. No personal names or content through any route. Every cutoff step can be repeated safely. Secrets are never readable.

**Scale/Scope**: 64 functional requirements, 7 stories, 14 tables. Must cope with leavers with hundreds of thousands of files and thousands of shares, and with several cutoffs at the same minute

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The binding project rules are in
`AGENTS.md` and are used instead.

| Rule from `AGENTS.md` | Before research | After design |
|---|---|---|
| Discuss complex features in a ticket first | Required | **Open**: a person must file it before implementation |
| Focused pull requests, one concern each | Too large for one | Pass: ten slices below |
| Permission checks before the operation, not only in the UI | Required | Pass: `PlanAccessPolicy` in the services (R4) |
| Reuse existing helpers | At risk: own transfer code | Pass, justified under Complexity Tracking |
| Every logic change tested; live validation | Required | Pass: test strategy below and [quickstart.md](./quickstart.md) |
| Dependencies verified on the registry | – | Pass: `jspdf` 4.2.1, MIT, checked on npm |
| Wire up in all contexts where a component is used | – | Pass: public pages and widgets not affected (R21) |
| SPDX headers, Conventional Commits, `Assisted-by`; no `Signed-off-by` by agents | Applies to commits | Applies to commits |
| Security findings are not posted publicly | – | **Open**: see the note on slice 1 |

**Result**: no violations that block design. The two open items are actions for a person.

## Project Structure

### Documentation (this feature)

```text
specs/001-offboarding-handover/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── hr-api.md
│   ├── ocs-api.md
│   ├── files-preview.md
│   └── events-and-cli.md
├── checklists/requirements.md
└── tasks.md              # created by /speckit-tasks
```

### Source Code (repository root)

```text
apps/offboarding/
├── appinfo/info.xml                    # jobs, commands, settings, activity, versions backend
├── composer/                           # generated autoloader
├── img/  l10n/  openapi.json
├── lib/
│   ├── AppInfo/Application.php
│   ├── ConfigLexicon.php
│   ├── Activity/                       # provider, setting
│   ├── BackgroundJob/                  # DispatchJob, RunCutoffJob, CallbackJob, PrecheckJob
│   ├── Command/                        # ListPlans, Retry, ConnectorList
│   ├── Controller/                     # Plan, Me, Grant, Note, ReshareOffer, Settings, Connector, HrEvent
│   ├── Cutoff/
│   │   ├── CutoffRunner.php            # order, tokens, heartbeat, recording
│   │   ├── ICutoffStep.php
│   │   └── Step/                       # one class per step
│   ├── Db/                             # entities and repositories
│   ├── Enum/                           # PlanStatus, StepName, AuthorityType, …
│   ├── Event/                          # events for other apps
│   ├── Files/                          # PreviewMountProvider, PreviewStorage, PersonalFilterStorage,
│   │                                   # PersonalFilterCache, PersonalScope, PreviewVersionBackend
│   ├── Hr/                             # SignatureVerifier, EventProcessor, FieldMapper, AccountMatcher,
│   │                                   # CallbackClient, DestinationPolicy
│   ├── Listener/                       # user, group and node events; script loading
│   ├── Migration/
│   ├── Notification/Notifier.php
│   ├── Service/                        # Plan, PlanAccessPolicy, AdminRights, Personal, Note, Grant,
│   │                                   # RoleHandover, Precheck, Report, Notify, Audit, Telemetry
│   └── Settings/                       # Admin (IDelegatedSettings), Personal, sections
├── src/                                # accounts-action, files-init, files-sidebar,
│                                       # settings-personal, settings-admin, report
└── tests/

apps/files/lib/Service/TransferPrecheckService.php   # extracted from OwnershipTransferService
lib/private/TaskProcessing/Manager.php               # stricter file access check
tests/playwright/e2e/offboarding/
build/integration/features/offboarding.feature

# Registration of the new app
.gitignore  core/shipped.json  psalm.xml  vite.config.ts  .tx/config  REUSE.toml
openapi.json  package.json  package-lock.json  dist/
```

**Structure Decision**: One new app with the usual layout of bundled apps (reference: `apps/files_reminders`). Existing
code changes only where a shared part is extracted or a flaw is fixed.

## Design

### Who decides what

```text
web ─► controllers ─┐
occ ─► commands ────┤
HR  ─► verify, map, ├─► PlanService ─► PlanAccessPolicy ─► repositories ─► events, audit, notifications
       match, hold  │        ▲
cron ─► jobs ───────┘        └── AdminRightsService
         └─► CutoffRunner ─► steps
```

`PlanService` receives an explicit actor (user, connector, system or command line), never the session. The policy runs
before any lookup result is returned. Notifications, email and callbacks follow the database commit, and their failure
does not undo it.

### Cutoff steps

| # | Step | Does | Safe to repeat because |
|---|---|---|---|
| 1 | `disable` | disable account, end sessions, mark devices for wipe (R11) | state is set, not toggled |
| 2 | `precheck` | successor usable, space, encryption (R8) | changes nothing |
| 3 | `delete_personal` | delete folders, versions, deleted items, shares, notes; confirm nothing is left (R12) | missing items are skipped |
| 4 | `transfer_files` | record shares, create folder, move item by item (R8) | absent from source means done |
| 5 | `outgoing_shares` | reassign shares, convert grants (R9) | each row has a state |
| 6 | `incoming_shares` | one offer per sharer (R10) | notification has a fixed object id |
| 7 | `roles` | recompute, cap at authority, grant (R13) | existing roles are skipped |
| 8 | `out_of_office` | set absence (R14) | creates or updates |
| 9 | `report` | snapshot, notify, email | snapshot is stored before sending |

- Claiming the plan closes the preview and locks Personal marks, so nothing can be marked between checking and deleting.
- A step either finishes, possibly with recorded partial failures, or throws and fails the plan.
- If the successor is unusable, the run stops in step 2: the account is disabled, but nothing was deleted or moved.

### Privacy rules

1. Only `PersonalScope` decides what is personal; preview, grants, notes and deletion all use it.
2. When in doubt, an item is withheld from the successor (R6).
3. Personal names and paths are never passed to exceptions, logs, warnings, callbacks or reports. Errors carry codes and counts.
4. The preview must not be released without the filter, the versions backend and the `TaskProcessing` fix.

### Main risks

| Risk | Mitigation |
|---|---|
| A route to file content that bypasses the filter | One parametrised test over every route in the [preview contract](./contracts/files-preview.md); filter works on storage and cache |
| Opening versions in the preview destroys the leaver's version records | Own versions backend, regression test (R5) |
| Links stop working while a plan is failed | Failure alert says so; early warnings reduce failures (R9) |
| HR events rarely match under default settings | Connector setup shows how many accounts can be matched (R16) |
| Private APIs change (`AuthorizedGroupMapper`, `RemoteWipe`, `Streamer`, `View`) | Each is used in one class only |
| Schedule: master 14 January, beta 21 January, freeze 18 February | Slices 1–7 cover the four file and account stories; HR, telemetry and activity follow before the freeze |

## Delivery slices

Each is one or more focused pull requests, and each leaves the server in a working state. The app stays out of
`defaultEnabled` until slice 10.

| # | Slice | Covers | Depends on |
|---|---|---|---|
| 1 | Hardening: `TaskProcessing` resolves files through the user's own folder | R5 | – |
| 2 | Refactoring: extract `TransferPrecheckService`, no behaviour change | R8 | – |
| 3 | App skeleton, tables, policy, plan service and API, warnings, settings, Accounts action | Story 1; FR-001 to FR-013, FR-063 | 2 |
| 4 | Personal folders, notes, ZIP, **My offboarding** | Story 3; FR-014 to FR-020 | 3 |
| 5 | Cutoff steps 1–4 with runner, retry and commands | Story 2; FR-028 to FR-033, FR-064 | 2, 4 |
| 6 | Cutoff steps 5–9, roles, report | Stories 2, 6; FR-034 to FR-044 | 5 |
| 7 | Preview, versions backend, helpers | Story 4; FR-021 to FR-027 | 1, 4, 6 |
| 8 | HR: connectors, events, polling | Story 5; FR-049 to FR-056, FR-060 to FR-062 | 3 |
| 9 | HR: callbacks and destinations | Story 5; FR-057 to FR-059 | 8 |
| 10 | Activity, telemetry, documentation, enabling by default | Story 7; FR-046, FR-048 | all |

Audit entries (FR-045), events for other apps (FR-047) and permission checks (FR-009) are part of every slice, not added
at the end. Each table is created in the slice that first needs it.

**Note on slice 1**: `TaskProcessing\Manager` accepts any user who has a mount containing the file id, and then loads the
file without that user's restrictions. This may already matter today for storages with restricted subfolders. It comes
from reading the code and has not been reproduced. Before opening a public pull request, a person should verify it and
decide whether it must first be reported through HackerOne, as `AGENTS.md` requires.

## Test strategy

| Level | Focus |
|---|---|
| PHPUnit, unit | policy matrix (actor × leaver × setting × IP range), authority capping, signature vectors, address matching, destination and redirect checks, retry schedule |
| PHPUnit, database | concurrent creation, cancel versus claim, stale run token, duplicate event ids |
| PHPUnit, files | filter by path, id and search; renamed, nested and deleted Personal folders; mounts inside them; transfer interrupted at each item; versions kept |
| PHPUnit, shares | every row of the table in R9, with stricter policies set after the share was created |
| Behat | HR interface, identical refusals for missing and forbidden, preview over WebDAV, wipe |
| Vitest | dialogs, settings, report |
| Playwright | the scenarios in [quickstart.md](./quickstart.md) that have a user interface, keyboard use of the dialogs |

Retry is tested by failing each of the nine steps once and comparing the end state with a run that did not fail.

## Complexity Tracking

| Deviation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Own transfer and share code beside `OwnershipTransferService` | Resumable, distinct folder, different rules for re-shares and incoming shares, failures recorded | Options on the existing service would touch most of the code that other callers rely on; the check is the part that is truly shared, and it is extracted |
| Own grants instead of native shares in the preview | Native shares bypass the personal filter | A filter on received shares still leaks names through activity (R7) |
| Bypassing `IShareManager::updateShare()` | It can reject valid old shares after policy changes | Links would break, against FR-034 |
| Fourteen tables | Separate lifetimes: event ids outlive the log, marks are deleted at cutoff, plans remain | JSON columns cannot enforce uniqueness or be queried efficiently by jobs |

## Phase status

- [x] Phase 0: [research.md](./research.md), no open clarifications
- [x] Phase 1: [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)
- [x] Constitution Check repeated after design
- [ ] Phase 2: `tasks.md`, created by `/speckit-tasks`
