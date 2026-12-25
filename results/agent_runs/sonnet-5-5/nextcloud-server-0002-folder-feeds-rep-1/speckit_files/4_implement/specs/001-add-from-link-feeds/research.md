# Research: Add from Link and Folder Feeds

No `NEEDS CLARIFICATION` markers remain in the spec; the items below are the technical decisions the spec delegated to planning.

## R1. Where to build it
- **Decision**: In `apps/files` (namespace `OCA\Files`), with audit logging in `apps/admin_audit`.
- **Rationale**: Files owns the New menu, sidebar, admin settings and `ConfigLexicon`; no new app/autoloader needed.
- **Alternatives**: New app `files_feeds` (extra install/enable state, spec says "Files app"); `lib/` core service (too broad).

## R2. Outbound HTTP and address rules
- **Decision**: `FeedFetcher` uses `IClientService` with `nextcloud.allow_local_address=true` (its own validation replaces the stock check), `allow_redirects=false`, and follows up to 5 redirects manually. For every hop `FeedAddressValidator` resolves A/AAAA, classifies each IP with existing `OC\Net\IpAddressClassifier`/`HostnameClassifier`, then pins the connection to a validated IP (cURL `resolve`) to stop DNS rebinding. Loopback/link-local/metadata (169.254.0.0/16, fe80::/10, ::1, 127/8) always refused; private ranges allowed only if the host matches an internal-hosts entry. A public feed may not follow into an internal host; an internal feed may follow to listed-internal or public hosts.
- **Rationale**: Stock `RemoteHostValidator` only has the all-or-nothing `allow_local_remote_servers`; spec (FR-028/029) needs a list and per-hop checks. The system setting keeps its meaning for all other callers and is not required.
- **Alternatives**: Extend `IRemoteHostValidator` (public API change, wrong scope); rely on Guzzle `on_redirect` (cannot pin IP, cannot change credentials per hop).

## R3. Internal-host matching
- **Decision**: Lower-case, IDN-normalised, trailing-dot stripped; exact match or `*.suffix` matching only when host ends with `.suffix` at a label boundary and is longer than the suffix.
- **Rationale**: FR-028; avoids `evilexample.internal` and bare-domain matches.

