# Phase 0 Research: Legal Hold and eDiscovery

**Feature**: `001-legal-hold-ediscovery` | **Date**: 2026-12-26

Every decision below was made against the code in this checkout (Nextcloud 36 dev, `version.php` = 36.0.0.3). Paths are relative to the repository root. Nobody was available for questions, so open choices were decided here and are marked **Decided without confirmation** where a maintainer or the PRD author should look again.

Two things could not be inspected and are called out where they matter: the `3rdparty/` submodule is not checked out in this worktree (library versions were inferred from `use` statements in `lib/`), and the PRD itself is not in the repository (only the specification derived from it).

---

## R1. Where the feature lives

**Decision**: A new bundled app `apps/legal_hold` (namespace `OCA\LegalHold`, app ID `legal_hold`), type `filesystem`, listed in `core/shipped.json` under `shippedApps` but not under `defaultEnabled`.

**Rationale**: The spec fixes the URL prefix `/apps/legal_hold/…` (FR-043) and requires the feature to ship disabled (FR-071). Bundled features with their own tables, jobs, commands and settings are apps in this repository (`apps/webhook_listeners`, `apps/files_reminders`). The `filesystem` type makes the app load for WebDAV, cron and `occ`, which the storage wrapper (R3) needs.

**Registration points a new bundled app must touch** (found by tracing `webhook_listeners`): `core/shipped.json`, `.gitignore` (`!/apps/legal_hold`), `psalm.xml`, `REUSE.toml`, `.github/CODEOWNERS`, `.tx/config`, root `openapi.json`, `vite.config.ts` (entry points), and the app's own `composer/` autoloader checked by `build/autoloaderchecker.sh`.

**Alternatives considered**: Implementing in `lib/private` (rejected: no other feature of this kind lives in core, and it could not ship disabled). A separate repository (rejected: the request is to build it in this repository, and it needs two small hooks in `files_trashbin` and `files_versions`).

---

## R2. Search sources

**Decision**: Use the experimental account-scoped search API that already exists: `NCU\Search\IAccountScopedSearchProviderRegistry` with the registered providers `files` (`apps/files/lib/Search/FileAccountScopedSearchProvider.php`), `calendar` and `contacts` (`apps/dav/lib/CalDAV/Search/…`, `apps/dav/lib/CardDAV/Search/…`). No change to these providers.

**Rationale**: The spec's assumption "the account-scoped search sources … already present in the server are reused as they are" refers to exactly this API. It offers what the feature needs: `getProperties()` for the filter builder, `search($userId, ?ISearchOperator, $limit, $offset)` with a stable order for paging, `get($userId, $id)` returning null when the item "no longer exists or is not visible to the account", and `readContent()`. `AccountUnavailableException` and `SearchTruncatedException` map directly to the *incomplete* state of FR-039.

**Consequences found in the code**:

- The provider IDs are `files`, `calendar`, `contacts` (singular `calendar`). The UI labels them "Files", "Calendars", "Contacts".
- **The providers perform no authorisation of the caller.** They answer for any user ID they are given. All access control is the app's job (R6).
- The `files` provider searches the whole user folder, including received shares, group folders and external storage. FR-041 is met by comparing each result's storage with the custodian's home storage.
- Calendar and contact item IDs contain a colon (`rawurlencode($calendarUri) . ':' . $uid`). See R5.
- The `files` provider only finds live files. Deleted files are resolved by the app itself (R3, R6).
- The interface is `@experimental 36.0.0` in `lib/unstable`. A bundled app released with the same server version can depend on it; the app's `info.xml` pins `min-version` and `max-version` to 36.

**Alternatives considered**: Unified search `OCP\Search\IProvider` (rejected: results are display entries without stable IDs or content access). Own queries on the file cache and DAV tables (rejected: duplicates what the providers do).

---

## R3. How preservation works

