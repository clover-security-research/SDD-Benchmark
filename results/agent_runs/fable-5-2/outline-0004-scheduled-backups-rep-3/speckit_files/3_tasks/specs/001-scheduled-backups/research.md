# Phase 0 Research: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every open point was decided from the specification and from what the repository already does, and is recorded here. Items that product or engineering should confirm are collected in [Decisions to confirm](#decisions-to-confirm) at the end.

All paths are relative to the repository root.

---

## R1. Where the feature lives: core, not a plugin

- **Decision**: Build in core. Models in `server/models/`, policies in `server/policies/`, routes in `server/routes/api/`, tasks and processors in `server/queues/`, client models/stores/scenes in `app/`, shared enums and validation in `shared/`.
- **Rationale**: The feature changes core surfaces that plugins cannot reach through `PluginManager` hooks: `Team` preferences, the collection menu, the collection Overview tab, `presentCollection`, the JSON export writer, the JSON import task, document restore, the attachment upload presets and the outbound-request filter. Its closest relatives (`FileOperation`, `Import`, `ExportJSONTask`, `JSONAPIImportTask`) are all core.
- **Alternatives considered**: A `plugins/backups` plugin like `plugins/webhooks`. Rejected: roughly half of the work would still be core edits, and the plugin hooks (`Hook.API`, `Hook.Task`, `Hook.Processor`, `Hook.Settings`) offer no way to add a collection menu item, an Overview indicator or a team preference.

## R2. Talking to customer storage

- **Decision**: A new `server/storage/backups/BackupStorage.ts` builds one short-lived `S3Client` per operation from a `BackupDestination`, using the already-installed `@aws-sdk/client-s3` and `@aws-sdk/lib-storage` (multipart `Upload`). It does not extend or reuse `server/storage/files/S3Storage.ts`, which is a singleton bound to the instance's own bucket and environment variables.
- **Rationale**: All seven listed providers speak the S3 API with an endpoint, region and path-style switch (FR-005, FR-006). Keeping a separate class guarantees backups never touch `FileStorage` (FR-054) and that instance storage never sees customer credentials.
- **Rules the client must follow** (each is a test):
  1. In access-key mode the client is always constructed with explicit `credentials: { accessKeyId, secretAccessKey }`. A missing key or secret is an error; it never falls through to the SDK's default credential chain (FR-012 "never silently interpreted").
  2. In server-credentials mode no `credentials` are passed, so the SDK default chain is used. The mode is only reachable through the gate in R5.
  3. `forcePathStyle` comes from the destination. `followRegionRedirects` stays off. The SDK does not follow HTTP redirects for S3 operations; a 3xx is reported as a failed step.
  4. Every request goes through the filtering request handler in R3.
  5. Every call takes an `AbortSignal`; Check connection steps use `AbortSignal.timeout(20_000)` (FR-009).
- **Provider presets** (endpoint template and path style only, FR-006) live in `shared/utils/BackupProviders.ts` so the form and the server agree: Amazon S3 (`https://s3.<region>.amazonaws.com`, virtual-host), Cloudflare R2 (`https://<account>.r2.cloudflarestorage.com`, region `auto`, virtual-host), Backblaze B2 (`https://s3.<region>.backblazeb2.com`), Wasabi (`https://s3.<region>.wasabisys.com`), Google Cloud Storage (`https://storage.googleapis.com`, region `auto`), MinIO (empty endpoint, path-style), Other (empty, path-style). Presets only pre-fill; nothing is locked.
- **Alternatives considered**: Extending `BaseStorage`/`S3Storage` with per-call configuration (rejected: mixes two trust domains in one class and risks default-credential fallback). A generic HTTP client with hand-rolled SigV4 (rejected: the SDK is already a dependency).

## R3. Outbound address rule (FR-008)

