# API Contract: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Data model**: [../data-model.md](../data-model.md)

## Conventions

All endpoints follow Outline's RPC convention: `POST /api/<namespace>.<method>`, a JSON body, and a response of `{ data, policies?, pagination? }`. They are registered by `plugins/backups/server/api/` through `Hook.API` and validated with zod schemas in `plugins/backups/server/api/schema.ts`.

**Authentication**: `auth()` middleware, which allows session and API key. Every endpoint first calls `BackupAccess.canSetUpBackups(user)` (research R9) and responds with **403 `AuthorizationError`** when it returns false.

**Feature gating**: when `BackupAccess.isAvailable(team)` is false, every endpoint except `backups.access` responds with **403 `AuthorizationError("Backups are not available for this workspace")`**.

**Errors** use the existing classes in `server/errors.ts`:

| Status | Error |
|--------|-------|
| 400 | `ValidationError` |
| 403 | `AuthorizationError` |
| 404 | `NotFoundError` |
| 429 | rate limit |

**Pagination**: list endpoints use the `pagination()` middleware (`offset`, `limit`, default 25, max 100) and return `pagination`.

**Policies**: responses that return models include `policies: presentPolicies(user, models)`, with the abilities listed per model below.

**Secrets**: `secretAccessKey` is **accepted on write and never returned** by any endpoint (FR-008). Responses carry `hasSecret` and `secretLastFour` instead.

**Rate limits** (`rateLimiter` middleware):

| Endpoint | Limit |
|----------|-------|
| `backupDestinations.check` | `RateLimiterStrategy.TenPerMinute` |
| `backups.archives` | `TwentyFivePerMinute` |
| `backups.restore` | `FivePerMinute` |

**Audit**: every mutation is written as an `Event` with the actor, IP and changed fields (FR-042). Event names are listed per endpoint.

---

## Shared types

```ts
interface BackupDestinationResponse {
  id: string;
  name: string;
  provider: BackupProvider;
  endpoint: string;
  region: string;
  bucket: string;
  prefix: string;
  forcePathStyle: boolean;
  accessKeyId: string | null;
  hasSecret: boolean;
  secretLastFour: string | null;
  lastCheckedAt: string | null;
  lastCheckResult: CheckResult | null;
  createdById: string;
  usedByCount: number;
  createdAt: string;
  updatedAt: string;
}

interface CheckResult {
  ok: boolean;
  steps: CheckStepResult[]; // always 4 entries in order write, list, read, delete
}

interface CheckStepResult {
  step: "write" | "list" | "read" | "delete";
  state: "passed" | "failed" | "notRun";
  durationMs: number | null;
  status: number | null;  // provider HTTP status when available
  message: string | null; // plain text, ≤ 1000 chars, redacted; never markup
}

interface BackupScheduleResponse {
  id: string;
  name: string;
  scope: "collections" | "workspace";
  collectionIds: string[];       // only collections the viewer can read (FR-036)
  otherCollectionCount: number;  // collections in scope the viewer cannot read
  destinationId: string;
  folder: string;
  frequency: "hourly" | "daily" | "weekly";
  minute: number;
  hour: number | null;
  dayOfWeek: number | null;
  timezone: string;
  retention: number;
  includeAttachments: boolean;
  paused: boolean;
  pausedAt: string | null;
  nextRunAt: string;
  lastRunAt: string | null;
  lastSuccessAt: string | null;
  consecutiveFailures: number;
  createdById: string;
  createdAt: string;
  updatedAt: string;
}

interface BackupRunResponse {
  id: string;
  type: "backup" | "restore";
  trigger: "schedule" | "manual";
  scheduleId: string | null;
  scheduleName: string | null;
  destinationId: string | null;
  createdById: string | null;
  state: "pending" | "running" | "complete" | "failed" | "skipped";
  skipReason: "paused" | "disabled" | null;
  archiveKey: string | null;
  size: number | null;
  error: string | null;
  warning: string | null;
  verification: "verified" | "failed" | "external" | null;
  restoreMode: "new" | "inPlace" | null;
  targetCollectionId: string | null;
  progress: { pages: number; attachments: number; totalPages?: number } | null;
  summary: RestoreSummary | null;
  startedAt: string | null;
  completedAt: string | null;
  durationMs: number | null;
  createdAt: string;
}

interface RestoreSummary {
  restored: number;   // brought back from trash or deleted state
  updated: number;    // existing pages given a new revision
  created: number;    // created with original id
  attachmentsReused: number;
  attachmentsUploaded: number;
  skipped: { documentId: string; title: string; reason: string }[];
  urlChanged: { documentId: string; title: string }[];
  collectionId: string;
  collectionUrl: string;
}
```

**Policies (abilities)**:

| Model | Abilities |
|-------|-----------|
| `BackupDestination` | `read`, `update`, `updateTarget`, `delete`, `check` |
| `BackupSchedule` | `read`, `update`, `redirect`, `run`, `pause`, `delete`, `restore` |
| `BackupRun` | `read` |

---

## backups.access

Returns the caller's backup capabilities for UI gating. This endpoint is available even when the feature is off; it then returns `available: false`.

- **Request**: `{}`
- **Response `data`**:

  ```ts
  {
    available: boolean;
    canSetUpBackups: boolean;           // FR-034
    isAdmin: boolean;
    hourlyAvailable: boolean;           // FR-021
    cloud: boolean;                     // true on cloud: keys required (FR-005)
    managedCollectionIds: string[];     // picker source (FR-035)
    maxArchiveSize: number;             // bytes (FR-020)
  }
  ```

---

## backupDestinations.list

- **Request**: `{ offset?, limit? }`
- **Response**: `data: BackupDestinationResponse[]`, every destination in the team (FR-007), plus `policies` and `pagination`.

## backupDestinations.info

- **Request**: `{ id: uuid }`
- **Response**: `data: BackupDestinationResponse`
- **Errors**: 404 if not in the team.

## backupDestinations.create

- **Request**:

  ```ts
  {
    name: string;                    // 1..100
    provider: BackupProvider;
    endpoint: string;                // http(s) URL
    region?: string;                 // default "us-east-1"
    bucket: string;
    prefix?: string;                 // normalized, segment rules as folder
    forcePathStyle?: boolean;        // default true
    accessKeyId?: string | null;
    secretAccessKey?: string | null; // write-only
  }
  ```

- **Rules**:
  - On cloud, `accessKeyId` and `secretAccessKey` are required: 400 "Destinations on Outline cloud need an access key" (FR-005).
  - On self-hosted, they must be provided together or not at all.
  - The endpoint must not be a literal metadata or link-local address.
- **Response**: `data: BackupDestinationResponse`
- **Event**: `backupDestinations.create`

## backupDestinations.update

- **Request**: `{ id: uuid, ...any create field (optional) }`
- **Secret semantics** (FR-009, R8):

  | Input | Effect |
  |-------|--------|
  | `secretAccessKey` omitted or `""` | Keep the stored secret |
  | `secretAccessKey: null` | Clear the stored secret (self-hosted only; on cloud, 400) |
  | New endpoint host without `secretAccessKey` | 400 "Enter the secret access key again to use a new endpoint" |

- **Authorization**:
  - `update` (admin or creator).
  - Changing `endpoint`, `bucket`, `prefix`, `accessKeyId` or `secretAccessKey` also requires `updateTarget` (FR-010). Otherwise: 403 "Only an admin can change where this destination stores backups of collections you do not manage".
- **Response**: `data: BackupDestinationResponse`
- **Event**: `backupDestinations.update`, with changed field names and values. Secret values are never included; a secret change is recorded as `secretAccessKey: "[changed]"`.

## backupDestinations.delete

- **Request**: `{ id: uuid }`
- **Authorization**: `delete` (admin or creator).
- **Errors**: 400 "This destination is used by: Nightly — departments, Litigation weekly" when any schedule references it (FR-011). Names of schedules the caller cannot read are replaced by a count.
- **Response**: `{ success: true }`
- **Event**: `backupDestinations.delete`

## backupDestinations.check

Runs the four-step connection check (FR-003, FR-004).

- **Request**: either a saved destination, unsaved settings, or a saved destination with overrides.

  ```ts
  // saved destination
  { id: uuid }
  // unsaved settings (Add form)
  { endpoint, region?, bucket, prefix?, forcePathStyle?, accessKeyId?, secretAccessKey? }
  // saved destination with unsaved edits (Edit form)
  { id: uuid, endpoint?, region?, bucket?, prefix?, forcePathStyle?, accessKeyId?, secretAccessKey? }
  ```

- **Credential rules**:
  - **Unsaved settings**: only the credentials in the request are used, or the server default chain when both are empty and the install is self-hosted (FR-005).
  - **With `id` and no new secret**: the stored secret is used only when one of these holds; otherwise 403.
    - the effective endpoint and bucket equal the saved ones;
    - the caller has `update` on the destination.
- **Behavior**:
  - The four steps run in order: write `<prefix>/.outline-check-<uuid>.txt`, list `<prefix>/`, read it back and compare bytes, delete it.
  - Each step has a 20 s timeout.
  - After the first failure, the remaining steps are `notRun`. The delete step is still attempted as cleanup if the write succeeded, but its result is not reported as a step.
  - With an `id`, `lastCheckedAt` and `lastCheckResult` are saved on the destination.
  - Metric `backups.check.failure{provider,step}` is recorded on failure.
