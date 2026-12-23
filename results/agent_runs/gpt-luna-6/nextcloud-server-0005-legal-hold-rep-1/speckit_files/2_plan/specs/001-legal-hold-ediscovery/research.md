# Research: Legal Hold and eDiscovery

## Decisions

### App boundary and activation

- **Decision**: Build one bundled app under `apps/ediscovery`, with app-owned persistence, OCS API, UI, authorization services, file listener, jobs, and settings. Keep the app available to administer but set its feature-enabled setting to false by default; default hold type is notified and export retention is 30 days. Do not allow feature disablement while open holds exist, and do not disable the app while active holds depend on its listener.
- **Rationale**: The feature needs a clear enablement boundary and many related workflows, while existing bundled apps are independently bootstrapped from `appinfo/info.xml`, `routes.php`, and `AppInfo\Application`. The dedicated app keeps those concerns coherent without embedding case lifecycle into core or DAV.
- **Alternatives considered**: Add controllers and tables directly to `apps/files` or `apps/dav`; implement an external app. Core app changes spread feature state across unrelated ownership boundaries, while an external app would not be able to reliably integrate the private pre-write and pre-delete server events.

### Case access and delegated managers

- **Decision**: Model the eDiscovery manager role as app configuration of authorized groups, administered through a delegated admin settings page. Use Nextcloud settings delegation conventions (`IDelegatedSettings` and `AuthorizedAdminSetting` where applicable), plus a central app-owned authorization service for manager, owner, member, and instance-admin decisions. Check access before every read, download, mutation, and queued job.
- **Rationale**: The repository implements delegated admin settings in `apps/files_external/lib/Settings/Admin.php` and `apps/federatedfilesharing/lib/Settings/Admin.php`; these authorize settings access, not case data access. Case membership and ownership are feature-specific and need explicit checks in every server path.
- **Alternatives considered**: Treat all delegated admins as eDiscovery managers or rely only on controller attributes/UI filtering. The former grants excess authority; the latter does not protect service calls, exports, downloads, or background jobs.

### File preservation

- **Decision**: On `BeforeNodeWrittenEvent` and `BeforeNodeDeletedEvent`, identify the owning home account and snapshot the pre-change file bytes into private `IAppData` storage when that account has one or more active case holds. Persist an evidence-object record and case associations. Keep captured evidence independent from trash and version backends. On snapshot failure, fail the triggering write/delete so a held predecessor is not silently lost. Use `AbortedEventException` for delete cancellation where required by the event connector, and propagate write-listener failures synchronously. Release content only after no open case holds the account; perform blob removal in scheduled cleanup while retaining case metadata and audit history.
- **Rationale**: `apps/files_versions/lib/AppInfo/Application.php` registers pre-write/pre-delete listeners and `FileEventsListener` uses them to create file versions. `apps/files_trashbin/lib/AppInfo/Application.php` listens before deletion, but trash and versions are subject to expiry and user deletion. `HookConnector` dispatches the pre-write event synchronously; it handles `AbortedEventException` for deletion by cancelling the operation. A dedicated private copy is necessary for manual trash emptying, expiry, and replacement guarantees.
- **Alternatives considered**: Mark trash/version entries as retained or only stop their expiry jobs. Those approaches do not cover manual deletion, all backend types, and application-specific cleanup consistently. Mutating `files_trashbin`/`files_versions` retention globally would also alter behavior for accounts outside active cases.
- **Implementation check**: Verify file-node owner resolution, stream behavior, cross-storage handling, concurrent writes, and failure propagation for local, object-store, and encrypted files before rollout. Preserve only home-storage files as scoped in the feature assumptions.

### Search and item references

- **Decision**: Use `NCU\Search\IAccountScopedSearchProviderRegistry` to look up the registered `files`, `calendars`, and `contacts` providers. Wrap this experimental Nextcloud 36 contract behind an app-owned adapter. Execute each custodian/provider pair as a bounded queue unit, persist selectable metadata and per-custodian completion state, and capture `AccountUnavailableException` and `SearchTruncatedException` as incomplete outcomes. Create opaque, stable app-generated references mapped to provider ID, custodian ID, and source item ID; do not treat user-supplied references as authorization.
- **Rationale**: The repository already registers `FileAccountScopedSearchProvider`, `CalendarAccountScopedSearchProvider`, and `ContactAccountScopedSearchProvider` in `apps/files` and `apps/dav`. The interface is marked `@experimental 36.0.0`, explicitly accepts one account at a time, exposes source properties and content, and documents that returned evidence must not be mutated. Its results are designed for per-account status, paging, and optional indexed file-content search.
- **Alternatives considered**: Rebuild search separately for each app, or use global search and filter results afterward. Reimplementation would duplicate source semantics; post-filtering a global search is difficult to make complete and could leak results across custodians.

### Review and preserved item viewing

