# Research: Legal Hold and eDiscovery

**Feature**: `001-legal-hold-ediscovery` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Nobody was available for clarification, so every open point below was decided here. Each decision is grounded in the current repository code. Decisions that reinterpret the spec are collected at the end for the 16 December design review.

---

## R1. Where the feature lives

- **Decision**: A new bundled app, `apps/legal_hold`, with namespace `OCA\LegalHold`, display name "Legal hold & eDiscovery", and every new file carrying an AGPL-3.0-or-later SPDX header. It is registered in `core/shipped.json` under `shippedApps` only, not under `defaultEnabled`, which satisfies "ships disabled" (FR-044). It is also added to `.gitignore` (`!/apps/legal_hold`), `.github/CODEOWNERS`, `vite.config.ts`, `psalm.xml` and the integration CI matrix. The classmap autoloader lives under `apps/legal_hold/composer/` and is checked with `build/autoloaderchecker.sh`.
- **Rationale**: The repository scope (AGENTS.md) covers bundled apps. Recent apps (`files_reminders`, `webhook_listeners`) set the conventions: OCS controllers, `QBMapper`, attribute routing, delegated settings and `openapi.json`. The feature depends on experimental `NCU\Search` interfaces that only exist in this repository's version, so shipping it from the same repository keeps the two in lockstep.
- **Alternatives considered**: A separate repository under the Nextcloud organisation. Rejected for now, because it depends on unstable `NCU` APIs that change with server and on internal wrapper ordering. It can move out once those APIs are stable. Extending `files_trashbin` and `files_versions` directly was also rejected: it scatters the feature and couples generic apps to legal semantics.

## R2. eDiscovery managers and where the UI lives

- **Decision**:
  - `OCA\LegalHold\Settings\Admin` implements `IDelegatedSettings`, and `AdminSection` is the "Legal hold & eDiscovery" section. Instance admins delegate it to groups with the standard admin-delegation UI or `occ admin-delegation:add`. A user is an **eDiscovery manager** when `ISettingsManager::getAllowedAdminSettings('legal_hold', $user)` contains `Admin`, or when they are an instance admin.
  - The **case workspace** is a regular app page (navigation entry "Cases") at `/apps/legal_hold/`. It is not part of admin settings, because case members (paralegals, guest accounts) are not delegated admins.
  - The navigation entry is registered with a closure and is shown only to instance admins, eDiscovery managers, and users who are owner or member of at least one case. Being a custodian never adds the entry.
  - The admin settings page holds the defaults (hold type, notice template, reminder intervals, export retention), guarded by `#[AuthorizedAdminSetting(Admin::class)]`. Two parts are for full instance admins only, with no delegation attribute:
    - the **approved on-premises hosts** list, because FR-038 names "instance admin";
    - **per-account preservation usage**, because a list of held accounts would show delegated managers holds from cases they are not on (FR-004, FR-013).
- **Rationale**: This reuses the delegation mechanism the spec names (US8-1). Guests and members need a non-admin page. Keeping custodian status out of navigation preserves silent holds.
- **Alternatives considered**: A dedicated "eDiscovery managers" group setting in app config. Rejected because it duplicates delegation and the spec explicitly requires the delegated section. Putting cases inside admin settings was also rejected, because guests and members could not reach it.
- **Guest accounts**: The separate `guests` app restricts which apps guests may use. The admin must add `legal_hold` to the guests app whitelist. This is documented in the admin manual and the quickstart, not enforced in code.

## R3. Authorisation model

- **Decision**: All authorisation is centralised in `CaseAccessService::requireRole(int $caseId, CaseRole $minimum): CaseEntity`. It runs as the first statement of every controller action and in every background job, at run time.
  - The roles are `Owner`, `Member` and `Admin` (an instance admin who is not on the team).
  - When the user has no role on the case, it throws `CaseNotFoundException` and the controller maps it to OCS 404 with a generic message (FR-005, US1-3).
  - Owner-only actions are manage members, close, delete and hand over. Instance admins may also perform them (FR-002), but members get 403 for them (US1-4).
  - Write actions on a closed case throw `CaseClosedException`, mapped to 409 (FR-006).
  - Opening a case requires instance admin or eDiscovery manager.
  - The case list query is a SQL join restricted to the user's own case IDs, so nothing is filtered after reading. Admins get an unrestricted query.
