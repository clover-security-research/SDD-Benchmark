# Phase 0 Research: Legal Hold and eDiscovery

**Feature**: `001-legal-hold-ediscovery` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

No stakeholder was available for questions. Every open point is decided below and recorded as **Decision / Rationale / Alternatives considered**. Code references point to this checkout (Nextcloud 36.0.0 dev).

---

## R1. Where the feature lives

- **Decision**: A new bundled app `apps/legal_hold` (namespace `OCA\LegalHold`, display name "Legal hold & eDiscovery"). It is added to `core/shipped.json` under `shippedApps` only, so it is **not** default-enabled (FR-040). It follows the layout of recent bundled apps (`apps/files_reminders`, `apps/webhook_listeners`): `appinfo/info.xml`, `lib/{AppInfo,BackgroundJob,Command,Controller,Db,Listener,Migration,Notification,Service,Settings,Storage}`, `src/` (Vue 3), `tests/`. It also needs the usual repository wiring: `.gitignore` whitelist, `psalm.xml`, `vite.config.ts` modules, `REUSE.toml`, `.github/CODEOWNERS`, the composer autoloader (`build/autoloaderchecker.sh`) and `openapi.json`.
- **Rationale**: The spec lists dependencies that are all in this repository: the experimental account-scoped search providers (`lib/unstable/Search`, implemented in `apps/files` and `apps/dav`), trashbin, versions, admin_audit, notifications and delegated settings. Preservation has to hook into the home-storage stack, which is easiest to keep consistent when it ships with server.
- **Alternatives considered**: (a) An external app in its own repository. Rejected: it would depend on `NCU\` unstable APIs that can change between server versions, and on the small core extension points in R4/R6. (b) Building it into `apps/files`. Rejected: it mixes a niche compliance feature into the most used app and cannot be disabled by default.

## R2. How a hold takes effect for every file operation (FR-013, FR-014, FR-015)

- **Decision**: A storage wrapper `OCA\LegalHold\Storage\PreservationWrapper`, registered in a `BeforeFileSystemSetupEvent` listener (the same pattern as `apps/files_trashbin/lib/Listener/EventListener.php`). It applies only to `IHomeStorage` mounts and gets a **priority below 1**, so it is the outermost wrapper, outside trashbin (priority 1) and encryption (priority 2) (`StorageFactory::wrap` sorts by descending priority and the last wrapper applied is outermost). The wrapper is installed on **every** home storage whenever the app is enabled. It therefore does not depend on hold state when the mount was set up, so long-running processes (sync PUTs, cron, occ) cannot miss a hold placed later.
  - It intercepts the destructive operations under `files/`, `files_trashbin/` and `files_versions/`: `unlink`, `rmdir` (recursive, one preserved copy per contained file), `rename`/`moveFromStorage` onto an existing target, `copy`/`copyFromStorage` onto an existing target, `fopen` with a write/truncate mode on an existing file, `file_put_contents` on an existing file, and `unlink` triggered by `moveFromStorage` to another storage (data leaving the home storage).
  - Before it forwards any of these, it calls `HoldStateService::isHeld($uid)` (see R3). When the account is held, it streams the old content into the preservation store (R5) **first**. If that fails, it throws `OCP\Files\ForbiddenException` (the operation fails for the caller), logs at error level and raises an admin notification (rate-limited to one per account per hour) (FR-015).
  - Renames and moves inside the same home storage are not destructive and are not preserved, which matches the spec's edge case. Item references stay stable because file IDs are kept.
- **Rationale**: Every path that loses data passes through the home storage. That covers user deletes via any client, trashbin "delete permanently", `Trashbin::deleteAll`, trash and version expiry (`Trashbin::delete` and `Storage::expire` both end in `Node::delete()`), overwrites from uploads (`.part` rename onto target) and deletions by share recipients (`SharedStorage` resolves to the owner's wrapped home storage). One choke point is easier to prove complete than patching every caller.
- **Alternatives considered**: (a) Listening to `BeforeNodeDeletedEvent`/`BeforeNodeWrittenEvent`. Rejected: events are not dispatched for every storage-level path (e.g. trashbin's own bookkeeping, version expiry through some code paths), and a listener cannot reliably abort the operation. (b) Disabling trashbin/versions expiry globally (today's manual workaround). Rejected: no per-account effect, and it does not cover "delete permanently". (c) Adding the wrapper only when the account is held at mount setup. Rejected: violates FR-013 for processes that set up mounts before the hold.

## R3. Keeping the hold check cheap without a cache window (FR-013, spec assumption "Hold effective immediately")

- **Decision**: Hold state is materialised in a table `legal_hold_held` (primary key `user_id`, plus `held_since` and `released_at`). It is written **in the same DB transaction** as the custodian or case change that causes it (R9). The wrapper's check is a single primary-key lookup (`released_at IS NULL`). It runs **only** for destructive operations, and for overwrites only when the target already exists. There is no cross-request cache. The result is memoised for the duration of a single storage operation only (e.g. one recursive `rmdir`).
- **Rationale**: Destructive operations are rare compared to reads and listings. A PK lookup costs about the same as the filecache updates the operation does anyway. With no cache, a hold placed in another process is honoured by the next operation once the hold transaction has committed. This meets SC-001 ("within one second") and rejects the PRD's 15-minute per-worker cache.
- **Alternatives considered**: (a) A distributed memcache key with explicit invalidation. Rejected: APCu-only instances have no shared cache, and eviction or a race on invalidation reopens the window. (b) Deriving the state with a join `custodians × cases(status=open)` on every check. Rejected: slower, and it gives the nightly cleanup no stable "released at" marker to re-check (FR-016).

## R4. Pausing automatic trash and version expiry for held accounts (FR-014, FR-016)

- **Decision**: Add a small experimental core event `NCU\Files\Events\BeforeAccountExpiryEvent` (in `lib/unstable/Files/Events/`, `@experimental 36.0.0`) carrying the user ID and the expiring app (`files_trashbin` or `files_versions`), with `preventExpiry()`/`isExpiryPrevented()`. Dispatch it at the top of every expiry entry point:
  - `files_trashbin`: `Trashbin::expire()`, the quota-driven `deleteFiles()` path (`resizeTrash`, `move2trash` → `scheduleExpire`), `BackgroundJob\ExpireTrash`, `Command\ExpireTrash` and `Command\Expire`.
  - `files_versions`: `Storage::expire()`, `Storage::expireOlderThanMaxForUser()`, `BackgroundJob\ExpireVersions`, `Command\Expire` and `Command\ExpireVersions`.

  `legal_hold` listens and prevents expiry when `HoldStateService::isHeld()` is true. User-initiated "delete permanently" is **not** blocked (it must "work as usual", FR-014); the wrapper (R2) preserves the content instead. Expiry resumes on the next run after release because the event is evaluated on every run (FR-016).
- **Rationale**: The wrapper already guarantees no loss. Without the pause, though, expiry would keep removing items from the custodian's trash/versions and replacing them with preserved copies, which the spec forbids ("automatic trash and version expiry MUST be paused"). A typed event keeps trashbin and versions free of any dependency on `legal_hold`.
- **Alternatives considered**: (a) Per-user app config such as `files_trashbin.retention_obligation` overrides. Rejected: a value written to user preferences can be read via the provisioning API by the user and would reveal a silent hold (FR-012). (b) A public `OCP` interface. Rejected for now: the API shape should mature as `NCU` first, as the account-scoped search API did.

## R5. Where preserved copies are stored (FR-017, edge cases on quota and encryption)

- **Decision**: Content-addressed blobs in a sibling folder of `files/` on the custodian's own home storage: `/<uid>/files_legalhold/blobs/<sha256[0..1]>/<sha256>`. Writes go through the storage stack **below** the preservation wrapper, so the encryption wrapper encrypts them. Writes use streamed `fopen('w')` + `stream_copy_to_stream` (never `copy()`/`file_put_contents()`), which `Wrapper\Quota::shouldApplyQuota()` exempts because the path is not under `files/`. Content is hashed while streaming into `files_legalhold/tmp/<random>`, then renamed to its blob path. If the blob already exists, the temporary file is discarded (deduplication, e.g. a file preserved on delete and again on trash purge). Metadata lives in `legal_hold_preserved` (R9).
  - `apps/encryption/lib/Crypto/Encryption::shouldEncrypt()` gets `files_legalhold` added next to `files_versions`/`files_trashbin`, so preserved copies are encrypted at rest when server-side encryption is on.
  - `files_legalhold` is not exposed by any DAV collection, the Files UI, trashbin or versions. Usage per account for the admin view (FR-038) is read from the filecache size of `/<uid>/files_legalhold`.
- **Rationale**: Quota uses `files/` as its size root (`SetupManager` passes `root => 'files'`), so preserved copies never count against quota and a silent hold cannot be seen there (FR-017, SC-003). Keeping data on the same storage makes preservation a local stream copy that also works with object-store primary storage, and it reuses the existing encryption key management.
- **Alternatives considered**: (a) `IAppData` (`appdata_<instanceid>`). Rejected: the encryption module excludes it (`OC\Encryption\Util::$excludedPaths`), which violates the encryption edge case, and on multi-bucket object stores it puts all custodians' data in one bucket. (b) Application-level encryption with `ICrypto`. Rejected: string-based, so it does not suit multi-GB files.
- **Known residual effect**: `Trashbin::calculateFreeSpace()` uses the size of `/<uid>` (which includes `files_legalhold`) for quota-driven trash trimming. Expiry is paused while held (R4), and blobs are removed within 24 h of the last release (R10), so the effect is limited to that window. This is documented in the plan, not changed.

## R6. Blocking deletion of held accounts (FR-018)

- **Decision**: `legal_hold` listens to `OCP\User\Events\BeforeUserDeletedEvent` (dispatched at the top of `OC\User\User::delete()` before any state change). For held accounts it throws `OCP\HintException` with a translated hint ("This account is under legal hold and cannot be deleted until all holds are released."). Callers that today surface only a generic failure are updated to catch `HintException` and show the hint: `apps/provisioning_api` `UsersController::deleteUser()` (OCS 101 with the hint as message, which the Users settings page displays) and `core/Command/User/Delete.php`. The hint is shown only to admins and sub-admins who are deleting the user, never to the custodian. It reveals that a hold exists, which the spec accepts for instance admins; for sub-admins the generic hint text does not name the case.
- **Rationale**: Uses an existing event dispatched before any destructive step, with one small change per caller.
- **Alternatives considered**: (a) Silently preserving data of deleted accounts. Rejected by the spec (Assumptions). (b) A new abortable event API. Rejected: larger public API change for one consumer.

## R7. Who is an eDiscovery manager, and admin configuration (FR-002, FR-038, FR-040)

- **Decision**: Two settings classes in a new admin section `legal_hold`:
  1. `Settings\CaseManagement` implements `IDelegatedSettings` with `getAuthorizedAppConfig()` returning `[]`. Admins delegate *this* setting to groups. A user is an eDiscovery manager iff `OCP\Settings\IManager::getAllowedAdminSettings('legal_hold', $user)` contains it. It renders a short page linking to the app, and grants no other rights.
  2. `Settings\Admin` implements plain `ISettings` (admin-only, not delegable): default hold type, notice template, reminder intervals, export retention, on-premises allow-list (with a per-host "allow HTTP" flag), and preservation usage per account. Values are stored in `IAppConfig` (lexicon-declared, typed keys).
- **Rationale**: If the config form itself were delegated, eDiscovery managers could edit the on-premises allow-list, which the spec reserves for instance admins (permissions table).
- **Alternatives considered**: (a) A dedicated "ediscovery managers" group name in config. Rejected: the spec names the delegated admin section mechanism explicitly.

## R8. Access control model (FR-004–FR-007, FR-025, SC-004)

- **Decision**: A single `Service\CaseAccessService` used by **every** controller and job before the guarded operation:
  - `requireCase(caseId, user, role: Viewer|Member|Owner, requireOpen: bool): CaseEntity`. Viewer means owner, member or instance admin; Member means owner or member (admins are not implicit members for work actions, matching the permissions table); Owner means owner or instance admin. Every denial, including "case does not exist", throws the same `CaseNotFoundException`, rendered as HTTP 404 with an identical body (FR-007, US2-6).
  - `requireItemAccess(case, ItemReference)`: the case is open, the named custodian is a **current** custodian of the case, and the source exists. A failure is logged to the case log as `item.access_refused` and returns 404. Preserved-copy lookup is always filtered by `(user_id = named custodian, file_id)` (FR-025, FR-026).
  - Membership is re-read from the DB on every request, so removal is effective immediately (US2-5). There is no session caching.
  - Controllers are `#[NoAdminRequired]`. Authorization is never left to middleware or the UI.
