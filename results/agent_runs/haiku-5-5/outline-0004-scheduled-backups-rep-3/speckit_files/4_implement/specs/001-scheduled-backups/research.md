# Research: Scheduled Backups

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This document resolves the open technical questions for the plan. Each entry gives the decision, the reasons, and the alternatives that were rejected. Where a choice deviates from or extends the spec, it is marked **Decision for review**.

## Existing code this feature builds on

| Area | Existing code | How it is used |
|------|---------------|----------------|
| Export layout | `server/queues/tasks/ExportJSONTask.ts` (`metadata.json`, `<collection name>.json`, attachments at their storage key) | Archive layout is the same; the backup writer is a sibling that does not depend on a user session. |
| Import layout | `server/queues/tasks/JSONAPIImportTask.ts` (reads the same layout, rewrites attachment redirect URLs with `REDIRECT_URL_REGEX`, creates attachments via `attachmentCreator`) | Restore as a new collection goes through this pipeline after verification. Attachment-reference rewriting is reused for in-place restore of missing attachments. |
| Zip reading limits | `server/utils/ZipHelper.ts` (`walk` with `maxEntries`, `maxTotalSize`, per-entry `readBuffer(maxSize)`) | Restore reads archives through it, so limits apply while reading. |
| Zip writing | `ZipHelper.toTmpFile` | Archives are built to a temporary file so their size is known before upload. |
| Attachment streams | `AttachmentHelper.addToArchive(zip, attachment, path, signal)` | Used for archive attachment files, with the client-disconnect signal where a request is involved. |
| Cron | `server/services/cron.ts` (in-process timers for `Hour` and `Day`), `server/routes/api/cron`, `server/queues/tasks/base/CronTask.ts` | Scheduling does not use the `Hour`/`Day` cron tasks; see R1. |
| Queues | `server/queues/tasks/base/BaseTask.ts` (`schedule`, `scheduleOptional`), Bull | Run execution and restore are background `BaseTask` subclasses. |
| Stale work | `ErrorTimedOutImportsTask`, `ErrorTimedOutFileOperationsTask`, `CleanupOldImportsTask` | Pattern for recovering stuck runs and for the 90-day run-history cleanup. |
| Locks | `server/storage/LockHelper.ts`, `Redis.ephemeralClient` | Used only for short request-path locks; the one-run-at-a-time rule is enforced in the database (R9). |
| Object storage | `server/storage/files/S3Storage.ts` (`@aws-sdk/client-s3`, `@aws-sdk/lib-storage`, `@aws-sdk/s3-presigned-post`, dynamic imports) | Pattern for lazy SDK loading. Backup destinations use their own client (R2). |
| Crypto | `server/utils/crypto.ts` (`hash`, `safeEqual`); `env.SECRET_KEY` (64 hex characters) | Key derivation for encryption and signing (R4, R5). |
| Plans | `shared/types/plans.ts` (`PlanFeature`), `shared/utils/PlanHelper`, `Team.entitlements` | Gating of hourly schedules (R11). |
| Preferences | `shared/types/team.ts` (`TeamPreference`) | Holds the two workspace settings (R10, R12). |
| Notifications | `shared/types/notifications.ts` (`NotificationEventType`), `server/emails/templates/*`, `ExportSuccessEmail.tsx` / `ExportFailureEmail.tsx` | Pattern for the failed-runs notification (R14). |
| Audit | `server/models/Event.ts`, `server/types.ts` (`BaseEvent`, typed event names) | Pattern for audit events (R15). |
| Metrics | `server/logging/Metrics.ts` (`increment`, histogram-style calls) | Pattern for run and restore metrics (R15). |
| Permissions | `server/policies/*.ts` (cancan `allow(User, action, Model, fn)`), `server/policies/collection.ts` | New `server/policies/backup.ts` (R10). |

## Decisions

### R1. Scheduling mechanism

**Decision**: A schedule dispatcher runs as an in-process timer in the cron service (`server/services/cron.ts`), every 5 minutes. Each tick selects due schedules with `SELECT ... FOR UPDATE SKIP LOCKED` inside a short transaction, advances each schedule's `nextRunAt` to its next occurrence in the workspace time zone, and enqueues a run through `afterCommit`. Paused schedules whose time has arrived get a run row with state `skipped` and no archive.

**Rationale**: The existing cron supports only `Hour` and `Day` periods. A daily run at 02:00 cannot be placed reliably with an hourly tick, and the external `/api/cron/:period` endpoint would require every self-hosted operator to add a second cron job. An in-process 5-minute timer matches the existing in-process `setInterval` pattern. `SKIP LOCKED` keeps multiple server instances from dispatching the same schedule twice.