- **Rationale**: This is AGENTS.md's "permission checks before the operation". A single choke point makes the negative tests for SC-004 and US1-3 exhaustive.
- **Alternatives considered**: Middleware with annotations per role. Rejected because the role depends on route parameters and case state, so explicit service calls are clearer and easier to test.

## R4. Immediate hold effect (FR-010)

- **Decision**: `HoldLookup::isHeld(string $uid): bool` runs one indexed query against `lh_held_accounts`, a derived summary table with the user ID as primary key. It runs on **each destructive storage operation** of a home storage.
  - The summary is maintained inside the same DB transaction that adds or removes custodians or closes a case. It is recomputed from `lh_custodians JOIN lh_cases WHERE status = open`.
  - A positive answer is memoised for the rest of the PHP request. A hold placed mid-request is still seen, because a negative answer is never memoised, and a release never purges before the nightly job anyway.
  - No cross-request cache (APCu or distributed) is used.
- **Rationale**: With no cache there is no window in which a new hold is missed on another worker (spec deviation from PRD §8.2). Destructive operations are rare compared with reads, and a primary-key lookup costs about as much as the file-cache queries the same operation already makes. Read paths (`fopen` in read mode, `stat`, listing) never call the lookup.
- **Alternatives considered**:
  - Distributed cache with write-through invalidation. Rejected, because a local-only cache (APCu) on multi-node setups cannot be invalidated across nodes, and correctness would depend on the cache configuration.
  - Deciding at mount time whether to wrap. Rejected, because long-running processes (cron, WebDAV) mount before the hold exists.
  - The PRD's 15-minute per-worker cache. Rejected because it violates FR-010.

## R5. Preservation mechanism and wrapper placement

- **Decision**: `OCA\LegalHold\Storage\PreservingStorage` extends `OC\Files\Storage\Wrapper\Wrapper`. `FileSystemSetupListener` adds it on `BeforeFileSystemSetupEvent` with **priority 2**.
  - **Placement.** `StorageFactory::wrap()` sorts by descending priority (stable sort) and applies higher priority first, so higher priority ends up innermost. The encryption wrapper (`oc_encryption`, priority 2) registers through the earlier `OC_Filesystem::preSetup` hook. The trash-bin wrapper has priority 1. The resulting chain on home mounts is therefore `Trashbin(1) → PreservingStorage(2) → Encryption(2) → … → Local/ObjectStore`.
  - **Why that position.** Inside the trash bin, the wrapper also catches deletions that skip the trash, because of `X-NC-Skip-Trashbin: true`, a `MoveToTrashEvent` veto from another app, `.part` handling or the trash bin being disabled. Outside encryption, it reads plaintext.
  - **Test.** An integration test asserts this nesting on a home mount, with and without encryption enabled.
- **Behaviour on home mounts** (`IHomeStorage`, owner = account), for paths under `files/`, `files_trashbin/` and `files_versions/`:
  - `unlink` and `rmdir` (rmdir recursively walks files): if the owner is held, every affected file is copied into the preservation store first. Reasons: `deletion` for `files/`, `trash_purge` for `files_trashbin/`, `version_expiry` for `files_versions/`.
  - Overwrites: `fopen` with mode `w`, `w+`, `a`, `x`, `c` or `r+` on an existing non-empty file; `file_put_contents`; `writeStream`; and `rename`, `copy`, `moveFromStorage` or `copyFromStorage` onto an existing target. The previous content is preserved with reason `overwrite` before the inner call runs.
  - `rename` within the same storage is not preserved (no loss), except when it overwrites a target.
  - Skipped: `.part` files, the `uploads/` folder, and everything outside the three folders above (cache, encryption keys).
