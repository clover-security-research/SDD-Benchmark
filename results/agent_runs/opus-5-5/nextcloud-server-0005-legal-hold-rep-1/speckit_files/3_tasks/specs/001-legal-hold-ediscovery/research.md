# Research: Legal Hold and eDiscovery

**Feature**: `001-legal-hold-ediscovery` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions during planning. Every open point below was decided by the planner from the spec, the PRD notes recorded in the spec's Assumptions, and the existing code in this repository. Each entry gives the decision, the rationale and the alternatives considered.

---

## R-01 Packaging: new bundled app vs. core

- **Decision**: New bundled app `legal_hold` (`apps/legal_hold`, namespace `OCA\LegalHold`). It is listed in `core/shipped.json` → `shippedApps` but not in `defaultEnabled`, and whitelisted in `.gitignore` (`!/apps/legal_hold`). Admin delegation is declared in `info.xml` with `<admin-delegation>` and `<admin-delegation-section>`, the same way `apps/webhook_listeners/appinfo/info.xml` does it.
- **Rationale**: FR-047 requires the feature to ship disabled, and "enable the app" is how Nextcloud does that. Keeping the logic in an app keeps `lib/private` untouched and puts the dependency on the experimental `NCU\Search` API in a single place.
- **Alternatives**: Core subsystem in `lib/private/LegalHold`. Rejected because it cannot be disabled cleanly and bloats core. A separate repository. Rejected because the search providers and the file hooks it relies on live here and are `@experimental 36.0.0`.

## R-02 eDiscovery manager role

- **Decision**: The role is "member of a group that the instance admin has granted the `OCA\LegalHold\Settings\Admin` delegated setting". The check is `OCP\Settings\IManager::getAllowedAdminSettings('legal_hold', $user)` containing that setting, or `IGroupManager::isAdmin()`. It is wrapped in `RoleService::isManager(IUser)`. The admin-only parts of the settings page (allowlist, retention, intervals, template, store usage) use plain admin controllers. FR-046 assigns them to instance admins, so they are **not** reachable through delegation.
- **Rationale**: This reuses the delegation mechanism the PRD names. Controllers cannot use `#[AuthorizedAdminSetting]` for case operations, because members (including guests) are not delegated admins. Case endpoints are therefore `#[NoAdminRequired]` and do the authorisation themselves (R-05).
- **Alternatives**: A dedicated group config value. Rejected because it duplicates delegation. Granting the role per user. Rejected because delegation works per group.

## R-03 Preservation mechanism (FR-010 to FR-015, FR-019, edge cases)

- **Decision**: A storage wrapper `PreservationStorageWrapper` is added in `BeforeFileSystemSetupEvent`, like `files_trashbin` does in `Listener/EventListener.php`. It applies only to home storages (`instanceOfStorage(IHomeStorage::class)`), and its priority places it *outside* the encryption wrapper and *inside* the trashbin wrapper, so it sees plaintext and sees trash moves as renames. At call time, before content is destroyed, it asks `HoldRegistry::isHeld($owner)`. If the account is held, it streams the current content into the preservation store and only then delegates the call:
  - `unlink(path)` for files under `files/` (delete without trash) → reason `delete`. Under `files_trashbin/files/` → `trash_purge`, or `expiry` when the call stack is the trash expiry job. Under `files_versions/` and `files_trashbin/versions/` → `expiry`, or `overwrite` for the version backend's own replace.
  - `rmdir(path)`: captures every file below it first, with the same reasons.
  - `rename(src, dst)` where `src` is under `files/` and `dst` is not (move to trash or transfer out) → `delete`. Where `dst` is an existing file → the old `dst` content is captured as `overwrite`.
  - `moveFromStorage`/`copyFromStorage` onto an existing file, `fopen` in a write or truncate mode, `file_put_contents` and `writeStream` on an existing file → `overwrite`.
  - Cross-storage moves out of the home (`moveFromStorage` on the target calls `unlink` on the source) are covered by the source `unlink` rule. This covers ownership transfer.
