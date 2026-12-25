# Phase 0 Research: Legal Hold and eDiscovery

**Feature**: `001-legal-hold-ediscovery` | **Date**: 2026-12-24

Nobody was available for questions. Every item below is a decision taken for planning; items marked **Confirm** should be checked by product or engineering before or during implementation. Facts about the code base were read from this checkout (Nextcloud 36.0.0 dev).

## R1. Where the feature lives

- **Decision**: A new bundled app `apps/legal_hold` (app id `legal_hold`, namespace `OCA\LegalHold`), listed in `core/shipped.json` under `shippedApps` but not under `defaultEnabled`, with `<types><filesystem/></types>` so that it is loaded for every entry point that touches files (web, WebDAV, public links, cron, occ). Two small changes in core accompany it (R4).
- **Rationale**: The spec fixes the URL `/apps/legal_hold/...` and requires the feature to ship disabled (FR-054). Bundled apps such as `files_reminders` and `webhook_listeners` use this exact shape (`appinfo/info.xml`, `lib/`, `src/`, `tests/`, `openapi.json`). The `filesystem` app type is how `files_trashbin` makes sure its storage wrapper exists in every process.
- **Alternatives considered**: Implementing inside `lib/private` (rejected: no need for core to know about cases, and the feature must be switchable). A separate repository (rejected: the request is to build it in this repository, and preservation needs the two core changes anyway).

## R2. Hold state and the hold check (FR-012, FR-013, SC-013)

- **Decision**: There is no separate "held account" record. An account is on hold if and only if a row exists in `legal_hold_custodians` with that `user_id` and `released_at IS NULL`. Closing a case sets `released_at` on all its custodian rows in the same transaction as the status change. `HoldRegistry::isHeld(string $uid): bool` runs one indexed query and is called for every destructive storage operation on a home storage; nothing in the write path caches a negative answer.
- **Rationale**: Deriving the hold from the custodian rows makes "held until the last case releases" true by construction and removes the PRD's single-record bug. A hold becomes visible to every process when the inserting transaction commits, which is the "no warm-up" requirement. A destructive file operation already performs several file cache statements, so one primary-index lookup is not measurable next to them; reads and listings are not touched at all.
- **Alternatives considered**: The PRD's 15-minute refresh (rejected by the spec). A distributed cache entry invalidated on change (rejected: a failed or missed invalidation silently loses data, and instances without a distributed cache would need the query anyway). A per-request memo (rejected for negative answers because long-running sync and occ processes would miss a hold placed meanwhile).
- **Confirm**: Benchmark delete and overwrite throughput with the app enabled and no holds (SC-013) before the beta.

## R3. Preservation mechanism (FR-013 to FR-017)

- **Decision**: Enforcement is a storage wrapper, `OCA\LegalHold\Preservation\HoldStorageWrapper`, applied to every home storage (`IHomeStorage`) and placed directly below the trashbin wrapper. It guarantees one invariant for held accounts: *protected bytes never cease to exist without first being placed in the preservation store.* Protected paths inside the home storage are `files/`, `files_trashbin/files/`, `files_trashbin/versions/` and `files_versions/` (upload part files are excluded).
  - **Destruction** (`unlink`, `rmdir`, and the delete half of a move out of the home storage): the file or the whole directory tree is *moved* into the preservation store and one record per file is written, in one database transaction. The caller gets the normal success result.
  - **Replacement by rename** (the normal upload path: part file renamed over the target; also `copy`, `moveFromStorage`, `copyFromStorage` onto an existing target): the existing target is moved into the store before the operation continues.
  - **In-place write** (`file_put_contents`, `writeStream`, `fopen` in any writing mode on an existing file): the existing content is copied into the store, hashing while copying, before the write is let through.
  - **Skip when a version already holds the bytes**: if the versions app has just stored the same state (`files_versions/<path>.v<mtime>` with the same size exists), no second copy is made, because that version is itself protected and will be moved into the store when anything tries to destroy it.
  - **Failure**: if the move, copy or record cannot be completed, the wrapper returns the storage's ordinary failure (`false`, or the underlying exception type) and leaves the original untouched (FR-016). No message mentions a hold.
