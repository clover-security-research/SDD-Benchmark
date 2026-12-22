# Research: Add from Link and Folder Feeds

**Feature**: `001-folder-feeds` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

No interactive clarification was possible. Every open point from the Technical Context is resolved below as a recorded decision.

---

## R1 — Where the feature lives

- **Decision**: Implement inside the bundled **Files app** (`apps/files`), using the `OCA\Files` namespace with sub-namespaces such as `OCA\Files\Feed\…` for services, plus the existing `Controller/`, `Db/`, `BackgroundJob/`, `Listener/`, `Migration/`, `Notification/`, `Activity/` and `Settings/` folders. The frontend goes into `apps/files/src/` (new menu entry, sidebar tab, admin settings section).
- **Rationale**: The spec puts the settings under *Admin settings → Files*, the entry point in the Files *New* menu and the management UI in the Files sidebar. The Files app already has a ConfigLexicon, Notifier, Activity provider, admin settings page, OCS controllers and Vue 3 / `@nextcloud/files` frontend we can extend. The admin switch *Allow add from link* is the feature's on/off control, so a separate app is not needed for that.
- **Alternatives considered**: A new bundled app `files_feeds`. Rejected because it adds `shipped.json`/packaging overhead, splits Files UI code across two apps, and admins already have a switch. Putting it in `files_sharing` was also rejected because the feature applies to unshared folders too.

## R2 — Outbound fetching and address rules (SSRF protection)

- **Decision**: A dedicated `FeedHttpFetcher` service built on `OCP\Http\Client\IClientService`, with these rules:
  1. Request options always set `nextcloud.allow_local_address = true` and `allow_redirects = false`. The feature then applies **its own** address policy (`AddressPolicy`) and does not depend on `allow_local_remote_servers` (FR-043), the stock `RemoteHostValidator` (which honours that setting), or the stock `DnsPinMiddleware` (which is bypassed when `allow_local_address` is true).
  2. Before every hop, `AddressPolicy` checks the URL: scheme is `http`/`https`, there is no userinfo, and the host is normalised (lowercase, IDN→ASCII, trailing dot and IPv6 brackets stripped). Then it resolves **all** A/AAAA records (following CNAMEs) and classifies each IP with `OC\Net\IpAddressClassifier`, and the host name with `OC\Net\HostnameClassifier`.
     - All IPs public, and the host name is not a local name → **public**.
     - Otherwise → **internal** if the host matches the internal hosts list, else **refused** ("This address can't be reached from Nextcloud").
     - Unspecified (`0.0.0.0`, `::`) and multicast addresses are always refused.
  3. The checked IPs are pinned with `curl` `CURLOPT_RESOLVE` (`host:port:ip,…`), the same technique `DnsPinMiddleware` uses. After the request, Guzzle `on_stats` → `TransferStats::getHandlerStat('primary_ip')` must be one of the pinned IPs, otherwise the run fails (FR-008).
  4. Redirects are followed manually, up to 5 hops (FR-009). Each `Location` is resolved against the current URL and goes through step 2 again. Saved sign-in details (`Authorization` header) are only attached when the hop's scheme/host/port equals the saved feed URL's origin.
  5. User agent: the client's default `Nextcloud-Server-Crawler/<version>` (FR-011). Proxy settings come from the client automatically. `connect_timeout = 30`, `timeout = 0`, `read_timeout = 300`.
  6. `Accept-Encoding: identity` and `decode_content = false`, so the counted bytes are the stored bytes (no decompression bombs past the size limit).