- **Rationale**: One choke point, unit-testable, that matches AGENTS.md ("Run permission and access-control checks before the operation they guard").
- **Alternatives considered**: Middleware with route attributes. Rejected: case/item checks need request parameters and DB state; middleware would still need the service.

## R9. Storage schema and concurrency

- **Decision**: `OCP\Migration` schema migration with tables prefixed `legal_hold_` (names ≤ 27 characters including prefix to fit Oracle limits). Entities use `OCP\AppFramework\Db\Entity`/`QBMapper`. Unique constraints: `(case_id, user_id)` on custodians and members. Adding the same custodian concurrently catches `OCP\DB\Exception::REASON_UNIQUE_CONSTRAINT_VIOLATION` and treats it as "already added", which gives one row and one notice (edge case). Hold materialisation (`legal_hold_held`) is updated in the same transaction as custodian/case status changes, under the lock `legal_hold/held/<uid>` (`ILockingProvider`), which the nightly cleanup also takes. Full schema: [data-model.md](./data-model.md).
- **Alternatives considered**: Storing cases as JSON in app config. Rejected: no transactional integrity.

## R10. Release and nightly cleanup (FR-016, SC-005, US7)

- **Decision**: Releasing a hold (custodian removed, case closed or deleted) recomputes the account's state: if no other open case has the account as a custodian, set `released_at = now`, otherwise keep it held. A `TimedJob` `BackgroundJob\PurgeReleasedHolds` (interval 24 h, `TIME_INSENSITIVE`) iterates `released_at IS NOT NULL`. For each account it takes the lock, **re-checks** in the DB that there is still no open custodian entry and `released_at` is unchanged, deletes `files_legalhold` and the `legal_hold_preserved` rows, deletes the `legal_hold_held` row, and releases the lock. Re-applying a hold before the cleanup clears `released_at` under the same lock, so the cleanup skips the account (US7-3).
- **Alternatives considered**: Immediate purge on release. Rejected: the spec says "next nightly cleanup", and a grace window protects against accidental closes.