- **Consequence for "deleted" items**: with the trashbin enabled, a file the custodian deletes is renamed into *Deleted files* and stays there, protected. It becomes a preserved copy at the moment something would destroy it (emptying *Deleted files*, permanent deletion, quota-driven trash eviction, account cleanup). The item resolver therefore looks in three places, in this order: the live file, the custodian's *Deleted files*, the most recent preserved copy. From the case team's point of view the content is retrievable from the first second (SC-001), and the custodian sees neither delay nor missing trash entries.
- **Rationale**: The wrapper is the only place every access path goes through; node events and hooks are not emitted by, for example, `Trashbin::deleteAll()`'s `$trashRoot->delete()` for the files inside the folder, by storage-level renames, or by background expiry. Moving instead of copying keeps deletes as fast as they are today, which matters for silent holds (no timing difference, no doubled trash usage) and for SC-013.
- **Alternatives considered**: Listening to `BeforeNodeDeletedEvent` / `BeforeNodeWrittenEvent` (rejected: incomplete coverage). Copying eagerly at delete time (rejected: doubles storage while the item is in the trash and makes large deletes visibly slower for held accounts only). Blocking deletes for held accounts (rejected: reveals the hold).
- **Confirm**: Acceptance scenario US2-2 says "a preserved copy exists" one second after deletion. This plan reads it as "the content as deleted is preserved and retrievable by the case team", which is what SC-001 measures. If a physical second copy is required immediately, the wrapper can copy at move-to-trash time at the cost described above.

## R4. Core changes needed by the wrapper

- **Decision**:
  1. Wrapper order. Wrappers are applied in descending priority; trashbin uses 1 and encryption uses 2 (`lib/private/Encryption/Manager.php`), so there is no slot between them. The encryption wrapper moves to priority 3 and the hold wrapper registers at 2. Result, from the storage outwards: quota and others (50), encryption (3), hold (2), trashbin (1). The hold wrapper then sees real deletions (after the trashbin decided not to keep the file) and works on plaintext paths, with encryption keys handled by the wrapper below it.
  2. Cross-storage moves. `Local::moveFromStorage()` and `ObjectStoreStorage::moveFromStorage()` unwrap the *source* storage and rename directly, which bypasses any wrapper on the source. A move out of a held home storage (transfer of ownership, moving into a share, group folder or external storage) must be seen as a deletion of the source. `Local::canDoCrossStorageMove()` already exempts specific wrapper classes; this becomes a small internal interface in `lib/private/Files/Storage/` that a wrapper can implement to veto the direct path per source path. The hold wrapper vetoes only for held accounts, so everybody else keeps the fast path.
- **Rationale**: Both are narrow, testable changes; without them the wrapper has gaps that contradict FR-013.
- **Alternatives considered**: Giving the hold wrapper the same priority as an existing one and relying on registration order (rejected: depends on app load order). Lowering the trashbin priority to 0 (rejected: it would tie with the public-link wrappers registered at 0).
- **Confirm**: No bundled or commonly used third-party wrapper registers at priority 2 or 3. A unit test asserts the resulting order.

## R5. Preservation store (FR-017, FR-043)

- **Decision**: Preserved content lives in the instance's app data folder (`appdata_<instanceid>/legal_hold/preserved/<bucket>/<id>`), exports in `appdata_<instanceid>/legal_hold/exports/<caseId>/<exportId>.zip`. Metadata is in the database (`legal_hold_preserved`). Content is written with `moveFromStorage` / `copyFromStorage` on the app data storage so that same-filesystem and same-object-store moves stay metadata-only. SHA-256 is computed while copying; for moved content it is computed by a queued job right after the move and is `NULL` until then. Exports always hash the bytes they write.
- **Rationale**: App data is not mounted into any user's file tree, is not part of any quota or storage figure a user sees, and is not reachable through WebDAV, sharing or the trashbin. This satisfies FR-017 without new access rules.
- **Alternatives considered**: A hidden folder in the custodian's home storage (rejected: counted in the home storage size, reachable by tools that walk the home storage, removed with the account). A dedicated external object bucket (rejected for the first release; can be added behind `PreservationStore`).
- **Confirm**: With server-side encryption in per-user-key mode, background processing cannot read user files at all; the feature requires master-key mode or no server-side encryption, and a setup check reports this.

