# Implementation Plan: Add from Link and Folder Feeds

**Branch**: `001-folder-feeds` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-folder-feeds/spec.md`

## Summary

People can add a file to a folder from a web address. A folder can also keep a file current from an address, on a schedule or when a build calls a trigger URL. Every member of the folder can manage its feeds.

This becomes a new bundled app, `files_feeds`. Each download is a row in a run table, executed by its own background job. Three rules shape the design:

- **Every connection is checked and pinned to the checked address.** The current HTTP client cannot do this while allowing selected internal hosts, so core gets one new internal request option.
- **Limits are enforced by the database.** Unique indexes and conditional updates enforce one run per feed, three per person and the daily budget, however many workers run.
- **Access is checked again just before a file is published.** Files are written to the owner's storage with the creator as the acting user.

Reasons and rejected alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: PHP 8.3+ (backend); TypeScript and Vue 3.5 (frontend)

**Primary Dependencies**: Existing only: Nextcloud App Framework and `OCP` APIs, bundled Guzzle and `mlocati/ip-lib`, `@nextcloud/files`, `@nextcloud/vue`, `@nextcloud/dialogs`. No new packages.

**Storage**: Four new tables through an app migration, on SQLite, MySQL/MariaDB, PostgreSQL and Oracle; settings in app config; files in the folder owner's home storage

**Testing**: PHPUnit 11 (`autotest.sh`), Vitest, Playwright, Behat integration tests

**Target Platform**: Nextcloud 36 server, with system cron recommended

**Project Type**: Bundled server app (PHP backend, Vue frontend) with small core changes

**Performance Goals**: 95% of scheduled runs start within 10 minutes (SC-004); members are told of lost access within 15 minutes (SC-008); a trigger call only validates and queues

**Constraints**: Constant memory per download; files up to 50 GB; several cron workers and web servers; no joins with `filecache`; no secrets in logs or job arguments

**Scale/Scope**: Thousands of feeds per instance; folders with thousands of members; about 15 API endpoints, one dialog, one sidebar tab, one settings section

No open clarifications remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The rules in `AGENTS.md` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Repository structure and conventions; no new dependencies | Pass | Pass: a bundled app like `files_reminders` |
| Reuse existing helpers | Pass | Pass: sharing, versions, quota, trash, locks, notifications and audit log are used as they are |
| Access checks on the server, before the operation | Pass | Pass: `AccessService` is called first in every service method, at run start and before publishing |
| Every logic change has tests | Pass | Pass: see [Testing](#testing) |
| Each PR covers one concern and stays small | **At risk** | Pass only with the [split below](#delivery) |
| Complex features start with a ticket | **Open** | **Open**: the contributor should open one before implementation |
| SPDX headers, autoloader check, Conventional Commits, `Assisted-by` trailer, no agent sign-off | Pass | Pass: applies to every change |

No violation needs justification. The open ticket does not block design.

## Project Structure

### Documentation (this feature)

```text
specs/001-folder-feeds/
├── spec.md
├── plan.md              # This file
├── research.md          # Decisions R1–R17
├── data-model.md
├── quickstart.md        # Validation guide
├── contracts/
│   ├── ocs-api.md
│   ├── trigger.md       # Also the basis of the integrator documentation
│   ├── core-changes.md
│   └── events.md        # Audit log, Activity, notifications
└── tasks.md             # Created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/files_feeds/
├── appinfo/info.xml                 # Jobs, settings, activity, dependencies
├── composer/                        # Autoloader, as in other bundled apps
├── img/
├── lib/
│   ├── AppInfo/Application.php
│   ├── ConfigLexicon.php
│   ├── ResponseDefinitions.php
│   ├── Activity/                    # Provider, Setting
│   ├── BackgroundJob/               # DispatchFeedsJob, ExecuteRunJob, CheckAccessJob,
│   │                                #   NotifyMembersJob, CleanUpJob
│   ├── Controller/                  # Folder, Link, Feed, Settings (OCS); Trigger (plain)
│   ├── Db/                          # Feed, Run, Usage, UploadMarker and their mappers
│   ├── Exception/
│   ├── Fetch/                       # AddressPolicy, InternalHosts, Origin, Fetcher,
│   │                                #   LimitedSink, StallGuard, FileNameResolver
│   ├── Listener/                    # Scripts, nodes, shares, groups, users, upload statistics
│   ├── Migration/
│   ├── Notification/Notifier.php
│   ├── Service/                     # AccessService, FolderLocator, FeedService, LinkService,
│   │                                #   TriggerService, RunQueue, RunExecutor, FileWriter,
│   │                                #   BudgetService, ScheduleCalculator, SecretStore,
│   │                                #   FeedEvents, SettingsService, StatisticsService
│   └── Settings/Admin.php
├── openapi.json                     # Generated
├── src/                             # init.ts, sidebar.ts, settings-admin.ts, components/,
│                                    #   services/, views/ (with *.spec.ts files)
└── tests/                           # Mirrors lib/

lib/private/Http/Client/{Client,ClientService,DnsPinMiddleware}.php   # address_check option
lib/private/Log/LogDetails.php                                        # Hide trigger token
lib/private/{User,Group}/Manager.php                                  # clearCache()
tests/lib/{Http/Client,Log,User,Group}/                               # Tests for these