- **Internal hosts list matching**: Entries are exact host names (`files.example.internal`) or suffix wildcards `*.example.internal`. A wildcard matches subdomains only, not the apex. Matching is case-insensitive on the IDN-ASCII form. IP literals are allowed as exact entries. Invalid entries are refused when the admin saves.
- **Proxy limitation**: When `proxy` is configured and the host is not in `proxyexclude`, curl connects to the proxy, so `CURLOPT_RESOLVE`/`primary_ip` cannot cover the final target. The local DNS check still runs, and the primary-IP verification is skipped for proxied requests (the proxy is the egress control point the admin chose). This is documented in the admin help text.
- **Private-class usage**: Bundled apps already use `OC\…` classes (`apps/files/lib/AppInfo/Application.php` imports `OC\Core\Sharing\…`). Reusing `OC\Net\IpAddressClassifier`/`HostnameClassifier` avoids re-implementing IP range tables (AGENTS.md: reuse existing helpers).
- **Alternatives considered**:
  - Rely on `IClient` defaults with `allow_local_address=false`. Rejected because internal hosts could never be reached, and the behaviour would change with `allow_local_remote_servers`.
  - Add a new public `OCP` API for an "allow-listed local address" mode. Rejected as out of scope: it is an API change that needs separate review. It could be extracted later.
  - Guzzle's built-in redirect following with `on_redirect` checks. Rejected because it cannot re-pin DNS per hop or strip credentials per origin reliably.

## R3 — Streaming download, size limit, fingerprint

- **Decision**: Use `stream => true` and read the body in 1 MiB chunks into an `ITempManager` temp file. Update an incremental `hash_init('sha256')` and a byte counter as chunks arrive. Before reading, refuse when `Content-Length` is greater than the max file size (FR-012) or greater than the remaining budget (FR-033). During reading, abort as soon as either limit is exceeded. The temp file is always deleted in `finally`, so the folder never gets a partial file. A non-2xx final status is a failure, and its body is never written.
- **Rationale**: Writing into the target only after a complete, verified download satisfies "no partial file", "error body never written" and "unchanged content → untouched" (compare the SHA-256 against `last_fingerprint` before touching the file).
- **Alternatives**: Streaming straight into the node. Rejected because it would create partial files and versions for aborted or unchanged runs.

## R4 — Writing files, versions and identity

- **Decision**: Every write goes through the creator's view: `IRootFolder::getUserFolder($creatorUid)->getFirstNodeById($folderId)`. This applies share permission masks, quota, file locking, file access control and the files_versions hooks exactly like a WebDAV upload by that user. During the run `IUserSession::setVolatileActiveUser($creator)` is set, so versions and Activity record the right author, and it is reset afterwards.
  - **One-off**: `Folder::getNonExistingName($name)` (gives `report (2).pdf`, FR-015), then `newFile($name, $stream)`.
  - **Feed, file exists (by `file_id`)**: if the fingerprint is unchanged, do nothing. Otherwise call `$file->putContent($stream)`. This is an in-place write: the file ID is kept, files_versions keeps the previous version, and shares, favourites, tags and comments stay attached (FR-019). If the feed's `file_name` differs from the node name, `$file->move()` within the same folder comes first (edge case "file name changed by editing").
  - **Feed, no file yet**: `newFile($name)`. If a non-feed file with that name exists, the run uses `getNonExistingName` to avoid overwriting. The resulting `file_id` is stored.
  - **Trigger `name` override**: the content is written under that name in the same folder for that run only. The stored `file_id` and `file_name` stay unchanged. An existing file with that name is updated in place.
  - `LockedException`, `NotEnoughSpaceException` (quota) and `NotPermittedException` count as failed runs, and the file is unchanged.
- **Alternatives**: Writing as the folder owner. Rejected because it bypasses the creator's share permissions, and SC-007 requires that a creator who lost access never writes.

## R5 — File name handling