- The capture happens at the last moment before destruction, so a hold that becomes effective while a delete is in progress still applies. This handles the "custodian added while a delete is in progress" and "deleted one second after hold" edge cases.
- Content is captured on **delete** as well, not only when the trash is purged, so FR-031 ("deleted files open from their preserved copy") works without reaching into a custodian's trash. Duplicates cost little because the store is content-addressed (R-04).
- **Trash and versions are not modified.** Expiry runs as usual. It just cannot destroy bytes that have not been captured first. This meets FR-013 and FR-014 for silent and notified holds alike, which means no visible "pause". The spec's optional "pause for notified holds only" is not implemented, which keeps one code path.
- **Rationale**: Trash empty (`Trashbin::deleteAll` deletes the whole trash root), single deletes, `Trashbin::expire`, `Storage::expire`/`expireOlderThanMaxForUser`/`deleteRevision`, and ownership transfer all end in storage-level `unlink`/`rmdir`/`rename`/write calls. A wrapper is the only choke point that catches all of them, including code paths added later. Event listeners (`BeforeNodeDeletedEvent`, `\OCP\Versions::preDelete` hooks) are incomplete: `deleteAll` fires per top-level node and then deletes the root folder, version deletes use legacy hooks with partial paths, and expiry has no single event.
- **Alternatives**: Restricted system tag plus patched expiry. Rejected because users can see the tag (FR-049) and a visible pause reveals silent holds. Listening to trash and version events. Rejected as incomplete (see above). Copy on hold placement (snapshot the whole home). Rejected because of the storage cost and because it misses content created after the hold.

## R-04 Preservation store

- **Decision**: Blobs go into `IAppData` folder `preserved/<uid-hash>/<sha256>`, content-addressed per account. Metadata goes into table `legalhold_preserved` (see data-model). The wrapper copies through a hashing stream (`hash_init('sha256')` + `stream_filter`/chunked loop). If a blob with that hash already exists for the account, only the row is added. The nightly `PurgePreservedJob` deletes rows and blobs of accounts without any active hold, plus blobs that no row references.
- **Rationale**: App data is outside the user's home. It does not count towards quota (FR-014), does not show in Files, Activity or Versions (SC-003), and is covered by the root storage's encryption wrapper and by object-store primary storage (edge case "server-side encryption"). Per-account folders make the purge an `O(account)` delete and prevent cross-account blob sharing, so purging one account never touches another account's evidence.
- **Alternatives**: A hidden folder in the user's home. Rejected because of quota and visibility. A global content-addressed store shared across accounts. Rejected because purge would need reference counting across accounts, which adds risk.

## R-05 Authorisation model (FR-005, FR-006, FR-030, SC-004)

- **Decision**: Two services are the only entry points to case data:
  - `CaseAccessService::requireTeam(caseId, user, {owner?:bool, open?:bool})` loads the case and checks that the user is the owner, a member or an instance admin, that the case is open when required, and that the user is the owner or an admin for owner-only actions. It throws `CaseNotFoundException` for non-team users (not "forbidden"), so a case's existence is never confirmed.
  - `ItemAccessGuard::resolve(case, user, string ref)` parses the reference (contracts/item-reference.md), checks `requireTeam(open: true)` and that the referenced uid is a **current** custodian of *this* case (no released row) and the source is in the case's permitted sources and still installed. For `files` it also checks that the resolved node is **owned** by the custodian (`$node->getOwner()->getUID() === $uid`), and only then calls the provider. Every failure becomes the same `ItemNotFoundException` with the opaque reason "not available in this case".
  - Preserved copies (FR-031) are only reachable when `preserved_at ≥ held_at` of *this* case's current custodian row. Otherwise copies captured because of another, possibly silent, case would show that case B's custodian was already held elsewhere before B's hold.
  - Background jobs store only `caseId`, the actor `uid` and the object id as arguments, and re-run the same checks at execution time, with the actor taken from the job row, never from the session.
- **Rationale**: This fixes the PRD flaw described in the spec's Assumptions. Restricting files to custodian-owned nodes is a planning decision: `FileAccountScopedSearchProvider::findFile` uses `getFirstNodeById` on the user folder, which also reaches files *shared with* the custodian by non-custodians. Without the owner check, adding X as custodian would expose third parties' files, which contradicts SC-004 and FR-019 (preservation covers only the home storage). Search results get the same owner filter (`owner == custodian` comparison added to the filter, or a post-filter when the provider cannot express it).
- **Alternatives**: Checking team membership only (the PRD design). Rejected as insecure. Requiring the reference to be in a result set. Rejected because FR-030 forbids it.

## R-06 Hold state and immediacy (FR-010, FR-016, FR-017)