- **Behaviour on every other mount** (shares, external storage, app data): a thin pass-through. `moveFromStorage` checks whether the source storage is a held account's `PreservingStorage`. If so, it preserves the source content (reason `moved_out`) before delegating. This closes the `Local::moveFromStorage` rename shortcut (`canDoCrossStorageMove`), which unwraps the source and never calls its `unlink`.
- **Fail closed (FR-021)**: If the copy or the metadata insert fails, the wrapper logs at error level with `app => legal_hold`, raises an admin notification ("Preservation failed for an account; destructive operation was blocked"), and returns `false` or throws `StorageNotAvailableException` so the operation fails. The custodian only sees the generic failure the storage layer already produces ("Could not delete …"). Nothing in the message mentions a hold (FR-013).
- **Rationale**: Wrappers see every path. Events do not: legacy hooks and node events fire only for `files/` paths and cannot fail closed reliably. Because the app registers the wrapper itself, `files_trashbin` and `files_versions` need no changes.
- **Alternatives considered**:
  - Node events (`BeforeNodeDeletedEvent`, trash-bin events). Rejected because they miss version expiry and raw storage deletions and cannot veto cleanly.
  - Patching `Trashbin::delete` and `Storage::expire`. Rejected because it covers only those paths and is invasive.
  - Priority 1 or 0. Rejected because the order relative to the trash bin is then decided by listener order, or ends up outside the trash bin.

## R6. Preservation store

- **Decision**:
  - **Content.** Preserved copies are files in `IAppData` (`appdata_<instanceid>/legal_hold/preserved/<uid>/<preservedId>`), written by streaming the source through `hash_init('sha256')` in a single pass. One metadata row per copy goes into `lh_preserved` (data-model). Size and checksum are recorded at write time.
  - **Visibility.** App data is outside every user's quota and outside WebDAV, sharing, search, activity and trash. That makes copies invisible to custodians (FR-013, FR-018) and keeps them out of the quota (spec edge case). Access is possible only through `ItemService` (viewer and export, behind `ItemAccessGuard`) and through the admin storage-usage view.
  - **Copies, not moves.** Each preservation is a full copy. This gives uniform checksum and fail-closed semantics across Local, object and encrypted primary storage. A later optimisation can move the file instead of copying it when the backends allow an atomic rename.
  - **Duplicates are accepted.** An overwrite may be preserved by both `files_versions` and this app, and the same bytes may be preserved several times. De-duplication is left out to keep each copy self-describing. Storage usage is shown to admins.
- **Risk (recorded)**: `OC\Encryption\Util` excludes `appdata_*` from server-side encryption, so on instances with SSE, preserved copies are stored unencrypted at rest. Mitigation: the admin settings page shows a warning when encryption is enabled, and the admin manual recommends at-rest encryption of the data directory or object store. Encrypting the preservation store is a follow-up.
- **Alternatives considered**: A hidden folder inside the custodian's home storage. Cheap renames, but it would sit inside the user's storage tree, so user migration, `files:scan`, and a later account with the same ID could expose it. Rejected.

## R7. Trash and version expiry while held (FR-017 vs FR-013)

- **Decision**: Expiry **does not skip** held accounts. Instead, every file that trash-bin or version expiry, or a manual trash purge, removes from a held account is preserved first by the wrapper (R5). The data is not lost, and to the custodian the trash bin and versions look exactly as usual.
- **Rationale**: FR-013 forbids "changes to how *Deleted files* and *Versions* present themselves" for silent holds. If expiry were skipped, items older than the retention period would stay visibly in the trash bin, which is a detectable sign of a hold (SC-003). Preserving before removal meets the intent of FR-017 ("MUST NOT remove any data of the account") and SC-001 (100% retrievable with matching SHA-256 after trash expiry and version expiry). It also needs no changes to `files_trashbin` or `files_versions`.
- **Alternatives considered**: A core hook that pauses expiry for held accounts. It is literally what FR-017 and US2-7/9 say, but it makes silent holds observable and changes two other apps. Recorded below for confirmation at the design review.

## R8. Holds per case, release and purge (FR-019/020)

- **Decision**:
  - **Holds.** `lh_custodians` has one row per (case, account), unique on `(case_id, user_id)`. Adding an existing custodian again is a no-op reported to the caller (edge case). Removing a custodian deletes the row, and closing a case keeps the rows but excludes them through `status = closed`. After each change, `HoldService::refreshHeldAccount(uid)` recomputes the `lh_held_accounts` row in the same transaction: it is inserted while any open case holds the account and deleted otherwise. "Hold placed" and "hold released" audit events fire on transitions of that row only.
  - **Purge.** The nightly job `PurgeReleasedPreservation` (`TimedJob`, 24h, time-insensitive) selects accounts that have `lh_preserved` rows but no `lh_held_accounts` row. For each account it re-checks inside a transaction with a row lock (`SELECT … FOR UPDATE` on the summary, or an `ILockingProvider` lock `legal_hold/held/<uid>` on SQLite), then deletes the blobs and rows. If a new hold appears mid-run, the purge of that account aborts.