- **Decision**: `FeedFileNameResolver` picks the name in this order: user input, else `Content-Disposition` (`filename*` RFC 5987 first, then `filename`) from a `HEAD` request (falling back to the GET response headers), else the last URL path segment (percent-decoded), else `download`. It then calls `basename()`, rejects `/`, `\`, `..`, NUL and control characters, trims and caps the name at 250 bytes keeping the extension, and runs `OCP\Files\IFilenameValidator::validateFilename()`. Names from user input and the trigger `name` are **rejected** on failure. Names from the header or URL are **sanitised** with `IFilenameValidator::sanitizeFilename()` and then validated again.
- **Rationale**: Reuses the instance's file name rules, including Windows-compatible mode (FR-014).

## R6 — Data storage and run queueing / concurrency

- **Decision**: Three new tables via a Files app migration: `files_feeds` (feeds and one-off links, distinguished by `kind`), `files_feed_runs` (pending/running run requests) and `files_feed_usage` (daily budget). Entities and mappers use `OCP\AppFramework\Db\QBMapper`, like `Db/TransferOwnership*`. See [data-model.md](./data-model.md).
- **One run per feed (FR-025)**: A run request is a row in `files_feed_runs`, and one `RunFeedJob` (`QueuedJob`, argument `feedId`, `setAllowParallelRuns(true)`) is added through `IJobList::add`. `IJobList::has` stops duplicates for the same feed. The job claims the feed with an atomic `UPDATE files_feeds SET run_token=:t, run_started_at=:now WHERE id=:id AND (run_token IS NULL OR run_started_at < :stale)`, where stale means 6 h. If it gets the claim, it drains the pending runs of that feed oldest-first, releases the claim, then re-checks for pending rows (closing the gap between drain and release). If it does not get the claim, it exits, because the holder drains the queue. Different feeds run in parallel.
- **Coalescing**: A request without overrides is not inserted when an identical pending request (no overrides) already exists. At most 10 pending rows per feed; beyond that, requests are coalesced into the newest pending row. Triggers still get 202.
- **Alternatives**: `ILockingProvider` locks. Rejected because they are not durable across a crashed worker and do not give a queue. One job per run without a claim was rejected because two workers could write the same file concurrently.

## R7 — Daily transfer budget

- **Decision**: `files_feed_usage(user_id, day, bytes)` with a unique key on (`user_id`, `day`). `day` is `Ymd` in the instance default time zone. Before a run, the job checks `used + expected > budget` and skips if so, where expected is `Content-Length` else `last_size`. During the download, each 1 MiB chunk is **reserved** with an atomic `UPDATE … SET bytes = bytes + :n WHERE user_id=:u AND day=:d AND bytes + :n <= :budget` (the row is inserted first if missing; a unique-constraint collision is handled by retrying the UPDATE). If 0 rows are affected, the run aborts with `budget_reached`. Concurrent runs can therefore overshoot by at most one chunk (SC-008). A budget of 0 means unlimited: usage is still recorded but not limited. `FeedCleanupJob` (`TimedJob`, daily) deletes rows older than 7 days (FR-034).
- **Who pays**: For feeds, the creator at run time; after a takeover, the new creator (FR-037). For one-offs, the user who added the link.
- **Alternatives**: `ICache`/memcache counters. Rejected because they are not durable or atomic across all cache backends.

## R8 — Scheduling and minimum interval

- **Decision**: Schedule types are `hourly` (minute 0 offset = creation minute), `daily` (`HH:MM`), `weekly` (weekday 1–7 + `HH:MM`) and `triggered`. `FeedScheduleCalculator` computes `next_run_at` in the instance time zone (`default_timezone` system config, fallback UTC, DST-safe through `DateTimeImmutable`). `FeedSchedulerJob` (`TimedJob`, interval 5 min, `TIME_INSENSITIVE` off) enqueues feeds with `next_run_at <= now`, not paused and features enabled. That gives a start within 10 min on a regular cron (SC-005). Missed slots after downtime produce one run, not a backlog.
- **Minimum interval**: Stored in seconds, range 3600–604800, default 3600. A schedule is allowed if its period (hourly 3600, daily 86400, weekly 604800) is at least the minimum. `triggered` is exempt (it is controlled by the trigger rate limit). On the server, create/edit validates this. The UI hides disallowed options via initial state / capabilities. Existing feeds that violate a newly raised minimum keep their schedule but run no more often than the minimum (the scheduler skips them if `last_run_at + min > now`).

## R9 — Secrets, trigger token, signing

- **Decision**:
  - Sign-in details (`basic`: username + password; `bearer`: token) and the signing secret are stored with `OCP\Security\ICrypto::encrypt()` and only decrypted inside the fetcher/trigger verifier. API responses expose only `auth_type`, `has_credentials`, `has_signing_secret` (FR-023, FR-041).
  - Trigger token: 32 characters from `ISecureRandom` (alphanumeric). It is stored encrypted (so members can view the trigger URL) together with `trigger_token_hash = hash('sha256', token)` for constant-time comparison (`hash_equals`). The trigger URL is `/index.php/apps/files/feeds/{feedId}/trigger/{token}`. Regeneration replaces both values (FR-027).
  - Signature: `X-Nextcloud-Signature: sha256=<hex HMAC-SHA256(raw body, secret)>`, compared with `hash_equals` (FR-030). The raw body is read once from `php://input`. The signature check runs before JSON parsing and before anything is queued.
