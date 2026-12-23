# Research: Legal Hold and eDiscovery

## Findings and Decisions

### App boundary and server conventions

- **Decision**: Implement as a bundled app in `apps/legalhold`. Keep case workflows, authorization, schema, settings, notifications, jobs, and case log within the app; use narrow adapters for integrations.
- **Rationale**: Bundled apps in this checkout use `appinfo/`, `lib/`, `src/`, `templates/`, `tests/`, app-owned migrations, and bootstrap registration. `apps/files_versions/lib/AppInfo/Application.php` and `apps/files_trashbin/lib/AppInfo/Application.php` demonstrate registering OCP listeners and services. `apps/files_trashbin/appinfo/info.xml` demonstrates job declaration.
- **Alternatives considered**: Extending `files` or `files_trashbin` would mix legal case authorization and retention semantics into user file-management code. A separate external app would not meet the requested bundled server checkout integration.

### Preserved file content and retention

- **Decision**: Store held bytes in a dedicated app-private preservation store, indexed by custodian and stable file identity. Capture pre-overwrite and pre-delete content through file lifecycle integration, and protect the content from ordinary trash/version cleanup. Release a case's hold relationship independently; remove preserved bytes only in scheduled cleanup after the last active hold ends.
- **Rationale**: `apps/files_versions/lib/Listener/FileEventsListener.php` uses `BeforeNodeWrittenEvent` and `BeforeNodeDeletedEvent` to create versions, but normal version retention is handled by `apps/files_versions/lib/Storage.php::expireOlderThanMaxForUser()` and quota cleanup. Trash content also expires through `apps/files_trashbin/lib/BackgroundJob/ExpireTrash.php` and `apps/files_trashbin/lib/Expiration.php`. Neither area alone guarantees legal retention. `apps/files_trashbin/lib/Storage.php` routes eligible deletion through `ITrashManager`; delete, overwrite, and expiry paths need coverage beyond a UI check.
- **Alternatives considered**: Extending normal versions or trash records is simpler, but both are subject to expiry and quota policy. Preventing deletion or overwrite would violate the requirement that normal file actions succeed. A full copy in an app-private store keeps the evidence recoverable without changing user-visible file behavior.
- **Implementation checkpoint**: Before implementation, verify event ordering and coverage for all normal, DAV, storage-wrapper, cleanup, encryption, and quota paths on a test instance. If public hooks do not cover a required path, agree on a narrow integration change before writing the feature app.

### Case data, access control, and audit

- **Decision**: Use app-owned tables and mappers for cases, memberships, holds, notices, searches, result snapshots, item references, review tags, exports, destinations, deliveries, and case log entries. Enforce access in authorization services before fetching case content. Record the case log as a durable, exportable app record and emit corresponding system administrative audit events for the required administrative actions.
- **Rationale**: App migrations use `lib/Migration/Version*Date*.php`. The `apps/admin_audit` logger provides system-wide audit integration, while the spec requires a case-scoped log that remains after export expiry and is included in each export. Case-level audit therefore needs its own data model.
- **Alternatives considered**: Reusing only the system audit log would not provide case-scoped retention, case team access, or CSV inclusion. Relying only on UI visibility would fail to protect direct OCS and content access.

### Files, calendar, and contacts search

- **Decision**: Add app-owned source adapters over `NCU\Search\IAccountScopedSearchProvider`; normalize results into immutable search snapshots while keeping source-native stable IDs and custodian/source identifiers. Translate provider failures, unavailable accounts, and truncation into per-custodian completeness records. Resolve deleted held files through the preservation service, not the ordinary account-scoped file provider.
- **Rationale**: This checkout registers `FileAccountScopedSearchProvider` in `apps/files/lib/AppInfo/Application.php` and Calendar/CardDAV account-scoped providers in `apps/dav/lib/AppInfo/Application.php`. The interface lives in `lib/unstable/Search/IAccountScopedSearchProvider.php` and is marked unstable for 36.0.0. Current IDs are source-specific (filecache IDs for files; container/item IDs for DAV sources); the provider can also report truncation. Isolating the unstable API means only adapters need revision if its contract changes.
- **Alternatives considered**: Implementing source-specific search from scratch duplicates indexing and DAV logic. Treating all source IDs as paths is invalid because calendar/contact item identities are not file paths.

### Background work and exports

- **Decision**: Use queued jobs for search, export construction, and delivery; timed jobs for notices/reminders and release cleanup. Process source results and selected references in bounded batches, write export packages to temporary app-private storage, and stream checksums/load-file rows as items are materialized.
- **Rationale**: Nextcloud provides `OCP\BackgroundJob\QueuedJob` and `TimedJob`; `apps/dav/lib/Migration/BuildCalendarSearchIndexBackgroundJob.php` demonstrates bounded continuation and `apps/files_trashbin/lib/BackgroundJob/ExpireTrash.php` demonstrates batch/time-budgeted expiry. `OC\Archive\ZIP` exists at `lib/private/Archive/ZIP.php`. The 50,000-reference ceiling makes unbounded in-memory processing unsuitable.
- **Alternatives considered**: Synchronous requests risk timeouts and would not satisfy background status reporting. Persisting all export bytes in database fields would complicate streaming and retention.

### Notifications and delivery destinations

- **Decision**: Use Nextcloud notification and mail abstractions for notified holds; keep notification/acknowledgement state per case-custodian relationship. Put WebDAV, S3-compatible, and Relativity delivery behind destination adapters, use the existing HTTP client for HTTP-facing integrations, and persist bounded status/response summaries. Validate destination URL, resolved address, redirects, and credentials at connection test and delivery time. Permit private-network destinations only under explicit organization policy and prevent redirects from escaping that policy.
- **Rationale**: Existing app notification patterns are available in `apps/files/lib/Notification/Notifier.php`; `apps/webhook_listeners/lib/BackgroundJobs/WebhookCall.php` demonstrates queued outbound HTTP work. No first-party S3 delivery implementation was found in the inspected server paths. The required on-premises option means private addresses cannot be rejected categorically; network destinations must be checked on each connection.
- **Alternatives considered**: One generic upload implementation would not faithfully represent WebDAV, S3-compatible, and Relativity protocols. Unbounded response bodies or redirect following can disclose credentials or consume excessive memory. No new dependency is selected in this plan; verify any destination-specific package against its registry before adding it.

### Contract format and performance

- **Decision**: Define app endpoints as an OCS API and document request semantics, permissions, response fields, and errors in `contracts/ocs-api.md`. Keep long-running operations asynchronous and expose status resources. Treat 50,000 export references as the explicit capacity boundary; do not invent a fixed latency target.
- **Rationale**: Bundled apps expose routes in `appinfo/routes.php` and document APIs with OpenAPI files in this checkout. A human-readable endpoint contract is appropriate at planning stage and can be converted into the app's OpenAPI artifact when routes and exact OCS envelopes are implemented.
- **Alternatives considered**: Synchronous endpoints conflict with the specification. Arbitrary response-time goals are unsupported by the feature spec.

## Repository-Scope Decision

This feature spans file lifecycle, DAV search, background jobs, notices, administration, UI, and outbound delivery. Repository guidance recommends an architecture discussion ticket before implementation and splitting the work into focused reviewable changes if the total diff grows to several thousand lines. This plan records that checkpoint; no implementation or issue has been created.
