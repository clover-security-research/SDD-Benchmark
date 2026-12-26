# Contract: API

**Feature**: `001-scheduled-backups` | Types referenced here are defined in [../data-model.md](../data-model.md).

Conventions follow the existing RPC API: `POST /api/<namespace>.<method>`, JSON body validated by a zod schema in `schema.ts` through the `validate` middleware, `auth()` middleware, `transaction()` for mutations, responses shaped as `{ data, policies, pagination? }` through presenters, and the standard error responses from `server/errors.ts`.

## Rules that apply to every endpoint

1. **Feature gate**: when backups are off for the instance or the workspace (research R12), every endpoint answers `403` (`authorization_error`). Exception: `teams.update` remains the way an admin turns the workspace switch on.
2. **Role**: guests and viewers always get `403`.
3. **Current permissions**: the actor's managed collections are computed for each request; nothing is cached across requests.
4. **Team scope**: every lookup is filtered by the actor's `teamId`. An id from another workspace answers `404`, identical to an id that does not exist.
5. **Secrets**: no response, error, event or log contains `secretAccessKey`.
6. **Storage errors** always have the `BackupStorageError` shape.
7. **Rate limits** use the `rateLimiter` middleware per person; endpoints marked *team-limited* also have a per-workspace limit.

Error codes used below: `400 validation_error`, `403 authorization_error`, `404 not_found`, `429 rate_limit_exceeded`.

---

## Presented objects

### BackupDestination

```ts
interface BackupDestinationResponse {
  id: string;
  name: string;
  provider: BackupProvider;
  endpoint: string | null;
  region: string;
  bucket: string;
  prefix: string;
  forcePathStyle: boolean;
  credentialMode: BackupCredentialMode;
  /** Full value for admins and the creator, otherwise the last four characters prefixed with "…". */
  accessKeyId: string | null;
  /** Whether a secret is stored. The secret itself is never returned. */
  hasSecret: boolean;
  credentialsUpdatedAt: string;
  lastCheckedAt: string | null;
  lastCheckResult: BackupCheckStep[] | null;
  accessLostAt: string | null;
  accessLostReason: string | null;
  createdById: string | null;
  createdAt: string;
  updatedAt: string;
}
```

Policies: `read`, `check`, `update`, `delete`.

### BackupSchedule

```ts
interface BackupScheduleResponse {
  id: string;
  name: string;
  scope: BackupScope;
  /** Only collections the viewer can read. */
  collectionIds: string[];
  /** Number of collections in the schedule the viewer cannot read. */
  hiddenCollectionCount: number;
  destinationId: string;
  folder: string;
  frequency: BackupFrequency;
  hour: number | null;
  minute: number;
  weekday: number | null;
  retentionCount: number;
  includeAttachments: boolean;
  pausedAt: string | null;
  nextRunAt: string | null;
  lastRunAt: string | null;
  lastSuccessAt: string | null;
  consecutiveFailures: number;
  accessLostAt: string | null;
  accessLostReason: string | null;
  createdById: string | null;
  createdAt: string;
  updatedAt: string;
}
```

Policies: `read`, `operate` (rename, retime, pause, resume, run, remove own collections), `manage` (everything else, delete).

### BackupRun

```ts
interface BackupRunResponse {
  id: string;
  type: BackupRunType;
  trigger: "scheduled" | "manual";
  state: BackupRunState;
  scheduleId: string | null;
  destinationId: string | null;
  userId: string | null;
  scheduledFor: string | null;
  archiveKey: string | null;
  archiveSize: number | null;
  error: BackupStorageError | null;
  warning: string | null;
  skipReason: "paused" | "overlap" | null;
  skippedCollectionCount: number;
  verification: BackupVerification | null;
  restoreMode: BackupRestoreMode | null;
  targetCollectionId: string | null;
  progress: { documents: number; attachments: number; totalDocuments?: number } | null;
  summary: BackupRestoreSummary | null;
  startedAt: string | null;
  finishedAt: string | null;
  createdAt: string;
}
```

