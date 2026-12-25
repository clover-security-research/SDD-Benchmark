# Research: Add from Link and Folder Feeds

All Technical Context items are resolved; no `NEEDS CLARIFICATION` remain. Decisions were made without stakeholder input and are recorded here.

## R1 – Where to build it
- **Decision**: Inside `apps/files` (namespace `OCA\Files`), new sub-namespace `OCA\Files\Service\Feeds`.
- **Rationale**: Spec scopes the feature to the Files app (admin section "Files → Add from link and feeds"); app already owns Notifier, Activity, ConfigLexicon, new-menu entries, sidebar, ORM entities and background jobs.
- **Alternatives**: new app `files_feeds` (extra packaging/enable step, contradicts "on by default in 36"); core `lib/` (enlarges OCP API surface for no reuse).

## R2 – Address rules (public vs. internal hosts, per hop)
- **Findings**: `OC\Http\Client\Client` blocks local addresses via `RemoteHostValidator` (pre-request and on each redirect) and `DnsPinMiddleware` (resolves, rejects local IPs, pins with `CURLOPT_RESOLVE`). The only override is `allow_local_address` per request or the system setting `allow_local_remote_servers` (all-or-nothing). User agent already defaults to `Nextcloud-Server-Crawler/<version>`; proxy settings are applied by the client.
- **Decision**: `OutboundAddressGuard` + `FeedFetcher` perform the request loop themselves: send with `allow_redirects => false`; for each hop (max 5) validate scheme (`http`/`https`), host, port; if the host matches the internal list (exact or `*.suffix`, case-insensitive, IDN-normalised) pass `nextcloud.allow_local_address = true` **for that single request** and pin the IPs the guard resolved (`CURLOPT_RESOLVE`) so a DNS change between check and connect cannot widen access; otherwise leave the flag false so the client's own validator + DNS pinning enforce "public only". The internal allowance never applies to other hosts or to later hops. `allow_local_remote_servers` keeps its meaning and is not required (FR-010).
- **Rationale**: Satisfies FR-007/008 and SC-005 without modifying `lib/private`; per-hop control needs manual redirect handling (Guzzle's `on_redirect` can reject but cannot switch the allowance per hop).
- **Alternatives**: patch `Client` to accept an allowlist (touches shared core code, larger review/risk); set the global flag (violates FR-010/SC-005); only check at creation (DNS rebinding, violates FR-008).
- **Edge**: userinfo (`user:pass@`) in URLs is rejected so credentials cannot sneak around FR-016/FR-032; URL stored without it.

## R3 – Credentials binding (FR-015/016)
- **Decision**: Store `credential_type` (`none|basic|token`), `credential_host` (host the secret was saved for) and `credential_secret` (`ICrypto::encrypt` of JSON). Fetcher attaches `Authorization` only when the host of the current hop (exact, lowercased) equals `credential_host`; redirects to another host drop it, trigger `url` overrides to another host never carry it. Editing a feed to a URL on a different host clears nothing but marks credentials unusable until the editor re-enters or sends `confirmCredentialsForHost: true`; the secret is then re-bound to the new host. API responses expose only `credentialType` and `hasCredentials`.
- **Rationale**: Spec US3 scenario 3. Using the same host string used for matching avoids confusion between port/IDN variants (host compared without port, after IDN normalisation).
- **Alternatives**: delete credentials on host change (poor for URL repair, SC-004); bind to full origin (breaks http→https upgrade redirects on same host).

## R4 – Streaming, size limit, hash
- **Decision**: Guzzle `sink` to a temp file (`ITempManager`), `on_headers` callback checks `Content-Length` against max size and budget (pre-check) and rejects HTML error pages only by status (non-2xx = failure; empty body = failure "empty response"); the curl `progress` callback aborts once received bytes exceed the maximum and the partial temp file is deleted. SHA-256 of the temp file is compared with `content_hash`.
- **Rationale**: Constant memory for 50 GB limit; FR-005, spec US5-6.
- **Alternatives**: `Range`/HEAD pre-flight (extra request, servers lie, still need abort).

## R5 – Writing the file
- **Decision**: `FeedWriter` resolves the folder owner's user folder via `IRootFolder::getUserFolder($ownerUid)` (no session), re-checks the creator's permission on the folder (R7), then:
  - new file: `newFile`/`putContent` with stream; one-off link name collision → `name (2).ext` via `Folder::getNonExistingName()`;
  - feed update: write through the node (`$file->putContent($stream)`) so versions, trash, locking, quota and ACL/hooks are the normal storage path; target file id stored in `target_file_id` so share links keep working; locked file → run fails (counts as failure).
  - Target name collides with a folder or a file not created by the feed: first run fails with a clear status; for later runs, `target_file_id` identifies the file.
- **Rationale**: FR-012/018. Only content change triggers a write (hash compare), so unchanged runs create no versions (SC-003).
- **Alternatives**: write to temp + rename (breaks file id/share links).

## R6 – Scheduling and concurrency
- **Decision**: `FeedScheduler` (`TimedJob`, interval 300 s, `TIME_SENSITIVE`) selects feeds with `next_run <= now`, `paused = false`, `schedule != trigger|once`, and adds `FeedRunJob` (`QueuedJob` + `IParallelAwareJob`, `setAllowParallelRuns(true)`) with `['feedId' => …, 'startedBy' => 'schedule']` via `IJobList`. `FeedRunner` first claims the feed with an atomic `UPDATE … SET running_since = :now WHERE id = :id AND (running_since IS NULL OR running_since < :stale)`; losing the claim ends the job (trigger/Run now during a run is coalesced: a `pending_run` flag makes one more run follow, never two at once, FR-019). Stale claim timeout 6 h (crash recovery). Run now/trigger call `IJobList::add` immediately (FR-020). `next_run` is computed by `FeedSchedule` from schedule + server timezone of the creator at claim time.
- **Rationale**: Existing job infrastructure; parallel-aware jobs let multiple cron workers process different feeds (FR-019, SC-008). Cron granularity is the system's 5 minutes.
- **Alternatives**: one job per feed as `TimedJob` (job table explosion, minimum interval semantics); in-process lock via `ILockingProvider` only (not durable across crash and not visible in UI).

## R7 – Membership and permission evaluation (FR-014/018/027)
- **Decision**: `FeedAccessService::canManage(IUser $u, int $folderId)` loads the folder through `IRootFolder::getUserFolder($u)->getFirstNodeById()` and requires a folder node with `PERMISSION_CREATE` (Upload) and not on a Team-folder/external mount (`getMountPoint()` class check: `OCA\GroupFolders\Mount\GroupMountPoint`, `OCA\Files_External` storages, shared-from-those via `getStorage()->instanceOfStorage`) . Owner = `getOwner()`. The same check runs for the creator before every run; failure → no fetch/write, feed paused (FR-027). Controller and trigger endpoint call it before doing work.
- **Rationale**: Re-evaluation on every access path (spec Assumptions). Using the user's own view reproduces share permissions, reshares and group shares correctly.
- **Alternatives**: query `share` table directly (misses group/circle/reshares).

## R8 – Lifecycle events
- **Decision**: Listeners in `OCA\Files\Listener`: `ShareDeletedEvent`/`ShareDeletedFromSelfEvent`, share permission change (`ShareTransferredEvent`/update path: handled by the scheduler membership sweep because no dedicated update event is guaranteed), `UserChangedEvent` (`enabled` feature false), `UserDeletedEvent`/`BeforeUserDeletedEvent`, `NodeDeletedEvent`. The scheduler also sweeps every run for each distinct creator/folder pair (cached per sweep) to guarantee SC-007 (≤5 min). Pause sets `pause_reason` (`creator_lost_access|failures|manual|admin_disabled`); notifications to all members come from `FeedNotifier` using the share manager's recipients of the folder.
- **User deleted**: feeds in others' folders → `creator = folder owner`, continue; feeds in the deleted user's own folders are deleted. Folder move/rename: identified by `folder_id`, no action. File deleted: delete feed (only for deletions of `target_file_id`; trash restore does not resurrect feeds).
- **Alternatives**: rely only on polling (misses nothing but slower); rely only on events (misses permission downgrades).

## R9 – Trigger endpoint
- **Decision**: `POST /index.php/apps/files/feeds/trigger/{token}` (public page, CSRF-exempt, `#[PublicPage] #[NoCSRFRequired]`), token = 32 random bytes base64url from `ISecureRandom` stored uniquely (unguessable even for unsigned feeds). Rate limit 30/min **per feed** via `OCP\Security\RateLimiting\ILimiter::registerAnonRequest('files-feed-trigger-' . $feedId, 30, 60, '')`; exceeded → `429`. Order: load by token (404 if unknown/paused/disabled instance) → rate-limit → signature (raw body `php://input`, `hash_hmac('sha256')`, `hash_equals`) → body validation (`url`, `name`) → queue. Response `202 {"run":"queued"}`; wrong signature `401`. Trigger-supplied `url`/`name` are validated syntactically at call time (name: no `/`, `\`, NUL/control, `.`/`..`, length ≤ 255) and the URL is fully checked again by the guard at run time (R2/R3).
- **Rationale**: FR-022–025; token entropy mitigates the unsigned-feed risk noted in the spec; UI shows a warning for unsigned triggers.
- **Alternatives**: numeric feed id in the URL (guessable); `AnonRateLimit` attribute (per IP, not per feed).

## R10 – Budget
- **Decision**: `files_feed_usage(user_id, day, bytes)`; `TransferBudget::reserve()` checks `used + expectedSize <= budget` (expected = announced size, else last known size, else 0), `commit()` adds the actual bytes after the run (upserted with an atomic `UPDATE … SET bytes = bytes + :n`); rows older than 7 days purged by the scheduler. Add-from-link charges the adder, feed runs the creator; resuming a feed switches the creator. Day boundary = UTC date.
- **Alternatives**: counting at reserve time (spec says actual bytes).

## R11 – Notifications, Activity, audit
- **Notifications**: extend `OCA\Files\Notification\Notifier` with subjects `feed_link_ready`, `feed_run_failed`, `feed_paused`, `feed_budget_reached`; messages never contain credentials or full URLs with query strings (host only). Link success only for one-off feeds (FR-033).
- **Activity**: provider `FeedProvider` + setting + filter registration in the files app, events via `OCP\Activity\IManager::generate()` with the folder id as object (so folder Activity stream shows it) for link added, feed created/edited/paused/resumed/deleted, updated-by-feed (message "<Feed> updated {file} — feed set up by {user}").
- **Audit**: dispatch `OCP\Log\Audit\CriticalActionPerformedEvent` (already consumed by `admin_audit`'s `CriticalActionPerformedEventListener`) for lifecycle events and every run with feed id, URL without embedded credentials (userinfo is rejected at input, FR-032), bytes, result, start method (`schedule|run_now:<uid>|trigger:<ip>`); credential edit logs "sign-in changed". Admin setting changes are audited by the existing app-config audit path; if `BeforeAppConfigSetListener` already covers files keys, new keys piggy-back (to verify in implementation). If admin_audit is absent nothing breaks because the event simply has no listener; Activity absent is not possible (core OCP), exceptions from Activity/audit are caught and logged.
- **Alternatives**: new admin_audit action classes (cross-app coupling).

## R12 – Telemetry (FR-035)
- **Findings**: the server has no generic opt-in telemetry facility.
- **Decision**: keep the data needed (`files_feed_runs` rows with start, bytes, result retained 30 days; feeds by schedule type; link counter) and expose it through a read-only `FeedStatistics` service and an `occ files:feeds:stats` command (JSON output), so a reporting channel can consume it later; no network reporting is added in this change. Large-file re-upload rate is measured outside the server (Files upload analytics) and is out of scope for code.
- **Rationale**: avoids inventing a phone-home mechanism in a security-sensitive feature.

## R13 – Frontend
- **Decision**: `newMenu/addFromLink.ts` registered next to `newFolder.ts` in `init.ts`; `enabled(context)` requires CREATE permission, authenticated user, capability `files.feeds`/`add_from_link` true, folder not on external storage/Team folder (via `context.attributes['mount-type']`), and not a public share page. Dialog uses `@nextcloud/vue` `NcDialog` with address check against `POST /apps/files/api/v1/feeds/check` (debounced) and *Keep this up to date* schedule picker. Feeds tab is a sidebar tab for folders (hidden for public shares/unsupported mounts). Admin section added to `SettingsAdmin.vue`. Capabilities: new keys in `OCA\Files\Capabilities` (`add_from_link`, `feeds`, `feeds_min_interval`).
- **Progress placeholder**: shown from polling `GET …/feeds/{id}` run status (or the one-off feed record), removed on completion; real-time push is out of scope.

## R14 – Testing strategy (maps to AGENTS.md)
- **Unit (PHPUnit)**: `OutboundAddressGuardTest` (private/loopback/link-local/metadata, IPv6, `*.` matching, redirect hops, DNS change between check and connect, userinfo), `FeedFetcherTest` (size limits announced/actual, empty body, non-2xx, credential binding on host change/redirect/trigger url), `FeedScheduleTest` (hourly/daily/weekly next-run, min interval), `FeedRunnerTest` (unchanged/changed, 5-failure pause, budget skip, claim serialization, access loss), `FeedWriterTest` (`name (2).ext`, version kept, same file id), `FeedAccessServiceTest`, `TransferBudgetTest`, `FeedCredentialsTest`, `FeedServiceTest`, listeners, notifier, activity provider.
- **Controller/integration**: `FeedControllerTest` (member vs non-member vs public link, Team folder rejection, secrets never returned), `FeedTriggerControllerTest` (202/401/404/429, body `url`/`name` validation, raw-body signature). Behat `feeds.feature` for the OCS API and trigger with a local test HTTP server.
- **Frontend (Vitest)**: menu entry `enabled`, dialog validation, feeds tab visibility.
- **Static**: psalm, cs-fixer, `build/autoloaderchecker.sh`, `build/openapi-checker.sh`, eslint.

## R15 – Decisions recorded for spec gaps
- Trigger token is random and unguessable; UI warns on unsigned triggers (spec Assumption).
- Admin disabling the master switch: scheduler skips feeds, runs/jobs queued earlier exit early with status `disabled` (not counted as failure); trigger returns `404`.
- One-off links reuse the feed table with `schedule_type = once`, deleted after the run (success or failure); failure notification explains the reason.
- Rate-limit exceeded returns `429`.
- Paused-by-failure feeds resume with the failure counter reset.
