# Research: Add from Link and Folder Feeds

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

All findings come from reading this checkout. PHP and the `3rdparty` submodule were not available, so nothing here was executed. Points marked **Verify** must be confirmed by a test during implementation.

## R1. Where the code lives

- **Decision**: In the bundled `files` app, under a `Link` sub-namespace per layer (`OCA\Files\Link\…`). No new app.
- **Rationale**: The specification requires it. `files` already owns the *New* menu, sidebar, admin form, notifier and activity provider.
- **Alternatives considered**: A new bundled app would isolate the code but contradicts the specification. `files_external` or `files_sharing` have the wrong scope.

## R2. Safe outbound requests (FR-007 to FR-012)

- **Decision**: Use `IClientService::newClient($handler)` (handler parameter available since 35.0) with our own `GuardedCurlHandler`. For every request it:
  1. resolves the host,
  2. checks **all** resulting addresses with `AddressPolicy`,
  3. connects to one checked address through `CURLOPT_CONNECT_TO`, with `CURLOPT_FRESH_CONNECT` and `CURLOPT_FORBID_REUSE`, and `CURLOPT_PROTOCOLS` limited to HTTP and HTTPS.

  If the connection cannot be established, the next checked address is tried. `allow_redirects` is `false`; `SourceClient` follows at most 5 redirects itself, so each hop is a new, fully checked request. The request sets `nextcloud.allow_local_address = true` only so that the default checks do not reject listed hosts before our handler runs.
- **Rationale**:
  - `Client::isLocalAddressAllowed()` is all-or-nothing. With `allow_local_address`, both the redirect check and `DnsPinMiddleware` are skipped, so it cannot express "this one host".
  - `DnsPinMiddleware` can be turned off (`dns_pinning`) and is skipped when `allow_local_remote_servers` is on. The specification wants the hosts list to apply in both cases.
  - Checking in the lowest handler closes the gap between check and connection (changed name resolution).
  - Reusing `IClientService` keeps the certificate bundle, proxy configuration and user agent.
- **Proxy**: With an outbound proxy, the proxy would normally resolve the name, which would bypass the check. libcurl switches to tunnelling when `CURLOPT_CONNECT_TO` is used with an HTTP proxy, so the proxy receives the checked IP address. The proxy must therefore allow `CONNECT` to IP addresses, and the server must be able to resolve names. The second condition already applies to every request today through `DnsPinMiddleware`. **Verified** (T018) with a logging `CONNECT` proxy: it only received `CONNECT` with the checked IP address and no sign-in details, and refused addresses never reached it. Two findings:
  - curl passes the proxy's own answer to the header callback, which hid the size of the file. `CURLOPT_SUPPRESS_CONNECT_HEADERS` prevents that.
  - If the address already contains an IP address, curl sends a normal proxy request instead of `CONNECT`. The proxy has no name to resolve in that case.
- **Resolution**: DNS A/AAAA/CNAME lookup as in `DnsPinMiddleware`. `dns_get_record()` ignores the hosts file, so for a *listed* host without a DNS answer, fall back to `gethostbynamel()`. The resolver is a small class of its own so that tests can replace it.
- **Host parsing**: Parse once with Guzzle's `Uri`, convert to ASCII with `idn_to_ascii`, lower-case, strip a trailing dot, and send exactly that normalised URI. Reject user info, percent-encoded hosts and non-canonical IPv4 forms (`127.1`, `0x7f000001`, `2130706433`), because curl would interpret them itself.
- **Alternatives considered**: Extending `DnsPinMiddleware` and `Client` with an allow-list option would change security-critical code used by every app. `IRemoteHostValidator` plus a normal request checks the name, not the connected address.

## R3. Which addresses are acceptable (FR-008 to FR-011)

- **Decision**: `AddressPolicy::check(host, ips)`:
  - **Always refused**, listed or not: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), link-local (`169.254.0.0/16`, `fe80::/10`), multicast, broadcast, and known cloud metadata addresses outside those ranges (`fd00:ec2::254`, `100.100.100.200`, `192.0.0.192`, `168.63.129.16`). IPv4 addresses embedded in IPv6 are unwrapped with `IpAddressClassifier::getMappedIpv4()` first.
  - **Internal** (allowed only for listed hosts): `IpAddressClassifier::isLocalAddress()` or `HostnameClassifier::isLocalHostname()` is true.
  - **Public**: everything else.
