# Implementation Plan: Add from Link and Folder Feeds

**Branch**: `001-add-from-link-feeds` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-add-from-link-feeds/spec.md`

## Summary

Add "Add from link" and folder feeds to the bundled **files** app (`apps/files`, namespace `OCA\Files`). A feed is a row in a new `files_feeds` table. Runs are executed by background jobs (a `TimedJob` dispatcher that queues one `QueuedJob` per due feed, so a slow download never blocks the others). A `FeedFetcher` performs the HTTP transfer with a dedicated address guard (own DNS resolution, IP pinning, manual redirect loop, size cap while streaming, credentials bound to host). A `FeedRunner` writes into the folder owner's view, so versions, trash, locking, quota and access-control rules apply. Management is exposed as OCS endpoints (used by the Vue UI and by API clients), an unauthenticated trigger endpoint with an unguessable per-feed token, an admin settings section, Activity provider, Notifier messages and `admin_audit` listeners. UI: a "New → Add from link" entry and a "Feeds" sidebar tab in the Files app.

## Technical Context

**Language/Version**: PHP 8.2+ (server code, matches `lib/` and `apps/*`; strict types, `#[Override]`), TypeScript + Vue 3 for the Files app frontend

**Primary Dependencies**: Existing Nextcloud APIs only: `OCP\Http\Client\IClientService` (Guzzle/cURL), `OCP\BackgroundJob\{TimedJob,QueuedJob,IJobList}`, `OCP\Security\{ICrypto,ISecureRandom,RateLimiting\ILimiter}`, `OCP\Security\Ip\*`, `OCP\Files\IRootFolder`, `OCP\Lock\ILockingProvider`, `OCP\Activity\IManager`, `OCP\Notification\IManager`, `OCP\AppFramework\ORM\Repository` (repo's attribute-based ORM used by `TransferOwnership`), `@nextcloud/files`, `@nextcloud/vue`. No new Composer/npm packages.

**Storage**: Two new tables in the files app (`files_feeds`, `files_feed_usage`, see [data-model.md](data-model.md)); downloaded content goes to the folder owner's storage via temporary file then `putContent`/stream write; admin settings in app config via `ConfigLexicon`.

**Testing**: PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/...`, DB-backed tests for mappers/usage budget), Vitest for new TS components/actions (`apps/files/src/**/*.spec.ts`), Behat/integration scenarios under `build/integration` for the trigger endpoint and OCS API. `build/autoloaderchecker.sh` after adding PHP files.

**Target Platform**: Nextcloud Server 36 (`36.0.0 dev`), Linux, any supported DB (sqlite/mysql/pgsql), cron or webcron/AJAX background job runner.

**Project Type**: Web application (PHP backend + Vue frontend inside an existing bundled app)

**Performance Goals**: Dispatcher job runs every 5 minutes (SC-007); each run is an independent queued job; triggered runs start within 1 minute (trigger endpoint queues a job and the job list picks it up on the next cron tick, with an immediate `IJobList::add` so a 1-minute cron runs it).

**Constraints**: Streaming download (no in-memory buffering, memory bounded), max size enforced while streaming, 30 s connect timeout and no overall timeout, ≤5 redirects, no secrets in responses/logs/Activity/audit, budget never overshot by concurrent runs.

**Scale/Scope**: Per-instance, thousands of feeds; dispatcher selects only due feeds via an indexed `next_run` column. ~10 new PHP classes, 1 migration, 1 admin settings section, 2 Vue components + 1 menu entry + 1 sidebar tab.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled Spec Kit template (no ratified principles), so no project-specific gates exist from it. The binding rules are those in `AGENTS.md`, used as the gates:

| Gate (AGENTS.md) | Pre-design | Post-design |
|---|---|---|
| Conventional Commits, `Assisted-by` trailer, no `Signed-off-by` | Applies at implement/commit time | Noted in quickstart |
| Tests for every logic change | Plan lists PHPUnit/Vitest/Behat coverage per component | PASS |
| New PHP files → `build/autoloaderchecker.sh`; SPDX headers | Added to quickstart and task guidance | PASS |
| Permission checks before the guarded operation, never UI-only | `FeedPermissionService` called first in every controller method and again in `FeedRunner` | PASS |
| Wire into every context (authenticated view, public share pages, embedded) | Spec requires hiding on public shares/team folders/external storage; server refuses regardless of UI | PASS |
| Reuse existing helpers | Reuse `IClientService`, `ICrypto`, `ILimiter`, versions/trash/locking via node API, `IRemoteHostValidator` pattern for host matching where applicable | PASS |
| Focused PR; warn if too large | Estimated well above a single reviewable PR → recommend split (see Delivery below) and opening a discussion ticket first | **Flagged** |
| Comments describe code, not process | Applies at implementation | n/a |
| Live-instance validation | [quickstart.md](quickstart.md) gives concrete steps | PASS |

No unjustified violations. The only flag is size/complexity, handled by the delivery split below.

## Project Structure

### Documentation (this feature)

```text
specs/001-add-from-link-feeds/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── ocs-feeds-api.md
│   ├── trigger-endpoint.md
│   └── admin-settings.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/files/
├── appinfo/
│   ├── info.xml                      # + background jobs, activity setting, repair/cleanup job
│   └── routes.php                    # + feeds OCS routes, trigger route
├── lib/
│   ├── Controller/
│   │   ├── FeedApiController.php     # OCS: list/create/update/delete/run/pause/resume/add-link/validate/regenerate-trigger
│   │   └── FeedTriggerController.php # public POST trigger (PublicPage, NoCSRF, per-feed limiter)
│   ├── Db/
│   │   ├── Feed.php, FeedMapper.php
│   │   └── FeedUsage.php, FeedUsageMapper.php   # atomic budget reservation
│   ├── Feed/
│   │   ├── FeedService.php           # create/update/delete/pause/resume/handover, validation, audit+activity dispatch
│   │   ├── FeedPermissionService.php # member check (Upload; Upload+Update for feeds), mount-type exclusion
│   │   ├── FeedRunner.php            # one run: re-check access, budget, fetch, compare hash, write, record result
│   │   ├── FeedFetcher.php           # streaming HTTP with manual redirects, size cap, host-bound credentials
│   │   ├── AddressGuard.php          # classify/resolve/pin; internal-host matching
│   │   ├── FeedScheduler.php         # next_run computation (hourly/daily/weekly, min interval)
│   │   ├── FeedSettings.php          # typed access to admin config + range validation
│   │   └── Event/                    # FeedCreated/Updated/Deleted/Paused/Resumed/RunFinished events (consumed by Activity + admin_audit)
│   ├── BackgroundJob/
│   │   ├── FeedDispatcherJob.php     # TimedJob 5 min: queue due feeds
│   │   ├── FeedRunJob.php            # QueuedJob: run one feed (args: feedId, trigger context)
│   │   └── CleanupFeedUsageJob.php   # TimedJob daily: drop usage rows > 7 days
│   ├── Listener/
│   │   └── FeedLifecycleListener.php # ShareDeleted/ShareDeletedFromSelf/permission change, UserChanged(enabled), UserDeleted, node deleted
│   ├── Activity/FeedProvider.php (+ Settings/FeedChanged.php)
│   ├── Notification/Notifier.php     # extended with feed subjects
│   ├── Settings/AdminSettings.php    # extended with feed settings; ConfigLexicon entries
│   └── Migration/Version4000Date20261224120000.php
├── src/
│   ├── newMenu/addFromLink.ts
│   ├── components/AddFromLinkDialog.vue
│   ├── components/FeedsTab.vue (+ FeedEditDialog.vue)
│   ├── services/Feeds.ts
│   └── views/SettingsAdmin.vue       # extended
└── tests/
    ├── Feed/ (AddressGuard, Fetcher, Runner, Scheduler, Service, Permission)
    ├── Db/ (FeedMapper, FeedUsageMapper)
    ├── Controller/ (FeedApiController, FeedTriggerController)
    ├── BackgroundJob/, Listener/, Activity/, Notification/