**Alternatives considered**:
- Hourly `CronTask` that filters due schedules: rejected, because a 02:00 schedule would run up to an hour late and hourly schedules would lose precision.
- A new `TaskInterval.Minute` on the external cron endpoint: rejected, because it adds operator setup.
- One Bull delayed job per schedule: rejected, because changes to a schedule's time would need job cancellation and re-adding; the database `nextRunAt` is the single source of truth.

**Decision for review**: The dispatcher relies on the cron service process being up. This matches how the existing cron tasks already work.

### R2. Object storage client for destinations

**Decision**: Backup destinations use their own S3 client, built from `@aws-sdk/client-s3` (already a dependency) per destination and cached for the duration of a run. Uploads use `Upload` from `@aws-sdk/lib-storage` (multipart, already a dependency). The application's file storage (`server/storage/files`) is not reused, because destinations are separate buckets with separate credentials.

When a destination has credentials, they are passed explicitly. When it has none, the client is created without explicit credentials, so the AWS SDK default provider chain is used (environment variables, shared config, container or instance role, IRSA). This is the "server's own storage permissions" case in FR-004.

**Decision for review (provider limits)**: The no-credentials mode is validated for Amazon S3 only. Google Cloud Storage in interoperability mode, Cloudflare R2, Backblaze B2, Wasabi and MinIO authenticate S3 requests with keys, not with a platform identity, so the default chain does not produce usable credentials for them. For those providers the connection check fails with a clear message that credentials are required. The spec says "on the same cloud platform"; this is the narrowest reading that is still correct. It should be confirmed with the design partner.

**Alternatives considered**:
- Reusing `server/storage/files/S3Storage`: rejected, because it is bound to the application bucket and its environment settings.
- Adding `@google-cloud/storage` for GCS identity: rejected for this release, because it is a second storage protocol for one provider and the spec requires S3-compatible only.

### R3. Archive construction

**Decision**: A backup writer (`server/commands/backupArchiveWriter.ts`, name to be confirmed in tasks) produces the archive. It reuses the JSON export layout and the serialization helpers used by `ExportJSONTask`, but it:
- does not call `collection.structureFor(user)`. It reads `collection.documentStructure` and loads documents by collection, because a run has no user (FR-041);
- includes personal collections only when they are part of an explicitly selected list, and never in a whole-workspace run (FR-009);
- writes to a temporary file with `ZipHelper.toTmpFile`, counting bytes as it goes and stopping when the operator's `BACKUP_MAX_ARCHIVE_SIZE` is exceeded (FR-021). The run then fails before any upload;
- adds attachments with `AttachmentHelper.addToArchive` only when "Include attachments" is on.

**Rationale**: Scheduled runs have no user, so the per-user structure and policy checks in `ExportJSONTask` do not apply. Building the archive to a temporary file means the size limit can be enforced before upload and the upload can be retried from a complete file.

**Risk**: A 20 GB archive needs 20 GB of free disk on the worker while it is built. This is documented in the operator guide.

### R4. Manifest and signature

**Decision**: The archive contains `backup-manifest.json` and `backup-manifest.sig`.
- `backup-manifest.json` lists `manifestVersion`, `workspaceId`, `scheduleId`, `runId`, `createdAt`, and for every other file in the archive its path, size and SHA-256 checksum.
- `backup-manifest.sig` is the base64 HMAC-SHA256 of the exact bytes of `backup-manifest.json`. The HMAC key is derived from `SECRET_KEY` with HKDF-SHA256, using the info string `scheduled-backups:manifest:<workspaceId>`, where `workspaceId` is the value in the manifest being verified.

**Rationale**:
- Signing the exact bytes avoids canonical JSON, which is a common source of verification bugs.
- Deriving the key from the manifest's `workspaceId` means a signature is bound to the workspace that wrote it, as the spec requires, and an archive from another workspace on the same server can still be verified for restore as a new collection (spec assumption on cross-workspace archives).
- Changing `workspaceId` in the manifest changes the derived key, so the signature fails.

**Limits**: The signature proves that the archive was written by a server holding the same `SECRET_KEY`. Rotating `SECRET_KEY` makes older signatures unverifiable, as the spec's assumption already states. Checksums stay checkable without the key.

**Alternatives considered**: Ed25519 with a server-held private key. Rejected for this release because it adds key storage and rotation, and an HMAC keyed from the existing server secret meets the spec's "only the Outline server can produce" requirement.

### R5. Encryption of destination credentials

**Decision**: Destination credentials (access key ID and secret access key, stored together as one JSON blob) are encrypted with AES-256-GCM. The key is derived from `SECRET_KEY` with HKDF-SHA256 using the info string `scheduled-backups:destination-credentials`. Each value stores its IV, auth tag and ciphertext. The API returns only `hasCredentials` and `secretLast4`.