- `InternalHostList` accepts exact host names and `*.` suffixes, compared label by label. It rejects `*`, `*.`, a wildcard over a single label (`*.internal`, `*.com`), IP addresses, ports, schemes and paths.
- Resolution failure, refused address and unlisted host all raise one `AddressRefusedException` with the one fixed message. The detailed reason is not logged with the user-visible result.
- **Rationale**: Reuses the core classifiers; the extra ranges are needed because a listed host bypasses `isLocalAddress()`.
- **Decision on wildcards over one label**: `*.internal` would cover practically the whole internal network, so it is rejected as too broad. This is stricter than FR-010, which only requires rejecting entries that match every host.
- **Decision on IP addresses in the list**: FR-050 allows "host names or `*.` domain suffixes", so IP literals are rejected with an explanation. Instruments without a DNS name need one.

## R4. Credentials on the wire (FR-016, FR-017)

- **Decision**: `Origin` value object (scheme, host, effective port). `SourceClient` adds the `Authorization` header per hop, only if the hop's origin equals the origin of the *saved* address. `http` to `https` on the same host is a different origin, so credentials are not sent. Editing the origin without explicit new sign-in returns `400`; the server never relies on the dialog for this.
- **Rationale**: Making the decision per hop is easier to test than relying on Guzzle's redirect middleware.

## R5. Limits while downloading (FR-018, FR-019, FR-022)

- **Decision**:
  - No separate `HEAD` for runs. `on_headers` sees the announced size before any body data and aborts there. This saves a request and avoids sources that reject `HEAD`.
  - The body goes to a `MeteredSink` (a PSR-7 stream decorator) that counts expanded bytes, updates SHA-256, requests budget, and returns a short write to stop curl.
  - Request `Accept-Encoding: identity`, so that announced and received sizes normally agree. If a source compresses anyway, curl expands it and the sink counts expanded bytes. The larger of wire bytes (`CURLINFO_SIZE_DOWNLOAD_T`) and expanded bytes counts against the budget.
  - `CURLOPT_LOW_SPEED_LIMIT = 1` with `CURLOPT_LOW_SPEED_TIME = 60`; connect timeout 30 s; total timeout = what remains of 6 hours across all hops. This replaces the client's 30-second default.
  - Bodies of non-`200` answers are cut off after 1 MB. Only `200` is a successful download.
- The **dialog check** does use `HEAD`, falling back to a `GET` that is aborted after the headers, because it needs name and size without content.

## R6. Temporary data (FR-023)

- **Decision**: Download to `ITempManager::getTemporaryFile()`, checking free space first when the size is known. Keep the handle open for the entire run and delete the file in `finally`.
- **Rationale**: `TempManager::cleanOld()` runs with every cron start and removes temp files not modified for an hour. Active downloads keep the modification time fresh, and an open handle survives removal during a slow copy to storage. After a crash the same clean-up removes leftovers.
- **Consequence**: The temp directory must have room for *maximum file size × parallel downloads*. This belongs in the admin documentation and is mentioned next to the size setting.
- **Alternatives considered**: Streaming straight into a part file in the folder's storage would save one copy. But unchanged content would be written every time, and it would count against the owner's quota.

## R7. Writing the file (FR-023, FR-027, FR-028, FR-030)

- **Decision**: One `FileWriter` for links and feeds, which follows the same sequence as `OCA\DAV\Connector\Sabre\File::put()`:
  1. Check quota, then write a `.part` file with `writeStream()` if `needsPartFile()` is true, and compare the written size.
  2. Repeat the access check (R9).
  3. Emit the pre-write hooks, which create the version, and honour `run = false`.
  4. Take an exclusive lock, `moveFromStorage()` onto the target, update the cache, downgrade the lock.
  5. Emit the post-write hooks. Remove the part file on any error.

  Object stores need no part file and write directly; replacing an object is atomic there.
- **Rationale**:
  - `View::file_put_contents()` and `File::putContent()` with a stream truncate the target first, and treat a short copy as success. A failure would damage the existing file (FR-027, story 3.4).
  - `View::rename()` from a `.part` file looks suitable, but `shouldEmitHooks()` returns false for part files. The pre-write hook is not sent, so **no version would be created**.
  - Moving onto the existing path and calling the updater keeps the file ID, and with it shares and favourites.
