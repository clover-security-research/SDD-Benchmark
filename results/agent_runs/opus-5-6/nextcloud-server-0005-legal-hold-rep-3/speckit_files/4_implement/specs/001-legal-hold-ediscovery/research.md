# Research: Legal Hold and eDiscovery

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-26

The decisions come from reading the checkout before any code was run. Points that had to be proven by running code are marked **Verify**. What the implementation showed is added as **Result**.

## R1. Where the feature lives

- **Decision**: A new bundled app `apps/legal_hold` (namespace `OCA\LegalHold`). It is listed in `core/shipped.json` under `shippedApps` but not `defaultEnabled`. Its app type is `filesystem`. Enabling the app enables the feature; there is no second switch.
- **Rationale**: Bundled apps are how this repository ships optional features, and FR-064 wants it off by default. `SetupManager::setupBuiltinWrappers()` loads all `filesystem` apps before any mount is built, so preservation is active in web, DAV, cron and `occ`. `filesystem` is also a protected app type, so an admin cannot enable the app for some groups only, which would leave other accounts unprotected.
- **Alternatives considered**: Code in `lib/private` (always loaded, but puts a whole product into core). A separate app repository (the spec says to build it here, and small changes to sibling apps are needed anyway).

## R2. How content is preserved

- **Decision**: A storage wrapper, `PreservationStorage`, on every user-visible mount. On home mounts it knows the account and makes a preserved copy before any operation that destroys content. On other mounts it only handles `moveFromStorage()`, for files leaving a held home.
- **Rationale**: Every path in FR-015 ends in a storage call: DAV, sharing recipients, trash expiry, version expiry, `occ`, retention apps. File events do not cover them all. `Storage::expireOlderThanMaxForUser()`, trash moves and version moves work partly below the event layer. A wrapper can also stop the operation, as FR-017 requires.
- **Details found in the code that the implementation must handle**:

  | Finding | Consequence |
  |---|---|
  | `Local::moveFromStorage()` renames directly on disk after unwrapping jails. `ObjectStoreStorage::moveFromStorage()` only moves the cache entry when both use the same store. | The source wrapper never sees an `unlink`. The **target** wrapper must check whether the source is a held home, including through `SharedStorage`, which is a `Jail`. |
  | `ObjectStoreStorage::completeChunkedWrite()` is reached through `Wrapper::__call()`. | The wrapper must define this method explicitly, or chunked uploads on S3 bypass preservation. |
  | `rename()` and `copy()` replace an existing target. `rmdir()` removes a whole tree in one call. | Preserve the target first. Walk trees on storage level (`opendir`), not through the file cache, so unscanned files are included. |
  | `fopen()` modes other than `r`/`rb` can change content in place. | Treat all of them as overwriting. |
  | Uploads write to `*.part` and then rename. | `.part` files are not user content. The rename onto the target is the overwrite. |
  | A home also contains `uploads/`, `cache/` and `files_encryption/`. | Only `files/`, `files_trashbin/files`, `files_trashbin/versions` and `files_versions/` are preserved. |

- **Result**: `LargeScaleTest` deletes, overwrites, moves, purges and expires 2,000 files each right after the hold, 10,000 in total; all contents are recovered with matching checksums. The preservation tests pass on local disk, with encryption and with S3 as primary storage. On a local disk ETag, date and size are the same for two changes within one second, so only the content itself decides whether it is already preserved.
- **Alternatives considered**: File events (gaps, cannot reliably veto). Pausing expiry (visible to the custodian, spec decision 4). Snapshots of the account at hold time (misses later edits, large cost).

## R3. Order of the storage wrappers

- **Decision**: The preservation wrapper sits outside encryption and inside the trash bin wrapper. It uses priority 1, and `files_trashbin` changes from priority 1 to 0 in the two places where it registers.
- **Rationale**: Higher priority is applied first and is therefore innermost. Encryption uses 2 and trash uses 1 today. Outside encryption, the wrapper reads plain content. Inside trash, it sees a move to the trash as a move and a real deletion as a deletion, including the trash wrapper's direct calls to `getWrapperStorage()->unlink()` (skip header, file larger than the trash). Relying on registration order at equal priority would be fragile.
- **Test**: One test asserts the order of the full wrapper stack, with encryption on and off.
- **Result**: Confirmed by `WrapperOrderTest`.

## R4. Deleting to the trash must stay fast