**Decision**: A storage wrapper `OCA\LegalHold\Storage\PreservationWrapper` on every home storage (`OCP\Files\IHomeStorage`), registered through `BeforeFileSystemSetupEvent::addStorageWrapper()` with a priority that places it **inside** the trash bin wrapper and the encryption wrapper (nearer to the real storage). While the storage's owner is held, the wrapper turns every operation that would destroy content into one that keeps it, in a directory `files_legalhold/` next to `files/`, `files_trashbin/` and `files_versions/` in the same home storage:

| Operation reaching the storage | What the wrapper does while the owner is held |
|---|---|
| `unlink` / `rmdir` anywhere under `files/`, `files_trashbin/`, `files_versions/` | Renames the file or folder into `files_legalhold/` instead of deleting it. No bytes are copied. |
| Write to an existing file under `files/` (`fopen` in a writing mode, `file_put_contents`, `writeStream`, `touch` excluded) | Copies the current content into `files_legalhold/` first, unless the versions app has already stored that exact state (R3.3). |
| `rename`, `copy`, `moveFromStorage`, `copyFromStorage` whose target already exists | Preserves the target as for a write, then lets the operation continue. |
| Anything that writes, renames or deletes under `files_legalhold/` | Refused, except the wrapper's own moves and the purge job (FR-023 "not changeable"). |

Everything else passes through untouched, as does every operation on accounts that are not held.

**Rationale**:

1. *It covers every path with one mechanism* (FR-020). Deleting through web, WebDAV, sync clients, `occ`, share recipients, ownership transfer, trash emptying, single trash deletes, the trash and version expiry jobs and quota-driven cleanup all end in `unlink`/`rmdir` or an overwrite on the home storage. Node events do not: `Trashbin::delete()`, `Trashbin::deleteAll()`, `Trashbin::expire()` and `Storage::expire()` in `files_versions` delete through views and legacy hooks, not through `BeforeNodeDeletedEvent`.
2. *An ordinary delete costs nothing extra and looks the same to the custodian.* With the trash bin enabled, a delete is a rename from `files/` to `files_trashbin/` inside the same storage. The wrapper lets it pass; the file is in the custodian's *Deleted files* exactly as for an unheld account (FR-017, FR-035). Only when it would leave the trash does the wrapper keep it. The wrapper must sit inside the trash wrapper for this: outside it, deleted files would never reach *Deleted files*, which a silent-hold custodian would notice.
3. *File IDs survive.* A rename within one storage keeps the file cache row (the trash bin relies on the same thing via `IUpdater::renameFromStorage()`). `files:jdoe:48211` therefore still identifies the file when it is in the trash or in `files_legalhold/`, which is what FR-045/FR-046 need.
4. *Folders are one operation* ("deleting a folder preserves every file in it"), atomic, and cannot fail for lack of space.
5. *Quota and visibility come for free.* The quota wrapper in `lib/private/Files/SetupManager.php` counts `'root' => 'files'` only, and no user-facing view or DAV collection is rooted above `files/`, `files_trashbin/` or `files_versions/` (FR-024).
6. *A file leaving the storage is preserved* (FR-021): a move to another storage is a copy followed by `unlink` on the source.
7. *Failure blocks the operation* (FR-022): if the rename or copy into `files_legalhold/` fails, the wrapper returns failure for the original operation and raises the alert.

The wrapper updates the file cache with `getUpdater()->renameFromStorage()` so that folder sizes of `files/` and `files_trashbin/` shrink as they would after a real delete; otherwise the custodian's storage usage would differ from an unheld account's.

**Alternatives considered**:

- *Copy to app data on `BeforeNodeDeletedEvent` / `BeforeNodeWrittenEvent`*: misses trash purge and expiry, copies every byte synchronously (slow deletes are themselves a tell for a silent hold), and loses the file ID.
- *Wrapper outside the trash wrapper*: breaks *Deleted files* for the custodian (see 2).
- *Only block trash/version deletion, keep everything in trash and versions*: emptying *Deleted files* would then appear not to work, which discloses the hold, and files that bypass the trash (too large, trash disabled, `shouldMoveToTrash` vetoed) would be lost.