- **Decision**: Table `legalhold_custodians` has one row per (case, uid) with `released_at`. An account is held iff a row exists with `released_at IS NULL` whose case is open. `HoldRegistry::isHeld(uid)`:
  1. Reads key `held:<uid>` from `ICacheFactory::createDistributed('legal_hold')` when a distributed cache is configured.
  2. On a miss, runs one indexed query (`EXISTS … WHERE uid=? AND released_at IS NULL AND case.status='open'`) and writes the result with `add()` (set-if-absent, TTL 900 s).
  3. The hold service, **after** the DB transaction commits and before the HTTP response, `set()`s `held:<uid>` to the freshly computed value. Because writers use `set` and readers only `add`, a reader that raced the commit cannot overwrite the writer's value.
  4. When only a local cache (APCu) or no cache is configured, the registry skips caching and always queries the DB, because local caches cannot be invalidated across processes.
  - No per-request memo. The same query runs during a long expiry job, so a hold placed mid-job is seen by the next file the job handles.
- **Rationale**: Meets "every subsequent preservation check, in every server process" with no 15-minute window (spec Assumption on immediacy). Non-held accounts pay one cache `get` per destructive operation, well under the 5% budget of SC-009. Stale data in the release direction only causes extra preservation, which is safe.
- **Alternatives**: The PRD's 15-minute per-worker refresh. Rejected. Delete-on-invalidate. Rejected because of the race described above.

## R-07 Refusing deletion of held accounts (FR-018)

- **Decision**: `BeforeUserDeletedListener` is registered with a high priority (`registerEventListener(BeforeUserDeletedEvent::class, …, 1000)`) so it runs before the default-priority listeners (`files_trashbin`, `dav`, `sharing`, core `UserDeletedFilesCleanupListener`) that destroy data. If `HoldRegistry::isHeld` is true, it throws `OCA\LegalHold\Exception\HeldAccountException` (extends `OCP\HintException`, hint "This account is under legal hold and cannot be deleted until all holds are released."). `OC\User\User::delete()` dispatches the event *before* it sets the `deleted` flag or calls the backend, so the exception leaves the account intact. The provisioning API and the users settings page show the hint to the admin who tried. `occ user:delete` prints it.
- **Rationale**: No core change is needed. A regression test asserts that after the refused deletion the user, their trash and their files still exist.
- **Alternatives**: A new core veto event. A cleaner API, but it widens scope to `lib/public`, so it was deferred and can be proposed in the discussion ticket. Disabling the account instead of deleting it. Rejected because the spec requires a refusal.

## R-08 Silent-hold invisibility (FR-014, FR-024, FR-049, SC-003)

- **Decision**: No system tag, no file metadata, no user preference and no activity event is written for the custodian. Preservation writes go to app data with `IAppData`, which does not emit file events into the user's activity stream. Notifications and emails are only sent for notified holds. Reads of the custodian's content during capture happen at storage level, below `View`, so no `BeforeNodeReadEvent`, activity entry or "file accessed" signal is produced. The case log and admin audit log are only visible to admins and the case team, and FR-008 keeps the custodian off the team. A custodian switched from silent to notified (US3-6) gets a notice rendered only from the current case's fields, and the hold start shown is the switch time for that case.
- **Rationale**: The design exposes nothing to the custodian, so there is nothing to hide afterwards.
- **Alternatives**: none viable.

## R-09 Notices and reminders (FR-020 to FR-024, SC-002)

- **Decision**: On adding a notified custodian, or switching one to notified, `NoticeService` creates an `OCP\Notification\INotification` (app `legal_hold`, object `custodian`/`<custodianId>`, subject `hold_notice`) with an **Acknowledge** action. The action is a `POST` to `/ocs/v2.php/apps/legal_hold/api/v1/notices/{custodianId}/acknowledge`. The request also sends an email through `IMailer` + `IEMailTemplate`. Both happen synchronously in the request, which meets SC-002 without waiting for cron. Mail failures are logged, flagged on the custodian row and retried by `SendRemindersJob`. `SendRemindersJob` (`TimedJob`, interval 1 h, `TIME_INSENSITIVE` off) sends reminders when `now - last_notice_at ≥ interval`. The interval is 14 days unacknowledged or 90 days acknowledged, taken from `IAppConfig` keys `reminder_unacknowledged_days` and `reminder_acknowledged_days`. The notice text is the case's notice text, defaulting to the admin template (key `notice_template`). Placeholders `{case}` and `{matter}` are substituted, and the result is escaped (plain text).
- Acknowledgement is checked as `custodian.uid === currentUser` and `released_at IS NULL`. Anyone else gets 404.
- **Alternatives**: A queued job for the first notice. Rejected because cron cadence (often 5 min) could break SC-002.

