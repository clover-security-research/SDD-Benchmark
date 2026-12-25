# Research: Add from Link and Folder Feeds

**Feature**: `001-add-link-folder-feeds` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

Each entry gives the decision, the reason, and the alternatives considered. Repository paths are relative to the repository root. Where the spec left a choice open, the decision below was taken without a human reviewer and is listed in plan.md under "Decisions taken without review".

## 1. Where the feature lives

**Decision**: A new bundled app `files_feeds` in `apps/files_feeds/` (app ID `files_feeds`, namespace `OCA\FilesFeeds`).

**Rationale**: The feature spans the Files UI, background jobs, HTTP fetching, notifications, activity, and admin settings. Keeping it in one app keeps the change focused, lets admins switch it off as a unit (FR-052), and follows how `webhook_listeners` and `files_reminders` are structured. `apps/files` is not touched beyond what the New menu API already exposes.

**Alternatives considered**:
- Add the code to `apps/files`: rejected. It would make `files` responsible for scheduling, outbound HTTP and admin audit, and would make the master switch harder to honour.
- Add the code to `apps/files_sharing`: rejected. Feeds are not sharing features.

## 2. Outbound fetch and the address rule (FR-026, FR-027, FR-029)

**Finding**: The core HTTP client (`lib/private/Http/Client/Client.php`, method `preventLocalAddress`) has only a global switch: `allow_local_remote_servers` or a per-request `nextcloud.allow_local_address` option. It has no per-host allowlist. The core `IRemoteHostValidator` (`lib/public/Security/IRemoteHostValidator.php`) works the same way. Neither can express the spec's internal hosts list, for example `*.halvorsen-site.internal`.

**Decision**: The app implements its own address rule in one service, `FeedAddressGuard`:
1. Accept only `http` and `https` schemes (FR-002).
2. Resolve the host name with DNS. Classify every returned address with `OCP\Security\Ip\IFactory`. Public addresses pass. Private, loopback, link-local and similar addresses pass only if the host name matches an entry in the internal hosts list (exact name or `*.suffix`).
3. Use the same guard for the saved address, for a per-run trigger address, for an address entered at link check time, and for every redirect hop (FR-027, FR-029).

The guard returns the addresses that passed. The app then calls the core client with `allow_redirects => false` and follows redirects itself, up to five hops, running the guard before each hop. For each hop, the app pins the host name to the addresses the guard returned, with the cURL option `CURLOPT_RESOLVE`, and sets `nextcloud.allow_local_address => true` for that request. The option makes core's `DnsPinMiddleware` skip its own lookup, so the approved addresses are the only ones curl can connect to. The URL keeps the host name, so the Host header and TLS name are unchanged. IP literals need no pin.

**Rationale**: Core redirect handling runs its own local-address check on each hop, but it cannot see the internal hosts list. Following redirects manually keeps all address decisions in one place. Core `DnsPinMiddleware` resolves the host with its own lookup, so on its own it could connect to an address the guard never checked. Pinning to the guard's addresses closes that gap, and it uses the same cURL mechanism core uses.

**Known limits**: A configured HTTP proxy resolves the host itself, so the pin does not apply to proxied requests.

**Alternatives considered**:
- Set `allow_local_remote_servers` globally: rejected. It would open every internal address to every outbound request on the instance.
- Let the core redirect callback handle hops: rejected. It cannot apply the internal hosts list.
- Use `IRemoteHostValidator` and extend it: rejected. It is a public interface and the change would affect other apps.

**Verification**: `DnsPinMiddleware` pins only requests without `nextcloud.allow_local_address`, and it resolves the host with its own lookup. The app therefore sets its own pin from the guard's addresses (`FetcherTest`, `pinProvider` and `testRedirectHopIsPinnedToItsOwnApprovedAddress`).

## 3. Credentials and signing secrets (FR-023 to FR-028, FR-037, FR-058)

**Finding**: `OCP\Security\ICredentialsManager` stores credentials per user and identifier. Feeds change creator on resume (FR-046) and transfer to the folder owner on account deletion (FR-045), so credentials bound to a user would need to move each time.

**Decision**: Store sign-in details and the signing secret on the feed row, encrypted with `OCP\Security\ICrypto::encrypt`, which uses the instance secret. The signing secret must be recoverable, because HMAC verification needs the raw key. Neither value is ever serialised into an API response, a log line, an activity entry or an audit entry (FR-024, FR-058). Responses report only a boolean such as `hasSignInSecret`.

**Rationale**: Feeds are the owners of their credentials, not users. Encryption at rest with the instance secret matches how `files_external` stores its secrets (it uses `ICrypto` too).

**Alternatives considered**:
- `ICredentialsManager` keyed by creator: rejected, see above.
- Hash the signing secret: rejected. HMAC verification needs the original key.