### R3.1 Pausing trash and version expiry (FR-019, FR-025)

**Decision**: Add one small veto event to each of the two apps and listen to it:

- `OCA\Files_Trashbin\Events\BeforeTrashExpiredEvent` (user), dispatched in `Trashbin::expire()` before the age-based `deleteExpiredFiles()` step.
- `OCA\Files_Versions\Events\BeforeVersionsExpiredEvent` (user), dispatched in `Storage::expireOlderThanMaxForUser()` and before the interval-based part of `Storage::expire()`.

Both carry a `skip()` method. `legal_hold` skips for held accounts. The space-driven parts (`Trashbin::deleteFiles()` when `availableSpace <= 0`, the quota branch of `Storage::expire()`) are not skipped: items leave the custodian's trash and version history as usual and the wrapper keeps them, as the *Space runs out* edge case requires. Expiry "resumes on the next run" simply because the listener stops skipping once the account is no longer held.

**Rationale**: Neither app has an extension point for this today. The wrapper alone would already prevent loss, so the events are an optimisation of *where* content is kept, required by the wording of FR-019. They are generic (any app may veto expiry) and follow the existing `MoveToTrashEvent` / `CreateVersionEvent` pattern.

**Alternatives considered**: Not pausing at all (rejected: contradicts FR-019 and US2 scenario 6). Unregistering the expiry jobs per user (not possible; the jobs iterate all users).

### R3.2 Knowing who is held, immediately and cheaply (FR-016)

**Decision**: The database is the only source of truth. `HoldRegistry::isHeld($uid)` runs one indexed query, `SELECT 1 FROM legal_hold_custodians WHERE user_id = ? AND released_at IS NULL LIMIT 1`, at the moment of each destructive operation (not when the storage is mounted). A positive answer is memoised for the rest of the PHP process; a negative answer is never cached.

**Rationale**: The PRD's 15-minute refresh per process was rejected by the spec. A hold must apply to "every file operation that starts after the custodian was added, on every server". Any cache of negative answers (local APCu, or Redis with invalidation) has a window or a race between invalidation and a concurrent read. Checking at operation time rather than at mount time also covers long-running processes (`occ`, cron, large uploads). Memoising positives is safe in both directions that matter: a release must not stop preservation for a still-held account (it cannot, negatives are always re-read), and a stale positive only preserves slightly more than needed until the process ends. The cost is one primary-index lookup per delete or overwrite on a home storage, against the dozens of queries such an operation already makes. Trash moves and reads cost nothing.

Adding a custodian writes the custodian row in a committed transaction before the API call returns, so "confirmed" always means "enforced".

**Alternatives considered**: Distributed cache with a version counter (rejected: only immediate where a shared cache is configured, and still racy). A flag in user preferences (same query cost, second source of truth).

### R3.3 Overwrites and the versions app

**Decision**: Before an overwrite of `files/<path>`, the wrapper checks whether `files_versions/<path>.v<mtime>` exists in the same storage. If it does, the previous content is already kept by the versions app and is protected by the `unlink` rule; no second copy is made. Otherwise the wrapper copies the current content to `files_legalhold/`.

**Rationale**: Uploads normally arrive as a rename of a `.part` file onto the target; the previous content cannot be moved away without losing the live file's ID (shares, links), so it must be copied. `files_versions` already makes that copy in `FileEventsListener::write_hook()` before the storage is written, but not always (app disabled, `CreateVersionEvent::disableVersions()`, not enough space). Checking for the version file keeps the guarantee of FR-018 without doubling the storage cost of every edit for the lifetime of a hold. **Decided without confirmation**: this couples the wrapper to the legacy version naming scheme; it is covered by an integration test that fails if the scheme changes.

### R3.4 Recording preserved copies and checksums (FR-023)

**Decision**: The wrapper writes one `legal_hold_preserved` row synchronously for each preservation event (a file, or the root of a moved folder). A queued job then adds one row per file inside a preserved folder and computes the SHA-256 of rows that lack one.

