# Phase 0 Research: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

This document resolves every open technical question in the plan's Technical Context. Each entry records the decision, why it was chosen, and the alternatives that were rejected. Paths are relative to the repository root.

Nobody was available to answer questions during planning, so every choice below was made by the planner from what is already in the codebase. Choices that go further than the spec are marked **(planner decision)**.

---

## R1. Where the feature lives (plugin vs. core)

- **Decision**: Create a new plugin, `plugins/backups/`, laid out like `plugins/webhooks/`:
  - `plugin.json`
  - `server/` for the API router, tasks, processors, helpers and presenters, registered with `PluginManager.add` and the hooks `Hook.API`, `Hook.Task`, `Hook.Processor` and `Hook.EmailTemplate`
  - `client/` for the Settings page, registered with the `Hook.Settings` group "Workspace"

  Sequelize models, migrations, policies, client models and stores stay in core, as they do for webhooks: `server/models/`, `server/migrations/`, `server/policies/`, `app/models/` and `app/stores/`. Shared enums go in `shared/types/backups.ts`.
- **Rationale**: Webhooks set this pattern. Models, migrations and policies are loaded from fixed core locations (`server/models/index.ts`, `.sequelizerc`, `server/policies/index.ts`), and no plugin has its own models or migrations directory.
- **Alternatives considered**:
  - **Everything in core.** Rejected because the feature is optional, can be turned off by the operator, and is self-contained, which is what plugins are for.
  - **Models inside the plugin.** Rejected because the model loader and migration path only look at core.

## R2. How due schedules are started within 5 minutes (FR-016)

- **Finding**: `TaskInterval` has only `daily` and `hourly` (`server/queues/tasks/base/CronTask.ts:6-9`).
  - Cron is triggered either by an external call to `/api/cron.:period` or by the optional `cron` service.
  - The `cron` service is **not** in the default `SERVICES` list (`collaboration,websockets,worker,web`; see `server/env.ts:374`).
  - Default installs therefore can't promise anything finer than hourly.
- **Decision**: Add `BackupSchedulerTask` (plugin task). `BaseTask` gains an optional `repeatEvery` (ms) property. At startup the `worker` service registers every task that sets it, including plugin tasks from `Hook.Task`, as a **Bull repeatable job**:
  - The job is added to `taskQueue()` with `repeat: { every: Minute.ms }` and a fixed `jobId: "BackupSchedulerTask"`.
  - Bull keeps repeatable jobs in Redis under the repeat key, so several workers registering it still produce one tick per minute.

  On each tick the task:
  1. Selects schedules where `nextRunAt <= now()` and that are not paused (`LIMIT 100`), using `FOR UPDATE SKIP LOCKED` in a short transaction.
  2. For each schedule, inserts a `backup_runs` row with `scheduledFor = nextRunAt`. A unique index on `(scheduleId, scheduledFor)` makes this idempotent.
  3. Advances `nextRunAt` with `BackupScheduleHelper.nextRunAt()`.
  4. Schedules `BackupRunTask` from `afterCommit` using `scheduleOptional`, so a queue failure does not fail the commit (AGENTS.md).

  A daily `CronTask` named `CleanupBackupRunsTask` deletes runs older than 90 days (FR-018).

  As a safety net, an `hourly` CronTask `BackupSchedulerFallbackTask` runs the same dispatch. If the repeatable job is ever lost, schedules then start late (within an hour) instead of never.
- **Rationale**:
  - Works on every install without operator configuration.
  - Stays correct with several workers: the row lock and unique index prevent duplicates.
  - Reuses `BaseTask` retry and priority options.
  - Using `nextRunAt` as the source of truth makes catch-up after downtime deterministic: one run, then advance to the next future time.
- **Alternatives considered**:
  - **A new `TaskInterval.Minute`.** It would need changes to the cron route and service and new cron configuration from every operator; default installs would miss the 5-minute SLA. Rejected.
  - **`setInterval` in the web process.** Runs in every web replica, is not tied to the worker, and is harder to test. Rejected.

## R3. Time zones, DST and next-run computation