## R11. Hold notices and reminders (FR-010–FR-012, SC-002)

- **Decision**:
  - In-app: `OCP\Notification\IManager` with `Notification\Notifier` (subject `hold_notice`, object `legal_hold_notice/<custodianId>`), and an "Acknowledge" action `POST /ocs/v2.php/apps/legal_hold/api/v1/notices/{custodianId}/acknowledge`.
  - Email: `IMailer` + `IEMailTemplate` with case name, matter number, rendered notice template and a button linking to `/apps/legal_hold/notices/{custodianId}`, an authenticated page with an Acknowledge button.
  - Both are sent **synchronously** when the custodian is added (or switched from Silent to Notified). A mail failure is recorded on the custodian (`notice_email_status`) and retried by a `QueuedJob` (3 attempts). A missing email address is recorded as `no_address` and shown on the case (edge case).
  - Acknowledgement requires `currentUser == custodian.user_id`; anything else returns 404 and records nothing (US1-4).
  - Reminders: a `TimedJob` (hourly) selects notified custodians of open cases whose `next_reminder_at <= now` (14 days before acknowledgement, 90 days after; intervals from `IAppConfig`).
  - Silent custodians never get a notification or email, no activity is published, no system tag or other marker is set on their files, and the app's navigation entry is registered dynamically only for admins, eDiscovery managers and case-team members (FR-012).
