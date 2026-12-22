# Research: Add from Link and Folder Feeds

**Feature**: `001-add-from-link-feeds` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

All Technical Context unknowns are resolved below. No stakeholder was available; every decision was taken
by the planner from the spec, the repository code and Nextcloud conventions, and is recorded here.

---

## R1. Where the feature lives

- **Decision**: Implement inside the bundled **Files app** (`apps/files`), backend under `OCA\Files\…` using
  the app's existing type-based layout (`Controller/`, `Db/`, `Service/`, `BackgroundJob/`, `Listener/`,
  `Activity/`, `Notification/`, `Migration/`, `Settings/`), frontend under `apps/files/src/`. A small,
  generic extension goes into the core HTTP client (`lib/private/Http/Client`, `lib/public/Http/Client/IClient.php`).
- **Rationale**: The spec places the admin settings under *Admin settings → Files*, the entry point in the Files
  *New* menu, the UI in the Files sidebar, and depends on Files-owned concepts (folders, versions, activity
  "file changed" stream). The Files app already ships an admin settings page (`Settings/AdminSettings.php`,
  `src/views/SettingsAdmin.vue`), a `ConfigLexicon`, a notifier, activity providers, migrations and OCS
  controllers with OpenAPI generation, so no new app scaffolding (`shipped.json`, CODEOWNERS, autoloader, app
  enablement) is needed.
- **Alternatives considered**:
  - *New bundled app (`files_feeds`)*: cleaner isolation and admin can disable the app, but duplicates the
    settings/notifier/activity scaffolding, adds a new shipped app to maintain, and the spec already requires
    an admin master switch. Rejected.
  - *External app in its own repository*: the address-safety core change (R3) must live in server anyway and
    the PRD targets Nextcloud 36 as a core feature. Rejected.

## R2. Outbound fetching: client, streaming, limits

- **Decision**: Use `OCP\Http\Client\IClientService` → `IClient::get()` with `stream => true`,
  `allow_redirects => false`, `connect_timeout => 30`, `timeout => 0` (no overall limit), default
  `Nextcloud-Server-Crawler/<version>` user agent and instance proxy settings (all provided by
  `OC\Http\Client\Client`). The body is read in chunks (e.g. 1 MiB) into a temporary file from
  `OCP\ITempManager`, while counting bytes and updating an incremental SHA-256 (`hash_init('sha256')`).
  The download is aborted as soon as received bytes exceed `min(maxFileSize, remainingBudget + reservation)`.
  `Content-Length` (when present) is checked *before* reading the body.
- **Rationale**: `IClient` already applies certificates, proxy, user agent and the DNS-pinning middleware;
  streaming to a temp file keeps memory flat for multi-GB files and lets size/budget be enforced on actual
  bytes (spec edge case "source lies about size"). The incremental hash gives the content fingerprint
  without re-reading the file.
- **Alternatives considered**: Guzzle `sink` option (cannot abort mid-stream on byte count without a
  progress callback hack); `on_headers`/`progress` callbacks (harder to unit-test, Guzzle-specific);
  using Guzzle directly (bypasses proxy/cert/pinning conventions). Rejected.

## R3. Address safety (internal hosts list, DNS pinning, redirects)