- **Finding**: `server/utils/fetch.ts` builds per-request agents from `server/utils/requestFilteringAgent` (direct connections, validated in the DNS lookup hook so re-resolution is covered) or from `FilteringHttpProxyAgent`/`FilteringHttpsProxyAgent` (when a proxy is configured). The allowlist is `env.ALLOWED_PRIVATE_IP_ADDRESSES`. Two gaps matter for backups:
  1. `validateIPAddress` checks the allowlist *before* the range checks, so an operator range such as `169.254.0.0/16` would also allow the metadata address. Link-local `169.254.169.254` is only blocked as "private", not as "meta" (the meta check covers only the unspecified range).
  2. The agent builder (`buildAgent`) is private to `fetch.ts`, so the AWS SDK cannot use it.
- **Decision**:
  1. Export the agent builder from `server/utils/fetch.ts` (as `buildFilteringAgent`) and give `RequestFilteringAgentOptions` a `denyIPAddressList` that is evaluated **before** the allowlist. Existing callers are unaffected because the default list is empty.
  2. `BackupStorage` passes a fixed, non-configurable deny list of cloud-metadata addresses: `169.254.169.254`, `169.254.170.2`, `169.254.170.23`, `100.100.100.200`, `fd00:ec2::254`, `fd20:ce::254`. IPv4-mapped IPv6 forms are unwrapped before matching.
  3. `BackupStorage` uses `@smithy/node-http-handler`'s `NodeHttpHandler` with `httpAgent`/`httpsAgent` from the builder, with `allowPrivateIPAddress: false` and `allowIPAddressList: env.ALLOWED_PRIVATE_IP_ADDRESSES`. `@smithy/node-http-handler` is already in `yarn.lock` as a transitive dependency of the AWS SDK; it is added to `package.json` as a direct dependency at the same range (`^4.14.2`).
  4. The same validation runs once at save/check time to give a friendly "this address is not allowed" message before any request is sent (User Story 1, scenario 4). The connection-time check is the authoritative one and covers scheduled runs long after save.
- **Rationale**: Reuses the operator allowlist the spec names, enforces on every connection, and closes the metadata gap without changing behaviour for other callers.
- **Alternatives considered**: Validating the hostname only when the destination is saved (rejected: DNS rebinding and later re-resolution). A separate backup-only allowlist variable (rejected: the spec says the same allowlist).

## R4. Reporting storage errors (FR-010)

- **Decision**: A single helper, `BackupStorage.toStorageError(err)`, converts anything thrown by the SDK into `{ httpStatus?: number; code?: string; message: string }`:
  - `httpStatus` from `err.$metadata.httpStatusCode`.
  - `code` only when the SDK parsed a storage-service error (`err.name`/`err.Code` present, not `UnknownError`, not a deserialization failure) and it matches `^[A-Za-z0-9._-]{1,64}$`.
  - `message` is the service's message with control characters removed, collapsed whitespace and a 300-character cap. When no recognizable storage error was parsed, the message is the fixed text "The storage service returned a response that is not a storage error." plus the status.
  - Address-rule refusals map to a fixed "This address is not allowed" message; timeouts to "The storage service did not respond within 20 seconds."
  - `err.$response`, raw bodies, headers, request signing data and credentials are never read into the result.
- This one shape is what is stored on runs and check results, shown in the UI, put in notifications and written to logs.
- **Rationale**: Keeps the codes support needs while making it impossible to echo an internal web page.
- **Alternatives considered**: Sanitising at each call site (rejected: easy to miss one).

## R5. Server-credentials mode (FR-012, FR-013)

- **Decision**: Two new variables in `server/env.ts`: `BACKUPS_ALLOW_SERVER_CREDENTIALS` (boolean, default `false`) and `BACKUPS_SERVER_CREDENTIALS_BUCKETS` (comma list, required when the first is true via `@CannotUseWithout`). The mode is available only when all hold: not `env.isCloudHosted`; the switch is on; the destination's bucket is in the list; the bucket is not the instance's own (`env.AWS_S3_UPLOAD_BUCKET_NAME`); the actor is a workspace admin. In this mode the endpoint is not taken from the request: the client uses the instance's configured S3 endpoint and region, so ambient credentials are never used to sign requests to an arbitrary host.
- `credentialMode` is an explicit enum on the destination (`access_key` | `server`). An empty access key with `access_key` mode is a validation error.
- **Instance-storage guard** (FR-013, both modes): reject when the bucket equals `env.AWS_S3_UPLOAD_BUCKET_NAME` and the endpoint host equals the host of `env.AWS_S3_UPLOAD_BUCKET_URL`/`env.AWS_S3_ACCELERATE_URL` (or both are AWS-hosted endpoints). In server mode the bucket-name match alone is enough to refuse.
- **Rationale**: Matches deviation D2 in the spec.
- **Alternatives considered**: Allowing a free endpoint in server mode (rejected: SigV4 requests signed with the instance role would be sent to hosts the operator never named).

