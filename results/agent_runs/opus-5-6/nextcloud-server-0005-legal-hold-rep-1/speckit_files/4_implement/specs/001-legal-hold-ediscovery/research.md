# Research: Legal Hold and eDiscovery

Findings come from reading this checkout (Nextcloud 36.0.0 dev). No `NEEDS CLARIFICATION` item remains. Points that need outside confirmation are listed at the [end](#open-points-for-review).

## R1. Where the feature lives

- **Decision**: A new bundled app `apps/legal_hold` (`OCA\LegalHold`), with small extension points in `files_trashbin`, `files_versions`, `files`, `dav` and core.
- **Rationale**: Matches the other bundled apps. `info.xml` declares the types `filesystem` (loaded before any mount is built, see `SetupManager::setupBuiltinWrappers`) and `prevent_group_restriction`. Without the second, the app could be enabled for one group only, and custodians outside it would silently lose preservation.
- **Alternatives considered**: Everything in core (too much surface, cannot be disabled by default); an external app (cannot ship the extension points it needs).

## R2. How content is intercepted

- **Decision**: A storage wrapper, `PreservationWrapper`, registered through `BeforeFileSystemSetupEvent::addStorageWrapper()` with **priority 0** on **every** mount.
- **Rationale**:
  - Node events and hooks are not enough. Trash and version expiry, `Storage::rollback()` and share recipients act below or beside them.
  - `StorageFactory::wrap()` applies wrappers in descending priority, so the lowest is outermost. Encryption is 2, trash bin is 1. Priority 0 therefore reads decrypted content and acts *before* the trash bin.
  - It must be outside the trash bin. `Trashbin::move2trash()` catches every exception from the move and then unlinks the source. A failure raised inside would be swallowed; raised outside, it stops the delete cleanly.
  - It must be on every mount. `Local::moveFromStorage()` and `ObjectStoreStorage::moveFromStorage()` unwrap the source and move it directly, so a wrapper on the source home never sees the removal. The *target's* wrapper has to check the source.
  - Shared mounts are a `Jail` over the owner's home. The wrapper resolves any `(storage, path)` to `(owner uid, home path)` by unjailing, so a recipient's delete counts as a removal from the owner's home.
- **Intercepted**: `unlink`, `rmdir`, `rename` (overwritten target and source leaving the home), `copy`/`copyFromStorage` (target), `moveFromStorage` (source and target), `file_put_contents`, `writeStream`, and `fopen` in any writing mode.
- **Protected paths**: `files/`, `files_versions/`, `files_trashbin/`. Upload chunks are excluded. A `.part` file is skipped only if it matches `.ocTransferId<digits>.part` *and* has no file cache entry, so a user cannot dodge preservation by naming a file `.part`.
- **Duplicates**: One user action passes the wrapper several times. A per-request stack of paths already preserved suppresses repeats while the outer call runs.
- **Alternatives considered**: Listening to `BeforeNodeDeletedEvent`/`BeforeNodeWrittenEvent` (misses the paths above); vetoing deletion (visible to the custodian, breaks FR-016).

## R3. Making a hold effective everywhere before it is confirmed (FR-014)

- **Decision**: Commit the hold, then wait for operations that started before the commit.
  1. Each destructive operation on a home takes a **shared** lock `legal_hold/<uid>`, **then** reads the hold from the primary database, then preserves and acts, then releases.
  2. Placing a hold commits the row as `pending`. New operations already obey it. It then takes the **exclusive** lock, which succeeds only when all earlier operations have finished, and sets `active`.
  3. Only `active` is reported as added. If the wait exceeds 20 seconds, the custodian shows *Placing on hold…* and `ConfirmHoldJob` finishes it.
- **Rationale**: A check alone leaves a gap between "not held" and the removal. Hold state is never cached: a request can outlive the moment a hold is placed.
- **Details**:
  - `Connection::executeQuery()` sends reads to a replica unless a transaction is active. When `dbreplica` is configured, the lookup runs in a transaction. Isolation is `READ COMMITTED`, so an outer transaction does not hide a new hold.
  - `DBLockingProvider` keeps shared locks until the request ends by default, and locking can be disabled entirely. `HoldGate` uses the instance's `MemcacheLockingProvider` if present, otherwise its own `DBLockingProvider` with `cacheSharedLocks: false`.
  - For `fopen` in `r+`, `a`, `c` modes, the lock is kept until the stream closes.
  - On object stores a large overwrite is one `writeStream` call, so confirmation can wait for a running upload. That is correct, and visible as pending.
  - A crashed request can leave a shared lock until its TTL (1 hour). The hold is effective meanwhile; only the confirmation is late.
- **Alternatives considered**: Distributing holds by cache or job (the PRD's 15 minutes; loses data); a fixed waiting time (a large `rmdir` can exceed any value).

## R4. Preserved copies, overlap and release

- **Decision**: Record explicitly which holds cover each copy, in `legal_hold_copy_holds`. Do not derive it from timestamps.
- **Rationale**: Server clocks differ, and FR-030 and FR-041 both ask "was this hold in place when the copy was made". The link table answers both exactly. Case teams see only copies linked to their own case's hold, so another case cannot be inferred.
- **Release**: `ended` can go back to `active` (re-added before cleanup, gap logged). The nightly job atomically moves `ended` to `finalized`, which is terminal. A copy may be deleted only when **all** its holds are `finalized`. Because that never reverts, there is no race with re-adding; a later re-add creates a new hold.
- **Repeat copies**: A purge after a delete makes a second copy, because a hold placed in between covers only the second. The second is skipped only if a copy of the same file with the same SHA-256 is already linked to *every* current hold.
- **Order**: Write content → compare size → insert copy and links in one transaction → allow the operation. Any failure throws, so nothing is removed (FR-017). Orphaned content older than 24 hours is collected.

## R5. Storing copies and exports

- **Decision**: `ProtectedBlobStore` in the app's `IAppData`. Content is always encrypted with AES-256-GCM in 1 MiB chunks under a random key per blob, itself wrapped with `ICrypto`. Chunk index and end marker are authenticated.
- **Rationale**: Server-side encryption covers homes, not app data, so plain copies would be weaker than encrypted originals (FR-019). Encrypting always means one code path. `ext-openssl` is required by the server; `ext-sodium` is only suggested. App data is outside every home, so quota and custodian access are unaffected.
- **Limit**: With encryption in user-key mode (`useMasterKey` off), content cannot be read without the user's password. Placing a hold is refused with a message to contact an instance admin; a setup check explains why.
- **Alternatives considered**: Moving instead of copying (breaks trash and versions for the custodian); a hidden folder in the home (counts towards quota, visible to some clients).

## R6. Restoring a version

- **Decision**: Add `BeforeVersionRestoredEvent`, dispatched in `VersionManager::rollback()`. The listener preserves the current content at that point.
- **Rationale**: `Storage::rollback()` updates the file cache (`encryptedVersion`, `size`) *before* moving content. Preserving in the wrapper would then decrypt with the wrong version and fail, and a failure would leave a damaged cache entry.

## R7. Pausing expiry (FR-018)

- **Decision**: Add `BeforeTrashExpirationEvent` and `BeforeVersionsExpirationEvent` with `pauseAgeBasedExpiration()`, following `MoveToTrashEvent` and `CreateVersionEvent`. `legal_hold` pauses if the account has at least one notified hold.
- **Rationale**: `Expiration::isExpired()` does not know the account. Dispatching in `Trashbin::expire()`, `Storage::expire()` and `Storage::expireOlderThanMaxForUser()` covers jobs, commands and the command bus. Deletion for lack of space is separate code and continues, preserved by the wrapper.
- **Silent holds**: Nothing is paused. The wrapper preserves what expiry removes.

## R8. Preventing deletion of held accounts and bypasses

| Path | Finding | Decision |
|---|---|---|
| `User::delete()` | `BeforeUserDeletedEvent` exceptions stop deletion, but other listeners (trash bin, dav) may already have acted | Listener with high priority; reason for instance admins and the command line, general message for everyone else |
| Home cleanup | `UserDeletedFilesCleanupListener` removes all wrappers | Covered by blocking the deletion |
| `occ user:delete` in maintenance or upgrade mode | Core command is registered, but no app is loaded, so no listener runs | Command refuses while `legal_hold` is enabled but not loaded |
| Disabling the app | `AppDisableEvent` fires after the fact | New `OCP\App\Events\BeforeAppDisableEvent`; refused while holds exist |
| `occ files:object:put`/`delete` | Write to the object store directly | New `BeforeRawObjectModifiedEvent` in `files`; refused for objects of held accounts |

Changing the database, data directory or app configuration by hand is outside Nextcloud and not prevented, as the specification assumes.

## R9. Automatic retention rules (FR-021)

- **Decision**: No tag or marker at all. Retention rules delete through the Node API, so the wrapper preserves the content.
- **Rationale**: A marker that does not exist cannot leak.

## R10. Search and completeness (FR-032 to FR-036)

- **Decision**: Use `IAccountScopedSearchProviderRegistry`. One `SearchPart` per custodian and source; each is processed by a job that checks case, actor and custodian before every page and in the transaction that stores it.
- **Provider changes needed**:

| Provider | Today | Change |
|---|---|---|
| calendar | `calendarsFor()` and `candidates()` log and return `[]`; objects without UID skipped | Yield what is readable, then throw `SearchIncompleteException` |
| contacts | `addressBooksFor()` logs and returns `[]`; unreadable vCards skipped; address books cached per process | Same; do not cache in long-running processes |
| files | Failed mounts have a `FailedCache` and simply contribute nothing; unscanned folders are absent | Report failed, unavailable and not fully scanned mounts |
| calendar, contacts `get()`/`readContent()` | Read errors look like "does not exist" | Throw, so exports can state the right reason |
| registry | Provider that cannot be loaded is only logged | A requested source without provider is *incomplete* |

- `SearchIncompleteException` is new in `NCU\Search\Exceptions`. Any other `Throwable` also marks the part incomplete with a general reason; details go to the server log.
- **Paging**: Pages of 2,000 that overlap by one row. If the last known item is not first on the next page, data changed meanwhile and offsets have shifted; the part restarts, at most three times, then is marked incomplete.
- **Calendar dates**: The range means *overlaps*: `event_end >= from AND event_start <= to`. The backend expands recurring events only if it gets both bounds, so the provider must derive its time range from these fields, and both dates are required when calendars are searched. Otherwise a weekly meeting that began before the range would be missed silently. Contacts have no searchable date; the form says so.

## R11. Reading without leaving traces (FR-028)

- **Decision**: Read through the storage, never through `Node::fopen()`. The files provider's `readContent()` returns a new read-only `ISimpleFile`; versions are read the same way.
- **Rationale**: `Node::fopen()` emits `BeforeNodeReadEvent` and legacy hooks, which apps turn into activity for the owner. Read-only objects also enforce FR-043.
- **Locks**: None is taken, because it could block the custodian visibly. ETag and size are compared before and after; after a second change the item gets the reason `changed_while_reading`.
- **Previews**: `IPreview::getPreview()` dispatches events and opens the node. `EvidencePreviewService` calls the providers from `IPreview::getProviders()` with a read-only `EvidenceFile`, which serves live files, versions and preserved copies alike. Output is always a re-encoded image or escaped text.

## R12. Case identity and access

- **Decision**: Cases have an internal numeric key and a random 20-character ID used in every address. `CaseAccess::require(caseId, uid, permission)` is the only way to load a case; everything else is loaded by `(case, id)`.
- **Rationale**: Sequential IDs reveal how many cases exist. Missing case, no access and foreign sub-resource give the same 404 body.
- **eDiscovery right**: Groups are stored in the app's own settings. The core delegation (`IDelegatedSettings`) would open the settings page to managers, which FR-063 forbids.

## R13. Item references

- **Decision**: Split at the first two colons only; `%` and `:` in the user ID segment are percent-encoded. The account must match a current custodian byte for byte. After a successful read, the provider's own ID becomes the canonical reference for tags and logs.
- **Rationale**: Calendar and contact IDs contain `:` and `%`. `files:jdoe:048211` and `files:jdoe:48211` open the same file; without canonical form, tags would split.
- **Routing**: The page route accepts `.+`. API endpoints take the reference as a `ref` parameter to avoid problems with encoded slashes.

## R14. Exports

- **Decision**: `ZipStreamer` (already used by `OC\Streamer`) with ZIP64, writing straight into `ProtectedBlobStore`. `loadfile.csv`, `not_included.csv` and `caselog.csv` are written last, when checksums are known.
- **Rationale**: No temporary plaintext archive. SHA-256 is computed from the bytes written. Preserved copies are verified completely *before* they are added or served.
- **Interrupted build**: Restarts from the beginning; an archive cannot be resumed safely.

## R15. Outgoing connections (FR-052 to FR-056)

- **Decision**: One `GuardedHttpClient` for WebDAV, S3 and Relativity. For every request and every redirect it resolves the host, checks **all** addresses, and pins the connection to a checked address with `CURLOPT_CONNECT_TO`. Automatic redirects are off.
- **Rationale**:
  - `allow_local_address => true` switches off host validation, DNS pinning *and* redirect checks together, so it cannot be used as the on-premises switch.
  - The instance setting `allow_local_remote_servers` also makes `IRemoteHostValidator` accept everything. FR-053 has no such exception, so the guard uses `IpAddressClassifier` directly.
  - `CURLOPT_CONNECT_TO` does not affect SNI or certificate checks and switches an HTTP proxy to tunnel mode ([curl documentation](https://man.archlinux.org/man/CURLOPT_CONNECT_TO.3.en)). The pinned address therefore also holds behind a proxy; `CURLOPT_RESOLVE` would leave resolution to the proxy.
- **On-premises**: Host and port must match an approved entry. Loopback and link-local addresses stay blocked unless approved as a literal address.
- **S3**: The bundled AWS SDK with a custom `http_handler`, so its retries and region redirects pass the guard. Path-style addressing, explicit credentials.
- **Blocked requests**: Blocked and unresolvable hosts give the same message, so internal names cannot be probed.

## R16. Notices and jobs

- **Decision**: Send notification and email directly after the hold is confirmed; `RetryNoticeMailJob` handles failures. The email links to a page with an **Acknowledge** button; opening the page does not acknowledge.
- **Rationale**: Waiting for cron would risk the 5-minute target, and mail scanners open links.
- **Jobs**: `QueuedJob`/`TimedJob`, each step claimed by a conditional `UPDATE` so that parallel cron runs do not repeat it. Cleanup has a 20-hour interval and is time-insensitive, so it runs nightly within the 24-hour limit.

## R17. Logs and telemetry

- **Decision**: `CaseLog::record()` writes the entry in the same transaction as the change, or before content is returned, and dispatches `CriticalActionPerformedEvent` for `admin_audit`. There is no update or delete method.
- **Telemetry**: `UsageTotals` provides totals only. The survey client is a separate repository and has no registration interface here; connecting it is a follow-up there.

## Open points for review

1. **Relativity**: The vendor documents uploads only through its [.NET Transfer SDK](https://platform.relativity.com/RelativityOne/Content/Transfer_API/Relativity_Transfer_SDK.htm); no REST upload interface was found. The plan isolates it in `RelativityAdapter`. The transfer contract must be confirmed with a design partner **before** that adapter is built. WebDAV and S3 do not depend on it.
2. **Large deletions**: Copies are made during the request. Deleting a very large folder takes noticeably longer for a held account, and a web server timeout can abort it (nothing is lost). Measure as described in the quickstart; this is the main risk to SC-004.
3. **Departures from the PRD** in the specification still need confirmation by Product and Engineering.
