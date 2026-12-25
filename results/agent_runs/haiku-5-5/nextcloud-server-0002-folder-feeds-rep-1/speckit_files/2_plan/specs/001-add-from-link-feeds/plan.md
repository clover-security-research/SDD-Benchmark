# Implementation Plan: Add from Link and Folder Feeds

**Branch**: `001-add-from-link-feeds` (spec directory only; no git branch was created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-add-from-link-feeds/spec.md`

## Summary

Add a new bundled app, `files_feeds`, to the Nextcloud 36 server repository. It adds two things to the Files app:

1. **Add from link**: a New-menu entry that downloads one http/https file into the current folder in the background and notifies the user when it is ready or has failed.
2. **Feeds**: a stored link (schedule, or "when triggered") that keeps one file in the folder current. Runs replace the file in place when the content changed, so Nextcloud's own versioning keeps the previous content. A "Feeds" tab in the folder sidebar lists and manages feeds. A public trigger endpoint lets build systems start a run.

Downloads are streamed into a temporary file under a size cap and a connect timeout. Address rules (public vs. internal hosts list, redirect checks, IP pinning) are enforced by the app, not by the global `allow_local_remote_servers` flag (spec FR-038). Feed runs are scheduled by a timed job and executed by queued jobs. A compare-and-set on the feed row keeps one feed from running twice at once.

## Technical Context

**Language/Version**: PHP 8.3 (`composer.json` requires `8.3`); TypeScript + Vue 3.5 (`package.json`)

**Primary Dependencies**: Nextcloud server core APIs only (no new third-party packages): `OCP\Http\Client\IClientService` (Guzzle wrapper), `OCP\BackgroundJob\TimedJob`/`QueuedJob`, `OCP\Files\IRootFolder`, `OCP\Files\Events\Node\*`, `OCP\Share\Events\ShareDeletedEvent`, `OCP\User\Events\UserChangedEvent`/`UserDeletedEvent`, `OCP\Activity\IManager`, `OCP\Notification\IManager`, `OCP\Log\Audit\CriticalActionPerformedEvent`, `OCP\Security\ICrypto`, `OCP\Security\ISecureRandom`, `OCP\ITempManager`, `OCP\AppFramework\Services\IAppConfig`, `OCP\Settings\IDelegatedSettings`, `OC\Net\IpAddressClassifier` and `OC\Net\HostnameClassifier` (see Decision D6). Frontend: `@nextcloud/files` (`addNewFileMenuEntry`, `registerSidebarTab`), `@nextcloud/vue`, `@nextcloud/axios`, `@nextcloud/router`, `@nextcloud/l10n`, `@nextcloud/dialogs`, all already in the repository.

**Storage**: Three new database tables via an app migration: feeds, runs, and daily transfer usage (see [data-model.md](./data-model.md)). Feed files live in the folder owner's storage (FR-046). Sign-in details and the signing secret are encrypted with `ICrypto`.

**Testing**: PHPUnit for app unit tests (`apps/files_feeds/tests/Unit`), run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_feeds` (and `pgsql` before merge). Vitest for the frontend (`apps/files_feeds/src/**/*.spec.ts`, run with `npm test`). Manual validation on a live instance per [quickstart.md](./quickstart.md).

**Target Platform**: Nextcloud server 36.0.0 (self-hosted Linux, PHP-FPM, background jobs via cron). Browsers supported by the current Files app.

**Project Type**: Bundled Nextcloud app (server PHP backend plus Vue frontend) inside the server monorepo.

**Performance Goals**: Schedule accuracy within 10 minutes of the scheduled time for 95% of changed sources (SC-002). Scheduler sweep every 5 minutes. Trigger and Run-now responses within 1 second (the run itself is queued). Address check when the user types, within about 2 seconds (30 second connect timeout bound).

**Constraints**:
- No overall download time limit; the connect timeout is 30 seconds (FR-040).
- Maximum file size default 2 GB, range 1 MB to 50 GB (FR-055).
- Daily budget default 10 GB per person, 0 means unlimited (FR-056).
- Minimum interval default 1 hour, range 1 hour to 1 week (FR-057).
- Trigger requests limited to 30 per minute per feed (FR-032).
- Redirects up to 5 hops; each hop re-checked (FR-039).
- Credentials never returned after save (FR-021).
- Must not depend on `allow_local_remote_servers` for internal hosts (FR-038).

**Scale/Scope**: Target a few thousand feeds per instance. The scheduler handles a bounded batch per sweep. Runs are retained for 30 days (see Decision D12). Usage rows for 7 days (FR-045).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholder principles, no ratified version). No constitution gates can be evaluated from it. The gates below are taken from the repository's rules in `AGENTS.md` and the Nextcloud contribution policy instead:

| Gate (source) | Status | How the plan satisfies it |
|---|---|---|
| Every logic change has tests that fail without it (AGENTS.md, Tests) | PASS (planned) | Unit tests for address rules, schedule, budget, signature, filename, run outcomes; regression tests for the no-partial-file and no-double-run rules |
| Permission checks run before the operation (AGENTS.md) | PASS (planned) | Every controller action and every run checks the caller's or creator's Upload permission before any write or download. Trigger requests check feed state and signature before a run is queued |
| Feature wired into every context it is used in (AGENTS.md) | PASS (planned) | Default Files view (New menu, sidebar tab), hidden on public share pages, hidden for group folders and external mounts for "Keep this up to date" (FR-064). No Smart Picker or reference widget is added, so none needs wiring |
| New PHP files pass the autoloader check (AGENTS.md) | PASS (planned) | `build/autoloaderchecker.sh` run after adding classes |
| SPDX headers on new files (AGENTS.md) | PASS (planned) | AGPL-3.0-or-later header on every new file |
| No Markdown files created outside Spec Kit documents (repository rule; user input exempts Spec Kit documents) | PASS | Only the Spec Kit documents under `specs/001-add-from-link-feeds/` are created |
| Commits carry `Assisted-by` and no `Signed-off-by` (AGENTS.md) | PASS (planned) | Applies at commit time |

**Result**: No violations. Complexity Tracking below is still filled in for the new-app decision.

## Project Structure

### Documentation (this feature)

```text
specs/001-add-from-link-feeds/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions and alternatives
├── data-model.md        # Phase 1 output: tables, entities, state transitions
├── quickstart.md        # Phase 1 output: live-instance validation guide
├── contracts/
│   ├── feeds-api.md     # Session-authenticated HTTP API for links, feeds, admin settings
│   └── trigger-api.md   # Public trigger endpoint (no session), signature and status codes
├── checklists/
│   └── requirements.md  # Spec quality checklist (existing)
└── tasks.md             # Phase 2 output (/speckit-tasks, NOT created here)
```

### Source Code (repository root)

The feature is a new bundled app inside `apps/`, following `apps/files_reminders` (background jobs, migrations, notifier, Files sidebar and New menu contributions) and `apps/files_versions` (sidebar tab, Files event listeners).

