# Implementation Plan: Add from Link and Folder Feeds

**Branch**: `001-folder-feeds` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-folder-feeds/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Users can add a file to a Files folder straight from an HTTP(S) URL (*New → Add from link*) and turn that link into a folder **feed**. A feed keeps one file current on a schedule (hourly/daily/weekly) or when an outside system calls an unguessable trigger address. Feeds belong to the folder, so every member with upload+edit permission can manage them. They can reach admin-listed internal hosts, are limited by admin settings, pause when their creator loses access, and are recorded in Activity and the admin audit log.

Technical approach (details in [research.md](./research.md)): everything lives in the bundled **Files app** (`apps/files`, PHP 8.3 + Vue 3). Downloads run as background jobs through the core `IClientService`, wrapped by a feed-specific **AddressGuard/SourceFetcher**. Before every connection and every redirect hop, the guard classifies each resolved IP: public is allowed, private only for listed hosts, and loopback, link-local and unspecified addresses never. It then pins the connection to the checked IPs with `CURLOPT_RESOLVE`, independent of `allow_local_remote_servers`. Content streams into a temp file through a sink that enforces size and budget limits and computes a SHA-256 fingerprint. The finished content is written in place through the **creator's** file view, so versions, quota, locking, access control and share permissions apply. Three new tables (`files_feeds`, `files_link_imports`, `files_feed_usage`) hold the data. A 5-minute scheduler job enqueues per-feed `RunFeed` jobs, and an atomic DB claim keeps it to one run per feed. Existing Activity, Notifier and `CriticalActionPerformedEvent` audit infrastructure is reused.

## Technical Context

**Language/Version**: PHP 8.3+ (`composer.json` platform 8.3; strict types, `#[\Override]`), TypeScript + Vue 3.5 (Node 24)

**Primary Dependencies**: Nextcloud AppFramework (OCS controllers with `#[ApiRoute]`, `#[FrontpageRoute]`, `#[PublicPage]`, rate-limit and brute-force attributes), `OCP\Http\Client\IClientService` (Guzzle/curl), `OCP\Security\ICrypto`, `ISecureRandom`, `ILimiter`, `IThrottler`, `OCP\BackgroundJob\{TimedJob,QueuedJob,IJobList}`, `OCP\Files\{IRootFolder,IFilenameValidator}`, `OCP\Share\IManager`, `OCP\Activity\IManager`, `OCP\Notification\IManager`, `OCP\Log\Audit\CriticalActionPerformedEvent`, `OCP\Config\Lexicon`, `OC\Net\IpAddressClassifier` + `mlocati/ip-lib` (in-tree, already used by core). Frontend: `@nextcloud/files` 4 (`addNewFileMenuEntry`, `registerSidebarTab`), `@nextcloud/vue` 9, `@nextcloud/axios`, `@nextcloud/dialogs`, `@nextcloud/l10n`, Pinia. No new third-party packages.

**Storage**: Nextcloud database (SQLite/MySQL/MariaDB/PostgreSQL/Oracle) – 3 new tables via a Files app migration; app config (`files` app) for admin settings; files themselves in the normal Nextcloud storage of the folder owner.

