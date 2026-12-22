# Research: Add from Link and Folder Feeds

**Feature**: `001-folder-feeds` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Each entry resolves an open technical question from the plan's Technical Context. Nobody was available to answer questions, so every decision below was made by the planner and is recorded with its rationale and the alternatives considered.

---

## R1. Where the feature lives

- **Decision**: Implement everything inside the bundled `files` app (`apps/files`), PHP namespace `OCA\Files\…`, with feed-specific classes grouped under `OCA\Files\Feeds\…` plus the conventional `Controller`, `BackgroundJob`, `Listener`, `Migration`, `Activity`, `Notification` and `Settings` folders. No new app, no new public `OCP` API.
- **Rationale**: The spec requires the feature to live in the Files app (Assumptions). The Files app already owns the *New* menu, sidebar tabs, admin settings page (`SettingsAdmin.vue`), Notifier, Activity provider and background jobs. Keeping it there avoids a new public API surface that would need long-term support.
- **Alternatives considered**: A separate app (`files_feeds`) – rejected: spec says no new app, and a separate app could not be "on by default" without extra shipping work. Adding `OCP` interfaces – rejected: no other app needs to consume feeds in this release (YAGNI).

## R2. Outbound HTTP and the network-safety rules (FR-025 – FR-027, FR-036)

Findings in the codebase:

- `OCP\Http\Client\IClientService` / `OC\Http\Client\Client` already sets the crawler user agent (`Nextcloud-Server-Crawler/<version>`), proxy settings (`proxy`, `proxyuserpwd`, `proxyexclude`), CA bundle and HTTP/2 defaults.
- Its built-in protection (`OC\Http\Client\DnsPinMiddleware`, `OC\Security\RemoteHostValidator`, `OC\Net\IpAddressClassifier`, `OC\Net\HostnameClassifier`) treats *all* non-public addresses alike and is either fully on or fully off (`allow_local_remote_servers`). It also treats host names with TLDs such as `.internal`, `.lan`, `.corp` and single-label hosts as local. It cannot express "private allowed only for listed hosts, loopback/link-local/unspecified never".
- The client skips its own DNS pinning and redirect checks when a request passes `['nextcloud' => ['allow_local_address' => true]]`.

- **Decision**: Add a feed-specific guard, `OCA\Files\Feeds\Net\AddressGuard`, and a fetcher, `OCA\Files\Feeds\Net\SourceFetcher`, that still use `IClientService` (so user agent and proxy handling stay as they are), but:
  1. Accept only `http`/`https` URLs without embedded `user:pass@` (embedded credentials are refused with a message pointing to the sign-in fields).
  2. Resolve the host themselves (A/AAAA/CNAME via `dns_get_record`, the same strategy as `DnsPinMiddleware`; IP literals are used directly) and classify **every** resolved address:
     - loopback, link-local (incl. `169.254.169.254` and `fe80::/10`), unspecified, multicast, broadcast and reserved → always refused;
     - private / CGNAT / unique-local (incl. IPv4 mapped/NAT64 forms, via `OC\Net\IpAddressClassifier::getMappedIpv4()` and `isLocalAddress()`) → allowed only if the host name matches the internal hosts list;
     - public → allowed. A host name that `HostnameClassifier` considers local (e.g. `*.internal`, single label) but that is not on the list is refused even if it resolves publicly.
  3. Pin the connection to the checked addresses with `curl` option `CURLOPT_RESOLVE` (`host:port:ip[,ip]`) and pass `nextcloud.allow_local_address = true` so core's all-or-nothing check does not interfere (FR-027: the result is independent of `allow_local_remote_servers`).
  4. Restrict curl to HTTP(S) (`CURLOPT_PROTOCOLS_STR = "http,https"`, `CURLOPT_REDIR_PROTOCOLS_STR` likewise).
  5. Disable Guzzle's automatic redirects (`allow_redirects = false`) and follow up to 5 redirects manually, running the full check and pinning again for each hop; a sixth redirect fails the run.
  6. Send sign-in headers only while the request's (scheme, host, port) equals the feed's saved source and never after an `https` → `http` downgrade (FR-016).
  7. `connect_timeout = 30`, `timeout = 0` (no overall limit), plus a low-speed abort (`CURLOPT_LOW_SPEED_LIMIT = 1` byte/s for `CURLOPT_LOW_SPEED_TIME = 120` s) so a stalled server does not hold a worker forever while "data keeps arriving" remains unlimited.