- **Finding**: The repo has no time zone library. `zodTimezone()` (`server/utils/zod.ts:65`) validates IANA names with `Intl.DateTimeFormat`, and `User.timezone` exists.
- **Decision**: Add `shared/utils/BackupScheduleHelper.ts`, a pure function module shared by the server and the client (for the "next run" preview). It computes the next run with `Intl.DateTimeFormat(…, { timeZone }).formatToParts` to convert between local wall-clock time and UTC.

  How each frequency is handled:
  - **Hourly**: at minute `M` of every hour, computed in UTC. This is unaffected by DST except in zones with 30- or 45-minute offsets, where the local minute is used.
  - **Daily or weekly at `HH:MM`**:
    - Build the candidate local date.
    - Convert to UTC by iterating twice over the zone offset.
    - If the local time does not exist (spring-forward gap), use the first valid instant after the gap.
    - If the local time occurs twice (fall-back), use the **first** occurrence only.
    - Each scheduled local day then produces exactly one run (spec edge case "Daylight saving changes").

  Defaults:
  - Time zone defaults to the creator's `timezone` and otherwise `UTC`.
  - When `nextRunAt` is in the past (for example after downtime), the dispatcher starts **one** run and advances to the next time after `now()`. It does not backfill missed runs.
- **Rationale**: No new dependency, and `Intl` time zone data ships with Node 22+. Keeping the logic pure makes it easy to unit-test with fixed DST dates (America/New_York, Europe/London, Australia/Lord_Howe with its 30-minute DST, Asia/Kolkata).
- **Alternatives considered**:
  - **Add `date-fns-tz` or `luxon`.** A new dependency for about 80 lines of logic. Rejected.
  - **Store cron expressions.** More than the three frequencies the spec needs, and harder to validate in the UI. Rejected.

## R4. Building archives (reusing the JSON export format) without a user

- **Finding**: `ExportJSONTask.exportCollections(collections, fileOperation, user)` (`server/queues/tasks/ExportJSONTask.ts:20`) needs a `User` and a `FileOperation`, which has a non-null `userId`.
  - It builds the zip with `ZipHelper.toTmpFile` (yazl), one `<collection>.json` per collection, plus `metadata.json`, with attachments at their storage `key`.
  - Scheduled runs must not depend on any user (FR-014, FR-040).
- **Decision**: Refactor `ExportJSONTask` slightly. Move the collection and document serialization (`addCollectionToArchive`, document mapping, attachment discovery) into a reusable exported helper, `server/utils/JSONExportHelper.ts`, that takes:

  ```text
  { zip, collection, includeAttachments, includeEmails, filename, signal?, onEntry? }
  ```

  It takes no `User` or `FileOperation`.
  - `ExportJSONTask` keeps its behavior by calling the helper.
  - A new `BackupArchiveBuilder` (plugin helper) calls the same helper for the schedule's collections.
  - Backups call it with `includeEmails: false`. In-place restore matches authors by id within the workspace, and leaving emails out stops a collection manager from collecting member emails into a bucket they control (G3) **(planner decision)**.
  - `metadata.json` is written with `createdById: null` and `createdByEmail: null` for scheduled runs. The `JSONExportMetadata` type is widened to allow `null`.

  Scope resolution (FR-013, FR-014):
  - **Collections scope**: the schedule's linked collections, re-queried at run time with `deletedAt IS NULL`. Archived collections are included.
  - **Whole-workspace scope**: every collection with `teamId = schedule.teamId AND ownerId IS NULL AND deletedAt IS NULL`. This includes private collections and archived collections and excludes personal collections. Archived collections are included because a backup should be complete **(planner decision)**.
  - If the collections scope resolves to an empty list, the run fails with "No collections left to back up". It never widens to the whole workspace.
- **Rationale**: Archives stay in the exact format of Settings → Export → JSON (FR-023), so the existing JSON import reads them unchanged.
- **Alternatives considered**:
  - **A synthetic "system user" row.** Leaks into memberships and audit attribution. Rejected.
  - **Calling `exportCollections` with the schedule creator.** Breaks when the creator is suspended or removed. Rejected.

## R5. Manifest, hashes and signature (FR-025, FR-030)

