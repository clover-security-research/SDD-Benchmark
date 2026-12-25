# Phase 0 Research: Add from Link and Folder Feeds

**Feature**: `001-folder-feeds` | **Date**: 2026-12-25

Nobody was available for clarification. Every open point below was decided from the repository's code and conventions and from the spec's stated intent. Points that a maintainer or the PRD's authors should confirm are collected in [Open points to confirm](#open-points-to-confirm).

All `NEEDS CLARIFICATION` items of the Technical Context are resolved here.

---

## R1. Where the feature lives

- **Decision**: A new bundled app `apps/files_feeds` (app id `files_feeds`, namespace `OCA\FilesFeeds`), shipped and enabled by default, integrating into the Files app through its public extension points (New menu, sidebar tab, file list header, admin settings section `server`).
- **Rationale**: This is how the repository adds file features with their own tables, jobs and API (`files_reminders`, `files_versions`, `files_trashbin`). It keeps the change reviewable, gives the feature its own migrations, OpenAPI document and tests, and touches `apps/files` not at all. Wiring a new bundled app is a known, small set of edits: `core/shipped.json` (`shippedApps` and `defaultEnabled`), `.gitignore` allow-list, `psalm.xml`, `vite.config.ts` module entries, `apps/files_feeds/composer/` autoloader, `.github/CODEOWNERS`.
- **Alternatives considered**: Adding everything to `apps/files` (`OCA\Files\...`). Rejected: it would grow an already large app by several thousand lines, mix an outbound-HTTP feature into the core file manager, and make the PR harder to split.

## R2. Outbound requests and the "reachable address" rule (FR-031 – FR-034, FR-037)

What exists in core (`lib/private/Http/Client`):

- `Client::preventLocalAddress()` refuses local host names and IP literals through `IRemoteHostValidator`, on the first request and (via an `on_redirect` callback) on redirects.
- `DnsPinMiddleware` resolves the host, refuses when any resolved address is local, and pins the result with `CURLOPT_RESOLVE`.
- Both are all-or-nothing: `allow_local_remote_servers` (global) or `nextcloud.allow_local_address` (per request) switch **both** off, including pinning. `dns_pinning => false` in `config.php` removes the resolved-address check entirely. Core has no notion of "this host name is allowed to be private, the others are not", and no class of addresses that is never allowed.