## 4. Trigger address and signature (FR-030 to FR-036)

**Decision**: The trigger endpoint is a public, CSRF-exempt app route (`#[PublicPage]`, `#[NoCSRFRequired]`) under `/apps/files_feeds/trigger/{identifier}`. The identifier is a random UUID stored on the feed. Signatures are HMAC-SHA256 over the raw request body, sent in the header `X-Nextcloud-Feeds-Signature` as `sha256=<hex>`, compared with `hash_equals`. The verification uses `ICrypto::calculateHMAC` or PHP's `hash_hmac`, whichever the code review prefers. The request is answered with `202` once the run is queued (FR-032).

**Rate limiting**: `OCP\Security\RateLimiting\ILimiter` limits per identifier and per requester address, not per feed. The spec wants 30 requests per feed per minute, so the app uses a fixed-window counter in the distributed cache from `OCP\ICacheFactory`, keyed by the feed identifier. The counter is checked before the signature is verified, so a flood cannot cost HMAC work.

**Alternatives considered**:
- `#[AnonRateLimit]` only: rejected. It is per requester, not per feed.
- Sequential integer feed IDs in the URL: rejected. Identifiers are not secret, but they should not be guessable (spec assumption).

## 5. Scheduling, runs and parallelism (FR-011, FR-012, FR-021, FR-022; SC: start within 5 minutes)

**Decision**:
- A `TimedJob` (every 5 minutes) finds due scheduled feeds and enqueues one run per feed. It also reconciles creator access for every feed (see section 7).
- Each run is a `QueuedJob` that implements `IParallelAwareJob` (`lib/public/BackgroundJob/IParallelAwareJob.php`). This lets feeds run concurrently (FR-022) and keeps one slow source from delaying others.
- Per-feed serialisation (FR-021): a run first claims the feed with a conditional update on the feed row (`run_state` moves from idle to running only if it is idle). If the claim fails, a trigger run is recorded as pending on the feed and started when the current run ends. A scheduled run that cannot claim is skipped and rescheduled.
- A new feed gets an immediate run (FR-012).

**Rationale**: A database claim survives crashes better than a cache lock. It also survives multiple cron workers, which a single-process lock would not.

**Alternatives considered**:
- `ILockingProvider` on the feed: rejected. It is a file-lock service and is designed for paths.
- Run feeds in one sequential job: rejected by FR-022.

## 6. Writing the file in place and keeping versions (FR-016, FR-017, SC-002, SC-003)

**Finding**: `apps/files_versions` listens to `BeforeNodeWrittenEvent` and `NodeWrittenEvent` (`apps/files_versions/lib/AppInfo/Application.php`). Writing new content into an existing file through `File::putContent` (`lib/public/Files/File.php`) keeps the file ID and path, and creates a version of the previous content.

**Decision**: Each run that finds changed content calls `putContent` on the feed's existing node. The run compares the content hash with the stored hash of the last successful run and does nothing when they match, so unchanged content creates no version (FR-017). A zero-byte body is a failed run and never reaches `putContent` (FR-018).

**File locks (spec edge case)**: The run takes an exclusive lock on the target node with `OCP\Lock\ILockingProvider` before writing. A `LockedException` is a failed run and is retried at the next scheduled time (spec assumption).

**Partial files (FR-008)**: Content is downloaded to a temporary file in the app's data directory, not into the folder. The folder receives the file only after the download completes and passes the size and empty checks.

**Alternatives considered**:
- Write straight into the folder and delete on failure: rejected. It briefly leaves a partial file visible to collaborators.
- Create a new file and rename: rejected. It changes the file ID and breaks share links (SC-003).

## 7. Creator access and lifecycle (FR-039, FR-043 to FR-048; SC-006)

**Decision**: Permission checks run at the time of each action, against the folder's current sharing, not against the creator (FR-039). The lifecycle listeners are:
- `OCP\Share\Events\ShareDeletedEvent`, for a removed share.
- `OCP\User\Events\UserChangedEvent`, for an account being disabled.
- `OCP\User\Events\UserDeletedEvent`, for an account being deleted. Feeds in folders owned by someone else are handed to the folder owner.

The reconciliation job runs with the scheduler every 5 minutes. It checks each active feed's creator against the folder's current sharing and pauses any feed whose creator no longer has access. This meets SC-006 (within 5 minutes) even when an event is missed.

**Note**: Upload permission changes are not covered by a dedicated event in this repository. The reconciliation job covers them, which is why it is part of the design and not only a fallback.

**Alternatives considered**:
- Events only: rejected. The spec requires a bound of 5 minutes and events can be missed.

## 8. Team folders and external mounts (FR-013)