- **Rationale**: Release can never purge while another case still holds the account (SC-006), and nothing is purged before the next nightly run (spec edge case).
- **Alternatives considered**: Reference-counting on the summary row. Rejected because it is fragile under concurrent changes, while recomputing from the source rows is idempotent.

## R9. Blocking deletion of held accounts (FR-022)

- **Decision**: `BeforeUserDeletedListener` throws `OCA\LegalHold\Exception\AccountOnHoldException`, which extends `OCP\HintException`, when `HoldLookup::isHeld(uid)`. `User::delete()` dispatches `BeforeUserDeletedEvent` before it changes any state, so the exception aborts cleanly.
  - **Message for instance admins**: "This account cannot be deleted because a legal hold applies."
  - **Message for everyone else** (subadmins): generic, "This account cannot be deleted at the moment." The listener decides which message to use from the current session user.
  - **Verification tasks**: check that the `provisioning_api` `UsersController::deleteUser` path, the settings UI and `occ user:delete` return the hint, not a 500. If one of them does not, add a minimal `catch (HintException)` mapping in that controller (scope `provisioning_api`). That would be the only core-app edit.
- **Alternatives considered**: Disabling the account instead. Rejected because the spec requires blocking deletion. Mirroring preserved data on delete was also rejected, because a later account with the same user ID would inherit the references.

## R10. Notices, reminders and acknowledgement (FR-011–014)

- **Decision**:
  - **When a notice is sent.** `NoticeService::sendNotice(custodian)` is called synchronously inside the add-custodian or change-hold-type request, after commit. It creates an `INotification` (app `legal_hold`, subject `hold_notice`, object `custodian/<id>`) with one primary action, **Acknowledge**, that POSTs `/ocs/v2.php/apps/legal_hold/api/v1/notices/{custodianId}/acknowledge`. It also sends an email via `IMailer` built from an `IEMailTemplate`.
  - **What the notice contains.** Only this case's name, matter number and notice text, plus the "held since" date of *this* custodian row (FR-014).
  - **Plain text.** The notice text is passed as a parameter that the notifier renders as plain text: `INotifier::prepare` uses `setParsedMessage`/rich parameters of type `highlight` without markup. In email it is escaped through `IEMailTemplate::addBodyText` (spec edge case "Notice text with markup").
  - **Delivery failures.** If the mail fails, or the account is disabled or has no email address, the row records `notice_status = not_deliverable` and the add still succeeds.
  - **Reminders.** `SendReminders` (`TimedJob`, hourly) selects notified custodians of open cases whose next reminder time has passed. That time is `last_reminder_at` or `notice_sent_at`, plus 14 days when unacknowledged or 90 days when acknowledged. Both intervals come from `IAppConfig` (FR-012). Changing the hold type to silent sets `notice_status = stopped` and the reminders stop. Reminders are sent regardless of out-of-office status (spec open question 1).
  - **Acknowledge.** `NoticeController::acknowledge` requires `custodian.user_id === current uid`. Any other caller gets 404. It records `acknowledged_at` and logs the action.
  - **Silent holds.** No `INotification`, no email, no activity, no system tag, no navigation entry. The `INotifier` refuses to prepare any `legal_hold` notification for a silent custodian (defence in depth).
- **Rationale**: SC-002 (under 1 minute) is met by sending synchronously rather than waiting for cron. The `notifications` app is separate but implements `INotificationManager`; without it, email still goes out.
- **Alternatives considered**: A queued job for notices. Rejected because cron intervals (often 5 minutes) would break SC-002.

## R11. Search execution (FR-023–026)

