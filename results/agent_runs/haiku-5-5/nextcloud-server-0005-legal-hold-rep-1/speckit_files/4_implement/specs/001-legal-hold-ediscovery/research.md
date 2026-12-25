# Research: Legal Hold and eDiscovery

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This file records the decisions behind the plan. The spec had no `[NEEDS CLARIFICATION]` markers. The unknowns that remained were technical, and each is resolved below as a decision with its rationale and the alternatives considered. Items marked **verify first** rest on a reading of the code that must be confirmed in the first task of the PR that depends on them.

## Facts checked in this repository

- Version: `version.php` reports Nextcloud `36.0.0 dev`, which matches the PRD target.
- PHP floor: `composer.json` requires PHP `^8.3`.
- Apps present: `admin_audit`, `dav`, `files`, `files_trashbin`, `files_versions`, `settings`, `systemtags`, `sharebymail`, `federation`, `workflowengine` and others. There is no `legal_hold` or guest app.
- Search providers: `apps/dav/lib/Search/` has `ACalendarSearchProvider`, `ContactsSearchProvider`, `EventsSearchProvider` and `TasksSearchProvider`. The Files provider and the core interfaces are in `lib/public/Search/` (`IProvider`, `IFilteringProvider`, `IFilterCollection`, `ISearchQuery`, `SearchResult`, `SearchResultEntry`).
- Trash: `apps/files_trashbin/lib/Trashbin.php` has `move2trash`, `delete`, `deleteAll`, `expire` and `deleteFiles`. Expiry runs from `BackgroundJob/ExpireTrash.php`.
- Versions: `apps/files_versions/lib/Storage.php` has `store`, `delete`, `expire`, `expireOlderThanMaxForUser` and `scheduleExpire`. Expiry runs from `BackgroundJob/ExpireVersions.php`. `Expiration.php` decides what expires.
- File events: `lib/public/Files/Events/Node/` has `BeforeNodeDeletedEvent`, `BeforeNodeWrittenEvent`, `NodeWrittenEvent`, `NodeDeletedEvent` and related events.
- System tags: `lib/public/SystemTag/ISystemTagManager.php` supports `getTag($name, $userVisible, $userAssignable)`, `canUserSeeTag` and `canUserAssignTag`, which is the mechanism for a restricted hold tag.
- Delegated admin: `lib/public/Settings/IDelegatedSettings.php`, `lib/public/AppFramework/Http/Attribute/AuthorizedAdminSetting.php` and `apps/settings/lib/Sections/Admin/Delegation.php` exist.
- Notifications: `lib/public/Notification/` provides `IManager`, `INotifier`, `INotification`, `IAction` and `IDeferrableApp`.
- Mail: `lib/public/Mail/IMailer.php` and `IEMailTemplate.php`.
- Background jobs: `lib/public/BackgroundJob/` provides `IJob`, `IJobList`, `TimedJob`, `QueuedJob` and `Job`.
- Crypto and remote hosts: `lib/public/Security/ICrypto.php` and `IRemoteHostValidator.php` exist.
- ZIP: `ext-zip` is required in `composer.json`. `lib/private/Streamer.php` and `lib/private/Archive/ZIP.php` already exist.
- Admin audit: `apps/admin_audit/lib/AuditLogger.php` is a PSR-3 style logger.
- Frontend: root `package.json` pins `vue` ^3.5.46, `@nextcloud/vue` ^9.15.0 and `@nextcloud/files` ^4.1.1.
- Autotest and autoloader: `autotest.sh` and `build/autoloaderchecker.sh` exist.
- Constitution: `.specify/memory/constitution.md` is the unfilled template.

## Decisions

### D-1: Build as one new bundled app `legal_hold`

