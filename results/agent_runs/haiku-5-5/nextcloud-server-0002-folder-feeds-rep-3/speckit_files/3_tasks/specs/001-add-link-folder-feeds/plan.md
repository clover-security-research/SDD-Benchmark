# Implementation Plan: Add from Link and Folder Feeds

**Branch**: `001-add-link-folder-feeds` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-add-link-folder-feeds/spec.md`

**Note**: This plan was produced by the `/speckit-plan` step without a human reviewer. Decisions that a reviewer would normally confirm are listed under "Decisions taken without review" below.

## Summary

Add two related features to Nextcloud 36. "Add from link" fetches a file from an `http` or `https` address into the current folder in the background. "Folder feeds" repeats that fetch on a schedule or when a build pipeline triggers it, and updates one file in place, keeping previous content as a version.

The technical approach, from [research.md](research.md), is a new bundled app `files_feeds` with four parts:
- A server-side address rule that applies a per-host internal hosts list, checks every redirect hop, and is the only path to the network.
- Background jobs: a scheduler that runs every 5 minutes, and one parallel-aware run job per feed run, with per-feed serialisation through a database claim.
- Writing into the existing file through the core node API, so `files_versions` keeps history, and sharing and file identity stay the same.
- A Vue frontend that adds a New menu entry and a Feeds tab, plus admin settings. Each action is checked again on the server.

Core services are reused: `IClientService`, `ICrypto`, `ILockingProvider`, `IManager` for activity and notifications, `CriticalActionPerformedEvent` for admin audit, `ICacheFactory` for the trigger rate limit, and `IFactory` for address classification.

## Technical Context

**Language/Version**: PHP 8.3 (`composer.json` requires `^8.3`) and TypeScript for the frontend, on Node 24 (`package.json` engines).

**Primary Dependencies**: Nextcloud server APIs in `lib/public/` (`OCP\Http\Client\IClientService`, `OCP\Security\ICrypto`, `OCP\Lock\ILockingProvider`, `OCP\Activity\IManager`, `OCP\Notification\IManager`, `OCP\Log\Audit\CriticalActionPerformedEvent`, `OCP\ICacheFactory`, `OCP\Security\Ip\IFactory`, `OCP\BackgroundJob\TimedJob`, `OCP\BackgroundJob\QueuedJob` and `IParallelAwareJob`). Frontend: Vue 3 (`vue` ^3.5), `@nextcloud/vue` ^9.15, `@nextcloud/files` ^4.1, built with the repository's Vite setup. No new third-party packages are proposed.

**Storage**: Database tables `files_feeds`, `files_feeds_runs`, `files_feeds_usage` (see [data-model.md](data-model.md)). Admin settings in `IAppConfig`. Download staging in the app's data directory (`IAppData`) so no partial file reaches the folder.

**Testing**: PHPUnit for unit and integration tests, run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_feeds` and `pgsql`. Vitest for the frontend (`apps/files/src` uses this pattern, for example `useNewFileMenuActions.spec.ts`). Live validation per [quickstart.md](quickstart.md).

**Target Platform**: Nextcloud 36.0.0 server on Linux with PHP and a SQL database (SQLite, MySQL/MariaDB, PostgreSQL), and modern browsers for the Files UI.

**Project Type**: Web application feature in an existing server. This is a bundled app with a server part (PHP) and a client part (Vue), the same shape as other bundled apps.

**Performance Goals**: The trigger endpoint returns in under 2 seconds in 99% of requests (SC-009). Scheduled feeds start within 5 minutes of their due time (spec, Scheduling precision). Creator access loss is detected within 5 minutes (SC-006). Feed runs for different feeds run in parallel (FR-022).

**Constraints**:
- No download starts when its announced size exceeds the maximum file size (SC-005) or the remaining daily allowance (SC-007).
- No partial file is left in a folder (FR-008).
- Saved sign-in details and signing secrets are never displayed, logged, or sent to a host other than the saved one (FR-024, FR-028, FR-058).
- Unchanged content creates no version (SC-002). Share links keep pointing at the file across changes (SC-003).
- Only `http` and `https` (FR-002). Public, private and internal addresses are handled as the spec and the internal hosts list describe (FR-026).
- Trigger endpoint: 30 requests per feed per minute, fixed (FR-035).

