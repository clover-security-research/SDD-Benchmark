# Research: Add from Link and Folder Feeds

Phase 0 output for [plan.md](./plan.md). Requirement numbers refer to [spec.md](./spec.md). Findings marked **(checked)** were confirmed in this checkout or by running the tool; the PHP server itself could not be run here (no PHP, `3rdparty` submodule not checked out).

## R1. Where the feature lives

- **Decision**: Everything goes into the existing `files` app, under a `Feeds` sub-namespace per layer (`Service/Feeds`, `Listener/Feeds`, …). Core gets one small change (R6).
- **Rationale**: The spec rules out a new app. A sub-namespace keeps about 40 new classes apart from the existing flat folders.
- **Alternatives considered**: A new app `files_feeds` (excluded by the spec); `webhook_listeners` (outbound calls only, different purpose).

## R2. Reaching only permitted addresses (FR-007 – FR-012)

- **Decision**: `SourceFetcher` handles each connection itself, one hop at a time:
  1. Parse the URL; refuse anything but `http`/`https`, and any user info.
  2. Reload settings (`IAppConfig::clearCache()`), resolve the host, and classify **every** returned address.
  3. If all are permitted, connect with `IClientService` using `allow_redirects: false`, `nextcloud.allow_local_address: true` and `CURLOPT_CONNECT_TO: ['::<checked ip>:<port>']`.
  4. On a redirect, resolve `Location` against the current URL and start again at 1. At most 5 redirects.
- **Rationale**:
  - The stock client is all-or-nothing: `allow_local_address` skips `DnsPinMiddleware` and the redirect check, and `allow_local_remote_servers` turns both off for the whole instance **(checked)**. FR-010 needs one rule in both cases.
  - The empty host and port in `CONNECT_TO` match every request, so the connection goes to the checked address even if curl parses the URL differently from PHP.
  - `CURLOPT_RESOLVE` has no effect behind a proxy, where the proxy resolves the name. With `CONNECT_TO`, curl sends `CONNECT <checked ip>:<port>` to the proxy instead **(checked with curl 8.21)**. Certificate checks and `Host` still use the original name.
  - The bundled Guzzle lists `CURLOPT_CONNECT_TO`, `LOW_SPEED_LIMIT` and `LOW_SPEED_TIME` as supported raw options **(checked at the pinned 3rdparty commit)**.
  - A new client per hop means no connection from an earlier hop is reused.
- **Address classes** (`AddressPolicy`):

  | Class | Contents | Result |
  |-------|----------|--------|
  | Forbidden | loopback, link-local, unspecified, multicast, broadcast; metadata endpoints outside link-local: `fd00:ec2::254`, `fd20:ce::254`, `100.100.100.200`, `168.63.129.16` | always refused |
  | Private | anything else for which `OC\Net\IpAddressClassifier::isLocalAddress()` is true | only if the URL's host is on the internal hosts list |
  | Public | the rest | allowed |

  IPv4 addresses embedded in IPv6 are unwrapped first with `IpAddressClassifier::getMappedIpv4()`, which covers mapped, NAT64, 6to4 and Teredo. If a host returns a mix, the strictest class applies. Private IP literals are always refused, because the list accepts host names only.
- **Name resolution**: `HostResolver` combines `gethostbynamel()` (honours `/etc/hosts`, common for internal systems) with `dns_get_record(DNS_AAAA)`. No caching. `DnsPinMiddleware::dnsResolve()` is private and ignores `/etc/hosts`, so it is not reused.
- **Several addresses**: tried in order until one connects, sharing one 30-second budget.
- **Same message for everyone**: refused and unresolvable hosts both give "This address can't be reached from Nextcloud".
- **Known limitation**: a proxy that refuses `CONNECT` by IP address or to port 80, or a server that cannot resolve public names itself, makes runs fail. This fails closed and must be in the admin documentation.
- **Alternatives considered**: extending `Client`/`DnsPinMiddleware` with a policy option (changes security code used by every app); checking only with `IRemoteHostValidator` (returns true whenever the general setting is on, and does not pin); comparing `CURLINFO_PRIMARY_IP` afterwards (request already sent).

## R3. Size, budget, time and completeness limits (FR-013 – FR-017, FR-023)