- **Rationale**: Hash lookup plus constant-time comparison avoids timing leaks. Encrypting with `ICrypto` uses the instance secret like other stored credentials.

## R10 — Trigger endpoint, rate limits, uniform 404

- **Decision**: A plain `Controller` (not OCS, so one `curl` line works without the `OCS-APIRequest` header) with `#[PublicPage]`, `#[NoCSRFRequired]`, `#[FrontpageRoute(verb: 'POST', url: '/feeds/{feedId}/trigger/{token}')]`, `#[AnonRateLimit(limit: 60, period: 60)]` (per client IP, FR-031) and `#[BruteForceProtection(action: 'files_feed_trigger')]`. The controller calls `throttle()` on every 404. Per-feed limiting uses `ILimiter::registerAnonRequest('files_feed_trigger_' . $feedId, 30, 60, '')`, a constant IP part so the limit is per feed regardless of caller. It only counts **after** the token is valid, so strangers cannot exhaust a feed's budget. Rate-limit exceeded returns 429.
- **Order of checks**: Feature switches, then the feed exists, is `kind=feed`, has `schedule=triggered`, is not paused, and the token matches → otherwise the same `404` with the same body `{"message":"Not found"}`. Then per-feed limit → 429. Then the signature (if a secret is set) → 401. Then the body (malformed JSON, unknown keys, bad `url` origin, address refused, invalid `name`) → 400. Then enqueue → `202 {"run":"queued"}`.
- **Membership is not checked at the trigger**: the run-time creator check (FR-035) covers it. If the creator lost access, the run pauses the feed and later triggers get 404 (paused).

## R11 — Permission model (membership)

- **Decision**: `FeedAccessChecker` decides membership by resolving the folder in the **acting user's** view:
  - The user exists and is enabled. The node exists via `getUserFolder($uid)->getFirstNodeById($folderId)` and is a `Folder`.
  - Add from link needs `PERMISSION_CREATE`. Feed management (create/edit/resume/run/view/pause/delete) needs `PERMISSION_CREATE | PERMISSION_UPDATE` (spec assumption "Membership = create and edit rights").
  - The node's mount is the user's own home (the user is the owner), or a `shared` mount whose `getShare()->getShareType()` is `IShare::TYPE_USER` or `TYPE_GROUP`. Federated (`OCA\Files_Sharing\External\Storage`), public-link, room, circle/team, deck and other share types are refused (FR-002, FR-003).
  - Feeds only: refuse when the mount type is `group` (Team folders / groupfolders) or `external` / `external-session` (files_external) (FR-004). One-off links are allowed there.
  - Public share pages never get the menu entry: the entry's `enabled()` checks `getCurrentUser()` and the public-share context. The server refuses because all OCS routes are `#[NoAdminRequired]` without `#[PublicPage]`, so there is no session user for a public visitor.
- **Same checker at run time** (FR-035) for the creator, with feed rights.

## R12 — Lifecycle: losing access, deletions, takeover