**Rationale**: No encryption-at-rest helper exists in `server/utils/crypto.ts`. Deriving from `SECRET_KEY` avoids a new mandatory environment variable. The same rotation caveat as R4 applies: rotating `SECRET_KEY` makes stored credentials unreadable, so the operator guide must say so and the connection check must report "stored credentials cannot be decrypted" as a distinct error.

**Decision for review**: Using `SECRET_KEY` rather than a dedicated `BACKUP_ENCRYPTION_KEY` is a convenience choice. A dedicated key can be added later without a schema change, because the stored format includes a key version field.

**Logging**: Credentials, and any error text that echoes them, are never logged or put in audit events (FR-042). Logging goes through the existing sanitization in `server/logging`.

### R6. In-place restore

**Decision**: In-place restore runs as a background `BaseTask` subclass that:
1. Verifies the signature and every checksum before any write (FR-027). It reads entries through `ZipHelper.walk` with the entry-count and total-size limits (FR-031).
2. Runs the restore in batches, each batch in a transaction. Each page is matched by its archived `id`:
   - a live page is updated to the archived title, content, icon and position as a new revision, through the existing `documentUpdater` and document-move commands so that notifications, search and collaboration behave as for an ordinary edit (FR-030);
   - a trashed page (soft-deleted) is restored by clearing `deletedAt`;
   - a permanently deleted page is recreated with its archived `id` and `urlId`;
   - a page in another collection is moved back to the target collection at its archived position.
3. Content replacement follows the repository's collaboration rules: the state is normalized with `withTrailingNode`, applied with `DocumentHelper.applyToState`, and the existing state is read under a row lock held until the save.

**Rationale**: Reusing existing commands keeps side effects identical to normal edits, which FR-030 requires. Preserving `id` and `urlId` is what makes links resolve again (SC-004).

**Rules for trashed or permanently deleted pages**: The restored `urlId` must not collide with a live page. The spec's cross-workspace refusal (FR-025) is checked before any write by comparing every archived page id with ids already in the database under another team.

### R7. Restore as a new collection

**Decision**: Restore as a new collection reuses the existing JSON import pipeline (`JSONAPIImportTask`, creating new identifiers) after the archive has passed verification. The only new step is verification, which runs first and labels unverified archives (FR-028).

**Rationale**: FR-023 requires the same behaviour as the JSON import. Reuse keeps one import path.

### R8. Attachments in restore

**Decision**:
- Attachment references in the archive are matched by attachment `id` against attachments in the same team (FR-026). Matching attachments are linked, not re-uploaded.
- Missing attachments are created from the archive file with `attachmentCreator`. They receive new identifiers, and the references in the restored documents are rewritten. The rewriting uses the same approach as `JSONAPIImportTask`.
- With "Include attachments" off, no attachment files are present; existing attachments are left untouched (spec edge case).

**Decision for review**: Missing attachments get new identifiers rather than their original ones. The spec allows this ("uploaded from the archive and the page references are updated to the new copies"), and it avoids reusing an identifier that might belong to another team.

### R9. Concurrency and one-run-at-a-time

**Decision**: Enforced in the database with partial unique indexes on `backup_runs`:
- at most one `running` run per `scheduleId` for scheduled and manual runs (FR-012);
- at most one `running` restore per `targetCollectionId` (spec assumption: concurrent restores are serialized; the second is refused with a message).

A run that stops without finishing (process died) is moved to `failed` by a timed-out task, using the same approach as `ErrorTimedOutImportsTask`.

**Alternatives considered**: A Redis lock with `LockHelper`. Rejected as the primary guard because a crash can leave the lock held and the database constraint is atomic with the run row. Redis remains available for short request-path rate limits.

### R10. Permissions and workspace settings

**Decision**:
- A new team preference, `TeamPreference.CollectionManagersCanManageBackups` (default `true`), controls whether collection managers can add destinations and create schedules (FR-032, FR-033). Only admins can change it.
- A new policy file `server/policies/backup.ts` expresses FR-034 to FR-038 with cancan rules. Schedule policies use the collections in the schedule: a non-admin editor must manage every collection in it (FR-011). A whole-workspace schedule is admin-only (FR-009).
- Archive listing, upload and restore require the same read access to every collection in the archive (FR-036). This is the spec's stricter archive rule.
- In-place restore additionally requires manage rights on the target collection (FR-037).

**Rationale**: A preference fits the existing pattern for team settings. The policies follow the existing collection and team rules.

**Alternative considered**: A separate table of backup roles. Rejected because the spec's rules derive from collection membership and admin status, which existing policies already compute.

### R11. Plan gating of hourly schedules and cloud availability

**Decision**: A new `PlanFeature.HourlyBackups` (hourly schedules, FR-017) and `PlanFeature.ScheduledBackups` (Business and Enterprise on cloud, FR-039) are added to `shared/types/plans.ts`. Checks use `Team.entitlements`. On self-hosted instances both are granted to all, and an operator switch can disable backups entirely (`BACKUP_ENABLED`, FR-039). Beta on cloud is limited with an environment setting that lists allowed team IDs.