- **Decision**: Resolve an item reference only within a case whose member has been authorized. For current items, use the associated provider's `get()` and `readContent()`; for a deleted or replaced held file, resolve the case-scoped evidence object captured by the file listener. Show captured search metadata alongside currently available source state. Store review tags by case and item reference.
- **Rationale**: Provider IDs are account-scoped and may cease to resolve after deletion; the specification requires both current state and held file content. Opaque mappings reduce exposure of internal account/source identifiers and permit references to be resolved independently of a retained result set.
- **Alternatives considered**: Store raw source IDs in client-visible references or retain only result-set rows. Raw IDs are guessable and may reveal account information; result-set deletion must not invalidate an otherwise authorized stable reference.

### Jobs, notices, export, and destination delivery

- **Decision**: Queue searches, export generation, reminder scans, deliveries, and evidence cleanup with Nextcloud `QueuedJob` / `TimedJob` and `IJobList`. Persist job status before enqueueing and make job handlers idempotent. Deliver app notifications and email from durable notice state; record acknowledgement and reminder timestamps. Stream package entries and compute SHA-256 during export; persist the export package in private app data. Encrypt destination credentials with `ICrypto`; route all outbound requests through `IClientService`, pinning delivery to the saved destination and enforcing Nextcloud's configured local-address policy. Bound response excerpts to 4 KiB and retry failed delivery with backoff, stopping after 24 hours.
- **Rationale**: Repository jobs use these APIs (`apps/files_trashbin/lib/BackgroundJob/ExpireTrash.php`, `apps/webhook_listeners/lib/BackgroundJobs/WebhookCall.php`). `apps/files_external/lib/Service/DBConfigService.php` demonstrates encrypted persisted credentials with `ICrypto`. The core HTTP client enforces `allow_local_remote_servers` and classifies local destinations (`lib/private/Http/Client/Client.php`, `DnsPinMiddleware.php`), which supports internal review platforms subject to instance policy.
- **Alternatives considered**: Perform large searches, exports, or uploads during a web request; store credentials in plaintext; use arbitrary HTTP clients. These choices risk timeouts, secret exposure, and bypassing instance network protections.

### Case and administrator audit

- **Decision**: Write a durable structured case log in the app database for all actions in FR-028 and include a stable CSV serialization in exports. Add an isolated adapter to the bundled `admin_audit` logger for FR-029 administrative events, while retaining the case log as the authoritative case-level history.
- **Rationale**: The bundled audit logger (`apps/admin_audit/lib/IAuditLogger.php`) is a PSR logger to the separate audit log; it does not provide case-scoped query/history or export. A durable app-owned event table can be queried, access-controlled, and exported.
- **Alternatives considered**: Use only the normal server log or only `admin_audit`. Neither supplies the case team with the required durable, scoped, structured case log and `caselog.csv`.

### Persistence and database portability

- **Decision**: Use app database migrations and query builders compatible with Nextcloud-supported database engines. Store structured search metadata as JSON text with explicit schema/version and index case, owner, custodian, status, and stable-reference lookup columns. Store large bytes outside SQL in private app data, with checksums and byte counts in rows.
- **Rationale**: Server apps use versioned migrations and `IDBConnection`; large binaries and exports should not inflate transaction-bound database rows. Indexed lookups are needed for case ACLs, result paging, overlap checks, and admin storage reporting.
- **Alternatives considered**: Database-specific schema features or embedding file bytes in table columns. Those approaches increase portability risk or database load.

## Repository patterns verified

- App bootstrap and event registration: `apps/files_versions/lib/AppInfo/Application.php`, `apps/files_trashbin/lib/AppInfo/Application.php`.
- OCS routes and controller authorization pattern: `apps/files_external/appinfo/routes.php`, `apps/files_external/lib/Controller/GlobalStoragesController.php`.
- Delegated admin setting: `apps/files_external/lib/Settings/Admin.php`.
- Account-scoped search providers: `apps/files/lib/Search/FileAccountScopedSearchProvider.php`, `apps/dav/lib/CalDAV/Search/CalendarAccountScopedSearchProvider.php`, `apps/dav/lib/CardDAV/Search/ContactAccountScopedSearchProvider.php`.
- File event dispatch and deletion cancellation: `lib/private/Files/Node/HookConnector.php`; event types under `lib/public/Files/Events/Node/`.
- Expiry paths that must not own held evidence: `apps/files_trashbin/lib/BackgroundJob/ExpireTrash.php`, `apps/files_versions/lib/BackgroundJob/ExpireVersions.php`.
- Credential encryption and outbound HTTP: `apps/files_external/lib/Service/DBConfigService.php`, `OCP\Http\Client\IClientService`.

## Resolved planning assumptions

- No numeric search/export latency target was given; use paged operations and background queues rather than inventing an SLO.
- If a source app/provider is absent or cannot search a custodian, retain the search and record that provider/custodian as incomplete with a reason.
- A released case keeps its log and metadata; content cleanup is delayed until no open case still holds the account, matching overlapping-hold behavior.
- No third-party dependency is required by the design.
