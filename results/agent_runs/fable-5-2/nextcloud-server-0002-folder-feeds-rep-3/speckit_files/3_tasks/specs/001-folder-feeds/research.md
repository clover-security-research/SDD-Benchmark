# Phase 0 Research: Add from Link and Folder Feeds

**Feature**: `001-folder-feeds` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

Nobody was available for clarification. Every open point from the Technical Context was resolved by reading the repository and deciding; each decision below can be revisited. Paths are relative to the repository root.

## R1. Where the feature lives

- **Decision**: Inside the bundled Files app (`apps/files`): PHP under `apps/files/lib` (namespace `OCA\Files`), Vue 3 / TypeScript under `apps/files/src`, PHPUnit tests under `apps/files/tests`, Vitest specs next to the sources, Playwright tests under `tests/playwright/e2e`.
- **Rationale**: The spec states the feature is part of the Files app. The app already has every extension point needed: `newMenu/` entries, sidebar tab registration, `Settings/AdminSettings.php`, `ConfigLexicon.php`, `Notification/Notifier.php`, `Activity/`, `BackgroundJob/`, `Db/` and attribute-routed OCS controllers.
- **Alternatives considered**: A new bundled app (`apps/files_feeds`) — cleaner isolation, but contradicts the spec's assumption, needs a new shipped-app registration and an enable/disable story the spec does not ask for (the admin switches cover it).

## R2. Outbound requests: why the core HTTP client's local-address guard cannot be used as is

- **Findings**: `OC\Http\Client\Client` has exactly two modes. With `nextcloud.allow_local_address = false` (default) it rejects local host names (`RemoteHostValidator`, including every name under `.internal`, `.lan`, …), rejects any host that resolves to a local address and pins DNS (`DnsPinMiddleware`). With `allow_local_address = true` (or the instance-wide `allow_local_remote_servers`) it skips the host check, the redirect check **and** the DNS pinning. Neither mode can express "private address only if the host is on the admin list, never loopback/link-local, pinned, checked per hop".
- **Decision**: The feature gets its own address policy and fetcher in the Files app and uses the core client only as transport:
  1. `AddressPolicy` parses the URL, resolves the host, classifies **every** resolved address and returns the list of addresses that may be contacted, or a refusal.
  2. `SourceFetcher` sends each request through `IClientService` with `allow_redirects => false`, `nextcloud.allow_local_address => true` (the core guard is replaced by the stricter policy that has just run) and `curl[CURLOPT_RESOLVE]` set to exactly the addresses the policy approved for `host:port`.
  3. Redirects are followed by the fetcher itself: at most 5 hops, each hop goes through steps 1–2 again.
  4. The instance-wide `allow_local_remote_servers` setting is **not** consulted, so the feature behaves the same whether it is on or off (FR-027), and nothing in `lib/private/Http` is changed.
- **Rationale**: Satisfies FR-023 to FR-027 with one code path for public and internal hosts, and leaves all other outbound requests of the server untouched.
- **Alternatives considered**:
  - *Add an allow-list option to the core client* — changes shared code used by every app; rejected because of FR-027 and review scope.
  - *Use the default client for public hosts and `allow_local_address` for listed hosts* — the listed-host path would have no pinning and no redirect check, which is exactly the hole the spec closes.
  - *Let Guzzle follow redirects with an `on_redirect` callback* — the callback can veto a hop but cannot re-pin DNS or strip sign-in details per hop.

## R3. Address policy details

- **Decision** (order matters; evaluated for each resolved address after unwrapping IPv4-mapped/NAT64/Teredo forms with `OC\Net\IpAddressClassifier::getMappedIpv4`):
  1. *Never allowed*, even for listed hosts: `0.0.0.0/8`, `127.0.0.0/8`, `169.254.0.0/16`, `224.0.0.0/4`, `240.0.0.0/4`, `::`, `::1`, `fe80::/10`, `ff00::/8`, `64:ff9b:1::/48`.
  2. *Private* (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `100.64.0.0/10`, `fc00::/7`): allowed only when the request's host name matches an entry of the internal hosts list.
  3. Any other address that `IpAddressClassifier::isLocalAddress()` reports as local/reserved: refused.
  4. Everything else is public: allowed.

  If **any** resolved address is refused, the whole request is refused (same rule as the core middleware), so a name cannot mix a public and an internal record.
