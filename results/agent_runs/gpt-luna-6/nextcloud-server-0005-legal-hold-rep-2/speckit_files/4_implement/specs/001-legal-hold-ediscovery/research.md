# Research: Legal Hold and eDiscovery

## Decisions

### Case workflow belongs in a dedicated bundled app

**Decision**: Add a first-party `apps/legal_hold` app for case workflow, access checks, persistence, interfaces, background work, and configuration. Keep narrowly scoped preservation hooks in the existing file lifecycle owners.

**Rationale**: This matches Nextcloud's app boundaries and lets the new feature use AppFramework controllers, migrations, `QBMapper`, Vue, settings, and background jobs without making files or DAV responsible for legal case behavior. The files, trashbin, and versions apps own direct mutation and cleanup paths and therefore need small integration points.

**Alternatives considered**: Put the whole feature in `apps/files` or `apps/dav`; this would mix legal case workflows into unrelated apps and still leave version/trash lifecycle paths elsewhere. Implement as an external app; rejected because the specification requires coordinated core file cleanup behavior and bundled administration.

### Preserve file evidence in private app data and guard every destructive path

**Decision**: Snapshot a custodian's current file state synchronously before overwrite or deletion into private `IAppData`; store source identity and preservation metadata in the app database. Resolve held content through the legal-hold item service. Add preservation checks to version and trash direct deletion, retention, and quota cleanup paths. If a required snapshot cannot be stored, fail the destructive mutation so evidence is not silently lost. A nightly job removes content after the final hold is released.

**Rationale**: `apps/files_versions/lib/Storage.php` and `apps/files_trashbin/lib/Trashbin.php` contain distinct master-delete, manual-delete, retention, and quota paths. Core node events alone cannot guard all these internal cleanup operations. Reusing trash or version storage alone also leaves evidence subject to their existing retention and quota eviction rules. The ordinary lifecycle listener pattern is in `apps/files_versions/lib/Listener/FileEventsListener.php` and is registered in `apps/files_versions/lib/AppInfo/Application.php`.

**Alternatives considered**: Extend retention of normal versions/trash items; rejected because the records can still be removed by separate internal cleanup paths and do not provide durable hold metadata. Block the custodian's delete/overwrite action; rejected because the spec requires normal file work to continue.

### Use account-scoped providers for search and item resolution

**Decision**: Query `NCU\Search\IAccountScopedSearchProviderRegistry` and its providers for files, calendars, and contacts. Persist provider ID, custodian UID, opaque provider item ID, and a snapshot of selected metadata. Page through results asynchronously. Record provider unavailability and truncation per custodian/provider as incomplete. Resolve current content through the provider and fall back to held copies where available.

**Rationale**: The server already implements the required seam in `lib/unstable/Search/IAccountScopedSearchProvider.php`; providers are registered for files in `apps/files/lib/Search/FileAccountScopedSearchProvider.php` and for calendars/contacts in `apps/dav/lib/CalDAV/Search/CalendarAccountScopedSearchProvider.php` and `apps/dav/lib/CardDAV/Search/ContactAccountScopedSearchProvider.php`. They expose searchable properties, paged search, item metadata, and file content access. `AccountUnavailableException` and `SearchTruncatedException` preserve meaningful incomplete states.

**Alternatives considered**: Add another global search framework; rejected as duplicative. Query each app's internal database directly; rejected because it bypasses provider capabilities and would couple the feature to DAV/files storage details.

The registry is marked experimental. Keep it behind a legal-hold adapter and cover compatibility changes with tests. Account-scoped providers currently return current state; preservation remains necessary for deleted or overwritten files.

### Use queued work with durable app-level status

**Decision**: Persist search, export, and delivery status and item-level outcomes in the app database. Enqueue work through `OCP\BackgroundJob\IJobList`; use queued jobs for one-off work and timed jobs for reminders, cleanup, and export expiry. Make job operations idempotent and expose terminal/partial outcomes through the case API.

**Rationale**: Existing patterns include `OCP\BackgroundJob\QueuedJob`, `TimedJob`, and `IJobList`. Job scheduling is not a product status store, and retries/restarts must not lose result counts, unavailable references, or the latest delivery response.

**Alternatives considered**: Execute full searches and archives in requests; rejected due to potentially large datasets and the 50,000-reference limit. Use only the job queue as state; rejected because it does not provide durable case-visible progress and item-level results.

### Enforce case authorization in shared services and append a separate case ledger