```text
apps/files_feeds/
├── appinfo/
│   ├── info.xml                       # id files_feeds, min/max-version 36, background-jobs, settings
│   └── routes.php                     # feeds (session), trigger (public), admin settings routes
├── lib/
│   ├── AppInfo/Application.php        # registers listeners, notifier, activity provider, settings
│   ├── Controller/
│   │   ├── FeedsController.php        # list/create/edit/pause/resume/delete/run feeds; add link; check address
│   │   ├── TriggerController.php      # POST trigger; #[PublicPage], #[NoCSRFRequired], #[BruteForceProtection]
│   │   └── AdminSettingsController.php# read/save admin settings with range checks; #[AuthorizedAdminSetting]
│   ├── Service/
│   │   ├── FeedService.php            # create/edit/pause/resume/delete; access rules; activity + audit events
│   │   ├── AddressGuard.php           # address rules: scheme, resolve, public/internal classes, host list
│   │   ├── ScheduleCalculator.php     # next run for hourly/daily/weekly, min-interval clamp, default timezone
│   │   ├── RunService.php             # one run: budget check, download, hash compare, commit, record result
│   │   ├── Downloader.php             # HTTP GET with redirect checks, IP pinning, size cap, temp file
│   │   ├── BudgetService.php          # daily usage per user, atomic add, expected-size check, 7-day cleanup
│   │   ├── CredentialStore.php        # encrypt/decrypt sign-in details and signing secret via ICrypto
│   │   ├── SignatureVerifier.php      # HMAC-SHA256 over raw body (hash_hmac, hash_equals)
│   │   ├── FileNameSuggester.php      # Content-Disposition parse, URL last segment, "name (2).ext" naming
│   │   ├── TriggerRateLimiter.php     # fixed one-minute window counter per feed in the feeds table
│   │   └── AdminSettings.php          # read/write IAppConfig values with ranges; emits audit events
│   ├── Db/
│   │   ├── Feed.php, FeedMapper.php
│   │   ├── Run.php, RunMapper.php
│   │   └── Usage.php, UsageMapper.php
│   ├── Migration/Version1000Date20261224120000.php   # creates the three tables
│   ├── BackgroundJob/
│   │   ├── SchedulerJob.php           # TimedJob, every 5 min: find due feeds, check creator access, queue runs
│   │   ├── RunFeedJob.php             # QueuedJob(feedId or one-off link payload): executes one run
│   │   └── CleanupJob.php             # TimedJob, daily: usage older than 7 days, runs older than 30 days
│   ├── Listener/
│   │   ├── LoadAdditionalScriptsListener.php   # loads the New menu entry and sidebar tab scripts
│   │   ├── UserChangedListener.php             # account disabled → pause creator's feeds
│   │   ├── UserDeletedListener.php             # account deleted → hand feeds to folder owner
│   │   └── ShareDeletedListener.php            # share removed → check creator access now (fast path)
│   ├── Notification/Notifier.php      # INotifier: link added, run failed, paused, budget reached, creator lost access
│   ├── Activity/
│   │   ├── Provider.php               # folder activity: link added, feed created/edited/paused/resumed/deleted, file updated
│   │   └── Setting.php                # activity setting for feed events
│   ├── Settings/Admin.php             # IDelegatedSettings section in the admin settings
│   └── Exception/
│       ├── AddressRejectedException.php
│       └── ...                        # budget, locked, not-found, invalid-input exceptions
├── src/
│   ├── init.ts                        # addNewFileMenuEntry(addFromLinkEntry); files sidebar tab registration
│   ├── newMenu/addFromLink.ts         # New menu entry, visible only with Upload permission, not on public shares
│   ├── components/
│   │   ├── AddFromLinkDialog.vue      # URL + live address check, name field, "Keep this up to date" options
│   │   ├── FeedForm.vue               # schedule, sign-in type, credentials placeholder, signing secret
│   │   └── FeedList.vue               # list with source host, schedule, last run, next run, creator, actions
│   ├── sidebar/feedsTab.ts            # registerSidebarTab: Feeds tab, enabled for folders the user can manage
│   ├── admin/main.ts + AdminSettings.vue   # admin section: switches, internal hosts list, limits
│   └── **/*.spec.ts                   # Vitest for dialog validation, feed list, form credential rules
├── tests/Unit/
│   ├── Service/AddressGuardTest.php
│   ├── Service/ScheduleCalculatorTest.php
│   ├── Service/BudgetServiceTest.php
│   ├── Service/RunServiceTest.php
│   ├── Service/DownloaderTest.php
│   ├── Service/SignatureVerifierTest.php
│   ├── Service/FileNameSuggesterTest.php
│   ├── Service/TriggerRateLimiterTest.php
│   ├── Service/CredentialStoreTest.php
│   ├── Controller/TriggerControllerTest.php
│   ├── BackgroundJob/SchedulerJobTest.php
│   └── Listener/UserChangedListenerTest.php
└── l10n/, img/, composer-free (no vendor dependencies)

Existing files modified (minimal, one concern each):
- core/shipped.json              # add files_feeds to shippedApps and default-enabled list (FR-065)
- vite.config.ts                 # add the files_feeds bundle entries, as other apps do
- build/autoloaderchecker.sh     # run only, no change; verifies new PHP classes
```

**Structure Decision**: A separate bundled app `apps/files_feeds`, not code inside `apps/files`.