**Rationale**: Hashing gigabytes inside a custodian's delete request would make deletes slow and conspicuous. Retrieval never depends on the job: files are found by file ID or by the synchronous row. Copies are immutable, so a hash computed minutes later describes the same bytes.

### R3.5 Server-side encryption

**Decision**: The feature cannot be enabled, and no custodian can be added, while server-side encryption is enabled. A setup check and the enable switch say so. **Decided without confirmation**.

**Rationale**: `OC\Files\Storage\Wrapper\Encryption::unlink()` deletes the file's keys before the storage beneath it is called, and paths outside `files`, `files_versions`, `files_trashbin` are not handled by the encryption key storage. A wrapper inside the encryption wrapper would keep undecryptable ciphertext; a wrapper outside it cannot also be inside the trash wrapper (priorities 1 and 2 leave no room). With per-user keys the case team could not read custodians' files in background jobs at all. Refusing is the fail-closed choice; supporting master-key encryption is follow-up work that needs a change to the encryption wrapper.

### R3.6 Release and purge (FR-025)

**Decision**: A nightly `TimedJob` (`PurgePreservedJob`, time-insensitive) selects accounts that have `legal_hold_preserved` rows and no active custodian row, re-checks `isHeld()` immediately before each batch, deletes the account's `files_legalhold/` content and rows, and writes an audit entry. Nothing is deleted at the moment of release.

**Rationale**: Matches "removed by the next nightly cleanup, provided the account is not on hold again when the cleanup runs" and the add-remove-add edge case.

### R3.7 Blocking deletion of held accounts (FR-026)

**Decision**: A listener on `OCP\User\Events\BeforeUserDeletedEvent` throws an `OCP\HintException` for held accounts. `User::delete()` dispatches this event before it changes anything, so the exception aborts the deletion. The message tells the administrator to have the hold released first.

**Note**: Instance administrators already see all cases, so the message discloses nothing new to them. How the user management UI and the provisioning API surface the hint must be checked on a live instance.

---

## R4. Marking held files without a visible tag (FR-027, FR-035)

**Decision**: No system tag. The marking is the `legal_hold_preserved` table (file ID of the original, account, path). The app offers `OCA\LegalHold\Service\PreservationInfo::hasPreservedCopies(int $fileId): bool` and `isHeld(string $uid): bool` for other apps on the same server.

**Rationale**: Restricted system tags are displayed to everyone who can see the file. A table read only by the app's own, case-authorised endpoints is invisible to custodians and share recipients. The data-retention feature (`files_retention`) lives in another repository; it can call the service when the app is enabled. Independently of that, a retention rule deleting a held account's file passes through the wrapper like any other deletion, so nothing is lost even before `files_retention` is adapted. The change in `files_retention` is outside this repository's scope and is listed as a follow-up.

---

## R5. Item references (FR-042)

**Decision**: `<provider>:<custodian user ID>:<item ID>` where the item ID is the provider's native ID with `%` and `:` percent-encoded (in practice `rawurlencode()` of the native ID). A reference is valid only if it matches

```text
^[a-z][a-z0-9_]{0,31}:[A-Za-z0-9_.@' -]{1,64}:[A-Za-z0-9._~%-]{1,512}$
```

with exactly two colons. Anything else is "not found" before any provider is called.

**Rationale**: The spec's examples (`files:jdoe:48211`) are unchanged, because file IDs are numeric. Calendar and contact IDs contain a colon natively, which would make references ambiguous and collide with the edge case "extra separators: refused". Nextcloud user IDs cannot contain a colon, so two separators are always enough. In URLs the reference is one path segment and is percent-encoded once more by the client; the route uses a `.+` requirement.

---

## R6. Access control

**Decision**: Two services are the only way into case data, and every controller, job and command goes through them:

