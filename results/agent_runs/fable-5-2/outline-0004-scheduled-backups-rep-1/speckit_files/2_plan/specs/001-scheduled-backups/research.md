# Phase 0 Research: Scheduled Backups

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Nobody was available to answer questions. Every item below is a decision taken from the specification and from reading the repository at commit `a172a1775`. Items that reviewers are most likely to want to overturn are collected under [Decisions needing confirmation](#decisions-needing-confirmation).

Each entry uses the format Decision / Rationale / Alternatives considered. "Verified in code" means the stated fact was read in the repository, not assumed.

---

## R1. Where the feature lives: core, not a plugin

- **Decision**: Build in core (`server/`, `app/`, `shared/`), with models in `server/models/`, policies in `server/policies/`, routes in `server/routes/api/`, tasks in `server/queues/tasks/`.
- **Rationale**: The feature changes core surfaces that plugins cannot reach cleanly: collection policies, the collection menu and Overview, team preferences, the JSON export and import pipelines, and document restore commands. The nearest precedents, exports (`FileOperation`) and imports (`Import`), are core. Even the `webhooks` plugin keeps its models and policies in core.
- **Alternatives considered**: A `plugins/backups` plugin using `Hook.API`, `Hook.Task`, `Hook.Processor` and client `Hook.Settings`. Rejected: roughly half the code would still be in core, and the plugin boundary would obscure the permission checks that matter most.

## R2. Reusing the JSON export to build archives

- **Decision**: Extract the archive-building part of `server/queues/tasks/ExportJSONTask.ts` into a helper (`server/models/helpers/JSONExportHelper.ts`) that takes collections and options and adds entries to a `yazl` `ZipFile`. `ExportJSONTask` calls it unchanged in behavior; the new `BackupScheduleRunTask` calls it without a `FileOperation` or `User`.
- **Rationale**: Verified in code: `ExportJSONTask` is bound to `FileOperation` and to the requesting `User` (for `structureFor(user)` and `can(user, "readEmail", team)`). A scheduled run has no user because the creator may have left (FR-019). `Collection.structureFor` ignores the viewer when the structure is loaded, so a user is not needed to read a full collection.
- **Author emails**: Backup archives write `createdByEmail: null`. Attribution on a verified restore uses `createdById` only. This avoids copying every author's email address into customer buckets, and a verified archive is always restored into the workspace that made it.
- **Alternatives considered**: Creating a synthetic `FileOperation` per run and a "system user". Rejected: file operations store their result in Outline's own storage (FR-056 forbids that for archives), and they appear in Settings → Export.

## R3. Archive layout and the "export version 2" wording

- **Finding**: The spec says archives use "export version 2" (FR-033). Verified in code: `ExportJSONTask` writes `metadata.json` with `exportVersion: 1`, and no importer reads that number.
- **Decision**: Collection files are byte-for-byte the same shape as today. Backup archives write `exportVersion: 2` in `metadata.json`, where version 2 means "version 1 plus a `.outline-backup/` directory containing `manifest.json` and `manifest.sig`". Settings → Export → JSON keeps writing version 1. Details are in [contracts/archive-format.md](./contracts/archive-format.md).
- **Rationale**: Verified in code: `JSONAPIImportTask.processBootstrap` treats every top-level `.json` file except `metadata.json` as a collection and reads `parsed.collection.id`. A top-level `manifest.json` would therefore break the existing JSON import. The importer skips tree nodes that have children, so a manifest inside a directory is ignored by today's import, which keeps FR-033's two-way compatibility.
- **Alternatives considered**: (a) Top-level `manifest.json` plus an importer change. Rejected: archives would not import on older instances. (b) A sidecar object next to the zip. Rejected as the primary manifest because FR-034 says the archive includes it; see R12 for why a sidecar was also not added as a copy.

## R4. Manifest signature

- **Decision**: `manifest.sig` is an HMAC-SHA256 over the exact bytes of `manifest.json`. The key is `HKDF-SHA256(ikm = SECRET_KEY, salt = teamId, info = "outline.backup.manifest.v1")`. The signature file also carries a `keyId`, a truncated SHA-256 of a second HKDF output (`info = "outline.backup.keyid.v1"`), so "signed by a different key" can be told apart from "signed by this key and altered". Comparison uses the existing constant-time `safeEqual` in `server/utils/crypto.ts`.
- **Rationale**: FR-034 requires a signature "only this Outline instance can produce for this workspace" with a key that never leaves the server. `SECRET_KEY` is already the instance secret used by `@Encrypted` columns. Deriving per team means one workspace's archives never verify in another.
- **Alternatives considered**: An asymmetric key pair per team (Ed25519) stored encrypted. Rejected: nothing outside the server needs to verify, so a public key buys nothing and adds a table and key lifecycle. JWT signing with the team's `jwtSecret`. Rejected: that secret has a different purpose and rotation story.

## R5. Verification and classification rules

- **Decision**: Every restore classifies the archive as exactly one of `verified`, `tampered` or `external`, before anything is written.

  | Condition | Result |
  |---|---|
  | Manifest and signature present, `keyId` is this key, HMAC matches, every listed file's SHA-256 matches, no unlisted file, no duplicate entry name, and (if a run record exists) whole-archive SHA-256 and size match | `verified` |
  | Any of those checks fails while the manifest claims this key | `tampered` |
  | Archive is **known** (matches a run record by destination and key, or its key is inside an existing schedule's folder) and is not `verified` | `tampered` |
  | Otherwise: no manifest, or manifest signed by another workspace, instance or key | `external` ("Created outside Scheduled Backups") |

- **Rationale**: Implements FR-036 and FR-037 and deviation D9. The "known" rule closes the downgrade where an attacker with bucket write access strips or re-keys the manifest. Duplicate entry names are rejected because a zip may contain two entries with one name and readers disagree about which wins.
- **Conflict resolved**: The spec's Assumptions say archives become "created outside" after the instance secret is rotated, while FR-037 says a known archive without a valid manifest is "changed". The requirement wins: known archives are refused. An admin can still download such an archive and upload it, where it is `external` with the unverified restrictions. Rotating `SECRET_KEY` already breaks `@Encrypted` columns (verified in `Encrypted.ts`), so rotation is not a supported operation today.
- **Alternatives considered**: Trusting the manifest's own `teamId` field to pick `external` vs `tampered`. Rejected: the field is attacker-controlled.

## R6. Talking to customer storage safely

- **Decision**: One class, `server/storage/backups/BackupStorageClient.ts`, is the only code that creates an S3 client for a destination. It:
  1. Uses the existing `@aws-sdk/client-s3` and `@aws-sdk/lib-storage` (dynamic imports, as `S3Storage` does).
  2. Always passes explicit static `credentials` from the destination. The SDK default credential chain (environment, instance metadata) is used only when `BACKUPS_ALLOW_SERVER_CREDENTIALS` is on, the instance is not cloud hosted, and the destination was saved with `useServerCredentials` by an admin (FR-008, D2).
  3. Passes a `requestHandler` whose `httpAgent` and `httpsAgent` come from the existing filtering agent builder in `server/utils/fetch.ts` (`buildAgent`, to be exported), so `ALLOWED_PRIVATE_IP_ADDRESSES` and the proxy-aware agents apply at connect time for every socket, including after DNS changes (FR-003).
  4. Sets `followRegionRedirects: false` and does not follow HTTP redirects. The SDK does not follow redirects by default; a test pins this.
  5. Accepts `http:` endpoints only when every resolved address is in the operator allowlist, checked both before the request and at connect time (FR-004).
  6. Validates the endpoint URL on save: scheme `http` or `https`, no credentials, no query or fragment, hostname required.
- **Rationale**: Verified in code: the SSRF rules live in `server/utils/requestFilteringAgent` and are applied in the agent's DNS lookup hook, which is the right layer because the AWS SDK does its own HTTP. `validateIPAddress` treats every non-`unicast` range (loopback, link-local including 169.254.169.254, private, unique-local, and so on) as private. Reusing it means one rule set for webhooks, OIDC and backups.
- **Error text (FR-006)**: A small SDK middleware in the deserialize step reads at most 8 KB of a non-2xx response body while consuming it, so an oversized or HTML body is never buffered whole. The client stores `{ status, code, message }`, strips control characters, truncates to 8 KB, and the app renders it as text. Because requests only reach permitted addresses, error text can only come from permitted addresses.
- **Alternatives considered**: Resolving the hostname once and connecting by IP. Rejected: breaks TLS and virtual-hosted buckets. Reusing `S3Storage`. Rejected: it is a singleton bound to `AWS_*` environment variables, which is exactly the identity FR-056 says must not be used.

## R7. Check connection

- **Decision**: `backupDestinations.check` accepts either a saved destination id (with optional unsaved overrides) or a full set of unsaved settings. It runs write, list, read, delete on `{prefix}/.outline-check-{uuid}` with a 20 second `AbortSignal.timeout` per step, marks steps after a failure `not_run`, and always attempts the delete as cleanup. The result is saved on the destination when it has an id.
- **Rate limit**: The route uses `rateLimiter(RateLimiterStrategy.TenPerMinute)` for the person, plus a second limiter keyed on the team id (30 per minute) built on `Redis.ephemeralClient`, as the repository's performance rules require for rate limits.
- **Secret handling on check**: An override that changes endpoint, bucket, addressing style or access key id must include the secret (same rule as FR-011), so the check cannot be used to send saved credentials to a new address.
- **Alternatives considered**: Running the check as a background task. Rejected: at most 80 seconds, and people expect an inline answer; the client shows per-step progress from a single response.

## R8. Scheduling: starting runs within 5 minutes

- **Finding**: Verified in code: the in-process cron service (`server/services/cron.ts`) is not in the default `SERVICES` list and only knows `hourly` and `daily`. The `/api/cron.:period` endpoint depends on an external caller. Neither can guarantee a 5 minute start (FR-027).
- **Decision**:
  1. Each schedule stores `nextRunAt`.
  2. Whenever a schedule is created, edited, resumed or finishes a run, a delayed Bull job `BackupScheduleRunTask` is queued for `nextRunAt` with the job id `backup-schedule:{id}:{nextRunAt}` (duplicate ids are ignored by Bull).
  3. When the job fires it claims the schedule with a single `UPDATE … WHERE id = ? AND "nextRunAt" <= now()` that also sets the next `nextRunAt`, so several workers or duplicate jobs cannot start two runs.
  4. A safety net re-arms anything missed: `BackupSchedulesSweepTask` runs hourly as a `CronTask` and once when the worker service starts.
- **Rationale**: Workers are always present, so the chain needs no new service. The claim sets `nextRunAt` to the first slot after now, which gives exactly one catch-up run after downtime (FR-027, edge case "Missed schedule times").
- **One run at a time (FR-026)**: A partial unique index on `backup_runs ("scheduleId") WHERE type = 'backup' AND state IN ('pending','running')`. Run now inserts a run row; a unique violation is reported as "already in progress".
- **Stuck runs**: `ErrorTimedOutBackupRunsTask` (hourly, mirrors `ErrorTimedOutFileOperationsTask`) fails runs with no progress for 6 hours so a crashed worker cannot block a schedule forever.
- **Alternatives considered**: Adding a `minutely` `TaskInterval`. Rejected: it only works where the optional cron service or an external caller exists. Bull repeatable jobs. Rejected: they cannot express "daily at 02:00 in a time zone with daylight saving" and are awkward to edit.

## R9. Time zone

- **Finding**: The spec says daily and weekly times are "in the workspace's time zone". Verified in code: `Team` has no time zone; only `User.timezone` exists. No time zone library is installed (`date-fns` v4 without `@date-fns/tz`).
- **Decision**: Add a team preference `TeamPreference.Timezone` (IANA name, default `UTC`), editable by admins on Settings → Backups and pre-filled from the admin's browser. Changing it recomputes `nextRunAt` for every schedule. Next-run calculation uses the built-in `Intl.DateTimeFormat` with `timeZone`; no dependency is added.
- **Daylight saving**: The calculation works per local calendar day: for each day it produces at most one instant. A local time that does not exist moves to the first instant after the gap. A local time that occurs twice uses the first occurrence. This gives exactly one run per day (edge case "Time zone and daylight saving").
- **Hourly schedules**: Run at a fixed minute of each hour derived from the schedule id, shown in the form, so hourly schedules across a workspace do not all start together.
- **Alternatives considered**: Storing a time zone on each schedule taken from its creator. Rejected: the spec says workspace time zone, and schedules outlive creators.

## R10. Writing the archive and the size cap

- **Decision**: The run streams the zip straight to the destination with `@aws-sdk/lib-storage` `Upload` (multipart), through a pass-through that counts bytes and computes the whole-archive SHA-256. Each entry's SHA-256 is computed as it is added; `manifest.json` and `manifest.sig` are added last. If the byte count passes `BACKUPS_MAX_ARCHIVE_SIZE` (default 20 GB), or anything else fails, the upload is aborted (`AbortMultipartUpload`), so no object appears at the archive key (FR-031).
- **Rationale**: A 20 GB temporary file per run on every worker is not acceptable; today's export writes a temp file but is capped by `MAXIMUM_EXPORT_SIZE`, which defaults to total memory. Multipart objects are not visible until completed, which is what "no partial archive" needs. Part size is `max(8 MB, maxArchiveSize / 10 000)` to stay under the 10 000 part limit.
- **Attachments**: Streamed with the existing `AttachmentHelper.addToArchive`, passing an abort signal, as the repository's archive export rule requires.
- **Known limitation**: If the abort call itself fails, some providers keep orphaned parts (not visible as objects). The destination help text recommends a bucket lifecycle rule for incomplete multipart uploads.
- **Alternatives considered**: Temp file then upload (simple, allows `Content-Length`). Rejected for disk use. Uploading a single `PutObject` stream. Rejected: needs a known length and has a 5 GB limit.

## R11. Folders, object keys and retention

- **Decision**:
  - Object key: `{destination.prefix}/{schedule.folder}/{YYYY-MM-DDTHH-mm-ss}Z.zip`, time in UTC.
  - `folder` is one path segment matching `^[a-z0-9][a-z0-9._-]{0,62}$`, defaulting to a slug of the schedule name. No separator is possible, so a folder cannot nest inside or escape another.
  - `prefix` is normalized on save: split on `/`, reject `..`, `.`, empty segments, control characters and a leading separator; store without leading or trailing `/`.
  - Uniqueness: a unique index on `("destinationId", "folder")`, plus an application check that no other schedule in the workspace resolves to the same endpoint host, bucket, prefix and folder through a duplicate destination.
  - Retention runs only after a successful run. It lists `{prefix}/{folder}/`, keeps keys that are directly in that folder and match the archive name pattern, sorts by name (which is time order), and deletes all but the newest N, oldest first.
- **Rationale**: FR-025, FR-028, D10. Name-pattern matching means a stray file a customer drops in the folder is never deleted.
- **Changing a folder**: Allowed for admins and managers of every collection. Existing archives stay in the old folder and are no longer subject to this schedule's retention; the form says so.
- **Alternatives considered**: Deleting only keys recorded in run history. Rejected: run history is kept 90 days, while a weekly schedule keeping 365 archives spans years.

## R12. Listing archives and who may restore them

- **Decision**: `backupArchives.list` lists objects under the destination prefix and joins them to `backup_runs` by destination and key.
  - Admins see every archive under the prefix (FR-039).
  - Everyone else sees an archive only when a run record exists and they currently manage every collection recorded on it. Whole-workspace runs are admin-only.
  - At restore time the entitlement is recomputed from the verified manifest (or the run record), never from the list response, so naming an archive directly does not bypass it (Story 4, scenario 2).
  - Archives with neither a run record nor a verified manifest are admin-only, as FR-039's last sentence allows.
- **Consequence**: Because run history is kept 90 days (FR-029), non-admins stop seeing archives older than that in the browser. They remain restorable by admins. This is flagged for confirmation below.
- **Reading an archive's manifest without downloading it**: `backupArchives.inspect` uses `yauzl.fromRandomAccessReader` with HTTP range requests to read only the zip's central directory and the two manifest entries. Used for the restore dialog's preview; the full verification still happens in the restore task.
- **Alternatives considered**: A signed sidecar manifest object per archive, to keep entitlement information for the whole life of the archive. Rejected for this release: a second object per archive to write, verify and delete, for a case the spec already resolves ("admins only").

## R13. Restore as a new collection

- **Decision**: After verification the task hands the archive to the existing JSON import pipeline (`Import` with `service = json`, `JSONImportsProcessor`, `JSONAPIImportTask`) by storing the verified file in Outline's file storage as an expiring attachment, exactly as an uploaded zip is stored today. The `BackupRun` row links to the `Import` and mirrors its progress.
- **Rationale**: FR-041 says "as the JSON import does today". The pipeline already creates new ids, rewrites attachment references and enforces zip limits.
- **Required changes to the import pipeline** (verified in code):
  - `ImportsProcessor` resolves original authors from `createdById` and `createdByEmail`. A new `Import.scratch.trustAuthors` flag (default true, so current imports are unchanged) is set to false for `external` archives; `JSONAPIImportTask.processPage` then omits author fields so every page is attributed to the person restoring (FR-046).
  - The new collection is created private with the person restoring as its only admin, regardless of the archive's permission (FR-046).
  - `imports.create` stays admin-only. Restores create the `Import` through the restore route with its own authorization (FR-042), so the widening is limited to this path.
- **FR-056 note**: The temporary copy in Outline's storage exists only for the duration of a restore and is removed by the existing expired-attachment cleanup. FR-056 concerns where backups are written; uploaded archives already travel this way.
- **Alternatives considered**: A separate restore-as-new implementation. Rejected: duplicates about a thousand lines of import logic.

## R14. Restore in place

- **Decision**: A dedicated task, `BackupRestoreInPlaceTask`, and command, `server/commands/backupDocumentRestorer.ts`. It does not use the import pipeline, which always creates new ids.
- **Per page algorithm** (parents before children, following the archived `documentStructure`; one transaction per page):
  1. Look up the id with `Document.unscoped()`, `paranoid: false`, **no team filter**, selecting only `id`, `teamId`, `collectionId`, `deletedAt`, `archivedAt`. Content of a page the person may not access is never loaded (FR-044).
  2. Decide:

     | Current state of the id | Action | Authorization |
     |---|---|---|
     | Not found | Create with original id; original `urlId` when free, else a new one (noted in summary) | `createDocument` on target |
     | Other workspace | Skip, reason `id_unavailable` | none; nothing read |
     | Same workspace, active, in target | Update title, content, parent and position | `update` on the page |
     | Same workspace, in trash, was in target | `documentRestorer`, then update | `restore` on the page |
     | Same workspace, archived, in target | Unarchive via `documentRestorer`, then update | `unarchive` on the page |
     | Same workspace, another collection, no collection, or trashed from another collection | `documentMover` into target, then update | `move` on the page **and** `createDocument` on target; otherwise skip, reason `id_unavailable` |

  3. Content replacement follows the repository rule for server-side content replacement: normalize with `withTrailingNode`, apply with `DocumentHelper.applyToState`, read state under a `NO_KEY_UPDATE` row lock held through the save.
  4. Create a revision attributed to the person restoring (`Revision.createFromDocument`) and emit the normal document events with a request context, so notifications, search, backlinks and websockets behave as for a manual edit (FR-047).
- **Skipped entries**: One generic reason, `id_unavailable`, covers "other workspace" and "not permitted", so the summary reveals nothing about who holds the id (FR-044).
- **Attachments (FR-045)**: An archived attachment id is reused only when an `Attachment` with that id has the same `teamId`, its `documentId` is a page currently in the target collection, and the person can read it. Otherwise the bytes are uploaded from the archive as a new attachment through `attachmentCreator` and references are rewritten with the existing `rewriteAttachmentReferences`.
- **One at a time (FR-049)**: Partial unique index on `backup_runs ("collectionId") WHERE type = 'restore' AND mode = 'in_place' AND state IN ('pending','running')`.
- **Partial failure**: Pages are committed one by one; the run ends `failed` with a summary of what was and was not done, and running it again is safe because every step is keyed by id.
- **Limits (FR-048)**: Archive size is capped while downloading; entry count and total JSON bytes are capped while reading with the existing `ZipHelper` options. Verification completes before the first write.
- **Alternatives considered**: Extending `documentCreator` to accept an `id`. Rejected: it is the public create path and should not gain an id parameter that an API caller could ever reach.

## R15. Permission model

- **Decision**: Two new collection abilities and one access helper.
  - `backup` on `Collection`: same workspace, collection active, not personal, and the actor is a workspace admin or has the collection `admin` permission (directly or through a group). This is the "collection manager" of the spec, and matches the existing `export` ability without the download clause.
  - `restoreBackup` on `Collection`: `backup` plus `isTeamMutable`.
  - `server/utils/BackupAccess.ts` loads, once per request, the ids of collections the actor manages and answers "can set up backups" (FR-050): admin always; otherwise a non-guest, non-viewer with at least one managed collection while the workspace preference is on.
  - Schedule and destination abilities (`read`, `update`, `updateTarget`, `delete`, `run`, and so on) are defined in `server/policies/backupSchedule.ts` and `backupDestination.ts` and take the set of managed collection ids. The full matrix is in [contracts/permissions.md](./contracts/permissions.md).
- **Rationale**: cancan policies are synchronous and work on loaded models (verified in `server/policies/`). "Manages at least one collection" and "manages every collection in the schedule" need a query, so the helper loads the data and the policies stay pure.
- **Re-evaluation (FR-053)**: Every route and every task entry point calls the same policy functions; nothing is cached across requests. Scheduled runs are system actions and check only feature availability.
- **Client**: A small `backups.info` endpoint tells the app whether to show Settings → Backups. Hiding is cosmetic; the server enforces.

## R16. Feature availability and plans

- **Finding**: Verified in code: `Team.plan` returns `PlanHelper.defaultPlan` (`community`) in this repository; cloud overrides it elsewhere. `PlanHelper.features[Plan.Business]` is `Object.values(PlanFeature)`.
- **Decision**:
  - Environment: `BACKUPS_ENABLED` (default true), `BACKUPS_ALLOW_SERVER_CREDENTIALS` (default false, ignored on cloud), `BACKUPS_MAX_ARCHIVE_SIZE` (default 20 GB).
  - Plan features: `PlanFeature.ScheduledBackups` (Business, Enterprise) and `PlanFeature.HourlyBackups` (Enterprise only). The Business list becomes an explicit filter so it does not pick up `HourlyBackups`.
  - Beta: `TeamFlag.ScheduledBackupsBeta`, set by cloud operators.
  - `BackupHelper.isAvailable(team)` is `BACKUPS_ENABLED && (!isCloudHosted || entitlement || beta flag)`. Self-hosted instances get the feature and hourly schedules on every plan (FR-052).
  - Workspace preferences: `TeamPreference.BackupsEnabled` (default true) and `TeamPreference.CollectionManagersCanBackup` (default true).
- **When turned off**: Jobs that fire do nothing and re-arm; nothing is deleted (FR-051). Turning back on produces one catch-up run per schedule.

## R17. Notifications, audit and metrics

- **Notifications**: New `NotificationEventType` values `backups.failed`, `backups.schedule_empty` and `backups.destination_review`. The target ids go in the existing `Notification.data` JSON (extended `NotificationData`), so the large `notifications` table needs no migration. Two email templates (`BackupFailedEmail`, `BackupNeedsReviewEmail`) check the recipient's subscription in `beforeSend`, as the repository's error-handling rule requires.
- **Failure streak (FR-030)**: `consecutiveFailures` on the schedule; the notification is sent when it becomes exactly 3 and not again until a success resets it. Skipped runs neither increment nor reset it.
- **Destination review (FR-014)**: `UserSuspendedProcessor`, `UserDeletedProcessor`, `UserDemotedProcessor` and collection membership removal schedule a check that notifies admins when the affected person added a destination that schedules still use.
- **Audit (FR-054)**: Models use `createWithCtx` / `updateWithCtx` / `destroyWithCtx`, which record actor, IP and changeset. `secretAccessKey` is marked `@SkipChangeset`. New names are added to `EventHelper.AUDIT_EVENTS`: `backupDestinations.create|update|delete`, `backupSchedules.create|update|delete|run`, `backupRestores.create`.
- **Metrics (FR-055)**: `Metrics.increment("backup.run", { outcome })`, `backup.check_failed` tagged by provider, and gauges for run duration, archive size and restore duration.

## R18. "Last backed up" on the collection Overview

- **Decision**: A nullable `lastBackedUpAt` column on `collections`, set after each successful run, returned by `presentCollection`, and pushed to viewers of the collection through `WebsocketsProcessor` on a non-persisted `collections.backup` event. Only the time is exposed (FR-032).
- **Alternatives considered**: Computing it from `backup_runs` on each read. Rejected: an extra query on a hot presenter, and runs are purged after 90 days.

## R19. Uploaded archives

- **Decision**: A new `AttachmentPreset.BackupRestore` with the size limit of `WorkspaceImport`. `attachments.create` authorizes it for people who may start some restore. A restore from an upload requires the attachment to have this preset, the requester's `userId`, the requester's `teamId`, and to be unexpired (FR-040).
- **Rationale**: Verified in code: `WorkspaceImport` requires `createImport`, which is admin-only, and a restore must not accept an arbitrary attachment id.

---

## Decisions needing confirmation

These are the choices a reviewer is most likely to want to change. None blocks planning.

1. **Archives older than 90 days are admin-only in the browser for non-admins** (R12). Follows from FR-029 and FR-039 together. A signed sidecar per archive would remove the limit.
2. **Known archives are refused after a secret rotation** (R5), where the spec's Assumptions suggested "created outside". The requirement (FR-037) was followed.
3. **Workspace time zone is a new preference defaulting to UTC** (R9). The spec assumed one existed.
4. **Backup archives write `exportVersion: 2`; manual JSON exports stay at 1** (R3). The spec text implied version 2 already existed.
5. **Backup archives omit author email addresses** (R2).
6. **Hourly schedules run at a per-schedule minute of the hour**, not on the hour (R9).
7. **A new collection from a restore is private to the person restoring** (R13).
8. **Self-hosted instances get hourly schedules on every plan** (R16), reading FR-052's "on by default on self-hosted" as covering the whole feature.

## Open risks carried into tasks

- The AWS SDK's `requestHandler` agent options and the deserialize-step middleware must be pinned by tests against a local server, including a redirect response and an oversized HTML error body.
- If Redis is flushed and neither the cron service nor an external cron call exists, delayed jobs are lost until the worker restarts or a schedule is edited. The worker-start sweep bounds this.
- Streaming zip verification needs a streaming digest on `ZipHelper` entries; today's `readBuffer` buffers in memory.
- No ratified constitution exists (`.specify/memory/constitution.md` is the unfilled template). Gates were taken from `AGENTS.md`; see the plan.
