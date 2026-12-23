# Research: Scheduled Backups

## Repository findings

- JSON backup content is already produced by `server/queues/tasks/ExportJSONTask.ts`. It emits a collection JSON file containing collection structure, page identity and content, and attachment metadata; attachment bytes are added with `AttachmentHelper.addToArchive`.
- The export task is coupled to a user-owned `FileOperation` and Outline's own `FileStorage`, so scheduled exports need a reusable content/archive builder or a small refactor that accepts a service-owned scope and streams to a destination-scoped S3 client.
- New-collection JSON imports go through `JSONImportsProcessor` and `JSONAPIImportTask`. `ImportsProcessor` assigns new internal page IDs, so that path is appropriate for restore-as-new but cannot implement identity-preserving in-place restore.
- `ZipHelper` already provides bounded ZIP traversal and file tree parsing. Reuse its limits and enforce total archive size while producing or consuming data.
- Async work uses Bull (`server/queues/queue.ts`, `server/queues/tasks/base/BaseTask.ts`); task classes are discovered from `server/queues/tasks/index.ts`. Recurring scans are `CronTask`s initialized by `server/services/cron.ts`, which currently supports hourly and daily intervals.
- Existing S3-compatible storage uses AWS SDK v3 in `server/storage/files/S3Storage.ts`. Customer backups require a distinct destination client so customer endpoint, bucket, path-style, and credentials never affect attachment storage.
- Sequelize models are exported through `server/models/index.ts`; migrations live in `server/migrations/`. Resource APIs use Koa routes and Zod schemas under `server/routes/api/<resource>/`, presenters, and cancan policies.
- The `Encrypted` model decorator encrypts `DataType.BLOB` values using the instance `SECRET_KEY`; it is the existing credential storage convention. API presenters and activity-change handling must exclude secret values by default.

## Decisions

### 1. Use a due-schedule scanner and durable run records

**Decision**: Add a minute-interval cron task that selects due active schedules, calculates their next due instant, and creates a `BackupRun` before enqueueing a Bull task with only the run ID. Extend the cron interval scheduler to support minute tasks. Claim and advance schedules transactionally; enforce one active run per schedule with a database-backed state/constraint in addition to stable task IDs. Paused due occurrences create skipped run records. A delayed scanner advances to the next future occurrence instead of enqueueing a catch-up storm.

**Rationale**: Existing cron tasks are globally hourly/daily and cannot represent per-workspace local time, weekly schedules, pause state, or immediate runs. Durable run rows preserve history and make enqueue retries idempotent. Bull carries identifiers only, never credentials or archive payloads.

**Alternatives considered**: Bull repeat jobs per schedule would require reconciliation whenever schedules change and would not naturally record paused/skipped occurrences. An in-process timer would not coordinate multiple server instances or survive restarts.

### 2. Store customer destinations separately from Outline's attachment storage

**Decision**: Add a destination-specific AWS SDK v3 S3 client/helper configured from each destination. Support provider endpoint presets and a validated user endpoint; preserve private-network addresses and plain HTTP for private deployments. Use SDK default credentials only when both explicit credentials are absent; reject a partial pair. Encrypt saved key ID and secret in database BLOB columns. A blank edit preserves saved credentials. Do not return secrets from standard presenters; expose complete configuration through a separate operation authorized for backup setup users and management integrations explicitly granted credential-read access. The web interface masks saved values.

**Rationale**: `S3Storage` is tied to Outline's configured attachment bucket and has attachment URL/ACL behavior that customer archives must not inherit. Destination isolation prevents accidental use of the wrong bucket or credentials. The existing encrypted-column convention works across the repository's server replicas when `SECRET_KEY` is stable. A distinct readback operation supports drift detection while the standard UI presenter remains credential-safe.

**Alternatives considered**: Reusing `FileStorage` would write customer data into the Outline-owned bucket and ignore per-destination credentials. Storing credentials in Team preferences would broaden secret exposure and bypass typed model/presenter controls. Client-side encryption is excluded by the feature assumptions.

### 3. Reuse the JSON export format and add a signed manifest

**Decision**: Refactor the JSON export's data-building logic for service-owned scopes, preserving its current collection JSON compatibility. Add a manifest containing workspace, schedule, run timestamp, archive paths, sizes, and SHA-256 hashes. Sign canonical manifest bytes with a per-workspace Ed25519 keypair; encrypt the private key in the database, store the public key and key version, and include the key identifier in the manifest. Before restore, compare the key identifier/public key with the target workspace's trusted key and verify the signature and every listed file hash before creating any workspace records.

**Rationale**: Ed25519 allows a compact verifiable signature without placing a shared signing secret in the archive. A public key stored with the workspace provides a trust anchor; the archive's own public-key claim is never trusted by itself. The existing JSON archive remains the payload format and legacy unsigned JSON archives can still use the existing importer.

**Alternatives considered**: HMAC derived from the global `SECRET_KEY` ties archive validation to one global secret and makes key rotation/tenant trust less explicit. Trusting a public key carried only inside the archive would let an attacker replace both content and key. Replacing the JSON payload format would break existing import compatibility.

### 4. Keep restore-as-new on the existing import path; implement in-place restore separately