- **Internal hosts list matching**: entries are host names or `*.suffix`; both sides are lower-cased, converted with `idn_to_ascii`, and a trailing dot is removed. `*.example.internal` matches any depth of subdomain (`a.b.example.internal`) but not `example.internal` itself (add it separately). IP literals and CIDR ranges are not accepted in the list (validation error) because the spec defines the list in terms of host names.
- **Proxy**: when a proxy applies to the request (not in `proxyexclude`), curl connects to the proxy and `CURLOPT_RESOLVE` cannot pin the target. The guard still resolves and checks the host locally before each request and hop. Residual risk (proxy resolves differently) is documented for admins in the admin docs follow-up: internal hosts should be added to `proxyexclude`. This is recorded as a known limitation rather than refusing all feeds behind a proxy.
- **Rationale**: Reuses the existing client and IP classification code instead of re-implementing them (AGENTS.md: reuse helpers), while meeting the three-way rule set and "connect to the address that was checked" (FR-026, SC-006).
- **Alternatives considered**:
  - Extending core `Client`/`DnsPinMiddleware` with a per-request allowlist option – more general but changes a security-critical core component used by every app; deferred to a possible follow-up once the feed implementation has proven the approach.
  - Toggling `allow_local_remote_servers` at runtime – violates FR-027.
  - Guzzle `stream => true` – rejected: Guzzle routes streaming requests through its PHP-stream handler, which ignores `CURLOPT_RESOLVE`, breaking DNS pinning. A custom sink (R4) keeps the curl handler.

## R3. Pre-check when the address is entered (FR-003, FR-004)

- **Decision**: `POST …/link/check` runs the address guard, then a `HEAD` request (falling back to `GET` with `Range: bytes=0-0` when the source answers `405`/`501` to `HEAD`) through the same fetcher, with the same redirect and sign-in rules. It returns reachability, the reason code if not reachable, the suggested file name (from `Content-Disposition`, else the last URL path segment, sanitised with `OCP\Files\IFilenameValidator::sanitizeFilename()`, else `download`) and the announced size. The pre-check is rate limited per user (`#[UserRateLimit(limit: 30, period: 60)]`).
- **Rationale**: Shows the result "before anything is downloaded" and drives the dialog's name suggestion.
- **Alternatives**: Pure client-side check – impossible (browser cannot see internal network rules, CORS).

## R4. Streaming download, size and budget enforcement (FR-006, FR-035, SC-008)

- **Decision**: Download with the curl handler into a custom PSR-7 sink stream `OCA\Files\Feeds\Transfer\LimitedSink` that wraps a temporary file from `OCP\ITempManager`, and on every `write()`:
  - adds the chunk to an incremental `hash_init('sha256')` context (content fingerprint for FR-010),
  - checks `bytes + chunk ≤ maxFileSize`,
  - reserves the chunk against the person's daily budget with a single conditional `UPDATE … SET bytes = bytes + :n WHERE user_id = :u AND day = :d AND bytes + :n <= :budget` (insert-on-first-use),
  - returns `0` (curl aborts with a write error) when either limit is hit and records the reason (`too_large`, `budget_reached`).
  Guzzle's `on_headers` callback refuses the response before any body byte when the status is not 2xx or the announced `Content-Length` exceeds the max size or the remaining budget. The temporary file is always removed in a `finally` block, so no partial file ever reaches the folder.
- **Expected size for the pre-run budget check** = announced size, else the feed's `last_size`, else 0 (FR-035).
- **Rationale**: The conditional `UPDATE` makes the budget atomic across parallel workers, so the overshoot is bounded by one chunk (SC-008). Writing to a temp file first means the folder only ever sees complete content (FR-006, edge case "out of quota").
- **Alternatives**: Counting after download – rejected (budget could be exceeded by a full file). Writing directly into the target file – rejected (partial content, versions created for failed runs).