- **Decision**:
  - **Search definition.** A search stores its scope (all custodians, or a list of user IDs), its sources (provider IDs from `IAccountScopedSearchProviderRegistry::getProviders()`) and its filter.
  - **Filter.** The filter is a JSON tree (`{op: and|or|not, args: [...]}` and `{field, cmp: eq|like|gt|gte|lt|lte|in, value}`). `SearchService` validates it against each source's `getProperties()`: the field must be `searchable`, and the value must match its `SearchPropertyType`. It is then converted to `OC\Files\Search\SearchBinaryOperator`/`SearchComparison`, the same way `core/Command/Search/QueryCommand` does. Fields unknown to a selected source make that source fail validation, so the user picks per-source filters in the UI. The UI only offers the intersection of searchable properties per selected source.
  - **Run.** `RunSearch` (`QueuedJob`) loads the search. For each scoped user ID that is a custodian of the case **at that moment** (FR-024), and for each source, it pages `provider->search(uid, filter, 500, offset)` and inserts rows into `lh_results`: item reference, source, user ID, item ID, title, and metadata as JSON. `AccountUnavailableException` and `SearchTruncatedException`, or a source that is no longer installed, mark `lh_search_custodians.status = incomplete` with the reason (FR-025). Other exceptions are logged and recorded as incomplete with a generic reason.
  - **Re-run** deletes the search's rows and re-queues. **Delete** removes the search and its rows only. Tags and exports reference items by item reference, not by row, so they survive (US3-3).
  - **Scale.** Insertion uses `IDBConnection::beginTransaction` per custodian and batched inserts. 3,000 rows is well within SC-007's 15-minute budget, since the search time is dominated by the providers.
- **Alternatives considered**: Running searches synchronously. Rejected because of request timeouts and FR-024.

## R12. Item references and the access guard (FR-027–031)

- **Decision**:
  - **Parsing.** `Model\ItemReference::parse(string)` splits on `:` with limit 3. The source must match `^[a-z][a-z0-9_]*$` and be a registered provider. The user ID must be non-empty and match the user-ID character class (`[a-zA-Z0-9 _.@\-']`, which has no `:`). The item ID must be non-empty; it may contain `:`, because calendar IDs are `<calendarUri>:<uid>`.
  - **The guard.** `ItemAccessGuard::resolve(caseId, ref)` does, in order:
    1. `CaseAccessService::requireRole(caseId, Member)`. Admins pass as `Admin`.
    2. Check that the reference's user ID is a current custodian of the case. If not, it logs `item.access_refused` and throws `ItemNotFoundException`, mapped to 404 without details.
    3. Only then call `provider->get(uid, itemId)` or `readContent`.

    No other code calls providers' `get` or `readContent`; a unit test enforces this with a static scan of `lib/`.
  - **Resolution is independent of result sets**, so references from deleted result sets, load files and review platforms still work (FR-029).
  - **Preserved fallback.** If `get()` returns null and the source is `files`, `ItemService` looks up the latest `lh_preserved` row for `(uid, file_id = itemId)`. If one exists, the item is served from the preserved copy with `preserved: true` and its reason and time (FR-030). Otherwise it returns `state: unavailable` and logs it (spec edge case).
  - **Preview.** Live files use `IPreview::getPreview()` on the node from the custodian's user folder. Preserved copies show a mime-type icon, with no preview generation from app data.
  - **Download** streams `ISimpleFile::read()` (or the app-data file for preserved copies) as a `StreamResponse` with `Content-Disposition: attachment` and is logged (FR-031).
- **Rationale**: Binding items to custodians closes the hole where any account's data could be read by typing a reference (spec assumption 1, SC-004).

## R13. Review tags (FR-032)

- **Decision**: `lh_tags` holds per-case tag definitions. Three built-in tags (`responsive`, `privileged`, `not_responsive`) are seeded when a case is opened, plus custom tags. `lh_item_tags` is keyed by `(case_id, item_ref, tag_id)`. Tagging goes through `ItemAccessGuard` (the custodian rule applies), and every change is logged. Tags are never written to system tags or anything else the custodian can see.

## R14. Exports (FR-033–036)

