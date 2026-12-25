# Phase 0 Research: Add from Link and Folder Feeds

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Nobody was available for clarification. Every item below is a decision taken for the plan from the specification and from reading this repository. Items marked **Verify** rest on behaviour that could not be confirmed from the code in this checkout and must be checked during implementation before the dependent task is closed.

---

## R1. Where the code lives

- **Decision**: Inside the bundled `files` app (`apps/files`), PHP namespace `OCA\Files\Feed\…` plus the app's conventional folders (`Controller`, `Db`, `BackgroundJob`, `Listener`, `Migration`, `Activity`, `Notification`, `Settings`). Frontend under `apps/files/src`.
- **Rationale**: The feature is a *New* menu entry, a sidebar tab and a block in the Files admin settings; `apps/files` already hosts comparable self-contained features with their own tables, jobs, notifications and OCS controllers (ownership transfer, templates, conversion, open-local-editor). The spec ships the feature on by default with admin switches, which matches an always-enabled app plus app config.
- **Alternatives considered**: A new bundled app `files_feeds` (as `files_reminders` is) — cleaner isolation, but needs `core/shipped.json`, a new autoloader, its own settings section and a hard dependency on `files`' sidebar/new-menu, for no user-visible gain. A separate repository — outside this repository's scope and cannot be default-on for Nextcloud 36.

## R2. Deciding which addresses may be fetched (FR-039 – FR-044)

Findings in this repository:

- `OC\Http\Client\Client` has one binary switch, `nextcloud.allow_local_address` (also forced on by the system setting `allow_local_remote_servers`). When it is on, the host check, the redirect host check **and** `DnsPinMiddleware` are all skipped.
- `DnsPinMiddleware` resolves the host itself, refuses if any address is local (`OC\Net\IpAddressClassifier`), and pins the connection with `CURLOPT_RESOLVE`. `OC\Net\HostnameClassifier` refuses single-label names and TLDs such as `.internal`, `.lan`, `.corp`.

Consequence: the core switch cannot express "these internal hosts only", and turning it on per request would remove pinning and redirect checks. The spec also forbids depending on `allow_local_remote_servers` (FR-044).

- **Decision**: A feature-owned guard, `OCA\Files\Feed\Net\AddressGuard`, is the single authority for every request of the feature, independent of `allow_local_remote_servers` in both directions:
  1. Parse the address; accept only `http`/`https`, no user-info, a host, an optional port.
  2. A literal IP host is acceptable only if it is public; literal private, loopback or link-local IPs are refused (the internal hosts list matches names only).
  3. Resolve the host name to all A/AAAA addresses (see R3).
  4. Classify **every** resolved address:
     - *never*: loopback, link-local (incl. `169.254.169.254` and `fe80::/10`), unspecified, multicast/broadcast, the IPv6 forms that map to those (reusing `IpAddressClassifier::getMappedIpv4`), and the instance's own addresses (R4) → refuse, even for a listed host (FR-042).
     - *public*: not local per `IpAddressClassifier::isLocalAddress` → allowed on any port.
     - *private*: anything else → allowed only if host **and** port match an internal-hosts entry.
  5. If any address is refused, the whole request is refused (no "pick the good one").
  6. Return a decision carrying the validated addresses; the fetcher connects only to those (R3).
- **Internal hosts entries**: `host`, `*.suffix`, each optionally `:port`. Matching is on the lower-cased ASCII (IDN-converted) host without trailing dot; `*.suffix` matches one or more labels in front of `suffix`, never `suffix` itself; no port means ports 80 and 443 only. Entries are validated when the admin saves them (no IPs, no bare `*`, no schemes or paths).
- **Rationale**: One code path for dialog check, feed create/edit and every request of every run, so an earlier check can never authorise a later fetch (FR-040). Fail-closed: any parse, resolution or classification error is a refusal with the single user-facing category `address_not_allowed`.
- **Alternatives considered**: `IRemoteHostValidator` plus `allow_local_address => true` for listed hosts — loses pinning and redirect checks exactly for the riskiest hosts. Temporarily enabling `allow_local_remote_servers` — changes instance-wide meaning, forbidden by FR-044. Checking the host once and storing the verdict on the feed — rejected by the spec (rebinding, list changes).