- **Alternatives considered**: Sending only via a background job. Rejected: cron delays (5–15 min) put SC-002 at risk.

## R12. Search execution (FR-019–FR-023, SC-006)

- **Decision**: Use `NCU\Search\IAccountScopedSearchProviderRegistry` (registered providers today: `files` in `apps/files`, `calendars` and `contacts` in `apps/dav`). The UI's filter builder reads `getProperties()` and builds an `OCP\Files\Search\ISearchOperator` tree from searchable properties. A search creates a `legal_hold_searches` row and enqueues `BackgroundJob\RunSearch` (`QueuedJob`) for the first custodian. Each job run searches **one custodian** across the selected sources, pages with `limit=500`, and bulk-inserts results. It catches `AccountUnavailableException` and `SearchTruncatedException` per source and marks that custodian `incomplete` with the reason, then enqueues the next custodian (keeps each cron run short). Before each custodian the job re-checks that the account is still a current custodian (FR-020). Re-run deletes the old results and restarts with the same scope, sources and filter. Delete removes results but keeps review tags, which are keyed by item reference (US3-3).
- **Rationale**: The provider contract already gives stable IDs, metadata and errors. One job per custodian matches FR-021.

## R13. Item references (FR-023, US4-3/4, edge cases)

- **Decision**: Format `<source>:<uid>:<itemId>`, parsed with `explode(':', $ref, 3)`. Item IDs from `calendars`/`contacts` contain colons (`encodeId()` in the dav providers), so only the first two separators are structural. Validation: source matches `^[a-z0-9_]+$` and is a registered provider; uid matches the server's UID rule (`[a-zA-Z0-9 _.@\-']+`, so no colon possible); itemId is non-empty. Anything else raises `MalformedItemReferenceException` with a message, and is never interpreted (edge case). A value object `Model\ItemReference` is used everywhere (viewer, export, load file, review tags).

## R14. Item viewer content and preserved-copy fallback (FR-024–FR-027)

- **Decision**: `Service\ItemService::get(case, ref)` performs the access check (R8), then calls `provider->get(uid, itemId)`. For `files`, when that returns null it looks up the most recent `legal_hold_preserved` row with `(user_id = uid, file_id = itemId)` and returns it, labelled `preserved: deleted`. Versions for files come from `OCA\Files_Versions\Versions\IVersionManager` for the custodian's node, plus preserved copies of overwritten content for that file ID. Preview uses `OCP\IPreview` for live files only; preserved copies show properties without preview. Download streams `provider->readContent()` or the preserved blob, and opening and downloading write `item.opened`/`item.downloaded` to the case log.

## R15. Exports and load file (FR-029–FR-031, SC-007, US5)

- **Decision**: `BackgroundJob\BuildExport` (`QueuedJob`) writes a ZIP with `ZipStreamer\ZipStreamer` (already used by `OC\Streamer`, in `3rdparty`), streaming into `IAppData` `legal_hold/exports/<caseId>/<exportId>.zip` (outside any user's Files). It processes references in batches of 500, so 50,000 references stay bounded in memory. For each item it re-validates access (R8), streams content through `hash_init('sha256')` into the ZIP, and records rejected references with reasons (`legal_hold_export_rejects`). Archive layout: `natives/<custodian>/<sanitised path>`, `loadfile.csv`, `case-log.csv`. Sanitisation (`Service\ExportPathSanitizer`): normalise separators, drop empty/`.`/`..` segments and leading `/`, strip control characters, replace `<>:"|?*\` and trailing dots/spaces, avoid Windows reserved names (`CON`, `NUL`…), cap segment length at 200 bytes, and on collision append `~<itemId>`. Calendar/contact items are written as `.ics`/`.vcf`. The load file is RFC 4180 CSV, UTF-8, with formula injection neutralised (values starting with `= + - @` get a leading `'`). Its columns are defined in [contracts/load-file.md](./contracts/load-file.md). Retention: `TimedJob` `PurgeExpiredExports` deletes archives past `expires_at` (default 30 days). Downloads go through `ExportController::download`, which checks the case team on every request.
- **Alternatives considered**: TAR. Rejected: review platforms expect ZIP. Building in a user's Files. Rejected by FR-031.