**Decision**: Centralize case access decisions in an app service and call it before loading or mutating case-scoped entities in controllers, background jobs, downloads, and item resolution. Return uniform not-found/denied behavior for inaccessible IDs. Keep an append-only case log for case members and exports, and emit the existing instance audit event/action patterns for the required administrative actions.

**Rationale**: Route attributes provide broad authentication controls but not per-case membership. The feature's security boundary covers results and item content as well as case pages. `apps/admin_audit/lib/IAuditLogger.php`, `OCA\AdminAudit\Actions\Action`, and `CriticalActionPerformedEvent` provide existing audit integration patterns; the admin audit log is not a substitute for the feature's queryable case history.

**Alternatives considered**: Rely on UI visibility or route-level role checks; rejected because direct API, job, and download requests must receive the same access enforcement. Use only the instance audit log; rejected because the team needs a case activity history included in exports.

### Keep delivery adapters behind a destination policy

**Decision**: Use a `DeliveryAdapter` boundary for WebDAV, S3-compatible, and Relativity destinations. Use the server `IClientService` for HTTP requests, encrypt stored credentials with `OCP\Security\ICrypto`, cap surfaced response text at 4 KB, and route every connection and redirect through an outbound policy that validates the host and resolved address. Disable automatic redirect following and validate each hop. Allow private destinations only when an instance administrator has explicitly approved the configured endpoint. S3 uses its compatible endpoint and credentials with AWS Signature Version 4; Relativity uses its configured supported REST API endpoint and credentials through its adapter.

**Rationale**: The core HTTP client includes local-address protections and redirect-host validation (`lib/private/Http/Client/Client.php`, `lib/private/Http/Client/DnsPinMiddleware.php`, and `lib/private/Security/RemoteHostValidator.php`). The application must preserve those protections while supporting explicitly approved on-premises destinations. A provider boundary allows vendor-specific request details without spreading credentials or transport logic through case services.

**Alternatives considered**: Follow redirects automatically after validating only the initial URL; rejected because redirect targets can cross the outbound policy. Return credentials or full response bodies to the client; rejected because they disclose secrets and can expose sensitive server responses. Add a vendor SDK; rejected for this plan because the supported protocol surface can be isolated behind adapters without introducing a dependency.

The Relativity API version and endpoint capabilities are destination configuration/compatibility concerns; the adapter contract is versioned independently, and no undocumented server-side callback or inbound endpoint is assumed.

### Encode stable item reference components and preserve the source identity

**Decision**: Store provider, custodian UID, and provider item ID as separate fields. Serialize references using the required three-part `provider:custodian:item` form with RFC 3986 percent-encoding for each component; parse strictly and reject malformed or unknown references individually.

**Rationale**: Provider item IDs are opaque, and either a UID or provider ID can contain delimiter characters. Field-wise storage avoids relying on reparsing a display string and preserves the spec's stable reference shape.

**Alternatives considered**: Store only the serialized reference; rejected because delimiter ambiguity makes parsing unsafe. Substitute a current path or result-row ID; rejected because paths can change and references must work after a result set is deleted.

### Use the repository's built-in stack and existing tests

**Decision**: Implement PHP services and schema migrations using app-local `Db/*Entity`, `QBMapper`, and migration patterns; use TypeScript/Vue 3 for the UI and existing PHPUnit/Vitest toolchains. Add no package dependency.

**Rationale**: These are the current server conventions (`composer.json`, root `package.json`, and apps such as `files_reminders`). This limits maintenance and gives standard migration, test, and app enable/disable behavior.

**Alternatives considered**: New queue, database abstraction, or frontend stack; rejected because the repository already supplies supported equivalents.

## Resolved Product Decisions

- Use **Case** in the interface; matter number and description carry organization-specific terminology.
- Use configured 14-day unacknowledged and 90-day acknowledged reminders, with no out-of-office deferral. A silent-to-notified change sends a notice immediately; notified-to-silent stops future notices.
- Default exports to 30-day retention, configurable by an administrator. Closed cases and logs remain read-only and retained indefinitely; the UI has no case deletion.
- Treat unavailable/truncated provider searches as incomplete, never as exhaustive. Full-text file search appears only when the installed provider supports it.
- Keep usage metrics disabled by default; after opt-in, collect aggregate counts and timings only, without item content.
- Use private administrator-approved destinations for on-premises delivery and apply outbound validation to every redirect.
- Limit scope to home storage and installed files, calendar, and contact providers. Mail, Talk, Deck, group folders, external/federated storage, deletion retention policies, redaction, de-duplication, near-duplicate detection, and AI review remain out of scope.