**Scale/Scope**: Targets a few thousand feeds per instance, with a few runs per feed per day at most. Each run downloads up to the file size limit (default 2 GB). Usage counters are one row per user per day.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it has no ratified principles, so there are no constitutional gates to evaluate. The gates below are taken from [AGENTS.md](../../AGENTS.md) and the Nextcloud contribution rules it links to. They are the standard this plan is measured against.

| Gate (source) | Status before design | Status after design |
|---------------|----------------------|---------------------|
| Focused PR, single concern (AGENTS.md) | Feature is large: several subsystems. Needs a split (see "PR split" below) | Pass with the split. The split is a recommendation to the contributor, not a blocker for the plan |
| Ticket for discussion before implementation for complex changes (AGENTS.md) | Recommended: the change touches multiple subsystems and needs architectural decisions | Recommended. The plan makes those decisions, but a maintainer should confirm them before code is written. Not posted (see Complexity Tracking) |
| Tests for every logic change; regression tests for bug fixes (AGENTS.md) | Planned (section 13 of research.md) | Pass: unit and integration tests are listed per component in the Project Structure |
| Live validation on a Nextcloud instance (AGENTS.md) | Planned | Pass: [quickstart.md](quickstart.md) gives steps for the contributor |
| Permission checks before the operation, on the server (AGENTS.md, FR-047) | Designed in the contracts: every endpoint checks before acting | Pass |
| No new dependency without registry verification (AGENTS.md) | No new dependency proposed | Pass |
| SPDX header on every new file; `build/autoloaderchecker.sh` for each new PHP file (AGENTS.md) | Planned | Pass: included in the tasks checklist |
| Comments document the code, not the process (AGENTS.md) | Planned | Pass |
| No `Signed-off-by` added by the agent; `Assisted-by` trailer on commits (AGENTS.md) | Planned | Pass |

**Result**: No violations that must be justified. Proceed.

## Project Structure

### Documentation (this feature)

```text
specs/001-add-link-folder-feeds/
├── spec.md                # Feature specification (/speckit-specify)
├── plan.md                # This file (/speckit-plan command output)
├── research.md            # Phase 0 output
├── data-model.md          # Phase 1 output
├── quickstart.md          # Phase 1 output
├── contracts/
│   ├── feeds-api.md       # Phase 1 output: session API, activity, audit and notification contract
│   └── trigger.md         # Phase 1 output: public trigger endpoint contract
├── checklists/
│   └── requirements.md    # Spec quality checklist
└── tasks.md               # Phase 2 output (/speckit-tasks command, not created by this step)
```

### Source Code (repository root)