- **Quota**: `Quota::fopen()` ignores part files, so the explicit check in step 1 is required.

## R8. Whose filesystem, whose name (FR-030, FR-053)

- **Decision**:
  - **Feeds**: `ISetupManager::tearDown()`, then `setupForUser(folder owner)`; write in the owner's view. Set the *creator* as `IUserSession::setVolatileActiveUser()`.
  - **Links**: filesystem and active user are both the user who added the link.
  - Both are reset in `finally`.
- **Rationale**:
  - Members with only Upload permission cannot overwrite an existing file through the share, but the specification lets their feeds do so.
  - Version creation needs `Filesystem::getView()` to be the owner's root, otherwise no hooks are sent.
  - The active user drives access rules, version author and Activity. With no active user, `Activity\Provider` would display "remote account"; with the owner, the change would appear as the owner's action.
- **Consequence**: Activity shows the standard "changed" entry with the creator as author, plus the feed's own entry naming the feed. **Verified** (T100) with the `activity` app: the owner sees "changed by" the creator, never an action of their own.
- **Server-side encryption**: Found with T112. A part file that replaces a file has the name of that file in its own name, so that it is encrypted with the same key; otherwise older versions become unreadable. Its size and signature version are saved explicitly, because the filesystem is set up again before publishing.

## R9. Checking access (FR-035, FR-037, FR-047, FR-048)

- **Decision**: `FolderAccess::getMemberFolder(userId, folderId)` is the only place that decides membership: the user exists and is enabled, and one of the nodes for that ID in their user folder is a folder with READ and CREATE permission. It is used by the API, before a run, and again directly before the write.
- **Stale caches**: A cron process or worker runs for a long time and a download can take hours. `User::isEnabled()`, `OC\User\Manager` and `OC\Group\Manager` cache per process, so a simple second call could return the old answer. Before each check in a job:
  - tear down the filesystem and set up the user *fully* (`setupForUser`). Full setup queries shares through `getSharedWith()`, which filters expired ones. Partial setup may use cached mounts.
  - call `IUserConfig::clearCache()` and two small new internal methods, `OC\User\Manager::invalidateUser(string $uid)` and `OC\Group\Manager::invalidateUserGroups(string $uid)`.
- **Known changes**: Listeners react to `UserChangedEvent` (`enabled`), `BeforeUserDeletedEvent`, `UserRemovedEvent`, `GroupDeletedEvent`, `ShareDeletedEvent`, `ShareDeletedFromSelfEvent` and the legacy hook `OCP\Share::post_update_permissions` (there is no typed event for it). Disabling and deleting pause immediately, because the result is certain. For the others, the user may still have access another way, so a `CheckFeedAccessJob` decides in a clean context. Opening the Feeds tab makes the same check. Writes are prevented at once in all cases, because each write is preceded by a fresh check.
- **Remaining limit**: `user_ldap` has its own cache with a configurable lifetime. A group change in the directory takes effect when that cache expires.
- **Alternatives considered**: Relying on events alone misses expiry and directory changes. A sub-process for the check adds overhead and deployment problems.

## R10. Supported folders (FR-033)

- **Decision**: Decide on the *owner's* node: feeds require a storage that is an instance of `IHomeStorage`, with the path below `files/`. For encrypted folders, check `FileInfo::isEncrypted()` on the folder and its parents.
- **Rationale**: `getMountType()` is not sufficient. Shares received from other servers report `shared`, like local shares, and a shared folder can itself be on the owner's external storage. The UI hides the option where it can tell; the server decides.

## R11. Background execution (FR-024, SC-003)

- **Decision**:
  - `DispatchFeedsJob` (`TimedJob`, 60 s, time-sensitive) marks due feeds as pending, adds jobs for waiting work and recovers dead runs.
  - `RunFeedJob {feedId}` and `RunLinkJob {linkId}` (`QueuedJob`) perform one download each. Creating a feed, *Run now* and triggers add the job directly.
  - Job arguments contain only an ID, because `CronService` and `Job::start()` log arguments.