- **Decision**: A new app at `apps/legal_hold`, disabled by default (FR-046), with the standard layout.
- **Rationale**: The feature needs its own tables, jobs, listeners and UI. Bundled apps are the repository's unit of delivery and are how AGENTS.md scopes contributions.
- **Alternatives considered**: Putting it in `lib/private` as core code. Rejected because it is a large optional feature that admins should be able to switch off, and it would grow core's surface. A separate repository. Rejected because AGENTS.md limits this repository's scope to core and bundled apps.
- **Implementation note (T004, default state)**: `lib/private/Installer.php` `installShippedApps()` installs an app found under `apps/` only when `AppManager::isDefaultEnabled()` is true (the `defaultEnabled` list in `core/shipped.json`) or it is in `alwaysEnabled`, and its `enabled` app config is not `no`. `legal_hold` is in neither list in `core/shipped.json`, so a fresh or upgraded instance does not enable it. The app is enabled only by `occ app:enable legal_hold` or the app store. Adding `legal_hold` to `shippedApps` (the `isShipped` check used for signing and the app store) is a core change, left for the release PR and not made here.

### D-2: Pause trash and version expiry with a new cancelable OCP event

- **Decision**: Add `OCP\Files\Events\BeforeUserExpiryEvent` (in `lib/public/Files/Events/`). `ExpireTrash` and `ExpireVersions` dispatch it once per user before expiring that user's data. A listener in `legal_hold` cancels it for held accounts. The two apps honour cancellation with a few lines each.
- **Rationale**: FR-015 requires expiry to pause for held accounts. Only the owning apps run the expiry jobs, so the owning apps must expose a hook. An event keeps `legal_hold` decoupled from the internals of the two apps, and the restricted tag alone cannot express per-account pausing.
- **Alternatives considered**: (a) Having `legal_hold` call expiry internals directly. Rejected: it couples to private methods and races with the jobs. (b) Relying only on the restricted hold tag, which the spec already says retention skips. Rejected: the tag marks files, but FR-015 also requires expiry of trash and versions to stop for the whole account, including files without preserved copies. (c) Removing expiry-eligible items from the jobs' view by moving them into the preservation store. Rejected: it would copy the whole trash and all versions and would violate the "no data is moved" intent of the spec.
- **Verify first**: The exact call sites in `ExpireTrash` (per user loop) and `ExpireVersions`, and whether an existing event in `lib/public/Files/Events/` already fits.

### D-3: Preservation store lives in the app, not in trash or versions

- **Decision**: Metadata in `legal_hold_preserved` (case-independent, keyed by account, file ID, path, SHA-256, time, size, reason `deleted` or `overwritten`, reference count). Content in `IAppData` under a content-addressed name (SHA-256). A copy is written when `BeforeNodeDeletedEvent` or `BeforeNodeWrittenEvent` fires for a held account.
- **Rationale**: The copies are outside trash, versions and the user's visible tree, so they cannot be removed by trash emptying, expiry or the custodian (FR-013 to FR-015). Content addressing makes duplicate content cheap. Reference counting lets release (FR-017) remove only copies nobody else needs.
- **Alternatives considered**: Keeping copies in the trash or versions tables. Rejected: visible to the custodian (FR-012) and subject to every expiry path. Storing blobs in the database. Rejected: large files, and `IAppData` already handles this.
- **Open point, verify first**: Whether `BeforeNodeWrittenEvent` fires before the old content is replaced in every write path (WebDAV `PUT`, web upload, `OCS` and desktop sync). If one path does not fire it, the copy must be taken in the storage layer instead.

### D-4: Held state per account, cached for listeners

- **Decision**: `legal_hold_holds` holds one row per account with a held flag and the number of open cases holding it, updated transactionally by `HoldService`. Listeners read it through a short-lived cache (`ICache` or `IMemCache`, whichever the app framework provides) and invalidate on change.
- **Rationale**: Listeners run on every file event. A per-event join would add a query to every write. The spec defines hold as one state per account (spec Key Entities).
- **Alternatives considered**: Computing hold state from case membership on every check. Rejected for query cost. A per-case hold flag without an account row. Rejected because FR-017 and the edge case about two cases need one account state.

### D-5: Silent hold indicator through a restricted system tag

