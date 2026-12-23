# Research: Scheduled Backups

## 1. Reusing JSON export and import behavior

**Decision**: Extract or reuse the serialization logic in `server/queues/tasks/ExportJSONTask.ts`, but separate it from user-owned `FileOperation` creation and Outline’s configured `FileStorage` upload. Scheduled runs serialize from the schedule’s persisted collection scope and stream the archive to a customer destination. Keep `metadata.json` and existing collection JSON payloads compatible, and add a separate versioned signed manifest entry.

**Rationale**: The exporter already walks collection structure, serializes document identities and content, and streams attachment bytes with `AttachmentHelper.addToArchive`. `ExportTask` is coupled to a live user, file operation, Outline upload destination, and user notification, all of which conflict with creator-independent schedule execution. Existing imports support new collection creation but rewrite IDs when necessary, so they cannot implement identity-preserving in-place recovery.

**Alternatives considered**: Rebuild a second JSON serializer (risks drift in supported export format); execute `ExportTask` as a synthetic user (incorrect authorization and lifecycle coupling); use the import pipeline for in-place recovery (it generates new page identities and URLs on collisions).

**Repository evidence**: `server/queues/tasks/ExportJSONTask.ts`, `server/queues/tasks/ExportTask.ts`, `server/models/FileOperation.ts`, `server/models/helpers/AttachmentHelper.ts`, `server/queues/processors/JSONImportsProcessor.ts`, `server/queues/tasks/JSONAPIImportTask.ts`.

## 2. Customer-configured S3-compatible storage

**Decision**: Add a customer destination adapter based on AWS SDK v3 rather than extending `server/storage/files/S3Storage.ts`. Construct an S3 client from each destination’s endpoint, region, path-style setting, and optional credentials; use the configured AWS default credential provider when explicit credentials are absent. Validate endpoint protocol/components, disable redirects, and prevent cloud requests from reaching loopback, link-local, and private network addresses, including after DNS resolution; self-hosted operators may explicitly use private endpoints for internal S3-compatible storage. Implement object put/list/get/delete and use abortable operations with 20-second per-step connection-check timeouts. Return provider status and response body unmodified to the authorized checker on failure; do not persist or log raw bodies. Persist only the check outcome and step status for recent health display.

**Rationale**: Outline’s existing storage class uses process-wide bucket/credentials and does not expose list or per-destination settings. `@aws-sdk/client-s3` and `@aws-sdk/lib-storage` are already installed. A separate adapter isolates customer bucket behavior and makes credentials and endpoint configuration explicit. Endpoint restrictions address server-side request forgery risk while retaining the self-hosted MinIO use case.

**Alternatives considered**: Reconfigure global `FileStorage` for each request (unsafe across concurrent tenants); implement raw S3 signing (duplicates mature SDK behavior); add a new object-storage dependency (unnecessary for listed S3-compatible providers).

**Repository evidence**: `server/storage/files/S3Storage.ts`, `server/storage/files/BaseStorage.ts`, `package.json`.

## 3. Durable scheduling and overlap protection

**Decision**: Store schedules and their next UTC due instant in PostgreSQL. A recurring dispatcher scans due schedules, atomically claims due work, records paused schedules as skipped, advances `nextRunAt`, and enqueues a task after transaction commit. Use a database active-run uniqueness constraint and worker-side lock so manual and automatic triggers cannot overlap on multiple instances. Use IANA timezone plus a weekly weekday. A weekly schedule requires an explicit weekday; hourly schedules run at the configured minute each hour, while daily and weekly schedules use the configured local hour and minute.

**Rationale**: Existing `CronTask` recurrence is global hourly/daily and cannot represent arbitrary user timezones or weekly choices. Durable DB state handles restart recovery and supports per-schedule local time without creating unbounded Bull repeat jobs. The weekday and hourly-minute meanings fill timing details not specified in the PRD.

**Alternatives considered**: One Bull repeat job per schedule (schedule changes/deletions and application restart reconciliation become difficult); in-memory timers (lost on restart and not coordinated across replicas); use only a Redis/Bull job ID for exclusivity (does not cover active work once retries or completion alter queue state).

**Repository evidence**: `server/queues/tasks/base/CronTask.ts`, `server/services/cron.ts`, `server/routes/api/cron/cron.ts`, `server/queues/queue.ts`, `server/storage/LockHelper.ts`.

## 4. Archive integrity and size limits

**Decision**: Add a versioned manifest listing every archive entry except the manifest itself with path, byte size, and SHA-256 checksum, plus workspace/schedule/run IDs and UTC creation time. Sign canonical manifest bytes with HMAC-SHA256 using a dedicated configured backup signing key and key identifier; retain configured previous verification keys during rotation. Validate archive and expanded-byte limits, manifest signature, every checksum, and JSON shape before restore mutation. JSON exports without a manifest remain eligible and are explicitly labeled as external exports.