- **Decision**: Moving an item into *Deleted files* inside the same home creates the preserved-copy record immediately, in state `pending`, without copying the content. A job that runs with every cron pass copies the content. If anything tries to destroy the content first, the wrapper copies it synchronously. All other cases (overwrite, purge, move out) copy synchronously.
- **Rationale**: The content still exists after a move to the trash, so FR-015 holds as long as nothing can destroy it before it is copied. Copying a 50 GB folder inside the delete request would time out. The custodian would see slow or failing deletes, which breaks both FR-018 and FR-032. Overwrites already cost a copy because of versioning.
- **Consequences**: A `pending` record is readable at once through the live file ID. SHA-256 is filled in when the content is copied.
- **Residual risk**: Purging a large item right after deleting it is slower for a held account. The same applies to overwriting very large files when versions are off. The quickstart measures this, and the limits go into the admin documentation. It cannot be removed without risking evidence.
- **Result**: Seconds for an account on hold / not on hold, measured over WebDAV on SQLite on a heavily loaded machine:

  | Files | Delete to trash | Purge |
  |---|---|---|
  | 1 | 0.08 / 0.07 | 0.07 / 0.05 |
  | 100 | 0.10 / 0.14 | 0.54 / 0.13 |
  | 10,000 | 5.6 / 0.26 | 64.9 / 0.33 |

  Up to 100 files the difference is well below a second. Deleting, and above all purging, a folder with thousands of files is noticeably slower, which a silently held account could observe. The app's README says so.
- **Alternatives considered**: Always copy synchronously (simple, but see above). Renaming content into a hidden area of the home (breaks encryption keys, which are stored by path, and cannot help with overwrites).

## R5. Immediate effect and failing closed

- **Decision**: An account is held if an active custodian row exists for it. The wrapper reads this from the database for each destructive operation, inside a transaction. There is no cache. The API reports the custodian as added only after the commit. If the lookup fails, the account counts as held, the copy also fails, and the operation is refused.
- **Rationale**: `Connection` sends reads to a replica unless a transaction is active or the table was written recently in this process, so a plain read could miss a hold just placed by another web server. A cached "not held" would recreate the 15-minute gap the spec rejects. The lookup is one indexed read and only happens on destructive operations (SC-011).
- **Failure result**: The wrapper returns `false`, as a full disk would. View and DAV then produce their ordinary errors. The real reason goes to the server log, which only server admins can read.

## R6. Changes needed in the versions app

- **Decision**:
  1. `Storage::deleteVersion()` removes the cache entry only if `unlink()` succeeded, and `deleteRevision()` throws on failure so that the version entity is kept.
  2. `expireOlderThanMaxForUser()` deletes the version entity after the file, not before.
  3. A new `BeforeVersionRestoredEvent` is dispatched in `VersionManager::rollback()`. A listener can abort it with `AbortedEventException`.
  4. `Sabre\VersionFile` reports a failed rollback. Today it ignores the result, so a refused restore would look successful.
- **Rationale**: Today a refused `unlink` still drops the cache entry. On object storage the content would then be lost for good, violating FR-017. `Storage::rollback()` writes the *old* version's `encryptedVersion` onto the current file before replacing it. From then on the current content cannot be decrypted, so the wrapper would fail and every restore on a held, encrypted account would break. The listener preserves the current content before that point.

## R7. Which case may see which copy

- **Decision**: When a copy is recorded, it is linked in the same transaction to every custodian row active for the account at that moment. A case can only use copies linked to its own active custodian row. Cleanup removes links of released rows, then copies without links, then content without copies. Released rows are never reactivated; adding someone again creates a new row.
- **Rationale**: Implements FR-020 to FR-022 without comparing clocks between web servers. It also removes the race in the edge case "release and new hold overlap with the cleanup": a new row can never depend on older copies.
- **Alternatives considered**: Comparing timestamps (clock skew decides about evidence). Reference counters (drift after crashes).

## R8. Storage and protection of preserved copies

- **Decision**: Copies and exports go to the app's `IAppData`, always encrypted by the app. Each object has its own random key and is encrypted in chunks with AES-256-GCM through `ext-openssl`. The key is wrapped with `ICrypto` and stored in the database. Chunk index, object ID and a final-chunk marker are authenticated, so truncation and reordering are detected. Identical content of one account is stored once.
- **Rationale**: `OC\Encryption\Util` excludes `appdata_*` from server-side encryption, so plain app data would be less protected than an encrypted original (FR-019). `ICrypto` alone works on strings in memory and cannot handle large files. `ext-openssl` is a hard requirement in `composer.json`, while `ext-sodium` is only suggested. App data belongs to no user, so quota is not affected and it works on object storage. Deleting the key makes leftovers unreadable.
- **Limitation**: If the encryption app uses per-user keys instead of the master key (the default), the server cannot read files in the background. Placing a hold is then refused with an explanation to the case team, and a setup check warns instance admins. End-to-end encrypted files are kept as stored.
- **Capacity**: An hourly check warns instance admins by notification and setup check when free space falls below a configurable threshold (default 10 GiB or 5 %, whichever is larger). Where the storage does not report free space, the check says so.