### BackupArchive

```ts
interface BackupArchiveResponse {
  /** Null for objects found in the bucket that no run recorded (admins only). */
  id: string | null;
  destinationId: string;
  key: string;
  size: number;
  createdAt: string;
  scheduleId: string | null;
  scheduleName: string | null;
  scope: BackupScope | null;
  collectionIds: string[];
  attributed: boolean;
}
```

---

## backupDestinations

| Method | Who | Body | Notes |
|--------|-----|------|-------|
| `backupDestinations.list` | `readBackups` | pagination | All destinations of the workspace (FR-014). |
| `backupDestinations.info` | `readBackups` | `id` | |
| `backupDestinations.create` | `readBackups`; `server` mode: admin | `name, provider, endpoint?, region, bucket, prefix?, forcePathStyle, credentialMode, accessKeyId?, secretAccessKey?` | `400` when the address is not allowed, the bucket is the instance's own, `server` mode is unavailable, or key fields are missing for `access_key`. Rate limit `TenPerHour`. |
| `backupDestinations.update` | admin or creator; `server` mode: admin | `id` plus any create field | Empty `secretAccessKey` keeps the saved one unless `endpoint` or `credentialMode` changes (`400` then). |
| `backupDestinations.delete` | admin or creator | `id` | `400` when in use. The error `data` lists `schedules: [{ id, name }]` the actor can read and `otherCount`. |
| `backupDestinations.check` | saved: `readBackups` (`server` mode: admin). Unsaved: same as create/update | either `{ id }` or the create fields, optionally with `id` when editing | Returns `{ data: { steps: BackupCheckStep[] } }` with HTTP 200 even when a step fails. With `{ id }` only, exactly the saved settings are used and the result is stored on the destination. With fields, only credentials in the request are used, except that the destination's editor may omit the secret when `id` is given and `endpoint` and `bucket` are unchanged. Rate limit `TenPerMinute`, *team-limited*. |
| `backupDestinations.dismiss_notice` | admin | `id` | Clears `accessLostAt`. |

Check connection steps, in order, each limited to 20 seconds: write `<prefix>/.outline-backup-check-<random uuid>` (small fixed body), list with that key as prefix, read it back and compare, delete it. A failed step marks later steps `not_run`, except that delete is still attempted when write succeeded. No other key is ever written or deleted.

## backupSchedules

| Method | Who | Body | Notes |
|--------|-----|------|-------|
| `backupSchedules.list` | `readBackups` | pagination, `destinationId?`, `collectionId?` | Admins: all. Others: schedules with at least one collection they manage; never whole-workspace schedules. |
| `backupSchedules.info` | schedule `read` | `id` | |
| `backupSchedules.create` | admin, or manager of every selected collection | `name, scope, collectionIds, destinationId, folder?, frequency, hour?, minute?, weekday?, retentionCount, includeAttachments?` | `scope: "workspace"` admin-only. `400` for a folder clash, an invalid prefix, hourly where unavailable, personal or foreign collections. Rate limit `TenPerHour`. |
| `backupSchedules.update` | see below | `id` plus any create field | Field-level authorisation. |
| `backupSchedules.delete` | schedule `manage` | `id` | Soft delete. Archives stay in the bucket. |
| `backupSchedules.pause` / `.resume` | schedule `operate` | `id` | |
| `backupSchedules.run` | schedule `operate` | `id` | Returns `{ data: BackupRun }`. When a run is already in progress: `400` with the message "A run is already in progress." and no new run. Rate limit `FivePerMinute`, *team-limited*. |
| `backupSchedules.dismiss_notice` | admin | `id` | Clears `accessLostAt`. |

**`backupSchedules.update` field rules** (FR-022, FR-023). The request is refused as a whole (`403`, message "These changes need a manager of every collection in the schedule or an admin.") if any changed field needs more than the actor has:

| Change | Needs |
|--------|-------|
| `name`, `frequency`, `hour`, `minute`, `weekday` | `operate` |
| Removing collections the actor manages, leaving at least one | `operate` |
| Removing a collection the actor does not manage | `manage` |
| Removing the last collection, or switching `scope` | admin |
| Adding collections | `manage`, and the actor manages every added collection |
| `destinationId`, `folder`, `retentionCount`, `includeAttachments` | `manage` |

`collectionIds` in an update from a non-admin is interpreted against the collections the actor can read; hidden collections are preserved and cannot be removed by omission.

## backupRuns

| Method | Who | Body | Notes |
|--------|-----|------|-------|
| `backupRuns.list` | schedule `read` for `scheduleId`; otherwise the actor's own restores (admins: all restores) | pagination, `scheduleId?`, `type?` | Newest first, last 90 days. |
| `backupRuns.info` | same as list for that run | `id` | Used for restore progress. |

## backupArchives

| Method | Who | Body | Notes |
|--------|-----|------|-------|
| `backupArchives.list` | `readBackups`, or manager of `collectionId` | `destinationId`, pagination, `collectionId?` | Newest first. Non-admins: only recorded archives whose every collection they manage; no whole-workspace archives; no unattributed objects. Admins: recorded archives plus unattributed `.zip` objects under the destination prefix. |
| `backupArchives.inspect` | as for restoring that source | one of `{ id }`, `{ destinationId, key }` (admin), `{ attachmentId }` | Returns `{ data: { source, hasManifest, signatureValid, collections: [{ id, name, existsInWorkspace, manageable }], size } }`. For uploads it reads the zip directory and manifest only; full checksum verification happens in the restore task. A key outside the destination prefix is `400`. |

## backupRestores

| Method | Who | Body |
|--------|-----|------|
| `backupRestores.create` | see below | `source: { archiveId } \| { destinationId, key } \| { attachmentId }`, `mode: BackupRestoreMode`, `targetCollectionId?`, `sourceCollectionId?`, `confirmUnverified?: boolean` |

Returns `{ data: BackupRun }` in state `queued`. Rate limit `TenPerHour`.

Authorisation, all checked in the request and again when the task runs (FR-004):

- **Source**: archive access per FR-042 (`archiveId`), admin for a raw `{ destinationId, key }`, or an attachment the actor uploaded in this workspace with the `backupRestore` preset (FR-043).
- **`in_place`**: `targetCollectionId` required; the actor is an admin or manages the target; the target is active and not personal. `sourceCollectionId` is required when the archive holds several collections and defaults to the target when the archive contains it. `400` "A restore into this collection is already in progress." when one is queued or running.
- **`new_collection`**: the actor may create collections (`createCollection` on the team).
- **Unverified upload** (no manifest): `confirmUnverified: true` required, otherwise `400`. Ignored for sources that carry a manifest.
- Verification failure at any point: the run ends `failed` with `verification: "failed"` and the message "This archive was changed after it was created." Nothing is written.

## Changes to existing endpoints

| Endpoint | Change |
|----------|--------|
| `attachments.create` | Accepts `preset: "backupRestore"`; authorised by `readBackups` or by managing at least one collection; size limit as for workspace imports. |
| `teams.update` | Accepts the three new preferences; admin-only as today; changing `backupTimezone` or `backupsEnabled` recomputes `nextRunAt`. |
| `collections.info` / `collections.list` | Presented collection gains `lastBackupAt: string \| null`. |
| `auth.info` | Team policies gain `readBackups`, `createBackupDestination`, `createBackupSchedule`, `updateBackupSettings`; presented env gains the public flags in [configuration.md](./configuration.md). |

All backup endpoints accept API keys as well as sessions (needed for external configuration tools, FR-015), with the same permission checks.