- **Response**: `data: CheckResult`. This returns 200 even when steps fail; only validation, authorization and rate-limit errors are non-200.

---

## backupSchedules.list

- **Request**: `{ offset?, limit? }`
- **Response**: `data: BackupScheduleResponse[]`, only schedules the caller can `read` (admin, or manages ≥ 1 collection in it; FR-036), plus `policies`.

## backupSchedules.info

- **Request**: `{ id: uuid }`
- **Response**: `data: BackupScheduleResponse`. Returns 404 when the schedule is not in the team **or** the caller cannot read it, so existence is not leaked.

## backupSchedules.create

- **Request**:

  ```ts
  {
    name: string;                        // 1..100
    scope: "collections" | "workspace";
    collectionIds?: uuid[];              // required, ≥1 when scope = collections
    destinationId: uuid;
    folder?: string;                     // default slugify(name)
    frequency: "hourly" | "daily" | "weekly";
    minute: number;                      // 0..59
    hour?: number;                       // 0..23, required unless hourly
    dayOfWeek?: number;                  // 0..6, required for weekly
    timezone?: string;                   // IANA; default creator tz or UTC
    retention: number;                   // 1..365
    includeAttachments?: boolean;        // default true
  }
  ```

- **Rules**:
  - `scope = workspace` requires admin (FR-013).
  - Every collection must be in the team, not deleted, not personal, and managed by the caller (FR-035).
  - `hourly` requires `hourlyAvailable` (FR-021).
  - The folder must be valid and must not overlap another schedule's folder on the destination (FR-015).
- **Response**: `data: BackupScheduleResponse`
- **Event**: `backupSchedules.create`

## backupSchedules.update

- **Request**: `{ id: uuid, name?, collectionIds?, scope?, destinationId?, folder?, frequency?, minute?, hour?, dayOfWeek?, timezone?, retention?, includeAttachments? }`
- **Rules** (FR-036):
  - **Needs `update`**: `name`, timing fields, `timezone`, `retention`, `includeAttachments`, and **adding** collections that the caller manages.
  - **Needs `redirect`** (admin, or manages every collection): `destinationId`, `folder`, and **removing** collections.
  - **Admin only**: changing `scope`, or editing a whole-workspace schedule at all (FR-013).
  - `collectionIds` is the full desired list. The server compares it with the current list to find additions and removals. Collections the caller cannot read are kept implicitly and never removed by omission.
- **Effects**:
  - `nextRunAt` is recomputed when timing changes.
  - `BackupStatusHelper.refresh` runs for affected collections.
- **Response**: `data: BackupScheduleResponse`
- **Event**: `backupSchedules.update`, with changes.

## backupSchedules.delete

- **Request**: `{ id: uuid }`
- **Authorization**: `delete`.
- **Effect**: existing archives in the bucket are **not** deleted. Runs keep `scheduleId = null` and `scheduleName`.
- **Event**: `backupSchedules.delete`

## backupSchedules.run

Starts a run now (FR-016).

- **Request**: `{ id: uuid }`
- **Authorization**: `run`.
- **Errors**:
  - 400 "A backup is already running for this schedule" when a run is in progress (partial unique index, R13).
  - 400 "Backups are turned off for this workspace" when the feature is disabled.
- **Response**: `data: BackupRunResponse` (state `pending`), with `createdById = caller`.
- **Event**: `backupSchedules.run`

## backupSchedules.pause / backupSchedules.resume

- **Request**: `{ id: uuid }`
- **Authorization**: `pause`.
- **Effect**:
  - Pause sets `pausedAt` and `pausedById`.
  - Resume clears them and recomputes `nextRunAt` from now.
  - Both refresh `lastBackedUpAt` visibility.
- **Response**: `data: BackupScheduleResponse`
- **Events**: `backupSchedules.pause`, `backupSchedules.resume`

---

## backupRuns.list

Run history (FR-018).

- **Request**: `{ scheduleId?: uuid, type?: "backup" | "restore", offset?, limit? }`
- **Response**: `data: BackupRunResponse[]`, newest first. Includes runs of schedules the caller can `read`, plus restore runs the caller started; admins see all.

## backupRuns.info

- **Request**: `{ id: uuid }`
- **Response**: `data: BackupRunResponse`. The client polls this as a fallback to WebSocket progress.

---

## backups.archives

Lists archives the caller may restore from a destination, newest first (FR-026, FR-037).