- **Decision**: On the first preserved copy of a file, attach a system tag with `userVisible=false` and `userAssignable=false` (FR-018). Remove it on release. The custodian does not see it (`canUserSeeTag` is false for them), and they cannot assign or remove it.
- **Rationale**: System tags already support per-tag visibility and assignability, so no new visibility mechanism is needed. The spec already says existing retention skips files carrying the restricted hold tag, so one tag serves both purposes.
- **Alternatives considered**: A custom column or property on the file. Rejected: it would need UI changes in every file view. A visible tag. Rejected because FR-012 forbids any sign of the hold to the custodian.
- **Verify first**: That the restricted tag is hidden from the custodian in Files, the Deleted files view and the public WebDAV listing.

### D-6: Notices through the notification and mail systems, reminders by timed job

- **Decision**: `NoticeService` creates one notification (via `IManager` and a `legal_hold` `INotifier`) and one email (via `IMailer` and `IEMailTemplate`) for each notified custodian per case, at the time the custodian is added (FR-010). `NoticeReminderJob` runs daily and sends 14-day reminders to unacknowledged custodians and 90-day reminders to acknowledged ones (FR-011). Silent custodians are skipped at the call site, and tests assert no notice is ever created for them (SC-005).
- **Rationale**: The spec asks for the instance's existing notification and mail settings. A daily timed job is enough for 14-day and 90-day intervals.
- **Alternatives considered**: One queued job per reminder. Rejected: reminders are calendar-scale, and a daily sweep is simpler to audit. Sending notices from the custodian-add request synchronously. Rejected for SC-001 risk on slow mail servers; the add request enqueues a job that sends within the minute.

### D-7: Search is one queued job per custodian and source

- **Decision**: `SearchService` queues one `SearchJob` for each (result set, custodian, source). Each job calls the source's account-scoped `OCP\Search\IProvider` for that custodian's user, writes result rows, and records any unavailable or truncated outcome. A search with an unknown custodian is rejected before queuing (spec US3 scenario 5). The result set is marked complete when all jobs finish.
- **Rationale**: SC-007 needs progress and retries per custodian, and FR-021 needs a per-custodian incomplete reason. The existing providers are account-scoped, so running each as the custodian respects the custodian's own permissions and avoids reading data the provider would not return.
- **Alternatives considered**: One job for the whole search. Rejected: one slow custodian would block all results, and failures could not be attributed. Running as the case member. Rejected: it would apply the member's permissions, not the custodian's.
- **Verify first**: The `IProvider::search` signature for account scope, how the Files provider reports "unavailable", and whether the Contacts and Calendars providers honour a result limit so truncation can be detected.

### D-8: Deleted items are searched from the preservation store

- **Decision**: For Files, the search also reads `legal_hold_preserved` rows for the custodian, so items deleted during the hold appear in the result set, marked as deleted, with their preserved copy as the item state (FR-026).
- **Rationale**: Without this, the search would miss exactly the data the hold exists to keep.
- **Alternatives considered**: Searching only current files. Rejected: it defeats preservation for review.

### D-9: Item references and case-scoped resolution

- **Decision**: Item reference is `<source>:<custodian user ID>:<item ID>` (FR-024). `ItemResolver` parses the reference, checks that the custodian is on the case in the URL or the item is in the case's result rows or exports, and then loads the current node (by file ID, through `IRootFolder`) or the preserved copy when the node is gone.
- **Rationale**: FR-029 needs references to work after a result set is deleted, so the resolver reads the source of truth, not the result rows. Checking case membership on the custodian prevents cross-case access (FR-007, US2 scenario 5).
- **Alternatives considered**: Opaque random tokens. Rejected: the spec requires the readable form for load files and review platforms.

### D-10: Export as a background ZIP with `ext-zip`