## R5. Writing the file (FR-005, FR-010, FR-011, FR-031)

- **Decision**: All writes happen through the **creator's** user folder view: `IUserSession::setVolatileActiveUser($creator)` (pattern already used by `OCA\Files\BackgroundJob\SanitizeFilenames`) and `IRootFolder::getUserFolder($creatorId)->getFirstNodeById($folderId)`. This applies the creator's share permissions, quota of the folder owner, file access control (workflow) rules, versions, trash bin and locking exactly like an upload by the creator.
  - First write / one-off link: `Folder::getNonExistingName($name)` for the "keep both" name (`name (2).ext`), then `Folder::newFile($name, $stream)`.
  - Later runs: compare the run's SHA-256 with `last_content_hash`; if equal → no write ("unchanged"). Else fetch the node by stored `file_id` only (never by name), take an exclusive lock (`ILockingProvider::LOCK_EXCLUSIVE` via `$node->lock()`), `putContent($stream)` – versions are created by `files_versions` as for any overwrite; file id and share links stay. A `LockedException` maps to result `file_locked`, `NotEnoughSpaceException`/quota → `no_space`, `ForbiddenException`/access control → `forbidden`.
  - Trigger-supplied file name: validated with `IFilenameValidator::validateFilename()` and rejected if it contains `/`, `\`, is `.`/`..`, or exists in the folder as another node; the rename is `$file->move($folder->getPath() . '/' . $name)` performed after a successful download in the same run.
- **Rationale**: Satisfies FR-031 ("exactly as a file uploaded by the feed's creator would be") with existing infrastructure, and FR-011 (only ever touches `file_id`).
- **Alternatives**: Writing via the owner's view (PRD) – rejected in the spec (Assumptions) because it bypasses the creator's permissions.

## R6. Scheduling and execution (FR-009, FR-019, SC-002, SC-005)

- **Decision**:
  - `OCA\Files\BackgroundJob\FeedScheduler` – `TimedJob`, interval 300 s, `TIME_SENSITIVE`, registered in `appinfo/info.xml`. Selects feeds with `next_run_at <= now`, not paused, master switches on; for each enqueues `RunFeed` (if not already pending) and advances `next_run_at`. Also performs housekeeping: removes usage rows older than 7 days, removes stale one-off import rows, and deletes feeds whose folder no longer exists anywhere (not even in the trash bin).
  - `OCA\Files\BackgroundJob\RunFeed` – `QueuedJob` with argument `{feedId, start, actor?, ip?, url?, name?}`, enqueued by the scheduler, *Run now*, trigger calls and creation (first run). Parallel runs of **different** feeds are allowed (separate queued jobs).
  - `OCA\Files\BackgroundJob\ImportLink` – `QueuedJob` with argument `{importId}` for *Add from link*.
  - **Single run per feed** (FR-019): a run claims the feed with an atomic `UPDATE files_feeds SET run_state='running', run_heartbeat=:now WHERE id=:id AND (run_state<>'running' OR run_heartbeat < :staleBefore)`; if 0 rows, the job exits. The heartbeat is refreshed by the sink at most every 30 s; a claim older than 10 min without heartbeat is considered dead. **At most one follow-up**: enqueue paths set `run_pending=true` atomically (`WHERE run_pending = false`); if already pending, the call is acknowledged without queuing another job (the earlier pending run's parameters win).
  - Next-run computation in `OCA\Files\Feeds\Schedule` using the creator's time zone (`core/timezone` user config, else instance default) via `DateTimeImmutable` with that `DateTimeZone` (DST-safe); "Every hour" uses the minute of creation.
- **Rationale**: Uses the existing background-job system (spec Assumptions). With the recommended 5-minute system cron, due feeds are enqueued within one cron cycle and executed in the same `cron.php` invocation, meeting FR-009/SC-002. Trigger calls add the queued job directly, so they do not wait for the scheduler tick (FR-022, SC-005: queued within the HTTP request).
- **Alternatives**: One `TimedJob` per feed – rejected: `TimedJob` intervals are fixed seconds and cannot express "daily at 07:00 in Europe/Berlin"; thousands of job rows. Running downloads inside the scheduler – rejected: one slow download would block all other feeds.

## R7. Secrets: sign-in, signing secret, trigger token (FR-014, FR-020, FR-023)

- **Decision**:
  - Sign-in (`basic` username+password or `token` bearer token) and the signing secret are stored as `OCP\Security\ICrypto::encrypt()` ciphertext in the feed row (instance secret–based). They are never included in any API response, Activity, audit log, log line or exception message; API responses expose only `authType` and `hasSigningSecret`.
  - Trigger token: 32 bytes from `ISecureRandom` (`CHAR_ALPHANUMERIC`, 43 chars). Stored as `sha256` hash (indexed, used for lookup with `hash_equals` on the fetched row) **and** ICrypto ciphertext (so members can copy it again in the Feeds tab). Regenerate replaces both.
  - Signature scheme: headers `X-Nextcloud-Feed-Timestamp: <unix seconds>` and `X-Nextcloud-Feed-Signature: sha256=<hex HMAC-SHA256(secret, timestamp + "." + rawBody)>`; verified with `hash_equals`; `|now - timestamp| ≤ 300 s`.
- **Rationale**: `ICrypto` is the standard for app-level encrypted columns; `ICredentialsManager` is per-user and would tie the credentials to the creator, which conflicts with take-over (FR-017) and pause-on-deletion (FR-030). The HMAC format mirrors widely used webhook conventions (GitHub/Stripe), easy to produce from a CI shell (`openssl dgst -sha256 -hmac`).
- **Alternatives**: Storing the token only hashed – rejected because FR-020/FR-037 require copying it from the Feeds tab later. Bearer header instead of token in the URL – rejected: the spec defines a callable "trigger address".

## R8. Trigger endpoint, throttling and "not found" (FR-020 – FR-024)

- **Decision**: Non-OCS controller `FeedTriggerController::trigger(string $token)` at `POST /index.php/apps/files/api/v1/feeds/trigger/{token}` with `#[PublicPage]`, `#[NoCSRFRequired]`, `#[FrontpageRoute]`, `#[AnonRateLimit(limit: 120, period: 60)]` (per client IP and route), `#[BruteForceProtection(action: 'files_feed_trigger')]` (unknown/paused/deleted → `throttle()` + 404 to slow enumeration). Per-feed limit via `OCP\Security\RateLimiting\ILimiter::registerAnonRequest('files_feed_trigger_' . $feedId, 30, 60, 'feed')` (a constant pseudo-IP so the bucket is per feed regardless of client). Responses: `202 {"status":"queued"}`, `400` (invalid body/url/name), `401` (signature), `404` (unknown/paused/deleted/feature off), `429`.
- Body: optional JSON `{"url": "...", "name": "..."}` (empty body allowed). The signature is computed over the raw body as received (`php://input`), which `IRequest` exposes.
- **Rationale**: OCS would require an `OCS-APIRequest` header and wrap responses, which complicates one-line `curl` use (SC-005). `PublicPage` + `NoCSRFRequired` is the established pattern for webhook-style endpoints.
- **Alternatives**: OCS public endpoint – rejected for usability. Only IP-based limiting – rejected: FR-024 requires a per-feed limit.

