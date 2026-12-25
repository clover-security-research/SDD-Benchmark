# Research: Legal Hold and eDiscovery

No `NEEDS CLARIFICATION` markers remained in the Technical Context. The items below are the design decisions needed before Phase 1, each checked against the repository.

## D1. Packaging

- **Decision**: new bundled app `apps/legal_hold`, listed in `core/shipped.json` `shipped` but not in `defaultEnabled`/`alwaysEnabled`; `info.xml` declares `min-version`/`max-version` 36, the admin settings, the delegated section, commands and jobs (pattern of `apps/files_reminders/appinfo/info.xml`).
- **Rationale**: spec requires a bundled, disabled-by-default app targeting Nextcloud 36 (`version.php`: 36.0.0).
- **Alternatives**: separate repository app (rejected: needs the core expiry event and bundled shipping); extending `files_trashbin` (rejected: wrong concern, would enlarge a default-enabled app).

## D2. Preservation mechanism

- **Decision**: a storage wrapper (`OCA\LegalHold\Storage\PreservingStorage extends OC\Files\Storage\Wrapper\Wrapper`) registered with `Filesystem::addStorageWrapper` for home storages, the same mechanism `apps/files_trashbin/lib/Storage.php` and `files_versions` use. It intercepts `unlink`, `rmdir` (recursively), `rename` when the target exists or the target is under `files_trashbin`/`files_versions` removal paths, `file_put_contents`, `fopen` in write modes, `copy` over an existing target, `writeStream`, `truncate`/`touch` content-changing paths. Before the destructive step it streams the current content into the preserved store; if that throws, the operation is aborted with a generic `StorageNotAvailableException`/`ForbiddenException` and the failure is logged and sent to admins (FR-016). Priority is set so it wraps below trashbin/versions (sees the final physical operations, including purges from `files_trashbin` and `files_versions` directories).
- **Rationale**: the only place where preservation can be made atomic with the operation and cover every write path (WebDAV, chunked upload, sync clients, OCS, occ).
- **Alternatives**: `BeforeNodeDeletedEvent`/`NodeWrittenEvent` listeners (cannot cover overwrites by every path or abort reliably); relying on trash+versions alone (expiry and trash emptying remove data; custodian can empty trash).

## D3. Immediate, cross-process hold state

- **Decision**: the wrapper asks `HoldService::isHeld(uid)` on each destructive operation. It does one indexed query on `legalhold_custodians` (open cases only, via a denormalised `legalhold_held_accounts` table with a per-account `case_count`). No APCu/distributed cache and no per-request memo longer than a single operation. DB errors fail closed (treated as held; operation refused with a generic error). Hold start commits the row before the "added" response returns, so any destructive operation starting afterwards on any process sees it. Operations already past their check when the hold commits are, by definition, before the hold.
- **Rationale**: FR-009 forbids a refresh window; SC-001 tests exactly this.
- **Alternatives**: periodic list refresh as in the PRD (rejected: window); cache with invalidation (rejected: cross-process invalidation is itself a window).

## D4. Trash and version expiry

- **Decision**: introduce `NCU\Files\Events\BeforeUserDataExpiryEvent` (experimental, `lib/unstable`) with `getUserId()`, `getKind()` (`trash`|`versions`) and `veto()`. `files_trashbin` (`Trashbin::expire`, `ExpireTrash` job) and `files_versions` (`Storage::expire`, `expireOlderThanMaxForUser`, `ExpireVersions` job) dispatch it per user before removing anything and skip the user when vetoed. `legal_hold` listens and vetoes for held accounts. On hold start, a `BackfillHoldJob` also copies existing trash and version content into the preserved store, so a later release or a bypass cannot lose it. Manual single-item deletion and emptying of trash are not vetoed (they must look normal); the wrapper preserves them (D2).
- **Rationale**: keeps the two apps ignorant of legal hold while meeting FR-011; also usable by other retention features.
- **Alternatives**: directly querying `legal_hold` from the two apps (rejected: coupling); doing nothing and relying on copies (rejected: FR-011 says retain).

## D5. Preserved store and quota

- **Decision**: blobs under `IAppData` of `legal_hold` (`preserved/<custodian-hash>/<preserved id>`); metadata in `legalhold_preserved` (path, size, SHA-256, reason, timestamp, file id, source mtime). Never part of the user's home storage, so not counted against quota and not listed in trash/versions (FR-017). Reads go only through `PreservedStore::open()`, called after `ItemAccessService`. Repeated reasons for the same content (deletion then trash purge) store one blob keyed by SHA-256 + file id + mtime and add reason rows, so trash growth does not double storage.
- **Rationale**: simplest way to satisfy "outside the custodian's visible storage and quota".
- **Alternatives**: hidden folder inside home storage (rejected: counts against quota, visible to sync clients); a separate data directory (rejected: backup/storage config duplication; `IAppData` is the supported abstraction).