- **Decision**: The manifest lives inside a subdirectory of the zip:
  - `.outline-backup/manifest.json` is canonical JSON written once. It contains the format version, `teamId`, `scheduleId`, `scheduleName`, `runId`, `createdAt`, and `files: [{ path, sha256, size }]` for every other entry, including `metadata.json`.
  - `.outline-backup/manifest.sig` holds the hex `HMAC-SHA256(signingKey, manifestBytes)`.

  The signature covers the exact manifest bytes, so no JSON canonicalization is needed.

  The signing key is `crypto.hkdfSync("sha256", Buffer.from(env.SECRET_KEY, "hex"), salt = teamId, info = "outline:backup-signing:v1", 32)`. It is computed on demand by `BackupSigningHelper` and never stored, logged or returned. Comparisons use `safeEqual` from `server/utils/crypto.ts`.

  Hashing while streaming:
  - Every entry is added through a hashing `PassThrough` wrapper that records SHA-256 and byte length as yazl consumes it.
  - The manifest is added **last** with yazl `addReadStreamLazy`. Its getter runs only after every earlier entry has been fully consumed, so all hashes are known by then.
  - Fallback if this ever proves unreliable: a second pass over the temp zip with `ZipHelper.walk` to compute hashes before writing the final zip.

  Placing the manifest in a subdirectory matters for compatibility. `JSONAPIImportTask` skips top-level nodes that have children (`server/queues/tasks/JSONAPIImportTask.ts:281`) and ignores files not referenced by a collection's `attachments`. The existing JSON import therefore restores backup archives without change, and Settings → Export → JSON zips (no manifest) are restorable too.
- **Verification** (before anything is written):
  1. Read `.outline-backup/manifest.json` and `.sig` with a size cap of 16 MB.
  2. Check `manifest.teamId === team.id`. A different workspace means the archive is treated as `external` and cannot be restored in place (FR-031).
  3. Verify the HMAC.
  4. Walk all entries with `ZipHelper.walk` under the import entry and byte limits, and stream-hash each one. Fail if any listed file is missing, any hash or size differs, or any `.json` page file or attachment referenced by a collection JSON is not listed (FR-030).
  5. If the signature fails for the current workspace's key, return `verification = failed` with the message "This archive was changed after it was created". This also covers secret rotation. Admins may pass `treatAsExternal: true` to continue as "Created outside Scheduled Backups" (spec edge case on server secret rotation).
- **Rationale**: HKDF from the standard library, keyed by the existing `SECRET_KEY`, matches "derived from the workspace id and the server's secret". A separate `.sig` file avoids signing a value that contains its own signature.
- **Alternatives considered**:
  - **Signature inside `manifest.json`.** Needs canonicalization. Rejected.
  - **Asymmetric keys.** Key management for no benefit, since only this server verifies. Rejected.
  - **`metadata.json` as the manifest.** It is also written by plain exports, so presence would not prove origin. Rejected.

## R6. S3-compatible client, credentials and SSRF protection (FR-001–FR-006)

- **Finding**: `S3Storage` builds a private, singleton `S3Client` from env vars (`server/storage/files/S3Storage.ts:375-399`), and nothing builds a client for arbitrary endpoints. `request-filtering-agent` is vendored at `server/utils/requestFilteringAgent/` and exposes `RequestFilteringHttp(s)Agent` options `allowPrivateIPAddress`, `allowMetaIPAddress` and `allowIPAddressList`. `ALLOWED_PRIVATE_IP_ADDRESSES` is the operator allowlist (`server/env.ts:907`).
- **Decision**: Add `BackupStorageClient` (plugin helper), a small wrapper exposing `put` (multipart via `@aws-sdk/lib-storage` `Upload`), `list`, `getStream`, `delete` and `head`. It is built per destination with:

  ```text
  new S3Client({
    endpoint, region, forcePathStyle,
    credentials,
    requestHandler: new NodeHttpHandler({ httpAgent, httpsAgent, connectionTimeout, requestTimeout }),
    maxAttempts: 2,
  })
  ```

  Credentials:
  - When `accessKeyId` and `secretAccessKey` are both set, they are passed explicitly.
  - Otherwise, **only when `!env.isCloudHosted`**, `credentials` is omitted so the SDK default chain applies (FR-005).
  - On cloud, a destination without keys is rejected by validation and again at connect time as defense in depth.

  Network filtering:
  - The agents are `RequestFilteringHttpAgent` and `RequestFilteringHttpsAgent` with `allowPrivateIPAddress: false` and `allowMetaIPAddress: false`.
  - On self-hosted, `allowIPAddressList: env.ALLOWED_PRIVATE_IP_ADDRESSES ?? []`. On cloud the list is always `[]`.
  - Link-local and metadata addresses (169.254.0.0/16, fd00:ec2::254) stay denied even if listed: they are removed from the list before the agent is built, which satisfies FR-006 "always refused".
  - The agent checks addresses at connect time (literal IP and DNS `lookup`), which also protects against DNS rebinding between check and run.
  - If an outbound proxy is configured (`HTTPS_PROXY`), the filtering proxy agents in `server/utils/fetch.ts` are exported and reused.

  Endpoint validation (`zod`):
  - Must be `http:` or `https:`, with no userinfo, no query and no fragment.
  - `http:` is accepted everywhere, as FR-002 requires. The form shows a warning that credentials and content travel unencrypted. Address filtering (FR-006) applies to both schemes.

  Timeouts:
  - Check connection steps run with `AbortSignal.timeout(20_000)` (FR-003).
  - Backup and restore operations use `requestTimeout: 5 min` per request. Multipart upload splits large archives, so no single request is long.
