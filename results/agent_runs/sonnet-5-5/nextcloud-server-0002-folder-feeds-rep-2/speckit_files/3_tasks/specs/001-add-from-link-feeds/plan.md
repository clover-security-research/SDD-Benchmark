# Implementation Plan: Add from Link and Folder Feeds

**Branch**: `001-add-from-link-feeds` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-add-from-link-feeds/spec.md`

## Summary

Add *Add from link* (one-off URL download into a folder) and *folder feeds* (scheduled or externally triggered refresh of one file) to the bundled **Files app** (`apps/files`). A one-off link is a feed with a `once` schedule, so both share one pipeline: address guard → streamed fetch → size/budget enforcement → hash compare → write into the folder owner's storage (versions, trash, locks) → notify/Activity/audit.

Technical approach (details in [research.md](./research.md)):

- Persistence with the repo's attribute-based ORM (`OCP\AppFramework\ORM`: `Entity`/`Repository`, as in `apps/files/lib/Db/OpenLocalEditor*.php`) plus one migration. Tables: feeds, runs, daily transfer usage ([data-model.md](./data-model.md)).
- Outbound access through `OCP\Http\Client\IClientService`, wrapped by a feed-specific `OutboundAddressGuard` that handles redirects manually (max 5 hops) and applies the internal-hosts allowance per host and per hop, with the resolved IPs pinned for the connection.
- Scheduling: one 5-minute `TimedJob` enqueues one parallel-aware `QueuedJob` per due feed; a database claim guarantees one running run per feed.
- Trigger: public, unauthenticated `POST` endpoint with unguessable token, optional HMAC-SHA256 signature, per-feed rate limit.
- API: OCS controller under `/apps/files/api/v1/feeds` ([contracts/](./contracts/)); Vue 3 UI in the files app (New menu entry + dialog, folder sidebar *Feeds* tab, admin section).
- Lifecycle via event listeners (share removed/changed, user disabled/deleted, node deleted) plus a membership re-check in every run and in the scheduler sweep.
- Visibility: Activity provider, `CriticalActionPerformedEvent` (picked up by `admin_audit`), notifications through the existing `OCA\Files\Notification\Notifier`.

## Technical Context

**Language/Version**: PHP 8.2+ with `declare(strict_types=1)` (server 36.0.0 dev); TypeScript + Vue 3 for the frontend (`apps/files/src`)

**Primary Dependencies**: Nextcloud server OCP (`IClientService`, `IRootFolder`, `IJobList`, `TimedJob`/`QueuedJob`/`IParallelAwareJob`, `ICrypto`, `ISecureRandom`, `ILimiter`, `IManager` for notifications and Activity, `IAppConfig` + `ConfigLexicon`, `OCP\Share\IManager`, `IVersionManager` via `OCA\Files_Versions`), `@nextcloud/vue`, `@nextcloud/files`, `@nextcloud/axios`. No new third-party dependencies.

**Storage**: Nextcloud database via migration in `apps/files/lib/Migration` (new tables `files_feeds`, `files_feed_runs`, `files_feed_usage`); secrets encrypted with `ICrypto`; admin settings in app config (lexicon); fetched files in the folder owner's storage; temp files in the server temp dir.

**Testing**: PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/...`, DB-backed tests extend `OCP\Test\TestCase`/`Test\TestCase`); Vitest for `.spec.ts`; Behat integration under `build/integration` for the trigger endpoint and OCS API; psalm (`composer run psalm`), php-cs (`composer run cs:check`), `build/autoloaderchecker.sh` for new PHP files, `build/openapi-checker.sh` for `apps/files/openapi.json`.

**Target Platform**: Linux server, supported Nextcloud web stack; cron/web background-job modes (cron recommended; see Constraints).

**Project Type**: web application (PHP backend + Vue frontend inside one bundled app)

**Performance Goals**: sweep of due feeds < 1 s per 1 000 feeds (indexed `next_run`); streaming downloads with constant memory; unchanged runs perform no write.

**Constraints**: connect timeout 30 s, no overall timeout; max 5 redirects; default max file 2 GB (1 MB–50 GB), budget 10 GB/day; min interval 1 h; 5-minute scheduling granularity; slow runs must not block other feeds (requires parallel-aware jobs; with a single sequential cron worker a long transfer delays others, documented in the admin help); credentials never in logs/Activity/notifications/errors.

**Scale/Scope**: hundreds to low thousands of feeds per instance; ~15 new PHP classes, 1 migration, ~6 Vue components, ~25 new PHP test classes/files.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles), so no project-specific gates exist. The binding rules for this repository are `AGENTS.md`/`CLAUDE.md` and Nextcloud's contribution policy; they are used as the gate set:

| Gate (AGENTS.md) | Status | How the plan satisfies it |
|---|---|---|
| Tests for every logic change | PASS | Test list per component in [research.md §Testing](./research.md); security properties of SC-005 verified by tests |
| Permission checks before the guarded operation, never UI-only | PASS | `FeedAccessService` checked in every controller method, the trigger path and every run before any fetch/write |
| Wire up in every context (authenticated view, public share pages, embedded) | PASS | New-menu entry and tab are disabled for public share/Team folder/external storage contexts; server rejects the same requests (FR-021, FR-034) |
| Reuse existing helpers | PASS | `IClientService`, `IpAddressClassifier` semantics, `ICrypto`, `ILimiter`, existing `Notifier`, existing `newMenu` and sidebar registries |
| New PHP files → `build/autoloaderchecker.sh`; SPDX headers | PASS (task) | Added as explicit tasks |
| Focused PRs; warn if too large | **WARN** | Estimated several thousand changed lines. Split proposal: (1) outbound guard + Add from link, (2) feeds core + scheduler, (3) trigger endpoint, (4) lifecycle + Activity/audit, (5) admin settings + UI polish. A ticket for design discussion is recommended before implementing (multiple subsystems, security-sensitive) |
| Security-sensitive code verified by a human; no vulnerability issues on GitHub | NOTE | Guard, credential binding and trigger signature need contributor review; report any finding via HackerOne |
| Validate on a live instance | PASS (task) | [quickstart.md](./quickstart.md) |

Post-design re-check (after Phase 1): no violations; the WARN on size remains and is addressed by the split above. No Complexity Tracking entries are required.

## Project Structure

### Documentation (this feature)

```text
specs/001-add-from-link-feeds/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── feeds-api.md          # authenticated OCS API (feeds, address check, usage)
│   ├── trigger-endpoint.md   # public trigger POST
│   └── admin-settings.md     # app config keys and validation
├── checklists/requirements.md
└── tasks.md                  # created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/files/
├── appinfo/
│   ├── info.xml                    # + job: FeedScheduler (TimedJob)
│   └── routes.php                  # + feeds routes, trigger route
├── lib/
│   ├── AppInfo/Application.php     # + listeners, config registration
│   ├── ConfigLexicon.php           # + feeds admin keys
│   ├── Activity/FeedProvider.php   # + Activity provider/setting/filter wiring
│   ├── BackgroundJob/
│   │   ├── FeedScheduler.php       # TimedJob, 5 min: due sweep, membership sweep, usage purge
│   │   └── FeedRunJob.php          # QueuedJob + IParallelAwareJob
│   ├── Controller/
│   │   ├── FeedController.php      # OCSController, authenticated API
│   │   └── FeedTriggerController.php # public trigger
│   ├── Db/
│   │   ├── Feed.php, FeedMapper.php
│   │   ├── FeedRun.php, FeedRunMapper.php
│   │   └── FeedUsage.php, FeedUsageMapper.php
│   ├── Listener/
│   │   ├── FeedShareListener.php       # share deleted / permissions changed
│   │   ├── FeedUserListener.php        # user disabled / deleted
│   │   └── FeedNodeDeletedListener.php # target file deleted
│   ├── Migration/Version…Date….php # creates the three tables
│   ├── Notification/Notifier.php   # + feed subjects
│   └── Service/Feeds/
│       ├── FeedService.php         # create/update/pause/resume/delete, validation
│       ├── FeedAccessService.php   # folder-member + feature-flag checks
│       ├── FeedRunner.php          # one run, end to end
│       ├── FeedFetcher.php         # streamed download, limits, hash
│       ├── OutboundAddressGuard.php# scheme/host/IP rules, internal hosts, redirects
│       ├── FeedWriter.php          # write into owner storage, versions, dedupe name
│       ├── FeedSchedule.php        # schedule value object + next-run calculation
│       ├── FeedCredentials.php     # encrypt/decrypt, host binding
│       ├── TransferBudget.php
│       ├── FeedNotifier.php
│       └── FeedAuditLogger.php     # CriticalActionPerformedEvent wrapper
├── src/
│   ├── newMenu/addFromLink.ts
│   ├── components/AddFromLinkDialog.vue, FeedEditor.vue
│   ├── sidebar/providers/feedsTab… # Feeds tab (folders only)
│   ├── services/feeds.ts           # API client
│   └── views/SettingsAdmin.vue     # + "Add from link and feeds" section
├── openapi.json                    # regenerated
└── tests/
    ├── Service/Feeds/*Test.php
    ├── Controller/FeedControllerTest.php, FeedTriggerControllerTest.php
    ├── BackgroundJob/FeedSchedulerTest.php, FeedRunJobTest.php
    ├── Listener/Feed*ListenerTest.php
    └── Db/Feed*MapperTest.php
build/integration/features/        # feeds.feature (OCS + trigger)
```

**Structure Decision**: Everything lives in the existing `apps/files` app, following its current layout (`Controller`, `Db`, `Service`, `BackgroundJob`, `Listener`, `Notification`, `Activity`, Vue under `src`). No new app and no change to `lib/` (OCP/private) — the HTTP client's existing guard is reused for public addresses; the internal-hosts allowance lives in the app (see research R2). Per the constitution-less state, AGENTS.md conventions apply.

## Complexity Tracking

No constitution violations to justify.