build/integration/files_feeds_features/                               # Behat
build/integration/features/bootstrap/FilesFeedsContext.php
tests/playwright/e2e/files_feeds/
```

Registering the app also changes `core/shipped.json` (shipped and default-enabled), `.gitignore`, `psalm.xml`, `REUSE.toml`, `.tx/config`, `.github/CODEOWNERS`, `vite.config.ts`, the root `openapi.json`, the app list in `build/integration/features/provisioning-v1.feature` and the suite list in `.github/workflows/integration-sqlite.yml`. Built files in `dist/` follow the repository's usual process.

**Structure Decision**: One new app in `apps/files_feeds`. Core is changed only where the app cannot do the work safely itself; see [contracts/core-changes.md](contracts/core-changes.md).

## Design

### Life of a run

1. **Queue.** A schedule, a member, a trigger or a new link inserts a `waiting` row and an `ExecuteRunJob` with its ID.
2. **Claim.** The worker claims the feed's oldest waiting run. If the feed is already running or the person has three downloads, the row stays waiting and is queued again when a slot frees up.
3. **Check.** Fresh settings, feature switches, feed not paused, folder still supported, file still in the folder, creator still has access.
4. **Fetch.** Up to five redirects, each checked. The content goes to a temporary file while size, budget and stall limits apply.
5. **Compare.** If the hash matches the last successful run, the content is left alone.
6. **Write.** Recheck the claim, feed and access, then publish and apply a trigger's `name` or restore the feed's own.
7. **Finish.** Return unused budget, clear secrets, update the feed, release the slot, queue the next run, then send audit, Activity and notifications.

Step 7 runs whatever happened before. If the worker dies, the dispatcher finishes the run as failed after 30 minutes without a heartbeat.

### Main components

| Component | Responsibility | Requirements |
|---|---|---|
| `AccessService`, `FolderLocator` | Who is a member; where the folder is and who owns it | FR-001–005, 040–043 |
| `AddressPolicy`, `Fetcher` | Allowed addresses, redirects, limits, error codes | FR-006–015, 018, 048, 049 |
| `SecretStore` | Encryption, origin binding, deletion | FR-016–021 |
| `FileWriter`, `FileNameResolver` | Names, conflicts, publishing, locks | FR-022–027, 036 |
| `ScheduleCalculator`, `RunQueue`, `RunExecutor` | Due times, order, slots, failure count | FR-028–032 |
| `TriggerService`, `TriggerController` | URL, signature, limits, answers | FR-033–039 |
| `FeedService`, `LinkService`, listeners | Member actions, moves, deletions, take-over | FR-002, 041–045 |
| `BudgetService`, `SettingsService` | Reservations; validated settings | FR-046–051 |
| `FeedEvents`, `Notifier`, `Provider` | Audit log, Activity, notifications | FR-053–056 |
| `StatisticsService` | Telemetry figures | FR-057 |
| Vue dialog, Feeds tab, admin section | User interface | FR-001, 020, 052 |

### Security notes for reviewers

- Resolving a feed always goes from the feed row to its folder to the membership check. Controllers never use a folder ID sent along with a feed ID.
- One disallowed address among several refuses the host. IP notations are normalised before checking.
- Failure reasons are fixed codes. Source responses and internal addresses never reach users or logs.
- Exceptions from the HTTP client can contain addresses and headers, so they are converted to codes and not logged as they are.

## Testing

- **Unit, no database**: address policy (address families, notations, mixed results, list matching), origins, schedules around clock changes, stall window, sink limits, signatures, name handling.
- **Unit, with database**: simultaneous claims, budget reservations and trigger limits using two connections; abandoned runs; clean-up.
- **Files**: file ID, version and author on local and object storage; failed writes; quota; locks; every row of the table in research R13; every way to lose access.
- **Core**: `address_check` with each switch that must not disable it, with a proxy, and unchanged behaviour without the option.
- **Integration (Behat)**: API access rules, trigger answers, and a source that redirects and logs received headers.
- **Playwright**: add from link, create, edit and resume a feed, and settings.
- **Live**: [quickstart.md](quickstart.md), by the contributor as well.

## Delivery

The whole feature is several thousand lines, which is too large for one pull request under `AGENTS.md`. Suggested split, in order; each one can be merged on its own:

1. Core: `address_check` request option
2. Core: hide trigger tokens in logs; cache resets
3. App skeleton, settings, fetching, one-off links (User Story 1, settings part of 6). Not enabled by default yet
4. Scheduled feeds with run queue and file writing (User Story 2)
5. Feeds tab, editing and sign-in rules (User Story 3)
6. Losing access and take-over (User Story 5)
7. Triggers (User Story 4)
8. Activity, complete audit log, statistics (User Story 7); enable by default

User Story 5 comes before triggers so that no released step lets feeds run for someone without access. Until step 6, step 4 already refuses such runs, but does not notify members.

Outside this repository: a new category in `nextcloud/survey_client` (needed for FR-057), and admin, user and integrator documentation.

## Points to confirm

Decided here because nobody was available. The first two matter most.

1. **Proxies** must allow tunnels to IP addresses, or fetches through them fail (R3). This is the price of checking the address actually contacted.
2. **Telemetry** is incomplete until `survey_client` is changed, and "large file" is assumed to mean 100 MB (R15).
3. **Paused feeds** do not count towards the slow-down for unknown trigger URLs (R9). The answers are identical, but someone who holds a real URL could notice the missing delay.
4. **Minimum interval** allows one hour of tolerance for daily and weekly feeds at clock changes (R12).
5. **Server log files**: the web server's access log will contain trigger URLs. Admins need to be told.

## Complexity Tracking

No constitution violations to justify.