**Decision**: Route restore-as-new through the existing JSON import experience. Add a durable restore run and a dedicated in-place restore processor/command that preflights and verifies the entire archive, resolves collections and pages by archived UUID, locks affected records, writes a revision of each existing page before replacing content/title/position, recreates missing/deleted pages with archived IDs and URL IDs, and does not enumerate or mutate target pages absent from the archive. Reuse existing attachment rows by ID where present and import missing bytes before content refers to them. Keep state transitions resumable and report progress through `BackupRun`.

**Rationale**: Existing import processing intentionally allocates new IDs and handles collision renaming. In-place recovery has different identity, omission, version-history, and no-op semantics and must not accidentally clone the archive as ordinary import.

**Alternatives considered**: Extending generic imports with a preserve-ID flag would couple security-sensitive overwrite behavior into normal imports and make import retries and collision handling ambiguous. Directly updating pages without creating revisions would make the prior live content unrecoverable.

### 5. Calculate recurring instants from stored IANA time zones

**Decision**: Add an admin-managed workspace backup time-zone preference (default `UTC`) because the current Team model has no time-zone field. Schedules snapshot that IANA zone when created or updated and persist frequency, weekday where relevant, local run time, and `nextRunAt` UTC. Calculate each next instant with the existing `@date-fns/tz` dependency. Hourly schedules run at the configured local minute each hour; daily schedules run at the configured local time; weekly schedules run on the configured weekday and local time. Deduplicate a schedule occurrence in storage. On a fall-back repeated local time, run once; if a spring-forward time does not exist, run at the next valid local instant.

**Rationale**: The spec requires workspace-local timing, but this checkout does not currently persist a workspace time zone. An explicit admin setting gives the phrase a stable workspace-level meaning without depending on the creator's personal profile or the server host's time zone. Persisted UTC due times let indexed workers scan efficiently; local schedule fields preserve the user's intent across DST transitions.

**Alternatives considered**: Storing only UTC would shift the displayed local run time over the year. A general cron expression is unnecessary for the supported hourly/daily/weekly choices and would add validation and UX complexity.

### 6. Gate by workspace availability and subscription entitlement

**Decision**: Add a `ScheduledBackups` plan entitlement and workspace preferences for enabling the feature and allowing collection managers, with manager setup enabled by default. Apply availability checks in policies and server commands, not only in UI. Restrict hourly scheduling to Enterprise cloud workspaces; keep self-hosted enablement subject to an operator-level feature setting.

**Rationale**: Matches the feature assumptions and existing `PlanFeature`, `TeamPreference`, plan helper, and policy patterns.

**Alternatives considered**: UI-only plan checks can be bypassed through RPC/API calls. Hard-coding plan names throughout routes would duplicate entitlement logic.

### 7. Enforce limits and retention in background work

**Decision**: Add an operator-configurable maximum archive size defaulting to 20 GB. Count bytes during archive creation and upload; abort and fail before an oversized archive is considered successful. Upload to a unique UTC timestamp path under the destination and schedule-specific folder. After a successful upload, list only that folder and delete oldest objects until the configured count is met. Retain `BackupRun` rows for 90 days, including failures and skips, using a cleanup cron task.

**Rationale**: Streaming-time enforcement avoids buffering a potentially 20 GB archive or exceeding the cap after the fact. Per-schedule folder scoping avoids removing another schedule's objects. Failed and skipped attempts are useful for diagnostics but do not consume retention slots.

**Alternatives considered**: Checking size only after a temporary archive is complete can consume excess disk. A single shared retention folder risks deleting archives belonging to another schedule.

### 8. Publish resource RPC contracts and protect actions with policies

**Decision**: Add validated routes in `server/routes/api/backups/` using the repository's RPC naming convention, presenters, authentication, and cancan abilities. Keep destination management, schedule access, restore ability, and read-only collection backup status distinct. Collection members/viewers/guests may read status only. Collection managers can mutate a shared schedule only if they manage at least one selected collection; whole-workspace schedules remain admin-only.

**Rationale**: Mirrors existing API patterns and makes the feature's differing control and visibility permissions explicit. See [contracts/backup-api.md](contracts/backup-api.md).

**Alternatives considered**: One generic “backup admin” permission would grant destination credentials and restore controls to users who only need collection status. Frontend-only permission hiding is insufficient.

## Resolved technical questions

- **Scheduling engine**: Existing Bull/CronTask infrastructure, extended with a minute scanner and database claiming.
- **Archive transport**: AWS SDK v3 S3 client scoped to each customer destination.
- **Credential persistence**: Existing encrypted BLOB model convention with credential-safe presenters.
- **Signing and trust**: Per-workspace Ed25519 keypair and manifest verification against the workspace's stored public key.
- **Page identity on restore**: Separate in-place path; existing importer remains responsible for new-collection restore.
- **Timezone/DST**: Persist IANA zone and UTC next-run timestamp; skip duplicate fallback occurrences and move missing spring-forward times to the next valid instant.
- **Workspace zone source**: Admin-managed backup time-zone preference defaulting to UTC; schedules snapshot the setting until edited.
- **Limits and history**: Stream-time 20 GB default cap, schedule-local retention of 1–365 successful archives, 90-day run history.