- **Decision**: No separate `HEAD`. The size is read in Guzzle's `on_headers` callback, before the body, and the transfer is aborted there if it is too large, does not fit the budget or is not a `200`. The body goes to `LimitedSink`, a PSR-7 stream that counts, limits, hashes and writes to a temp file. A short return value from `write()` makes curl stop.
- **Encoding**: request `Accept-Encoding: identity` with `decode_content: false`. If the source sends gzip or deflate anyway, `LimitedSink` decodes it with `inflate_add()` and checks both sizes after every piece. Any other encoding fails the run. Letting curl decode would hide the transferred byte count.
- **Completeness**: status exactly `200`, no curl error (curl reports a short body against `Content-Length` or broken chunking), and a finished gzip stream. A body that ends by closing the connection with no announced size cannot be verified and is accepted.
- **Time**: `connect_timeout` 30 s, `LOW_SPEED_LIMIT` 1 byte/s over `LOW_SPEED_TIME` 300 s, and `timeout` = what is left of 6 hours. All are shared across hops. The client's default 30-second timeout must be overridden.
- **Counting**: body bytes of every response count, including redirects and errors. Response headers are not counted.
- **Temp files**: `ITempManager`. The handle stays open until storing ends, because `TempManager::cleanOld()` in a parallel cron process deletes temp files unchanged for an hour **(checked)**.
- **Alternatives considered**: `HEAD` first (often wrong or unsupported, and one more connection to police); Guzzle's `stream` option (has no effect with the `CurlHandler` that `ClientService` sets).

## R4. The daily budget as a hard ceiling (FR-014, FR-015, SC-009)

- **Decision**: Bytes are reserved in the database **before** they are received, with one conditional statement: `UPDATE … SET bytes = bytes + :n WHERE user_id = :u AND day = :d AND bytes + :n <= :budget`. One affected row means granted.
  - Announced size: reserve all of it at the start. If refused, the run is skipped.
  - No announced size: reserve 8 MiB at a time, or the remainder if less is left. The transfer stops while at least one curl write (16 KiB) of reservation remains, so the ceiling is never crossed.
  - Unused reservation is returned at the end. If the process dies it is not returned; it lapses at the end of the day.
  - At midnight in the server time zone the open reservation moves to the new day, or the run stops if it does not fit.
- **Rationale**: Works across parallel processes on all supported databases without long transactions or locks, and every error is on the safe side.
- **Alternatives considered**: recording usage afterwards (parallel runs overshoot, as in the PRD); a lock per person (would make their feeds wait for each other, against FR-027).

## R5. Running: queue, concurrency, schedule (FR-006, FR-018 – FR-020, FR-027, SC-003)

- **Decision**:
  - `RunTransfer`, a `QueuedJob` with parallel runs allowed, handles one run. Its argument is only the run ID, since cron logs job arguments **(checked)**.
  - `ScheduleFeeds`, a time-sensitive `TimedJob` every 5 minutes, queues due feeds, recovers abandoned runs and re-queues waiting runs that lost their job (for example while the feature was off).
  - `MaintainFeeds`, daily, removes feeds whose folder is gone, checks creators' access, refreshes stored owners and deletes usage older than 7 days.
  - A unique index on (`subject_type`, `subject_id`, `state`) in the run table allows one `waiting` and one `running` run per feed. Starting is an update from `waiting` to `running` that fails on the index if one is running already.
- **Concurrency**: system cron starts a new process every 5 minutes, and `occ background-job:worker` adds more. One slow feed therefore blocks one process, not the others.
- **Abandoned runs**: a heartbeat is written about once a minute. A run is abandoned after 15 minutes without one, or 2 hours in the storing phase. Moving to `storing` is a conditional update on the run's claim token, so an abandoned process that wakes up cannot store.
- **Next run**: calculated in the feed's time zone from the planned time, not the actual start, so cron delay does not shift or skip runs. The minimum interval is applied to wall-clock times, which keeps "daily" valid across clock changes. It is checked again when a feed is due, so a raised minimum applies to existing feeds. A missed period leads to one run.
- **Alternatives considered**: one `TimedJob` per feed (cannot do exact times); a single job looping over all feeds (a slow one holds up the rest).

## R6. Checking the creator's access (FR-028, FR-041, SC-010)

- **Decision**: `FolderAccess::isMember($uid, $folderId)` looks the folder up in that user's own files and requires an enabled account and a node with create permission. All of `getById()`'s results are considered, because the same folder can be reachable by several shares. For runs it first drops everything cached in the process: `ISetupManager::tearDown()`, `IUserConfig::clearCache($uid)`, and the user and group manager caches; then `setupForUser()` for a complete mount setup.
- **Core change**: `OC\Group\Manager::clearCaches()` becomes public and `OC\User\Manager` gets the same method. Neither can be cleared today without dropping the back ends **(checked)**, so a 6-hour run would still see the group membership from its start. Both are private API; no `OCP` change.
- **Noticing changes early**: listeners for share deletion, `UserShareAccessUpdatedEvent`, group removal and deletion, account change and deletion, plus the legacy `post_update_permissions` hook (no typed event exists for reduced permissions), queue `CheckFeedAccess` for the feeds concerned. Expired shares raise no event and are found by the next run or `MaintainFeeds`.
- **Alternatives considered**: `IShareManager::getAccessList()` for the decision (no permission information; used only to list candidates for notifications); a second job for storing (the same worker process may pick it up with the same caches, and the temp file may be on another server).