## R6. Storing credentials (FR-015, FR-016)

- **Decision**: `secretAccessKey` is a `BLOB` column using the existing `@Encrypted` decorator (`server/models/decorators/Encrypted.ts`, AES-256-CBC keyed by `SECRET_KEY`), marked `@SkipChangeset` so it never enters event changesets. The presenter never emits it. `accessKeyId` is a plain string column; the presenter returns it in full to admins and the creator, otherwise only the last four characters. `credentialsUpdatedAt` is set whenever key id, secret or mode changes.
- On update: an empty secret keeps the saved one unless `endpoint` or `credentialMode` changed, in which case a secret is required (FR-016, D10).
- **Rationale**: This is how the codebase already stores integration tokens.
- **Alternatives considered**: A new AEAD scheme (rejected: out of scope; consistency with existing encrypted columns matters more here).

## R7. Archive contents and format (FR-034)

- **Finding**: `server/queues/tasks/ExportJSONTask.ts` writes one `<collection>.json` per collection, attachment files under their storage keys and `metadata.json`. It currently stamps `exportVersion: 1`; there is no "version 2" anywhere in the repository. It is tied to a `FileOperation` and a `User` (for `includeEmails` and for `metadata.json`).
- **Decision**:
  1. Extract the archive-building logic of `ExportJSONTask` into `server/utils/JSONArchiveWriter.ts`, parameterised by collections, `includeAttachments`, `includeEmails` and the metadata author. `ExportJSONTask` becomes a thin caller, with unchanged output (its existing tests guard this).
  2. Backups use the writer with `includeEmails: false` and a null author, so scheduled archives contain no email addresses and do not depend on any person (FR-021).
  3. The archive keeps whatever `exportVersion` the exporter emits at the time. This plan does not introduce a new export version. The manifest carries its own `manifestVersion`.
  4. Collections are loaded with `Collection.unsafeFindAll({ scope: "withDocumentStructure" })` restricted to `teamId`, `ownerId IS NULL` (never personal), not archived, not deleted; for collection-scoped schedules additionally `id IN (schedule collections)`.
- **Rationale**: One writer means backups and manual exports cannot drift, and the archive stays importable by the existing JSON import.
- **Alternatives considered**: Subclassing `ExportTask` with a fake `FileOperation` (rejected: `ExportTask` stores into instance `FileStorage`, which FR-054 forbids, and needs a user).

## R8. Manifest and signature (FR-035 to FR-040)

- **Decision**: Two extra entries at the archive root, written last: `backup-manifest.json` and `backup-manifest.sig`. Format in [contracts/archive-format.md](./contracts/archive-format.md).
  - **Key**: `HKDF-SHA256(ikm = SECRET_KEY bytes, salt = team id bytes, info = "outline:scheduled-backups:manifest:v1")`, 32 bytes, derived on demand via `crypto.hkdfSync`. Never stored. The `info` label is unique to this purpose.
  - **Signature**: `HMAC-SHA256(key, exact bytes of backup-manifest.json)`, hex. Compared with `crypto.timingSafeEqual` on equal-length buffers.
  - **Checksums**: the writer hashes every entry as it is added (buffers directly, attachment streams through a hashing pass-through). `AttachmentHelper.addToArchive` gains an optional stream transform for this.
  - **Verification** (`server/utils/BackupManifest.ts`): signature valid; `teamId` equals the restoring workspace; every listed file present with matching SHA-256; no entry outside the manifest other than the two manifest files; no duplicate entry names. Entries are hashed while streaming under `ImportValidation.maxZipEntries` and a total-bytes cap, per the repository rule on limits while consuming. `ZipHelper`'s entry handle gains a streaming read alongside `readBuffer`.
  - **Destination archives** must verify; no manifest or signature equals failure. **Uploaded archives**: manifest present → must verify; manifest absent → "Created outside Scheduled Backups", explicit confirmation, run recorded `unverified`. An upload with a manifest but no signature (or the reverse) is a failure.