## R3. Fetching: pinning, redirects, limits, stall detection

- **Decision**: `OCA\Files\Feed\Net\SourceFetcher` uses `OCP\Http\Client\IClientService` (certificate bundle, proxy and user agent stay consistent with the rest of the server) with these per-request options:
  - `nextcloud.allow_local_address => true` **only after** `AddressGuard` approved the request, together with `curl[CURLOPT_RESOLVE] = ["host:port:ip1,ip2"]` built from the guard's validated addresses. The core check is thereby replaced, not removed: the connection can only go to addresses the guard classified.
  - `allow_redirects => false`. Redirects are followed by the fetcher in a loop of at most 5 steps (FR-041); every step goes through `AddressGuard` again and builds its own pin. A redirect to a non-`http(s)` scheme, or with user-info, is refused.
  - `sink` is a small PSR-7 stream decorator over a temp file (`ITempManager`) that counts bytes, feeds an incremental SHA-256 and throws once the allowed size is passed. `stream => true` is **not** used: Guzzle may then route the request through the PHP stream handler, which ignores `CURLOPT_RESOLVE`.
  - `on_headers` aborts before any body is stored when the status is not 2xx/304, when `Content-Length` exceeds the maximum file size or the remaining budget, or when a `Content-Encoding` is present.
  - `headers['Accept-Encoding'] = 'identity'`, `decode_content => false`: what is counted is what is stored (FR-038). A source that compresses anyway fails with category `unsupported_response`.
  - `timeout => 0`, `connect_timeout => 30`, `curl[CURLOPT_LOW_SPEED_LIMIT] = 1`, `curl[CURLOPT_LOW_SPEED_TIME] = 300` — no overall time limit, but 5 minutes without data ends the run (FR-019).
  - `progress` callback: heartbeat and progress every ~2 s, budget reservation in steps (R8), abort flag.
  - `http_errors => false`; error bodies are never read into the file (FR-008).
- **Conditional requests**: the feed stores the last `ETag`/`Last-Modified`; a run sends `If-None-Match`/`If-Modified-Since` only when the request address equals the address those validators were recorded for. `304` is recorded as *unchanged* with size 0 and costs no budget. Otherwise the body is downloaded and its SHA-256 compared with the stored fingerprint (FR-010).
- **DNS resolution reuse**: the A/AAAA/CNAME resolution currently private to `DnsPinMiddleware::dnsResolve()` is moved, behaviour-preserving, into an internal `OC\Net\HostResolver` used by both the middleware and `AddressGuard`. Existing `DnsPinMiddlewareTest` cases guard the refactor.
- **Proxy** (spec assumption "protections hold equally through a proxy"): with a forward proxy the proxy, not Nextcloud, resolves the name, so `CURLOPT_RESOLVE` does not bind the target. Decision: when the core proxy settings apply to the request (`proxy` set and host not in `proxyexclude`), the fetcher forces tunnelling and directs the tunnel at the validated address (`CURLOPT_HTTPPROXYTUNNEL` + `CURLOPT_CONNECT_TO`), keeping host name, SNI and certificate check on the original name. **Verify**: confirm this libcurl behaviour against the curl documentation and with an integration test using a local forward proxy. If it cannot be guaranteed on the supported curl versions, the fetcher must refuse proxied requests whose addresses it cannot pin (fail closed) and the limitation must be documented for admins; silently trusting the proxy's resolution is not acceptable.
- **Alternatives considered**: Guzzle's built-in redirect middleware with `on_redirect` — runs the check but cannot re-pin per hop and would forward headers by its own rules. Downloading straight into the target file — would write before the content is known to differ and before limits are known to hold. Raw `curl_*` calls — duplicates certificate/proxy handling.

## R4. "The Nextcloud instance itself" (FR-042)