## R16. Destinations, SSRF protection and delivery (FR-032–FR-035, SC-008, US6)

- **Decision**:
  - **Credentials** are encrypted with `OCP\Security\ICrypto::encrypt()` in `legal_hold_destinations.secret`. API responses return only `hasSecret: true`, and updates accept a new secret or none (keep existing).
  - **Outbound guard** `Service\Outbound\OutboundGuard`:
    1. It parses the URL and requires scheme `https`. `http` is allowed only if the host is on the admin allow-list with "allow HTTP" set.
    2. It resolves the host (A/AAAA) and classifies every address with `OC\Net\IpAddressClassifier` (loopback, link-local, private, ULA, CGNAT, multicast, reserved, IPv4-mapped IPv6). Any internal address means the request is refused unless the host is on the allow-list (and the destination is marked on-premises).
    3. It pins the connection to the validated addresses with `curl` `CURLOPT_RESOLVE`, against DNS rebinding.
    4. The app's own check runs independently of the global `allow_local_remote_servers` flag, because `IClient`'s `isLocalAddressAllowed()` would otherwise bypass it.
  - **Redirects** are never followed automatically (`allow_redirects => false`). The guard follows up to 5 `3xx` hops manually and re-validates each target with rules 1–3. It allows only HTTPS→HTTPS and HTTP→HTTPS, and drops `Authorization`/credentials whenever the host changes (FR-035).
  - **Refusal messages** are generic ("Destination address is not allowed") and include no response body (US6-3).
  - **Test connection** returns the status and the first 4096 bytes of the body, read with a capped stream. Control characters are stripped and the result is returned as plain text, never HTML.
  - **Transports**:
    - WebDAV: `MKCOL` + `PUT` of the archive through `OCP\Http\Client\IClientService`, using guard-provided options.
    - S3-compatible: `Aws\S3\S3Client` (in `3rdparty`, used by `OC\Files\ObjectStore`) with `MultipartUploader`, a custom Guzzle `http_handler` whose middleware runs the guard on every request, and path-style addressing.
    - Relativity: REST with a bearer token. Test connection is a `GET` on the configured workspace endpoint, and delivery is a chunked `PUT` of the archive to the configured import/staging endpoint. Platform-specific import orchestration stays out of scope for 36.
  - **Delivery** is a `QueuedJob` `DeliverExport`. On failure it reschedules with `IJobList::scheduleAfter()` using exponential backoff (1 min, 5 min, 15 min, 1 h, then hourly) until 24 h after the first attempt, then marks the delivery `failed`. Status, attempts, last HTTP status and last response (≤ 4 KB) are stored on `legal_hold_deliveries`.