## R7. Replacing content without risking the current file (FR-017, FR-022, FR-029)

- **Decision**: `FeedFileWriter` follows the approach of `OCA\DAV\Connector\Sabre\File::put()`: write a `.part` file next to the target, take an exclusive lock, emit the write hooks, `moveFromStorage()` onto the target, update the cache, emit the post hooks. Storages with `needsPartFile() === false` (object storage) are written directly, as their writes are already atomic.
- **Rationale**: `File::putContent()` with a stream opens the target with `'w'` and copies into it **(checked in `View::file_put_contents()`)**, so a full disk would destroy the current content. A `View::rename()` over the target would replace the file ID and break shares and favourites.
- **Details that are easy to get wrong**:
  - Hooks fire only for paths inside the *default* filesystem view, which belongs to the first user set up after a teardown. The access check sets up the *creator*. The writer must tear down and set up the *owner* first, or **no version is created**. The repeated access check before the swap has the same effect, so the setup is done again after it.
  - `setVolatileActiveUser($creator)` is set while storing, so file access control and version authorship see the creator, and is reset in `finally`.
  - The quota wrapper ignores `.part` files, so free space is compared with the size increase before writing.
  - Choosing a free name and creating the file happen under one `ILockingProvider` lock per folder.
  - `LockedException` gives the result `postponed`: no failure, retried at the next run.
- **Perspective**: feeds are stored as the folder owner (FR-029). Links are stored as the person who added them, because group folders and external storage may have no owner.
- **Alternatives considered**: `putContent()` (above); reusing the DAV class (reads headers of the current HTTP request and ties `files` to `dav`).

## R8. Where feeds are allowed (FR-021)

- **Decision**: `FolderSupport` looks at the folder from the **owner's** side: storage must be `IHomeStorage`, and neither the folder nor a parent may have `isEncrypted()` (on folders this means end-to-end encryption). Checked on create, edit, resume and in both run checks. `GET /feeds` returns `supported`, so the interface needs no rules of its own.
- **Rationale**: From the recipient's side a shared group folder looks like any other share. Group folders, external storage and federated shares are not home storages.

## R9. Secrets (FR-033 – FR-035, SC-008)

- **Decision**: Sign-in details are one JSON value encrypted with `ICrypto`, **including the source they were entered for**. The fetcher adds the `Authorization` header only when the source of the current hop equals the source inside the encrypted value. The signing secret is encrypted separately.
- **Rationale**: One rule covers redirects, trigger URLs and edits. Even a wrong combination of URL and details in the database cannot send them elsewhere.
- **Edits at the same time**: feeds have a `revision`, and saving is `UPDATE … WHERE id = ? AND revision = ?`. Otherwise one member's new details could combine with another's old URL. A conflict gives `409`. Runs remember the revision they started with, which also detects outdated results (FR-028).
- **Logging**: Guzzle exception messages contain the URL and part of the response. They are mapped to a `FailureReason` and never logged or passed on. URLs are reduced by `SourceUrl::forAudit()`, which drops user info, query and fragment.
- **Unreadable secrets**: the run fails with "enter the sign-in details again"; signed trigger calls get `401`.
- **Alternatives considered**: `ICredentialsManager` (per user, whereas feeds change hands).

## R10. Trigger endpoint (FR-036 – FR-040)