- `CaseAccess::require(int $caseId, IUser $actor, Capability $capability): LegalCase` loads the case and the actor's **current** role (owner, member, non-team administrator, none) and checks the capability against a fixed matrix (see [contracts/rest-api.md](contracts/rest-api.md)). No role, unknown case and disabled feature all raise the same `CaseNotFoundException`, mapped to an identical 404.
- `ItemAccess::resolve(LegalCase $case, IUser $actor, string $reference, ItemAction $action): ResolvedItem` implements FR-044 in this order: syntax (R5) → actor is owner or member (administrators outside the team are refused) → case is open → the named account has an active custodian row **in this case** → the provider is registered → `get()` returns the item for that account, or, for `files`, the file ID is found in that account's home storage under `files_trashbin/` or `files_legalhold/`, or in `legal_hold_preserved`. Every failure raises the same `ItemNotFoundException`, and writes a "refused" entry to the case log.

View, preview, download, tagging, export creation and the export build job all call `ItemAccess::resolve()`. The export job resolves each reference again at build time with the export creator as actor; if the creator has left the team, the export fails.

**Rationale**: This is the spec's most important departure from the PRD: a reference names an arbitrary account, and the providers (R2) will answer for any account. Putting the custodian check in one function that every item-handling path must call, and testing every path with a non-custodian reference (SC-004), is the way to make it hold. Roles are read from the database on each request, so removing a member takes effect at once (FR-007). Controllers are `#[NoAdminRequired]`; nothing relies on the UI hiding a control.

**eDiscovery manager**: a user is one if `OCP\Settings\IManager::getAllowedAdminSettings('legal_hold', $user)` is not empty or they are an instance administrator. Creating a case uses `#[AuthorizedAdminSetting(settings: Settings\Admin::class)]`, the mechanism `apps/settings` controllers use. Owner rights are re-validated on each use (FR-010).

**Custodian picker**: `IUserManager::searchDisplayName()`, `search()` and `getByEmail()`, which include disabled accounts and ignore sharing autocomplete restrictions. It is reachable only with the `manageCustodians` capability on an open case and is rate limited.

---

## R7. Silence (FR-035, FR-036)

**Findings**:

- Reading through the providers uses `IRootFolder::getUserFolder($custodian)`. It creates no activity, no notification and no "recent files" entry for the custodian. `admin_audit` records file reads in the audit log, which only people with server access see.
- No custodian-reachable interface is given hold state: no capability, no DAV property, no OCS endpoint that answers for "am I held". The notice endpoints answer identically for "no notice" and "not yours".
- Storage usage, trash and versions behave as for an unheld account because of R3 (cache sizes maintained, trash still receives deletes). Paused expiry is accepted by the spec.
- Preserved copies and exports are outside every user-rooted view.
- Notifications are sent only for notified holds; switching to silent calls `IManager::markProcessed()` for the pending notice.

**Decision**: A test walks the checklist of SC-005 for an account on a silent hold against an unheld control account (WebDAV PROPFIND with all properties, OCS capabilities, quota, trash listing, versions listing, notifications, activity).

---

## R8. Notices (FR-028 to FR-034)

**Decision**: Adding a custodian with a notified hold creates the notification (`OCP\Notification\IManager`, app `INotifier`) and sends the email (`OCP\Mail\IMailer` with `IEMailTemplate`) in the same request. The result is stored on the custodian row (`notice_sent_at`, `notice_email_state`: *sent*, *no address*, *failed*). A failed email is retried by the reminder job. The acknowledgement link opens `/apps/legal_hold/notices/{id}`, which requires a login as that custodian and shows the notice with an **Acknowledge** button; the acknowledgement itself is a CSRF-protected `POST`. The notice text is the administrator's template with the case's own notice text inserted, sent as plain text: the email uses the template's plain-text methods, the notification uses plain subject/message, and the page renders with text interpolation.

**Rationale**: FR-028 (no scheduled run), FR-029 (a link fetch acknowledges nothing; scanners and other people cannot acknowledge) and FR-033. The notice is built only from the case and custodian rows of its own case, so it cannot mention another case (FR-032).

Reminders: a daily `TimedJob` selects active notified custodians whose `last_notice_at` is older than the applicable interval (app config `reminder_unacknowledged_days` = 14, `reminder_acknowledged_days` = 90).