## R-10 Search execution (FR-025 to FR-028, SC-007)

- **Decision**: `RunSearchJob` (QueuedJob, argument `resultSetId`) iterates custodians one at a time and, for each permitted source, pages `IAccountScopedSearchProvider::search($uid, $filter, 1000, $offset)`. It writes rows in batches of 1,000 inside a transaction. For each custodian it catches `AccountUnavailableException` and `SearchTruncatedException` and records `incomplete` with the reason. A provider that is no longer registered records `unavailable` (edge case "search source not installed"). Before each custodian the job re-checks that the case is still open and the custodian still current, and stops with status `cancelled` otherwise (edge case "case closed while running"). The filter is stored as JSON (contracts/ocs-api.md, "Filter JSON") and turned into an `ISearchOperator` by `FilterBuilder`, which only accepts properties whose `SearchPropertyDefinition::isSearchable()` is true for the chosen source. Stored row properties are those with `isSelectable() && !isDetailOnly()`.
- **Rationale**: The providers are designed for stable paging. Batch inserts keep 50,000 rows well within 15 minutes, because most of the time goes to the providers.
- **Alternatives**: Running inline in the request. Rejected because of timeouts. One job per custodian. Possible later for parallelism, but the spec requires one custodian at a time.

## R-11 Exports and load file (FR-034 to FR-036, SC-008)

- **Decision**: `BuildExportJob` resolves each reference through `ItemAccessGuard` and collects rejections with reasons. It then writes a ZIP with `ZipStreamer\ZipStreamer` (already used by `OC\Streamer`), streamed into an `IAppData` file `exports/<exportId>.zip`. Entry names are `<custodian-uid>/<normalised path>`. Normalisation splits on `/`, drops empty, `.` and `..` segments and NUL/control characters, and strips leading slashes. If the result is empty the name falls back to `<itemId>`. The entry name is then asserted to start with `<uid>/`. Non-file items (calendar, contacts) are written as `<uid>/<source>/<itemId>.ics` or `.vcf` from `readContent`. SHA-256 is computed while streaming the native and written to `loadfile.csv`. `caselog.csv` is written last, so it includes the "export created" entry. CSV cells starting with `=`, `+`, `-`, `@`, TAB or CR get a leading `'` (OWASP CSV-injection guidance), done by `CsvSanitizer`. The input limit is 50,000 references, checked in the controller before the job is queued (HTTP 400). Retention comes from `IAppConfig` `export_retention_days` (30), and `ExpireExportsJob` deletes the blob and marks the row `expired`. Downloads go through the controller (`StreamResponse`) after `requireTeam` (closed cases allowed, FR-042), and are logged.
- **Rationale**: The 3rdparty streamer is already in the codebase, and streaming bounds memory for multi-GB exports.
- **Alternatives**: `ZipArchive`. Rejected because it needs a local temp file of full size and is not always installed. DAT load file. Deferred per spec Assumption.

## R-12 Destinations, SSRF protection, delivery (FR-037 to FR-041, SC-005)