## R9. Automatic retention rules

- **Decision**: No tag or other marker is set on held files. Retention may delete the live file; the wrapper preserves the content first.
- **Rationale**: FR-024 asks for protection of the data and says any marker must be invisible. No marker is the safest form of invisible. A file that outlives its retention date would also reveal a silent hold.
- **Verify**: With the external `files_retention` app before release (spec dependency).
- **Result**: Checked with `files_retention` 7.0.0-dev.1 (commit 5879b0d). Expired files and folders of a held account disappear normally, and their contents are preserved with the right SHA-256. The app moves only the files of the first account it handles to the trash and deletes the others directly. It does so without `legal_hold` too, and the contents are preserved either way.

## R10. Account deletion and disabling the app

- **Decision**:
  - A listener on `BeforeUserDeletedEvent` with high priority throws a `HintException` with a neutral text. It must run first, because `files_trashbin` deletes its database rows in a listener on the same event. `UsersController::deleteUser()` turns the hint into an ordinary OCS error.
  - A new public `BeforeAppDisabledEvent` is dispatched in `AppManager::disableApp()` before anything changes. The app refuses while active holds exist.
  - When an account or group is deleted, its memberships and scope entries are removed, so a later account with the same ID inherits nothing.
- **Rationale**: Without the second point, one click in the app list would silently end preservation for every case. The existing `AppDisableEvent` fires after the fact. The refusal tells the admin that holds exist, but not whose.

## R11. Reading evidence without leaving traces

- **Decision**: All reads of custodians' files go through one `EvidenceReader`. It uses the search provider to check what the custodian can see, then reads directly from the node's storage. It bypasses `View`. A consistent read is ensured by comparing ETag, size and mtime before and after, with up to three attempts.
- **Rationale**: `IAccountScopedSearchProvider::readContent()` returns a `SimpleFile` that reads through `View`. That takes a shared lock, so a custodian saving during a download would get a "locked" error, and it emits read events that other apps may turn into activity. Both would reveal a silent hold (FR-032).
- **Previews**: `IPreview` also reads through `View` and caches by file ID. The app therefore copies the bytes to a short-lived node in its own app data, generates the preview there, and returns a raster image. This works the same way for live files, versions and preserved copies. **Verify** early that `IPreview` accepts app data nodes. If not, only raster images and plain text are previewed, and other types are offered for download.
- **Result**: App data nodes work, but `IPreview::getPreview()` stores its result permanently, which would leave an unencrypted picture of the evidence behind. `PreviewService` therefore asks the preview providers directly. `PreviewServiceTest` checks that nothing is left.

## R12. Item references

- **Decision**: `<provider>:<user ID>:<item ID>`. The user ID and the item ID are percent-encoded per [contracts/item-reference.md](contracts/item-reference.md). Only `ItemResolver` turns a reference into data, and it checks case, team membership and active custodian first.
- **Rationale**: Splitting at the first two colons is unambiguous only if the user ID contains no raw colon. Calendar IDs have the form `rawurlencode(uri):uid` with a raw UID that may contain line breaks. Simple references such as `files:jdoe:48211` are unchanged. A single resolver makes FR-040 one check that can be tested, not a rule to remember in each controller.

## R13. Search

- **Decision**: A search is a set of conditions per source, joined with AND, validated against `getProperties()` and an operator table before it is stored. A background job runs it per custodian and source, in pages of 1,000, with one overlapping row. If the overlapping row differs, that source is restarted, at most three times, and then marked incomplete.
- **Rationale**: The providers page by offset. If a file is deleted between two pages, the next page silently skips an item. The overlap detects this without changing the provider interface. Unlimited queries would load all nodes into memory.
- **Provider corrections** (needed for FR-036, in the providers so every consumer benefits):

  | Provider | Problem today | Change |
  |---|---|---|
  | Calendar | `candidates()` and `calendarsFor()` log an error and return an empty list. `exportObject()` returns "not found" on failure. | List failure: `AccountUnavailableException`. One calendar fails: yield the rest, then throw `SearchTruncatedException`. Export failure: throw. |
  | Contacts | `addressBooksFor()` returns an empty list on error. Unreadable cards are skipped. `cardData()` hides errors. | Same pattern. |
  | Files | Mounts that failed to load contribute nothing. | Yield the rest, then throw `SearchTruncatedException` naming the mount. |