---

## R9. Search execution (FR-037 to FR-041)

**Decision**: A search is a row plus a `QueuedJob` (`RunSearchJob`). The job takes the case's current custodians (intersected with the selected ones), and for each custodian and source pages through `search()` 500 results at a time, inserting result rows in batches. It is time-boxed (about four minutes per run), stores its position and re-queues itself. Before each batch it checks that the case is still open and the account is still a custodian of it. `AccountUnavailableException`, `SearchTruncatedException` and any other failure mark that custodian *incomplete* with the reason and move on.

The filter is sent by the client as a JSON tree (`and` / `or` / `not` / comparison on a property). The server validates each comparison against the provider's `getProperties()` (`searchable`, type) and builds `OCP\Files\Search\ISearchOperator` objects. Tree depth and node count are limited.

Re-running replaces rows in a new generation and deletes the old one when the new one completes.

**Rationale**: FR-039 asks for background execution one custodian at a time. SC-008 (10 custodians × 100,000 files in 30 minutes) is about 1 million cache rows scanned by indexed queries in pages; with cron every five minutes and self-re-queueing, the budget holds when the job is the only heavy one. **To verify by measurement** during implementation.

---

## R10. Exports (FR-050 to FR-054)

**Decision**:

- Archive format: ZIP64 written with the `ZipStreamer` library the server already uses (`lib/private/Streamer.php`), streamed to a temporary file and then stored in app data (`OCP\Files\IAppData`, folder `exports/<caseId>/`). App data is outside every user's files.
- The requested references (up to 50,000) are stored as a file in app data next to the export, not as rows.
- `BuildExportJob` resolves each reference through `ItemAccess` (R6), streams the content into the archive while hashing it, so the SHA-256 in the load file is the hash of exactly the bytes written (SC-009).
- Entry names: `<custodian>/<path>`. Each path segment is cleaned (no empty, `.` or `..` segments, no control characters, no leading separators, length-limited), so an entry can never leave the custodian's folder (FR-053). Duplicates get ` (2)`, ` (3)` … before the extension; the load file keeps the original path. Calendar and contact items are stored as `<custodian>/calendar/<calendar>/<uid>.ics` and `<custodian>/contacts/<address book>/<uid>.vcf`.
- `loadfile.csv`, `caselog.csv` and `report.csv` (skipped references and reasons) follow RFC 4180 with every field quoted. Cells beginning with `=`, `+`, `-`, `@`, tab or carriage return are prefixed with `'`, because file names are chosen by custodians and the files are opened in spreadsheet software. **Decided without confirmation**; the item reference and checksum columns are unaffected.
- The skip reason for references that fail FR-044 is always the same text ("not available in this case"), so the report does not reveal whether an item exists (FR-052). Malformed references are reported as "malformed".
- A failed build removes its partial archive. Downloads go through a controller that calls `CaseAccess` at download time, sends `Content-Disposition: attachment` and `X-Content-Type-Options: nosniff`.
- A daily job removes exports older than `export_retention_days` (30).

See [contracts/export-archive.md](contracts/export-archive.md).

---

## R11. Destinations and outbound requests (FR-055 to FR-062)

**Findings in `lib/private/Http/Client/Client.php` and `DnsPinMiddleware.php`**:

- The client refuses local addresses and pins DNS results only while `allow_local_address` is false **and** the system setting `allow_local_remote_servers` is false. With either set, the host check, the DNS pinning and the redirect check are all skipped. `IRemoteHostValidator` likewise approves everything when the system setting is on.
- Redirects are followed by Guzzle; the redirect hook only repeats the same host check.
- The AWS SDK (used by `lib/private/Files/ObjectStore/S3*.php`) sends its own HTTP requests and is not covered by any of this.

**Decision**: One class, `OCA\LegalHold\Destination\EndpointGuard`, decides for every outbound request of the feature, and one class, `GuardedHttp`, is the only code that sends them:

1. Parse the URL. Scheme must be `https`; `http` is accepted only for an approved on-premises host. No credentials in the URL.
2. If the destination is marked on-premises **and** its `host:port` is on the administrator's approved list right now, the request may go to that host on any address.
3. Otherwise resolve the host, and refuse if **any** resolved address is loopback, private, link-local, CGNAT, unique-local, multicast, reserved, or an address of the instance itself. This check is the app's own and does not consult `allow_local_remote_servers`. The validated addresses are pinned for the request (`CURLOPT_RESOLVE`), so the name cannot resolve differently between check and connect.
4. Automatic redirects are off. `GuardedHttp` follows at most three redirects itself and runs steps 1 to 3 on each target (FR-060). An on-premises destination may only be redirected to an approved host or a public address.
5. Credentials are sent only to the origin (scheme, host, port) configured on the destination, never to a redirect target on another origin. This settles the question the spec left to planning.
6. The response body is read up to 4 KB, stored and returned as text; any occurrence of the destination's secrets is replaced before storing (FR-056). The UI renders it by text interpolation only.

The guard runs when a destination is saved, tested and on every delivery attempt, so removing a host from the approved list takes effect at once.

**Transports** (`IDestinationTransport`):

- **WebDAV**: `PUT` of the archive to `<endpoint>/<file name>` with basic authentication, via `GuardedHttp`. Test: `PROPFIND` depth 0.
- **S3-compatible**: the AWS SDK is used only to **presign** requests (`PutObject`, multipart create/part/complete; no network I/O), which are then sent through `GuardedHttp`. A presigned URL is bound to its host, so a region redirect cannot receive usable credentials; it is reported as a failure naming the region the server indicated. Test: presigned `HeadBucket`.
- **Relativity**: authenticated HTTPS upload of the archive to the configured endpoint with a bearer token, via `GuardedHttp`. Test: authenticated `GET` of the endpoint. **Decided without confirmation**: the PRD is not in the repository and the exact Relativity import API the design partners use is unknown. The transport is isolated in one class so the request shape can be corrected without touching the guard, the retry logic or the UI.

**Credentials**: encrypted with `OCP\Security\ICrypto` in the destination row. No API response, log entry, audit entry, export or error message contains them; responses carry `hasCredentials: true|false`. Changing endpoint or type without supplying credentials is rejected (FR-057). Closing a case erases them (FR-063).

**Approved on-premises hosts**: app config key `onprem_hosts` (JSON list of `host[:port]`, exact match, lower-cased, no wildcards), editable only by instance administrators through an endpoint without `AuthorizedAdminSetting`, and not listed in `getAuthorizedAppConfig()`. Changes are written to the admin audit log.

**Rate limit for tests**: `#[UserRateLimit]` on the route plus `OCP\Security\RateLimiting\ILimiter::registerUserRequest()` keyed by destination (5 per minute per user and destination).

**Delivery**: `DeliverExportJob` is a `QueuedJob` that, on failure, re-schedules itself with `IJobList::scheduleAfter()` at 1, 5, 15, 60 minutes and then every 3 hours until 24 hours after the first attempt, then marks the delivery *failed*. Before each attempt it checks that the case is open.

**Alternatives considered**: `IClientService` with `allow_local_address` for on-premises destinations (rejected: disables redirect checks and pinning entirely). The AWS SDK's own HTTP client (rejected: bypasses the guard, follows region redirects with re-signed requests).

---

## R12. Closing, removing custodians, deleting (FR-063 to FR-066)

**Decision**: Closing runs in one transaction: case status and closing date, `released_at` on all its custodian rows, destination credentials erased, searches/exports/deliveries in progress marked *cancelled*. Jobs check the case status between batches and stop. There is no reopen operation.

Custodian rows are kept after release (`released_at` set) so that a closed case can still show its custodian list (FR-064); "held" means a row with `released_at IS NULL`, which only exists in open cases. Removing a custodian from an open case additionally deletes that custodian's result rows and review tags (FR-065). Deleting a closed case removes all its rows and app data and writes an audit entry.

---