- **Decision**: Extend the core HTTP client with a new request option
  `nextcloud.local_address_policy` (constant `IClient::OPTION_LOCAL_ADDRESS_POLICY`, `@since 36.0.0`) whose
  value is a list of allowed internal host patterns (exact host or `*.domain`). When the option is present:
  1. The client **ignores** `allow_local_remote_servers` and `nextcloud.allow_local_address` for this
     request and always runs `DnsPinMiddleware` (FR-030 "always refused" holds in every configuration).
  2. Every resolved address (and IP literal) is classified by a new
     `OC\Net\IpAddressClassifier::classify()` into `public`, `private` (RFC 1918, ULA `fc00::/7`, CGNAT
     `100.64.0.0/10`, …) or `forbidden` (loopback, link-local incl. `169.254.169.254`, `fe80::/10`,
     unspecified `0.0.0.0/8` / `::`, multicast, broadcast, other reserved ranges, mapped/NAT64/Teredo forms
     of these).
  3. The connection is allowed iff no address is `forbidden` and either all addresses are `public` or the
     host matches a pattern (case-insensitive, IDN normalised to ASCII; `*.domain` matches strict
     subdomains only, never `domain` itself, never `evildomain`).
  4. The resolved, approved IPs are pinned with `CURLOPT_RESOLVE` (existing mechanism) so the connection
     goes to the checked address (DNS-rebinding defence).
  The app-side `AddressValidator` service uses the same classifier/patterns for the *interactive* check in
  the dialog (FR-002) and before each run, so the user gets the error early; the client option is the
  enforcement point for every connection.
- **Redirects**: The fetcher follows redirects **manually** (`allow_redirects => false`, loop ≤ 5 hops,
  relative `Location` resolved against the current URL, scheme must stay `http`/`https`). Each hop is a new
  `IClient::get()` call with the same policy option, so validation and pinning run per hop. Sign-in headers
  are attached only when the hop's origin (scheme, host, effective port) equals the credential's bound origin.
- **Rationale**: `DnsPinMiddleware` today is binary (allow all local / allow none) and is disabled entirely
  when `allow_local_remote_servers` is true; neither satisfies "only listed internal hosts, never loopback".
  A per-request option keeps FR-033 (no other outbound request changes behaviour) and keeps the enforcement at
  the connection layer where rebinding can't bypass it. Manual redirects make credential stripping explicit
  and testable rather than relying on Guzzle's host-only stripping rules.
- **Known limitation (documented for admins)**: When an HTTP proxy is configured and the target is not in
  `proxyexclude`, the proxy performs the final DNS resolution; Nextcloud still validates the resolved
  addresses before sending, but cannot pin the proxy's connection. This matches existing core behaviour for
  all outbound requests and is noted in the admin documentation.
- **Alternatives considered**:
  - Temporarily setting `nextcloud.allow_local_address = true` for "internal" feeds (PRD §8): disables all
    protection for the whole request including redirects. Rejected (spec Assumption "address check repeated").
  - App-side DNS check only: vulnerable to rebinding between check and connect. Rejected.
  - Reusing `IRemoteHostValidator`: hostname-based heuristics (e.g. `.internal` TLD is "local") conflict with
    the internal hosts list, and it honours `allow_local_remote_servers`. Rejected for the feed path; left
    unchanged for everybody else.

## R4. URL normalisation and validation

- **Decision**: `Service/LinkUrlNormalizer` parses with `parse_url`, requires scheme `http|https`, a host,
  no userinfo (`user:pass@` → refused, spec edge case), length ≤ 2048, converts IDN hosts with
  `idn_to_ascii(…, IDNA_NONTRANSITIONAL_TO_ASCII)`, lowercases scheme/host, strips IPv6 brackets for
  classification, computes the **origin** `scheme://host:effectivePort` (80/443 defaults) used for
  credential binding and trigger override checks.
- **Rationale**: One canonical origin representation is needed for FR-016/017/024/032 comparisons.
- **Alternatives considered**: `GuzzleHttp\Psr7\Uri` (fine, but a thin wrapper keeps the rules in one tested
  place; may be used internally).

## R5. File naming

- **Decision**: Name suggestion order: `Content-Disposition` `filename*` (RFC 5987) → `filename` → last URL
  path segment (URL-decoded) → `download`. The interactive dialog asks the backend for a suggestion using a
  `HEAD` request (falling back to a ranged `GET` with `Range: bytes=0-0` if `HEAD` is refused), run through
  the same address policy. Names are reduced with `basename`, control characters stripped, then
  `OCP\Files\IFilenameValidator::sanitizeFilename()` and validated with `validateFilename()` (respects
  forbidden names/characters/extensions and Windows-compatibility settings). Collisions for one-off links and
  the first feed write use `OCP\Files\Folder::getNonExistingName()` (yields `name (2).ext`).
  Trigger `name` overrides are **not** sanitised but validated strictly (invalid → 400), and must not equal an
  existing node other than the feed's file.