- **URL rules**: scheme `http`/`https` only; userinfo (`user:pass@`) refused with the dedicated hint; host required; host is lower-cased, IDN-converted to ASCII and stripped of a trailing dot; IP literals must be in canonical dotted-quad / RFC 5952 form (decimal, octal or hex spellings such as `http://2130706433/` are refused rather than interpreted).
- **Internal hosts list entries**: an exact host name (or exact IP literal), or `*.suffix` where the suffix has at least two labels (`*.halvorsen-site.internal` is accepted; `*`, `*.internal`, `*.com` are rejected when saving). `*.suffix` matches sub-domains only, not the suffix itself. Matching is done on the normalised ASCII host with a label boundary, never as a substring.
- **Resolution**: an `IHostResolver` in the app (so tests can simulate a name changing its answer). The implementation queries `A`/`AAAA` records with `dns_get_record` (FQDN form, CNAMEs followed up to 10 levels, as the core middleware does) and falls back to `gethostbynamel` when DNS returns nothing, because internal hosts are frequently defined in `/etc/hosts`. No result ⇒ refused.
- **Rationale**: The minimum two-label rule prevents an entry like `*.com` from turning every attacker-owned domain that resolves to `10.x` into an allowed target. Loopback/link-local stay closed as the spec decided.
- **Alternatives considered**: CIDR entries in the admin list (not in the spec; a host-name list is what admins asked for); allowing the wildcard suffix itself to match (surprising; admins can add both entries).

## R4. Pinning, proxy and transport options