**Rationale**: ZIP metadata alone does not prove archive integrity. A manifest signature detects manifest edits, and per-entry checksums detect content edits. A dedicated versioned key avoids coupling archive validity to an unrelated application secret; key identifiers allow controlled rotation. Existing `ZipHelper` provides archive parsing and limit enforcement patterns.

**Alternatives considered**: Unsigned checksums (an editor could replace both data and checksums); HMAC with the generic application secret (application-secret rotation could invalidate old archives and overload one secret’s purpose); checksum only the archive as a whole (harder to identify and verify individual entries).

**Repository evidence**: `server/utils/ZipHelper.ts`, `server/queues/tasks/ExportJSONTask.ts`, `server/types` JSON export types, `server/env.ts`.

## 5. Restore operation and identity-preserving recovery

**Decision**: Keep restore requests in durable `RestoreOperation` rows with progress counters and result metadata. Use the existing JSON import pipeline for restore-as-new-collection. Add a dedicated in-place restore command that validates and stages the whole archive first, then restores only selected source collections the actor is authorized to access. Match archived documents by ID, create recoverable revisions for existing pages, recreate missing/deleted pages with archived IDs and URL IDs, and leave documents absent from the snapshot untouched. Reuse attachment records/objects that still exist and restore missing attachments from archive bytes.

**Rationale**: `JSONImportsProcessor` intentionally remaps identities, while `server/commands/documentRestorer.ts` handles individual revision/document restoration rather than collection snapshots. A separate operation makes long-running work observable and retryable. Full preflight prevents malformed or tampered archives from causing partial content writes. Collection-scoped selection and presenters prevent a shared schedule from granting access to unrelated content.

**Alternatives considered**: Reuse import for all modes (breaks identity and links); restore every collection in an archive for any schedule manager (discloses unauthorized content); use only Bull job progress (not durable or queryable after worker/job cleanup).

**Repository evidence**: `server/queues/processors/JSONImportsProcessor.ts`, `server/models/helpers/DocumentHelper.tsx`, `server/commands/documentRestorer.ts`, `server/models/Revision.ts`, `server/models/Import.ts`, `server/queues/tasks/APIImportTask.ts`.

## 6. Authorization, feature eligibility, and audit

**Decision**: Add backup-specific policies and server-side eligibility checks. Admins manage workspace settings and whole-workspace schedules; destination edit/delete is limited to its creator or admins; schedule management is limited to admins and collection managers for included collections. For non-admins, list and restore content only for collections they already manage/access, and never provide a full archive download when it contains inaccessible collection data. Add workspace beta enablement and manager-setup preference, cloud Business/Enterprise GA entitlement, Enterprise-only hourly entitlement, and a self-hosted default-on operator switch. Emit activity via `Event.createFromContext` with only non-secret fields. On three consecutive failures, notify an active creator and workspace admins.

**Rationale**: Existing Koa handlers perform validation and authorization before loading sensitive models; policy functions provide role and collection checks. `Team.entitlements` and `PlanHelper` implement plan gates. `Event.createFromContext` records actor, IP, and changes, while notifications and email tasks already have queue-backed patterns. Creator departure cannot be used as a worker authorization principal.

**Alternatives considered**: Treat knowledge of schedule ID or archive key as access (inadequate); rely on client-side entitlement checks (bypassable); record credentials in changesets for edit audit (secret exposure); rely on creator’s current permissions for future jobs (breaks schedule continuity).

**Repository evidence**: `server/policies/`, `server/policies/collection.ts`, `server/policies/utils.ts`, `shared/utils/PlanHelper.ts`, `server/models/Team.ts`, `server/models/Event.ts`, `server/models/helpers/NotificationHelper.ts`.

## 7. Constitution and unresolved inputs

**Decision**: Treat the current constitution file as an unratified template, not a source of project-specific gates. No clarification remains open for planning. Resolve the unspecified weekly weekday by requiring one for weekly schedules; hourly run time means the selected local minute of each hour. The maximum archive size defaults to 20 GB and remains configurable as specified.

**Rationale**: `.specify/memory/constitution.md` contains only placeholder labels and sample text. The supplied AGENTS.md and existing repository patterns provide concrete implementation constraints. The user instructed the planning workflow to make decisions without waiting for clarification.

**Alternatives considered**: Stop for a constitution decision or product timing clarification (explicitly disallowed by the user’s instruction to make reasonable decisions and proceed).
