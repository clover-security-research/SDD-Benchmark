# Implementation Plan: Add from Link and Folder Feeds

**Branch**: `001-folder-feeds` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-folder-feeds/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Two additions to the Files experience: *Add from link* downloads a URL into the current folder in the background, and *Folder feeds* keep one file in a folder current from a URL on a schedule or when a build system calls the feed's trigger URL.

Technical approach: a new bundled app `apps/files_feeds` (PHP back end, Vue 3 front end) that plugs into the Files app's New menu, sidebar and file list header. Downloads run in background jobs. The design is built around five single-purpose services that every path must go through, so the spec's security requirements cannot be met in one place and missed in another:

| Concern | Single place | Used by |
|---|---|---|
| May this address be contacted? | `AddressGuard` — resolves the host, classifies every address (never / private / public), applies the admin's internal hosts list as it is now, returns the addresses to pin | dialog check, create, edit, trigger call, every run, every redirect hop |
| Sending a request | `Fetcher` — one hop at a time with pinned addresses, own redirect loop (max 5), credentials only on the saved address's site, identity encoding, size, budget, stall and 24 h limits, temp file + SHA-256 | every download and the dialog's `HEAD` check |
| Is this person a folder member? | `FolderAccess` — evaluated in the person's own view of the folder, at that moment; non-members get the same `404` as for nothing | every controller method, pre-run gate, lifecycle listeners |
| May this run start? | `RunGate` — switches, paused, folder present, creator enabled and still a member, location supports feeds | every scheduled, manual, first and triggered run |
| What may be shown? | `UrlRedactor` + write-only secrets (`ICrypto`) | API responses, Activity, notifications, audit log, error texts |

Files are written as the person the run is for, through that person's view of the folder, so share permissions, quota, locking, versions, trash bin and file access control apply unchanged. A feed addresses its file by id only and therefore cannot write to any other file.