- **Rationale**: One code path for check, run, list and restore means FR-006 is enforced "before every connection". Rejecting addresses inside the agent is stronger than checking DNS beforehand.
- **Alternatives considered**:
  - **Resolve the hostname and check it once at save time.** Vulnerable to DNS rebinding. Rejected.
  - **Reuse `S3Storage`.** It is tied to env configuration and a singleton. Rejected.

## R7. Provider presets

- **Decision**: `shared/utils/BackupProviders.ts` exports a map from `BackupProvider` enum to `{ name, endpointTemplate, forcePathStyle, regionHint }`. It is used only by the client to pre-fill fields (FR-002); the server never derives anything from the provider.

  | Provider | Endpoint template | Path style |
  |----------|-------------------|------------|
  | `aws` | `https://s3.{region}.amazonaws.com` | false |
  | `r2` | `https://{accountId}.r2.cloudflarestorage.com` | true |
  | `b2` | `https://s3.{region}.backblazeb2.com` | false |
  | `wasabi` | `https://s3.{region}.wasabisys.com` | false |
  | `gcs` | `https://storage.googleapis.com` | true |
  | `minio` | `http://localhost:9000` | true |
  | `other` | empty | true |

- **Rationale**: Presets are only hints (FR-002), so a static table is enough.

## R8. Secrets at rest and in responses (FR-008, FR-009, FR-042)

- **Decision**:
  - `BackupDestination.secretAccessKey` is `@Column(DataType.BLOB) @Encrypted`, following `server/models/WebhookSubscription.ts:136`. That is AES-256-CBC with `SECRET_KEY`.
  - A plain `secretLastFour` column (`VARCHAR(4)`) stores the fingerprint for display.
  - The presenter never includes `secretAccessKey`. It returns `hasSecret` and `secretLastFour`.
  - BLOB columns are already excluded from event changesets (`server/models/base/Model.ts:578-587`). In addition, `BackupDestination` marks `secretAccessKey` as excluded from `changes`, so audit events record only `secretAccessKey: "[changed]"` through custom `data`.

  Update semantics (FR-009):
  - `secretAccessKey` omitted or `""` keeps the stored secret.
  - `null` clears it, on self-hosted only.
  - Changing the endpoint **host** requires `secretAccessKey` in the same request, or `null` on self-hosted. Otherwise the request returns `ValidationError("Enter the secret access key again to use a new endpoint")`.

  Error text from providers goes through `BackupErrorHelper.describe(err)`:
  - It extracts the HTTP status and the raw body (`$response.body`, read with a 4 KB cap).
  - It removes control characters and truncates to 1,000 characters.
  - It redacts any occurrence of the destination's access key id or secret.
  - It returns plain text. The client renders it as a text node and never as HTML (FR-003, edge case "HTML proxy pages").
  - Logger calls pass only `destinationId` and the sanitized message.
- **Rationale**: Write-only secrets are a spec deviation that has already been accepted (Assumptions). Redacting at the single error boundary covers logs, run history, notifications and Sentry.

## R9. Authorization model (FR-033–FR-040)