- The feature is large (three tables, two background job types, a public endpoint, admin settings, notifier, activity provider, two frontend contributions). Keeping it out of `apps/files` keeps the Files app's surface stable. It also makes the release-level switch (FR-052/053/065) clear: the app is enabled by default and the admin switches sit in its own section.
- It uses only public `OCP` APIs for the Files contributions (`addNewFileMenuEntry`, `registerSidebarTab`, `LoadAdditionalScripts`). No change to `apps/files` source is needed.
- The Vue entry points follow the existing `apps/files_reminders` and `apps/files_versions` pattern.

## Complexity Tracking

> Constitution Check has no violations. This table records the one structural choice that adds complexity.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New app instead of code in `apps/files` (one more app, one more `shipped.json` entry, one more Vite bundle) | Feature has its own tables, background jobs, public endpoint, admin section and notifier; these would enlarge `apps/files` far beyond its current scope | Placing it in `apps/files` mixes a long-running download service into the core file browser, and makes the feature's switches and failure modes harder to find and to disable |
| Hand-written address guard instead of the global `IRemoteHostValidator` | The global validator uses only the instance-wide `allow_local_remote_servers` flag; FR-038 requires a per-feature internal hosts list and per-hop checks | Enabling `allow_local_remote_servers` would open every internal host to every outbound request in the instance, which FR-038 forbids |
| Use of `@internal` `OC\Net\IpAddressClassifier` | Same classification as the core validator (private, loopback, link-local, reserved ranges) | Re-implementing classification with `filter_var` misses reserved ranges that the core already handles |

## Key Design Decisions

These decisions were made without a reviewer, since nobody was available to answer. Each is also recorded in [research.md](./research.md) with alternatives.