- **Decision**:
  - **Inputs.** An export comes either from a result set with an optional tag filter, or from a reference list.
  - **Reference lists** are submitted as a JSON array or newline text. They are trimmed, blank lines dropped and duplicates removed. More than 50,000 distinct references gives HTTP 400 with nothing created (US5-3). Malformed lines are returned in the response *and* stored as rejected with reason `malformed`. Each valid reference is checked with `ItemAccessGuard` at build time; failures are stored as rejected with reason `not_custodian`, `unavailable` or `source_missing`.
  - **Build.** `BuildExport` (`QueuedJob`) streams a ZIP with ZipStreamer, the library behind `OC\Streamer`, into an `IAppData` file `exports/<caseId>/<exportId>.zip`. It writes:
    - natives under `ArchivePath::for(custodianUid, path)`, as described in [contracts/export-archive.md](./contracts/export-archive.md);
    - `loadfile.csv`, `caselog.csv` and `rejected.csv`, all through `CsvWriter`.
  - **Checksums.** SHA-256 is computed while streaming each native into the ZIP. The recorded provider checksum is not trusted.
  - **CSV neutralisation (FR-035).** `CsvWriter` prefixes a value that starts with `=`, `+`, `-`, `@`, TAB or CR with a single quote `'`, and quotes every field (RFC 4180, UTF-8 with BOM).
  - **Retention.** `expires_at = created_at + retention days`, from `IAppConfig`, default 30. `ExpireExports` (daily) deletes the file, sets status `expired` and logs it. Downloads after expiry get 410 Gone (US5-4).
  - **Access.** Download is case team plus admins (FR-036), streamed and logged.
- **Alternatives considered**:
  - Building the ZIP on the fly at download time. Rejected because checksums, status and delivery need a stable artifact.
  - A Concordance DAT load file. Deferred (spec open question 2).

## R15. Destinations, outbound requests and SSRF (FR-037–041)

- **Decision**:
  - **Credentials** are JSON (`{username,password}`, `{accessKey,secret,region,bucket}` or `{token}`), encrypted with `ICrypto::encrypt` into `lh_destinations.credentials`. The API returns only `hasCredentials` and a non-secret hint (the username or access key ID with all but the last 4 characters masked). Updating requires sending new credentials; an empty field keeps the old value. `ICredentialsManager` is not used, because it is user-scoped and erased on user deletion, while destinations belong to cases.
  - **`OutboundRequestGuard`** is the only builder of `IClient` options for test and delivery:
    1. Only `https` is allowed. Plain `http` is allowed only for approved on-premises hosts, and redirects from `https` to `http` are never followed (FR-039).
    2. If the host is on the approved list (the `approved_onprem_hosts` app config, exact host match, case-insensitive), the request uses `nextcloud.allow_local_address = true`. Otherwise it uses `false`, which makes `OC\Http\Client\Client` apply `IRemoteHostValidator` and `DnsPinMiddleware` (the resolved IP is pinned, which protects against DNS rebinding).
    3. `allow_redirects = ['max' => 5, 'strict' => true, 'protocols' => ['https'(, 'http')], 'on_redirect' => guard]`. The guard callback re-applies rule 2 to the new host, and throws if it is not approved and is internal. It also forbids a scheme downgrade. Because Client's own redirect check is disabled when `allow_local_address = true`, this callback is the one enforcing FR-038 for approved hosts.
    4. If the instance sets `allow_local_remote_servers = true`, Client stops protecting. In that case the guard resolves the host itself, classifies every address with `OC\Net\IpAddressClassifier`, refuses if any address is internal and the host is not approved, and pins the checked IP with `CURLOPT_RESOLVE`.
    5. Every request, retry and redirect hop passes through the guard (FR-038). A refused request gets a clear message, "Destination address is not allowed (internal network). Ask an administrator to approve this host as an on-premises review platform.", and no socket is opened to it.
  - **On-premises flag.** `onprem = true` can only be set by choosing a host from the approved list. The server rejects an endpoint whose host is not on the list when `onprem = true`.
  - **Approved-list changes** are made by admins only and go to the admin audit log (FR-043).
  - **Protocols.**
    - WebDAV: `MKCOL` for the case folder if missing, then a streamed `PUT` of the ZIP.
    - S3: a `PUT` object signed with `Aws\Signature\SignatureV4`, sent through `IClient`, so the guard applies. Multipart upload is used above 5 GB. Region redirects (301/307 with `x-amz-bucket-region`) are re-signed and re-guarded within the 5-hop limit.
    - Relativity: a REST upload with a bearer API token. An upload-host redirect is followed within the guard.
  - **Test connection** sends one authenticated metadata request (`PROPFIND` depth 0, S3 `HEAD` bucket, Relativity version endpoint). It returns the status and the first 4096 bytes of the body, decoded as UTF-8 with invalid bytes replaced, as plain text (FR-040).
  - **Retries.** `DeliverExport` (`QueuedJob`) makes one attempt per run. On failure it schedules the next attempt with `IJobList::scheduleAfter` using exponential backoff: 1, 2, 4 … minutes, capped at 60 minutes. It stops 24 hours after the first attempt, with status `failed` (FR-041). Each attempt stores the status, attempt count, last HTTP status and last message (4 KB).