**Testing**: PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite|pgsql apps/files/tests/...`), Behat integration (`build/integration`), Vitest for frontend, Psalm, php-cs-fixer, ESLint, `build/autoloaderchecker.sh`, `build/openapi-checker.sh`.

**Target Platform**: Nextcloud server 36 (Linux, web server + system cron), all supported databases; master-key encryption supported, per-user-key encryption → features unavailable.

**Project Type**: Web application. It is a feature of a bundled app in the server monorepo, with a PHP backend and a Vue frontend.

**Performance Goals**: Trigger call → job queued within the request (< 1 s, SC-005). Scheduled runs start within 5 min of due time with a 5-minute cron (SC-002). The scheduler query is indexed (`paused`, `next_run_at`). Downloads stream at network speed with constant memory (chunked sink).

**Constraints**: Strict network-safety rules (FR-025 – FR-027, SC-006). Secrets never disclosed (SC-007). Budget overshoot ≤ one read buffer (SC-008). No partial files. One run per feed. Different feeds may run in parallel. Connect timeout 30 s with no overall timeout (FR-036). Oracle-compatible identifiers.

**Scale/Scope**: Designed for up to tens of thousands of feeds per instance, with at most a handful per folder. Downloads go up to 50 GiB (admin max). New surface: ~13 OCS endpoints, 1 public endpoint, 3 jobs, 1 listener, 2 frontend surfaces and 1 admin section.

No NEEDS CLARIFICATION items remain; all were resolved in [research.md](./research.md) (R1–R16).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template and has no ratified principles. Gates are therefore derived from the repository's binding agent rules in `AGENTS.md` (and `CLAUDE.md` → `AGENTS.md`), which play the role of the constitution for this repo.

| # | Gate (source: AGENTS.md) | Pre-design | Post-design | How the design satisfies it |
|---|---|---|---|---|
| G1 | Use existing languages, frameworks, structure and conventions; no unverified dependencies | PASS | PASS | Files app, AppFramework attributes, QBMapper entities, Lexicon config, Vue 3/`@nextcloud/*`; no new packages (R1, R13). |
| G2 | Reuse existing helpers instead of re-implementing | PASS | PASS | `IClientService` (UA, proxy, CA), `IpAddressClassifier`, `IFilenameValidator`, `Folder::getNonExistingName`, versions/trash/locking, `CriticalActionPerformedEvent`, existing Notifier/Activity/Settings. The only new network logic is the three-way IP policy, which core cannot express (R2). |
| G3 | Permission and access checks run **before** the operation, server-side, not only in the UI | PASS | PASS | `FeedPermissionService` runs in every controller before any action and again at the start of every run as the creator (R9, FR-029). The UI only hides entries. |
| G4 | Wire user-facing changes into every context (default view, public share pages, Smart Picker/reference widgets) and make every consumer handle new events | PASS | PASS | Default view: menu entry and sidebar tab. Public share pages: deliberately disabled and refused server-side (FR-001/FR-013). Smart Picker/reference widgets have no *New* menu or folder sidebar, so nothing to wire (R13). The frontend emits `files:node:created`/`files:node:deleted` for the placeholder and result, which the file list already handles. |
| G5 | Every logic change has behaviour tests; regression tests for fixes | PASS | PASS | Test plan in R15 covers every new service, controller, job, listener and Vue logic unit. |
| G6 | SPDX headers on new files; run `build/autoloaderchecker.sh` for new PHP files | PASS | PASS | All new files get an `AGPL-3.0-or-later` header with year 2026. The autoloader check is part of the quickstart. |
| G7 | Security: no secret disclosure; vulnerable patterns avoided; findings go via HackerOne, not GitHub issues | PASS | PASS | Secrets are encrypted and write-only (R7). SSRF is handled by re-checking and pinning on every connection and redirect (R2), triggers use unguessable tokens with brute-force throttling (R8), and paths are confined to the folder (R5). |
| G8 | Focused PRs; warn when approaching several thousand lines; recommend a ticket for multi-subsystem changes | **WARN** | **WARN (justified)** | The feature spans networking, files, jobs, sharing lifecycle, Activity, audit, admin settings and two UIs, so it will exceed several thousand lines. Mitigation: open a discussion ticket first and deliver as the stacked slices below. See Complexity Tracking. |
| G9 | Commit conventions (`feat(files): …`, `Assisted-by:` trailer, no agent `Signed-off-by`) | n/a | n/a | Applies at implementation/commit time; recorded for `/speckit-implement`. |
| G10 | Validate on a live instance; give contributor test steps | PASS | PASS | [quickstart.md](./quickstart.md) gives 23 live scenarios. |

**Result**: No unjustified violations. G8 is a size warning with the justification and mitigation in Complexity Tracking. Proceeding.

## Project Structure

### Documentation (this feature)

```text
specs/001-folder-feeds/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── ocs-api.md
│   ├── trigger-endpoint.md
│   └── ui-and-events.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/files/
├── appinfo/info.xml                          # version bump; FeedScheduler job; FeedProvider/FeedChanged activity
├── lib/
│   ├── AppInfo/Application.php               # register FeedLifecycleListener, capabilities
│   ├── Capabilities.php                      # files.link_import capability
│   ├── ConfigLexicon.php                     # 6 new app config keys
│   ├── Activity/
│   │   ├── FeedProvider.php
│   │   └── Settings/FeedChanged.php
│   ├── BackgroundJob/
│   │   ├── FeedScheduler.php                 # TimedJob 300 s: enqueue due feeds + housekeeping
│   │   ├── RunFeed.php                       # QueuedJob: one feed run
│   │   └── ImportLink.php                    # QueuedJob: one-off add from link
│   ├── Controller/
│   │   ├── LinkImportController.php          # OCS: /link/check, /link/imports
│   │   ├── FeedController.php                # OCS: /feeds CRUD + actions
│   │   ├── FeedSettingsController.php        # OCS admin: /feeds/settings
│   │   └── FeedTriggerController.php         # public: /api/v1/feeds/trigger/{token}
│   ├── Db/
│   │   ├── Feed.php, FeedMapper.php
│   │   ├── LinkImport.php, LinkImportMapper.php
│   │   └── FeedUsage.php, FeedUsageMapper.php
│   ├── Feeds/
│   │   ├── FeedService.php                   # create/edit/take-over/pause/resume/delete rules
│   │   ├── FeedRunner.php                    # one run: checks → fetch → compare → write → record
│   │   ├── LinkImportService.php
│   │   ├── FeedPermissionService.php
│   │   ├── FeedSettings.php                  # typed access + validation of admin settings
│   │   ├── FeedEventPublisher.php            # Activity + notifications + audit fan-out
│   │   ├── Schedule.php                      # next-run computation (TZ/DST aware)
│   │   ├── TriggerSignature.php
│   │   ├── RunResult.php                     # result/pause-reason enums
│   │   ├── Net/
│   │   │   ├── AddressGuard.php              # URL + DNS + IP classification + host list
│   │   │   ├── SourceFetcher.php             # HEAD/GET with pinning, manual redirects, auth scoping
│   │   │   └── UrlRedactor.php
│   │   └── Transfer/
│   │       ├── LimitedSink.php               # PSR-7 sink: size, budget, hash
│   │       └── BudgetService.php
│   ├── Listener/FeedLifecycleListener.php
│   ├── Migration/Version4000Date20261212000000.php
│   ├── Notification/Notifier.php             # new subjects
│   └── Settings/AdminSettings.php            # initial state for the new admin section
├── src/
│   ├── init.ts                               # register addFromLink entry
│   ├── newMenu/addFromLink.ts (+ .spec.ts)
│   ├── components/AddFromLink/
│   │   ├── AddFromLinkDialog.vue
│   │   ├── FeedScheduleInput.vue
│   │   └── SourceAuthInput.vue
│   ├── services/Feeds.ts (+ .spec.ts)        # OCS client
│   ├── sidebar/feedsTab.ts                   # registerSidebarTab
│   ├── views/FeedsSidebarTab.vue (+ .spec.ts)
│   ├── views/SettingsAdmin.vue               # + FeedsAdminSection
│   └── components/FeedsAdminSection.vue
├── openapi.json                              # regenerated
└── tests/
    ├── Feeds/ (AddressGuardTest, SourceFetcherTest, LimitedSinkTest, BudgetServiceTest,
    │          ScheduleTest, FeedServiceTest, FeedRunnerTest, LinkImportServiceTest,
    │          FeedPermissionServiceTest, TriggerSignatureTest, FeedSettingsTest, UrlRedactorTest)
    ├── Controller/ (LinkImportControllerTest, FeedControllerTest,
    │               FeedSettingsControllerTest, FeedTriggerControllerTest)
    ├── BackgroundJob/ (FeedSchedulerTest, RunFeedTest, ImportLinkTest)
    ├── Db/ (FeedMapperTest, FeedUsageMapperTest, LinkImportMapperTest)
    ├── Listener/FeedLifecycleListenerTest.php
    ├── Activity/FeedProviderTest.php
    └── Notification/NotifierTest.php         # extended

apps/files/composer/composer/autoload_*.php   # regenerated (autoloaderchecker)
vite.config.ts                                # only if a separate entry is needed (default: none; code lives in existing entries)
build/integration/files_features/feeds.feature
build/integration/features/bootstrap/FeedsContext.php
```

**Structure Decision**: Single bundled app (`apps/files`) inside the server monorepo, following its existing layout (`lib/<Area>/`, `src/<area>/`, `tests/<Area>/`). Feed domain logic is grouped under `lib/Feeds/` so controllers, jobs and listeners stay thin. No core (`lib/private`, `lib/public`) changes are planned. Core's `OC\Net\IpAddressClassifier` is consumed, not modified.

### Delivery slices (to keep PRs reviewable)

Before implementation, open a discussion ticket summarising the security-relevant design (R2, R5, R7, R8). Then deliver in this order. Each slice is independently testable and maps to user stories:

1. **Network guard + fetcher + sink** (`Feeds/Net`, `Feeds/Transfer`, settings/lexicon, usage table). Pure backend with tests only. Foundation for all stories.
2. **Add from link** (US1): `files_link_imports`, `LinkImportService`, `ImportLink` job, `LinkImportController`, notifications, menu entry, dialog and placeholder.
3. **Feeds core** (US2): `files_feeds`, `FeedService`, `Schedule`, `FeedRunner`, `FeedScheduler`/`RunFeed`, dialog *Keep this up to date*.
4. **Feeds tab and shared management** (US3): `FeedController` actions, sidebar tab.
5. **Trigger** (US4): `FeedTriggerController`, token/secret handling, tab UI for trigger address and signing secret.
6. **Admin settings UI and audit** (US5, US7 audit part).
7. **Lifecycle and Activity** (US6, US7 Activity part).

## Phase 0: Research (complete)

See [research.md](./research.md). Key decisions:

- R2: own three-way address policy with IP pinning and manual redirects on top of `IClientService`.
- R4: limiting sink with atomic budget reservation.
- R5: writes through the creator's view.
- R6: scheduler TimedJob plus per-feed QueuedJob with an atomic run claim.
- R7: ICrypto-encrypted secrets, and hashed plus encrypted trigger tokens with HMAC signatures.
- R8: public non-OCS trigger endpoint with per-feed and per-IP limits.
- R10: event listeners plus a mandatory run-time access check.

## Phase 1: Design & Contracts (complete)

- [data-model.md](./data-model.md): entities, columns, indexes, validation, edit rules, state machine, result codes, settings.
- [contracts/ocs-api.md](./contracts/ocs-api.md): authenticated OCS endpoints, admin settings and capability.
- [contracts/trigger-endpoint.md](./contracts/trigger-endpoint.md): public trigger protocol, signature and response matrix.
- [contracts/ui-and-events.md](./contracts/ui-and-events.md): UI entry points, Activity subjects, notifications and audit entries.
- [quickstart.md](./quickstart.md): live validation scenarios and test commands.
- Agent context: this Spec Kit version ships no `update-agent-context` script, and `CLAUDE.md`/`AGENTS.md` are repository policy files that are not to be edited for a feature. No agent-context file was changed.

**Post-design Constitution Check**: re-evaluated above (column "Post-design"). All gates PASS except G8, which remains a justified size warning.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Feature exceeds the "several thousand lines" PR guidance (G8) | The spec's P1–P3 stories cross networking, files, jobs, sharing lifecycle, Activity, audit, admin settings and two UIs | One PR would be unreviewable. Mitigated by the 7 delivery slices and an upfront discussion ticket. Dropping stories was rejected because the spec scopes all of them for Nextcloud 36. |
| Feed-specific address guard alongside core's `DnsPinMiddleware`/`RemoteHostValidator` | The spec requires "private only for listed hosts, loopback/link-local never, independent of `allow_local_remote_servers`" (FR-025 – FR-027). Core only offers all-or-nothing. | Changing the core HTTP client affects every app and is a larger security review. Toggling `allow_local_remote_servers` violates FR-027. The guard reuses core's IP classifier and client instead of duplicating them. |
| Manual redirect following instead of Guzzle's built-in | Each hop needs its own address check, a fresh `CURLOPT_RESOLVE` pin, and sign-in scoping (FR-016, FR-026) | Guzzle's `on_redirect` runs after the hop's target is chosen, but before the request it cannot change the pinned resolve list or strip auth per hop reliably. |
