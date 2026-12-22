# Implementation Plan: Add from Link and Folder Feeds

**Branch**: `001-add-from-link-feeds` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-add-from-link-feeds/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add *New → Add from link* (one-off background download of an `http(s)` URL into a folder) and *folder feeds*
(a link kept up to date on a schedule or via an unguessable trigger URL, replacing one file in place so the old
content becomes a version) to the bundled Files app. Feeds are shared by all members with create permission,
run on behalf of their creator (re-checked every run), are bounded by admin size/budget/interval limits, and
are recorded in Activity, notifications and the admin audit log.

Technical approach (see [research.md](./research.md)): backend in `apps/files` (OCS controllers, `QBMapper`
entities in two new tables, `TimedJob` scheduler + per-feed `QueuedJob` runs with a DB compare-and-set
"one run per feed" guard, streaming fetch to a temp file with live byte/SHA-256 accounting, writes through the
creator's view so share permissions, versions, quota, locking and access control apply). Address safety is
enforced at the connection layer by a new per-request core HTTP client option
(`IClient::OPTION_LOCAL_ADDRESS_POLICY`) that classifies every resolved address, allows private addresses only
for admin-listed hosts, never allows loopback/link-local/unspecified, and pins the checked IP; redirects are
followed manually (≤ 5) with credentials bound to their origin. Frontend: a New-menu entry + dialog, a *Feeds*
sidebar tab and an admin settings section, in Vue 3 with `@nextcloud/files` / `@nextcloud/vue`.

## Technical Context

**Language/Version**: PHP 8.3+ (`composer.json` platform; `strict_types`, attributes, readonly properties); TypeScript + Vue 3 for the Files frontend

**Primary Dependencies**: Nextcloud AppFramework/OCP (`IClientService`, `ICrypto`, `ISecureRandom`, `ILimiter`, `IJobList`, `IRootFolder`, `ISetupManager`, `IUserSession`, `IFilenameValidator`, `IShareManager`, `Activity\IManager`, `Notification\IManager`, `CriticalActionPerformedEvent`, Config Lexicon); Guzzle via core `OC\Http\Client`; `mlocati/ip-lib` (already used by `IpAddressClassifier`); frontend `@nextcloud/files`, `@nextcloud/vue`, `@nextcloud/axios`, `@nextcloud/router`, `@nextcloud/dialogs`, `@nextcloud/l10n`. **No new third-party packages.**

**Storage**: Nextcloud DB (sqlite/MySQL/MariaDB/PostgreSQL/Oracle) — new tables `files_feeds`, `files_feeds_usage` ([data-model.md](./data-model.md)); app config for settings; file content in the folder owner's storage via the Files API; temp files via `ITempManager`

**Testing**: PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite|pgsql <path>`), Vitest for frontend units, Behat integration (`build/integration/files_features/feeds.feature`), Playwright/Cypress e2e where Files already has coverage; `build/autoloaderchecker.sh`, `composer run openapi`, psalm

**Target Platform**: Nextcloud Server 36 on Linux (Apache/nginx + PHP-FPM), background jobs via cron/webcron/`occ background-job:worker`

**Project Type**: Web application inside a monorepo (server core + bundled app `apps/files`, backend + frontend in the same app)

**Performance Goals**: 95% of scheduled runs start ≤ 10 min after due time and 95% of trigger calls start a run ≤ 1 min (SC-002/003) with 5-minute cron; trigger endpoint answers in < 200 ms (queue only, no fetch); constant memory for multi-GB downloads (streamed, chunked)

**Constraints**: No outbound request to non-public addresses except listed internal hosts, at every hop/connection (FR-030…033); secrets never returned or sent cross-origin (FR-016); max file size 1 MB–50 GB; per-user daily budget overshoot ≤ one max file size (SC-008); one run per feed (FR-021); 30 s connect timeout, no overall timeout; respects proxy settings

**Scale/Scope**: Instances up to ~10k users with low thousands of feeds; scheduler processes due feeds in batches (e.g. 100 per tick); ~7 user stories, ~45 FRs; estimated 6–8k changed lines including tests → split into several PRs (see below)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (no ratified principles). The
repository's binding contributor rules in `AGENTS.md` / Nextcloud contribution guidelines are therefore used as
the gates:

| Gate (source: AGENTS.md) | Pre-research | Post-design | How the design satisfies it |
|---|---|---|---|
| Use existing languages, frameworks, structure, conventions | PASS | PASS | PHP/OCP + Vue 3 in `apps/files`, existing dirs, Config Lexicon, `#[ApiRoute]` OCS, migrations |
| Reuse existing helpers, don't re-implement | PASS | PASS | `IClient`, DNS pinning, `IpAddressClassifier`, `IFilenameValidator`, `getNonExistingName()`, `ICrypto`, `ILimiter`, `CriticalActionPerformedEvent`, existing notifier/activity |
| Permission checks before the operation, server-side, not only UI | PASS | PASS | `FeedAccessService` called first in every controller action and at the start of every run; contract 404 for non-members |
| Wire up every context (default view, public shares, embedded) | PASS | PASS | Explicitly *not offered* on public shares (spec FR-020) and refused server-side; sidebar tab only in authenticated Files; no Smart Picker/reference involvement |
| Tests for every logic change; regression tests | PASS | PASS | Test plan per component (R16, quickstart); security cases SC-006 covered at unit + integration level |
| Verify dependencies against registries | PASS | PASS | No new packages |
| New PHP files → `build/autoloaderchecker.sh`; SPDX headers | PASS | PASS | Listed in quickstart and tasks; AGPL-3.0-or-later headers |
| Focused PRs; warn when approaching several thousand lines | **WARN** | **WARN** | Estimated 6–8k lines → split into the PRs below; recommend a tracking issue for maintainer alignment before implementation (multi-subsystem, core API addition) |
| Security: no vulnerable patterns, report via HackerOne not issues | PASS | PASS | SSRF, credential leakage, token guessing addressed by design (R3, R8, R9); no public issue to be opened for findings |
| Live-instance validation | PASS (planned) | PASS (planned) | [quickstart.md](./quickstart.md) scenario table for contributor + agent |

No unjustified violations. The size warning is handled by the PR split, not by complexity.

**Recommended PR split** (each independently reviewable and testable):

1. **core**: `IClient::OPTION_LOCAL_ADDRESS_POLICY`, `IpAddressClassifier::classify()`, `DnsPinMiddleware` policy + tests.
2. **files (backend, US1 + US5)**: migration, entities, address validator, fetcher, link download job, OCS `links` endpoints, notifications, settings lexicon + admin endpoint, audit.
3. **files (backend, US2/US3/US6)**: feeds CRUD, scheduler/run jobs, run guard, versions-in-place, budget, lifecycle listeners, activity.
4. **files (backend, US4)**: trigger controller, token, signature, rate limit, Behat contract tests.
5. **files (frontend)**: New-menu dialog, placeholder, Feeds sidebar tab, admin settings section (may be split per screen).

## Project Structure

### Documentation (this feature)

```text
specs/001-add-from-link-feeds/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── ocs-api.md
│   ├── trigger-endpoint.md
│   ├── http-client-address-policy.md
│   └── activity-notifications-audit.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
lib/public/Http/Client/IClient.php                 # + OPTION_LOCAL_ADDRESS_POLICY (@since 36.0.0)
lib/private/Http/Client/Client.php                 # honour policy option (precedence, redirect check)
lib/private/Http/Client/DnsPinMiddleware.php       # policy-aware resolve/classify/pin
lib/private/Net/IpAddressClassifier.php            # + classify(): public|private|forbidden
tests/lib/Net/IpAddressClassifierTest.php
tests/lib/Http/Client/{ClientTest,DnsPinMiddlewareTest}.php

apps/files/
├── appinfo/info.xml                               # version bump, background jobs, activity provider/setting
├── lib/
│   ├── AppInfo/Application.php                    # listeners, notifier already registered
│   ├── ConfigLexicon.php                          # feeds_* keys
│   ├── Capabilities.php                           # files.feeds capability
│   ├── Controller/
│   │   ├── LinkApiController.php                  # /links, /links/check, /links/{id}
│   │   ├── FeedApiController.php                  # /folders/{id}/feeds, /feeds/{id}[/pause|resume|run|trigger-token]
│   │   ├── FeedTriggerController.php              # public trigger endpoint
│   │   └── FeedSettingsController.php             # admin settings
│   ├── Db/
│   │   ├── Feed.php, FeedMapper.php
│   │   └── FeedUsage.php, FeedUsageMapper.php
│   ├── Service/Feed/
│   │   ├── LinkUrlNormalizer.php                  # parse, IDN, origin
│   │   ├── AddressValidator.php                   # interactive/pre-run check (shared classifier + patterns)
│   │   ├── RemoteFetcher.php                      # streaming GET, manual redirects, limits, SHA-256
│   │   ├── FileNameResolver.php                   # Content-Disposition/URL → safe name
│   │   ├── FeedAccessService.php                  # permission + target eligibility
│   │   ├── FeedService.php                        # CRUD, credential retention, token, pause/resume
│   │   ├── FeedRunner.php                         # run guard, creator checks, write-in-place, results
│   │   ├── FeedScheduleCalculator.php             # next_run_at with time zones
│   │   ├── TransferBudget.php                     # reserve/settle
│   │   ├── FeedTriggerRateLimiter.php
│   │   ├── FeedSettings.php                       # typed access to lexicon values
│   │   ├── FeedAuditLogger.php, UrlRedactor.php
│   │   ├── FeedActivityPublisher.php, FeedNotifier.php (sends; rendering in Notification/Notifier.php)
│   │   └── RunRequest.php, RunResult.php
│   ├── BackgroundJob/
│   │   ├── FeedScheduler.php                      # TimedJob, enqueue due feeds
│   │   ├── FeedRun.php                            # QueuedJob per feed run
│   │   ├── LinkDownload.php                       # QueuedJob per one-off link
│   │   ├── FeedAccessRecheck.php                  # QueuedJob after share changes
│   │   └── FeedHousekeeping.php                   # TimedJob daily: usage retention, stale runs, orphans
│   ├── Listener/
│   │   ├── FeedShareListener.php                  # ShareDeletedEvent + post_update_permissions hook
│   │   ├── FeedUserListener.php                   # UserChangedEvent(enabled), BeforeUserDeletedEvent
│   │   └── FeedNodeListener.php                   # NodeDeletedEvent, NodeRenamedEvent
│   ├── Activity/FeedProvider.php, Activity/Settings/FeedChanged.php
│   ├── Notification/Notifier.php                  # + feed/link subjects
│   ├── Settings/AdminSettings.php                 # + feeds initial state
│   └── Migration/Version4000Date20261212000000.php
├── src/
│   ├── newMenu/addFromLink.ts
│   ├── components/AddFromLink/{AddFromLinkDialog,SignInFields,ScheduleFields}.vue
│   ├── components/Feeds/{FeedsTab,FeedListItem,FeedEditForm,FeedTriggerUrl}.vue
│   ├── components/Settings/SettingsFeeds.vue
│   ├── feeds-sidebar.ts                           # registerSidebarTab (new Vite entry in vite.config.ts)
│   ├── services/Feeds.ts, store/linkDownloads.ts
│   └── *.spec.ts next to each unit
├── openapi.json                                   # regenerated
└── tests/
    ├── Controller/{LinkApi,FeedApi,FeedTrigger,FeedSettings}ControllerTest.php
    ├── Db/{FeedMapper,FeedUsageMapper}Test.php
    ├── Service/Feed/*Test.php
    ├── BackgroundJob/{FeedScheduler,FeedRun,LinkDownload,FeedHousekeeping}Test.php
    ├── Listener/Feed*ListenerTest.php
    └── Notification/NotifierTest.php, Activity/FeedProviderTest.php

build/integration/files_features/feeds.feature    # OCS + trigger contract (Behat)
vite.config.ts                                     # + files: 'feeds-sidebar' entry
```

**Structure Decision**: Extend the existing bundled Files app (backend `apps/files/lib`, frontend
`apps/files/src`, tests `apps/files/tests`) following its type-based layout, grouping feature services in
`Service/Feed/`. One generic, opt-in addition to the core HTTP client provides connection-level address
enforcement without changing behaviour for any other caller. No new app, no new third-party dependency.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Core public API addition (`IClient::OPTION_LOCAL_ADDRESS_POLICY`) for an app feature | Connection-level SSRF enforcement with per-host allowlist and DNS pinning (FR-030…033, SC-006) | App-side pre-check is bypassable by DNS rebinding; `allow_local_address=true` disables all protection; Guzzle directly bypasses proxy/cert conventions |
| Shared table for feeds and one-off links | One runner/fetch/notification path for both | Separate tables duplicate mapper, guard and status logic for a row that lives seconds to minutes |