- **Decision**: Refuse when the request host is a trusted domain (`ITrustedDomainHelper::isTrustedDomain`) or equals the host of `overwrite.cli.url`/`overwritehost`, or when a resolved address equals (a) an address those instance host names resolve to, or (b) an address of a local network interface (`net_get_interfaces()` where available). Results for (a) are cached for 5 minutes in the local cache.
- **Rationale**: Covers the direct name, alternative names for the same address, and the machine's own interfaces. Loopback is already in the *never* class.
- **Alternatives considered**: Name match only — bypassed by any other DNS name pointing at the server.

## R5. Sign-in details and other secrets

- **Decision**:
  - Sign-in kind `none | basic | token`. Secrets (password, token, signing secret, one-off sign-in) are stored encrypted with `OCP\Security\ICrypto::encrypt()` in dedicated columns and never serialised to any response; responses carry only `authKind`/`hasSigningSecret`.
  - The feed stores `auth_origin` (`scheme://host:port`, default ports made explicit) captured when the sign-in was saved. `SourceFetcher` adds the `Authorization` header only when the origin of the request being sent — first hop or redirect hop — equals `auth_origin` (FR-015).
  - Edit: empty sign-in fields keep the stored secret only if the new address has the same origin; otherwise kind becomes `none` and the response sets `authDiscarded: true` so the form can say so (FR-014).
  - `http` address with sign-in: refused for public hosts; for hosts matched by the internal list the request must carry `allowInsecureAuth: true`, which the dialog sets after showing the warning (FR-016). The flag is stored so runs do not silently start sending credentials in clear after an address edit.
  - Trigger URL secret: 32 random bytes from `ISecureRandom`, URL-safe encoded. Stored twice: SHA-256 hash (unique index, used for lookup) and `ICrypto`-encrypted (so the Feeds tab can show and copy the URL, FR-021). The feed id is not part of the URL.
- **Rationale**: `ICrypto` is the server's standard for secrets at rest tied to the instance secret; hash lookup avoids scanning and timing leaks on the secret.
- **Alternatives considered**: `ICredentialsManager` — keyed per user, but feed secrets belong to the feed, not a user. Storing only the hash of the trigger secret — the tab could then show the URL only once, contradicting FR-021.

## R6. Folder membership and access checks (FR-022 – FR-027)

- **Decision**: `OCA\Files\Feed\FeedAccess` answers one question on the server: *can account U currently create files in folder F?*
  - U exists and is enabled (`IUserManager`).
  - `IRootFolder::getUserFolder(U)->getById(F)` yields at least one `Folder` node whose permissions include `PERMISSION_CREATE`. This reflects the user's effective access including group shares, parent-folder shares, share expiry and reshares, because it goes through the user's mounted view.
  - Controllers take the folder from the feed row, never from the request (the folder id is a request parameter only for *list* and *create*). Failure is always `OCSNotFoundException` with the same message used for a missing feed (FR-024).
  - All endpoints require a logged-in user; none is a `PublicPage` except the trigger. Public link visitors have no user session and are therefore refused (FR-025); the *New* entry and tab are additionally hidden on public pages.
  - Federated recipients are not local accounts and are not members (spec assumption).
- **Where feeds are allowed** (FR-020): positive rule, evaluated from the folder **owner's** view so that a share recipient cannot hide the real storage: the folder's storage must be the owner's home storage (`instanceOfStorage(IHomeStorage::class)`), i.e. not a Team folder, not external storage, not a federated share; and neither the folder nor an ancestor is marked end-to-end encrypted. One-off links are allowed wherever the user may upload except end-to-end encrypted folders. **Verify**: the server-side marker for end-to-end encrypted folders (set by the `end_to_end_encryption` app, surfaced to the web UI as the `is-encrypted` attribute) on a live instance with that app.
- **Folder members for notifications/activity**: `IShareManager::getAccessList($folder, true, true)` users plus the owner, each filtered through `FeedAccess`.
- **Alternatives considered**: Checking share rows directly — misses group membership, expiry, parent shares and reshares; this is exactly the PRD weakness the spec corrected.

## R7. Running in the background (FR-006, FR-018, FR-019, SC-002)

