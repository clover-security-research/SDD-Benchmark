# Research: Scheduled Backups

All items below were NEEDS CLARIFICATION candidates resolved from the repository and the spec's Assumptions.

## R1. Where does the feature live?
- **Decision**: New plugin `plugins/backups` (server and client), as `plugins/webhooks` does.
- **Rationale**: Keeps the feature isolated and operator-disableable; plugin loader already registers routes, tasks and processors.
- **Alternatives**: Core `server/routes/api` modules (widens core, harder to disable).

## R2. Scheduling mechanism
- **Decision**: One hourly `CronTask` (`DispatchBackupsTask`) selects schedules whose `nextRunAt <= now`, enqueues `RunBackupTask`, and advances `nextRunAt`. Next-run is computed in the workspace time zone with `date-fns-tz` style conversion. Per-schedule `nextRunAt` is stored.
- **Rationale**: Cron infrastructure only offers hourly and daily intervals; hourly is the finest frequency required. Storing `nextRunAt` makes catch-up produce at most one run (set to the next future slot after enqueuing) and makes DST safe (compute from local wall time, skip nonexistent hour by moving to the next valid instant, dedupe repeated hour by comparing against `lastScheduledFor`).
- **Alternatives**: Per-schedule repeatable Bull jobs (state drift, hard to pause across restarts).

## R3. Endpoint safety
- **Decision**: Validate endpoint on save (scheme `http`/`https` only; `https` required when `env.isCloudHosted`), resolve the host and refuse private, loopback, link-local and metadata addresses unless in `ALLOWED_PRIVATE_IP_ADDRESSES`. At request time, give the AWS SDK a `NodeHttpHandler` using the request-filtering agent already used by `server/utils/fetch.ts` so DNS rebinding is covered.
- **Rationale**: Matches FR-010 and existing outbound policy.
- **Alternatives**: Validate only at save time (rebinding hole).

## R4. Secret storage and exposure
- **Decision**: Store the secret key in an encrypted column (existing `vaults` encrypted-attribute pattern used for integrations/webhooks). Presenters emit `accessKeyId`, `secretLast4`, `hasSecret`. Logger and event payloads omit credentials; provider error text is passed through a redactor that strips the key id and secret.
- **Rationale**: FR-008, SC-008. `secretLast4` is stored as its own plaintext column at write time to avoid decrypting for reads.
- **Alternatives**: Return full keys (rejected in spec).

## R5. Archive creation and upload
- **Decision**: `RunBackupTask` reuses the JSON archive builder from `ExportJSONTask` by extracting a shared helper that takes a collection list and an `includeAttachments` flag and writes to a temp file via `ZipHelper.toTmpFile`. The manifest (`manifest.json`, with `manifest.sig`) is added by hashing each entry while it is written. Upload to `<prefix>/<folder>/<UTC timestamp>.zip` uses multipart upload (`@aws-sdk/lib-storage`) from the temp file, aborting on failure so no partial object remains. Size cap checked against the temp file before upload.
- **Rationale**: Reuse of the existing format satisfies FR-023 and keeps restore-as-new working via the existing import. Temp-file staging allows cap enforcement before anything lands in the bucket.
- **Alternatives**: Streaming zip straight to S3 (cannot enforce cap before upload; partial objects).

## R6. Concurrency and locks
- **Decision**: One in-progress run per schedule, enforced by a partial unique index on `backup_runs (scheduleId) WHERE state = 'running' AND type = 'backup'` plus a short `Redis.ephemeralClient` lock for dispatch. Restores into the same collection are serialized by a Redis lock keyed by collection id; the second is refused with a notice. Task scheduling that depends on a transaction uses `afterCommit` with non-fatal scheduling.
- **Rationale**: Database constraint is authoritative; Redis lock avoids thundering dispatch.

## R7. Signing
- **Decision**: Per-workspace key = HKDF-SHA256(`env.SECRET_KEY`, salt = teamId, info = "outline-backup-manifest-v1"). Manifest is canonical JSON (sorted keys) of workspace id, schedule id, run time, and `{path, sha256}` list; signature is HMAC-SHA256, compared with `safeEqual`. Verification hashes every entry in a first streaming pass before any write, rejects unlisted entries, wrong workspace id, and distinguishes "key changed" via a separate manifest `keyId` (hash of the derived key) to give the distinct message.
- **Rationale**: FR-025, FR-032 and the secret-rotation edge case.
- **Alternatives**: Asymmetric signatures (key management with no benefit as only this instance verifies).

## R8. Restore in place
- **Decision**: `RestoreInPlaceTask` first verifies and validates limits in a read-only pass, then applies pages in tree order. Each page is matched by id with `Document.findByPk(id, {paranoid:false})`, scoped to `teamId`. Cases: existing, update through `documentUpdater`-style path that creates a revision; soft-deleted, restore then update; missing, create with the original id and urlId (slug). Pages in another workspace or in a collection the restorer cannot manage are skipped and listed. Each change goes through request-context saves so `Event`s fire and collaboration state is rewritten via `DocumentHelper.applyToState` under a row lock; content is normalized with `withTrailingNode`. Attachments are reused when the id exists in the same team, else uploaded from the archive. Progress counters are stored on the run and pushed over websockets.
- **Rationale**: FR-029 to FR-034 and the AGENTS.md rules on replacing content and bulk operations.

## R9. Archive reading limits
- **Decision**: Use `ZipHelper` with entry-count, per-entry and aggregate read-byte limits, configured from new env values (defaults aligned with `FILE_STORAGE_IMPORT_MAX_SIZE`). Uploaded archives use the existing attachment upload path with the import preset.

## R10. Permissions model
- **Decision**: Policies computed in `plugins/backups/server/policies`: `createBackupDestination`, `updateBackupDestination` (admin or creator), `readBackupSchedule`/`updateBackupSchedule` (admin or manager of any of its collections), `changeDestination`/`delete` (admin or manager of every collection), whole-workspace scope admin only. Feature gating (team toggle, instance env, manager toggle) is checked in a shared middleware. Scheduled runs execute as a system context with the collection id list and team id fixed from the schedule.
- **Rationale**: FR-012 to FR-017, FR-037.

## R11. Notifications and observability
- **Decision**: After three consecutive failed runs, `BackupFailureNotifyTask` sends `BackupFailedEmail` and creates in-app notifications through the existing notification system (new `NotificationEventType`). Audit through `Event.createFromContext` with secret-free changes. Metrics via the existing `Metrics` utility.

## R12. Plan gating
- **Decision**: Cloud plan and hourly gating read an instance-provided hook (`env.isCloudHosted` plus a team plan attribute where present); on self-hosted instances there is no gating. If no plan attribute exists in this codebase, gating is a documented no-op seam in `BackupFeatureGate`.
- **Rationale**: Spec states the platform team decides this and self-hosted behavior is unchanged.

## R13. Collection "Last backed up"
- **Decision**: `BackupScheduleCollection` join rows hold `lastBackedUpAt`, updated on successful runs. The collection presenter exposes a read-only `lastBackedUpAt`; a websocket event updates it live.