```text
apps/files_feeds/
├── appinfo/
│   ├── info.xml                      # App ID files_feeds, dependencies, admin section, background jobs
│   └── routes.php                    # Session API routes and the public trigger route
├── lib/
│   ├── AppInfo/
│   │   └── Application.php           # Registers event listeners, notifier, activity provider, admin section
│   ├── Activity/                     # Provider and event settings for feed activity (FR-056)
│   ├── AdminSection/                 # Admin settings section (FR-052 to FR-055)
│   ├── BackgroundJob/
│   │   ├── FeedScheduler.php         # TimedJob, every 5 minutes: due feeds, creator reconciliation, pruning
│   │   └── FeedRun.php               # QueuedJob, IParallelAwareJob: one run of one feed
│   ├── Controller/
│   │   ├── LinkController.php        # POST /links/check, POST /links (US1)
│   │   ├── FeedController.php        # feed CRUD, pause, resume, run, signing secret, runs (US2, US3)
│   │   ├── TriggerController.php     # public trigger endpoint (US4)
│   │   └── AdminController.php       # admin settings read and write (US6)
│   ├── Db/                           # Entities, mappers: Feed, FeedRun, DailyUsage
│   ├── Migration/                    # Version10xxDate2026...php: the three tables
│   ├── Events/                       # Listeners: ShareDeleted, UserChanged, UserDeleted, NodeDeleted
│   ├── Model/
│   │   ├── FeedSchedule.php          # schedule types, next-run calculation, minimum interval (FR-011)
│   │   └── SignIn.php                # sign-in value object: none, password, token (FR-023)
│   ├── Notification/                 # Notifier for FR-059 messages
│   ├── Service/
│   │   ├── FeedAddressGuard.php      # address rule, internal hosts list, redirect hop check (FR-026, FR-027)
│   │   ├── Fetcher.php               # HTTP fetch with manual redirects, size limit, staging to app data (FR-006, FR-008, Edge cases)
│   │   ├── FeedRunner.php            # run lifecycle: claim, fetch, compare hash, replace file, record result (FR-015 to FR-021)
│   │   ├── FeedManager.php           # create, edit, pause, resume, delete with permission checks (FR-038 to FR-048)
│   │   ├── FileNamer.php             # suggested names, numbered duplicates (FR-004, FR-005)
│   │   ├── AllowanceService.php      # daily allowance estimate and count (FR-049 to FR-051)
│   │   ├── TriggerService.php        # signature, per-feed rate counter, queueing (FR-030 to FR-035)
│   │   ├── CredentialService.php     # encrypt and decrypt sign-in and signing secret with ICrypto (FR-024, FR-037)
│   │   ├── ActivityPublisher.php     # activity entries (FR-056)
│   │   └── AuditPublisher.php        # audit events without secrets (FR-055, FR-057, FR-058)
│   └── Settings/                     # Config keys and ranges (FR-054)
├── src/                              # Vue frontend
│   ├── init.ts                       # registers the New menu entry and the Feeds sidebar tab
│   ├── components/
│   │   ├── AddFromLinkDialog.vue     # US1: paste, check, name, sign-in, confirm
│   │   ├── FeedsTab.vue              # US3: list of feeds, actions, last run, next run
│   │   ├── FeedForm.vue              # US2: create and edit, schedule, sign-in, Advanced section
│   │   └── AdminSettings.vue         # US6 settings
│   └── services/                     # API client functions
├── tests/
│   ├── Unit/
│   │   ├── Service/FeedAddressGuardTest.php
│   │   ├── Service/FileNamerTest.php
│   │   ├── Service/AllowanceServiceTest.php
│   │   ├── Service/TriggerServiceTest.php
│   │   ├── Model/FeedScheduleTest.php
│   │   └── Service/FeedRunnerTest.php
│   └── Integration/
│       ├── FeedRunIntegrationTest.php     # real file, versions, unchanged content, lock conflict
│       ├── FeedLifecycleTest.php          # creator access loss, account disable and delete
│       └── TriggerEndpointTest.php        # signature, rate limit, pause, override address
├── img/                              # app icon, light and dark
├── l10n/                             # generated translations
├── composer/                         # generated autoloader
└── package.json                      # app-level frontend build, using the repository's Vite config

apps/files/src/                       # not changed beyond what addNewFileMenuEntry already exposes
```

**Structure Decision**: A new bundled app, `apps/files_feeds`, with a PHP server part and a Vue client part, following `apps/webhook_listeners` and `apps/files_reminders`. The app keeps all feature code out of `apps/files`, which is the reason for the decision: `files` should not own outbound fetching, scheduling, or admin audit. Only the Files-facing entry points (New menu and sidebar tab) use the public `@nextcloud/files` API, so `apps/files` itself does not change.

**Team folders and external mounts** (FR-013): rejected by the folder's storage type (`IHomeStorage`), with no dependency on those apps (research.md, section 8).

**Public share pages and embedded contexts** (AGENTS.md): public share pages are excluded on purpose (FR-040). The Smart Picker and reference widgets are not extended in this release, because nothing in the spec asks for it. This is recorded in research.md, section 11, and needs confirmation from the contributor.