- **Decision**:
  - `FeedSchedulerJob` (`TimedJob`, every 5 minutes, time-sensitive): finds feeds with `next_run_at <= now`, not paused, feature and feeds enabled; inserts a queued run row and adds a `FeedRunJob`; computes `next_run_at`. It also expires stale runs (no heartbeat for 15 minutes → failed, slot released), prunes run rows and usage rows older than 7 days and removes feeds whose folder or file no longer exists.
  - `FeedRunJob` and `LinkDownloadJob` (`QueuedJob`, argument = run id / link id) do one transfer each. Parallel runs of the class stay allowed so different feeds can run at once.
  - **No overlap per feed**: a run starts by claiming the feed with a compare-and-set `UPDATE files_feeds SET running_run_id = :run WHERE id = :id AND running_run_id IS NULL`. If the claim fails the job re-queues itself with `IJobList::scheduleAfter()`.
  - **Bounded share of background processing**: at most `feeds_max_parallel` transfers (app config, default 2) across feeds and links. A job marks its row `running`, then counts running rows with a lower id; at or above the cap it reverts to `queued` and re-schedules itself. This is deterministic under concurrency.
  - Triggers and *Run now* coalesce: if a queued run with the same per-run address/name already exists for the feed, no second one is added.
- **SC-002 gap (needs confirmation)**: background jobs start on the next cron tick, by default every 5 minutes. Scheduled feeds therefore meet "within 10 minutes". *Run now*, first runs and triggers start within one cron interval — up to 5 minutes on a default setup — so the "within 2 minutes" target is met only where system cron runs at least every 2 minutes. Running multi-gigabyte downloads inside the web request is not an option. The plan keeps the queued design and records the gap rather than hiding it; the admin documentation states the cron cadence needed for the 2-minute target.
- **Alternatives considered**: `IParallelAwareJob::setAllowParallelRuns(false)` — serialises all feeds instance-wide, so one slow source blocks everyone. One `TimedJob` per feed — thousands of job rows and no cap. File-locking provider for the per-feed lock — lock TTLs are shorter than large downloads.

## R8. Limits and the daily transfer budget (FR-005, FR-036 – FR-038)

- **Decision**:
  - Table `files_feed_usage` (user, day, bytes). Charging is a single atomic statement: `UPDATE … SET bytes = bytes + :n WHERE user_id = :u AND day = :d AND bytes + :n <= :budget`; zero affected rows means the budget is exhausted. The row is created on first use of the day.
  - A run reserves the announced size up front (skip with result `skipped_budget` if it does not fit), or 8 MiB when no size is announced, and keeps reserving in 8 MiB steps from the progress callback as bytes arrive. A refused step aborts the transfer. When the transfer ends, the unused part of the reservation is returned. Parallel runs of one person therefore cannot exceed the budget together.
  - Budget `0` = unlimited (no statement issued). Day boundaries follow the instance's default time zone.
  - "Notified at most once per day" is a flag column on the usage row, set with a compare-and-set update.
  - Maximum file size is enforced in `on_headers` (announced) and in the counting sink (actual).
  - Charged person (FR-037): link → requester; *Run now* → the pressing member, recorded on the run row; scheduled, first run and trigger → the feed's responsible person.
- **Alternatives considered**: Summing run rows — racy under parallel runs. Charging only after completion — lets parallel runs overshoot.

## R9. Writing the file (FR-010, FR-011, FR-026)

- **Decision**: After a successful, changed download the run re-checks, in this order, immediately before writing: feature switches; charged person enabled and a folder member (`FeedAccess`); folder still eligible; feed's file still exists inside the feed's folder. It then writes **through the charged person's folder view** (`getUserFolder(charged)->getFirstNodeById(fileId)` → `File::fopen('w')`/stream copy), so share permissions, quota of the owner, file locking, storage wrappers (access control rules) and file-name rules apply exactly as for that person's manual upload. Exceptions map to fixed failure categories (`quota_exceeded`, `file_locked`, `write_blocked`, `no_access`).
  - The feed is bound to its file by **file id** (`file_id`), set when the first run creates the file with `Folder::getNonExistingName()` + `newFile()`. Updating content never creates a new node, so shares and favourites survive; `files_versions` creates the version through its normal node-write listener.
  - The feed never looks a file up by name. Renaming (feed edit or trigger `name`) is a `move()` of the feed's own node to the new name inside the same folder and fails with `name_conflict` if anything else has that name; it never overwrites.
  - File names (FR-003): candidate from the user, else `Content-Disposition` (`filename*`/`filename`), else last path segment (URL-decoded), else `download`. The candidate is reduced with `basename`-style stripping of path elements, then `IFilenameValidator::sanitizeFilename()`, then `validateFilename()`; a still-invalid result falls back to the neutral default. For feeds the name is fixed at creation from the user's input or the address; `Content-Disposition` is used only for one-off links without an override.
  - Until the first run has created the file, the feed has `file_id = NULL`; if that first write fails the next run tries again with the same rules.