- **Request**: `{ destinationId: uuid, cursor?: string, limit?: number (≤ 100) }`
- **Behavior**:
  - Admins see every `*.zip` under the destination `prefix`, listed recursively.
  - Non-admins see only `<prefix>/<folder>/` for schedules on this destination where they have `update`.
  - Archive names match `<YYYYMMDDTHHMMSSZ>.zip`. Other zips are included for admins only.
  - The listing does **not** open archives: `verification` is reported as `unknown` here and is determined at restore time. `scheduleName` is resolved from the folder.
- **Response `data`**:

  ```ts
  {
    key: string;
    size: number;
    lastModified: string;
    createdAt: string | null;   // parsed from file name
    scheduleId: string | null;
    scheduleName: string | null;
  }[]
  ```

  The response also carries `pagination.nextCursor`.

## backups.inspect

Downloads and verifies an archive without restoring it, so the dialog can show the "Created outside Scheduled Backups" badge and the archive's collections before the user chooses a mode.

- **Request**: `{ destinationId: uuid, key: string } | { attachmentId: uuid }`
- **Authorization**:
  - The key must pass the FR-037 folder check.
  - The attachment must be owned by the caller (`userId === caller.id`) and have preset `WorkspaceImport`.
- **Response `data`**:

  ```ts
  {
    verification: "verified" | "failed" | "external";
    message: string | null; // e.g. "This archive was changed after it was created"
    collections: { id: string; name: string; documentCount: number; existsInWorkspace: boolean; canRestoreInPlace: boolean }[];
    createdAt: string | null;
    scheduleName: string | null;
  }
  ```

- The archive is read under the import entry-count and size limits (FR-032). Reading stops at the limit.

## backups.restore

Starts a restore in the background (FR-027–FR-032).

- **Request**:

  ```ts
  {
    source: { destinationId: uuid; key: string } | { attachmentId: uuid };
    mode: "new" | "inPlace";
    sourceCollectionId?: uuid;      // required if the archive has >1 collection
    targetCollectionId?: uuid;      // required for inPlace; defaults client-side to sourceCollectionId when it exists
    permission?: CollectionPermission | null; // for mode=new, like collections.import
    treatAsExternal?: boolean;      // admin only: proceed when signature cannot be verified (secret rotation)
  }
  ```

- **Authorization**:
  - **Source** (FR-037): the key must be in a browsable folder, or the attachment must be the caller's own upload.
  - **`mode = new`** (FR-038): `can(user, "createCollection", team)`. For non-admins restoring from a destination, the caller must also be able to read every archive collection id that still exists.
  - **`mode = inPlace`** (FR-039): admin, or `update` on `targetCollectionId`.
  - `treatAsExternal` is admin only.
- **Pre-checks**, run before the 200 response:
  - In-place restore of an archive whose manifest names another workspace: 400 "This archive belongs to a different workspace and can only be restored as a new collection" (FR-031).
  - A restore already running into the target: 400 "A restore into this collection is already running" (FR-032).
- **Background effect**: `BackupRestoreTask` verifies the archive (FR-030) **before any write**. On mismatch the run fails with the error "This archive was changed after it was created", and nothing is written.
- **Response**: `data: BackupRunResponse` (type `restore`, state `pending`).
- **Event**: `backupRuns.restore` with `data: { mode, targetCollectionId, archiveKey, verification }`.

---

## Changes to existing endpoints

| Endpoint | Change |
|----------|--------|
| `collections.info` / `collections.list` (`presentCollection`) | Adds `lastBackedUpAt: string \| null`. Visible to anyone who can read the collection (FR-022). |
| `teams.update` | Accepts `preferences.backupsEnabled` and `preferences.collectionManagersCanSetUpBackups` (admin only via existing policy; FR-033). |
| `attachments.createFromUpload` / `attachments.create` | No change. Uploads for restore use `preset: "workspaceImport"`. |

---

## WebSocket events

These are emitted by `WebsocketsProcessor` and handled in `app/components/WebsocketProvider.tsx`.

| Event | Channel(s) | Payload | Trigger |
|-------|------------|---------|---------|
| `backupRuns.create` | `user-<actorId>` for manual runs. For scheduled runs, `user-<id>` of every user who can read the schedule, computed in the processor. | `BackupRunResponse` | Run inserted |
| `backupRuns.update` | Same as above | `BackupRunResponse` (with progress/summary) | State or progress change (throttled ≤ 1 per 2 s) |
| `collections.backed_up` | `getCollectionEventChannels(collection)` | `{ id, lastBackedUpAt }` | Successful backup run, for each included collection (FR-022) |

---

## Notifications

| Type | Recipients | Email template | In-app |
|------|------------|----------------|--------|
| `NotificationEventType.BackupFailing` | Workspace admins, plus the creator if still active and managing ≥ 1 collection in the schedule (FR-019) | `BackupFailingEmail`. `beforeSend` reloads the recipient and checks the subscription. | Links to Settings → Backups → Schedules |