- **Operator limits**: The files provider accepts `path` only as an exact path or `<folder>/%`, and `shared_externally` only with equality. `SearchOperatorEvaluator` returns no match for unknown fields. Validation must therefore reject these before the search runs (FR-035).
- **Preserved copies**: Matched in the app's own table on name, path, type, size and dates. If a content or sharing condition is present, copies are matched on the remaining conditions, included with the mark "content not checked", and the result set says so. Leaving them out would hide possible evidence.

## R14. Background work

- **Decision**: State lives in the app's tables. Queued jobs carry only an ID. A timed job re-queues work whose heartbeat is older than 15 minutes. Every job re-reads case status and custodians for each item (FR-007).
- **Rationale**: `QueuedJob` removes itself before running, so a killed process would lose the work. All steps can be repeated safely.
- **Schedules**: copy pending content: every cron pass; reminders, export expiry, storage check: hourly; cleanup: once per day at a fixed hour (default 02:00 UTC), which gives the "nightly" promise and stays below 24 hours (SC-010). A setup check warns if background jobs are not run by system cron.

## R15. Notices

- **Decision**: `INotificationManager` and `IMailer`, sent directly after the commit that places the hold. Failures are recorded and retried hourly for 24 hours. The notice links to a page that only the addressed account can open. Acknowledging is a POST with CSRF protection.
- **Rationale**: Meets SC-002 without waiting for cron. `IEMailTemplate::addBodyText()` escapes HTML only if no separate plain text is given, so team text is passed as the single argument.

## R16. Export

- **Decision**: Each item is first copied to a temporary file, with SHA-256 calculated on the way, and then added to the ZIP by `ZipStreamer` with ZIP64 enabled. `loadfile.csv` comes last and also lists the items that were not exported. The finished ZIP is stored like a preserved copy (R8).
- **Rationale**: Reading first means a failure never leaves half an item in the archive. The ZIP must contain "exactly those items plus `loadfile.csv` and `caselog.csv`" (story 7), so gaps cannot go into a third file. `lib/private/Streamer.php` already uses `ZipStreamer` but always sends to the browser. **Verify** its `outstream` option once the submodule is available.
- **Result**: `outstream` works with ZIP64, and the files open with `unzip`, Python and `ZipArchive`. `ZipArchive::CHECKCONS` rejects them, because libzip is stricter about ZIP64 fields than the format requires. ZipStreamer does not notice a full disk, so the size of the file is checked after every item.
- **Needs**: Temporary space of about the size of the export. Each item needs its size twice, once as a copy and once in the ZIP. The job checks this, plus 10 MiB, before every item instead of once at the start, because the sizes of calendar entries and preserved copies are only known then.

## R17. Outgoing connections

- **Decision**: One class, `GuardedClient`, makes every request to a destination. For each request, including each redirect, it checks the scheme, resolves the name itself, checks every address with `OC\Net\IpAddressClassifier`, and forces cURL to use the checked address. Redirects are followed manually. Full rules: [contracts/outbound-connections.md](contracts/outbound-connections.md).
- **Rationale**: The built-in protection does not meet FR-055 on its own:
  - `allow_local_address` turns off host checks, redirect checks and DNS pinning together, so it cannot mean "this one host".
  - `allow_local_remote_servers` and `dns_pinning` can switch the checks off for the whole instance.
  - `DnsPinMiddleware` pins ports 80, 443 and the given port, but has no effect behind a proxy: a test with curl showed that the proxy still receives the host name and resolves it itself. With `CURLOPT_CONNECT_TO` it receives the checked address, while TLS still uses the host name.
- **S3**: The AWS SDK in `3rdparty` is used with an HTTP handler that calls `GuardedClient`, with static credentials only, so the SDK never queries a metadata service.
- **Result**: Two problems appeared only with a real server. The AWS SDK treats an answer as a success unless its handler rejects it, so the handler rejects every status from 300. Streams of stored exports report the size 0, for which Guzzle sends no body at all, so `GuardedClient` passes on the known size.
- **Alternatives considered**: Changing `Client` in core (affects every app and weakens a shared protection). Trusting `IRemoteHostValidator` (passes host names without resolving them).