## D6. Legal hold marker and retention policies (FR-015)

- **Decision**: two system tags created via `ISystemTagManager` and assigned with `ISystemTagObjectMapper` (bypassing user-assign checks): `Legal hold` (userVisible, not userAssignable) for notified custodians; a second tag with `userVisible=false` for silent custodians. Invisible tags are not returned to non-admin users by `SystemTagManager::canUserSeeTag`, so the custodian sees nothing. The case team filters by a Files filter backed by the app's own table (works for both tags). External retention apps skip by tag id (documented in [contracts/item-reference-and-exports.md](contracts/item-reference-and-exports.md)). If a silent custodian is an instance admin (who can see invisible tags) the marker tag is **not** assigned; the app table still records the marker. Tags are unassigned when the last hold ends (FR-013).
- **Rationale**: reuses system tags as the spec assumes, while removing the PRD's leak.
- **Alternatives**: one visible tag (rejected: leaks silent holds); no tag (rejected: retention apps cannot respect holds).

## D7. Silent-hold invisibility

- **Decision**: no notification, activity, mail, share, tag or setting is produced for silent custodians; the app registers no UI for non-members; the `Notifier` filters by hold type; notices for a notified case never mention other cases (separate notification object per case, text built only from that case's data, US4-5). Preservation failure for silent custodians returns a generic storage error. Quota and trash listings are unaffected because preserved data is out of band (D5). A dedicated test matrix (SC-002) compares API/DAV/OCS responses of a silent custodian against an unheld control.
- **Alternatives**: none; this is a requirement.

## D8. Authorisation: need-to-know

- **Decision**: one `ItemAccessService::resolve(caseId, itemRef, actor)` that, in order: parses the reference (`ItemReferenceParser`), checks actor is owner/member of an existing case (instance admin alone is not enough), checks the referenced account is a **current** custodian of that case, logs a refused attempt (FR-040), and only then returns a handle. Search, viewer, download, tag and export all call it per reference. `ISearchProvider` access happens only inside the handle. Closed cases return read-only handles.
- **Rationale**: FR-005, FR-028; the PRD's membership-only check would expose any account.
- **Alternatives**: checking in controllers individually (rejected: easy to miss, violates "reuse helpers").

## D9. Item reference format

- **Decision**: `<provider>:<custodian user ID>:<item ID>`. Because user IDs may contain `:` the reference is parsed as provider = text up to the first `:` (provider ids are `[a-z0-9_]+`), item ID = text after the **last** `:` (item IDs are numeric or provider-generated without `:`; providers that cannot guarantee that percent-encode it), and custodian = the remainder. The custodian segment is validated against the case's custodian list rather than trusted, which resolves residual ambiguity (the parser tries splits and accepts the one matching a current custodian). Route parameter is URL-encoded.
- **Alternatives**: percent-encoding the UID in the reference (rejected: breaks the specified `files:jdoe:48211` readability for normal IDs and review-platform links already follow the PRD form).

## D10. Search

- **Decision**: `SearchService` creates a `legalhold_searches` row and enqueues one `SearchJob` per (search, custodian), run sequentially (next job queued by the previous), using `NCU\Search\IAccountScopedSearchProviderRegistry` and `IAccountScopedSearchProvider::getProperties()` to build the filter UI. `AccountUnavailableException` and `SearchTruncatedException` mark the custodian incomplete with the reason. Results are rows in `legalhold_result_items` (reference, custodian, provider, JSON properties). Content filter is offered only if a provider exposes a content property; otherwise the UI states content search is unavailable (US5-6). Re-run creates a new set and either supersedes or keeps the old one per user choice.
- **Rationale**: the registry and exceptions already exist in `lib/unstable/Search`; no new provider code needed for files, calendars, contacts.

## D11. Viewer

- **Decision**: `ItemController` resolves through D8, then asks the provider for the item (files via `IRootFolder` of the custodian; if not found, via `PreservedStore` by file id). Preview uses the existing preview manager for the node or the preserved blob; download streams the original. Open, download and tagging each write a case log row. The page route `/apps/legal_hold/cases/{caseId}/items/{itemRef}` serves the same Vue app (deep link).

## D12. Export

- **Decision**: `ExportJob` (QueuedJob) streams into a ZIP in `IAppData` using `ZipStreamer`-style incremental writes (the repository already depends on `ZipStreamer`) so memory stays flat; writes natives, `loadfile.csv` (RFC 4180, formula-injection-safe quoting of cells beginning with `=+-@`), `caselog.csv`. SHA-256 computed while streaming and compared with the load file value. Pasted references are validated (≤ 50,000 lines, whole request rejected otherwise), each resolved via D8; failures are stored in `legalhold_export_unresolved`. `ExportExpiryJob` deletes the ZIP at expiry but keeps the record. Progress is stored on the export row.

## D13. Destinations and delivery

- **Decision**: `SafeHttpClientFactory` wraps `IClientService`, whose client already blocks local addresses (`lib/private/Http/Client/Client.php`, `nextcloud.allow_local_address` option plus `DnsPinMiddleware`). For non-approved destinations the option is never set. For admin-approved on-premises destinations it is set only on a client bound to that destination: requests must have the approved host, and a redirect middleware refuses any hop to another host (credentials never forwarded: the `Authorization`/key headers are added per hop only when the host equals the configured host). Redirects from non-approved destinations to internal addresses are refused by the existing client protection. Credentials are encrypted with `ICrypto` and the API never returns them. Clients per type implement `DestinationClient` (`test()`, `deliver()`): WebDAV (PUT), S3-compatible (SigV4 PUT, implemented with the existing HTTP client; no new SDK), Relativity (token-authenticated HTTP upload). Response text truncated to 4 KB. `DeliveryJob` retries with backoff (e.g. 1, 2, 4 ... min up to 1 h) until 24 h after first attempt. Editing the endpoint clears `on_premises` and its approval metadata. Only instance admins can set it (separate admin-only endpoint).
- **Alternatives**: giving case members the on-prem flag (rejected, spec); AWS SDK (rejected: new dependency not in repo).

## D14. Surfaces and contexts

- **Decision**: authenticated app UI only. Public share pages, Smart Picker and reference widgets are intentionally **not** wired: case data must never be exposed there. Guest accounts (outside counsel) use the normal authenticated UI. Files integration is limited to a Files filter/view for case team.

## D15. Notices

- **Decision**: `NoticeService` sends an `OCP\Notification` (object type `legal_hold_notice`, object id = custodian row id) plus an email via `IMailer`, immediately on custodian creation or silent→notified change, through a queued job triggered at once so the request is not blocked but delivery is well within SC-003's one minute. `ReminderJob` (TimedJob, hourly) sends reminders at 14 d (unacknowledged) or 90 d (acknowledged) intervals, from the admin settings, ignoring user status/out-of-office. The Acknowledge action is an authenticated endpoint accepting only the custodian's own session. Missing email is logged in the case log.

## D16. Case log and admin audit

- **Decision**: `CaseLogService` appends to `legalhold_log` (no update/delete API; mapper exposes insert and read only). `AdminAuditService` dispatches `CriticalActionPerformedEvent` for FR-041 actions, which `admin_audit` already consumes.

## D17. Lifecycle, deletion and disable guard

- **Decision**: closing a case (transaction) sets status, decrements `case_count` per custodian in `legalhold_held_accounts`, and on reaching zero releases the hold (remove tags, mark preserved copies for purge, `PreservedCleanupJob` nightly deletes them; resume expiry automatically as the veto stops). Disable guard (resolved): `OC\App\AppManager::disableApp()` sets `enabled=no` and then dispatches `OCP\App\Events\AppDisableEvent`; the event is not vetoable and both `occ app:disable` (`core/Command/App/Disable.php`) and the settings app call `disableApp()` directly, so a blocking confirmation would need a new public veto event plus changes in both callers, which is not a very small core change (the settings app controller is also not part of this repository). Chosen hook: `OCA\LegalHold\Listener\AppDisableGuard` listens to `AppDisableEvent` and, when `legalhold_held` has held accounts, writes an `app.disabled` admin audit entry (actor: the session user, or `occ` on the command line) carrying only the number of held accounts. The explicit confirmation flag (`--confirm-legal-hold-loss` was the working name) is **not implemented**; it is deferred to a follow-up that adds a core veto event.

## D18. Deleted held accounts

- **Decision**: a `BeforeUserDeletedEvent` listener (priority before file removal) copies the home storage into the preserved store under the hold (or keeps the existing preserved rows), and `legalhold_custodians` keeps the uid; result sets show *incomplete: account unavailable* and the case owner gets a notification.

## D19. Telemetry and settings

- **Decision**: aggregate counters computed on demand by `TelemetryService` (counts and durations only) exposed through the existing opt-in telemetry mechanism if present; no identities or content. Admin settings stored via `IAppConfig`; per-account preserved bytes read from `legalhold_preserved` grouped by custodian.