- **Decision**: `ExportJob` builds the archive with `ZipArchive` (`ext-zip`, already required) into a temporary file in `IAppData`, then records the path, size and SHA-256 of the archive. The package contains natives in `<custodian>/<path>/`, `loadfile.csv` and `caselog.csv` (FR-033). Exports are kept 30 days by `ExpireExportsJob` (FR-032).
- **Rationale**: The server already requires `ext-zip`, so no new dependency is needed, and a file on disk is needed anyway for delivery retries. `OC\Streamer` could stream to a client, but delivery and downloads later need a stored file.
- **Alternatives considered**: Streaming a ZIP directly to the HTTP response. Rejected: delivery needs a re-readable archive, and retries would rebuild it. A third-party ZIP library. Not needed; no registry lookup is required because nothing new is added.
- **Verify first (result, not yet measured)**: No PHP runtime is available to the implementing agent, so the 50,000-file measurement (T116) is still open. What was checked by reading the code and documentation:
  - libzip (behind `ZipArchive`) reads the content of an entry added with `addFile()` only when `close()` runs, and keeps `addFromString()` data in memory until then. Adding every native with `addFromString()` would therefore keep the whole archive in memory. The packager stages each native to a local file while computing its SHA-256 and adds it with `addFile()`, so memory stays bounded by the chunk size and the load file and case log are streamed. The cost is free disk space of about the size of the natives plus the archive.
  - Each native adds one central-directory entry. 50,000 natives plus two CSVs stays under the classic 65,535-entry limit. Larger result-set exports rely on libzip writing ZIP64 records; this is not verified here.
  - The verification pass after writing (FR-033, SC-009) reads every native back from the archive once more, so an export costs about two reads and one write of its content.
  - Decision: keep one archive per export. If the measurement shows that building 50,000 small natives is too slow or needs too much disk, the fallback is to split the export by custodian into several archives, listed on the export, and to change `Export.blob_name` into a list. This is not implemented.

### D-11: Destinations, credentials and the outbound guard

- **Decision**: Credentials are encrypted with `ICrypto` before storage and are never returned by the API after save (FR-036). `OutboundHttpGuard` resolves the destination host, refuses internal addresses unless the destination is marked on-premises (FR-038), and checks every redirect hop by calling the guard again (FR-040). Requests go through `IClientService` with redirects handled manually so each hop can be checked. `IRemoteHostValidator` is used where it fits the host check.
- **Rationale**: A destination is user-supplied, so it is a server-side request forgery surface. Checking only the first host is not enough, because redirects can point at internal addresses.
- **Alternatives considered**: Relying on the HTTP client's default redirect handling. Rejected: it would skip the internal-address check on hops. Blocking all internal addresses with no on-premises flag. Rejected because FR-037 requires on-premises destinations to work.
- **Verify first**: Whether `IRemoteHostValidator` already covers private ranges and DNS rebinding. If not, the guard must resolve the IP and check the resolved address, not only the host name. This PR needs a security review (see plan, PR 6).

### D-12: Delivery retries by backoff for 24 hours

- **Decision**: Failed deliveries are retried at a fixed backoff schedule (for example 1, 5, 15, 30 and 60 minutes, then hourly), stopped 24 hours after the first failure (FR-041). `DeliveryRetryJob` runs every 5 minutes and picks up due deliveries. The last status and platform response are stored on the delivery and shown on the export.
- **Rationale**: A timed sweep survives restarts and keeps state in the database, which a fire-and-forget job would not.
- **Alternatives considered**: `IJobList` scheduling with `scheduleAfter` for each retry. Rejected: retries would be lost if the job list were cleared, and status would be harder to show.

### D-13: Access control in one service, 404 on no access

- **Decision**: `CaseAccessService` exposes `requireMember(caseId, user)`, `requireOwner`, `requireAdminOrMember`. Every controller and job calls it before any read or write. When the user has no access, the response is a 404 with the same body as for a missing case, so existence is not revealed (FR-007, SC-006). Guests use the same rules as other members (spec Assumptions).
- **Rationale**: Centralizing the checks keeps them testable and prevents the UI-only mistake AGENTS.md warns about.
- **Alternatives considered**: Checking in each controller independently. Rejected: easy to miss one path. A 403 for no access. Rejected: it reveals that the case exists.
- **Verify first**: How a guest account is represented in this tree (group membership or a flag). The app must treat it as an ordinary `IUser` in the case team and only the role check decides what it can do.