Details and alternatives: [research.md](./research.md). Data: [data-model.md](./data-model.md). Interfaces: [contracts/](./contracts/). Validation: [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: PHP 8.3+ (server and app back end); TypeScript with Vue 3.5 (front end)

**Primary Dependencies**: Nextcloud server 36 public API (`OCP\AppFramework`, `OCP\BackgroundJob`, `OCP\Files`, `OCP\Http\Client`, `OCP\Security\ICrypto`/`ISecureRandom`/`Ip`, `OCP\Share`, `OCP\Activity`, `OCP\Notification`, `OCP\Log\Audit`), `OC\Net\IpAddressClassifier` (reused for the definition of non-public addresses), Guzzle through `IClientService`; front end `@nextcloud/files` 4, `@nextcloud/vue` 9, `@nextcloud/axios`, `@nextcloud/dialogs`, `@nextcloud/sharing`. No new Composer or npm dependencies.

**Storage**: The instance database through `QBMapper`/migrations — three new tables (`files_feeds`, `files_feeds_runs`, `files_feeds_usage`); admin settings in app config (`IAppConfig` with a `ConfigLexicon`); downloads buffered in the server's temporary directory, then stored in the user's files through the Node API.

**Testing**: PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite|pgsql apps/files_feeds/tests`), Vitest (`npm run test`), Playwright (`tests/playwright/e2e/files_feeds`), Psalm, PHP-CS-Fixer, ESLint, OpenAPI checker; manual validation on a live instance per quickstart.

**Target Platform**: Nextcloud 36 server on Linux with any supported database; browsers supported by the Files app. Background jobs in system cron mode for long downloads.

**Project Type**: Bundled Nextcloud app (web application: PHP back end + Vue front end inside the server monorepo).

**Performance Goals**: Due feeds start within 5 minutes of their time (scheduler granularity); one maximum-size download does not delay other feeds on instances with several cron workers (SC-011); dialog address check answers within the `HEAD` timeout (10 s); list and management endpoints do no network I/O.

**Constraints**: Maximum file size 1 MiB – 50 GiB (default 2 GiB); daily budget per person enforced on received bytes with at most one 1 MiB chunk of overshoot (SC-008); stall limit 5 min, run limit 24 h, 5 redirects; 30 trigger calls per minute per feed; address check 10 per minute per user; no secret in any output; temporary directory must hold the maximum file size per concurrent run.

**Scale/Scope**: No cap on feeds per folder or person. Scope: about 45 PHP classes, 3 tables, 1 migration, 4 controllers (member API, admin settings, trigger, address check), 4 background jobs, about 12 front-end source files, 7 user stories. Expected size is several thousand lines, to be delivered as a series of pull requests (see Delivery).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template and defines no principles. The gates below are therefore taken from the repository's binding rules in `AGENTS.md` (and the contribution policy it references), which is what a reviewer will hold this work to.

| # | Gate (source: `AGENTS.md`) | Before research | After design |
|---|---|---|---|
| G1 | Permission and access checks run before the operation they guard, on the server, never only in the UI | PASS (required by FR-009, FR-020, FR-035) | PASS — `FolderAccess` is the first call of every controller method; `RunGate` precedes any network activity; `FolderSupport` and the switches are server-side; UI hiding is additional ([contracts/ocs-api.md](./contracts/ocs-api.md) rules 1–3) |
| G2 | Reuse existing helpers instead of re-implementing | PASS | PASS — `IClientService`, `IpAddressClassifier`, `IFilenameValidator`, `Folder::getNonExistingName()`, `ICrypto`, `ISecureRandom`, rate-limit and brute-force attributes, `CriticalActionPerformedEvent`, job system, `registerSidebarTab`/`addNewFileMenuEntry`. The one deliberate non-reuse (core's local-address check and DNS pinning) is justified in Complexity Tracking |
| G3 | User-facing functionality is wired up in every context of the affected component (authenticated view, public share pages, embedded contexts) | PASS | PASS — New-menu entry and tab are registered in the shared registries and explicitly disabled on public share pages; file picker and reference widgets have neither New menu nor sidebar ([research.md § R12](./research.md)) |
| G4 | Every logic change has tests that fail if the logic breaks; runtime behaviour validated on a live instance | PASS | PASS — test suites per service and controller, security suites named in [research.md § R16](./research.md); live scenarios in [quickstart.md](./quickstart.md) |
| G5 | Focused pull requests; warn when a PR approaches several thousand lines; recommend a ticket for complex, multi-subsystem features | **ATTENTION** | PASS with condition — the feature is large and touches background jobs, sharing, outbound HTTP and the Files UI. The plan requires a ticket for alignment before implementation and a split into five pull requests (see Delivery) |
| G6 | New files carry SPDX headers (AGPL-3.0-or-later); run `build/autoloaderchecker.sh` after adding PHP files; no unverified dependencies | PASS | PASS — no new dependencies; header and autoloader steps are part of the tasks |
| G7 | Comments document code, not process; no dead code; no unrelated changes | PASS | PASS — changes outside `apps/files_feeds` are limited to the app's registration (listed under Project Structure) |
| G8 | Security: access control, authentication patterns and dependency names are verified manually; vulnerabilities are not reported in public issues | PASS | PASS — the contributor reviews `AddressGuard`, `Fetcher`, `FolderAccess` and the trigger controller by hand; quickstart scenarios 3–6 are the verification script |
| G9 | Commits: Conventional Commits with scope `files_feeds`, `Assisted-by` trailer, no `Signed-off-by` added by the agent; PRs disclose AI assistance | PASS | PASS — applies to the implementation step |

No gate fails. G5 is satisfied only together with the Delivery section below.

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
apps/files_feeds/
├── appinfo/
│   ├── info.xml                      # jobs, settings, activity, commands; types: filesystem
│   └── routes.php                    # only if a route cannot be expressed with attributes
├── composer/                         # app autoloader (generated by build/autoloaderchecker.sh)
├── img/                              # app.svg, app-dark.svg
├── openapi.json                      # generated
├── lib/
│   ├── AppInfo/Application.php       # listeners, notifier, capability, setup check
│   ├── Capabilities.php
│   ├── ConfigLexicon.php
│   ├── ResponseDefinitions.php       # Psalm types for API objects
│   ├── Controller/
│   │   ├── CheckController.php       # POST /check
│   │   ├── LinkController.php        # one-off links
│   │   ├── FeedController.php        # feeds: list, create, show, update, delete, run, pause, resume, token
│   │   ├── SettingsController.php    # admin settings
│   │   └── TriggerController.php     # public trigger endpoint
│   ├── Db/
│   │   ├── Feed.php, FeedMapper.php
│   │   ├── Run.php, RunMapper.php
│   │   └── Usage.php, UsageMapper.php
│   ├── Migration/Version1000Date<timestamp>.php
│   ├── Net/
│   │   ├── AddressGuard.php          # reachability decision + addresses to pin
│   │   ├── InternalHostList.php      # exact and *.suffix matching
│   │   ├── PinnedTarget.php
│   │   ├── Site.php                  # scheme/host/port identity
│   │   ├── Fetcher.php               # hop loop, credentials scoping, limits
│   │   ├── FetchRequest.php, FetchResult.php
│   │   └── UrlRedactor.php
│   ├── Service/
│   │   ├── SettingsService.php       # reads/validates admin settings, switch assertions
│   │   ├── FolderAccess.php          # folder member gate
│   │   ├── FolderSupport.php         # where feeds are allowed
│   │   ├── FileNameService.php       # plain-name reduction, validation, suggestion
│   │   ├── FeedService.php           # create/update/delete/pause/resume/token, credential rules
│   │   ├── LinkService.php           # queue one-off links
│   │   ├── ScheduleService.php       # next run time, minimum interval
│   │   ├── BudgetService.php         # atomic reserve/release of daily usage
│   │   ├── RunGate.php               # pre-run checks
│   │   ├── RunService.php            # executes one run: gate → fetch → compare → write
│   │   ├── FileWriter.php            # acts as the user; create, replace in place, rename
│   │   ├── CreatorAccessVerifier.php # re-check and pause feeds of a user
│   │   ├── MemberResolver.php        # current members/recipients for notifications and activity
│   │   ├── TriggerService.php        # token lookup, per-feed rate, signature, queueing
│   │   ├── AuditService.php          # CriticalActionPerformedEvent with redacted parameters
│   │   └── StatisticsService.php
│   ├── BackgroundJob/
│   │   ├── SchedulerJob.php          # TimedJob, 5 min
│   │   ├── RunFeedJob.php            # QueuedJob per feed, claims the feed
│   │   ├── DownloadLinkJob.php       # QueuedJob per one-off link
│   │   └── CleanupJob.php            # TimedJob, daily
│   ├── Listener/
│   │   ├── LoadAdditionalScriptsListener.php
│   │   ├── NodeDeletedListener.php, NodeRenamedListener.php
│   │   ├── ShareChangedListener.php  # share deleted + permission-update hook
│   │   ├── GroupMembershipListener.php
│   │   ├── UserChangedListener.php, UserDeletedListener.php
│   │   └── LargeUploadListener.php   # re-upload counters (opt-in statistics)
│   ├── Activity/                     # Provider.php, Setting.php, Filter.php
│   ├── Notification/Notifier.php
│   ├── Settings/AdminSettings.php    # section "server"
│   ├── SetupChecks/BackgroundJobMode.php
│   ├── Command/Stats.php             # occ files_feeds:stats
│   └── Exception/                    # UnreachableAddressException, LimitExceededException, …
├── src/
│   ├── init.ts                       # registers New-menu entry, sidebar tab, list header
│   ├── main-settings-admin.ts
│   ├── newMenu/addFromLink.ts
│   ├── sidebar/feedsTab.ts
│   ├── headers/downloadsHeader.ts
│   ├── components/                   # AddFromLinkDialog.vue, FeedEditDialog.vue, FeedListItem.vue,
│   │                                 # ScheduleInput.vue, SignInFields.vue, DownloadProgress.vue
│   ├── views/                        # FeedsSidebarTab.vue, AdminSettings.vue
│   ├── services/                     # api.ts, reasons.ts (reason code → text)
│   └── types.ts
├── templates/settings-admin.php
└── tests/
    ├── Net/                          # AddressGuardTest, InternalHostListTest, SiteTest, FetcherTest, UrlRedactorTest
    ├── Service/                      # one test class per service; BudgetServiceTest and claim tests use the DB
    ├── Controller/                   # incl. TriggerControllerTest, FeedControllerTest (404 uniformity)
    ├── BackgroundJob/, Listener/, Db/, Activity/, Notification/

tests/playwright/e2e/files_feeds/     # add-from-link, feeds-tab, admin-settings specs

# Registration of the new app (the only edits outside apps/files_feeds):
core/shipped.json                     # shippedApps + defaultEnabled
.gitignore                            # allow-list entry !/apps/files_feeds
psalm.xml                             # project directory
vite.config.ts                        # module "files_feeds": init, settings-admin
.github/CODEOWNERS                    # appinfo/info.xml entry
openapi.json                          # regenerated aggregate
dist/                                 # built front-end assets (committed, generated)
```

**Structure Decision**: A new bundled app, `apps/files_feeds`, laid out like the existing bundled file apps (`files_reminders`, `files_versions`): `appinfo/`, `lib/` by layer (`Controller`, `Service`, `Db`, `BackgroundJob`, `Listener`, …), `src/` for the Vue front end built by the root Vite configuration, `tests/` mirroring `lib/`. Network and address logic is kept in its own `lib/Net` namespace so that it can be reviewed and tested in isolation. `apps/files` is not modified; integration uses its public extension points only.

## Design notes that tasks must preserve

These are the points where an implementation shortcut would silently break a requirement.

1. **No stored trust.** The feed row has no "internal", "verified" or "allowed" field. Reachability is computed by `AddressGuard` on every use, against the list as it is then (FR-033).
2. **Guzzle never follows redirects.** `Fetcher` sets `allow_redirects => false` and pins `CURLOPT_RESOLVE` to the addresses `AddressGuard` returned for that hop; the connected address is compared afterwards. `nextcloud.allow_local_address => true` is passed **only** by `Fetcher` and only after `AddressGuard` succeeded for that hop.
3. **"Never" before "listed".** Loopback, link-local, unspecified and multicast addresses are refused before the internal hosts list or the global local-servers setting is consulted, and for every resolved address (FR-032).
4. **Credentials travel with their site.** `Fetcher` attaches `Authorization` only when the hop's `Site` equals the site of the feed's saved address. Edit and trigger compare sites with the same `Site` class (FR-023, FR-024, FR-028).
5. **Member check first, uniform refusal.** Controllers call `SettingsService` assertions and `FolderAccess` before loading or validating anything else, and translate failure to an empty `404` (FR-020). The feed must belong to the folder in the route.
6. **Write by id, as the creator.** After the first run the feed's file is resolved by `file_id` in the creator's user folder and must still be inside `folder_id`; names are never used to select a write target. Creation uses `getNonExistingName()`. Per-run renames check the target is free (FR-012).
7. **Counted bytes, not announced bytes.** Identity encoding, chunked read, limit and budget checks in the loop, temp file deleted on every failure path (`finally`) (FR-005, FR-036).
8. **Budget by atomic reservation** in the database, lease before read, remainder returned (SC-008).
9. **One run per feed at a time** through the `running_run_id` claim; no reliance on cache locks (FR-015).
10. **Gate before fetch.** `RunGate` runs inside the job immediately before the first request, not when the run is queued (FR-038, US6-2).
11. **Trigger answers.** Switch off, unknown token, paused and non-trigger feed share one code path that builds the `404`; the token is compared by hash lookup and never logged (FR-027).
12. **Redaction at the edge.** `AuditService`, the activity publisher and the notifier accept addresses only as `UrlRedactor` output; exceptions shown to users carry reason codes, not messages from Guzzle or the source (FR-043).
13. **Acting user is always restored.** `FileWriter` resets the session user and tears down the filesystem in `finally`, so one run cannot leak its identity into the next run in the same worker.

## Delivery

The feature exceeds what the repository accepts as one pull request. Before implementation starts, open a ticket describing the approach (especially [research.md](./research.md) R2 and open point O1) so maintainers can agree on the direction. Then deliver in this order; each step is independently testable and leaves the instance in a working state:

| PR | Content | Stories |
|---|---|---|
| 1 | App skeleton and registration, admin settings, `AddressGuard`, `Fetcher`, `FolderAccess`, budget, Add from link with progress and notifications | US1, US5 |
| 2 | Feeds: tables, scheduler and run jobs, in-place update with versions, Feeds tab, team management, credential rules | US2, US3 |
| 3 | Trigger endpoint, signing, rate limiting, regenerate | US4 |
| 4 | Lifecycle: creator access verification, pause/takeover, file and folder events, cleanup | US6 |
| 5 | Activity entries, complete audit coverage, usage statistics | US7, FR-045 |

Basic audit entries and redaction ship with the PR that introduces the action they describe; PR 5 completes and verifies coverage.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. Two deliberate deviations from the simplest approach are recorded because a reviewer will ask about them:

| Deviation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Own address check, pinning and redirect loop (`AddressGuard`, `Fetcher`) instead of relying on the HTTP client's built-in local-address protection | The spec needs three address classes (never / private-if-listed / public), a per-host-name allow-list, a check of the address actually contacted on every hop, and credentials dropped across sites. Core offers only on/off for all local addresses, and "on" also switches DNS pinning off | Using the core client as is either blocks every internal host (no internal feeds) or, with `allow_local_address`, allows every internal address including loopback and metadata services on any redirect |
| Use of the non-public class `OC\Net\IpAddressClassifier` from an app | Keeps one definition of "non-public address" (including IPv4-in-IPv6 forms) for the whole server | Copying the ranges into the app would duplicate security-relevant logic that then drifts from core |
