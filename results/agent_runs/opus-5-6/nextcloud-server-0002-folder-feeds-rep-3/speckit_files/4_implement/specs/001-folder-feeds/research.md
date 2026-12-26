# Research: Add from Link and Folder Feeds

Findings come from reading this checkout, plus the public sources of Guzzle 7.9, `activity`, `survey_client` and the libcurl documentation, which are not vendored here. Nothing was run: there is no PHP in the planning environment and the `3rdparty` submodule is empty. Points that need confirming on a live instance are marked **Verify**.

## R1. Where the feature lives

- **Decision**: A new bundled app, `apps/files_feeds` (namespace `OCA\FilesFeeds`), enabled by default, with two small core changes (R3, R9) and two internal cache-reset methods (R6).
- **Rationale**: `files_reminders`, `files_versions` and `webhook_listeners` set this pattern. An app gets its own tables, jobs, settings and tests, and can be disabled as a whole. Listeners registered in `IBootstrap::register` are active for WebDAV and OCS requests too.
- **Alternatives considered**: Adding to `apps/files` (always enabled, already large, harder to review). Extending `webhook_listeners` (outgoing calls, admin-owned; opposite direction).

## R2. Running downloads

- **Decision**: Runs are database rows. A short `TimedJob` (`DispatchFeedsJob`, 60 s interval) turns due schedules into rows, recovers abandoned runs and re-queues waiting ones. Each run executes in its own `QueuedJob` (`ExecuteRunJob`), whose argument is only the run ID.
- **Rationale**:
  - `CronService::runCli` starts a new worker every five minutes regardless of a long job in another worker, so a 2 GB download does not hold up other people's feeds (SC-004).
  - `Job::start` and `CronService` write job arguments to the debug log, so addresses and secrets must not be arguments.
  - `QueuedJob` deletes itself before running. A crash therefore loses the job, and only the run row allows recovery.
  - An interval of 300 s would miss every other five-minute cron tick through jitter; 60 s does not.
- **Alternatives considered**: One `TimedJob` per feed (12-hour re-reservation in `JobList::getNext` could start a second copy of a long run). `setAllowParallelRuns(false)` (serialises the whole class, not one feed). One job that performs all downloads (a slow source blocks everyone).

## R3. Address checks (FR-006 to FR-010, FR-049)

What exists: `Client::preventLocalAddress` checks host names, and `DnsPinMiddleware` resolves, checks and pins addresses on every hop. Both switch off completely with `allow_local_address`, with the instance-wide `allow_local_remote_servers`, and pinning also with `dns_pinning => false`. An IP literal currently fails with "No DNS record found".

- **Decision**: Add one internal request option to core: `'nextcloud' => ['address_check' => callable(string $host, list<string> $ips): void]`. When present, `DnsPinMiddleware` always resolves the host (or normalises an IP literal), calls the check with every address, and pins the connection to those addresses. The three switches above do not disable it. Requests without the option behave exactly as today. The app supplies `AddressPolicy` as the check.
- **Rules in `AddressPolicy`**, applied to every resolved address; one bad address refuses the host:
  1. Always refuse loopback, unspecified, link-local, multicast, broadcast and known metadata addresses (`169.254.0.0/16`, `fd00:ec2::254`, `100.100.100.200`), after unwrapping IPv4-in-IPv6 forms with `IpAddressClassifier::getMappedIpv4`.
  2. For internal addresses, also refuse this server: any address in `net_get_interfaces()`, or a host name equal to `overwrite.cli.url` or a `trusted_domains` entry.
  3. If `HostnameClassifier` and `IpAddressClassifier` both say "not local", allow as public.
  4. Otherwise allow only if the host **name** matches the current internal hosts list. IP literals never match.