## R9. Permissions (FR-001, FR-013, FR-028, FR-029, FR-033)

- **Decision**: `OCA\Files\Feeds\FeedPermissionService` centralises all checks, executed in the controller/service **before** the operation (AGENTS.md):
  - *Add from link*: logged-in user, folder resolved in the user's own folder view (`getUserFolder($uid)->getFirstNodeById()`), `isCreatable()`; storage must not be a federated share (`instanceOfStorage(\OCA\Files_Sharing\External\Storage::class)`), per-user-key encryption must not be active (encryption enabled and `encryption/useMasterKey` not `1`).
  - *Feeds* (view/create/edit/run/pause/resume/delete): additionally `isUpdatable()` (create+update = "Allow upload and editing"), and not on a team folder (`GroupFolders` mount) or external storage (`files_external` mount provider), checked via `IMountPoint::getMountProvider()`/`getMountType()`.
  - Run-time (FR-029): the runner checks `IUserManager::get($creatorId)?->isEnabled()` and the same feed permissions through the creator's view before fetching; failure → pause with reason `creator_lost_access`.
  - Not-a-member and read-only callers receive `404` for feed IDs (do not reveal existence).
  - Public share pages: the frontend never registers the entry (`isPublicShare()`), and all OCS endpoints are `#[NoAdminRequired]` (login required), so public visitors are refused server-side.
