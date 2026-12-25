# Phase 0 Research: Legal Hold and eDiscovery

All decisions below were checked against this checkout (Nextcloud 36.0.0 dev). Paths are relative to the repository root. No unknowns remain open; items that need outside confirmation are listed under [Open risks](#open-risks-and-outside-dependencies).

## R1. A new bundled app, plus small changes where the server lacks a hook

- **Decision**: New app `apps/legalhold` (namespace `OCA\LegalHold`, type `filesystem`, not in `defaultEnabled`). Other apps and core change only where they offer no extension point: see [contracts/server-extension-points.md](contracts/server-extension-points.md).
- **Rationale**: Bundled apps are the repository's unit of structure. Type `filesystem` is a protected type in `AppManager::$protectedAppTypes`, so the app cannot be limited to groups, and `SetupManager::setupBuiltinWrappers()` loads such apps before any storage is wrapped. If the app could be limited to a group, deletions by people outside that group would not be preserved.
- **Alternatives**: Code in core (cannot be off by default); extending `files_trashbin` and `files_versions` (either can be disabled, and neither sees every write).

## R2. Preservation point: a storage wrapper on every mount

- **Decision**: `PreservationWrapper`, registered in `BeforeFileSystemSetupEvent` with priority 2. The encryption wrapper moves from priority 2 to 3.
- **Rationale**:
  - Hooks and node events do not cover everything: versions, trash and chunked uploads operate on storages directly, and some `View` hooks only fire for paths of the signed-in account.
  - `StorageFactory::wrap()` applies high priorities first, so the lowest number is outermost. The order must be *trash (1) → preservation (2) → encryption (3) → storage*. Inside trash, a deletion that goes to *Deleted files* appears as a move. Outside encryption, content is read decrypted.
  - Today encryption also uses 2 and the order would depend on registration order; the explicit 3 removes that.
- **Why every mount, not just homes**: `ObjectStoreStorage::moveFromStorage()` within one bucket only moves cache rows, and `Local::moveFromStorage()` renames directly. In both cases **`unlink()` is never called on the source**. A move from a home to another storage is only visible on the *target's* wrapper, which therefore has to resolve the source (through `Jail`) and preserve it.
- **Alternatives**: `BeforeNodeDeletedEvent`/`BeforeNodeWrittenEvent` listeners (bypassed as above); filesystem snapshots (not portable to object storage).

Operations covered, and what counts as a loss, are specified in [contracts/preservation-guard.md](contracts/preservation-guard.md).

## R3. Hold state is effective before the case shows it

- **Decision**: Read the hold state from the primary database on each destructive operation, inside a short transaction, and use an epoch lock as a barrier when placing a hold.
  1. Every destructive operation takes a shared lock `legalhold/<uid>/<epoch>`, *then* reads the account's epoch and holds. If the epoch differs, it releases and retries with the new one. It keeps the lock until the operation, including any stream it returned, ends.
  2. Placing a hold commits the hold as `placing` and increments the epoch. From here, every new operation preserves.
  3. It then acquires the exclusive lock on the **old** epoch. This succeeds only when all operations that may have seen the old state have finished. The hold becomes `active`.
  4. If the lock is not available within 10 seconds, the case shows *Placing hold…* and a job completes it. Content is already being preserved during that time.
- **Rationale**: A check alone leaves a gap between "not held" and the actual deletion on another server. Locking the old epoch cannot be starved by a busy account, because new operations use the new epoch.
- **Why the transaction**: `OC\DB\Connection::executeQuery()` reads from a replica unless a transaction is active or the table was written in the last seconds by the same process. A replica can lag.
- **Lock provider**: The app builds its own instance: `MemcacheLockingProvider` if a locking cache is configured, otherwise `DBLockingProvider` with `cacheSharedLocks: false`. The shared instance is unsuitable: for web requests it keeps shared locks until the request ends, and it is a no-op when `filelocking.enabled` is `false`. Its `releaseAll()` is registered as a shutdown function.
- **Failure**: If state or lock cannot be determined, the content is treated as held. If it then cannot be preserved, the operation fails (FR-018).
- **Alternatives**: APCu/Redis cache of held accounts (stale across servers); 15-minute refresh from the PRD (rejected by FR-014).

## R4. Deleting to *Deleted files* does not copy content in the request

- **Decision**: A move within the home storage into `files_trashbin/` creates preserved-copy records that point at the content where it now is (`blob_id` null). A background job then writes the blob and checksum. Any later operation that would lose or change that content writes the blob first if it is still missing.
- **Rationale**: Copying a large folder synchronously would make deletion visibly slow, which would give away a silent hold (SC-004) and risk timeouts. The content is not lost by the move, and every operation that could lose it passes the same guard.
- **Reuse**: A later purge links a new record to the blob already written, if the file's size and storage mtime are unchanged. Emptying *Deleted files* is then fast.
- **Other operations** (overwrite, purge without a blob, move out, version deletion) copy synchronously before the operation.

## R5. Storage and protection of preserved copies

- **Decision**: Blobs in app data (`appdata_<id>/legalhold/blobs/…`), always encrypted by the app: random 256-bit key per blob, AES-256-GCM in 1 MiB chunks (chunk number and final marker authenticated), key wrapped with `ICrypto`. Export packages use the same `BlobStore`.
- **Rationale**: App data follows the primary storage (local or object store) and does not count towards the custodian's quota. But the encryption wrapper only covers user files, so with server-side encryption on, plain app data would be **less** protected than the original (FR-019). Copying ciphertext instead would not work: file keys are deleted with the file.
- **Library**: `ext-openssl` is required by the server; `ext-sodium` is only suggested, so it is not used.
- **Per-account-key encryption** (`encryption:disable-master-key`): files can only be read while their owner is signed in, so expiry or another person's deletion cannot be preserved. Holds are refused on such instances, with an explanation to the case team and a failing setup check, rather than promising preservation that cannot be kept.
- **Unreadable content** under server-side encryption (missing key): the operation fails and instance admins are alerted. End-to-end encrypted files are ordinary bytes to the storage and are preserved as stored.

## R6. Which hold covers which copy

- **Decision**: Each record is linked, in the transaction that creates it, to every hold in `placing` or `active` for the account (`legalhold_copy_holds`). Access by a case and cleanup both use only these links.
- **Rationale**: Exact, independent of clock differences between servers, and it answers FR-021 and FR-022 with one relation. Holds are never reused: re-adding a person creates a new hold, which does not cover copies made before it.
- **Cleanup**: a nightly job deletes a record with a conditional `DELETE … WHERE NOT EXISTS (link to an unreleased hold)`. A blob row is locked by an `UPDATE` in both the linking and the cleanup transaction, then removed only if no record refers to it. `UPDATE` is used because SQLite ignores `FOR UPDATE`.

## R7. Expiry

- **Decision**: `files_trashbin` and `files_versions` each dispatch a new event before expiring an account's items. The app skips it if the account has an active notified hold.
- **Where**: `Trashbin::expire()`, `Trashbin::deleteExpiredFiles()`, `Storage::expire()`, `Storage::expireOlderThanMaxForUser()`. These are the common points of the jobs, the queued commands and `occ`. Skipping in the background jobs alone would miss expiry triggered by uploads.
- Silent holds: nothing is skipped; the guard preserves on deletion.

## R8. Blocking account deletion

- **Decision**: Listener on `BeforeUserDeletedEvent` with high priority, throwing `AbortedEventException`. `UsersController::deleteUser()` and `occ user:delete` catch it and show its message. The listener chooses the message: the reason for instance admins and the command line, a neutral text for everyone else.
- **Rationale**: `User::delete()` dispatches the event before anything is removed. Priority matters: listeners of `files_trashbin`, `dav` and `sharing` on the same event already delete data, so ours must run first.
- Other callers get an exception and delete nothing.

## R9. Roles and access

- **Decision**: *eDiscovery manager* = member of a group to which the `OCA\LegalHold\Settings\Admin` class is delegated (`IDelegatedSettings`, `AuthorizedGroupMapper::findAllClassesForUser()`). The role is evaluated on every request, never stored.
- `getAuthorizedAppConfig()` returns `[]`, and the form renders only the role description for delegated users. Endpoints for defaults, usage and platforms require a real instance admin. `#[AuthorizedAdminSetting]` must **not** be used there, because it admits delegated managers.
- **Case access**: a middleware resolves the case and the caller's role before any controller method, driven by an attribute that every route must carry; a route without it is refused. All sub-objects are loaded by *(case ID, object ID)*. Every refusal is the same 404.
- **Identifiers** visible outside use Snowflake IDs (`SnowflakeAwareEntity`), so they do not reveal how many cases exist.
- **Reused user IDs**: on `UserDeletedEvent`, memberships are deleted and the owner reference is marked void, so a new account with the same ID gets nothing.

## R10. Custodian picker

- **Decision**: Scope *all*, owners and admins: `IUserManager::searchDisplayName()`, which in the database backend also matches user ID and email. Scope *groups*, for members: search within the scope groups through `IGroup`, merged and de-duplicated. An exact email match through `getByEmail()` is added and then filtered by scope. Adding re-checks the scope on the server.
- LDAP matches the attributes the admin configured for account search; documented.

## R11. Search

- **Decision**: One background job per result set, one custodian × source at a time, using `IAccountScopedSearchProviderRegistry`. Progress is stored per custodian and source, so an interrupted job resumes.
- **Condition checks**: a condition must name a property that the source declares searchable *and* use an operator from the app's table per property type. The declaration alone is insufficient: the evaluator silently returns nothing for unknown fields, and `path` only accepts equality or `<folder>/%`.
- **Paging**: `files` offers only offset paging and `fileid` cannot be compared with "greater than" (`SearchBuilder`), so a deletion between pages would shift results and skip an item. Each page re-reads the last item of the previous page; if it is not where expected, that custodian is searched again. After three attempts it is marked incomplete. Calendar and contacts load everything per call, so they are read in a single call.
- **Limit**: 100,000 items per custodian and source, then marked incomplete (truncated).

**Defects in the existing sources that break SC-007** (partial results presented as complete); they are fixed as part of this feature, with regression tests:

| Where | Problem | Change |
|---|---|---|
| `CalendarAccountScopedSearchProvider::calendarsFor()`, `candidates()` | Errors are logged and an empty list returned | Throw `AccountUnavailableException` / `SearchTruncatedException` |
| `ContactAccountScopedSearchProvider::addressBooksFor()` | Same | Throw `AccountUnavailableException` |
| `ContactAccountScopedSearchProvider::parse()` during search | Unreadable cards are skipped | Finish, then throw `SearchTruncatedException` with the count |
| `SearchOperatorEvaluator::likeToRegex()` | `.` does not match line breaks, so a word on the second line of a description is not found; case-insensitive matching ignores non-ASCII letters | Add the `s` and `u` modifiers, with a fallback for invalid UTF-8 |

- **Preserved copies**: the same condition tree is evaluated in the app over copy records, with *true / false / unknown*. Name, path, type, size, modified and created can be answered; `content` and `shared_externally` are unknown. A copy whose result is unknown is not listed and marks the custodian incomplete.

## R12. Item references

- **Decision**: `source:account:item`, where account and item are percent-encoded except for `A–Z a–z 0–9 - . _ ~ @`. `files:jdoe:48211` stays as in the spec. In links the reference is a query parameter, encoded once more.
- **Rationale**: Calendar and contact IDs contain colons, percent signs and arbitrary characters from client-supplied UIDs, including line breaks. Encoding makes the reference one line, splittable at the first two colons, and safe in CSV and links. A path segment would fail on web servers that reject `%2F`.
- A preserved copy is `reference` plus a separate copy ID; the reference itself does not change.
- The account is normalised through `IUserManager` before it is compared with the custodians.

## R13. Reading without leaving a trace

- **Decision**: `ItemReader` resolves the file and reads from its **storage** (`$node->getStorage()->fopen($node->getInternalPath(), 'r')`), not through the node or the source's `readContent()`. Calendar and contact content uses `readContent()`, which returns an in-memory copy.
- **Rationale**: `SimpleFile::read()` goes through `View::fopen()`, which emits a read hook when the path is below the active filesystem root. In a background job the root is the first custodian set up, so an export would emit read events for them, and activity apps report these to the owner.
- **Previews**: `IPreview::getPreview()` is not used. It caches by file ID, so previewing a preserved copy could show old content to the custodian, and it dispatches `BeforePreviewFetchedEvent`. `PreviewRenderer` calls the registered `IProviderV2` directly on a read-only file object and caches nothing.
- **Active content**: previews are server-rendered images or escaped text. Originals are only sent as attachments, with `application/octet-stream`, `nosniff`, `no-store` and a sandboxing CSP.
- Limit: opening a file on an external or federated storage is visible to *that* server, as any read by the custodian would be. Documented.

## R14. Exports

- **Decision**: A job streams a ZIP64 with the bundled `ZipStreamer` into the `BlobStore`. The SHA-256 is computed on the same stream that enters the package. Natives come first, then `loadfile.csv`, `caselog.csv` and `README.txt`. Format: [contracts/export-package.md](contracts/export-package.md).
- **Read failure in the middle of a file**: the package would be corrupt, so the build restarts without that item (reported as not available), instead of buffering plain content in a temporary file.
- **CSV**: a value starting with `=`, `+`, `-`, `@`, tab, CR, LF or `'` gets one leading `'`. Removing one leading `'` always restores the original.

## R15. Outgoing connections

- **Decision**: `GuardedHttpClient` in the app. Redirects are disabled in the client and followed by the app, one hop at a time. For each hop: check scheme and port, resolve the name once, check **every** address, then pin the connection to a checked address with `CURLOPT_CONNECT_TO`.
- **Why not the server's protection alone**: `DnsPinMiddleware` and `RemoteHostValidator` are skipped if `allow_local_remote_servers` or `allow_local_address` is set, which an on-premises delivery would need, and `dns_pinning` can be switched off. FR-054 requires the rules regardless.
- **Proxy**: with a configured proxy, `CURLOPT_RESOLVE` has no effect because the proxy resolves the name. `CURLOPT_CONNECT_TO` makes curl ask the proxy for the checked address, while certificate checks still use the name. Approved on-premises platforms are contacted without the proxy.
- **Always refused**: loopback, link-local, unspecified and multicast addresses, and the instance's own addresses (local interfaces, `trusted_domains`, `overwritehost`, `overwrite.cli.url`, and an admin-maintained list of further nodes), including IPv6 forms that embed IPv4 (`IpAddressClassifier::getMappedIpv4()`).
- **Response**: written to a sink that keeps 4 KB and discards the rest. Credentials are masked in plain, URL-encoded and Base64 form.

## R16. Destination types

| Type | Transfer |
|---|---|
| WebDAV | `PROPFIND` to test; one streamed `PUT` of the package |
| S3-compatible | Requests signed with the bundled AWS SDK's `SignatureV4`, sent through `GuardedHttpClient`; multipart upload with 64 MiB parts, larger for packages above 640 GB (10,000-part limit). The SDK's own HTTP client is not used, as it would bypass the address rules. |
| Relativity | OAuth2 client credentials at `/Relativity/Identity/connect/token`; package upload through File Field Manager (`/Relativity.Rest/api/relativity-object-model/v1/workspaces/{id}/files/upload`), then Object Manager to attach the file to an object. `X-CSRF-Header` on every request. Workspace, object type and file field are settings of the destination. |

Sources for Relativity: [File Field Manager (REST)](https://platform.relativity.com/RelativityOne/Content/BD_Object_Model/File_Field_Manager_service.htm), [Object Manager (REST)](https://platform.relativity.com/RelativityOne/Content/BD_Object_Manager/Object_Manager_service.htm), [REST API authentication](https://platform.relativity.com/RelativityOne/Content/REST_API/REST_API_authentication.htm).

## R17. Background work

- **Decision**: `QueuedJob`s that work for at most 10 minutes, store progress and re-queue themselves, plus a `TimedJob` that re-queues work whose heartbeat is older than 15 minutes.
- **Rationale**: A queued job is removed before it runs, so a killed process would otherwise lose the work.
- Each step re-reads the case status and custodians (FR-007).

## R18. Case log

- **Decision**: `CaseLog::record()` requires an open transaction and is called in the same transaction as the change. For actions without a database change (opening, downloading), the entry is committed before content is sent. The mapper has no update or delete method. Entries carry a copy of the case name and matter number, so they survive deletion of the case.
- After commit, the same entry is sent as `CriticalActionPerformedEvent` (with its `operation` identifier) for `admin_audit`. A setup check warns if that app is disabled.

## R19. Notices

- **Decision**: Sent right after the hold becomes active, by the request itself, and retried by a job every 5 minutes with increasing delays. Notification and email have separate states. The email is an `IEMailTemplate` with escaped text and links to a page in the app where the signed-in custodian acknowledges with a `POST`.
- A sender claims a notice with a conditional update, so two processes do not send it twice.

## R20. Disabling the app

- **Decision**: New `OCP\App\Events\BeforeAppDisableEvent`, dispatched by `AppManager::disableApp()` before anything changes. The app aborts with a message stating the number of held accounts and how to proceed anyway (`allow_disable` setting).
- **Rationale**: One place covers the web interface, `occ app:disable` and the provisioning API; no such event exists today, `AppDisableEvent` comes too late. The automatic disabling during upgrades cannot be aborted and instead raises an alert to instance admins.

## R21. Frontend

- **Decision**: Vue 3, TypeScript, `@nextcloud/vue`, `vue-router` and `pinia`, as in `apps/appstore`; entries in `vite.config.ts`; compiled files in `dist/`. OCS endpoints with generated `openapi.json`. The navigation entry appears only for admins, managers and case team members.

## R22. Telemetry

- **Decision**: `TelemetryService` provides the aggregates of FR-067, shown by `occ legalhold:stats`. Transmission is done by the separate `survey_client` app and only if it is enabled.

## Open risks and outside dependencies

| Risk | Handling |
|---|---|
| `survey_client` is not in this repository | Its use of the aggregates needs a change there. Nothing is transmitted until then. |
| Relativity could not be tested; its documentation states no size limit for uploads | Verify with a design partner before the beta on 28 January. If it fails, ship WebDAV and S3 first. The implementation follows the public documentation and is only tested against simulated answers. |
| Processes started before the app was enabled do not have the wrapper | Admins must restart long-running workers after enabling; stated in the administration section and documentation. |
| Emptying *Deleted files* that were deleted **before** the hold copies content synchronously and may be slower | Measured in the SC-004 test. |
| Loss of the locking cache (such as a Redis flush) while a hold is being placed weakens the barrier | Accepted; the window is one operation long. |
| Writing directly to the data directory or bucket bypasses Nextcloud | Outside the feature; documented. |