- **Finding**: Cancan checks are synchronous. Collection "manage" means `can(user, "update", collection)` on a collection loaded with the `withMembership(userId)` scope (`server/policies/collection.ts:260-271`). Whether a user "manages at least one collection" requires a query.
- **Decision**: Split authorization in two:
  - **Synchronous cancan policies** in `server/policies/backup.ts` for `BackupDestination`, `BackupSchedule` and `BackupRun`. Models are loaded with their schedule collections under the `withMembership(actor.id)` scope, so a rule such as "manages every collection in the schedule" is a pure check over preloaded data.

    | Ability | Rule |
    |---------|------|
    | `read` (schedule) | `isTeamAdmin \|\| schedule.collections.some(c => can(actor, "update", c))` |
    | `update` / `run` / `pause` / `delete` (schedule) | Same as `read`. Whole-workspace scope requires admin (FR-013). |
    | `redirect` (schedule: change destination or folder, remove collections) | `isTeamAdmin \|\| schedule.collections.every(c => can(actor, "update", c))` |
    | `update` / `delete` (destination) | `isTeamAdmin \|\| isOwner` |
    | `updateTarget` (destination: endpoint, bucket, prefix, credentials) | `isTeamAdmin \|\| (isOwner && every collection in every schedule using it is managed by actor)` (FR-010) |

  - **An async gate** `BackupAccess.canSetUpBackups(user)` (plugin helper). It returns true when all of these hold:
    - the feature is available for the team (R10);
    - the user is not suspended;
    - the user is an admin, **or** the team preference `CollectionManagersCanSetUpBackups` is on and the user manages at least one collection. "Manages" means an Admin membership directly or through a group, found with a single `EXISTS` query over `user_permissions` and `group_permissions`.

    Every `backup*` route calls it first. The `backups.access` endpoint returns it to the client, together with `isAdmin`, `hourlyAvailable` and `managedCollectionIds`, for gating Settings and pickers.
  - **Archive browsing** (FR-037) uses `BackupAccess.browsableFolders(user, destination)`. Admins get `["*"]`. Others get the folders of schedules on that destination where `can(user, "update", schedule)` holds. Every client-supplied archive key is normalized and must start with `${prefix}/${folder}/` for a browsable folder and match `^[0-9]{8}T[0-9]{6}Z\.zip$` **(planner decision on the key format)**.
  - Collection pickers on create and update accept only collection ids for which `can(user, "update", collection)` holds.
  - A collection the viewer cannot read is presented as part of `otherCollectionCount` only (FR-036).

  Restore-as-new from a destination additionally requires (FR-038):
  - `can(user, "createCollection", team)`;
  - for non-admins, `can(user, "read", c)` for every archive collection id that still exists in the workspace. Uploaded archives owned by the user are exempt.

  Restore-in-place requires admin rights or `can(user, "update", targetCollection)` (FR-039).
- **Rationale**: This keeps cancan for model abilities (AGENTS.md) while handling the membership-dependent team-level gate in one tested async function. Presenters include each model's abilities through `presentPolicies`, so the client hides controls consistently.

## R10. Feature availability, plan gating and settings

- **Decision**:
  - New env var `BACKUPS_ENABLED`, a boolean defaulting to `true` and declared in a plugin `Environment` subclass (`plugins/backups/server/env.ts`). Operators can turn the feature off for the whole instance (FR-041).
  - New env var `BACKUPS_MAX_ARCHIVE_SIZE`, in bytes, defaulting to 20 GB (FR-020).
  - New `PlanFeature.ScheduledBackups`. Business and Enterprise get it automatically through `Object.values(PlanFeature)`.
  - New `TeamFlag.BackupsBeta` on `Team.flags`. It is internal and cannot be set by users, and is used for the cloud beta.
  - Availability is `BackupAccess.isAvailable(team)`:

    ```text
    BACKUPS_ENABLED
      && team.getPreference(TeamPreference.BackupsEnabled) !== false
      && (!env.isCloudHosted
          || team.getFlag(TeamFlag.BackupsBeta)
          || teamHasEntitlement(team, PlanFeature.ScheduledBackups))
    ```

  - Hourly frequency is allowed when `!env.isCloudHosted || team.plan === Plan.Enterprise` (FR-021). The check is enforced in the schema refinement for create and update, and in the scheduler as defense in depth.
  - New team preferences:
    - `TeamPreference.BackupsEnabled` (default `true`; the admin "turn the feature off for the workspace" switch).
    - `TeamPreference.CollectionManagersCanSetUpBackups` (default `true`).

    Both are added to `TeamPreferenceDefaults` and to the `teams.update` schema. Only admins can change them (FR-033), through the existing `teams.update` authorization.
  - When the feature is off or unavailable, the scheduler records `skipped` runs with `skipReason = "disabled"`, and destinations and schedules are kept (edge case on the feature being disabled).
- **Rationale**: Reuses the existing preference, flag and entitlement machinery. Self-hosted, whose plan is always Community, stays enabled by default.

## R11. Size limit and "no partial archive" (FR-020)

- **Decision**:
  - `BackupArchiveBuilder` tracks bytes written to the temp zip, by wrapping the output stream in `ZipHelper.toTmpFile`.
  - When the count would pass `BACKUPS_MAX_ARCHIVE_SIZE`, it aborts with `BackupArchiveTooLargeError("The backup is larger than the maximum archive size of {size}")` before uploading. An `AbortController` passed to `AttachmentHelper.addToArchive` destroys in-flight attachment streams (AGENTS.md archive-export rule).
  - Upload uses `@aws-sdk/lib-storage` `Upload`. A multipart object is invisible until `CompleteMultipartUpload`. On any error the task calls `upload.abort()`, and lib-storage also aborts the multipart upload on failure.
  - Single-part uploads (≤ 5 MB) are atomic.
  - The temp file is always removed in `finally`.
  - Disk usage: archives are staged in `os.tmpdir()`, like exports today. Operators running large workspaces need `TMPDIR` space ≥ max archive size. This is documented in quickstart.