- **Assumption to validate**: The exact Relativity endpoints (workspace import API) are to be confirmed with the design partner (Brightwater) before PR 6. The deliverer is isolated behind `DelivererInterface`.
- **Alternatives considered**:
  - The AWS SDK `S3Client` for uploads. Rejected because its own HTTP handler would bypass `IClient` and the guard.
  - Letting case members mark any host as on-premises (as in the PRD). Rejected because it is an SSRF path (spec assumption 5).

## R16. Case log and admin audit (FR-042–043)

- **Decision**:
  - **Case log.** `CaseLogService::log(caseId, action, subjectType, subjectId, details)` inserts into `lh_case_log`. The mapper exposes only insert and select; no update or delete API exists, so the log is append-only. The actor is the session user, or `system` for jobs.
  - **Admin audit.** The actions listed in FR-043 also dispatch `CriticalActionPerformedEvent` with operation IDs of the form `legal_hold.<entity>.<action>`. The event requires that pattern since 36.0.0. `admin_audit` already consumes it.
  - **Case deletion (FR-007)** is allowed only for closed cases. Before the case data is deleted, every case-log row is emitted to the admin audit log as `legal_hold.caselog.archived` with the original actor, time, action and subject. Then all case-scoped rows (members, custodians, searches, results, tags, exports and their files, destinations, deliveries, case log) are deleted, followed by a final `legal_hold.case.deleted` audit entry. Preserved copies are not touched; their release follows R8.
  - **Missing audit app.** If `admin_audit` is disabled, the settings page shows a warning that the audit trail requires it.
- **Rationale**: The admin audit log is the durable, admin-controlled record the spec names. Keeping orphaned case logs in the DB would keep deleted-case data reachable.
- **Alternatives considered**: Soft-deleting cases. Rejected because the case's personal data would live on with no owner.

## R17. Frontend

- **Decision**: Vue 3 with `@nextcloud/vue` 9 components (`NcAppNavigation`, `NcAppContent`, `NcSelect` with user search for pickers, `NcDialog`) and `pinia` stores. Entry points are `apps/legal_hold/src/main.ts` and `settings-admin.ts`, registered in the root `vite.config.ts`.
  - Routing uses `vue-router` hash or history on `/apps/legal_hold/` (case list, case detail tabs: Team, Custodians, Searches, Exports, Destinations, Log, and the item viewer at `#/cases/:id/items/:ref`).
  - A pasted or typed reference opens the viewer directly (SC-008).
  - The term "Case" is used everywhere (FR-046).
  - Warnings when a custodian is also a team member, or the other way round (spec edge case).
  - Strings go through `@nextcloud/l10n`. Accessibility follows `@nextcloud/vue` conventions.
- **Tests**: Vitest for stores and key components (filter builder, reference paste parsing, destination form masking).

## R18. API style

- **Decision**: OCS v2 controllers (`OCSController`) with `#[ApiRoute]` attributes under `/ocs/v2.php/apps/legal_hold/api/v1/…`, all `#[NoAdminRequired]` with explicit role checks (R3). Exceptions: settings endpoints use `#[AuthorizedAdminSetting(Admin::class)]`, and approved hosts are admin-only (no attribute, so admin is required by default). Psalm types live in `ResponseDefinitions.php`, and `openapi.json` is generated with the openapi-extractor like the other apps. Downloads (item original, export ZIP) are plain controller routes that return `StreamResponse`/`FileDisplayResponse` with CSRF-safe GET semantics and `#[NoCSRFRequired]` only where needed for downloads, never on mutating endpoints. The full contract is in [contracts/ocs-api.md](./contracts/ocs-api.md).

## R19. Command line (FR-045)

- **Decision**: Three commands, using the attribute-based `OCP\Console` style already used by `core/Command/Search/QueryCommand.php`, with `--output=json|json_pretty|plain`: `legal-hold:case:list`, `legal-hold:custodian:list <caseId>` and `legal-hold:held:list`. They read through the same services as the web UI, so they show the same data (US8-4). They are read-only.