- **Decision**: `FeedLifecycleService::recheckCreator(uid)` re-evaluates every feed with `creator_uid = uid` and pauses the failing ones with `paused_reason = 'creator_lost_access'`, notifying members. It is called from these listeners:
  - `UserChangedEvent` (feature `enabled` → false), `BeforeUserDeletedEvent` (pause all feeds of the user unconditionally with reason `creator_deleted`; one-offs of the user are deleted).
  - `ShareDeletedEvent`, `ShareDeletedFromSelfEvent`, and the legacy `OCP\Share::post_update_permissions` hook (no typed event exists for permission changes; connected via `OCP\Util::connectHook` in `boot()`). For user shares, recheck the recipient. For group shares, recheck all creators of feeds whose `folder_owner_uid` is the share owner.
  - `OCP\Group\Events\UserRemovedEvent` → recheck that user. `GroupDeletedEvent` gets no listener: deleting a group removes its shares, which fires `ShareDeletedEvent`. In every group case, the run-time check (FR-035) is the guaranteed backstop (spec US5 AS2 allows "at the latest at its next run").
  - `NodeDeletedEvent` (and `BeforeNodeDeletedEvent` for folders to capture IDs) → delete feeds whose `file_id` equals the deleted node (FR-026). A deleted target folder is not cascaded: the next run fails and pauses with `folder_missing` (edge case).
- **Moves/renames/ownership transfer**: Feeds reference `folder_id` (file ID), which the Nextcloud filecache keeps across renames and moves, including cross-storage moves via `Cache::moveFromCache`, which ownership transfer uses. `folder_owner_uid` is refreshed from `$folder->getOwner()` on each run.
- **Takeover**: Resuming a feed with `paused_reason ∈ {creator_lost_access, creator_deleted}` sets `creator_uid` to the resuming member (FR-037). Resuming resets `failure_count` and recomputes `next_run_at`.
- **Who is notified ("members")**: The folder owner plus `IShareManager::getAccessList($folder, true)['users']` filtered through `FeedAccessChecker` (feed rights), capped at 200 recipients (with a log warning). The lost creator is excluded.

## R13 — Notifications, Activity, audit log

- **Notifications** (FR-040): Extend `OCA\Files\Notification\Notifier` with subjects `feed_link_ready`, `feed_link_failed`, `feed_run_failed`, `feed_paused` (reasons: `failures`, `creator_lost_access`, `creator_deleted`, `folder_missing`) and `feed_budget_reached`. The success notification for one-offs links to the file.
- **Activity** (FR-038): A new Activity setting `OCA\Files\Activity\Settings\FeedChanged` (type `file_feeds`) and a provider `OCA\Files\Activity\FeedProvider`. Events are published per member (same member list as R12, plus the actor) with `setObject('files', $folderId, $path)`. Subjects: `link_added`, `feed_created`, `feed_updated`, `feed_paused`, `feed_resumed`, `feed_deleted`, `feed_file_updated`. Credential changes are rendered as "sign-in changed" with no value.
- **Audit** (FR-039): Dispatch `OCP\Log\Audit\CriticalActionPerformedEvent` with operations `files.feed.created|updated|deleted|paused|resumed|run`, `files.link.added`, `files.feeds.settings_changed`, which `admin_audit` already logs. URLs pass through `FeedUrlRedactor` (drops userinfo, query and fragment). Never pass secrets as parameters.

## R14 — Admin settings storage