- **Decision**: `POST /index.php/apps/files/feeds/trigger/{token}`, with a 48-character random token and no feed number. The database holds its SHA-256 (unique index, for lookup) and an encrypted copy so members can see the URL.
- **Order of checks**: feature on, token known, feed active and *When triggered* → else `404`; signature → `401`; body → `400`; rate → `429`; then queue → `202`. Rejected calls therefore never use the feed's allowance.
- **Body**: `php://input`, whatever the content type; at most 16 KiB. Only `url` and `name` are accepted; any other field, such as a misspelt `URL`, gives `400` rather than silently fetching the saved URL. (A JSON body field `token` would override the route parameter in `IRequest` **(checked)**. This gains a caller nothing, since the value must be a valid token either way.) If `Content-Length` is above 0 but the input is empty (`multipart/form-data`), the answer is `400`.
- **To verify on a live instance**: `OC::handleRequest()` rethrows a JSON decoding error before routing. If anything reads a parameter earlier in the request, a malformed body sent as `application/json` gives a `500` error page and a log entry with the trigger URL, instead of our `400`. Decoding is lazy, so reading the code does not settle it. A Behat scenario covers it; if it fails, core must leave the error to the controller for this route.
- **Limit per feed**: `ILimiter::registerAnonRequest()` with the feed in the identifier and a constant address. The controller attribute counts per caller, which FR-040 rules out. Two calls at the same moment may both pass at the limit; the single waiting slot bounds the effect. An instance that sets `ratelimit.protection.enabled` to false also disables this limit.
- **Guessing**: `#[BruteForceProtection]`; `throttle()` for unknown tokens and wrong signatures. Not for a known token of a paused feed, which would punish a legitimate pipeline.
- **Logging**: log entries contain the request URI **(checked in `LogDetails`)**. No audit event is therefore emitted during a trigger call; the run is recorded by the background job, using the client IP saved with it.

## R11. Activity, notifications, audit log (FR-046 – FR-049)

- **Decision**: Services dispatch internal typed events (`FeedChangedEvent`, `TransferFinishedEvent`). Three listeners turn them into Activity, notifications and `CriticalActionPerformedEvent`, which `admin_audit` already records. Audit events carry no name resembling a secret, only names of changed fields.
- **Activity recipients**: everyone with access to the folder, found with `getAccessList()` and sent with `IManager::bulkPublish()`. View-only people are included, as the spec says.
- **Budget notice**: a `notified` flag in the day's usage row, set by conditional update, limits it to one per day.
- **Settings changed with `occ`** are already covered by the audit log's console entries.

## R12. Telemetry (FR-050, SC-002)

- **Decision**: Daily counters in `files_transfer_stats`, written only when the instance opted in, and `FeedStatistics::getReport()`. Run sizes are counted in power-of-two buckets, so the median is an estimate. A re-upload is a write of more than 50 MB over a file with an `upload_time` less than 48 hours ago, not made by this feature.
- **External dependency**: reports are sent by `survey_client`, a separate repository not present here. Opt-in is detected by that app's monthly job being registered; both this check and the reading of `getReport()` **need confirmation and a companion pull request there**. Until then nothing is sent.
- **Limit**: a file deleted and uploaded again is not counted, so the 11% starting value must be measured again with this definition.

## R13. Interface

- **Decision**: Vue 3, `@nextcloud/vue`, `@nextcloud/files` registries, as in the rest of the app.
  - *New → Add from link*: `addNewFileMenuEntry`, only outside public shares and with create permission.
  - Pending links: `registerFileListHeader`, a compact list with progress above the files, polling `GET /links` while something is pending. Rows cannot be inserted into the file list without a real node.
  - *Feeds* tab: `registerSidebarTab`, for folders with create permission outside public shares, loaded on demand as in `files_versions`. It also works in the sidebar opened outside the Files app.
  - Settings: a second section in the app's admin page.
- **Settings location**: "Admin settings → Files" does not exist in this checkout; the app's existing settings are under *Basic settings*. A new admin section `files` is added for the new form only. The existing form stays where it is.

## R14. Database access

- **Decision**: `OCP\AppFramework\ORM` entities and `Repository`, as `OpenLocalEditorMapper` already uses, with the query builder for conditional updates. No joins with `filecache`, which may be sharded; use `IFileAccess::getByFileIds()`.

## R15. Decisions on open details

| Topic | Decision |
|-------|----------|
| Name after a triggered run with `name` | The file keeps it until a later trigger or edit renames it. |
| Trigger `name` with unchanged content | No rename, following FR-025. |
| Editing the file name | Renames the existing file at once; `409` if taken, `423` if locked. |
| Resuming | Clears failures and plans the next run; does not run at once. |
| Hourly feeds | Run at the minute they were created, which spreads load. |
| Lock conflict on a triggered run | Result `postponed`; the content comes with the next trigger or *Run now*. |
| Not enough budget for a link | The link is removed and its owner gets the usual "failed" notice with the reason. |
| Master switch off with links pending | They stay and continue when it is turned on. |
| Requests while a feature is off | `403` for everyone, before any lookup. |
| Empty `200` response | Counts as valid content. |
| Numbering of taken names | Uses `Folder::getNonExistingName()`, which starts at `(2)` as required. |
| File name of a download (FR-003) | In order: name typed by the user; `Content-Disposition` (`filename*` before `filename`); last path segment of the saved URL; `download`. Names from the source go through `IFilenameValidator::sanitizeFilename()`. The interface sends a name only if the user changed the suggestion. |
