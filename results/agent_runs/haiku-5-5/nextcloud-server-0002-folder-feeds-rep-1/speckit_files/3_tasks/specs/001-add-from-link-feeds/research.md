# Research: Add from Link and Folder Feeds

**Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md)

The spec has no `[NEEDS CLARIFICATION]` markers. The unknowns that came out of the Technical Context were resolved by reading the existing server code. Findings and the decisions taken follow. The decisions are numbered as in plan.md.

## Findings from the codebase

| Area | What exists | Where |
|---|---|---|
| Outbound HTTP | `IClientService` wraps Guzzle. A per-request option `nextcloud.allow_local_address` skips the core local-address check. Redirects are checked only when that option is false (`addRedirectHostCheck`). Proxy is applied from `proxy`/`proxyuserpwd`/`proxyexclude`. Default timeout is `DEFAULT_REQUEST_TIMEOUT`, which callers can override | `lib/private/Http/Client/Client.php` |
| Global local-host rule | `IRemoteHostValidator` (`RemoteHostValidator`) returns true for everything when `allow_local_remote_servers` is set, and otherwise blocks local hostnames and local IPs | `lib/private/Security/RemoteHostValidator.php`, `lib/public/Security/IRemoteHostValidator.php` |
| Address classification | `IpAddressClassifier::isLocalAddress()` and `HostnameClassifier::isLocalHostname()`. Both are marked `@internal` | `lib/private/Net/` |
| Background jobs | `TimedJob` (interval), `QueuedJob` via `IJobList`, `IParallelAwareJob`. Used by `files_reminders`, `files` | `lib/public/BackgroundJob/`, `apps/files_reminders/lib/BackgroundJob/` |
| File writes and versions | `BeforeNodeWrittenEvent`/`NodeWrittenEvent` drive `files_versions` (`FileEventsListener`). `File::putContent()` on the node triggers a version of the previous content | `apps/files_versions/lib/Listener/FileEventsListener.php`, `lib/public/Files/File.php` |
| Locks | `ILockManager::isLocked()`/`acquireLock()`. `LockedException` and `ManuallyLockedException` in `OCP\Lock` | `lib/public/Files/Lock/ILockManager.php`, `lib/public/Lock/` |
| Temp files | `ITempManager::getTemporaryFile()` | `lib/public/ITempManager.php` |
| Names | `Folder::getNonExistingName()` for "name (2).ext" | `lib/public/Files/Folder.php` |
| Files New menu | `addNewFileMenuEntry()` from `@nextcloud/files`, with `enabled(context)` checking `Permission.CREATE` | `apps/files/src/init.ts`, `apps/files/src/newMenu/newFolder.ts` |
| Files sidebar | `registerSidebarTab()` from `@nextcloud/files`, with `enabled({node})` and `onInit`. Also `LoadSidebar` event on the PHP side | `apps/files_versions/src/sidebar_tab.ts`, `apps/files/lib/Event/LoadSidebar.php` |
| Rate limiting | `ILimiter::registerAnonRequest()` and `registerUserRequest()` are per requester, not per resource. Attributes `#[AnonRateLimit]`, `#[UserRateLimit]`, `#[BruteForceProtection]` | `lib/public/Security/RateLimiting/ILimiter.php`, `lib/public/AppFramework/Http/Attribute/` |
| Public endpoints | `#[PublicPage]`, `#[NoCSRFRequired]` | `lib/public/AppFramework/Http/Attribute/` |
| Raw request body | `ISignatureManager` reads `php://input` when no body is given | `lib/public/Security/Signature/ISignatureManager.php` |
| Encryption | `ICrypto::encrypt()`/`decrypt()` | `lib/public/Security/ICrypto.php` |
| App config | `IAppConfig` with typed getters/setters and a `sensitive` flag | `lib/public/AppFramework/Services/IAppConfig.php` |
| Admin audit | `CriticalActionPerformedEvent(message, params, obfuscate, operation)` is recorded by `admin_audit`'s `CriticalActionPerformedEventListener` | `lib/public/Log/Audit/CriticalActionPerformedEvent.php`, `apps/admin_audit/lib/Listener/` |
| Users and shares | `UserChangedEvent` (feature `enabled`), `UserDeletedEvent`, `ShareDeletedEvent`. No share-update event | `lib/public/User/Events/`, `lib/public/Share/Events/` |
| Activity, notifications | `OCP\Activity\IManager` with providers and settings. `OCP\Notification\IManager` with `INotifier` | `lib/public/Activity/`, `lib/public/Notification/` |
| Timezone | `default_timezone` system value | `lib/private/DateTimeZone.php` |
| Bundled-app structure | `apps/files_reminders`: `appinfo/`, `lib/{AppInfo,BackgroundJob,Controller,Db,Listener,Migration,Notification,Service}`, `src/`, `tests/` | `apps/files_reminders/` |
| Shipped apps | `core/shipped.json` lists default-enabled apps | `core/shipped.json` |
| Build | Vite entries listed explicitly per app | `vite.config.ts` |
| Tooling | PHP 8.3; Vue 3.5; Vitest; Playwright; `build/autoloaderchecker.sh` | `composer.json`, `package.json`, `build/` |