- **Verify** on a live instance: (a) a version is created and attributed sensibly when the write happens in a background job without a session user; (b) what the Activity app records for such a write, so that the feed's own "updated by feed" entry (R11) complements rather than duplicates it.
- **Alternatives considered**: Writing as the folder owner — bypasses the responsible person's permissions and access rules. Setting a volatile session user for the run — changes attribution in unrelated listeners; kept as fallback only if (a) fails.

## R10. Lifecycle (FR-045)

- **Decision**: The authoritative check is at run time (R9): a run whose charged person is no longer an enabled folder member writes nothing, pauses the feed with reason `person_left` and notifies the folder's members. Event listeners make this prompt where the server tells us:
  - `UserDeletedEvent`, `UserChangedEvent` (`enabled` → false): pause that person's feeds, notify members.
  - `ShareDeletedEvent`, group `UserRemovedEvent`: re-evaluate membership for feeds of the affected person(s) and pause where lost.
  - `NodeDeletedEvent` / `BeforeNodeDeletedEvent`: delete the feed when its file is deleted; delete all feeds whose folder is the deleted folder or lies below it (join with the file cache on storage and path prefix).
  - `NodeRenamedEvent`: feed's file moved to another parent → delete feed and record it in Activity; renamed in place → store the new name. Folder renamed or moved → nothing to do, the feed follows the folder id.
  - Resume of a `person_left` feed (or any resume) by a member sets `responsible_uid` to that member and clears the failure count.
  - A feed is never reassigned automatically.
- **Verify**: file ids of a folder and its files are preserved by ownership transfer (`OwnershipTransferService`), as the spec expects feeds to stay with the folder; if not, the transfer service must carry feeds over explicitly.
- **Alternatives considered**: Relying on events alone — there is no event for share expiry, permission edits on parent shares or LDAP group changes.

## R11. Activity, notifications, audit log (FR-046 – FR-048)

- **Decision**:
  - **Activity**: events published through `OCP\Activity\IManager` (app `files`, new type `files_feeds` with a settings class, parsed by a new `FeedProvider`), one per folder member, for: link added; feed created, edited, paused, resumed, deleted; feed updated its file (object = the file, subject names the feed and its responsible person).
  - **Notifications**: new subjects in the existing `OCA\Files\Notification\Notifier`: link succeeded / failed (category), feed paused after 5 failures, feed paused because its person left, budget reached.
  - **Audit**: `OCP\Log\Audit\CriticalActionPerformedEvent`, which `admin_audit` already logs, for every feed change, every run and every settings change. Parameters are built by one `FeedAudit` helper that only accepts already-redacted values.
  - **Redaction**: a single `SourceAddress::forDisplay()` drops query, fragment and user-info; it is the only way addresses reach logs, Activity, notifications, audit entries and exception messages. Secrets are held in a `SensitiveParameter`-annotated value object that has no string conversion. Failure reasons are an enum of fixed categories (see [data-model.md](./data-model.md)); source bodies and headers are never copied into messages (FR-043).
- **Alternatives considered**: Adding actions to `admin_audit` directly — couples that app to this feature; the generic event exists for exactly this.

## R12. Trigger endpoint (FR-028 – FR-035)

