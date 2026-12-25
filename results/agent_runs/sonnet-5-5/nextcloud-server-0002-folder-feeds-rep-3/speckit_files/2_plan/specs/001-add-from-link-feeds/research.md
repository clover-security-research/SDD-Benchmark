# Research: Add from Link and Folder Feeds

No `NEEDS CLARIFICATION` remained in the Technical Context; the decisions below resolve the points the spec explicitly left to planning.

## R1. Where the code lives
- **Decision**: `apps/files`, namespace `OCA\Files`, migration `Version4000Date20261224120000` (app version is `4.0.0-dev.0`).
- **Rationale**: UI hooks (New menu, sidebar), Notifier and Activity registration already live there; feature is on by default.
- **Alternatives**: new app (needs separate enabling, duplicate wiring); `lib/private` (not app-scoped, harder to disable/uninstall).

## R2. Address guard and SSRF protection (FR-022..025)
- **Finding**: `OC\Http\Client\Client` only offers `nextcloud.allow_local_address` (or the global `allow_local_remote_servers`). When true, `DnsPinMiddleware` and the redirect host check are skipped entirely (`lib/private/Http/Client/Client.php`, `DnsPinMiddleware.php`).
- **Decision**: `AddressGuard` resolves the host itself (A/AAAA), classifies every resolved IP with `OCP\Security\Ip` (`IFactory`/`IRange`), accepts public IPs, accepts private IPs only if the host matches the admin list (exact or `*.suffix`, case-insensitive, IDNA-normalized), and returns the validated IPs. `FeedFetcher` calls the client with `nextcloud.allow_local_address = true` *only after* the guard approved, and pins the connection with `curl[CURLOPT_RESOLVE]` to the validated IPs, so the connected address is the validated one. Redirects are disabled in Guzzle and followed manually (max 5), re-running the guard for each hop. Literal-IP hosts are classified directly. The global `allow_local_remote_servers` is neither read as a permission nor changed. If a proxy is configured, the proxy resolves the host; the guard still validates the host name/IPs it can see and the setting is honoured.
- **Alternatives**: rely on stock middleware (cannot allow listed internal hosts without opening everything); pass the list via a global config (violates "must not alter").

## R3. Credentials only to their host (FR-013, FR-025)
- **Decision**: Store the credential's origin (`scheme://host:port`) with the feed. The fetcher adds Basic/Bearer headers only when the hop's origin equals it. Editing the URL to a different origin clears credentials and signing-secret is unaffected. Trigger-supplied `url` is fetched with credentials only if same origin.
- **Alternatives**: let Guzzle forward `Authorization` (it strips on host change but not for scheme/port, and does not cover trigger URLs).

## R4. Size cap and download mechanics (FR-005, FR-006, FR-024)
- **Decision**: GET with `stream`/`sink` to a temp file in the instance temp dir (`ITempManager`), `on_headers` checks `Content-Length` against the max, a `progress` callback aborts when bytes exceed max or the declared limit and updates a progress value in the row for the UI placeholder. `connect_timeout=30`, `timeout=0`. Content hash is SHA-256 of the temp file. Only after a complete download is the content moved into the folder; failures delete the temp file, so no partial file is ever visible. User-Agent via client default crawler UA; proxy via client defaults.
- **Alternatives**: write straight to the target (partial files, breaks versions).

## R5. In-place replacement preserving versions, shares, favourites (FR-010, FR-029)
- **Decision**: Run with the folder owner's `IRootFolder::getUserFolder($owner)`; resolve the folder by file id (survives move/rename, FR-016). If the feed's file node exists, write the temp stream through `File::putContent`/`fopen('w')` on that node, which triggers versioning, trash handling, locking, quota and ACL via the normal storage wrappers; new files use `newFile`. Name collision for one-off links uses `IUserFolder::getNonExistingName` (`name (2).ext`, FR-004). If the target is a folder → fail with reason; `LockedException` → recorded as retryable failure.
- **Creator permission** (FR-029): before writing, the runner checks the creator's access to the folder node through the creator's own user folder (create+update; Upload only for one-off links). ACL rules are honoured by performing the permission lookup via the creator's view, while the write itself uses the owner view (FR-028).

## R6. Change detection (FR-010)
- **Decision**: SHA-256 of downloaded content stored in `last_hash`; equal → record "unchanged", skip write. `ETag/Last-Modified` conditional requests are a future optimization (not needed for correctness; still counts bytes downloaded).

## R7. Scheduling and isolation (FR-008, FR-009, SC-007)
- **Decision**: `FeedDispatcherJob` (TimedJob, 5 min, `setTimeSensitivity(TIME_SENSITIVE)`) selects feeds where `paused = 0 AND schedule_type != 'trigger' AND next_run <= now`, atomically claims each (update `next_run` conditional on its old value), and `IJobList::add(FeedRunJob, [feedId, source])`. Each run is its own queued job, so one slow download only occupies one cron worker. `next_run` is computed by `FeedScheduler` from schedule, effective interval `max(schedule, admin minimum)` and the server default time zone. First run is queued by `FeedService::create`.
- **Overlap**: a run takes a feed-level lock via `ILockingProvider` (`feed:<id>`, exclusive, non-blocking); an overlapping trigger or Run now finds it held and is recorded as skipped, so the file always holds one complete version.