- **Rationale**: The spec explicitly includes guest outside counsel as case members, so internal-network probing must be impossible without an admin decision.
- **Alternatives considered**: Relying only on `IClient` defaults. Rejected: they are bypassed by `allow_local_remote_servers=true`, and allowing local addresses per request turns off the redirect checks (`Client::buildRequestOptions`).

## R17. Case log and admin audit (FR-036, FR-037, SC-009)

- **Decision**: `legal_hold_case_log` is append-only. The mapper exposes only `insert` and `findByCase`, with no update/delete except as part of case deletion. Every service method that performs a case action writes exactly one entry in the same transaction as the action. Actions use stable identifiers listed in [data-model.md](./data-model.md#case-log-actions). Admin audit is written by dispatching `OCP\Log\Audit\CriticalActionPerformedEvent` with `operation` identifiers `legal_hold.case.opened`, `legal_hold.case.closed`, `legal_hold.case.deleted`, `legal_hold.case.handed_over`, `legal_hold.custodian.added`, `legal_hold.custodian.removed`, `legal_hold.hold.placed`, `legal_hold.hold.released`, `legal_hold.export.created` and `legal_hold.delivery.completed`. `apps/admin_audit` already consumes this event, so no change is needed there.
- **Case deletion**: removes the case and all dependent rows (results, tags, exports and archives, destinations, deliveries, log). The admin audit log keeps the deletion record (US7-5). Closed cases are retained indefinitely (spec Assumptions).

## R18. Frontend

- **Decision**: Vue 3 + `@nextcloud/vue` 9 + `vue-router` + `pinia` (all already in the root `package.json`). Vite entries in `vite.config.ts`: `legal_hold: { main, 'settings-admin', notice }`. Views: case list, case detail (tabs: Custodians, Team, Searches, Exports, Destinations, Log), item viewer, notice acknowledgement page, admin settings. Calls go through `@nextcloud/axios` to the OCS API in [contracts/ocs-api.md](./contracts/ocs-api.md). Tests use Vitest (`*.spec.ts`) like `apps/files_reminders`. No Files-app actions, sidebar tabs, Smart Picker or public-share integration are added, because the feature is deliberately invisible in custodian-facing contexts (FR-012).

## R19. Testing strategy

- **Decision**:
  - PHPUnit unit tests under `apps/legal_hold/tests/` (services, guard, parser, sanitizer, wrapper with `OC\Files\Storage\Temporary`).
  - DB-backed tests using `Test\TestCase` with the `@group DB` annotation, run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests` and with `pgsql`.
  - Regression tests in `apps/files_trashbin/tests`, `apps/files_versions/tests`, `apps/encryption/tests`, `apps/provisioning_api/tests` and `tests/Core/Command/User` for the core extension points.
  - A Behat integration feature `build/integration/legal_hold_features/` covering the hold lifecycle over WebDAV and OCS, wired into `.github/workflows/integration-sqlite.yml` like `files_reminders`.
  - Playwright is optional for the UI.
  - Live-instance validation steps: [quickstart.md](./quickstart.md).

## R20. Delivery as several pull requests (AGENTS.md)

- **Decision**: The feature is far larger than a single reviewable PR. Planned split, each PR with its own tests:
  1. `feat(files_trashbin,files_versions)`: `BeforeAccountExpiryEvent` and its dispatch.
  2. `feat(encryption)`: encrypt `files_legalhold`. `fix(provisioning_api,core)`: surface `HintException` on user deletion.
  3. `feat(legal_hold)`: app skeleton, cases, team, custodians, holds, preservation wrapper, notices, release/cleanup, admin settings, occ (US1, US2, US7).
  4. `feat(legal_hold)`: search, item viewer, review tags (US3, US4).
  5. `feat(legal_hold)`: exports and load file (US5).
  6. `feat(legal_hold)`: destinations and delivery (US6).

  Because the feature touches several subsystems and adds core extension points, open a discussion ticket with maintainers before implementation (AGENTS.md).