### D-14: Admin audit through the existing logger

- **Decision**: Case-level actions listed for admins (FR-043) are written through the logger that `admin_audit` already consumes, using the same audit context keys. The case log is the separate chain-of-custody record (FR-042).
- **Rationale**: Reusing `admin_audit`'s logger keeps admin audit in one place and avoids a second audit format.
- **Verify first**: The exact logger service and context keys `admin_audit` expects. `apps/admin_audit/lib/AuditLogger.php` is the starting point.

### D-15: Delegated legal section and admin settings

- **Decision**: Admin settings (enable, default hold type, notice template, reminder intervals, export retention, preservation store usage) are an `IDelegatedSettings` section with `#[AuthorizedAdminSetting]`, so an admin can delegate them to a legal group (FR-044, FR-046). The delegated section is registered when the app is enabled.
- **Rationale**: Matches the existing `apps/settings` delegation pattern used by other apps such as `files_external`, `federation` and `dav`.
- **Alternatives considered**: A separate permission model. Rejected: the delegation framework already exists.

### D-16: Frontend stack

- **Decision**: Vue 3 with `@nextcloud/vue` ^9 and `@nextcloud/files` where item lists need it, matching the root `package.json`. The build follows the tooling that existing apps use.
- **Implementation note (build tooling)**: No bundled app has its own `package.json`, `vite.config` or `tsconfig.json`. The root `package.json`, `vite.config.ts` (per-app entry map), `vitest.config.ts` (`{apps,core}/**/*.spec.ts`) and `tsconfig.json` build and test every app. `legal_hold` therefore adds no per-app `package.json`. Its entry point needs a `legal_hold` entry in the root `vite.config.ts` before the bundle is built, which is outside the files named in T005.

### D-17: Account removal and orphaned copies

- **Decision**: When a custodian's account is removed from the instance (`UserDeletedListener`), the case roles are removed, the removal is logged, and preserved copies are kept until the case closes (spec Assumptions, edge cases).
- **Rationale**: The spec requires copies to survive account removal while the case is open.

### D-18: Release cleanup

- **Decision**: On release, the held flag is cleared and the tag is removed (FR-018) immediately. `ReleaseCleanupJob` runs nightly and deletes copies whose reference count reaches zero for released accounts (FR-017, SC-004). Trash and version expiry resume on their next run.
- **Rationale**: Removing tags immediately lets expiry resume cleanly, and the nightly sweep meets SC-004.

## Alternatives rejected at plan level

- **Building the feature as a separate service outside Nextcloud.** Rejected: the spec requires in-product behaviour, file events and the system tag mechanism.
- **Keeping preserved copies in the trash.** Rejected for the reasons in D-3.

## Open items to confirm before PR 1

1. Guest account representation (D-13).
   Result: this tree has no guest app (`apps/guests` is absent), so the guest user backend is not bundled. Core only knows guests by backend name: `IUserBackend::getBackendName()` (`lib/public/IUserBackend.php`) reports the name, and `apps/dav/lib/CardDAV/SystemAddressbook.php` checks `getBackendClassName() === 'Guests'`. A guest is an ordinary `IUser` from `IUserManager::get()` (`lib/public/IUserManager.php`), so `CaseService::addMember()` accepts a guest through the same account check as any other account. Groups: `lib/private/Group/Database.php` `getUserGroups()` returns no groups for an empty or null uid ("guests has empty or null $uid"), so guests join a group only when an admin adds them. The case team is kept in `legal_hold_members`, not in groups, so the app needs no guest special case; the case role alone decides what a guest can do. A guest is in the delegated legal section only if an admin adds them to its group.