## R8. Trigger endpoint and secrets (FR-018..021, FR-030, FR-031)
- **Decision**: `POST /apps/files/api/v1/feeds/{id}/trigger/{token}` (public page, no CSRF, no login). `token` is 32 chars from `ISecureRandom` (alphanumeric), stored `ICrypto`-encrypted, compared with `hash_equals`; shown to members and regenerable. Wrong id, wrong token, paused feed or feature disabled all answer 404 identically. Optional signing secret (encrypted with `ICrypto`) validated as `hash_equals(hmac_sha256(rawBody, secret), hex)`; 401 on failure. Rate limit 30/min *per feed* via `ILimiter::registerAnonRequest('files.feed.trigger.<id>', 30, 60, ip)`-style key on the feed (plus the standard anonymous brute-force throttling for token guesses). Body validated: JSON object, `url` string, `name` plain file name (reject `/`, `\`, `..`, control chars, empty, >255). Responds `202 {"run":"queued"}` after queueing.
- **Alternatives**: HMAC-derived token from feed id + instance secret (no storage, but cannot be regenerated per feed); keeping the PRD's id-only path (guessable, rejected by spec).

## R9. Budget without races (FR-027, SC-008)
- **Decision**: `files_feed_usage` unique on `(user_id, day)`. Reserve expected bytes with a single conditional `UPDATE ... SET bytes = bytes + :expected WHERE user_id=:u AND day=:d AND bytes + :expected <= :budget` (insert the row first with 0 if missing, ignoring unique-violation). Zero rows updated → skip + notify. When the run ends, adjust by `actual - reserved` (including bytes of failed/aborted transfers). Budget 0 skips the reservation. A transfer that outgrows its reservation is allowed up to the file-size cap, and the overage is added at the end (documented residual: concurrent runs reserve their expected size, so overshoot is bounded by per-run size caps only if expected size is unknown; unknown size reserves the cap-limited last size, then 0 per spec).
- **Alternatives**: row locking (`SELECT FOR UPDATE`, not portable on sqlite), application-level `ILockingProvider` per user (works, but a single atomic statement is simpler and testable).

## R10. Lifecycle (FR-032..035)
- **Decision**: `FeedLifecycleListener` on `ShareDeletedEvent`, `ShareDeletedFromSelfEvent` and share permission updates (`OCP\Share\Events\*` + `IShare` update hook where available), `UserChangedEvent` (feature `enabled` → false), `BeforeUserDeletedEvent`/`UserDeletedEvent`. For each affected feed it re-evaluates the creator's access with `FeedPermissionService` and pauses/hands over. Unconditional safety net: `FeedRunner` re-checks creator access before every run (scheduled, Run now, trigger) and pauses on failure (FR-033). Account deletion: feeds in other owners' folders → `creator = owner`; feeds owned by the deleted user are deleted (their folder is removed). Node deletion of the feed's file deletes the feed (`NodeDeletedEvent` + id lookup); folder deletion is covered by owner-id cascade/cleanup.
- **Notification fan-out**: members = owner + share recipients with Upload on the folder (via share manager lookup of the folder id).

## R11. Excluding team folders and external storage (FR-001)
- **Decision**: `FeedPermissionService::isEligibleFolder` requires the folder's mount to be the owner's home storage (or a regular user share of it): reject when the mount provider is `OCA\GroupFolders\...`, the storage is `OCA\Files_External\...`, a shared `ISharedStorage` whose source is such a storage, or public-share context. Also exposed to the frontend as a `feeds` capability flag per folder via the OCS `validate/eligibility` data so the menu entry hides, but the server check is authoritative.

## R12. Activity, Notifications, Audit (FR-039..041, FR-026)
- **Decision**: Feed domain events (`FeedCreatedEvent`, …, `FeedRunFinishedEvent`) are dispatched by `FeedService`/`FeedRunner`. `Activity\FeedProvider` + settings publish items for all folder members (owner and recipients). `Notifier` gains subjects `feed_link_ready`, `feed_run_failed`, `feed_paused`, `feed_budget_reached`. `apps/admin_audit` gets `FeedEventListener` logging changed field names only, `sign-in changed`/`signing secret changed` markers, runs with sanitized URL (userinfo and query string stripped). A shared `UrlSanitizer` is used by logs, audit, Activity and notifications.

## R13. Admin settings and lexicon (FR-036..038)
- **Decision**: New `ConfigLexicon` entries in `files`: `feeds_allow_link` (bool, default true), `feeds_allow_feeds` (bool, true), `feeds_internal_hosts` (array, []), `feeds_max_file_size` (int bytes, 2 GiB), `feeds_daily_budget` (int bytes, 10 GiB, 0 = unlimited), `feeds_min_interval` (int seconds, 3600). Range validation in `FeedSettings` and in the admin save path (`BeforeAppConfigSetListener` pattern / dedicated admin endpoint); change audit via existing app-config audit events plus a feed-specific audit entry. Defaults provide "on by default for new and upgraded instances" without a migration.

## R14. Frontend
- **Decision**: `addFromLink.ts` registers a New-menu entry via `@nextcloud/files` `addNewFileMenuEntry`, enabled only when the folder has `CREATE` permission, user is not on a public share, and the folder is not on a team-folder/external mount (attribute from the capability/eligibility call); `AddFromLinkDialog.vue` validates the URL against the validate endpoint on blur. `FeedsTab.vue` registered with the Files sidebar tab API (`src/sidebar`). Placeholder with progress comes from polling `GET .../feeds/{id}` while status is `running`.

## R15. Telemetry (FR-042, SHOULD)
- **Decision**: Add counters through the existing opt-in telemetry/usage-report mechanism if present at implementation time; otherwise defer, as the requirement is SHOULD.