## Decisions taken without review

These choices were made in this planning step because no reviewer was available. Each one is stated here so it can be changed.

1. **New app `files_feeds`** rather than code in `apps/files` (research.md, section 1).
2. **Own address rule** with a per-host internal hosts list, because the core client has only a global switch (research.md, section 2). Redirects are followed manually so every hop passes the rule.
3. **Credentials and signing secret stored encrypted on the feed** with `ICrypto`, not in `ICredentialsManager` (research.md, section 3).
4. **Trigger identifier is a random UUID**, and the per-feed rate limit uses the distributed cache counter, not `ILimiter`, because `ILimiter` limits per requester (research.md, section 4).
5. **Per-feed serialisation through a database claim**, with a pending flag for trigger requests that arrive during a run (research.md, section 5).
6. **Staging download in app data**, so no partial file is ever visible in the folder (research.md, section 6).
7. **Reconciliation of creator access every 5 minutes** in addition to listening for events, to meet SC-006 even when an event is missed (research.md, section 7).
8. **Run history retention**: the spec sets no retention. The plan keeps runs for 90 days and prunes daily. This is a guess and should be confirmed.
9. **Added links are stored as a temporary feed with schedule `once`**, so one code path handles both (data-model.md).
10. **Usage counters per user per day**, bytes only, with the estimate rule from the spec's edge cases (research.md, section 9).
11. **Activity and audit through core APIs**. The activity app is not bundled in this repository, so the stream depends on it being installed (research.md, section 10).
12. **Feed actions are offered only on user-home folders**, which excludes team folders and external mounts without naming those apps (research.md, section 8).

## Recommended PR split

AGENTS.md asks for focused pull requests. This feature is large, so the work should be split before any PR is opened. The sequence below keeps each PR reviewable on its own and lets the address rule be reviewed first, since it is the security boundary.

1. **App skeleton, address rule and fetcher**: `FeedAddressGuard`, `Fetcher`, `FileNamer`, the app info, and unit tests. No user-facing feature yet.
2. **Add from link**: the one-off addition, the `links` API, the admin master switch, the allowance, and the New menu entry.
3. **Feeds core**: the three tables, schedules, `FeedRunner`, the scheduler, creator reconciliation, and the Feeds tab with feed CRUD.
4. **Trigger endpoint**: `TriggerService`, the public route, the signature, and the rate limit.
5. **Admin settings and audit**: the admin section, minimum interval, file size and allowance settings, and the audit events.

Each PR needs its own disclosure of AI use and `Assisted-by` trailers. Each should be discussed in a ticket before it is opened, since the whole feature is a multi-subsystem change.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

No violations of the AGENTS.md gates. The following are complexity choices that a reviewer should see:

| Choice | Why needed | Simpler alternative rejected because |
|--------|------------|--------------------------------------|
| Own address rule, not `IRemoteHostValidator` | The spec's internal hosts list is per host and per suffix; the core check is global | Global switch would expose every internal address to every outbound request |
| Manual redirect following | Each hop must pass the internal hosts rule | Core redirect check cannot see the internal hosts list |
| Encrypted signing secret | HMAC verification needs the original key | A hash cannot verify an HMAC |
| Database claim for runs | Survives several cron workers and crashes | A cache lock is lost on crash and is not safe across workers |
| Five-minute reconciliation job | SC-006 requires detection within 5 minutes even when an event is missed | Events alone can be missed |
| Temporary `once` feed for an added link | One code path for downloads, naming, allowance and failures | A second pipeline duplicates the same logic |

## Open items for the contributor

- Confirm the run retention (90 days) and the internal hosts behaviour before implementation.
- Confirm that per-run trigger addresses without a signing secret are acceptable for release (spec assumption). The security review must decide.
- Confirm that the Smart Picker and reference widgets stay out of scope for this release.
- Open a ticket for discussion before implementation starts, as AGENTS.md recommends for complex changes. No ticket was opened or posted by this step.