- **Alternatives considered**:
  - **Stream the zip straight to S3 without a temp file.** The size isn't known in advance, and a failure mid-stream would still need abort handling. Kept as a later optimization.

## R12. Retention (FR-017)

- **Decision**: After a run completes, `BackupRetentionHelper.apply(client, destination, schedule)`:
  1. Lists `ListObjectsV2` with `Prefix = "${prefix}/${folder}/"` and `Delimiter = "/"`, so only direct children are returned.
  2. Keeps keys matching `^…/\d{8}T\d{6}Z\.zip$`.
  3. Sorts by the name timestamp, descending.
  4. Deletes everything after index `retention - 1`, using `DeleteObjects` in batches of 1,000.

  Deletion failures are recorded as a warning on the run, which stays `complete`. Nothing runs after a failed run. A lower retention takes effect on the next successful run.

  Folder validation (FR-015):
  - `folder` is lowercased and slugified, or `slugify(name)` when empty.
  - It must match `^[a-z0-9][a-z0-9._-]*(\/[a-z0-9][a-z0-9._-]*)*$`, with no `..`, no leading `/` and no control characters.
  - Uniqueness and nesting are checked against every other schedule on the same destination inside a transaction holding `LockHelper.acquire(sequelize, "backup-destination:" + destinationId, transaction)`.
  - A unique index on `(destinationId, folder)` backs this up.

## R13. Run concurrency (FR-016) and restore concurrency (FR-032)

- **Decision**:
  - **Backups**: a partial unique index on `backup_runs (scheduleId) WHERE type = 'backup' AND state IN ('pending','running')`. **Run now** inserts a run. On `UniqueConstraintError` it throws `ValidationError("A backup is already running for this schedule")`. The scheduler treats the same error as "skip this tick, already running".
  - **Restores**: a partial unique index on `backup_runs (targetCollectionId) WHERE type = 'restore' AND state IN ('pending','running')`, with the message "A restore into this collection is already running".
  - **Stuck runs**: the daily `CleanupBackupRunsTask` also marks runs still `running` after 24 h as `failed` with "Timed out", which releases the index, following the `ErrorTimedOutFileOperationsTask` pattern.
  - **Task options**: `BackupRunTask` and `BackupRestoreTask` use `attempts: 1`. A failed backup is visible in history and the next schedule retries, and a half-finished restore must not be replayed blindly. `jobId` is `runId`.

## R14. Restore as new collection (FR-027, US4)

- **Decision**: Reuse the existing JSON import pipeline unchanged:
  1. `BackupRestoreTask` downloads the archive from the destination into a temp file with a byte cap (`FILE_STORAGE_WORKSPACE_IMPORT_MAX_SIZE` chain), or reads the uploaded attachment.
  2. It verifies the archive (R5).
  3. It stores the verified file as an `Attachment` with `preset: WorkspaceImport`, owned by the restoring user, through `attachmentCreator`.
  4. It creates an `Import` with `service: IntegrationService.JSON`, `input: [{ externalId, permission }]` and `createdById: user.id`, the same as `collections.import` (`server/routes/api/collections/collections.ts:198-240`).

  `JSONImportsProcessor` takes over from there and assigns new ids. The run stores `importId`, then mirrors the Import's final state into its summary through a processor on `imports.update` with state `Completed` or `Errored`.
- **Rationale**: "Same behavior as today's JSON import" (FR-027). The bytes that were verified are the bytes that get imported, so there is no time-of-check/time-of-use gap.

## R15. Restore in place (FR-028–FR-032, US3)