- **One pending request per feed**: The feed row holds the pending request (`pending_*` columns). A new request replaces it in a single `UPDATE`, which gives "at most one waiting run, latest wins". A run claims the feed with a conditional update on `active_run_id`, so runs cannot overlap.
- **Three downloads per person**: Table `files_link_slots` with primary key `(user_id, slot)`, slot 1–3. An insert either succeeds or the slot is taken. Without a free slot the job ends at once and leaves the request pending; whoever releases a slot adds the next job. No cron process waits.
- **Dead runs**: Running downloads update `heartbeat_at` every 30 seconds. A run without a heartbeat for 30 minutes is closed as failed and its slot, reservation and claim are released. Before writing, the run confirms with a conditional update that it still holds the claim, so a run that was declared dead cannot write.
- **Capacity**: Cron starts a new process every 5 minutes, and a long download occupies only its own process. Due runs therefore start within one or two cron intervals. "Starts immediately" means queued immediately, so at most 5 minutes with cron, and seconds with a worker. Busy instances should run `occ background-job:worker 'OCA\Files\BackgroundJob\RunFeedJob' 'OCA\Files\BackgroundJob\RunLinkJob'`. A systemd timer that does not start a second process while one is running needs such a worker.
- **AJAX and webcron**: One job per request, cut off by PHP's time limit. Large downloads are not dependable there; document it and show a hint in the admin settings when the mode is not `cron`.

## R12. Daily budget (FR-020 to FR-022, SC-010)

- **Decision**: Table `files_link_usage` with `used` and `reserved` per user and day. A reservation is one conditional statement: `UPDATE … SET reserved = reserved + :n WHERE … AND used + reserved + :n <= :budget`. The announced size is reserved in full. For unknown sizes, the sink reserves 8 MiB at a time (less if less remains) *before* accepting data. When a run ends, the actual bytes move to `used` and the rest is released.
- A run counts for the day on which it started. Dead runs are charged with the bytes in their last heartbeat.
- **Rationale**: The database decides atomically on every supported platform, without a cache or lock. The possible excess is limited to data already in network buffers.

## R13. Schedules (FR-025, FR-026)

- **Decision**: Store type, local time, weekday and time zone; keep the computed `next_run_at` in UTC and indexed.
  - Daily and weekly: next *local calendar date* after the last scheduled one, converted to UTC. A time that does not exist on a day moves forward; a time that occurs twice uses the first.
  - Claiming a due feed sets the next time from *now*, so missed times lead to one run.
  - The minimum interval is applied when claiming, with one hour of tolerance for calendar schedules. Otherwise a 23-hour day in spring would skip a daily run with a 24-hour minimum.
  - `effectiveInterval` in the API lets the tab show that a feed was slowed down.
- **Rationale**: Applying the minimum at claim time means that changing the setting needs no mass update.

## R14. Trigger endpoint (FR-039 to FR-046)

- **Decision**: A plain controller route, not OCS, because the specification fixes the response body: `POST /index.php/apps/files/api/v1/feeds/{feedId}/trigger/{secret}` with `#[PublicPage]`, `#[NoCSRFRequired]` and `#[BruteForceProtection(action: 'files_feed_trigger')]`.
  - **Secret**: 32 characters from `ISecureRandom` (about 190 bits). Members can copy the URL later, so it is stored encrypted with `ICrypto` rather than hashed, and compared with `hash_equals`.
  - **Body**: read raw from `php://input`, at most 16 KB, independent of `Content-Type`. `curl -d` declares a form, and PHP still provides the raw data. PHP does *not* provide it for `multipart/form-data`, so such calls get `400` instead of being mistaken for an empty body.
  - **Order**: secret and state (`404`), signature (`401`), body and origin (`400`), per-feed allowance (`429`), address check (`400`), accept (`202`).
  - **Per-feed limit**: `ILimiter::registerAnonRequest('files_feed_trigger_<id>', 30, 60, '127.0.0.1')`. The constant address turns the per-client limit into a per-feed one. It is called only after secret and signature are correct.
  - **Guessing**: Only a wrong secret, unknown feed or wrong signature calls `throttle()`. A correct URL for a paused feed returns the same `404` without being slowed down. Clients behind the same address as a guesser may be slowed down.
- **Secret in logs**: `LogDetails` writes the request URI into **every** log entry, including the audit log. The secret would be stored there, against FR-054 and SC-011. Add a redaction for this path in `lib/private/Log/LogDetails.php`. Web server access logs are outside Nextcloud's control; the documentation must mention them.

## R15. Secrets in storage and logs (FR-005, FR-015)