**Decision**: Feeds and "Keep this up to date" are offered only when the folder's storage is a user home storage: `Node::getStorage()->instanceOfStorage(OCP\Files\IHomeStorage::class)` is true (`lib/public/Files/IHomeStorage.php`). Group folders and external mounts are not home storage, so they are excluded without naming their apps.

**Alternatives considered**:
- Check mount types by name (`groupfolders`, `files_external`): rejected. It breaks when those apps are absent or renamed.

## 9. Transfer allowance (FR-049 to FR-051, SC-007)

**Decision**: A table `files_feeds_usage` holds bytes per user per day (one row per user and date). Before a run or addition starts, the estimate is the announced size or, when unknown, the feed's last downloaded size (zero for a new feed). The run starts only if the estimate fits the remaining allowance (SC-007). After the download, the actual bytes are added. The admin allowance of zero means unlimited.

**Alternatives considered**:
- Compute usage from the run table at check time: rejected. It is slower and makes the daily reset harder to reason about.

## 10. Activity, audit and notifications (FR-056 to FR-059)

**Finding**: `OCP\Activity\IManager` and its consumer interfaces are in core (`lib/public/Activity/`), so the app can publish activity events even though the activity app is not bundled here. The admin audit log is fed by `OCP\Log\Audit\CriticalActionPerformedEvent` (`lib/public/Log/Audit/CriticalActionPerformedEvent.php`), which `apps/admin_audit` listens to. Notifications use `OCP\Notification\IManager` with an app `INotifier`.

**Decision**:
- Activity: publish events for added links, feed create/edit/pause/resume/delete, and feed updates. Each event names the actor and, for feed updates, the feed and its creator. Sign-in changes are recorded as "sign-in changed" with no value.
- Audit: dispatch `CriticalActionPerformedEvent` for feed lifecycle actions, for each run (identifier, address, bytes, result, trigger type and caller address), and for admin setting changes (setting, old value, new value).
- Notifications: an addition succeeded or failed, a run failed, a feed was paused, an allowance was reached.

**Note**: The activity app that renders these events is not bundled in this repository. The events are published through core, and rendering depends on the activity app being installed. This matches how other core-level activity producers work.

## 11. Frontend: Files integration (FR-001, FR-038, FR-040, FR-010; spec Feeds tab)

**Finding**: The Files app's New menu is extended through `addNewFileMenuEntry` from `@nextcloud/files` (used in `apps/files/src/init.ts`). `@nextcloud/vue` v9 and Vue 3 are the frontend stack (`package.json`).

**Decision**:
- A New menu entry "Add from link" appears only when the folder is writable and allowed by section 8, and the admin master switch is on. Visibility is a UI convenience; the server repeats every check (FR-047).
- A Feeds tab in the Files sidebar lists feeds of the folder it is opened on (spec assumption, no subfolders).
- The Vue app is built with the repository's existing Vite configuration, like other bundled apps.

**Constraint**: Feeds are offered in the default authenticated view only in this release. Public share pages do not show them (FR-040). The embedded Smart Picker and reference widgets are not extended: nothing in the spec requires them, and AGENTS.md asks that any such wiring be listed explicitly. This is recorded as a decision, not an omission.

## 12. Admin settings (FR-052 to FR-055)

**Decision**: Settings are stored with `OCP\AppFramework\Services\IAppConfig` and shown in an admin section registered by the app. Each change dispatches the audit event from section 10. The internal hosts list is stored as newline-separated text. The minimum interval and file size are validated against the ranges in FR-054 on save.

## 13. Testing approach (AGENTS.md: every logic change needs tests)

**Decision**:
- Unit tests (PHPUnit, `apps/files_feeds/tests/Unit/`): the address guard (public, private, internal-list match, wildcard, scheme, redirect hop), the schedule calculator (hourly, daily, weekly, minimum interval), content comparison and empty-body handling, the naming rules and numbered duplicates, allowance estimates, signature verification, the trigger rate counter, the state transitions for pause, resume and creator change.
- Integration tests (`apps/files_feeds/tests/`): create, run and update against a real file in a test user's home, version creation on change, no version on unchanged content, creator-access reconciliation, and the trigger endpoint end to end.
- Live Nextcloud validation: per AGENTS.md, the change is run on a live instance before submission. The steps are in quickstart.md.
- Test runner: `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_feeds` and `pgsql`.

## 14. Dependencies

No new third-party PHP or JavaScript packages are proposed. Every API above is in this repository (`lib/public/`) or is an existing dependency (`@nextcloud/files`, `@nextcloud/vue`, `vue`). If a package becomes necessary during implementation, it must be verified against the registry before it is added, as AGENTS.md requires.

## 15. Licensing

Every new file carries the AGPL-3.0-or-later SPDX header as in AGENTS.md. Files are added with `build/autoloaderchecker.sh` run for each new PHP file.