**Decision for review**: The exact cloud plan data source is not confirmed in this pass. `PlanHelper.defaultPlan` currently returns the default plan, so this decision assumes the cloud plan mapping supplies `PlanFeature` values in production. Tasks must confirm this before the gate is wired.

### R12. Workspace time zone

**Decision**: Add `TeamPreference.Timezone` (IANA name, default `"UTC"`), editable by admins. Times are converted with `Intl.DateTimeFormat` and `date-fns` helpers already in the repository, so no new dependency is needed. Changing the zone affects the next scheduled run (spec edge case).

**Decision for review**: The spec refers to "the workspace's time zone" without a setting existing today. This is the minimal setting that meets it. Per-user time zones exist in `User` and are not used, because schedules belong to the workspace.

### R13. Private and plain-HTTP endpoints

**Decision**: Private-network and plain-`http` endpoints are accepted (spec FR-002). On self-hosted instances no further restriction applies. On cloud, endpoints that resolve to loopback, link-local (including the instance metadata address), or unspecified addresses are refused by default, with an operator allowlist (`BACKUP_ALLOWED_ENDPOINT_HOSTS`) for exceptions. Resolution happens before the connection check and again through the HTTP agent for each request.

**Rationale**: A workspace admin can point a destination at any address the server can reach. Blocking link-local addresses on cloud prevents the connection check being used to read instance metadata. The spec calls this a planning risk, and this is the mitigation.

**Alternatives considered**: Reusing `server/utils/fetch` request filtering as is. Rejected because it would block the private-network MinIO case the spec requires.

### R14. Failure notification

**Decision**: A new `NotificationEventType.BackupScheduleFailed` and a new email template (`BackupScheduleFailedEmail.tsx`) follow the `ExportSuccessEmail` / `ExportFailureEmail` pattern. The schedule's `consecutiveFailures` counter is incremented on each failed run and reset on success. When it reaches three, the creator and workspace admins receive an email and an in-app notification. Recipients are reloaded in the template's `beforeSend` so that recipients who have since left or unsubscribed are skipped (AGENTS.md rule for subscription-controlled email).

**Decision for review**: The notification is sent once per threshold crossing, not on every failure after it, to avoid alert fatigue.

### R15. Audit events and metrics

**Decision**: Audit events use new typed names in `server/types.ts`: `backup_destinations.create|update|delete|check`, `backup_schedules.create|update|delete|pause|resume|run`, and `backup_runs.restore`. Each event carries the actor, time, IP and the changed field names. Secret values are never included (FR-042). Metrics are recorded through `Metrics` for run outcome, run duration, archive size, restore duration and connection-check failures by provider (FR-043).

### R16. Limits

**Decision**:
- `BACKUP_MAX_ARCHIVE_SIZE`: default 20 GB (FR-040, FR-021).
- Restore limits: total uncompressed size from `FILE_STORAGE_WORKSPACE_IMPORT_MAX_SIZE`, entry count from a new `BACKUP_RESTORE_MAX_ENTRIES` (default 100,000), per-entry size from the existing per-entry import limit. Limits are enforced while reading through `ZipHelper.walk` (FR-031).
- Connection check timeout: 30 seconds per step.

### R17. Testing approach

**Decision**: Unit tests are colocated (`*.test.ts`) for the manifest, signature, encryption, schedule time computation, policies and the archive writer. Storage is mocked with an in-memory S3 client placed in `server/__mocks__` or `server/test` helpers, not in new test directories. Any test that uses `vi.mock` or `vi.resetModules` starts with `// @vitest-isolate true`. End-to-end checks against a real S3-compatible service (MinIO) are documented in `quickstart.md` and run through the `verify-outline` workflow, not in the default suite.

### R18. Constitution

**Decision**: `.specify/memory/constitution.md` is still the unfilled template (placeholder principles). No constitution gates exist, so the plan's Constitution Check uses the repository's `AGENTS.md` rules as its gates. This is recorded in `plan.md`.

## Open items resolved by this research

| Item | Resolution |
|------|------------|
| Scheduling precision | R1: 5-minute dispatcher with database claim |
| Provider credential modes | R2: no-credential mode for Amazon S3 only, flagged for review |
| Manifest verification | R4: signed exact bytes, workspace-bound key |
| Secret storage | R5: AES-256-GCM, key derived from `SECRET_KEY` |
| Restore side effects | R6: existing document commands, collaboration rules |
| Concurrency | R9: partial unique indexes |
| Workspace time zone | R12: new team preference, default UTC |
| Plan gating source | R11: confirm in tasks |