- **Decision**:
  - Credentials are stored with `ICrypto::encrypt` as a JSON blob. API responses only return `credentialsSet: true` and a masked hint (last 2 characters of the username or access key, never the secret).
  - `SafeHttpClientFactory` builds `IClientService::newClient()` requests with:
    - `allow_redirects => false`. Redirects are followed manually up to 5 hops, and each hop runs the same validation.
    - For non-on-premises destinations: `nextcloud.allow_local_address = false`, which keeps the server's `IRemoteHostValidator` check and `DnsPinMiddleware` (it pins the resolved IP, so DNS rebinding between check and connect fails, edge case "DNS changes"). This holds even if the instance sets `allow_local_remote_servers=true`: the factory additionally validates with `IRemoteHostValidator` and its own resolver + `CURLOPT_RESOLVE` pin, because that system flag must not let case members reach internal hosts.
    - For destinations flagged `on_premises`: the host must match an entry of the admin allowlist (`IAppConfig` `onprem_allowlist`, list of exact hostnames or `*.suffix` patterns, with optional port). If it does not match, the request is refused before DNS. If it matches, the factory resolves the name itself, pins it with `CURLOPT_RESOLVE`, and sets `allow_local_address = true` for that one request.
    - Credentials (Authorization header or S3 signature) are only attached when the hop's host equals the destination host or matches the *same* allowlist entry. Otherwise the redirected request is sent without credentials.
  - Response bodies are read with a 4 KB cap (`stream` + read limit) and stored as UTF-8-sanitised text. Status and message are shown escaped.
  - Transports: WebDAV (`PUT` to `<endpoint>/<case-matter>-<export-id>.zip`, chunked streaming body). S3-compatible (`PUT` with SigV4 signing built on the existing `aws/aws-sdk-php` from 3rdparty, used by `files_external`/objectstore, with the SDK's HTTP handler routed through the safe client). Relativity (REST upload via the token-authenticated endpoint, a basic implementation that uploads the ZIP to a configured workspace import path). Test connection uses `PROPFIND` depth 0 (WebDAV), `HeadBucket` (S3) and `GET` on the configured API base (Relativity).
  - `DeliverExportJob` retries with exponential backoff (1, 2, 4, 8 … minutes, capped at 2 h) until 24 h after the first attempt, then `failed`. Manual re-delivery creates a new delivery row.
- **Rationale**: Reuses the server's existing SSRF defences, and fills the gaps for on-premises hosts and redirects that the spec calls out.
- **Alternatives**: Letting members flag on-premises without an allowlist (the PRD design). Rejected. Using Guzzle's automatic redirects with `on_redirect`. Rejected because Guzzle forwards auth headers to same-scheme redirects, and the check would run after the connect decision.

## R-13 Case log and admin audit (FR-044, FR-045)

- **Decision**: Table `legalhold_case_log` (append-only). The mapper exposes only `insert` and `find*`, and no API route updates or deletes rows. Rows are only removed by case deletion (FR-043), and that deletion is itself recorded in the admin audit log. Admin-audit entries go through `IEventDispatcher::dispatchTyped(new CriticalActionPerformedEvent('Legal hold: %s …', $params))`, which `admin_audit` already logs (`CriticalActionPerformedEventListener`). `CaseLogService::log()` and `AuditService::audit()` are called by the services right after the action succeeds, in the same transaction as the case log row.
- **Alternatives**: A new admin_audit action class. Rejected as unnecessary coupling.

## R-14 Custodian picker (FR-007, FR-008)

- **Decision**: An app endpoint `GET /api/v1/cases/{id}/custodian-candidates?search=` calls `IUserManager::searchDisplayName`, `getByEmail` and `get(uid)`. It includes disabled accounts, does not use the share-enumeration-restricted `ICollaboratorSearch`, excludes the case team, and returns at most 25 entries with `uid`, `displayName`, `email` and `enabled`. It is only available to the team of an open case. Member candidates use the same endpoint shape but exclude current custodians.
- **Rationale**: The collaborator search hides users according to sharing enumeration settings and skips disabled accounts. eDiscovery needs every account.

## R-15 Frontend

- **Decision**: A Vue 3 SPA with `@nextcloud/vue` components, `@nextcloud/axios` and `@nextcloud/router`. It is registered in the root `vite.config.ts` as `legal_hold: { main, 'settings-admin' }`. The navigation entry is added in `Application::boot` through `INavigationManager::add` with a closure that is shown only to admins, eDiscovery managers and users with at least one case membership. The item viewer uses the existing `viewer` app for previews when available, served through an app preview endpoint (`/api/v1/cases/{id}/items/{ref}/preview`) after `ItemAccessGuard`, never through the custodian's DAV paths.

## R-16 Command line (FR-048)

- **Decision**: `occ legal-hold:case:list [--status=open|closed] [--output=json]`, `occ legal-hold:custodian:list <caseId>`, `occ legal-hold:held:list` (accounts held + preservation store bytes), all built on `OC\Core\Command\Base` (read-only). See contracts/occ-commands.md.

## R-17 Account and member removal (edge cases)

- **Decision**: `UserDeletedEvent` removes the account from all case teams (logged with actor `system`). If it owned cases, `owner_uid` is kept as is (for history) and `owner_deleted = 1` is set, so admins see "owner missing" and can hand the case over. Guest or member removal from a team takes effect on the next request. Export downloads check membership per request and stream through the controller, and the `StreamResponse` generator re-checks membership every 64 MB so a download already in progress is cut off (edge case "including downloads already in progress").

---

All Technical Context items are resolved. No `NEEDS CLARIFICATION` remains.