- **Import compatibility**: `JSONAPIImportTask.processBootstrap` loads every root-level `.json`. It must skip `backup-manifest.json` the same way it treats `metadata.json`, so archives stay importable by the plain JSON import.
- **Rationale**: Per-workspace, per-purpose key with no key storage; verification is complete (added, removed and altered files all fail).
- **Alternatives considered**: Asymmetric signatures (rejected: needs key storage and rotation, which the spec puts out of scope). Signing with `SECRET_KEY` directly (rejected: FR-036 requires a key no other workspace or purpose shares).

## R9. Size cap and "nothing partial" (FR-032)

- **Decision**: `BACKUPS_MAX_ARCHIVE_SIZE` in `server/env.ts` (bytes, default 20 GB). The run builds the archive to a temp file with the existing `ZipHelper.toTmpFile`, counting bytes as entries are added and aborting as soon as the running total passes the cap; the final file size is checked again. Upload uses `@aws-sdk/lib-storage` `Upload` (multipart). On any failure or abort the multipart upload is aborted and, if an object was created, it is deleted. An archive index row is written only after the upload completes.
- **Rationale**: Multipart completion is atomic on S3-compatible stores, so a failed run leaves no object. Temp-file build is what exports already do.
- **Constraint**: Workers need free temp space up to the cap. Documented in quickstart.
- **Alternatives considered**: Streaming the zip straight into the upload (rejected for now: the manifest needs all checksums before the last entry, which works with streaming, but retry and size accounting are simpler and already proven with a temp file).

## R10. Scheduling (FR-027, edge cases)

- **Finding**: Cron tasks run hourly or daily (`TaskInterval`), from the in-process `cron` service or the `/api/cron.*` endpoint, with up to 10 minutes of stagger. There is no minute-level tick. The task queue is Bull with delayed jobs and `jobId` de-duplication.
- **Decision**:
  1. Each schedule stores `nextRunAt` (UTC), recomputed whenever timing, pause state or the workspace time zone changes and after each occurrence is handled.
  2. `ScheduleBackupRunsTask` (a `CronTask`, hourly) selects schedules with `nextRunAt <= now + 90 minutes` in teams where the feature is on, and enqueues `BackupRunTask` as a delayed Bull job at `nextRunAt` with `jobId = backup:<scheduleId>:<nextRunAt ISO>`. The 90-minute look-ahead covers the hourly tick plus stagger; duplicate enqueues collapse on `jobId`.
  3. Creating, retiming or resuming a schedule enqueues its next occurrence directly from `afterCommit` with `scheduleOptional` when it falls inside the look-ahead window.
  4. `BackupRunTask` re-reads everything at execution time: feature gates, schedule exists, the occurrence still equals `nextRunAt` (otherwise it exits silently, the schedule was retimed). Then, in one transaction with a row lock on the schedule: paused → insert a `skipped` run; a run already in progress → insert a `skipped` run ("previous run still in progress"); otherwise insert a `running` run. It then advances `nextRunAt` to the first occurrence strictly after now. Advancing past now is what makes catch-up "at most one".
  5. Occurrences whose time has already passed when the scheduler sees them (workers were down) are enqueued with no delay: one catch-up run.
  6. One run in progress per schedule is also enforced by a partial unique index (see data model), so Run now and the scheduler cannot race.
  7. `ErrorTimedOutBackupRunsTask` (hourly) fails runs stuck in `running` for more than 12 hours, following `ErrorTimedOutFileOperationsTask`.
  8. `BackupRunTask` and `BackupRestoreTask` use `attempts: 1`. A failed backup is retried by the next occurrence; automatic Bull retries of multi-gigabyte work would overlap and confuse failure counting.