- **Decision**: App config keys in `OCA\Files\ConfigLexicon` (typed, lazy=false for switches, lazy=true for the host list):

  | Key | Type | Default | Range |
  |---|---|---|---|
  | `feeds_allow_links` | BOOL | true | — |
  | `feeds_allow_feeds` | BOOL | true | — |
  | `feeds_internal_hosts` | ARRAY (string list) | [] | valid host / `*.suffix` / IP |
  | `feeds_max_file_size` | INT (bytes) | 2 GiB | 1 MiB – 50 GiB |
  | `feeds_daily_budget` | INT (bytes) | 10 GiB | ≥ 0 (0 = unlimited) |
  | `feeds_min_interval` | INT (seconds) | 3600 | 3600 – 604800 |

  Writes go through a dedicated admin-only OCS endpoint (`FeedSettingsController`, `#[AuthorizedAdminSetting(settings: AdminSettings::class)]` + `#[PasswordConfirmationRequired]`) that validates ranges and emits the audit event (FR-042, US6 AS5). `BeforeAppConfigSetListener` (it already exists in Files) is extended to reject out-of-range values set via `occ config:app:set`.
- **Alternatives**: The generic `provisioning_api` app config endpoint. Rejected because it gives no range validation and no meaningful audit message.

## R15 — Frontend

- **Decision** (Vue 3 + `@nextcloud/vue` 9 + `@nextcloud/files` 4, matching `apps/files/src`):
  - `src/newMenu/newFromLink.ts` registered through `addNewFileMenuEntry` in `src/init.ts`. `enabled(context)` requires a logged-in user, `Permission.CREATE` and the capability `files.feeds.links_enabled`. It opens `src/components/AddFromLink/AddFromLinkDialog.vue` (`NcDialog`). The URL check is debounced 400 ms via `POST /api/v1/links/check` and shows the suggested name and address verdict. "Keep this up to date" is shown only when the check response's `feeds_allowed` is true. That value is computed server-side for the folder: feeds enabled, the user has feed rights, the folder is not Team/external, and it includes the allowed schedules.
  - Placeholder with progress: after `POST /links`, a placeholder `File` node with `status: loading` is inserted into the files store. It is polled every 2 s via `GET /links/{id}` (bytes / total), and replaced by the real node (fetched via WebDAV) on success or removed on failure.
  - Feeds sidebar tab: `src/sidebar/feedsTab.ts` with `registerSidebarTab` (same pattern as `apps/files_versions/src/sidebar_tab.ts`) for folders whose permissions include CREATE|UPDATE. It renders `src/components/FeedsTab/FeedsTab.vue` (list, edit form, run/pause/resume/delete, copy trigger URL, regenerate token).
  - Admin settings: new section component `src/components/Settings/SettingsFeeds.vue` mounted in the existing `views/SettingsAdmin.vue`. Values come from initial state `filesFeedsSettings`.
  - Capabilities: `OCA\Files\Capabilities` gains `feeds: { links_enabled, feeds_enabled, min_interval, max_file_size }`. Not public capabilities, so share pages do not see them.
- **Embedded contexts** (AGENTS.md): The Smart Picker / reference widgets don't offer a New menu, and public share pages are explicitly excluded by the spec, so no wiring is needed there. This is recorded so reviewers can verify it.

## R16 — Testing approach

- **Decision**:
  - PHPUnit unit tests under `apps/files/tests/` (mirroring `lib/`) for every service with logic: `AddressPolicy` (classification, list matching, IDN, IPv6, mixed records), `FeedHttpFetcher` (redirect limit, per-hop checks, credential stripping, size/budget abort, primary IP mismatch) using a mocked `IClientService`/resolver, `FeedFileNameResolver`, `FeedScheduleCalculator` (DST), `FeedAccessChecker`, `BudgetService` (DB-backed, `@group DB`), `FeedRunService` (unchanged/changed/locked/quota), `FeedLifecycleService`, controllers (permission refusal, secrets never returned, 404 uniformity, 401 signature, 400 body).
  - Mapper tests with `@group DB` like `tests/Db/TransferOwnershipMapperTest.php`.
  - Vitest specs next to new TS/Vue files (`*.spec.ts`), as in `src/sidebar/*.spec.ts`.
  - Integration (Behat) feature `build/integration/files_features/feeds.feature` for the trigger endpoint and OCS permission matrix, using a local test HTTP server added to the internal hosts list.
  - Run: `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/…` and `pgsql` for the DB-touching tests (atomic budget UPDATE).