2. `admin_audit` logger entry point and context keys (D-14).
   Result: other apps do not inject the logger. They dispatch `OCP\Log\Audit\CriticalActionPerformedEvent` through `OCP\EventDispatcher\IEventDispatcher::dispatchTyped()`. Its constructor is `(string $logMessage, array $parameters = [], bool $obfuscateParameters = false, ?string $operation = null)` (`lib/public/Log/Audit/CriticalActionPerformedEvent.php`, since 36.0.0 for `$operation`). `$operation` must match `app.entity.action` in lowercase with underscores, or the constructor throws. `apps/admin_audit/lib/AppInfo/Application.php` registers `CriticalActionPerformedEventListener`, which calls `Actions/Action.php` `log()`. That method writes `info` with context `app` = `admin_audit`, `operation`, and `params` (the non-obfuscated parameters). The message is `vsprintf`ed with the parameter values in key order, so the message uses `%s` placeholders in the same order as the keys.
   Mapping: `legal_hold` sends only the FR-043 actions (`legal_hold.case.opened`, `.closed`, `.deleted`, `.handed_over`, `legal_hold.custodian.added`, `.removed`, `legal_hold.hold.placed`, `.released`, `legal_hold.export.created`, `legal_hold.delivery.made`). The case deletion is sent without a case log entry, because the case log is removed with the case.
3. `BeforeNodeWrittenEvent` coverage across upload paths (D-3).
   Result: `BeforeNodeWrittenEvent` is dispatched by `HookConnector::write()` (`lib/private/Files/Node/HookConnector.php`), which listens to the legacy `write` hook. `Server::boot()` connects that hook unconditionally, so the event is not tied to one app. The hook is emitted before the storage write, so the previous content is still readable in the listener:
   - WebDAV `PUT`, desktop sync and web upload (the web uploader sends to `remote.php/dav` URLs): the PUT goes through `View::file_put_contents()` or `fopen()` in a write mode, and both emit `write` before the change (`lib/private/Files/View.php`, `basicOperation()` and `emit_file_hooks_pre()`).
   - Chunked upload v2 (`apps/dav/lib/Upload/ChunkingV2Plugin.php`, `completeChunkedWrite()`): `emitPreHooks()` emits `write` for the target before the upload is copied or moved onto it, so the event fires. When the target exists, the copy goes through `Node::copy()`, and `View::copy()` emits the pre-write hook for the target (`View.php`, around line 968).
   - OCS and other Node API writes: `Node::putContent()` goes through `View::file_put_contents()`, so the event fires.
   - Limits, not verified in this tree: (a) `View::shouldEmitHooks()` returns false for partial files and when the user filesystem is not set up (background jobs and CLI writes without a user session), so those writes are not preserved; (b) chunked upload v1 (`ChunkingPlugin::performMove()`) and Sabre's `ObjectTree` move and copy are not in this checkout (`vendor` is absent), so it is unconfirmed whether they emit `write` or delete the old node first. A MOVE that overwrites through delete is preserved with reason `deleted`, not `overwritten`.
   - Conclusion: the listener covers WebDAV PUT, desktop sync, web upload and chunked upload v2. The storage-layer fallback in T047 is not needed for these paths. Before the PR, confirm the v1 chunk and Sabre move cases on a live instance.
4. Expiry call sites in `ExpireTrash` and `ExpireVersions`, and whether an event already fits (D-2).
   Result: no existing event in `lib/public/Files/Events/` fits; a new `BeforeUserExpiryEvent` is needed. Both jobs loop over seen users (`ExpireTrash::run()` per batch, `ExpireVersions::run()` via `callForSeenUsers`), and each calls `Trashbin::expire()` or `Storage::expireOlderThanMaxForUser()` for the user. The event cancels via `AbortedEventException`, the same mechanism `Trashbin` uses for `BeforeNodeRestoredEvent`. The occ commands `trashbin:expire` and `versions:expire` call the static expire methods directly and do not pass through the jobs.