- **Rationale**: Reuses core's filename policy rather than re-implementing it (AGENTS.md "reuse helpers").
- **Alternatives considered**: Custom regex sanitising (would diverge from admin filename policy). Rejected.

## R6. Writing into the folder, versions, permissions

- **Decision**: Runs execute as the **creator**: the background job calls `ISetupManager::setupForUser()` and
  `IUserSession::setVolatileActiveUser($creator)`, resolves the target folder with
  `IRootFolder::getUserFolder($creatorUid)->getFirstNodeById($folderId)`, checks
  `Constants::PERMISSION_CREATE` on the folder (and `PERMISSION_UPDATE` on the existing feed file before
  replacing it), and writes through that node (`newFile()` / `File::putContent(resource)`). Volatile user is
  reset in `finally`.
- **Rationale**: Writing through the creator's view automatically (a) applies share permission masks (FR-043),
  (b) lands in the owner's storage and counts against the owner's quota (FR-052), (c) triggers
  `files_versions` so the previous content becomes a version, (d) runs file locking and file access control
  (which needs an active user), and (e) attributes Activity to the creator. Resolution by file ID follows
  folder moves/renames (FR-019).
- **Unchanged content**: Compare the run's SHA-256 with `last_content_hash`; if equal, do not touch the file
  (no version, no mtime change) and record `unchanged` (FR-012).
- **Lock contention**: `OCP\Lock\LockedException` → retry up to 3× with 2 s back-off, then result
  `file_in_use` (counts as failure, spec edge case).
- **Alternatives considered**: Writing via the owner's user folder (bypasses creator permission masks; Activity
  would show the owner). Rejected.

## R7. Scheduling, run-now, triggers, single-run guarantee

- **Decision**:
  - A single `TimedJob` `BackgroundJob\FeedScheduler` (interval 5 min, time-sensitive) selects due feeds
    (`next_run_at <= now`, not paused, schedule ≠ `trigger`, feature enabled) in batches and enqueues one
    `QueuedJob` `BackgroundJob\FeedRun` per feed with argument `{feedId, origin, …}`.
  - *Run now* and trigger calls enqueue the same `FeedRun` job directly; the first run on creation too.
    One-off links enqueue `BackgroundJob\LinkDownload`.
  - **Single run per feed** (FR-021) is enforced with a DB compare-and-set on `oc_files_feeds.run_state`
    (`idle → running`, with `run_started_at` for stale-run recovery after 6 h). A request while `running`
    sets `run_pending = 1` (coalesces to at most one follow-up run, run origin/override of the latest request
    wins); when a run finishes and `run_pending = 1`, it re-enqueues itself once. `IJob::setAllowParallelRuns`
    is not used because it is per-class, not per-argument.
  - `next_run_at` is computed by `Service/FeedScheduleCalculator` from the schedule, in the creator's time
  zone (user config `core/timezone`) else the instance default (`default_timezone` system config / UTC).
- **Rationale**: Mirrors existing app patterns (`TimedJob` + `QueuedJob`), keeps different feeds parallel
  across cron workers, and meets SC-002/SC-003 on a 5-minute cron.
- **Alternatives considered**: One `TimedJob` per feed (job table bloat, interval drift, no per-feed time of
  day). Rejected. File-lock based mutex (`ILockingProvider`): locks expire with TTL and aren't visible to the
  UI's "running" state. Rejected.

## R8. Trigger endpoint, token, signature, rate limit

