# Implementation Plan: Add from Link and Folder Feeds

**Branch**: `001-add-from-link-feeds` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-add-from-link-feeds/spec.md`

## Summary

Add *New → Add from link* and folder-owned *feeds* to the bundled **Files app** (`apps/files`). A feed is a database record (`files_feeds`) attached to one folder that keeps one file current. Runs are executed by background jobs: a `QueuedJob` per run (one-off links, *Run now*, triggers) plus a `TimedJob` scheduler (5-minute cadence) that enqueues due feeds. A dedicated `FeedFetcher` performs the HTTP transfer with its own address validation (resolve, classify, pin the IP, manual redirects), size/budget enforcement and hash comparison; content is written into the existing file through the normal Files API so versions, trash, locking and quota behave as for any file. Management is exposed through an OCS API (`/ocs/v2.php/apps/files/api/v1/feeds`), a public unauthenticated trigger endpoint, admin settings in the Files admin section, and a Vue UI (new-menu entry, dialog, sidebar *Feeds* tab). Activity, Notifications and `admin_audit` get new providers/listeners.

## Technical Context

**Language/Version**: PHP 8.2+ (repository baseline, `declare(strict_types=1)`, `#[\Override]`); TypeScript + Vue 3 for the frontend.

**Primary Dependencies**: Nextcloud server OCP (`IClientService`, `IJobList`, `TimedJob`/`QueuedJob`, `IRootFolder`, `IManager` for Notifications, `OCP\Activity`, `OCP\Security\ICrypto`, `OCP\IAppConfig` with `ConfigLexicon`, `OCP\AppFramework\Http\Attribute\*`, `OCP\Files\IFilenameValidator`, `IMimeTypeDetector`); `@nextcloud/files`, `@nextcloud/vue`, `@nextcloud/axios`, `@nextcloud/dialogs`, `@nextcloud/router` for the frontend. No new third-party dependencies.

**Storage**: Database via `OCP\DB\QueryBuilder` and a new files-app migration creating `files_feeds` and `files_feed_usage` (entities/mappers in `apps/files/lib/Db`, same style as `TransferOwnership`). Credentials and signing secrets encrypted with `ICrypto`. Downloaded content written to the folder owner's storage. Admin settings in app config (declared in `ConfigLexicon`).

**Testing**: PHPUnit via `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/...` (unit tests plus DB-backed mapper tests); Vitest for Vue/TS (`*.spec.ts` next to sources, as `apps/files/src`); Behat/integration scenario for the trigger endpoint under `build/integration` where practical.

**Target Platform**: Nextcloud Server 36 (dev), Linux web server with cron/AJAX/webcron background jobs.

**Project Type**: Web application inside the existing monorepo (PHP backend + Vue frontend of one bundled app).

**Performance Goals**: Scheduled feeds start within ~5 minutes of becoming due; trigger accepted within 1 minute; streaming transfer with constant memory (no whole-file buffering); hashing computed while streaming.

**Constraints**: Max file 1 MB–50 GB (default 2 GB); per-person daily budget (default 10 GB, 0 unlimited); min interval 1 h–1 week; max 5 redirects; 30 trigger calls/min/feed; one run per feed at a time; no raw network errors surfaced; URLs sanitised in all logs/notifications.

**Scale/Scope**: Bounded by budget and min interval, no per-folder cap. ~25 new PHP classes, 1 migration, ~12 Vue/TS files.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template (no ratified principles), so there are no project-specific Spec Kit gates. The binding rules are therefore the repository's `AGENTS.md`/contribution rules, used as gates:

| Gate (from AGENTS.md) | Status |
|---|---|
| Tests for every logic change, behaviour-focused | PASS – test plan per class in quickstart/data-model; tasks must include tests |
| Permission checks run before the guarded operation, not only in UI | PASS – `FeedPermissionService` called first in every controller/job path |
| Wire up in every context (authenticated view, public share pages, embedded) | PASS – UI hidden for public shares, backend refuses public-link visitors |
| Reuse existing helpers (filename validator, remote host classifiers, notification/activity APIs) | PASS – `IFilenameValidator`, `HostnameClassifier`/`IpAddressClassifier`, `IClientService` reused |
| SPDX headers; run `build/autoloaderchecker.sh` for new PHP files | PASS – listed as implementation tasks |
| Focused PR / ticket for large features | **FLAG** – feature touches several subsystems and will be large; recommend opening a discussion ticket and splitting delivery (Story 1 → Story 2 → 3/4 → 5–7). Not a gate failure. |
| Conventional commits, `Assisted-by` trailer, no `Signed-off-by` | PASS – applies at commit time |

**Post-design re-check**: PASS; same flag on size remains (see Complexity Tracking).

## Project Structure

### Documentation (this feature)

```text
specs/001-add-from-link-feeds/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── feeds-api.md          # OCS management API
│   ├── trigger-endpoint.md   # public trigger
│   └── admin-settings.md     # config keys and ranges
└── tasks.md                  # created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/files/
├── appinfo/routes.php                      # + feed routes, public trigger route
├── lib/
│   ├── AppInfo/Application.php             # register listeners, activity, notifier
│   ├── ConfigLexicon.php                   # + feeds_* settings
│   ├── Controller/FeedsController.php      # OCS management API
│   ├── Controller/FeedTriggerController.php# public POST trigger
│   ├── Controller/FeedSettingsController.php (or via OCS app-config with lexicon validation)
│   ├── Db/Feed.php, FeedMapper.php
│   ├── Db/FeedUsage.php, FeedUsageMapper.php
│   ├── BackgroundJob/FeedScheduler.php     # TimedJob, enqueues due feeds
│   ├── BackgroundJob/FeedRun.php           # QueuedJob, one run
│   ├── BackgroundJob/FeedUsageCleanup.php  # TimedJob, drop >7-day usage
│   ├── Service/Feeds/FeedService.php       # CRUD, pause/resume, permission-checked
│   ├── Service/Feeds/FeedPermissionService.php
│   ├── Service/Feeds/FeedAddressValidator.php
│   ├── Service/Feeds/FeedFetcher.php       # transfer, redirects, limits, hashing
│   ├── Service/Feeds/FeedRunner.php        # orchestrates a run, writes file
│   ├── Service/Feeds/FeedScheduleCalculator.php
│   ├── Service/Feeds/FeedBudgetService.php
│   ├── Service/Feeds/FeedUrlSanitizer.php
│   ├── Service/Feeds/FeedCredentialStore.php
│   ├── Listener/Feed*Listener.php          # share removed/updated, user disabled/deleted, node deleted
│   ├── Activity/FeedProvider.php (+ Setting) ; Notification/Notifier.php (extend)
│   ├── Event/Feed*Event.php                # consumed by admin_audit
│   ├── Migration/Version36000Date2026XXXX_AddFeeds.php
│   └── Settings/                           # admin section wiring
├── src/
│   ├── newMenu/addFromLink.ts
│   ├── views/AddFromLinkDialog.vue
│   ├── sidebar/tabs/FeedsTab.vue (+ components)  # per existing sidebar provider API
│   ├── services/Feeds.ts
│   └── views/SettingsAdmin.vue                   # admin controls
└── tests/ (Controller, Service/Feeds, BackgroundJob, Db, Listener, Activity)
apps/admin_audit/lib/Actions/Feeds.php, Listener/FeedEventListener (+ registration)
```

**Structure Decision**: Implement inside the existing `apps/files` app (it owns the New menu, sidebar and Files admin settings, so no new app or autoloader root is needed). Admin-audit integration lives in `apps/admin_audit` via public events emitted by Files, keeping Files free of an audit dependency.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Own `FeedFetcher` with manual redirect handling instead of plain `IClient` | Spec needs per-hop public/internal classification, internal-hosts allow-list, DNS pinning and credential scoping | The built-in `RemoteHostValidator` has only a global allow-all switch (`allow_local_remote_servers`) and cannot express an internal-hosts list |
| Large single feature (≈ many files) | Spec's seven stories share one data model | Recommend splitting delivery into PRs per story group; see flag above |
