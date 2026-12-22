# Scheduled Backups research

## Archive compatibility

**Decision** — Keep the collection JSON payload and metadata conventions from `server/queues/tasks/ExportJSONTask.ts`. Scheduled exports declare export version 2 and add a versioned signing envelope. Teach the shared reader to support the existing version 1 exports and supported unsigned legacy exports. Version 2 emitted by Scheduled Backups requires its envelope.

**Rationale** — The specification refers to an existing version 2, but the checkout's writer emits version 1. The importer in `server/queues/processors/JSONImportsProcessor.ts` and task in `server/queues/tasks/JSONAPIImportTask.ts` are the compatibility baseline. Version 2 can retain the existing serialized page identity fields. Shared archive construction takes explicit authorized scope, with membership-independent execution for schedules and existing request authorization for manual exports.

**Alternatives considered** — Changing all manual exports to version 2 would expand the compatibility surface. Keeping version 1 for signed archives would make a stripped envelope harder to distinguish from a genuine legacy export.

## Scheduling and durable admission

**Decision** — Use an indexed PostgreSQL due cursor and a minute dispatcher on the existing cron service, with bounded batches and row locking. Use PostgreSQL to enforce one active run and one record per occurrence. Dispatch persisted runs through the existing queue after commit and reconcile undispatched records.

**Rationale** — `server/queues/tasks/base/CronTask.ts` supports hourly/daily maintenance, so add a dedicated minute dispatch to service wiring for wall-clock schedules. Store the IANA time zone on workspace backup settings, initialized to UTC. Hourly runs use elapsed UTC hours at minute zero. Daily/weekly runs use local wall-clock time, the first valid instant after a gap, and the earlier instant on a repeated time. Record paused due occurrences as skipped and advance disabled or stale cursors without replay. Resume, timing and zone changes recompute from the current instant.

**Alternatives considered** — Per-schedule recurring Redis jobs introduce duplicated schedule state. Using the hourly cron bucket cannot meet daily/weekly minute precision.

## Destination access and storage

**Decision** — Use the existing AWS S3 SDK and encrypted model attributes. Use explicit credentials or an authorized customer-controlled identity provider, redacted presenters, and a monotonic credential revision. Treat endpoint reachability and identity as workspace-specific capabilities in hosted deployments.

**Rationale** — `server/models/decorators/Encrypted.ts` already protects secret attributes with the server secret. Hosted requests need isolated egress with approved endpoint and resolved-address policy applied for every connection, redirect restrictions, and no access to platform credential discovery or unrelated networks. Authorized private network routes and HTTP remain available. Represent each provider preset as defaults for endpoint and path style, with provider descriptors validated against integration fixtures.

**Alternatives considered** — The global storage client uses instance storage settings and credentials. A public-IP-only filter would block required private endpoints.

## Verification and restore

**Decision** — Stage archives on bounded private disk and stream hashes and attachment bytes using the existing ZIP and attachment helpers. Require safe unique paths and exact manifest coverage. Derive a versioned workspace HMAC key from the server secret using HKDF with a dedicated context and workspace ID. Sign the exact manifest bytes, compare signatures in constant time, and bind verification to the requesting workspace.

**Rationale** — `server/utils/ZipHelper.ts` provides ZIP read limits and `server/models/helpers/AttachmentHelper.ts` streams attachment entries. Full verification and a validated restore plan must precede content writes. Use the existing importer for new identities and a transaction-aware restore command for stable IDs, Yjs state and revisions. Treat originals signed with a different server secret as unverifiable unless that signing key is retained through a supported operator key migration.

**Alternatives considered** — A hash of the ZIP alone cannot describe payload coverage. Streaming straight into models would write content before verifying all entries. Reusing the as-new importer for in-place restores would allocate new IDs.

## Authorization and release

**Decision** — Share policies between UI routes and authenticated automation. Default delegation on. Derive effective availability from the workspace switch plus the operator switch on self-hosted deployments or hosted beta entitlement/GA plan eligibility. Apply the hourly Enterprise limit on hosted deployments. Check policy at admission and again for queued restore before mutation.

**Rationale** — Existing Team, Collection and Document policies fit workspace ownership and collection-level delegation. Full source read access is required for archive discovery and use. Unsigned provenance requires independently established source access or workspace admin review. Unknown unsigned provenance is eligible only for as-new restore after that review. Signed source identity and archive-derived IDs never grant permissions.

**Alternatives considered** — Scheduling under the creator's user record would stop jobs after membership changes. Authorizing only the destination or target would disclose source content.