- **Decision**: The app owns the address decision in one service, `AddressGuard`, and performs every request through one service, `Fetcher`, which never lets Guzzle follow a redirect by itself.
  1. `AddressGuard::check(url): PinnedTarget`
     - Parse the URL. Scheme must be `http` or `https`. User info (`user:pass@`) is refused. Host is lower-cased, trailing dot removed, converted to ASCII (IDN).
     - Resolve the host to **all** its A and AAAA addresses (CNAMEs followed; an IP literal is its own result, parsed with the permissive flags core uses so that decimal, octal and short forms are normalised). No result → not reachable.
     - Classify every address, after unwrapping IPv4-mapped, IPv4-compatible, NAT64 and Teredo forms (`OC\Net\IpAddressClassifier::getMappedIpv4`):
       - **never**: loopback (`127.0.0.0/8`, `::1`), link-local (`169.254.0.0/16`, `fe80::/10`, which covers cloud metadata services), unspecified (`0.0.0.0/8`, `::`), multicast and broadcast. Ranges are held in the app as `OCP\Security\Ip\IRange` objects.
       - **private**: anything else `OC\Net\IpAddressClassifier::isLocalAddress()` reports (RFC 1918, CGNAT, ULA, reserved ranges, RFC 8215).
       - **public**: the rest.
     - Result: reachable if no address is *never* **and** (all addresses are public **or** the host name matches the internal hosts list **or** the global `allow_local_remote_servers` is on). An IP literal never matches the list. If one address of a host fails, the whole host fails; there is no "use the good ones".
     - Returns the validated address set together with host and port, so the caller can pin it. Any failure throws one exception type that carries an internal reason for the server log only; callers surface the single message "This address can't be reached from Nextcloud".
  2. `Fetcher` sends each hop with `IClientService::newClient()` and these options: `allow_redirects => false`, `nextcloud.allow_local_address => true` (the app's stricter check replaces core's and core's pinning would refuse listed internal hosts), `curl[CURLOPT_RESOLVE]` set to exactly the validated addresses for `host:port`, `curl[CURLOPT_PROTOCOLS]` limited to HTTP and HTTPS, `stream => true`. The address actually connected to (`on_stats` → `primary_ip`) is compared with the validated set as soon as the transfer statistics are available; a mismatch fails the run and discards anything received.
  3. Redirects are followed by the `Fetcher` loop: at most 5, each `Location` resolved against the current URL and passed through `AddressGuard::check()` again, with the internal hosts list read at that moment.
  4. Nothing about an earlier check is stored. The feed row has no "internal"/"verified" flag. The dialog check, feed creation, feed edit, every run and every hop call the same function.
- **Rationale**: FR-033 requires the rule to be applied to the address actually contacted on every run and redirect; pinning the validated addresses is the only way to make "checked" and "contacted" the same address (DNS rebinding). FR-032's "never" class must hold even when the admin lists a name or enables the global setting, so it is evaluated first and independently. Reusing `IpAddressClassifier` keeps the definition of "private" identical to the rest of the server.
- **Global setting (FR-037)**: `allow_local_remote_servers` keeps its meaning: when an admin has allowed requests to local servers for the whole instance, private addresses are reachable for this feature too. The feature neither needs nor changes it. The *never* class still applies.
- **Alternatives considered**:
  - *Core client with default options for public hosts and `allow_local_address` for listed hosts.* Rejected: for listed hosts it would switch off pinning and redirect checks altogether, and for public hosts the resolved-address check disappears when `dns_pinning` is off.
  - *Extending core's `IRemoteHostValidator`/`DnsPinMiddleware` with an allow-list.* Cleaner long term, but a cross-cutting change to a security component used by federation, app store and others; out of proportion for this feature and better proposed separately.
  - *Storing the check result on the feed* (the PRD's design). Rejected by the spec.
- **Known limits, documented for admins**:
  - With an outbound `proxy` configured, the proxy resolves the name, so pinning cannot bind the connection. Requests to hosts on the internal hosts list bypass the proxy (`proxy` option cleared, `CURLOPT_NOPROXY`), which is also what makes them reachable; requests to public hosts go through the proxy as all other server requests do, and the proxy must not route to internal ranges.
  - Host names that exist only in the server's `/etc/hosts` are not seen by DNS lookups; internal hosts must be resolvable through DNS.

## R3. Credentials stay on their site (FR-022 – FR-024, FR-028)

- **Decision**: A *site* is the triple (scheme, ASCII lower-case host, effective port with the scheme default filled in), produced by one function, `Site::fromUrl()`. It is derived from the saved address whenever needed, never stored separately.
  - `Fetcher` receives the credentials together with the site they belong to and adds the `Authorization` header (Basic or Bearer) only on hops whose site equals it. A redirect to another site, including `https` → `http` on the same host, is followed without the header. Cookies are not kept between hops.
  - On edit, `FeedService::update()` compares the site of the new address with the site of the stored one. Same site and no credentials supplied → stored credentials kept. Different site → the request must carry new credentials or `authType: none`; otherwise it is rejected with a validation error and nothing is saved.
  - A trigger call's per-run address must have the same site as the saved address and pass `AddressGuard`; otherwise the call is rejected before a run is queued.
  - Credentials and the signing secret are encrypted with `OCP\Security\ICrypto` before they are stored and are decrypted only inside the run. No API response, activity, notification, audit entry or log line contains them; responses carry `hasCredentials` / `hasSigningSecret` booleans. PHP parameters carrying them are marked `#[\SensitiveParameter]`.
- **Rationale**: One definition of "same site" used by edit, redirect and trigger removes the possibility that the three paths disagree.
- **Alternatives considered**: `ICredentialsManager` (per-user credential store). Rejected: feed credentials belong to the feed and must survive a change of creator.

## R4. Limits on what is received (FR-005, FR-016, FR-036, SC-008)

- **Decision**:
  - The request asks for `Accept-Encoding: identity` with `decode_content => false`, so the bytes counted are the bytes stored and a compressed response cannot expand past the limit.
  - If the response announces a `Content-Length` above the maximum file size the run is refused before the body is read; above the remaining daily budget it is skipped.
  - The body is read in chunks of at most 1 MiB into a temporary file (`ITempManager`), hashing (SHA-256) and counting as it goes. Exceeding the maximum file size aborts and deletes the temporary file.
  - Budget: before reading, the run reserves a lease of 4 MiB from the charged person's daily usage with one atomic statement (`UPDATE … SET bytes = bytes + :lease WHERE user_id = :u AND day = :d AND bytes + :lease <= :budget`; zero rows changed → budget reached). It never reads more than it has reserved, takes a new lease when the current one is used up and returns the unused remainder at the end. Concurrent downloads for one person therefore cannot exceed the budget together, and received bytes of stopped or failed downloads stay counted. A budget of `0` skips reservation.
  - Time: `connect_timeout` 30 s; stall detection with `read_timeout` 300 s and `CURLOPT_LOW_SPEED_LIMIT`/`CURLOPT_LOW_SPEED_TIME` (1 byte/s for 300 s); the client's default 30 s total timeout is replaced by 86 400 s and the read loop also checks a 24 h deadline.
  - Only status `200` is stored. Every other final status is a failed run whose reason is the status class ("not found", "sign-in required", "source error"), never the response body.
- **Rationale**: Sources can omit or misstate their size, so only counted bytes are trustworthy. The atomic conditional update gives a hard bound without a cache dependency and works on every supported database.
- **Alternatives considered**: Streaming straight into the target file — rejected, a stopped download would leave a partial file and would create a version before the content is known to differ. Budget in the memory cache — rejected, not shared reliably across cron workers on instances without a distributed cache.
- **Operational note**: the temporary directory must be able to hold the maximum file size per concurrent run; documented in the admin setting.

## R5. Writing the file (FR-004, FR-007, FR-011 – FR-014)

- **Decision**: Every write is made as the person the run is for, through that person's own view of the folder.
  - The job sets up the filesystem for that user and makes them the active user for the duration of the write (`IUserSession::setVolatileActiveUser`, as `OCA\Files\BackgroundJob\SanitizeFilenames` does), resetting it afterwards in a `finally` block.
  - The folder is resolved by file id in `IRootFolder::getUserFolder($uid)`; the write uses the returned node, so share permissions, quota of the owner, file locking, the versions and trash-bin apps, file-name validation and file access control (workflow engine) all apply exactly as for an upload by that user. Permission is evaluated at that moment (FR-007: "checked again when the file is stored").
  - One-off link: `Folder::getNonExistingName()` then `newFile()` — never an existing path.
  - Feed, first successful run: same as above; the new file's id is stored on the feed. From then on the feed addresses its file **by id only**; a name is never used to find a file to write to.
  - Feed, later runs: if the SHA-256 of the received content equals `content_hash`, nothing is touched. Otherwise the temporary file is written into the existing node (`File::putContent()` with a stream), which keeps the file id and lets `files_versions` keep the old content.
  - Per-run file name from a trigger: the feed's file is renamed inside its folder with `Node::move()` after checking that the target name does not exist; if it exists the run fails and nothing is written. The name must be a plain name accepted by `IFilenameValidator::validateFilename()`.
  - File names: any name (user-entered, from a trigger, or announced by the source) is reduced to its last path segment after treating both `/` and `\` as separators, then validated with `IFilenameValidator`. Names announced by the source are only ever used as the *suggestion* in the dialog (sanitised with `sanitizeFilename()`); a run never takes a name from response headers.
- **Create-only members**: Folder membership (seeing and managing feeds) needs the create permission, as the spec defines. Replacing the feed's file in place additionally needs the update permission in the creator's view, because FR-014 demands the rules of an upload by the creator. If the creator has create but not update permission, the first run succeeds and later runs with changed content fail with the reason "The person this feed runs for may not change files in this folder"; the dialog shows this limitation before the feed is created. See open point O1.
- **Rationale**: Using the creator's node is the only approach in which all existing storage wrappers make the decisions; writing through the owner's view would bypass share permissions and evaluate access control for the wrong person.
- **Alternatives considered**: Writing from the owner's view with no acting user (PRD) — rejected by the spec. Delete-and-recreate on change — rejected, it changes the file id and breaks share links and favourites (SC-006).

## R6. Who is a folder member (FR-019, FR-020)

- **Decision**: `FolderAccess::memberFolder(IUser $user, int $folderId): ?Folder` is the single gate. It returns a folder node only if the user is enabled and at least one node with that id in the user's own files (`getUserFolder($uid)->getById($folderId)`) is a folder with the create permission; otherwise `null`. Folders in the trash bin are not in the user's files and therefore yield `null`.
  - Every controller method calls it first; `null` becomes OCS `404` with an empty body — the same answer as for a folder or feed that does not exist.
  - Feed-addressed routes take both `folderId` and `feedId`; the feed is loaded and must have `folder_id === folderId`, otherwise `404`.
  - No endpoint is a public page except the trigger; a public-link session has no user and gets the framework's `401`.
  - The result is never cached beyond the request or run.
- **Rationale**: One function, one failure answer, evaluated at the moment of use.

## R7. Where feeds are supported (FR-009)

- **Decision**: An allow-rule, not a deny-list: a folder supports feeds only if its storage, after unwrapping share storages (`ISharedStorage`) to their source, is the home storage (`OCP\Files\IHomeStorage`) of the folder's owner, and neither the folder nor one of its parents is marked end-to-end encrypted (`FileInfo::isEncrypted()` on the folder chain). Team folders, external storages and folders received from another server are different storage classes and are refused without naming them. `FolderSupport::supportsFeeds(Folder): bool` is checked on create, resume and before every run; the list endpoint returns the flag so the dialog can hide **Keep this up to date**.
- **Rationale**: New mount types are refused by default.
- **Alternatives considered**: Checking `mount-type` in the browser only — violates the repository rule that restrictions are enforced on the server.

## R8. Running in the background (FR-006, FR-010, FR-015, SC-011)

- **Decision**:
  - A run is a row in `files_feeds_runs` (see data model) with status `queued` → `running` → `finished`.
  - `SchedulerJob` (`TimedJob`, every 5 minutes, time-sensitive) selects due feeds (`next_run_at <= now`, not paused), inserts a scheduled run unless one is already queued, advances `next_run_at`, re-adds worker jobs for feeds that have queued runs but no worker, and clears claims older than 24 h 10 min left by crashed workers. It does nothing while *Allow add from link* or *Allow feeds* is off.
  - `RunFeedJob` (`QueuedJob`, argument: feed id, parallel runs allowed) claims the feed with an atomic update (`running_run_id` from `NULL`), processes that feed's queued runs oldest first, and releases the claim. If the claim fails it reschedules itself one minute later. Runs of one feed are therefore strictly sequential while different feeds run in different workers.
  - `DownloadLinkJob` (`QueuedJob`, argument: run id, parallel) performs a one-off link.
  - Each run reads the feed row once at its start and works with that snapshot (edit during a run does not affect it).
  - Next run time: hourly → last scheduled time + 1 h; daily/weekly → next occurrence of the stored local time (and weekday) in the feed's stored time zone, converted to UTC; in both cases not earlier than last scheduled run + admin minimum interval, which is read when the time is computed and again when the feed is due.
  - Failed scheduled runs are not retried before the next scheduled time. One-off links are never retried.
- **Rationale**: Uses the existing job system only. `QueuedJob` rows are removed when the job starts, so a 24-hour download is not picked up a second time by the 12-hour reservation timeout.
- **Alternatives considered**: One job class with `setAllowParallelRuns(false)` — would serialise all feeds of the instance behind one large download (violates FR-015). A lock in the memory cache for per-feed exclusion — not reliable across workers without a distributed cache; the database claim is.
- **Operational note**: Long downloads need the system cron background mode. A setup check (`SetupChecks/BackgroundJobMode`) warns when AJAX or Webcron is configured.

## R9. Lifecycle (FR-017, FR-018, FR-038 – FR-040)

- **Decision**:
  - Pre-run gate (`RunGate`), in this order and before any network activity: feature switches on → feed not paused → folder exists and is not in a trash bin (otherwise the run is dropped silently) → creator account exists and is enabled → creator is a folder member (`FolderAccess`) → folder supports feeds (`FolderSupport`). Creator failures pause the feed with reason `creator_access`; an unsupported location pauses it with `unsupported_location`. For *Run now* the pressing member must also pass `FolderAccess`.
  - Prompt pausing through listeners, all funnelled into `CreatorAccessVerifier::verifyFeedsOf(string $uid)`, which re-runs the member check for the feeds created by that user: `ShareDeletedEvent`, the `OCP\Share::post_update_permissions` hook (there is no typed event for permission changes), `OCP\Group\Events\UserRemovedEvent`, `UserChangedEvent` (feature `enabled`), `UserDeletedEvent`. Group shares and parent-folder changes that these do not cover are caught by the pre-run gate.
  - A feed is never reassigned automatically. `resume` by a member sets `creator_uid` to that member only when the pause reason is `creator_access`.
  - Five consecutive failed runs → pause with reason `failures`, notify creator and owner. Success resets the counter; budget skips and silently dropped runs do not count.
  - `BeforeNodeDeletedEvent` for a file that is a feed's file → delete the feed (also when it goes to the trash bin). `NodeRenamedEvent` for a feed's file → new parent equals `folder_id`: update the stored name; otherwise delete the feed. Moves and renames of the folder need no handling because feeds reference the folder by id; whether the new place supports feeds is decided by the pre-run gate.
  - `CleanupJob` (daily): deletes feeds whose folder no longer exists in the file cache (permanently deleted), finished runs older than 30 days, and usage rows older than 7 days.

## R10. Trigger endpoint (FR-026 – FR-030)

- **Decision**:
  - URL: `POST {instance}/index.php/apps/files_feeds/trigger/{token}`, a plain app-framework controller with `#[PublicPage]` and `#[NoCSRFRequired]` so that a bare `curl -X POST <url>` works without extra headers (an OCS route would demand `OCS-APIRequest`).
  - `token`: 48 characters from `ISecureRandom` (alphanumeric, ≈ 285 bits), generated independently of the feed id. The table stores its SHA-256 in a unique indexed column for lookup and an `ICrypto`-encrypted copy so members can be shown the URL again. Regenerating replaces both in one update; the old URL stops matching at once.
  - Order of checks: both switches on → token hash found → feed is *When triggered* and not paused. Any miss returns the same `404` body and registers a brute-force attempt (`#[BruteForceProtection(action: 'files_feeds_trigger')]`, `throttle()`), which slows repeated wrong calls from one origin. `#[AnonRateLimit]` bounds calls per origin.
  - Then, only for a valid token: per-feed rate (30 per minute, counted atomically in `trigger_window_start`/`trigger_window_count` on the feed row, independent of the origin) → `429`; body larger than 16 KiB → `413`; signature when the feed has a signing secret (`X-Feed-Signature: sha256=<hex HMAC-SHA256 of the raw body>`, compared with `hash_equals`) → `403`; body must be empty or a JSON object with optional `url` and `filename` → `400`; `url` same site and reachable (`AddressGuard`), `filename` plain and valid → `400` with a generic reason.
  - Accepted → a `trigger` run is queued with the caller's address (`IRequest::getRemoteAddress()`), the optional per-run address (encrypted at rest) and file name; answer `202 {"status":"queued"}`. A call identical to a run that is still queued does not add another one; a feed never has more than 20 queued runs (further calls get `429`).
  - Every rejected call with a valid token, and every unknown-token call, is written to the audit log (without the token).
- **Rationale**: The secret is in the URL as the spec decided; lookup by hash avoids both sequential ids and storing the token in clear for lookup.

## R11. API shape for the browser

- **Decision**: OCS controllers under `/ocs/v2.php/apps/files_feeds/api/v1/…` with attributes for routing (`#[ApiRoute]`), `#[NoAdminRequired]` for member endpoints, `#[UserRateLimit]` on the address check (10 per minute per user, FR-034) and on mutating calls, `#[PasswordConfirmationRequired]` on admin settings. Typed responses documented for the OpenAPI extractor; `apps/files_feeds/openapi.json` is generated with the repository's tooling. Contracts are in [contracts/](./contracts/).
- **Rationale**: Matches `files_reminders`, `files` and the OpenAPI workflow in CI.

## R12. Front end

- **Decision**: Vue 3 + TypeScript in `apps/files_feeds/src`, built by the root Vite config (new `files_feeds` module with `init` and `settings-admin` entries), loaded through `OCA\Files\Event\LoadAdditionalScriptsEvent`.
  - *New → Add from link*: `addNewFileMenuEntry()` from `@nextcloud/files`; `enabled()` requires the create permission, a signed-in user (`!isPublicShare()`) and the capability flag. Opens `AddFromLinkDialog.vue`, which also holds **Keep this up to date** (shown only when the server reports `feedsSupported` for the folder).
  - *Feeds tab*: `registerSidebarTab()` (as `files_versions` does), enabled for folders with the create permission outside public shares; a custom element rendering `FeedsSidebarTab.vue`.
  - *Progress*: a file list header (`registerFileListHeaders`) lists the current user's running one-off downloads for the open folder with a progress bar, polling `GET …/links` while any is active and emitting `files:node:created` when one finishes so the file appears. This is the "placeholder with progress"; a fake row in the file list was rejected because the list only renders real nodes.
  - *Admin*: `AdminSettings.vue` in settings section `server` (where the Files app's own admin settings are), with the note required by the spec about what listing an internal host means.
  - The built files in `dist/` are committed as the repository requires.
- **Contexts** (repository rule): the New-menu entry and the tab are registered through the shared registries and are therefore present wherever the file list and sidebar are used; they are disabled on public share pages by `enabled()` and by the server. The file picker and reference widgets show neither the New menu nor the sidebar, so nothing is wired there.

## R13. Activity, notifications, audit log (FR-041 – FR-044)

- **Decision**:
  - *Activity*: the app registers its own provider, setting and filter in `info.xml` and publishes through `OCP\Activity\IManager` (type `files_feeds`, object type `files`, object id = folder or file id). Management events go to current folder members; "file updated by feed" goes to everyone with access to the file, with the feed's name and its creator as rich parameters. Recipients come from `OCP\Share\IManager::getAccessList()` plus the owner; members are those that pass `FolderAccess`.
  - *Notifications*: an `INotifier` with subjects `link_ready`, `link_failed`, `run_failed`, `feed_paused` (with reason) and `budget_reached` (once per person per day, tracked on the usage row).
  - *Audit*: `OCP\Log\Audit\CriticalActionPerformedEvent` with operations `files_feeds.feed.created|updated|deleted|paused|resumed|token_regenerated`, `files_feeds.run.finished`, `files_feeds.trigger.rejected`, `files_feeds.link.added`, `files_feeds.settings.updated`. `admin_audit` already logs this event, so that app is not changed.
  - *Redaction*: all three, and every exception message that can reach a user, receive addresses only through `UrlRedactor::forDisplay()`: user info removed, each query value replaced by `…`, fragment dropped. Edit entries list changed field names; for credentials only "sign-in changed".
- **Rationale**: Public APIs that the external `activity`, `notifications` and bundled `admin_audit` apps already consume.
- **Note**: The generic "file changed" activity is still produced by the Activity app for the write itself, with the creator as actor; the feed-specific entry is additional.

## R14. Admin settings (FR-035)

- **Decision**: App config values declared in `ConfigLexicon` and read through `OCP\IAppConfig` at the moment of each decision (no caching in services):

  | Key | Type | Default | Bounds |
  |---|---|---|---|
  | `allow_add_from_link` | bool | `true` | — |
  | `allow_feeds` | bool | `true` | — |
  | `internal_hosts` | array of strings | `[]` | each entry an exact host name or `*.suffix`; no IP literals, no scheme, port or path; lower-cased ASCII |
  | `max_file_size` | int (bytes) | 2 GiB | 1 MiB – 50 GiB |
  | `daily_budget` | int (bytes) | 10 GiB | `0` = unlimited |
  | `min_feed_interval` | int (seconds) | 3600 | 3600 – 604800 |

  `*.suffix` matches any host name ending in `.suffix` (one or more labels), not the bare suffix. `SettingsService::assertLinksEnabled()` / `assertFeedsEnabled()` are called by every controller method, by the pre-run gate and by the trigger controller. A capability (`ICapability`) exposes the two switches, the maximum size and the minimum interval to the client — never the hosts list.

## R15. Usage statistics (FR-045)

- **Decision**: `StatisticsService` computes the figures from the app's own tables (links added, feeds by schedule type, runs per day, median run size, share of unchanged runs) and is exposed through `occ files_feeds:stats --output=json`. For the re-upload rate it keeps two daily counters, fed by a listener on file writes larger than 50 MB (written at all / written over a file changed less than 48 h ago). Collection of the re-upload counters happens only when the instance has opted into usage statistics.
- **Rationale**: The opt-in usage survey is a separate app outside this repository; the server side provides the numbers through a stable service and command which that app can read. See open point O3.

## R16. Testing

- **Decision**: PHPUnit tests in `apps/files_feeds/tests` (unit tests with mocks for services and controllers; database tests marked `#[Group('DB')]` for mappers, the budget reservation and the feed claim), Vitest specs next to the front-end sources, and Playwright end-to-end specs in `tests/playwright/e2e/files_feeds`. A small local HTTP fixture server is used in end-to-end and manual validation (see quickstart). Security-relevant behaviour has dedicated unit suites: `AddressGuardTest` (address classes, list matching, mixed results, IP literal forms), `FetcherTest` (per-hop checks, credential scoping, limits, encoding) using Guzzle's mock handler through `IClientService::newClient($handler)`, `FolderAccessTest`, `TriggerControllerTest` (indistinguishable 404s), `UrlRedactorTest`.
- **Rationale**: Repository rule: every logic change comes with tests; runtime behaviour is validated on a live instance.

## R17. Delivery

- **Decision**: The work is several thousand lines. In line with the repository's contribution rules, the plan recommends (a) opening a ticket to agree on the direction before implementation — in particular R2 and O1 — and (b) delivering as a series of pull requests following the user stories: 1) app skeleton, settings, `AddressGuard`/`Fetcher`, Add from link (US1, US5 core); 2) feeds, scheduler and Feeds tab (US2, US3); 3) trigger endpoint (US4); 4) lifecycle listeners (US6); 5) activity, audit completeness and statistics (US7, FR-045).

---

## Open points to confirm

- **O1 – Create-only members and in-place updates (R5).** Decided: updates need the creator's update permission; otherwise later runs fail with a clear reason. The alternative (allowing a feed to replace its own file with only create permission) is more convenient but gives create-only recipients a way to keep changing a file.
- **O2 – Outbound proxy (R2).** Decided: listed internal hosts are contacted directly, public hosts through the proxy. Confirm with the design partners that use a proxy.
- **O3 – Usage statistics delivery (R15).** The category in the usage survey app is a follow-up outside this repository.
- **O4 – Progress display (R12).** Decided: a list header with progress instead of a placeholder row.
- **O5 – Trigger URL shape (R10).** `…/index.php/apps/files_feeds/trigger/{token}` differs from the PRD's example, as the spec already notes.