- **Redirects**: The app disables Guzzle's redirects and follows up to five itself. Each hop is a new checked request. After any public hop the list is treated as empty, so a public start can never reach an internal host. Sign-in headers are added only when the hop's origin equals the saved origin.
- **Proxy**: A pinned `CURLOPT_RESOLVE` entry has no effect when a proxy resolves the name. For proxied hops the middleware sets `CURLOPT_CONNECT_TO` to a checked address, which makes libcurl tunnel through the proxy to that address while TLS still verifies the original name. Hosts in `proxyexclude` are pinned directly.
- **Trade-off to confirm**: The proxy must allow `CONNECT` to IP addresses, including port 80 for `http` sources, and Nextcloud must be able to resolve public names. Otherwise fetches fail closed. Letting the proxy resolve would work with more proxies but would break the FR-008 requirement to check the address actually contacted.
- **Limitation**: Resolution uses `dns_get_record`, so names that exist only in `/etc/hosts` are not found. Document it for admins.
- **Alternatives considered**: `allow_local_address => true` for listed hosts (disables all later checks). Resolving in the app before calling the client (time-of-check gap). A private Guzzle client in the app (duplicates proxy, certificate and user-agent handling).

## R4. Size, budget and stall limits during download

- **Decision**: `Fetcher` uses `IClient::get` with `timeout => 0`, `connect_timeout => 30`, `http_errors => false`, `on_headers`, `progress` and a custom PSR-7 `sink`.
  - `on_headers` throws before the body for redirects, error answers, an announced size over the maximum, or one over the remaining budget. No error body is read or shown.
  - The sink counts unpacked bytes, hashes them (SHA-256), and refuses bytes past the size limit or the reserved budget.
  - `progress` runs about once a second even when nothing arrives. It keeps a rolling 10-minute window and fails when less than 1 MiB arrived in it. It also updates the run's heartbeat every 30 seconds.
- **Rationale**: `CURLOPT_LOW_SPEED_*` measures momentary speed, so bursty but healthy sources would be cut off or slow ones missed. Guzzle passes `progress` and `sink` straight to curl, and exceptions thrown there end the transfer.
- **Counting rule**: Charge the larger of bytes on the wire and unpacked bytes, so compression cannot be used to exceed the budget.
- **Verified** (bundled Guzzle, curl 8.14.1, with and without a proxy):
  - An exception from `on_headers` ends the transfer at once and arrives wrapped in a `RequestException`. Through a proxy, `on_headers` is also called for the proxy's answer to `CONNECT`, which has to be ignored.
  - Exceptions from `sink` and `progress` do **not** end the transfer. They surface only after the source has sent everything, and Guzzle drops the return value of `progress`.
  - A sink that returns 0 instead of the number of bytes ends the transfer at once (curl error 23).
- **Result**: The sink keeps the reason and returns 0; it also measures the 10-minute window (`StallGuard`). Complete silence never reaches the sink, so `CURLOPT_LOW_SPEED_LIMIT` = 1 with `CURLOPT_LOW_SPEED_TIME` ends it (curl error 28). `progress` is only used for the heartbeat.
- **Unpacking**: Requests are sent with `Accept-Encoding: identity` and `decode_content => false`. If a source compresses anyway, `LimitedSink` unpacks the body itself, so that both sizes can be limited while the bytes arrive.
- **Alternatives considered**: `stream => true` with a read loop (Nextcloud installs `CurlHandler` explicitly, which buffers rather than streams).

## R5. Budget without races (FR-050)

- **Decision**: One row per person and day. Reserve with a single conditional statement: `UPDATE … SET bytes = bytes + :n WHERE user_id = … AND day = … AND bytes + :n <= :budget`. Zero affected rows means the budget is used up. An announced size is reserved in full before the body; otherwise 16 MiB blocks (or whatever remains) are reserved ahead of the bytes. Unused reservation is returned at the end.
- **Midnight**: When the server-time-zone day changes, the unused part of the old reservation is returned and the rest is reserved against the new day.
- **Crash**: The reservation of an abandoned run stays charged for that day. This can under-use the budget but never exceed it.
- **Day**: `IDateTimeZone::getDefaultTimeZone()` (`default_timezone`), because PHP's own default is always UTC in Nextcloud.
- **Alternatives considered**: Checking before the run only (simultaneous runs pass together). `SELECT … FOR UPDATE` held during the download (locks for hours).

## R6. Folder membership and fresh access checks