- **Rationale**: Single place for the rule; resolves the node in the *acting* user's view so share permission masks apply.

## R10. Lifecycle events (FR-030, FR-032, US6)

- **Decision**: `OCA\Files\Listener\FeedLifecycleListener` registered in `Application::register()` for:
  - `OCP\Share\Events\ShareDeletedEvent`, `OCP\Group\Events\UserRemovedEvent`, `OCP\User\Events\UserChangedEvent` (feature `enabled` → false), `OCP\User\Events\BeforeUserDeletedEvent` → re-check feeds whose creator is affected; pause with `creator_lost_access` and notify members.
  - `OCP\Files\Events\Node\NodeDeletedEvent` → if the node is a feed file: delete the feed; if a feed folder (or ancestor) moved to the trash: pause with `folder_trashed` (hard deletes are cleaned by the scheduler housekeeping).
  - `OCP\Files\Events\Node\NodeRenamedEvent` → if a feed file left its folder: pause with `file_moved_out`; rename inside the folder needs no action (file id unchanged). Folder moves need no action (folder id unchanged).
  - There is no public "share permissions updated" or "share expired" event; these paths are covered by the mandatory run-time check (FR-029, US6 scenario 3), which pauses before the next fetch.
- **Rationale**: Event-driven pausing gives prompt notifications; the run-time check guarantees SC-009 regardless of missed events.

## R11. Activity, notifications, audit (FR-038 – FR-040)

- **Decision**:
  - Activity: new provider `OCA\Files\Activity\FeedProvider` (app `files`, type `files_feeds`), setting `OCA\Files\Activity\Settings\FeedChanged` (stream on, mail off by default), registered in `info.xml`. Events are published for every user who currently has feed permission on the folder (owner + `IShareManager::getAccessList($folder)` users, filtered through FR-028 permission), affected object = folder. "File updated by a feed" names feed, file and creator. Unchanged runs produce no Activity (SC-010).
  - Notifications: extend `OCA\Files\Notification\Notifier` with subjects `link_import_succeeded`, `link_import_failed`, `feed_run_failed`, `feed_paused`, `feed_budget_reached`. Run failures notify the creator; pauses notify creator + folder owner (5 failures) or all members (lost access, folder trashed, file moved out).
  - Audit: dispatch `OCP\Log\Audit\CriticalActionPerformedEvent` (already consumed by `admin_audit`) for feed created/edited/deleted/paused/resumed, each run, and admin settings changes. Source addresses are logged as `scheme://host[:port]/path` only (`OCA\Files\Feeds\Net\UrlRedactor`); sign-in and signing-secret changes are logged as field names only.
- **Rationale**: All three channels already exist; `CriticalActionPerformedEvent` avoids touching `admin_audit`.

## R12. Admin settings (FR-034, US5)

- **Decision**: App config keys in the `files` app, declared in `OCA\Files\ConfigLexicon`: `link_import_enabled` (bool, true), `feeds_enabled` (bool, true), `feeds_internal_hosts` (array of strings, []), `link_import_max_size` (int bytes, 2 GiB; 1 MiB – 50 GiB), `link_import_daily_budget` (int bytes, 10 GiB; 0 = unlimited), `feeds_min_interval` (int seconds, 3600; 3600 – 604800). Read through a typed `OCA\Files\Feeds\FeedSettings` service. Written only through `FeedSettingsController` (admin-only OCS) which validates ranges, rejects invalid host entries and emits one audit event per changed key with old/new value. UI: a new `NcSettingsSection` in the existing Files admin settings view (`apps/files/src/views/SettingsAdmin.vue`, entry `main-settings-admin.ts`), initial state provided by `OCA\Files\Settings\AdminSettings::getForm()`.
- **Units**: "2 GB"/"10 GB" in the spec are interpreted as binary GiB to match how Nextcloud displays sizes (`humanFileSize`).
- **Rationale**: Validation and audit with old/new values (US5-7) cannot be guaranteed through the generic `provisioning_api` app-config endpoint.