- **Decision**:
  - Route: `POST /ocs/v2.php/apps/files/api/v1/feeds/trigger/{token}` on a dedicated
    `FeedTriggerController` with `#[PublicPage]`, `#[NoCSRFRequired]`, `#[OpenAPI(scope: OpenAPI::SCOPE_DEFAULT)]`
    and `#[BruteForceProtection(action: 'files_feed_trigger')]` (wrong tokens throttle the client IP).
    OCS is chosen to match the app's other APIs; the response uses the OCS envelope. Plain `curl -X POST
    -H 'OCS-APIRequest: true'` works (header requirement documented).
  - Token: 32 random chars from `ISecureRandom::CHAR_ALPHANUMERIC` (~190 bits). Members must be able to copy
    the URL from the Feeds tab at any time, so the token is stored encrypted with `ICrypto`
    (`trigger_token`); lookup uses its SHA-256 hash (`trigger_token_hash`, unique index), so a plain DB read
    doesn't reveal callable URLs and lookup doesn't depend on decrypting every row. Regenerating replaces
    both (FR-022).
  - Signature: `X-Nextcloud-Signature: sha256=<hex>` = HMAC-SHA256(raw body, secret), verified with
    `hash_equals` (FR-025). Raw body read via `php://input` (`IRequest` keeps it accessible).
  - Rate limit: after the token resolves to a feed, `OCP\Security\RateLimiting\ILimiter::registerAnonRequest(
    'files_feed_trigger_' . $feedId, 30, 60, '::')`; exceeded (`IRateLimitExceededException`) → `429`
    (FR-026). `Limiter` keys anonymous requests by identifier **and** client subnet, so a fixed address is
    passed to make the limit apply per feed regardless of how many build agents/IPs call it. Wrapped in a
    small `FeedTriggerRateLimiter` service so the choice is documented and unit-tested in one place.
  - 404 for unknown token, paused feed, non-trigger feed, feature off — single code path and identical body
    (FR-023, US4-7).
- **Rationale**: Spec contract is fixed (202/401/404/429); OCS + attributes follow repository conventions;
  hashing the token keeps lookup constant-time-ish and avoids sequential IDs (US4-9).
- **Alternatives considered**: Plain (non-OCS) `Controller` route `/apps/files/feeds/trigger/{token}` (simpler
  for curl, but non-OCS JSON APIs are discouraged in new server code). Rejected. `#[AnonRateLimit]` attribute
  (per-IP per-route, not per-feed). Rejected as the primary limit; brute-force protection covers token guessing.

## R9. Protected secrets

- **Decision**: Sign-in details (`{type: basic, user, password}` or `{type: token, token}`) and the signing
  secret are serialized to JSON and encrypted with `OCP\Security\ICrypto::encrypt()` (instance secret,
  authenticated encryption) into `credentials` and `signing_secret` columns. `credentials_origin` stores the
  bound origin. API serializers expose only `authType` and `hasSigningSecret` (FR-016, FR-056). Fields are
  `#[\SensitiveParameter]` in services, and the entity's `jsonSerialize()` never includes them.
- **Rationale**: Same mechanism used across server for stored secrets (e.g. external storage passwords,
  OAuth2 client secrets).
- **Alternatives considered**: `ICredentialsManager` (user-scoped; feeds are shared among members and outlive
  the creator). Rejected.

## R10. Access control and target restrictions