apps/admin_audit/lib/Listener/FeedEventListener.php (+ registration in its Application) 
build/integration/features/files-feeds.feature
```

**Structure Decision**: Implement inside the existing `apps/files` app (not a new app) because the feature is a Files UI extension (New menu, sidebar tab), needs the app's Notifier/Activity registration and ships on by default (FR-038). Audit entries are written from `apps/admin_audit` via a listener on feed events so `files` does not depend on that optional app. Public API surface stays in the app (OCS routes), no new `lib/public` interfaces.

### Delivery recommendation

This change is large (backend, schema, security-critical fetcher, UI, admin, audit). Per AGENTS.md, open a discussion ticket first and split into PRs: (1) schema + `AddressGuard`/`FeedFetcher`/`FeedRunner` + one-off link API; (2) feeds, scheduler, jobs, trigger; (3) lifecycle, Activity, Notifications, audit; (4) admin settings + frontend. Each stays independently testable.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Custom address guard + manual redirect loop instead of the stock client's `allow_local_address` | FR-023/FR-025 require per-hop validation, pinning the validated IP, per-feed internal host list that is independent of `allow_local_remote_servers`, and host-bound credentials | The stock option is all-or-nothing and, when set, skips DNS pinning and the redirect check entirely |
| Two tables | Feeds and per-day usage have different lifecycles and the usage row needs an atomic reservation | Storing usage in user config cannot be updated atomically under concurrency (SC-008) |