## R4. Credential scoping
- **Decision**: Store `auth_type` + `ICrypto`-encrypted payload + `credential_origin` (scheme://host:port). Credentials attached only when the request origin equals `credential_origin`; dropped on any redirect to a different origin. On edit, a changed origin discards the payload unless new details supplied. One-off links carry credentials only in the queued job argument encrypted, deleted after the run.
- **Rationale**: FR-014, FR-025, SC-006.

## R5. Execution model
- **Decision**: `FeedScheduler` (`TimedJob`, interval 300 s, `TIME_SENSITIVE`) selects feeds with `next_run <= now` not paused/not running and adds a `FeedRun` `QueuedJob`. A run claims the feed atomically (`UPDATE ... SET running_since=:now WHERE id=:id AND running_since IS NULL OR running_since < :stale`) so runs never overlap (FR-016); a stale-claim timeout recovers crashed runs. Missed slots collapse because `next_run` is recomputed from "now" after each run. Minimum interval enforced when computing `next_run`.
- **Alternatives**: Per-feed cron jobs (job-list explosion); `ILockingProvider` only (not durable across processes without Redis).

## R6. Writing the file with versions
- **Decision**: Stream to a temp file while computing SHA-256 and byte count (abort over the max). If hash equals `last_hash`, discard. Otherwise write via `IRootFolder` user folder of the folder owner: existing feed file → `$file->putContent(stream)` (creates version through files_versions, keeps fileid); first run → unique name via existing `NewFilenameGenerator`/`getNonExistingName` (`name (2).ext`). The file id is stored in `file_id`; a run never writes to a node whose id differs. Locked file/quota/insufficient-space exceptions are mapped to failure categories.
- **Rationale**: FR-011/012/020; ordinary node API gives versions, trash, locking, ACL.
- **Alternatives**: Direct storage writes (bypass hooks).

## R7. Trigger URL
- **Decision**: `POST /index.php/apps/files/api/v1/feeds/trigger/{token}` where `token` is 32 random bytes, URL-safe base64, stored in a unique indexed column (`trigger_token`). `#[PublicPage] #[NoCSRFRequired]`, `#[AnonRateLimit(limit: 30, period: 60)]` plus an explicit per-feed counter (limit is per feed, not per IP). Optional HMAC-SHA256 signature in header `X-Nextcloud-Signature: sha256=<hex>` of raw body, `hash_equals`. Unknown token and paused feed return the same 404 body.
- **Rationale**: FR-022–027; token resolves "guessable sequential id" assumption.
- **Alternatives**: Hash of id+instance secret (cannot be rotated); sequential id (guessable).

## R8. Rate limiting per feed
- **Decision**: Use `OCP\Security\RateLimiting\ILimiter` keyed `files_feed_trigger_<feedId>` (30/60 s) invoked in the controller before queueing; `AnonRateLimit` attribute is not used because limits are per feed.

## R9. Budget accounting
- **Decision**: Table `files_feed_usage (user_id, day, bytes)`; day is UTC. A run reserves its announced size (or 0 if unknown) with an atomic `UPDATE bytes = bytes + :n`, checks `today + expected <= budget` first, adds actual bytes streamed incrementally so concurrent runs count. Cleanup `TimedJob` daily removes rows older than 7 days.
- **Alternatives**: Sum from audit log (not durable); per-run only (race).

## R10. Permissions and lifecycle
- **Decision**: `FeedPermissionService::canManage(userId, folderId)` resolves the folder through the user's folder, requires `Permission::CREATE` and a non-public/non-guest context, and rejects team-folder/external/encrypted/`IDisableEncryption`/shared-storage-without-owner cases (checks storage class, mount type and `isEncrypted`). Listeners: `ShareDeletedEvent`/`ShareCreated…`/share permission update, `UserDeletedEvent`, `UserChangedEvent` (enabled false), `NodeDeletedEvent`/`BeforeNodeDeletedEvent` (file→delete feed, folder→delete feeds), folder moves need no action (store `folder_id`, resolve path at run time). Run-start re-verifies creator access; scheduler also sweeps (5 min) to meet SC-008 if an event is missed.
- **Rationale**: FR-013, FR-018, FR-033; paused feeds retain data.

## R11. Resume semantics
- **Decision**: `resume` sets `paused=false, failures=0, creator_id=<member>` after Upload check; does not run.

## R12. Admin settings
- **Decision**: Declared in `ConfigLexicon` (app config, typed, `lazy`): `feeds_add_from_link_enabled` (bool, true), `feeds_enabled` (bool, true), `feeds_internal_hosts` (array), `feeds_max_file_size` (int bytes), `feeds_daily_budget` (int bytes), `feeds_min_interval` (int seconds). Validated server-side in `FeedSettingsService` (ranges); written through an admin-only OCS endpoint so changes emit an audit event; UI in `SettingsAdmin.vue`.

## R13. Activity, Notifications, Audit
- **Decision**: `FeedProvider` + `FeedSetting` in `OCA\Files\Activity` (object = folder, subject params include creator); extend `OCA\Files\Notification\Notifier` with subjects `feed_link_done`, `feed_failed`, `feed_paused`, `feed_budget`. Files dispatches typed events (`FeedCreatedEvent`, `FeedUpdatedEvent`, `FeedDeletedEvent`, `FeedPausedEvent`, `FeedResumedEvent`, `FeedRunEvent`), consumed by `admin_audit` (`Actions\Feeds`). All URLs pass through `FeedUrlSanitizer` (strip userinfo and query) before logging.

## R14. Failure categories
- **Decision**: Enum `FeedFailureReason`: unreachable, refused, timed_out, too_large, auth_rejected, over_budget, no_space, locked, invalid_content, address_not_allowed. Raw exceptions logged at debug with sanitised URL only; users see the category.

## R15. Schedules
- **Decision**: Schedule stored as `schedule_type` (hourly|daily|weekly|triggered) + `schedule_time` (HH:MM) + `schedule_weekday`; evaluated in the default timezone (`default_timezone` system value). `next_run = max(computed, last_run + min_interval)`.

## R16. Telemetry (FR-040)
- **Decision**: Add counters to the existing opt-in telemetry mechanism if the repo exposes one (survey `lib/public/Telemetry` / `ITelemetry`); otherwise defer to a task with a documented stub. Marked low priority.

## R17. Frontend
- **Decision**: New-menu entry via `registerNewMenu` (`addFromLink.ts`), hidden when `Permission.CREATE` missing, public share, or capability disabled (exposed via `Capabilities`). Dialog validates URL via `POST …/feeds/validate` (debounced, single generic error). Feeds tab registered with the existing sidebar tab provider API (`apps/files/src/sidebar`), shown only for folders where capability and permissions allow. Placeholders/progress: poll job state endpoint (`GET …/feeds/{id}`) — a lightweight placeholder node in the file list for one-off links.