- **Decision**: `Service/FeedAccessService` centralises checks used by every controller action and by every run:
  - Folder resolved in the acting user's view by ID; require `PERMISSION_CREATE` (FR-015 "upload").
  - Target must be on local storage of this instance: reject when the folder's mount type is `external`
    (files_external), `group` (groupfolders/Team folders), or federated (`OCA\Files_Sharing\External\Mount`
    / storage `instanceOfStorage(ISharedStorage)` + remote), and when the owner's storage isn't a
    `IHomeStorage` (covers object-store homes too). Implementation: walk `$node->getStorage()` with
    `instanceOfStorage(IHomeStorage::class)` on the *source* storage (for incoming user shares
    `SharedStorage::getSourceStorage()` resolves to the owner's home).
  - Public share pages: the controller is not `#[PublicPage]`, so no session = 401; the frontend entry is
    disabled on `isPublicShare()`.
  - Run-time: `FeedRunner` repeats the creator checks (enabled, create permission, mount type) before any
    network access (FR-040, US6-2).
- **Rationale**: One service called *before* the operation, never only in UI (AGENTS.md).
- **Alternatives considered**: Checking via `IShareManager` share permissions (misses nested/parent share and
  group membership effects). Rejected.

## R11. Lifecycle events

- **Decision**: Listeners registered in `AppInfo\Application::register()`:
  | Signal | Handling |
  |---|---|
  | `OCP\Share\Events\ShareDeletedEvent` | re-evaluate feeds in/below the shared node whose creator is a recipient; pause those that lost access |
  | legacy hook `OCP\Share::post_update_permissions` (no typed event exists) | same re-evaluation |
  | `OCP\User\Events\UserChangedEvent` (`feature === 'enabled'`, value false) | pause all feeds created by the user |
  | `OCP\User\Events\BeforeUserDeletedEvent` | delete feeds whose folder the user owns (removed with the folder, US6-6); pause feeds the user created elsewhere and clear `creator`→ keep `creator_display_name`; credentials kept (bound to origin) |
  | `OCP\Files\Events\Node\NodeDeletedEvent` | feed file deleted → delete feed; folder deleted → delete feeds |
  | `OCP\Files\Events\Node\NodeRenamedEvent` | nothing needed (feeds reference IDs); if the feed file leaves its folder, clear `file_id` (spec edge case) |
  Re-evaluation is done in a `QueuedJob` (`FeedAccessRecheck`) when the affected set may be large, so share
  operations stay fast. Run-time re-check (R10) covers events that don't exist (group membership, expiry).
- **Rationale**: Event-driven pause gives "promptly" (FR-041); per-run check guarantees correctness.

## R12. Daily transfer budget

- **Decision**: Table `oc_files_feeds_usage (user_id, day, bytes_reserved, bytes_used)` with unique
  `(user_id, day)`. Before a download: atomic `UPDATE … SET bytes_reserved = bytes_reserved + :r WHERE
  bytes_used + bytes_reserved + :r <= :budget` (insert-on-missing via `IDBConnection::insertIgnoreConflict`)
  where `r = known Content-Length` or `min(maxFileSize, remaining)` when unknown; failure → run `skipped`
  with "budget reached" notification. After: release the reservation and add actual received bytes (also
  for aborted/failed downloads). Day key computed in the instance default time zone. A daily `TimedJob`
  (`FeedHousekeeping`) deletes rows older than 7 days and recovers stale runs.
- **Rationale**: Satisfies FR-051, US7-3/4 and SC-008 (overshoot ≤ one in-flight size limit) without global
  locks.
- **Alternatives considered**: App config counters (no atomic conditional update). Rejected.

## R13. Activity, notifications, audit, statistics

- **Decision**:
  - **Activity**: new provider `Activity\FeedProvider` plus setting `Activity\Settings\FeedChanged` in the
    existing `files` activity app type, subjects `link_added`, `feed_created|edited|paused|resumed|deleted|taken_over`,
    `feed_file_updated`. Events published via `OCP\Activity\IManager` to every user with access to the folder
    (resolved with `OCP\Share\IManager::getAccessList($folder, true)` — same approach the files activity uses).
    File writes additionally produce the normal "file changed" activity attributed to the creator.
  - **Notifications**: extend `Notification\Notifier` (app `files`) with subjects `link_ready`,
    `link_failed`, `feed_run_failed`, `feed_paused`, `feed_paused_access`, `budget_reached`. Failure reasons are
    short enumerated codes mapped to translated strings; response bodies are never included.
  - **Audit**: dispatch `OCP\Log\Audit\CriticalActionPerformedEvent` (consumed by `admin_audit`'s
    `CriticalActionPerformedEventListener`) for feed CRUD, pause/resume, every run (feed ID, redacted URL,
    bytes, result, origin incl. client IP) and every setting change. Redaction by
    `Service/UrlRedactor` (drop userinfo, replace every query value with `***`).
  - **Statistics (FR-057)**: no usage-statistics framework exists in server (the `survey_client` app reads
    app config). Decision: maintain aggregate, anonymous counters in app config (`feeds_stats_*`: links added,
    runs per day, unchanged-run count, a run-size histogram for the median) and expose
    `feeds per schedule type` via a DB count; documented as the source for `survey_client`. No URLs, hosts or
    file names are stored in these counters.
- **Rationale**: Reuses the generic audit event instead of adding an `admin_audit` action class; keeps Files'
  existing notifier/activity integration.

## R14. Admin settings storage

- **Decision**: App config keys in `apps/files/lib/ConfigLexicon.php` (typed, with defaults):
  `feeds_link_enabled` (bool, true), `feeds_enabled` (bool, true), `feeds_internal_hosts` (array, []),
  `feeds_max_file_size` (int bytes, 2 GiB, clamp 1 MiB–50 GiB), `feeds_daily_budget` (int bytes, 10 GiB, 0 =
  unlimited), `feeds_min_interval` (int seconds, 3600, clamp 3600–604800). Written through an
  admin-only OCS endpoint (`FeedSettingsController`, `#[AuthorizedAdminSetting(settings: AdminSettings::class)]`,
  `#[PasswordConfirmationRequired]` for the internal hosts list) that validates, persists, and dispatches the
  audit event. Patterns are validated (`host` or `*.host`, no IPs-with-wildcards, no `*` alone).
- **Rationale**: Lexicon is the current convention for app config (see existing entries).

## R15. Frontend

- **Decision** (Vue 3, `@nextcloud/vue`, `@nextcloud/files`, Vite entries already defined for `files`):
  - `src/newMenu/addFromLink.ts`: `NewMenuEntry` enabled when `context.permissions & Permission.CREATE`,
    capability/initial-state `feeds.linkEnabled`, and `!isPublicShare()`; opens `AddFromLinkDialog.vue`
    (URL field with debounced `/check` call, name suggestion, sign-in section, *Keep this up to date* with
    schedule pickers limited by `minInterval`, "not offered" state when the folder isn't eligible).
  - Placeholder: after *Add*, a pending list (`store/linkDownloads.ts`) polls
    `GET /api/v1/links/{id}` every 3 s and renders a placeholder row with progress via the existing
    file-list header/placeholder mechanism (`registerFileListHeaders` or a virtual node with `status`); on
    success emits `files:node:created` for the real node.
  - Sidebar: `registerSidebarTab({ id: 'feeds', … })` from a new Vite entry `files/feeds-sidebar` (pattern of
    `apps/comments/src/files-sidebar.ts`), shown only for folders with create permission; components
    `FeedsTab.vue`, `FeedListItem.vue`, `FeedEditForm.vue`, `FeedTriggerUrl.vue`.
  - Admin: new section component `components/Settings/SettingsFeeds.vue` in the existing `SettingsAdmin.vue`.
  - API layer `src/services/Feeds.ts` (axios + `generateOcsUrl`), types generated from OpenAPI where the app
    already does so.
- **Rationale**: Follows existing Files patterns; the sidebar tab API and New-menu API are the public
  extension points.

## R16. Testing approach

- **Decision**:
  - PHPUnit unit tests in `apps/files/tests/…` (mirrors `lib/`), core tests in `tests/lib/Http/Client/` and
    `tests/lib/Net/` for the new policy/classifier; DB mappers tested against sqlite and pgsql via
    `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/…`.
  - Fetcher tests use a mocked `IClient`/`IResponse` with scripted redirect chains and streams that lie about
    `Content-Length`.
  - Vitest specs next to frontend files (`*.spec.ts`), Playwright/Cypress e2e for the dialog and Feeds tab if
    present for Files.
  - Behat integration feature `build/integration/files_features/feeds.feature` for OCS + trigger contract
    (202/401/404/429), using a local test HTTP server added to the internal hosts list.
- **Rationale**: AGENTS.md requires tests for every logic change and regression tests; security behaviour
  (SC-006) needs contract-level coverage.