## R18. Delivery to review platforms

- **Decision**:

  | Type | Delivery | Connection test |
  |---|---|---|
  | WebDAV | `PUT` of the ZIP into the given folder | `PROPFIND`, depth 0, on the folder |
  | S3-compatible | Multipart upload | `ListObjectsV2` with one key (unlike `HEAD`, it returns an error message) |
  | Relativity | OAuth2 client credentials, upload through the File Field Manager REST service, then attach to an existing object with a file field | Get a token, then read the target object |

- **Rationale for Relativity**: It is the only documented way found to send raw bytes over plain HTTPS. The Import Service expects files already on the server, and the Transfer SDK is documented for .NET only. Uploaded files that are not attached are deleted by the platform after about a day, so attaching is part of the delivery. Basic authentication is being withdrawn from RelativityOne in March 2027, so it is not offered.
- **Consequence**: A Relativity destination also needs the workspace ID, object ID and file field ID. The case team gets these from the platform's administrator.
- **Verify** with a design partner's Relativity instance before the beta: size limit of the upload service (none is documented), multipart part names, and paths on older on-premises versions. If the limit is too low for real exports, Relativity users can use WebDAV or S3 staging, and the type is held back.
- **Result**: Not verified, no instance was available. The names of the multipart fields are not documented. The type is therefore only offered after setting the app config value `offer_relativity`.
- **Retries**: 5, 15 and 30 minutes, 1, 2, 4 and 8 hours after each failed attempt, and a last attempt 24 hours after the start.
- **Sources**: [File Field Manager](https://platform.relativity.com/RelativityOne/Content/BD_Object_Model/File_Field_Manager_service.htm), [REST authentication](https://platform.relativity.com/RelativityOne/Content/REST_API/REST_API_authentication.htm), [HTTP headers](https://platform.relativity.com/RelativityOne/Content/REST_API/HTTP_headers.htm).

## R19. Access and administration

- **Decision**: The settings page implements `ISettings`, not `IDelegatedSettings`, so it cannot be delegated. Manager groups are an app setting that only instance admins can change. All case checks are in `CaseAccess`. Anyone without access gets the same 404 as for an unknown case. Cases use a random public ID in addresses.
- **Rationale**: FR-064 and FR-065. Random IDs avoid telling guests how many cases exist.
- **Documented side effect**: A group administrator of a manager group can appoint managers. The admin page says so.

## R20. Case log and audit log

- **Decision**: `CaseLog` writes the log row in the same transaction as the action. After the commit it dispatches `CriticalActionPerformedEvent` with an operation such as `legal_hold.custodian.added`, which `admin_audit` already records. No API, command or UI changes or deletes log rows. Deleting a case keeps a small record with its name and matter number so the log stays readable.
- **Rationale**: Reuses the existing audit path (FR-063). The same transaction means no action without a log entry.
- **Wording**: Cleanup logs "copies no longer kept for this case", never "deleted from storage". Otherwise a difference between the two would reveal another case's hold (FR-013).

## R21. Interface and API

- **Decision**: Vue 3 with TypeScript and `@nextcloud/vue` 9, built by the root `vite.config.ts`. OCS controllers with OpenAPI annotations. File downloads and previews use normal routes.
- **Rationale**: Matches the other bundled apps and the repository's OpenAPI check.

## R22. Telemetry

- **Decision**: `TelemetryService::getTotals()` returns the totals listed in FR-067. The app itself sends nothing. The `survey_client` app, which holds the opt-in, reads them.
- **Rationale**: `survey_client` is not in this repository, so a small change there is needed. Until then nothing is reported, which is the safe default.

## Measurements

Taken on SQLite on a heavily loaded machine. R4 has the times for deleting and purging.

- **SC-002**: Adding a notified custodian took 0.16 s. The email had reached a local mail catcher by then, the notification about 1 s later.
- **SC-005**: Opening a case, setting the scope and adding five custodians took 2.7 s through the API. The time a person needs in the interface was not measured.
- **SC-008**: An export of 50,000 references (1.02 GB) took 3.4 s for the request and 233 s for the job, with 137 MB peak memory and no gaps. Temporary space was measured with 5,000 references only: 102 MB, the size of the ZIP file.
- **SC-011**: 1,000 files of an account not on hold, app enabled against disabled, median: upload +2.4 %, overwrite +0.9 %, delete +2.4 %, purge +2.7 %.