- **Finding**: The JSON import always generates new ids (`ImportsProcessor.ts:1096-1125`), so in-place restore needs its own write path. `Document` is paranoid, and `documentPermanentDeleter` force-deletes rows. `documentCreator` accepts `id` and `urlId`. `documentRestorer` and `Document.restoreTo` restore soft-deleted documents. `DocumentHelper.applyToState` and `withTrailingNode` are the required path for replacing content on the server (AGENTS.md).
- **Decision**: Add a new command, `server/commands/documentsInPlaceRestorer.ts`, called by `BackupRestoreTask` after verification.

  Before processing:
  - It parses the selected collection JSON (`sourceCollectionId` when the archive has more than one collection) under the import limits.
  - It orders documents parents first, following `documentStructure`.

  For each archived document, in its own transaction:
  1. Load `Document.unscoped().findByPk(id, { paranoid: false, lock: LOCK.NO_KEY_UPDATE, transaction })` with `lock.of` set to `Document`.
  2. Decide what to do:
     - **Not found**: create it with the archived `id` and `urlId` (`documentCreator`, `publish: !!publishedAt`, actor = restoring user). If the `urlId` is now taken by another row, generate a new one and report "URL changed" in the summary.
     - **Different `teamId`**: skip with reason "Belongs to another workspace". The row is not changed.
     - **Active in the target collection**: replace the content.
       - Title, icon and color are set from the archive.
       - The content is converted with `withTrailingNode` and written with `DocumentHelper.applyToState` under the row lock held through the save.
       - `saveWithCtx`, followed by `Revision.createFromDocument(ctx, document)`, creates a new revision attributed to the restoring user (US3 AS1). The `documents.update` event drives search indexing, backlinks and collaborators.
     - **Soft-deleted or archived, and the original collection is the target or a collection the user manages**: `restoreTo(target)` with the original id and urlId (`documents.restore` event), then the content replacement above.
     - **Active in another collection**: skip with reason "Page is in another collection". If the user does not manage that collection, the reason is "No permission", as FR-028 requires. Active content elsewhere is never moved **(planner decision; the spec only lists trash recovery across collections)**.
  3. Position: after all pages are written, rebuild placement with `documentMover` to the archived `parentDocumentId` and index. When the archived parent was skipped, the page is placed at the collection root and the placement is reported.
  4. Pages not in the archive are left untouched (FR-028).

  Attachments (FR-029, SC-009). For each archived attachment id referenced by restored pages, reuse the existing `Attachment` when all of these hold:
  - same `teamId`;
  - the attachment still exists;
  - the restoring user can read it. "Can read" means `can(user, "read", attachment)` (admin or uploader) **or** the attachment's `documentId` is a document the user can read **(planner decision)**. Without this, routine restores would re-upload colleagues' images.

  Otherwise it calls `attachmentCreator` with a new id and the archive bytes (per-entry cap `FILE_STORAGE_UPLOAD_MAX_SIZE`), and rewrites references with the existing `rewriteAttachmentReferences` (exported from `server/queues/tasks/JSONAPIImportTask.ts`).

  Progress and summary:
  - `backup_runs.progress = { pages, attachments }` is updated at most every 2 s or every 25 items. The `backupRuns.update` WebSocket event goes to `user-${actorId}`.
  - `summary` contains `restored`, `updated`, `created`, `skipped: [{ documentId, title, reason }]`, `urlChanged: [...]` and `collectionUrl`.
- **Rationale**: Per-document transactions keep locks short on large archives. Verification before the first write (R5) guarantees "write nothing" when the archive was tampered with. Each write goes through `*WithCtx` so the normal events reach processors.
- **Alternatives considered**:
  - **Extend `ImportsProcessor` with a "preserve ids" mode.** That path is built around new-id mapping, destination modes and the import state machine, and mixing in permission-scoped matching is risky. Rejected.
  - **One transaction for the whole restore.** Long locks, and no progress reporting. Rejected.

## R16. "Last backed up" on the collection Overview (FR-022)

- **Decision**:
  - Add `collections.lastBackedUpAt TIMESTAMPTZ NULL`. After a backup run completes, it is set for every collection that run included, as a bulk `UPDATE` without events or `updatedAt` changes.
  - `BackupStatusHelper.refresh(collectionIds)` clears the value for collections that are no longer in any **unpaused** schedule. It runs after schedule update, pause, delete and destination delete, and on `collections.delete` (a `BackupCollectionsProcessor` also drops the collection from `backup_schedule_collections`).
  - Whole-workspace schedules count for every non-personal collection.
  - `presentCollection` adds `lastBackedUpAt`, which needs only collection read access. The presenter returns nothing else about backups, so destination, schedule and other collections are not revealed.
  - For live updates, the run emits a non-persisted `Event.schedule({ name: "collections.backed_up", collectionIds, teamId })`. `WebsocketsProcessor` sends `collections.backed_up { id, lastBackedUpAt }` to each collection's channels (`getCollectionEventChannels`). The client handler in `app/components/WebsocketProvider.tsx` updates the field on the `Collection` model.
  - `app/scenes/Collection/components/Overview.tsx` renders "Last backed up <Time relative />".