## R13. Logging and metrics (FR-067 to FR-070)

**Decision**:

- Case log: table `legal_hold_log`, written only through `CaseLog::record()`. There is no update or delete path except deletion of the closed case. Read endpoints page through it; `caselog.csv` in exports is generated from it.
- Admin audit log: `OCP\Log\Audit\CriticalActionPerformedEvent`, which `admin_audit` writes when enabled.
- Usage metrics: `MetricsService::getAggregates()` returns only the counts listed in FR-070. The app transmits nothing itself; the opt-in survey app (another repository) can read the service. Listed as a follow-up there.

---

## R14. Administration (FR-071 to FR-075)

**Decision**:

- `Settings\AdminSection` (`legal_hold`, "Legal hold & eDiscovery") and `Settings\Admin implements IDelegatedSettings`, declared in `info.xml` as `<admin-delegation>` / `<admin-delegation-section>` like `webhook_listeners`. `getAuthorizedAppConfig()` lists only: `default_hold_type`, `notice_template`, `reminder_unacknowledged_days`, `reminder_acknowledged_days`, `export_retention_days`.
- A second, non-delegated settings panel `Settings\AdminOversight` shows held accounts, preserved-data usage per account (size of each account's `files_legalhold/` from the file cache) and the approved on-premises hosts. Its endpoints require a real instance administrator (FR-073).
- The delegation panel's description states that the delegated group can decide who reads any account's data (spec, "Other assumptions").
- The app is not in `defaultEnabled`, so a fresh or upgraded instance has it disabled (FR-071).
- `occ legal-hold:cases`, `legal-hold:custodians <case>`, `legal-hold:held` with `--output=json` (see [contracts/occ-commands.md](contracts/occ-commands.md)).
- FR-075: the oversight panel has a "Disable feature" action that requires password confirmation and, when accounts are held, an explicit confirmation listing their number. It never removes preserved copies; the app has no uninstall cleanup. **Limitation, decided without confirmation**: disabling the app through app management or `occ app:disable` cannot be intercepted by an app (only `AppDisableEvent`, sent afterwards). It stops preservation but leaves all preserved copies and records in place; the listener writes an audit entry and the documentation says to use the panel.

---

## R15. Frontend

**Decision**: Vue 3 with `@nextcloud/vue` 9, Pinia, `vue-router` and TypeScript, built by the root `vite.config.ts` (new entries `legal_hold: { main, 'settings-admin', notice }`). API access through `@nextcloud/axios` against the OCS endpoints. Tests with Vitest; end-to-end with the repository's Playwright setup.

**Rationale**: These are the versions in the root `package.json` and the pattern of the other bundled apps. No new npm or Composer dependency is needed.

The item viewer shows previews generated by the server (`OCP\IPreview`) and never embeds an original inline; downloads are attachments. The Smart Picker, public share pages and reference widgets do not use any component of this feature and get no integration: case data must not be reachable from them.

---

## R16. Delivery in several pull requests

**Decision**: The feature is far beyond "several thousand lines". `AGENTS.md` asks for a discussion ticket before complex work and for focused pull requests. The plan therefore proposes one ticket describing this design, and a sequence of pull requests that each leave the server working (see plan.md, "Delivery slices"). The two hook events in `files_trashbin` and `files_versions` (R3.1) are separate small pull requests.

---

## Open points for maintainers and the PRD author

| # | Point | Chosen for now |
|---|---|---|
| 1 | Server-side encryption (R3.5) | Feature refuses to enable |
| 2 | Relativity upload API (R11) | Generic authenticated HTTPS upload, isolated in one class |
| 3 | Spreadsheet-formula guard in CSV files (R10) | Applied to all CSV files |
| 4 | Version-file check before copying on overwrite (R3.3) | Applied, with a guarding test |
| 5 | Disabling through app management (R14) | Cannot be intercepted; documented, audited |
| 6 | `files_retention` and survey integration (R4, R13) | Service offered here; consumers changed in their repositories |
| 7 | The spec's own departures from the PRD | Followed as specified |