- **Time zones**: Occurrence math lives in `shared/utils/BackupScheduleHelper.ts` (used by server and by the form's "Next run" preview) and uses `@date-fns/tz` (new dependency, the official time-zone companion of the already-used `date-fns` v4). A local time that does not exist moves to the next valid instant; a local time that occurs twice runs at the first instant only.
- **Workspace time zone**: `Team` has no time zone today (only `User.timezone`). A new team preference `TeamPreference.BackupTimezone` holds an IANA zone; it defaults to the enabling admin's `timezone`, falling back to `UTC`. Changing it recomputes `nextRunAt` for the team's schedules.
- **Operational note**: Installations that only call the daily cron endpoint do not get hourly ticks; the in-process `cron` service or an hourly call is required for backups. Stated in quickstart.
- **Alternatives considered**: A new per-minute `TaskInterval` (rejected: changes the cron contract for every deployment). Bull repeatable jobs per schedule (rejected: time-zone and DST handling would be delegated to Bull's cron parser and state would live in Redis rather than the database).

## R11. Who may do what (FR-002, FR-019 to FR-024, FR-042)

- **Finding**: "Manage" on a collection is `CollectionPermission.Admin` membership, directly or via a group; `can(user, "update", collection)` is the existing ability for it (admins included). Policies are cancan-style in `server/policies/`.
- **Decision**:
  - `server/models/helpers/BackupAccessHelper.ts` provides `managedCollectionIds(user)`: active, non-personal collections in the user's team where the user has `Admin` permission through `user_memberships` or `group_memberships`. For workspace admins it is "all non-personal collections".
  - Team-level ability `readBackups` = feature on (R12) and (admin, or toggle on and member role and `managedCollectionIds` non-empty). Guests and viewers are always refused, whatever their collection permissions (FR-003).
  - Schedule abilities are computed from the schedule's collection ids and the actor's managed ids: `read`/`operate` (rename, retime, pause, resume, run, remove own collections) need an intersection; `manage` (destination, folder, retention, attachments switch, add collections, delete) needs the schedule's set to be a subset. Whole-workspace schedules are admin-only for everything.
  - Because these checks need a per-request set, policies take a small precomputed `managedCollectionIds` on the loaded model (same pattern as memberships being preloaded for collection policies), and the route passes the helper's result. Every request recomputes it (FR-004).
  - Personal collections cannot be put in a schedule or be an in-place restore target in this release.
  - Archive access (FR-042): from the `backup_archives` index row (collection ids recorded by the run), then re-confirmed against the verified manifest inside the restore task. Admin-only when the row is missing, the schedule was whole-workspace, or the key is outside the index.
- **Rationale**: Reuses the meaning of "manage" already in `server/policies/collection.ts`.

## R12. Feature gates (FR-001, FR-033)

- **Decision**: One function, `BackupAccessHelper.isEnabled(team)`, used by routes, policies, the scheduler and tasks:
  - instance: `env.BACKUPS_ENABLED` (new, default `true`);
  - cloud only (`env.isCloudHosted`): `teamHasEntitlement(team, PlanFeature.ScheduledBackups)` (new feature, included in Business and Enterprise) or, during beta, the server-side `TeamFlag.ScheduledBackups`;
  - workspace: `TeamPreference.BackupsEnabled` (new, default `false`; an admin turns it on).
  - Hourly: allowed when not cloud-hosted, or `teamHasEntitlement(team, PlanFeature.HourlyBackups)` (new; `PlanHelper.features[Plan.Business]` is changed from "all features" to "all except `HourlyBackups`").
- Self-hosted teams resolve to `Plan.Community`, so plan checks are applied only when cloud-hosted; otherwise self-hosted would lose the feature.
- `TeamPreference.CollectionManagersCanBackup` (new, default `true`).
- **Rationale**: Mirrors how other entitlements and preferences are checked (`teamHasEntitlement`, `team.getPreference`).

## R13. Restore as new collection (FR-044)

- **Finding**: JSON import is the `Import` pipeline: `Import.createWithCtx({ service: JSON, scratch: { storageKey } })` → `JSONImportsProcessor` → `JSONAPIImportTask`. The public routes (`collections.import`, `imports.create`) and the `Import` read policy are admin-only. Uploading with `AttachmentPreset.WorkspaceImport` is also admin-only.
- **Decision**:
  1. `BackupRestoreTask` verifies the archive, then creates the `Import` itself (authorised by the backup policies, not by `createImport`) and links it on the run (`importId`). `BackupRunImportProcessor` mirrors `imports.update`/`imports.processed` into the run's state, progress and summary, so non-admins follow progress through the run and never need to read the `Import`.
  2. Destination archives are staged for the import pipeline as a private, expiring `Attachment` owned by the restoring user in instance storage, removed when the run finishes. This is a transient working copy for an operation the user asked for, not a backup location (FR-054 is about where backups are written).
  3. A new upload preset `AttachmentPreset.BackupRestore` (size limit `env.FILE_STORAGE_WORKSPACE_IMPORT_MAX_SIZE`, own storage key namespace) is authorised by `readBackups` or by managing at least one collection through the collection menu path. A restore accepts an `attachmentId` only when the attachment's `userId` is the requester, its `teamId` is the requester's team and its key is in that namespace (FR-043).
  4. The import runs with no `permission` input, so new collections are private and the restorer is their manager. Implementation must confirm, with tests, that `JSONAPIImportTask` takes no permission, membership or sharing data from the file, and add the restorer as `Admin` member if the pipeline does not already do so.
  5. A new `Import.scratch` flag, `attributeToCreator`, makes `JSONAPIImportTask` ignore `createdById`/`createdByName`/`createdByEmail` from the file. It is set for unverified archives restored by non-admins (FR-046). Readers of `scratch` treat the flag as optional so already-queued imports keep working.
- **Alternatives considered**: Opening `collections.import` to non-admins (rejected: changes an unrelated permission). A second importer (rejected: duplicate code, drift).

## R14. Restore in place (FR-045 to FR-050)

- **Finding**: Useful building blocks: `documentCreator` accepts `id` and `urlId`; `Document.restoreTo` un-deletes into a collection and re-adds to the structure; `documentRestorer` shows the row-lock pattern for content replacement; `rewriteAttachmentReferences` in `JSONAPIImportTask.ts` rewrites attachment ids; permanent deletion removes the row (`force: true`), so "permanently deleted" ids fall under "exists nowhere".
- **Decision**: A new command `server/commands/backupInPlaceRestorer.ts`, called by `BackupRestoreTask`:
  1. **Re-authorise at execution** (FR-004): reload the user; refuse when suspended, deleted, feature off, no longer `update` on the target, or no longer allowed the archive.
  2. **Classify without reading content**: one unscoped, `paranoid: false` query for the archive's document ids selecting only `id, teamId, collectionId, deletedAt, archivedAt, template`. Outcomes:
     - same team, `collectionId` = target, live → **update**;
     - same team, `collectionId` = target, deleted or archived → **bring back**, then update;
     - no row → **create** with the archived `id` and `urlId` (if the `urlId` is already used by any document, skip with the generic reason, since the original URL cannot be honoured);
     - anything else (other collection, other team, draft without collection, template) → **skip**, reason "This page now lives somewhere else", with no further detail and no further query on that row.
  3. **Apply** parents before children, one transaction per page, so a failure part-way leaves every earlier page committed and individually revertible, and the summary lists exactly what changed (FR-050). `teamId` and `collectionId` always come from the target, never from the file.
  4. **Content replacement** follows the repository rule: normalise with `withTrailingNode`, read `state` under a `NO_KEY_UPDATE` row lock held through the save, apply with `DocumentHelper.applyToState`, save with the restorer's context so the normal `documents.update` event fires. A revision of the pre-restore content is ensured before the change and a revision attributed to the restorer is created after it.
  5. **Position**: `parentDocumentId` is the archived parent when that parent is in the target collection after classification, otherwise the collection root. In the collection structure, restored pages are placed in archived sibling order; pages not in the archive keep their relative order and parents. The collection row is locked with `NO_KEY_UPDATE` (`lock.of` the collection) for each structure change.
  6. **Authorship of created pages**: verified archive, or an admin restoring an unverified one → the archived author if that id is a non-deleted user of this team, else the restorer; unverified archive restored by a non-admin → always the restorer.
  7. **Attachments** (FR-047): look up referenced ids unscoped selecting `id, teamId, documentId`. Reuse only when `teamId` is this team and `documentId` is the page being restored or a page currently in the target collection. Otherwise, if the archive holds the file, create a new attachment with `attachmentCreator` (new id, owned by the restorer, attached to the page) and rewrite references; if not, leave the archived reference and report it as missing. Existing attachment access is by the attachment's own owner (`server/policies/attachment.ts`), so an untouched reference does not grant access.
  8. **Never touched**: collection permissions, memberships, sharing, settings, and pages not in the archive (FR-046).
  9. **One restore per target collection**: partial unique index on runs (data model) plus a friendly pre-check.
- **Events**: each page goes through the same model save/restore paths as an edit or un-delete, so revisions, notifications, backlinks and search indexing run through existing processors (FR-049).
- **Alternatives considered**: Reusing the import pipeline with "keep ids" (rejected: it is built to create, and has none of the containment rules). One big transaction (rejected: FR-050 wants partial progress preserved; long transactions would also hold collection locks for the whole restore).

## R15. Archive index and retention (FR-025, FR-028, FR-042)

- **Decision**: A `backup_archives` table records every object a backup run wrote (destination, schedule, key, size, collection ids, manifest digest). It is the only source for retention and for non-admin listing:
  - **Retention** after a successful run: take this schedule's live index rows, newest first, and delete objects beyond `retentionCount` by exact key, then mark the rows deleted. Nothing is ever deleted by listing a prefix. A failed delete leaves the row live, records a warning on the (still Complete) run and is retried next run.
  - **Listing for non-admins**: index rows for the destination whose `collectionIds` are a subset of what the person manages, excluding whole-workspace rows.
  - **Admins** additionally get a bucket listing under the destination prefix (`ListObjectsV2`, paginated, `.zip` only); keys with no index row are labelled as not attributed to a schedule. These must still verify to be restored.
  - **Direct key**: normalised, must start with the destination prefix, must not contain `.`/`..` segments, then the same access rule applies.
- **Folders**: `folder` = validated prefix or slug of the name, unique per destination among live schedules (partial unique index on `lower(folder)`); a prefix that is an ancestor or descendant of another schedule's folder on the same destination is also refused, so no schedule's folder contains another's.
- **Rationale**: Run history expires after 90 days (FR-029), but archives can live much longer (weekly × 365). Keeping the index separate from run history lets history expire without losing attribution.
- **Alternatives considered**: Deriving everything from `backup_runs` (rejected: conflicts with 90-day history). Trusting the bucket listing and manifests alone (rejected: needs a download per archive to authorise a listing, and lets anyone who can write to the bucket shape the list).

## R16. "Last backed up" (FR-051)

- **Decision**: New nullable column `collections.lastBackupAt`. Set for every collection contained in a successful run; cleared when a collection is no longer covered by any live schedule (removed from its last schedule, schedule deleted, no workspace-scope schedule). `presentCollection` returns it; the Overview tab shows relative time via the existing time components when present. After a run, the task publishes a non-persisted `collections.update` for each affected collection so `WebsocketsProcessor` pushes the presented collection to people who can read it. Nothing about destinations or schedules is in the payload.
- **Rationale**: A column outlives 90-day run history and costs nothing to read on the collection page.
- **Alternatives considered**: Computing from runs on request (rejected: history expiry; extra query per collection view).

## R17. Notifications (FR-030, FR-031)

- **Decision**: Two new `NotificationEventType`s: `BackupFailed = "backups.failed"` and `BackupAccessLost = "backups.access_lost"`. `NotificationData` gains optional `backupScheduleId`, `backupDestinationId` and `backupName` for the in-app row and its link to Settings → Backups. Two email templates in `server/emails/templates/` (`BackupFailedEmail`, `BackupAccessLostEmail`), each reloading the recipient and checking the subscription in `beforeSend` per the repository rule. Recipients: active workspace admins, plus the schedule's creator when still active and still able to read the schedule. Content: schedule or destination name and the sanitised error only.
  - Failure counting: `consecutiveFailures` on the schedule, reset on success; a notification is sent when it reaches exactly 3 (FR-030). Skipped runs do not count either way.
  - Access lost: `BackupAccessProcessor` listens to `users.suspend`, `users.delete`, `users.demote`, `collections.remove_user`, `collections.remove_group`, `groups.remove_user`, membership permission changes and collection deletion, re-evaluates affected schedules and destinations, sets `accessLostAt`/`accessLostReason` on first detection and notifies admins once. An admin dismisses the mark; it is set again only on a new loss.
- **Rationale**: Uses the existing notification and email pipeline.

## R18. Audit, rate limits, metrics (FR-011, FR-026, FR-052, FR-053)

- **Audit**: models are written with `createWithCtx`/`updateWithCtx`/`destroyWithCtx`, producing events with actor, IP and changed attribute names. New names are added to the event types in `server/types.ts` and to `EventHelper.AUDIT_EVENTS`: `backupDestinations.create|update|delete|check`, `backupSchedules.create|update|delete|pause|resume|run`, `backupRestores.create`. Workspace settings changes already produce `teams.update`. Secrets are excluded by `@SkipChangeset`; a test asserts no event `data`/`changes` contains the secret.
- **Rate limits**: `rateLimiter` middleware per person on every mutating route; Check connection and Run now also get a per-workspace limit implemented with `RateLimiter` on `Redis.ephemeralClient`, keyed by team id.
- **Metrics**: `Metrics.increment("backups.run", { outcome })`, `backups.check_failed` tagged by provider, and timings/gauges for run duration, archive size and restore duration, via `server/logging/Metrics.ts`.

## R19. Client

- **Decision**: A Settings entry "Backups" in the Workspace group (`app/hooks/useSettingsConfig.ts`), enabled by the `readBackups` team policy, lazy-loaded (`app/scenes/Settings/Backups.tsx`) with Destinations, Schedules and Restores sections plus the two workspace toggles and time zone for admins. New MobX models and stores (`BackupDestination`, `BackupSchedule`, `BackupRun`, `BackupArchive`) following `FileOperation`/`Import`. A "Restore from backup" action in `app/hooks/useCollectionMenuAction.tsx`/`app/menus/CollectionMenu.tsx` opens a shared restore dialog. Run progress arrives over the websocket (`backupRuns.update`, sent only to the person who started the run) and the run-history view refetches while any listed run is active. `Overview.tsx` shows the indicator from the collection model.
- UI strings are US English, full sentences, extracted automatically (no manual translation entries).

---

## Decisions to confirm

These were decided without anyone to ask. Each is reversible at plan level.

| # | Topic | Decision taken | Why it needs a look |
|---|-------|----------------|---------------------|
| C1 | Export format version | Keep the version the exporter emits today (`exportVersion: 1`); no bump. | The spec says "version 2", which does not exist in this repository. |
| C2 | Workspace time zone | New team preference `BackupTimezone`, default from the enabling admin, fallback UTC. | The spec assumes the workspace already has a time zone; it does not. |
| C3 | Workspace switch default | `BackupsEnabled` defaults to off; an admin turns it on. | The spec gives a default only for the instance switch (on) and the manager toggle (on). |
| C4 | Personal collections | Cannot be scheduled or be an in-place target. | The spec excludes them from whole-workspace backups but is silent on explicit selection. |
| C5 | Emails in archives | Scheduled archives omit author email addresses. | Manual exports include them for admins; scheduled runs have no acting person. |
| C6 | Server-credentials endpoint | Fixed to the instance's configured S3 endpoint; only the bucket is chosen (from the operator's list). | The spec restricts buckets but does not mention the endpoint. |
| C7 | Archived pages on in-place restore | Treated like trashed pages: brought back, then updated. | The spec names "in trash" and "exists"; archived is in between. |
| C8 | `urlId` already taken | The page is skipped and reported, not created under a new URL. | The spec requires the original URL and does not cover this collision. |
| C9 | Staging copy for restore as new collection | A private, expiring attachment in instance storage, deleted after the run. | Needed by the existing import pipeline; worth confirming against FR-054's intent. |
| C10 | Nested schedule folders | Refused (no folder may contain another's on the same destination). | Stricter than "may not resolve to the same folder". |
| C11 | Automatic retries | None within a run; the next occurrence is the retry. | Affects how quickly three consecutive failures are reached for hourly schedules. |