- **D1 New bundled app**: `apps/files_feeds`, enabled by default (see Structure Decision).
- **D2 Download pipeline**: stream to an `ITempManager` file with a byte counter and a size cap. Compare the SHA-256 of the new content with the feed's stored hash. Only then write to the folder. A failed or oversized download never touches the folder, so no partial file remains (FR-007, spec Partial downloads).
- **D3 Replacing the file**: write the new content with `File::putContent()` on the tracked file (found by file id, so moves and renames are followed, FR-013, spec Edge Cases). `files_versions` creates the previous version automatically, so the feed adds no version logic. If `files_versions` is disabled, the file is still replaced but no version is kept (noted as a dependency in the spec).
- **D4 Running a feed**: one row per feed holds `run_state` (`idle`, `queued`, `running`) and `pending_run`. A run starts only by a compare-and-set from `idle` (or `queued`) to `running`. A second request while the feed is queued or running sets `pending_run` and does not add a second job (FR-018, spec Edge Cases).
- **D5 Scheduling**: a 5-minute `TimedJob` finds due feeds (`next_run_at <= now`, not paused, `run_state = idle`), checks the creator's access (SC-007), and queues one `RunFeedJob` per feed. The minimum interval is enforced when `next_run_at` is computed and when the admin raises it (FR-057, FR-059).
- **D6 Address rules and internal hosts**: `AddressGuard` parses the URL (scheme http/https only; userinfo not allowed), resolves A and AAAA records, and classifies each address with the core classifiers. Public hosts are accepted. Private addresses are accepted only if the host matches an entry on the internal hosts list (exact name or domain suffix). Everything else is refused with "This address can't be reached from Nextcloud" (FR-035 to FR-037).
- **D7 Outbound requests**: the request is sent with `nextcloud.allow_local_address = true`, so the core check is skipped and the app's own checks apply. Every redirect hop goes through `AddressGuard` in an `on_redirect` callback (max 5 hops, FR-039). The connect timeout is 30 s and the overall `timeout` is 0 (FR-040). Resolved, already-checked IPs are pinned with `CURLOPT_RESOLVE` to block DNS rebinding between the check and the connection.
- **D8 Sign-in host binding**: Basic or bearer credentials are added only when the request host equals the feed's saved address host. A trigger override on another host, and any redirect to another host, is sent without credentials. Guzzle also drops `Authorization` on cross-host redirects; the app's check does not rely on that alone.
- **D9 Trigger endpoint**: `POST /apps/files_feeds/trigger/{token}` with `#[PublicPage]` and `#[NoCSRFRequired]`. The token is 256-bit from `ISecureRandom`. Order of checks: feed lookup (404 if missing or paused), per-feed rate window (429), signature if a secret is set (401, with brute-force protection), body validation (400 with the reason), then queueing (202). The HMAC is computed over the raw request body with `hash_hmac('sha256', ...)`. The body is read from `php://input` as `ISignatureManager` does.
- **D10 Credentials**: sign-in details and the signing secret are encrypted with `ICrypto::encrypt`. They are never returned by any response, log or audit entry. Responses show only `hasCredentials` and the auth type. An edit without new secrets keeps the stored value; choosing "none" clears it (FR-021, FR-022).
- **D11 Permissions**: every controller action and every run checks the caller's Upload permission (or the creator's, for runs) on the folder through the user's folder before any read or write. Anonymous public-share visitors have no user session, so they are refused by the same check (FR-026).
- **D12 Retention**: usage rows are kept 7 days (FR-045). Run rows are kept 30 days so the Feeds tab and the audit log can show recent results. The spec does not give a run retention; this value is a choice to confirm.
- **D13 Logging and audit of addresses**: the audit log and logs record the address without userinfo and without the query string, because signed object-store URLs carry secrets in the query. The spec asks for "the address" (FR-061); this is a deliberate reduction to host plus path. To confirm.
- **D14 Lifecycle**: account disabled → pause (`UserChangedEvent` with feature `enabled`). Account deleted → hand the feed to the folder's current owner, keep the schedule (`UserDeletedEvent`). Share removed → immediate access check (`ShareDeletedEvent`). The 5-minute sweep repeats the access check, so the 10-minute bound holds even when an event is missed. Upload permission removed by a share update is caught by the sweep, because no share-update event is used (FR-047, SC-007).
- **D15 Locks**: `putContent()` throws `LockedException` for a file locked by someone else. That becomes a `failed` run with the reason "file is locked". A pre-check with `ILockManager::isLocked()` fails fast before the download; the write stays the authority (FR-051).
- **D16 Audit and activity**: feed operations and admin setting changes are dispatched as `CriticalActionPerformedEvent`, which `admin_audit` already records (FR-058, FR-061). Folder activity uses `OCP\Activity\IManager` with the folder as the object (FR-060).
- **D17 Notifications**: `INotifier` with the five subjects in FR-062. Delivery uses the existing notifications app channel; no new channel (spec Assumptions).

## Open Points for Review

These are gaps in the spec or choices the plan makes that a reviewer should confirm before tasks are generated:

1. Folder owner disabled or deleted (spec Assumptions): no handover is defined. The plan keeps feeds where they are and writes under existing storage rules, as the spec says. Confirm whether a notification to the folder members is wanted.
2. Run retention of 30 days (D12) and address redaction in audit (D13) are not in the spec.
3. Trigger rate limit (D9) counts requests before the signature check. An unsigned flood can exhaust a feed's window and block valid callers. Alternative: count only verified requests, at the cost of unauthenticated HMAC work.
4. Proxy configuration (FR-040): when a proxy is set, the proxy resolves the destination, so IP pinning (D7) does not apply. Those requests rely on the hostname check only. Document this as a residual risk for administrators.
5. Spec Assumptions "Sign-in host binding" and "Security note" (D8): implemented as the spec states, but the PRD does not allow it, so this needs security review.
6. Reuse of the stored address check (FR-034): runs use the stored network class for the gate and still re-resolve and pin at connect time. This is stricter than "runs reuse the check result" and should be confirmed.

## Phase Outputs

- [research.md](./research.md): decisions, rationale, and alternatives for D1 to D17.
- [data-model.md](./data-model.md): tables, entities, state transitions.
- [contracts/feeds-api.md](./contracts/feeds-api.md): session-authenticated HTTP API.
- [contracts/trigger-api.md](./contracts/trigger-api.md): public trigger endpoint.
- [quickstart.md](./quickstart.md): live-instance validation steps.