- **Rationale**: A single column joins nothing at read time and reuses existing collection channels for authorization. A full `collections.update` per run would trigger audit events and webhooks.

## R17. Failure notifications (FR-019)

- **Decision**:
  - On failure, `consecutiveFailures` is incremented in the same transaction as the run state change.
  - When it reaches 3 **and** `failureNotifiedAt IS NULL`, set `failureNotifiedAt = now()` and, after commit, create one `Notification` with `event: NotificationEventType.BackupFailing` for each recipient. Recipients are the workspace admins, plus the creator if the creator is active (not suspended or deleted) and `can(creator, "update", c)` for at least one collection in the schedule.
  - On success, reset both `consecutiveFailures = 0` and `failureNotifiedAt = null`.
  - `EmailsProcessor` maps the notification to the new `BackupFailingEmail` template (`server/emails/templates/`). Its `beforeSend` reloads the recipient and checks `subscribedToEventType`, returning `false` when the recipient has unsubscribed or is missing (AGENTS.md).
  - On the client, `app/models/Notification.ts` and `NotificationListItem.tsx` gain a case that links to Settings → Backups.
  - Notification and email text includes the schedule name, the failure count and the sanitized error. It never includes the destination credentials or the endpoint.

## R18. Audit events and metrics (FR-042, FR-043)

- **Decision**:
  - Mutations use `createWithCtx`, `updateWithCtx` and `destroyWithCtx`, so `Event` rows record the actor, IP and changeset automatically.
  - The event namespaces are `backupDestinations.*` and `backupSchedules.*`. Explicit names cover non-CRUD actions:
    - `backupSchedules.run`
    - `backupSchedules.pause`
    - `backupSchedules.resume`
    - `backupRuns.restore`, with `data: { mode, targetCollectionId, archiveKey, verification }`
  - Each name is added to the `Event` union in `server/types.ts`. Secret columns are BLOB, so they are never present.
  - Metrics go through `Metrics.increment` and `Metrics.gauge` (`server/logging/Metrics.ts`); there is no timing API, so durations are gauges with tags:
    - `backups.run`, tagged with outcome
    - `backups.run.duration_ms`
    - `backups.archive.size_bytes`
    - `backups.restore.duration_ms`, tagged with mode
    - `backups.check.failure`, tagged with provider and step

## R19. Client architecture

- **Decision**:
  - **Models and stores**: `app/models/BackupDestination.ts`, `BackupSchedule.ts` and `BackupRun.ts`, with matching stores in `app/stores/` registered in `RootStore`. Destinations and schedules use the default RPC actions. Runs use `List` and `Info`.
  - **Settings**: Settings → Backups is the `plugins/backups/client/Settings.tsx` hook. Its tabs are Destinations, Schedules, History, and admin-only Settings (the toggles). `enabled` is `stores.backups.access?.canSetUpBackups`, loaded with `CoalescedFetch` and observed inside the `useComputed` in `useSettingsConfig`.
  - **Forms**: forms use `react-hook-form`, as in the webhooks plugin. The Check connection panel renders step results as text.
  - **Collection menu**: a "Restore from backup" action is added in `app/actions/definitions/collections.tsx` beside `exportCollection`, visible when `canSetUpBackups || isAdmin`, and placed in `useCollectionMenuAction`. It opens `RestoreFromBackupDialog` (plugin client component, lazy). The dialog steps through:
    1. pick a destination or upload;
    2. pick an archive (newest first, with a "Created outside Scheduled Backups" badge);
    3. pick a mode and target;
    4. show progress and summary.
  - **Uploads**: uploads reuse `uploadFile(file, { preset: AttachmentPreset.WorkspaceImport })`, as in `DropToImport.tsx`.
- **Rationale**: Mirrors the webhooks plugin and the import UI, with no new UI libraries.

## Summary of NEEDS CLARIFICATION resolutions

| Unknown | Resolved in |
|---------|-------------|
| Sub-hourly scheduling mechanism | R2 |
| Time zone / DST handling without a tz library | R3 |
| Producing exports without a user | R4 |
| Manifest placement and signing | R5 |
| Arbitrary-endpoint S3 client and SSRF protection | R6 |
| Membership-dependent authorization in cancan | R9 |
| Plan, beta and instance gating | R10 |
| Atomic upload and size limit | R11 |
| In-place restore persistence | R15 |
| Live "Last backed up" | R16 |