- **Decision**: A plain (non-OCS) public route `POST /index.php/apps/files/feeds/trigger/{token}` so the answer body is exactly `{"run":"queued"}` with status `202`. `#[PublicPage]`, `#[NoCSRFRequired]`, `#[BruteForceProtection(action: 'files_feed_trigger')]`. Order of checks:
  1. Feature and feeds enabled; token hash lookup; feed is *When triggered* and not paused → otherwise the identical `404` response, registered as a brute-force attempt (FR-032).
  2. Per-feed rate limit 30/minute, kept in two columns on the feed row and advanced with an atomic update (works without a memory cache and across web servers) → `429`.
  3. Raw body at most 4 KiB; empty, or a JSON object with only the string members `url` and `name` → otherwise `413`/`400`.
  4. Signing secret set → `X-Nextcloud-Signature: sha256=<hex>` compared with `hash_equals` against HMAC-SHA256 of the raw body → otherwise `401`.
  5. `url`: same origin as the feed's saved address (scheme, host, effective port), no user-info → otherwise `422`; nothing is resolved or fetched in the request. `name`: FR-003 validation → otherwise `422`.
  6. Insert queued run (reason `trigger`, caller address, per-run address/name), enqueue, answer `202`.
- **Rationale**: Per-run addresses stay on the feed's site, so sign-in can only go where it was saved for; the address is checked again by `AddressGuard` when the run executes.
- **Alternatives considered**: OCS route — wraps the answer in the OCS envelope, breaking the documented body. `ILimiter` — keyed per caller address, not per feed.

## R13. Web interface

- **Decision** (Vue 3, `@nextcloud/vue` 9, `@nextcloud/files` 4, Pinia, as used by `apps/files/src`):
  - *New* menu entry `apps/files/src/newMenu/addFromLink.ts`, enabled when the folder has `Permission.CREATE`, the capability says the feature is on, the page is not a public share and the folder is not end-to-end encrypted.
  - `AddFromLinkDialog.vue`: address (debounced server check), *Sign in to this site*, file name, *Keep this up to date* with schedule choice — hidden when the capability or the folder kind forbids feeds.
  - Placeholder with progress: a file-list header component (the app's existing file-list-header mechanism) listing the user's pending links for the current folder with a progress bar, polling while any is pending; on completion it emits `files:node:created` so the file appears without reload.
  - *Feeds* sidebar tab registered with `registerSidebarTab` (custom element, as `comments` does), enabled for folders the user can upload to; list, edit form, pause/resume, run now, delete, copy/regenerate trigger URL.
  - Admin block added to the existing Files admin settings view (`SettingsAdmin.vue`).
  - Feature state and limits for the UI come from `OCA\Files\Capabilities`.
- **Not wired by design**: public share pages (FR-025) and the file picker / reference widgets, which have no *New* menu or sidebar.

## R14. Usage metrics (FR-051)

- **Decision**: `FeedStatistics` computes the aggregate figures from the 7-day run table and feed table (counts and medians only; no addresses, names or users). The opt-in reporting app (`survey_client`) is not part of this repository; exposing the figures there, and the pre-existing "large-file re-upload rate" measure, are follow-ups in that app's repository.
- **Rationale**: Keeps this repository's change limited to what it can ship and test.

## R15. Testing approach

- **Decision**: PHPUnit unit tests per class under `apps/files/tests/Feed/…` and the conventional sibling folders (run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/…`); DB-backed mapper tests for the atomic statements (claim, budget, rate window); `SourceFetcher`/`AddressGuard` tested with an injected resolver and Guzzle mock handler, plus a small set of tests against PHP's built-in web server for redirects, oversize and stalled bodies; Vitest specs next to the new TypeScript/Vue files; Playwright scenarios under `tests/playwright/e2e/files/`; manual validation on a live instance per [quickstart.md](./quickstart.md).

## R16. Delivery size

- **Decision**: The feature is several thousand lines. In line with the repository's contribution rules it should be discussed in a ticket first and delivered as a series of focused pull requests rather than one: (1) core `HostResolver` extraction; (2) address guard + fetcher + admin settings; (3) add from link; (4) feeds and Feeds tab; (5) trigger URL; (6) lifecycle listeners; (7) activity/audit/metrics. Each maps to user stories in the spec and is independently testable.