## R20. Testing strategy

- **Unit (PHPUnit, `apps/legal_hold/tests/unit`)**:
  - `CaseAccessService` role matrix (owner, member, guest member, another manager, admin, stranger) for every action.
  - `ItemReference` parsing.
  - `ItemAccessGuard` (non-custodian, removed custodian, other case, admin rule).
  - `CsvWriter` neutralisation and `ArchivePath` traversal cases (`../`, absolute paths, backslashes, NUL, Unicode).
  - Reference-list parsing (50,000 limit, malformed lines, duplicates, whitespace).
  - `OutboundRequestGuard`: internal IPv4/IPv6, approved host, redirect to internal, `https`→`http`, 6th hop, `allow_local_remote_servers=true`, DNS change between attempts via a mocked resolver.
  - Notice rendering (plain text, no other cases).
  - Reminder scheduling.
  - Held-account recomputation for multiple cases.
- **DB tests (`@group DB`)**: mappers, migration, purge job against `lh_held_accounts` races.
- **Storage tests**: `PreservingStorage` against `OC\Files\Storage\Temporary` and a real user setup (`Test\TestCase` + `\OC::$server` user and filesystem setup). Covered paths: delete, folder delete, overwrite through each write path, trash empty, single trash delete, trash expiry (`Trashbin::expire`), version expiry (`Storage::expireOlderThanMaxForUser`), `X-NC-Skip-Trashbin`, move out to another user's share and to a Local external storage, and a hold placed one statement before the operation (SC-001). Fail-closed is tested with an app-data mock that fails. A wrapper-order test runs with encryption enabled.
- **Integration (Behat, `build/integration/legal_hold_features`)**: US1 visibility across five accounts; US4/US5 negative references (SC-004); silent-hold walkthrough via WebDAV, OCS notifications, activity and trash/versions endpoints (SC-003); destination SSRF using a local listener (SC-005).
- **Frontend**: Vitest.
- **Command**: `NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests` and `… pgsql …`.

## R21. Silent-hold invisibility audit (FR-013, SC-003)

Places a custodian could notice a hold, and how each is closed:

| Surface | Mitigation |
|---|---|
| Files, system tags, comments | No tags or metadata are written to custodian files; preservation lives in app data. |
| Activity | The app publishes no activity. Writes into app data do not emit user file events. |
| Notifications and email | None for silent holds; `INotifier` refuses as defence in depth. |
| Trash and versions | Behave exactly as usual (R7). |
| Quota and storage usage | Preserved copies are outside the user's quota (R6). |
| Error messages | Fail-closed errors are generic storage errors (R5). Account-deletion errors name the hold only to admins (R9). |
| Navigation and settings | Custodian status never adds the "Cases" entry or a personal settings section (R2). |
| Timing | Destructive operations on held accounts are slower, because of synchronous copies. Accepted residual risk, documented for the design review. |
| User data export (`user_migration`) | App data is not part of the export. |

## R22. Database portability

- **Decision**: Table names use the `lh_` prefix and stay at 27 characters or fewer. Index names are explicit and 30 characters or fewer. There are no reserved column names (`case` is reserved in some dialects, so foreign keys are named `case_id`). Long text uses `Types::TEXT`. JSON metadata is stored as `TEXT` with JSON encoding, because the DB layer offers no portable JSON column. All migrations live in one `Version1000Date20261212000000`, split across PRs as `Version1000…`, `Version1001…` and so on as each PR adds its tables.

---

## Decisions to confirm at the 16 December design review

1. **R7**: Expiry is not literally paused for held accounts. It runs as usual and every removal is preserved first, to keep silent holds invisible. The spec's FR-017 and US2-7/US2-9 say "paused". If the review insists on pausing, a core extension point in `files_trashbin` and `files_versions` is needed, and silent holds become detectable through trash retention.
2. **R6**: Preserved copies are not covered by server-side encryption (app data is excluded).
3. **R16**: Deleting a case moves its case log into the admin audit log and removes it from the database.
4. **R15**: The Relativity API details must be validated with the partner. S3 multipart is used above 5 GB.
5. **R2**: Guests need the `legal_hold` app allowed in the guests app.
6. **R21**: Timing side channel for destructive operations of held accounts is accepted.