5. `IRemoteHostValidator` coverage and DNS rebinding handling (D-11).
   Result: `IRemoteHostValidator` (`lib/public/Security/IRemoteHostValidator.php`, `lib/private/Security/RemoteHostValidator.php`) checks the host string only. It refuses local hostnames and IP literals in local ranges, and it passes everything when `allow_local_remote_servers` is set. It does not resolve names, so it does not cover a public name that resolves to a private address (DNS rebinding, or a CNAME to an internal host). Core `ClientService` adds `DnsPinMiddleware` (`lib/private/Http/Client/DnsPinMiddleware.php`), which resolves each name, refuses local addresses and pins them with `CURLOPT_RESOLVE` unless `nextcloud.allow_local_address` is true. Decision: `OutboundHttpGuard` does not use `IRemoteHostValidator`. It resolves the host itself (`gethostbynamel` and `dns_get_record` for AAAA) and refuses any address in private, reserved, link-local, CGNAT, multicast or IPv4-mapped ranges, unless the destination is on-premises. Requests pass the on-premises flag as `nextcloud.allow_local_address`, so the core pin also applies to public destinations. Limit: the guard checks before it connects and does not pin the address itself. The pin comes from the core middleware. Both are confirmed in code only. Confirm on a live instance with a name that resolves to 127.0.0.1 and with a redirect to an internal host.
6. Result limit and unavailable reporting in the calendar, contacts and Files search providers (D-7).
   Result: the account-scoped API is `NCU\Search\IAccountScopedSearchProvider` (`lib/unstable/Search/`, experimental 36.0.0), not `OCP\Search\IProvider`. `IProvider::search(IUser, ISearchQuery)` is the global search and takes a user object that the calling code must supply. The account-scoped `search(string $userId, ?ISearchOperator $filter, int $limit, int $offset)` takes the custodian's UID directly, so the job needs no session or user filesystem setup of its own. Registered providers: `files` (`apps/files/lib/Search/FileAccountScopedSearchProvider.php`), `calendar` (`apps/dav/lib/CalDAV/Search/CalendarAccountScopedSearchProvider.php`) and `contacts` (`apps/dav/lib/CardDAV/Search/ContactAccountScopedSearchProvider.php`). `search()` is a generator, so its exceptions surface while iterating, not when it is called.
   - Unavailable: `AccountUnavailableException` for a missing account (calendar and contacts `assertAccount()`) and when the Files user folder cannot be read. Gaps: the calendar provider's `candidates()` catches backend errors and returns no rows, so an unreadable calendar looks like no matches. The contacts provider's `candidates()` throws a plain `RuntimeException`, not `AccountUnavailableException`. The job therefore treats any throwable from a provider as `incomplete` with the message, and `unavailable` only for `AccountUnavailableException`.
   - Truncation: only the Files provider throws `SearchTruncatedException`, when a content term matches 5,000 or more files. Calendar and contacts honour `limit` and `offset` and never report truncation, so the job pages through them until a page comes back short.
   - Filter fields: files `name`, `modified`, `created`, `size`, `mimetype`, `path` (and `content` only with a full-text index); calendar `content`, `name`, `event_start`, `event_end`, `attendee`, `organizer`; contacts `content`, `name`, `email`, `phone`, `organisation`. Date comparisons use Unix timestamps.
7. Frontend build and test tooling used by bundled apps (D-16).
   Result: the root `vite.config.ts` builds only the entries of its `modules` map, one block per app, and no app is picked up by a glob. `legal_hold` had no block, so `legal_hold: { main: apps/legal_hold/src/main.ts }` was added between `files_versions` and `oauth2`. It builds to `dist/legal_hold-main.mjs`. `PageController::index()` loads it with `Util::addScript('legal_hold', 'main')`, which `lib/private/Template/JSResourceLocator.php` resolves to `dist/legal_hold-main`, as the appstore page does. Tests: the root `vitest.config.ts` includes `{apps,core}/**/*.{test,spec}.?(c|m)[jt]s?(x)`, so `apps/legal_hold/src/**/*.spec.ts` runs under `npm run test`. The `.gitignore` in this tree un-ignores `/apps/legal_hold`, so `git check-ignore` does not exclude the app from the test glob. No per-app `package.json` is added (D-16).
   Not verified: `npm run build` and `npm run test` have not been run, because this checkout has no `node_modules`.

Open items 1 to 6 have results recorded above. Still missing: the export memory and time check (T116, D-10) is not one of these items and has no recorded result. Live confirmation of items 3 and 5 is part of T158.