## R6. Trash and version expiry, account deletion (FR-015, FR-018, FR-019)

- **Decision**: The wrapper already makes every purge safe. In addition, automatic expiry is skipped for held accounts so that *Deleted files* and versions keep looking normal to the custodian: `files_trashbin` (`Trashbin::expire()`, `resizeTrash()` scheduling, `ExpireTrash` job) and `files_versions` (`Storage::expire()`, `expireOlderThanMaxForUser()`, `ExpireVersions` job) dispatch a new, small public event before expiring an account (`OCP\Files\Events\BeforeAccountDataExpiredEvent` with `preventExpiry()`), and the app's listener prevents it for held accounts. Account deletion is refused in a `BeforeUserDeletedEvent` listener by throwing; the listener is registered so that it runs before the trashbin's own listener for that event, and the message is shown to the admin only.
- **Rationale**: Expiry "resumes on the next run" after release without any state to restore, because the listener simply stops preventing it.
- **Alternatives considered**: Calling the hold registry directly from the two apps (rejected: hard dependency on an optional app). Letting expiry run and catching everything in the wrapper (works for preservation, but empties the custodian's trash differently than they expect and fills the store early).
- **Confirm**: `User::delete()` dispatches `BeforeUserDeletedEvent` before any change, so an exception there aborts cleanly; verify for the LDAP cleanup job and `occ user:delete`, which must report the refusal.

## R7. Legal hold marker (FR-020)

- **Decision**: A system tag *Legal hold* created with `userVisible = false` and `userAssignable = false`, assigned to live files of a held account when a preserved copy is recorded for them and unassigned when the account's hold is released (same job run that purges the copies). The tag id is stored in app config.
- **Rationale**: Invisible system tags are shown to instance admins only, which is exactly the visibility FR-020 asks for, and they are what the retention app already evaluates.
- **Confirm**: Assigning an invisible tag must not create anything a non-admin can see (activity entry, changed file ETag, sync-client change). `SystemTagObjectMapper` updates the ETag of the tag, not of the file; the activity and sync behaviour is part of the silent-hold review (quickstart scenario 3). If any of it leaks, the marker is assigned only for notified-only accounts and the retention app is given a query on the hold registry instead.

## R8. Access control (FR-002 to FR-009, FR-035)

- **Decision**: One service, `CaseAccess`, answers every authorisation question and is the only code that loads a case for a request. Controllers receive a `CaseContext` from it (case, role: `owner`, `member`, `admin-observer`) or a not-found error. Roles are evaluated on each request from the database; nothing is kept in the session.
  - Outsiders and non-existent cases produce the identical OCS 404.
  - `admin-observer` (instance admin who is not owner or member) may read the case, team, custodians and log and perform the FR-003 actions; every other endpoint requires `owner` or `member`.
  - Content endpoints additionally require the case to be open.
  - Opening a case requires being an instance admin or authorised for the delegated settings class (R12).
- **Item references**: `ItemRefResolver::resolve(CaseContext, string $ref)` is the single entry to custodian data. It parses the reference (split at the first two `:` only), requires the source to be a registered provider, and requires the account to be a custodian of *this* case with `released_at IS NULL`. Any failure, including "item does not exist", returns the same not-found result; refusals because of the account are written to the case log. Viewer, preview, download, versions, preserved copies, tagging and every item of an export go through it. Exports call it again when the package is built, not only when the export is requested.
- **Rationale**: A single choke point is what makes SC-004 testable: the access test suite enumerates the routes and asserts the outcome per role.
- **Alternatives considered**: Checking membership in each controller method (rejected: easy to forget on the next endpoint). Binding references to stored result sets (rejected by the spec, FR-036).

## R9. Search (FR-030 to FR-033)

- **Decision**: Searches use `NCU\Search\IAccountScopedSearchProviderRegistry` (experimental in 36; registered providers are `files`, `calendar`, `contacts`). The source part of an item reference is the provider id. A search is stored with its filter as JSON and executed by a queued job, one custodian at a time, paging each provider (page size 500) and writing rows in batches. The job re-queues itself with a cursor when a time budget is used up. `AccountUnavailableException` and `SearchTruncatedException` mark that custodian *incomplete* with a neutral reason; other custodians continue.
- **Filter validation**: The request filter is a small JSON tree (`and`/`or`/`not` plus comparisons). `SearchFilterBuilder` accepts only property names that the chosen provider declares as `searchable` and only operators valid for the property type, then builds `ISearchOperator` objects. This is required because the files provider forwards unknown field names to the file cache query.
- **Scope**: The custodian list is intersected with the case's active custodians when the job runs, not only when the search is created (FR-030, US4-6).
- **Rationale**: This is the API the spec names as the dependency; using it keeps "what the custodian can see" semantics identical for all sources.
- **Known limits**: The spec's example writes "calendars"; the provider id, and therefore the reference prefix, is `calendar`. Offset paging over very large accounts gets slower; SC-006 (10 × 100,000 files in 30 minutes) is verified in the performance check of the search slice. The interfaces are `@experimental`, so the app pins to this server version.
- **Alternatives considered**: Querying the file cache and the DAV backends directly (rejected: duplicates the providers and their visibility rules).

## R10. Reading items without leaving traces (FR-027, FR-028)

- **Decision**: Items are read through the provider (`get()`, `readContent()`) and, for the file-specific parts the provider does not expose (preview, versions, *Deleted files* lookup), through a `FilesItemAccessor` that uses `IRootFolder`, `IPreview` and `IVersionManager` read-only. No mutating method is ever called on a returned file. Previews are generated into core's preview app data, which the custodian cannot see.
- **Content safety**: Custodian files are untrusted. Downloads are sent with `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff` and a restrictive CSP. Previews are only the images produced by `IPreview`; calendar and contact items are shown as text. Nothing from an item is rendered as HTML in the app's origin.
- **Confirm**: Read hooks fire with the case member as session user; the admin audit log records the access (intended). The silent-hold review checks that neither the activity app nor any "last accessed" or sharing indicator changes for the custodian.

## R11. Notices (FR-021 to FR-029)

- **Decision**: Adding a notified custodian (or switching to *notified*) sends the notification (`OCP\Notification\IManager`) and the email (`OCP\Mail\IMailer`, `IEMailTemplate`) in the same request, after the transaction committed. A failed email is recorded on the custodian row and in the case log and retried by a queued job; the hold is in effect regardless. Reminders come from a daily `TimedJob` that compares `notice_sent_at`, `acknowledged_at` and `last_reminder_at` with the configured intervals.
- **Content**: The notice is built only from the case (name, matter number), the custodian row of that case (`added_at` as hold start) and the notice text, rendered as plain text. The account-wide hold start is not stored anywhere, so it cannot leak.
- **Acknowledging**: The email links to a page that requires sign-in and displays the notice; acknowledging is a separate POST (CSRF-protected) or the notification action, and both require the session user to be the custodian of that row. A GET never changes state.
- **Custodian-facing endpoints** return only the caller's own rows with hold type *notified*; silent rows are never selected by those queries.
- **Alternatives considered**: A signed token link that acknowledges on open (rejected: mail scanners and forwards, FR-023).

## R12. Roles and settings (FR-002, FR-054, FR-055)

- **Decision**: The settings section *Legal hold & eDiscovery* has two settings classes. `Settings\Manager` implements `IDelegatedSettings` (default hold type, notice template, reminder intervals, export retention); being authorised for it is what makes an account an eDiscovery manager, checked with the `#[AuthorizedAdminSetting]` attribute on "open a case". `Settings\Admin` is a plain admin setting (approved on-premises addresses, preservation usage per account) and is not delegable.
- **Important detail**: `getAuthorizedAppConfig()` of the delegated class lists only the four delegable keys. The approved-address list must not match any pattern there, otherwise a delegated manager could write it through the generic app config API.
- **Rationale**: Uses the existing delegation mechanism the spec refers to ("assign the settings section to a group").

## R13. Destinations and outbound requests (FR-044 to FR-051)

- **Decision**: All outbound traffic of the feature goes through `Delivery\EgressGuard` and a client built on `OCP\Http\Client\IClientService`.
  - **Address rules**: scheme must be `https` unless the destination's origin matches an approved entry that explicitly allows `http`. The host is resolved and every resulting address is classified; loopback, private, link-local, unique-local, CGNAT, multicast, metadata-service and the instance's own addresses are refused unless the destination is marked *On-premises platform* and its origin (scheme, host, port) equals an approved entry. The guard does its own classification and does not honour the global `allow_local_remote_servers` switch, because that switch would open every internal address to case members.
  - **Core client options**: for ordinary destinations the core client's own protection stays on (local-address check and DNS pinning). `allow_local_address` is set only for an approved on-premises origin.
  - **Redirects**: automatic redirects are disabled. The client follows up to 3 redirects itself; each target is checked with the same rules as the destination (an on-premises approval covers only its own origin), and credentials are attached only when the target's origin equals the configured endpoint's origin.
  - **Blocked requests** are never sent, and the user gets a fixed message; no part of any response is stored or shown.
  - **Responses**: status plus at most 4 KB of the body, converted to valid UTF-8 with control characters removed, stored and displayed as plain text.
  - **Saving** a destination with the on-premises flag is refused unless the origin is approved; the flag is re-evaluated on every use so that removing an approval takes effect immediately.
  - **Credentials** are encrypted with `ICrypto`, never returned by any endpoint (responses carry `hasCredentials: true|false`), excluded from logs, and cleared when the endpoint address changes.
  - **Rate limits**: `#[UserRateLimit]` on *Test connection* and on destination changes.
- **Types**: an `IDestinationAdapter` per type. *WebDAV*: authenticated `PROPFIND` for the test, chunk-free `PUT` of the package for delivery. *S3-compatible*: the AWS SDK already vendored in `3rdparty`, configured with a custom HTTP handler that routes every request through the guard, path-style addressing, multipart upload. *Relativity*: bearer-token adapter behind the same interface.
- **Retries**: a queued `DeliverExportJob` re-queues itself with delays of 1, 5, 15, 60 minutes and then every 3 hours until 24 hours after the first attempt, then marks the delivery failed. A deleted destination or an expired export ends the delivery as failed with that reason. Every attempt re-validates the destination address with the guard.
- **Confirm**: (a) The AWS SDK handler injection covers region redirects. (b) The Relativity upload API (endpoints, token type, size limits) has to be taken from the design partner's documentation; until then the adapter is the last slice and the type is hidden if the adapter is not complete.
- **Alternatives considered**: Using the core client with `allow_local_address` whenever a case member ticks a box (the PRD design; rejected by the spec).

## R14. Exports (FR-040 to FR-043)

- **Decision**: `BuildExportJob` writes the ZIP with `ZipStreamer` (already used by core for folder downloads) into app data. For each requested reference it calls the resolver again, streams the bytes while hashing, and records the outcome in `legal_hold_export_items`; `loadfile.csv` and `caselog.csv` are written last from those rows and the case log.
  - **Paths**: `<custodian>/<path>`; each segment is normalised, `.` and `..` segments, leading separators, drive prefixes and control characters are removed, and the custodian folder name is derived from the user ID the same way. Collisions get a numeric suffix before the extension (`report.docx`, `report (2).docx`); the load file keeps original name and path. Calendar items are written as `.ics`, contacts as `.vcf`.
  - **CSV safety**: RFC 4180 quoting, UTF-8 with BOM. A cell whose value starts with `=`, `+`, `-`, `@`, tab, carriage return or `'` is prefixed with one `'`. Reversal: remove one leading `'`. This is documented in the export contract.
  - **Pasted lists**: parsed line by line; more than 50,000 non-empty lines is refused before anything is stored. Each line gets a report entry: `ok`, `invalid`, `duplicate` or `unavailable`; `unavailable` covers both refused and non-existent items so that existence is not revealed.
  - **Retention**: `expires_at` is set from the configured retention when the export finishes. Download and delivery check it on every request; a nightly job deletes expired packages.
  - **Authorisation at build time**: the job stops if the case was closed or the creator is no longer on the case team.
- **Alternatives considered**: Building the ZIP on download (rejected: checksums in the load file must describe stored bytes, and delivery needs a file).

## R15. Case log and admin audit log (FR-057, FR-058)

- **Decision**: `CaseLog::record()` inserts into `legal_hold_log` in the same transaction as the action where there is one. The table has no update or delete path except case deletion. Audited actions additionally dispatch `OCP\Log\Audit\CriticalActionPerformedEvent` with an operation identifier such as `legal_hold.case.closed`. Log parameters are structured (action, actor, subject type, subject, details JSON) and never contain credentials or response bodies.
- **Rationale**: `CriticalActionPerformedEvent` is the supported way for apps to write to `admin_audit`, and its 36.0.0 `operation` parameter gives stable identifiers.

## R16. Release, purge and concurrency (FR-018, SC-011)

- **Decision**: A nightly `PurgeReleasedJob` selects accounts that have preserved copies or the marker but no active custodian row. Per account it takes a lock (`ILockingProvider`, key `legal_hold/account/<uid>`), re-checks the hold, deletes copies in batches and re-checks before each batch, then removes the marker. `HoldService::addCustodian()` takes the same lock around its insert, so a re-hold either lands before the purge of that account starts or waits for the current batch.
- **Rationale**: Meets "the cleanup decides at the time it runs" and bounds the race to nothing.

## R17. Usage metrics (FR-059)

- **Decision**: `MetricsService::aggregates()` returns the six aggregate numbers. Sending them is done by the telemetry app (`survey_client`, separate repository) through its category mechanism; this repository only provides the service and its tests.
- **Rationale**: Core has no opt-in telemetry channel of its own; the OpenMetrics exporter is an operations endpoint, not opt-in telemetry.

## R18. Front end

- **Decision**: Vue 3 with `@nextcloud/vue` 9, Pinia and Vue Router (the versions in the root `package.json`), built by the root `vite.config.ts` with new `legal_hold` entries: the app (`main`), the settings section (`settings`) and the notice page (`notice`). Tests with Vitest for logic and Playwright (`tests/playwright/e2e/legal_hold/`) for flows.
- **Item viewer route**: the page route is a catch-all below `/apps/legal_hold/` so that `/cases/{caseId}/items/{itemRef}` works on reload. Links percent-encode the reference. API calls pass the reference as a `ref` parameter, never in the path, so identifiers containing `/` or `:` do not depend on web server settings.
- **Rendering rule**: all case, custodian, item and platform-supplied strings are rendered as text; `v-html` is not used.

## R19. Delivery as pull requests

- **Decision**: The feature is far larger than one reviewable pull request. It is planned as the slices in `plan.md`, each with its own tests and each leaving the instance in a working state.
- **Note for the contributor**: The repository guidelines ask for a ticket before a change of this size (several subsystems, two core changes, new experimental API consumers). Opening that ticket, with R3, R4 and R13 as the points to agree on, is recommended before the first slice is submitted.

## Open points carried forward

| # | Point | Owner |
|---|---|---|
| 1 | Reading of US2-2 (R3) | Product |
| 2 | Wrapper priorities and the cross-storage move veto in core (R4) | Server maintainers |
| 3 | Marker visibility side effects (R7) | Engineering, silent-hold review |
| 4 | Relativity API details (R13) | Product with design partner |
| 5 | Per-user-key encryption unsupported (R5) | Product |
| 6 | Spec decisions marked "confirm" in spec.md Assumptions remain as specified | Product |