## Decisions

### D1: New bundled app `apps/files_feeds`

- **Decision**: Create `apps/files_feeds`, listed in `core/shipped.json` so it is on by default (FR-065).
- **Rationale**: The feature has its own storage, jobs, public endpoint, admin section and notifier. The Files app contributes through public APIs only.
- **Alternatives considered**: Put the code in `apps/files` (rejected: enlarges the core file browser's surface and mixes concerns). Put it in a separate repository (rejected: the spec says bundled apps in this repository are in scope).

### D2: Download into a temp file, then commit

- **Decision**: Stream the response into an `ITempManager` file while counting bytes and stopping at the maximum size. Hash the file with SHA-256. Write to the folder only after the download has succeeded.
- **Rationale**: FR-007 and FR-006 require no partial file in the folder, and the content hash is needed for FR-014 (unchanged means no new version).
- **Alternatives considered**: Stream straight into the destination node (rejected: a failed download would leave a partial file or require delete-on-failure, and versions would already have been written). Compare with the existing file's bytes (rejected: costs a full read of the stored file each run; the stored hash is enough because the feed is the only writer).

### D3: Replace in place by file id, rely on `files_versions`

- **Decision**: Keep the tracked file's `fileid` on the feed. Find the node by id in the folder's mount (`IRootFolder::getFirstNodeByIdInPath` or `getByIdInPath`). Write with `File::putContent()`.
- **Rationale**: FR-013 requires the same identity to keep share links and open documents working. Tracking by id also satisfies the edge case where the file was moved or renamed. `files_versions` creates the previous version on write, so the feed needs no version code.
- **Alternatives considered**: Delete and recreate (rejected: breaks share links and open documents, against SC-003). Track by path (rejected: the spec's edge case requires identity).

### D4: One run at a time per feed, by compare-and-set on the feed row

- **Decision**: Columns `run_state` (`idle`, `queued`, `running`) and `pending_run` on the feed. A run request uses one conditional `UPDATE`:
  - from `idle` to `queued` and enqueue one job;
  - if the state is `queued` or `running`, set `pending_run = true` and enqueue nothing.
  - When a run finishes, if `pending_run` is set, it runs once more and the flag is cleared. Otherwise the state returns to `idle`.
- **Rationale**: FR-018 and the spec's edge cases (Run now during a scheduled run, trigger while queued). A row-level compare-and-set works across several background workers and does not need a file lock or a cache.
- **Alternatives considered**: `ILockingProvider` (rejected: a distributed lock adds a dependency on a cache backend that small instances may not have, and the spec only needs a single flag). A per-feed `IJobList` uniqueness check (rejected: `IJobList` has no such guarantee for arbitrary arguments).

### D5: Scheduling with a 5-minute sweep

- **Decision**: `SchedulerJob` (`TimedJob`, 300 s) selects `next_run_at <= now`, not paused, `run_state = idle`, in batches. For each, it checks the creator's access (D14), sets `queued` and enqueues `RunFeedJob`. Next run times use `default_timezone` (see D15). The minimum interval clamps `next_run_at` against `last_run_at + min_interval`.
- **Rationale**: SC-002 allows 10 minutes. A 5-minute sweep leaves room for queue latency. Clamping in one place covers both the spec's minimum interval and the admin's raise (FR-059).
- **Alternatives considered**: One timed job per feed (rejected: does not scale and cannot be edited at runtime). Cron via the system crontab (rejected: the repository's apps use `TimedJob`).

### D6: Address rules with the core classifiers

- **Decision**: `AddressGuard` accepts only `http` and `https` with a host and no userinfo. For a host name it resolves A and AAAA with `dns_get_record`. For an IP literal it uses the literal. It classifies each address with `OC\Net\IpAddressClassifier` and `OC\Net\HostnameClassifier`. "Public" means no address is local. "Internal" means at least one address is local and the host matches the internal hosts list (exact name or domain suffix). Anything else is refused.
- **Rationale**: The core rule (`allow_local_remote_servers`) is all-or-nothing, and FR-038 forbids using it for feeds. The core classifiers already cover reserved and private ranges, so the app does not need its own list.
- **Alternatives considered**: `filter_var` with `FILTER_FLAG_NO_PRIV_RANGE|FILTER_FLAG_NO_RES_RANGE` (rejected: misses ranges the core covers). Use `IRemoteHostValidator` with the global flag (rejected, see above). Depend on the `@internal` classes (accepted with a note: they live in this repository, and a change to them would be tested by the same CI).

### D7: Outbound requests with per-hop checks and IP pinning

- **Decision**:
  - Pass `nextcloud.allow_local_address = true` so the core check is skipped for this request. The app's `AddressGuard` is then the only check.
  - Set `allow_redirects` to max 5 and provide `on_redirect` to run `AddressGuard` on each hop.
  - Set `connect_timeout` to 30 s and `timeout` to 0.
  - Set `stream` and `sink` to the temp file. Use a `progress`-based or chunked check to abort at the size cap.
  - Pin the addresses checked in this run with `curl` option `CURLOPT_RESOLVE`, so the connection goes to the addresses that were checked.
- **Rationale**: FR-039, FR-040 and FR-035 to FR-037. Pinning blocks DNS rebinding between the check and the connection.
- **Alternatives considered**: Check only the URL, not the connection (rejected: a rebinding attack would bypass it). Rely on the core `addRedirectHostCheck` (rejected: it runs with the global flag and cannot know the internal hosts list).
- **Limit**: With an outbound proxy configured, the proxy resolves the host, so pinning does not apply (Open Point 4 in plan.md).

### D8: Credentials bound to the saved host

- **Decision**: Basic or bearer credentials are sent only when the request's host equals the feed's saved address host. Trigger overrides on another host are fetched without credentials. A redirect hop to another host is sent without credentials. Guzzle's own removal of `Authorization` on cross-host redirects is not relied on alone.
- **Rationale**: Spec Assumptions "Sign-in host binding" and the security note. Avoids sending secrets to hosts the admin never configured.
- **Alternatives considered**: Send credentials on every request as the PRD describes (rejected: spec decision, leaks credentials to other hosts). Forbid trigger overrides when credentials exist (rejected: the spec's US4 says override still works, without credentials).

### D9: Trigger endpoint and per-feed rate window

- **Decision**: `TriggerController::run(string $token)` with `#[PublicPage]`, `#[NoCSRFRequired]`, `#[BruteForceProtection]` on the 401 path. Order of checks:
  1. Feed by token. Missing or paused: 404.
  2. Per-feed window (fixed one-minute window stored in the feed row, incremented with a conditional `UPDATE`). Over 30: 429. This counts every request.
  3. Signature if the feed has a secret: HMAC-SHA256 over the raw body, header compared with `hash_equals`. Wrong or missing: 401.
  4. Optional body: `url` and `file_name`. Address rules apply to `url`. Refused: 400 with the reason.
  5. Queue the run and return 202.
- **Rationale**: FR-031, FR-032, FR-030, FR-029. A DB counter gives per-feed limits without a cache backend. `ILimiter` is per requester and cannot express a per-feed limit.
- **Alternatives considered**: `#[AnonRateLimit]` (rejected: per IP, not per feed). Cache counter (rejected: needs a distributed cache). Count only verified requests (Open Point 3).

### D10: Credential storage and redaction

- **Decision**: `CredentialStore` encrypts with `ICrypto`. Responses return `hasCredentials` and the auth type only. Logs and audit entries never include credentials. Addresses in logs and audit entries are reduced to scheme, host and path (D13).
- **Rationale**: FR-021 and FR-022. Signed object-store URLs carry secrets in the query string.
- **Alternatives considered**: Store credentials in `IAppConfig` with `sensitive` (rejected: that is for instance-wide values, not per feed). Keep full URLs in the audit (rejected: leaks signed query strings).

### D11: Permission checks before each operation

- **Decision**: Controllers resolve the folder through the caller's user folder and check `Permission.CREATE` (Upload) before any change. Runs check the creator's Upload permission on the folder before the download starts and again before the write. Public-share sessions have no user session and fail the same check.
- **Rationale**: AGENTS.md ("before the operation, never only in the UI"). FR-026 and FR-047.
- **Alternatives considered**: Check only in the UI (rejected by AGENTS.md). Check only at the start of a run (rejected: permission can change during a 2 GB download).

### D12: Retention

- **Decision**: Usage rows are kept 7 days (FR-045). Run rows are kept 30 days.
- **Rationale**: FR-045 sets 7 days for usage only. A run history is needed for the Feeds tab and audit; 30 days is a choice to confirm.
- **Alternatives considered**: Keep runs forever (rejected: unbounded growth). Keep runs 7 days, as usage (rejected: the Feeds tab would lose the history that US3 asks for).

### D13: Address redaction in audit and logs

- **Decision**: Record scheme, host and path. Drop userinfo and query string.
- **Rationale**: Security. Spec FR-061 asks for "the address"; this reduces it.
- **Alternatives considered**: Full address (rejected, see D10).

### D14: Lifecycle through events and a sweep

- **Decision**:
  - `UserChangedEvent` with feature `enabled` false → pause the user's feeds with reason "creator account disabled", notify the folder members.
  - `UserDeletedEvent` → set the creator to the folder's current owner, keep schedule, do not pause.
  - `ShareDeletedEvent` → run the access check for feeds created by the share's recipient in that folder (fast path).
  - `SchedulerJob` repeats the access check for every due feed every 5 minutes (covers a missed event, and an Upload permission change, which has no event).
- **Rationale**: SC-007 (10 minutes). Events give immediate reaction where they exist, the sweep covers the rest.
- **Alternatives considered**: Listen for share updates (rejected: no event exists in `OCP\Share\Events`). Check on every run only (rejected: a paused-but-not-yet-due feed would keep bringing files for up to its whole interval).

### D15: Time zone and scheduled times

- **Decision**: "Every day at" and "every week on" use `default_timezone` (`DateTimeZone` in `lib/private/DateTimeZone.php`). Stored times are wall-clock times with a day of week; `next_run_at` is stored as UTC.
- **Rationale**: Spec Assumptions "Time zone for scheduled times".
- **Alternatives considered**: Per-user time zone (rejected: the spec fixes the instance default).

### D16: Locks

- **Decision**: Pre-check with `ILockManager::isLocked()` before the download. The write relies on `LockedException`. Either outcome makes the run `failed` with the reason "file is locked".
- **Rationale**: FR-051. Fails fast without a wasted download, and the write is authoritative because a lock can appear during the download.
- **Alternatives considered**: Only the pre-check (rejected: race). Only the write error (accepted as the authoritative path; the pre-check is an optimisation).

### D17: Activity, notifications, audit

- **Decision**:
  - Folder activity through `OCP\Activity\IManager` with the folder as object (FR-060).
  - Notifications through `INotifier` (FR-062), using the existing channel.
  - Feed and admin changes dispatched as `CriticalActionPerformedEvent` (FR-058, FR-061). Runs are logged as audit events with feed id, redacted address, bytes, result and trigger source.
- **Rationale**: Reuses the existing surfaces named in the spec's Dependencies.
- **Alternatives considered**: A custom audit table (rejected: the spec says the admin audit log).

### D18: Frontend integration

- **Decision**: New menu entry via `addNewFileMenuEntry`, hidden for public shares and users without Upload permission. Feeds tab via `registerSidebarTab`, enabled for folders the user can manage. "Keep this up to date" hidden for group folders and external mounts (FR-064). Admin section via `IDelegatedSettings`. No Smart Picker, reference widget or public-share UI, because the spec does not require any.
- **Rationale**: AGENTS.md requires wiring in every context where the component appears. The public share context is covered by hiding the entries, and the trigger endpoint is the only public surface.
- **Alternatives considered**: A custom page outside the Files app (rejected: spec FR-063 requires the default Files view).

## Resolved unknowns

| Unknown from Technical Context | Resolution |
|---|---|
| Where the feature lives | D1 |
| How to restrict internal hosts without the global flag | D6, D7 |
| How to keep one run per feed | D4 |
| How to keep no partial file | D2 |
| How to keep share links and versions | D3 |
| Per-feed rate limit | D9 |
| Time zone | D15 |
| Locking | D16 |
| Signing | D9 (`hash_hmac`, `hash_equals`, raw body from `php://input`) |
| Test commands | plan.md Technical Context (`autotest.sh`, Vitest) |