## R13. Frontend

- **Decision** (Vue 3 + `@nextcloud/vue` 9 + `@nextcloud/files` 4, TypeScript, existing Vite build):
  - `apps/files/src/newMenu/addFromLink.ts` – `NewMenuEntry` registered in `init.ts`; `enabled()` requires `Permission.CREATE`, not public share, capability/initial-state flag on, folder not federated. Opens `AddFromLinkDialog.vue` (`NcDialog`) with URL, debounced check, name, sign-in (none / username & password / token), *Keep this up to date* with schedule picker (hidden when feeds are off or disallowed for that folder; intervals below the admin minimum not offered).
  - Placeholder: an in-memory `File` node with `status: NodeStatus.LOADING` and a progress attribute, emitted with `files:node:created`, polled from `GET …/link/imports/{id}` every 2 s; on completion replaced by the real node (`files:node:deleted` + `files:node:created`), on failure removed.
  - Feeds tab: `apps/files/src/sidebar/` registration via `registerSidebarTab` (`@nextcloud/files`), `enabled` only for folders where the user has create+update permission and not on public shares; component `views/FeedsSidebarTab.vue` with list, edit dialog, Run now/Pause/Resume/Delete, copy and regenerate trigger address, Advanced → signing secret.
  - Capabilities: `OCA\Files\Capabilities` gains `files.link_import = {enabled, feeds, maxSize, minInterval}` so mobile/desktop clients and the web UI can hide the entry consistently.
  - OCS clients use `@nextcloud/axios` + `generateOcsUrl`, types generated from `apps/files/openapi.json` (`npm run typescript:generate` pattern).
- **Embedded contexts**: The Smart Picker/reference widget for files only selects existing files; it has no *New* menu, so no wiring is needed there. Public share pages explicitly do not get the entry or tab (FR-001, FR-013).

## R14. Database

- **Decision**: One migration `apps/files/lib/Migration/Version4000Date20261212000000.php` creating `files_feeds`, `files_link_imports`, `files_feed_usage` (names ≤ 27 chars incl. prefix headroom for Oracle), with `QBMapper` entities under `OCA\Files\Db`. App version in `info.xml` bumped to trigger the migration (`4.0.0-dev.1`).
- **Rationale**: Matches existing `OpenLocalEditor`/`TransferOwnership` entity + mapper pattern.

## R15. Testing approach

- **Decision**:
  - PHPUnit unit tests under `apps/files/tests/` (mirroring source paths): `Feeds/Net/AddressGuardTest` (table of IPv4/IPv6/mapped/NAT64/metadata/unspecified cases, host-list matching, IDN, trailing dot), `SourceFetcherTest` (redirect limit, per-hop re-check, credential stripping, https→http), `LimitedSinkTest` (size, budget, hash), `ScheduleTest` (DST, weekly, hourly minute, min interval), `FeedServiceTest` (edit rules FR-015/FR-017, take-over, 5-failure pause), `FeedRunnerTest` (unchanged vs updated, locked, quota, rename rules, run-time permission check), `TriggerControllerTest` (signature, timestamp skew, 404 uniformity, per-feed limit), `FeedLifecycleListenerTest`, `FeedSettingsControllerTest` (ranges, audit old/new), mappers against the test DB (`@group DB`).
  - Integration (Behat) feature `build/integration/files_features/feeds.feature` for permission matrix and trigger HTTP contract, using a source container on a private network registered as an internal host.
  - Frontend Vitest specs next to the new files (`*.spec.ts`), e.g. dialog validation and `enabled()` logic.
  - Run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Feeds` (and `pgsql`).
- **Rationale**: Matches the repository's test layout and AGENTS.md requirement that every logic change has behaviour tests.

## R16. Delivery size

- **Decision**: The feature is far beyond "several thousand lines" if delivered at once. Recommend an issue/ticket for maintainer alignment first and delivery as a stack of focused PRs (see plan.md → *Delivery slices*).
- **Rationale**: AGENTS.md requires warning about large PRs and recommending a ticket for multi-subsystem changes.