- **Decision**: A person is a member if their account is enabled and `getUserFolder($uid)->getById($folderId)` returns at least one folder with `PERMISSION_CREATE`. This covers ownership, every share type, parents, expiry and share permissions with existing code. Nothing is derived from the share table directly.
- **Fresh checks in workers**: A download may last hours while the process holds cached users, groups and mounts. Before writing, `AccessService` clears them: `ISetupManager::tearDown()`, `IUserConfig::clearCache($uid)`, and new internal `clearCache()` methods on `OC\User\Manager` and `OC\Group\Manager` (both already clear these arrays privately). It also re-reads the feed row, which other processes mark as paused.
- **Losing access** (FR-042, SC-008), two layers:
  1. Listeners queue `CheckAccessJob` for affected people on share deletion, share change, `UserShareAccessUpdatedEvent`, group removal or deletion, account disabling and account deletion. Account deletion pauses feeds at once, while the display name is still known.
  2. The dispatcher re-checks active feeds at least every 10 minutes, to catch expiry and external directories, which send no event. Checks are grouped by creator and skipped for creators who own the folder and are enabled.
- **Remaining members**: `IManager::getAccessList($folder, true, true)` gives candidates; each is confirmed with the membership check. This runs in `NotifyMembersJob` in batches of 100.
- **Alternatives considered**: Events only (misses expiry). Sweep only (slower, and wasteful as the first line). `NodeWritten` permission checks at write time only (the write uses the owner's storage, so nothing would stop it).

## R7. Which folders support feeds (FR-005, FR-041)

- **Decision**: `FolderLocator` finds the storage of the folder ID through `IUserMountCache::getMountsForFileId` and accepts it only if it is a home storage (`IHomeStorage`) and the path is below `files/`. The home's user is the current owner. The possible answers are *home folder of X*, *exists but unsupported*, and *gone*.
- **Rationale**: Both `Home` and `HomeObjectStoreStorage` implement `IHomeStorage`. Allowing only that excludes Team folders, external storage, federated shares and any future mount type. Ownership transfer keeps file IDs, so the new owner is found without special handling. A folder in the trash bin is outside `files/` and counts as gone.
- **One-off links** use the person's own view of the folder, so they also work in Team folders and on external storage.
- **Encrypted**: End-to-end encrypted folders (`$folder->isEncrypted()`) are refused for both.

## R8. Writing the file (FR-012, FR-026, FR-027, FR-040)

- **Decision**: `FileWriter` works in the folder owner's filesystem with the creator as active user.
  1. Tear down the filesystem, set the creator with `IUserSession::setVolatileActiveUser`, then set up the **owner's** filesystem first. Hooks are only sent for paths below the default root, so setting up the creator's filesystem first would silently skip versions and activity.
  2. On storages where `needsPartFile()` is true, write to a hidden `.part` file in the same folder, check access again, then `View::rename` it onto the target. `View::rename` treats this as a write: it sends write hooks, takes exclusive locks and keeps the target's file ID.
  3. On object storage, check access and call `putContent`. The upload finishes before the entry changes. A `.part` rename there would change the file ID.
  4. Always remove the `.part` file and restore the previous active user in `finally`.
- **Effects**: Quota is the owner's. Versions are created by `files_versions` as usual with the creator as author. Access control wrappers evaluate the creator. Activity attributes the change to the creator, not the owner.
- **Locks**: `LockedException` is retried every 15 seconds for up to 15 minutes, with access re-checked each time.
- **One-off links**: Written through the adder's own view of the folder, with the same steps. They only create new files, so upload permission is enough, and this also covers Team folders and external storage. The file still lands in the owner's storage.
- **Names**: `IFilenameValidator`, after reducing any input to its last path component. Links use `Folder::getNonExistingName`, which gives `name (2).ext`. Feeds refuse a taken name.
- **Creators who may upload but not edit**: `files_versions` refuses to record them as author of the version and logs that. The version itself exists.
- **Verified**: With per-user-key server-side encryption, a background job can neither create nor replace files. Such runs fail with `write_refused` and leave the current file alone. Master-key encryption works.
- **Alternatives considered**: `File::putContent` on local storage (overwrites in place, so a failed write could damage the current file). `OCA\DAV\Connector\Sabre\File::put` (does the same steps but reads request headers and cannot check access before publishing). Writing as the creator through their share (fails for members who may upload but not edit).

## R9. Trigger endpoint (FR-033 to FR-039)

- **Decision**: `POST /index.php/apps/files_feeds/trigger/{token}` with a 48-character random token and no feed number. A SHA-256 hash is stored for lookup, and the token itself encrypted so members can copy it again. It is a plain `Controller` with `PublicPage` and `NoCSRFRequired`.
- **Body**: Read from `php://input`. PHP keeps it readable for curl's default form content type. `multipart/form-data` leaves it empty, so that type is answered 400. Bodies over 64 KiB are answered 400.
- **Unknown URLs**: The controller throttles through the brute-force protection. Paused, non-triggered and switched-off feeds get the same answer without the delay counter. Those callers hold a real URL, and one paused feed must not slow down a build server's other feeds.
- **Rate limit**: `ILimiter` counts per address and can be switched off by configuration. Use a counter on the feed row, raised with a conditional `UPDATE` per calendar minute. Every call with a valid URL counts, including rejected ones.
- **Queue limit**: Lock the feed row (`forUpdate`), count waiting runs, insert if below 10, in one transaction.
- **Signature**: `X-Nextcloud-Signature: t=<unix seconds>,v1=<hex HMAC-SHA256 of "<t>.<raw body>">`. This is a widely used format and works from a shell with `openssl`. A unique hash of the accepted signature on the run row rejects repeats, also across web servers. Clocks may differ by 5 minutes in either direction.
- **Logs**: Every log line and audit entry contains the request URL (`LogDetails`), so any message logged during a trigger call would store the secret. Core's `LogDetails` replaces the token with `***`. Controller and service parameters use `#[\SensitiveParameter]`. The web server's own access log cannot be changed from here; document it for admins.

## R10. Secrets

- **Decision**: `ICrypto` for sign-in details, signing secret and trigger token. The origin is stored inside the encrypted value as well as beside it, so a changed database row cannot send a password elsewhere. A token is sent as `Authorization: Bearer`, a username and password as Basic.
- **Edits**: Compare normalised origins (lower case, punycode, default port, no trailing dot). `http` to `https` counts as a change.
- **Alternatives considered**: `ICredentialsManager` (separate table keyed by user; feeds are shared and outlive a creator).

## R11. One run per feed, three per person (FR-031)

- **Decision**: Two nullable columns with unique indexes on the run row, `running_feed_id` and `user_slot` (`<hash of uid>:<0–2>`). Claiming a run is one `UPDATE … WHERE state = 'waiting'`. A unique-constraint error means the slot is taken. Both are cleared when the run ends. A worker always claims the feed's oldest waiting run, which keeps the order.
- **Abandoned runs**: No heartbeat for 30 minutes means failed. Writing sends heartbeats through a stream wrapper. A worker checks its claim token before publishing, so a revived worker cannot write.
- **Alternatives considered**: `ILockingProvider` (locks expire during long downloads and cannot count to three). Counting before claiming (races).

## R12. Schedules

- **Decision**: Store type, minute of day, weekday, time zone name and the next due time. Compute with `DateTimeImmutable` in the stored zone. Hourly feeds repeat at the minute they were created, which spreads load. After a gap, run once and compute the next slot from now.
- **Minimum interval**: The next slot must be at least the interval after the previous slot. Daily and weekly feeds get one hour of tolerance; otherwise a one-day minimum would skip a day when clocks go forward. Changing the setting recomputes stored due times.

## R13. Following files and folders

- **Decision**: Store file and folder IDs, not paths. Listen to `NodeRenamedEvent` and `NodeDeletedEvent`. A deleted or moved folder sends one event, not one per child, so the listener re-locates all feeds of the affected owner by ID. The same check runs before each run as a safety net.

| Found | Action |
|---|---|
| Folder gone or in trash | Delete the feed |
| File gone or in trash | Delete the feed |
| File in the folder with another name | Adopt the name (unless the feed itself renamed it) |
| File in another folder | Pause, notify members; resuming creates a new file |
| Folder on unsupported storage | Pause, notify members |

- **As built**: Only the event adopts a new name. The check before a run does not, because it cannot tell a rename by a person from one by the feed whose event was lost.
- Resuming after any pause lets go of a file that is in another folder by then, not only after `file_moved`.
- Core reports deleted folders as `NonExistingFile`, so the listener looks at the node's type instead of its class.
- A changed file name of a feed renames its file with the next run.

## R14. Activity, notifications, audit

- **Decision**: Publish Activity with `IManager::bulkPublish` to all members, with the folder as object and the creator or acting member as author. Notifications use `INotifier`. Audit entries use `CriticalActionPerformedEvent` with `files_feeds.*` operation names. Unlike `Job` logging, these events carry only values from `contracts/events.md`.
- **Rationale**: These are the existing public interfaces; `admin_audit`, `activity` and `notifications` need no change.

## R15. Telemetry (FR-057)

- **Finding**: Opt-in telemetry is the separate `survey_client` app. Its categories are hard-coded, so this repository alone cannot add to its report.
- **Decision**: `StatisticsService::getReport()` returns the FR-057 figures as plain numbers. A small companion change in `nextcloud/survey_client` adds a category that calls it. FR-057 is not complete until that is released.
- **Re-uploads**: Only while `survey_client` is enabled, a listener stores a keyed hash of folder ID and file name with a timestamp for uploads of 100 MB or more, for 48 hours, and counts matches. Files written by this feature are ignored. The 100 MB threshold is an assumption; the source of the 11% baseline should confirm it.

## R16. Frontend

- **Decision**: Vue 3, `@nextcloud/files` `addNewFileMenuEntry` and `registerSidebarTab`, `@nextcloud/vue` components, and vite entries `init`, `sidebar` and `settings-admin`. No new npm packages.
- **Placeholder**: A `File` node with `NodeStatus.LOADING`, added with `files:node:created`. It is restored from the pending-links endpoint on `files:list:updated`, so it survives a reload. It polls every 3 seconds while visible and is then replaced by the real node.
- **Contexts**: Scripts load on `LoadAdditionalScriptsEvent` and `LoadSidebar` only, so public pages, the Smart Picker and reference widgets never get them. The server refuses such calls anyway.

## R17. Admin settings

- **Decision**: `ISettings` (not `IDelegatedSettings`, because FR-046 allows administrators only) in the existing `sharing` section, saved through an admin-only OCS endpoint with password confirmation. Defaults are in a `ConfigLexicon`. Values are checked on save, and limited or ignored again on read because `occ config:app:set` bypasses the endpoint.
- **Fresh values**: Workers call `IAppConfig::clearCache()` before each run (FR-047).

## R18. Decisions made during implementation

- A run is dropped (`skipped`, `paused`) if its feed got another creator in the meantime, because it was checked and budgeted for the former one.
- A link that is refused when it starts, because access was lost or the feature was turned off, ends as `skipped` and still sends `link_failed`.
- Saved sign-in details that cannot be decrypted fail the run as `sign_in_refused`. The source is not contacted without them.
- A host name without a DNS answer gives `address_not_allowed`, like an internal one, so that nobody learns which internal names exist.
- In the audit log, a query parameter without `=` is masked completely, because it may be a token.
- The minimum interval also counts from a catch-up run. A feed that catches up at 09:00 with an interval of one hour skips a slot at 09:20.
- The dialog offers every schedule and tells when the minimum interval makes the feed run less often, instead of hiding types.
- With server-side encryption, a `.part` file that replaces a file is named after it, and is published by the storage object that wrote it. Otherwise the file gets a new key and earlier versions become unreadable. If the name leaves no room for the suffix (over 255 bytes), the content is written directly under an exclusive lock.
- Free space is checked before writing, because encryption bypasses the check of the quota.
- Addresses are marked as sensitive parameters, because stack traces in the log would show the values in their query.