- **Decision**:
  - `CURLOPT_RESOLVE` pins `host:port` to the approved addresses for every hop (FR-025). As defence in depth, the `on_stats` callback compares cURL's `primary_ip` with the approved set and discards the result on mismatch. If the transfer was not handled by cURL (no such stat), the run fails closed. The Guzzle `stream` option is never used, because the stream handler ignores `CURLOPT_RESOLVE`; bodies are written through `sink`.
  - Requests to hosts matched by the internal hosts list are sent directly (`proxy => ''`). Requests to public hosts use the instance proxy settings as any other outbound request (spec assumption).
  - `Accept-Encoding: identity` and `decode_content => false`, so the bytes counted are the bytes stored and compressed responses cannot expand past the limits.
  - TLS verification stays on with the instance certificate bundle (the client default). No cookies. Default Nextcloud user agent.
  - Timeouts: connect 30 s; stall limit via `CURLOPT_LOW_SPEED_LIMIT = 1` / `CURLOPT_LOW_SPEED_TIME = 300`; total `timeout = 21600` (6 h) (FR-028; values from the spec's assumptions, kept as class constants).
- **Known limitation (recorded, not solvable in this feature)**: when a public host is fetched through a configured HTTP proxy, the proxy performs the final DNS lookup, so pinning cannot be enforced by Nextcloud for that hop. The local policy check still runs. This is the existing behaviour of the core client; the admin documentation for the feature must state that the proxy has to enforce its own egress rules.
- **Alternatives considered**: connecting to the IP literal and sending a `Host` header (breaks TLS SNI and certificate validation); bypassing the proxy for all hosts (breaks instances whose only way out is the proxy).

## R5. Sign-in details and what they are bound to

- **Decision**: Sign-in types `none`, `basic` (username + password → `Authorization: Basic`), `token` (→ `Authorization: Bearer`). The secret is stored encrypted with `OCP\Security\ICrypto` together with the **origin** it was entered for (`scheme://host:port`, default ports normalised). The `Authorization` header is added by the fetcher per hop, only when the hop's origin equals the bound origin. An edit that changes the origin while a secret is saved is rejected unless new details or `none` accompany it (FR-018). One-off links keep their secret in the link row, which is deleted when the job ends, in a `finally` path (FR-008).
- **Rationale**: The spec says "source host". Binding to the origin is a strict superset of that protection: details saved for `https://host` are not sent in clear text to `http://host`, nor to another service on a different port of the same machine. The spec's scenarios (changing the path on the same host) are unaffected.
- **Alternatives considered**: host-only binding (allows a silent https→http downgrade); `ICredentialsManager` (keyed by user; feeds are folder-owned and the secret must survive a creator change, so a column on the feed is simpler and is deleted with the feed).
- **Same rule for per-run trigger addresses** (FR-031): must have the same origin as the saved address.

## R6. Size limit, daily budget and concurrency

- **Decision**:
  - The body is written to a temporary local file (`ITempManager`) through a counting sink that (a) aborts when the bytes received exceed the admin's maximum file size, (b) reserves daily budget in 8 MiB steps and aborts when a reservation is refused, and (c) feeds a SHA-256 context for the content fingerprint. An announced `Content-Length` above the limit or above the remaining budget refuses/skips before the body is read.
  - Budget accounting uses one row per person and day in `files_feed_usage`. A reservation is a single statement `UPDATE … SET bytes_used = bytes_used + :n WHERE user_id = :u AND day = :d AND bytes_used + :n <= :budget`; zero affected rows means "does not fit". When the transfer ends (any outcome) the unused part of the last reservation is given back. This holds under parallel runs without locks (FR-040) and counts all bytes received (FR-039). With budget `0` the condition is dropped but usage is still recorded.
  - The day is the server-time date at the start of the run (spec edge case).
  - "Budget reached" notifications are sent at most once per day using an atomic flag on the same row (FR-041).
- **Rationale**: Enforcement on received bytes is what FR-038/FR-039 require; atomic conditional updates are portable across SQLite, MySQL, PostgreSQL and Oracle.
- **Alternatives considered**: check-then-add after the run (the PRD's approach; races); a distributed lock per person (serialises all of a person's downloads, contradicting FR-020).
- **Operational note**: the temporary directory must be able to hold the maximum file size per concurrent run; this goes into the admin documentation.

## R7. Background execution and "runs of one feed never overlap"

- **Decision**:
  - `OCA\Files\BackgroundJob\FetchLinkJob` (`QueuedJob`, parallel runs allowed): one job per one-off link.
  - `OCA\Files\BackgroundJob\RunFeedJob` (`QueuedJob`, parallel runs allowed, argument = feed id): claims the feed with an atomic `UPDATE files_feeds SET running_since = :now WHERE id = :id AND (running_since IS NULL OR running_since < :stale)`; if the claim fails it exits. It then processes the oldest queued row of `files_feed_runs` for that feed, releases the claim and re-queues itself when more rows wait. `IJobList::add` already de-duplicates identical (class, argument) pairs.
  - `OCA\Files\BackgroundJob\ScheduleFeedsJob` (`TimedJob`, every 5 minutes, time-sensitive): inserts a `schedule` run request for every feed whose `next_run_at` is due and advances `next_run_at`. Also performs nothing when the master or feeds switch is off.
  - `OCA\Files\BackgroundJob\FeedMaintenanceJob` (`TimedJob`, daily, time-insensitive): removes usage rows older than 7 days, finished/stale link rows, stale claims, feeds whose folder or file no longer exists, and re-checks creator access for all feeds (R10).
  - Pending run requests live in `files_feed_runs`; identical waiting requests (same feed, same per-run address and file name) are merged through a unique `dedupe_key` (spec edge case). *Run now* while the feed is claimed answers "already running" and queues nothing (US3-6).
  - A stale claim is one older than the maximum run duration plus 30 minutes.
- **Rationale**: Uses the existing job system only; SC-004 (start within 10 minutes) is met with a 5-minute scheduler on instances using system cron. Long downloads need `cron.php`/workers run from CLI; with AJAX or Webcron background mode runs are limited by PHP's execution time and fail as "timed out" — documented.
- **Alternatives considered**: one `TimedJob` per feed (job list churn on every schedule edit); `ILockingProvider` for the per-feed claim (locks are released at request end and are not visible to the Feeds tab as "running").

## R8. Writing the file

- **Decision**:
  - *One-off link*: after the download, re-resolve the folder through the requesting user's own view (`IRootFolder::getUserFolder($uid)->getFirstNodeById($folderId)`), require `isCreatable()` (FR-007), pick the name with `Folder::getNonExistingName()` (FR-005) and create the file with `newFile($name, $stream)`.
  - *Feed*: permission is checked through the creator's view (must still be creatable, FR-044); the write is done through the **folder owner's** view, restricted to the feed's own `file_id`, after verifying that this node's parent is the feed's folder (FR-012, FR-013). The first run creates the file (keep-both name on collision, stored on the feed); later runs call `putContent()` on that node only when the fingerprint differs (FR-011). The versions app turns the previous content into a version through its normal hooks.
  - `IUserSession::setVolatileActiveUser()` is set to the creator (or the link's user) for the duration of the write and reset afterwards, as `SanitizeFilenames` does, so that versions, Activity, file locking and file access control rules see the acting person (FR-042).
  - Before writing, free space is checked against the known size (`getFreeSpace()`); a failed creation removes the partial node; lock, quota and access-control exceptions map to the reason categories "storage problem" (FR-029).
  - Immediately before the write the feed row is re-read: missing, paused, or a changed `generation` counter ⇒ the result is discarded (FR-047).
- **Rationale**: Writing through the owner's view for the feed's own file is what lets a member with Upload-only permission keep "their" feed's file current without getting update rights on any other file; the explicit file-id and parent checks are the access control that replaces the share permission check for this single node.
- **Alternatives considered**: writing through the creator's view only (feeds of upload-only members would fail on the second run); writing to the storage directly (skips versions, quota, locking and access control wrappers).

## R9. Supported folders and membership

- **Decision**:
  - *Folder member* = the folder owner, or a user for whom the folder node, resolved in their own view by file id, reports `isCreatable()`. Evaluated on every request by `FolderAccessService`; nothing is cached or stored (FR-014, FR-015). Feed endpoints answer "not found" both for unknown feed ids and for feeds of folders the caller is not a member of, so ids cannot be probed. Non-members get no feed data at all (FR-016; the Feeds tab is not shown to them).
  - *Feeds allowed* only when, seen from the owner's view, the folder lies on the owner's home storage (`IHomeStorage`) and neither it nor an ancestor is marked end-to-end encrypted. This positive rule excludes Team folders, external storage and received shares in one check (FR-021). The same check runs before every run; failure pauses the feed with reason `unsupported_location`.
  - All controllers require a signed-in user; no endpoint except the trigger is a public page, so public-link visitors cannot reach them. The *New* menu entry and the tab are additionally disabled on public share pages.
- **Rationale**: A positive "home storage" rule is robust against mount types added by other apps; a deny list would need to know each of them.
- **Alternatives considered**: checking `IMountPoint::getMountType()` against `external`/`group` (misses future mount types).

## R10. Lifecycle events

- **Decision**: listeners registered in `apps/files/lib/AppInfo/Application.php`:
  - `NodeDeletedEvent` (covers moving to the trash bin): feed file ⇒ delete feed; folder ⇒ delete feeds of that folder and of folders below it.
  - `NodeRenamedEvent`: feed file renamed inside the folder ⇒ update `file_name`; moved elsewhere ⇒ delete feed. Folder moves need no action because the folder is referenced by file id.
  - `ShareDeletedEvent`, `ShareDeletedFromSelfEvent`: re-evaluate the creator's access for feeds at or below the shared node; pause with reason `creator_access_lost` and notify (FR-043).
  - `UserDeletedEvent`: delete feeds owned by the user (with secrets), pause feeds created by the user, delete their usage and link rows. `UserChangedEvent` (`enabled` → false): pause feeds created by the user.
  - The repository exposes no public event for a share's permissions being edited, for group membership changes affecting a share, or for expiry. These cases are caught by the mandatory check before every run (FR-044), by the Feeds tab listing (which re-evaluates the feeds it returns) and by the daily maintenance job, which pause and notify in the same way. SC-010 (no further write) is guaranteed by the pre-run check alone.
  - Members to notify are the owner plus users from `IShareManager::getAccessList()` who pass the membership check, capped at 200 recipients.
- **Alternatives considered**: legacy `OC_Hook` share hooks (deprecated, not typed); polling only (slower notification for the common "share removed" case).

## R11. Trigger endpoint

- **Decision**:
  - URL: `POST {base}/index.php/apps/files/api/v1/feed-trigger/{token}`; a plain (non-OCS) JSON route with `#[PublicPage]`, `#[NoCSRFRequired]`, `#[AnonRateLimit]` (per caller address) and `#[BruteForceProtection(action: 'files_feed_trigger')]`.
  - `{token}` is 40 characters from `ISecureRandom` (≈ 238 bits). The feed stores its SHA-256 hash (unique index, used for lookup — no comparison of secret material in PHP) and an `ICrypto`-encrypted copy so members can copy the URL again from the Feeds tab. Regeneration replaces both at once. The feed id is not part of the URL.
  - Order of checks: master switch and feeds switch → token lookup → feed is not paused and is a *When triggered* feed (all of these: the same `404 {"status":"not found"}`, and wrong tokens register a brute-force attempt) → per-feed limit of 30 calls per minute (`429`) → body size ≤ 4096 bytes (`413`) → signature if a signing secret is set (`401`, registers a brute-force attempt) → JSON object parse (`400`) → per-run `url` (same origin, address policy) and `fileName` (strict validation, no collision) (`422`) → queue (`202 {"status":"queued"}`).
  - Per-feed limit: fixed one-minute window kept on the feed row (`trigger_window_start`, `trigger_window_count`) and updated with one conditional statement, because `ILimiter` keys its counters by caller address and cannot express "per feed across callers".
  - Signature: header `X-Nextcloud-Feed-Signature: sha256=<hex>` = HMAC-SHA256 of the exact raw body (empty string when there is no body) with the signing secret, compared with `hash_equals`. The signing secret is stored `ICrypto`-encrypted and never returned. The header name is an assumption, as the PRD text was not available; it is isolated in one constant.
  - Every refusal is written to the audit log with the caller address; the token is never logged.
- **Rationale**: Implements FR-030 to FR-035 and the spec's uniform "not found". The `429`, `401`, `413`, `400` and `422` answers are only reachable with a correct token, so they reveal nothing to someone who does not already hold the URL.
- **Residual risks recorded**: the token is part of the URL and therefore appears in web-server access logs outside Nextcloud's control (inherent to the "one curl line" requirement; mitigated by regeneration and the optional signing secret); signed calls can be replayed (accepted in the spec).
- **Alternatives considered**: `/{feedId}/{secret}` (leaks which ids exist through response differences unless carefully equalised); OCS envelope (awkward for one-line `curl`).

## R12. File names

- **Decision**: `FileNameService` on top of `OCP\Files\IFilenameValidator`.
  - *Suggested names* (from `Content-Disposition` `filename*`/`filename`, else the last decoded path segment): take the part after the last `/` or `\`, drop control characters, apply `sanitizeFilename()`, cap at 250 bytes keeping the extension, and fall back to the translated default `download` when the result is empty, `.`/`..` or still invalid (FR-004).
  - *Names typed by a person or sent in a trigger body*: validated strictly with `validateFilename()` and required to contain no separator; invalid names are refused, not rewritten (FR-031, US4-6).
  - Files are always created through the folder node with a single name component, so the result cannot land outside the folder.

## R13. Schedules

- **Decision**: `schedule_type` ∈ `hourly`, `daily`, `weekly`, `trigger`, with `schedule_time` (minutes after midnight), `schedule_weekday` (1–7, ISO) and `schedule_timezone` (IANA name of the member who last set the schedule, from their `core/timezone` user setting, falling back to the server default). `ScheduleCalculator` computes `next_run_at` with `DateTimeImmutable` in that zone and never earlier than `last run start + admin minimum interval`; the Feeds tab shows the effective interval when it is longer than the chosen one. Hourly is rejected when the minimum is above 1 hour, daily when it is above 1 day; weekly is always acceptable (the maximum minimum is 1 week). The minimum interval does not apply to trigger calls, which have their own rate limit.

## R14. Admin settings, capabilities

- **Decision**: six app config keys declared in `apps/files/lib/ConfigLexicon.php` (see [data-model.md](./data-model.md)); read through `LinkFetchConfig`, which clamps numbers to the allowed ranges on read so that a value written by other means (`occ config:app:set`) cannot widen a limit. Written through an admin-only OCS controller with `#[PasswordConfirmationRequired]`, which validates, saves and emits an audit entry with old and new value (US5-7). The existing admin settings page of the Files app (`Settings/AdminSettings.php`, `src/views/SettingsAdmin.vue`) gets a new section. The signed-in Files capabilities (`Capabilities.php`, not `PublicCapabilities.php`) expose `link_fetch.enabled`, `feeds_enabled`, `max_size` and `min_interval` so the interface can hide what the server would refuse.

## R15. Activity, audit log, notifications

- **Decision**:
  - *Activity*: events published with `OCP\Activity\IManager` (app `files`, object type `files`, object id = folder or file id) for link added, feed created/edited/paused/resumed/deleted and file updated by feed; rendered by a new `OCA\Files\Activity\FeedProvider` with a new setting `Activity\Settings\FeedChanged`, both registered in `appinfo/info.xml`. Parameters carry the source **host** only (FR-048).
  - *Audit*: `OCP\Log\Audit\CriticalActionPerformedEvent` with stable operations (`files.feed.created`, `.edited`, `.deleted`, `.paused`, `.resumed`, `.trigger_regenerated`, `files.feed.run`, `files.feed.trigger_refused`, `files.link.run`, `files.linkfetch.setting_changed`), consumed by the existing listener in `apps/admin_audit`. Source addresses are logged without userinfo, query and fragment (FR-049).
  - *Notifications*: new subjects in the existing `OCA\Files\Notification\Notifier` (`link_ready`, `link_failed`, `feed_run_failed`, `feed_paused`, `budget_reached`). A newer "run failed" notification for a feed replaces the previous one.
  - *Secrets hygiene* (FR-050): exceptions from the HTTP stack are never logged or shown verbatim (their messages contain the full URL and parts of the response body); they are mapped to a reason category first. Secret-bearing parameters are marked `#[\SensitiveParameter]`.

## R16. Progress placeholder

- **Decision**: a file-list header component registered with `registerFileListHeader` lists the current user's running links for the open folder with a progress bar, fed by polling `GET /links?folderId=` every few seconds while entries exist; the job stores `bytes_received`/`bytes_expected` on the link row at most every 2 seconds. When a link finishes, the interface emits `files:node:created` so the real file appears.
- **Rationale**: FR-006 asks for a visible placeholder with progress. A header entry is not a node, so no file action (share, rename, download) can be invoked on something that does not exist yet.
- **Alternatives considered**: creating a zero-byte placeholder file (visible to sync clients and share recipients, needs cleanup on failure, and could be overwritten by others).

## R17. Usage statistics (FR-052)

- **Decision**: `LinkFetchStatistics` keeps daily aggregate counters (links added, runs, unchanged runs, a power-of-two histogram of run sizes for the median) in lazy app config values and counts feeds by schedule type from the table. The "re-upload rate for large files" is counted by a small listener on `NodeWrittenEvent` for files over 50 MB using a salted hash of folder id and name kept for 48 hours in the distributed cache — only on instances that opted in. The report is exposed as a service method. The usage-survey app that transmits statistics is not part of this repository; wiring the report into it is a follow-up in that app's repository and is out of scope here.
- **Alternatives considered**: computing everything from per-run history rows (would require keeping a run history table that nothing else needs).

## R18. Testing approach

- **Decision**: PHPUnit unit tests for every service, controller, job and listener (`apps/files/tests/…`, run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/<path>`), with table-driven cases for the address policy (all ranges, mapped IPv6 forms, wildcard matching, a resolver whose answer changes between calls) and for the fetcher's redirect/credential behaviour using a scripted `IClient`. DB-backed tests (`@group DB`) for the atomic budget reservation, the feed claim and the trigger window. Vitest specs for the new-menu entry, dialog, tab and API service. A Playwright test for the dialog and Feeds tab. Security-relevant success criteria (SC-007 to SC-010) each map to named test cases listed in [quickstart.md](./quickstart.md).

## R19. Delivery

- **Decision**: The feature is far above the size at which the repository's contribution rules ask for a split and for a discussion ticket first. Planned split, each independently testable and mergeable behind the master switch: (1) data model, settings, address policy, fetcher, Add from link (US1, US5 limits); (2) feeds, scheduling, Feeds tab, shared management (US2, US3); (3) trigger endpoint (US4); (4) lifecycle listeners (US6); (5) Activity, audit, notifications polish and statistics (US7, FR-052). The contributor should open a ticket with the maintainers before implementation starts.