- **Decision**: Encrypt with `ICrypto`; decrypt only in `SourceClient` and `TriggerService`. Entities have no serialisation for these columns, and responses contain only `hasCredentials` and `hasSigningSecret`. Parameters carrying secrets are marked `#[\SensitiveParameter]`. Guzzle exceptions are converted into our own exception with a reason code and *without* the previous exception, because `ExceptionSerializer` writes call arguments into the log.
- `UrlRedactor` removes query values, user info and fragments for the audit log and provides the host for Activity and notifications.

## R16. Lifecycle of the file and folder (FR-034, FR-049)

- **Decision**: Feeds reference `folder_id` and `file_id`, never paths.
  - *File or folder deleted*: collect affected feeds in `BeforeNodeDeletedEvent` and delete them in `NodeDeletedEvent`. This covers moving to the trash bin as well; restoring creates nothing.
  - *File renamed*: adopt the name, unless the run itself renamed it for a trigger. *Moved out of the folder*: pause.
  - *Folder moved or transferred*: IDs stay the same within home storages. `owner_id` is a cached value that is refreshed at every run and check.
  - *Safety net*: at each run, a folder that no longer exists or is in the trash bin deletes the feed.
- *Deleted account*: `BeforeUserDeletedEvent` deletes feeds in that user's own folders, pauses those in other folders, and removes one-off links and usage.

## R17. Audit, Activity, notifications (FR-053 to FR-055)

- **Decision**:
  - **Audit**: `CriticalActionPerformedEvent` with the `$operation` parameter (36.0), for example `files.feed.updated`. `admin_audit` already logs it, so that app needs no change.
  - **Activity**: a new provider and one setting in `files`, published with `bulkPublish()` to the users from `IShareManager::getAccessList()`.
  - **Notifications**: a separate `LinkNotifier` for app ID `files`. The existing `Notifier` is final and rejects unknown subjects with `UnknownNotificationException`, so the notification manager continues with the next one.

## R18. Telemetry (FR-056, SC-012)

- **Decision**: `LinkStatistics` provides the totals. Runs, median size, unchanged share and links added come from the 7 days of run history; feeds by type from the feeds table. For the re-upload rate, a listener compares `getUploadTime()` of a file over 50 MB when it is overwritten and increments two daily counters in `files_link_stats`. It is active only if `survey_client` is enabled, and ignores writes by feeds.
- **Dependency**: `survey_client`, which sends the data, is a separate repository with a fixed list of categories. A small companion change there is required.
- **Limit**: A re-upload under a different name is not recognised.

## R19. User interface

- **Decision**:
  - *New → Add from link*: a `NewMenuEntry` in `apps/files/src/newMenu/`, opening a dialog with `spawnDialog`.
  - *Progress*: a file list header (`registerFileListHeader`) with one row per running link, polling every 3 seconds while there are any. When a link finishes, the folder is reloaded. This avoids fake nodes in the files store, on which users could trigger actions.
  - *Feeds*: `registerSidebarTab` with a custom element, as in `files_versions`. After creation the dialog opens the sidebar for the current folder, including the home folder.
  - *Settings*: a second `NcSettingsSection` in the existing `files` admin form. This form is in the admin section "Basic settings"; there is no "Files" section in administration settings, and one is not worth adding for a single block.
  - *Availability*: through capabilities (`files.links`), since `isPublicShare()` views must never offer it.
- **Contexts**: Public shares and the Smart Picker do not offer either feature (FR-037).

## R20. Persistence style

- **Decision**: Attribute-based entities with `OCP\AppFramework\ORM\Repository`, as in the current `OpenLocalEditorMapper` and `TransferOwnershipMapper`. Conditional updates use the query builder. One migration for each pull request that introduces tables.

## Measurements (T107)

20,000 hourly feeds of 2,000 people, one run of `DispatchFeedsJob`:

| Case | PostgreSQL 16 | MySQL 8.4 |
|---|---|---|
| Usual minute (about 1/60 of the feeds is due) | 2–3 s | 0.4 s |
| Nothing new | 0.1–0.5 s | 0.04 s |
| All feeds due at once | 97 s | 24 s |

Due feeds are found with the index on `next_run_at` in both databases. For waiting feeds, PostgreSQL uses the index on `pending_at`, while MySQL chose to scan the table. A person can occupy at most three slots and has at most three waiting jobs, so a long download does not hold up other people as long as a second worker or cron process is available.
