# API Contract

All endpoints are `POST /api/<name>`, take JSON, and return `{ data, policies?, pagination? }` like the rest of the API. Schemas use `zod` with the `validate` middleware. Browser sessions, API keys and OAuth tokens are accepted, subject to existing scopes.

## Common rules

- Viewers and guests receive 403 from every endpoint here except `collections.backup_status`.
- Every id is looked up within the actor's workspace. Another workspace's id gives 404.
- Access is evaluated on each request (R20).
- When the feature is unavailable (operator, plan or flag), every endpoint gives 403. When an admin has switched backups off, `backupSettings.*` still works for admins, reads still work, and anything that starts a run, check or restore gives 403.
- "Set up" below means the person can set up backups. "Manage" follows the spec's Terms.

| Error | Status | `error` id | When |
|---|---|---|---|
| Not allowed | 403 | `authorization_error` | Message says who can act, where the spec asks for it |
| Invalid input | 400 | `validation_error` | |
| Already running | 409 | `backup_in_progress` | Run now, or a second in-place restore on one target |
| In use | 409 | `backup_destination_in_use` | Deleting a used destination |
| Too many requests | 429 | `rate_limit_exceeded` | Existing middleware |

## Settings

| Endpoint | Who | Input → output |
|---|---|---|
| `backupSettings.info` | Set up | → `BackupSettings` |
| `backupSettings.update` | Admin | `{ enabled?, managersEnabled?, timezone? }` → `BackupSettings` |

```ts
BackupSettings = {
  id; enabled; managersEnabled; timezone;
  hourlyAvailable: boolean;
  instanceCredentialsAvailable: boolean; // admins only, otherwise false
}
```

`policies` for this record carry the abilities the UI uses: `read`, `update`, `createDestination`, `createSchedule`, `createWorkspaceSchedule`.

## Destinations

| Endpoint | Who | Notes |
|---|---|---|
| `backupDestinations.list` | Set up | Paginated; `query?` filters by name |
| `backupDestinations.info` | Set up | `{ id }` |
| `backupDestinations.create` | Set up | Fields below |
| `backupDestinations.update` | FR-012 | `{ id, ...fields }`; an omitted or empty `secretAccessKey` keeps the saved one, subject to FR-010 |
| `backupDestinations.delete` | FR-012 | 409 while used |
| `backupDestinations.confirm` | Admin | `{ id }`; clears a hold |
| `backupDestinations.check` | Set up; for a saved one, also able to edit it | `{ id?, ...fields }`; ten per minute; up to 90 seconds |

Input fields: `name`, `provider`, `endpoint`, `region`, `bucket`, `prefix`, `forcePathStyle`, `accessKeyId`, `secretAccessKey`.

```ts
BackupDestination = {
  id; name; provider; endpoint; region; bucket; prefix; forcePathStyle;
  accessKeyId: string | null;      // only for people who can edit
  accessKeyIdLast4: string | null;
  hasSecret: boolean; secretChangedAt: string | null;
  useInstanceCredentials: boolean;
  createdBy: User; confirmedAt: string | null; heldAt: string | null;
  scheduleCount: number;
  lastCheck: Check | null; createdAt; updatedAt;
}
Check = { checkedAt; steps: { step: "write"|"list"|"read"|"delete";
          state: "ok"|"failed"|"not_run"; status?: number; code?: string; message?: string }[] }
```

`secretAccessKey` never appears in a response. A failed check is a successful request (200) whose steps show the failure.

Check requests that name a saved destination but change its endpoint or access key id without a secret give 400 before any connection.

## Schedules

| Endpoint | Who | Notes |
|---|---|---|
| `backupSchedules.list` | Set up | Only schedules the person can see (FR-020) |
| `backupSchedules.info` | Can see | |
| `backupSchedules.create` | FR-019; admin for `workspace` | |
| `backupSchedules.update` | FR-020, FR-021 | `addCollectionIds` and `removeCollectionIds` rather than a full list |
| `backupSchedules.pause`, `.resume`, `.delete` | FR-020 | Resuming recalculates `nextRunAt`; refused if the plan does not cover it |
| `backupSchedules.run` | FR-020 | Ten per hour; returns the queued `BackupRun`, or 409 |

Create fields: `name`, `scope`, `collectionIds`, `destinationId`, `folder?`, `frequency`, `timeOfDay?`, `dayOfWeek?`, `retentionCount`, `includeAttachments?`.

Add and remove lists are used because an editor may not know every collection in the schedule; a full list from them would silently drop hidden ones. Removing the last collection gives 400.

```ts
BackupSchedule = {
  id; name; scope; destinationId; folder; frequency; timeOfDay; dayOfWeek;
  retentionCount; includeAttachments; nextRunAt; pausedAt; pausedReason;
  collections: { id; name; canManage: boolean }[];  // readable or managed only
  hiddenCollectionCount: number;
  lastRun: BackupRun | null; createdBy: User; createdAt; updatedAt;
}
```

## Runs

`backupRuns.list` `{ scheduleId, offset?, limit? }`: anyone who can see the schedule; newest first.

```ts
BackupRun = {
  id; scheduleId; state; trigger; startedBy: User | null;
  scheduledFor; startedAt; finishedAt; key; size;
  reasonCode; reason;
  notes: { code: string; collectionName?: string; count?: number }[];
}
```

## Archives

`backupArchives.list` `{ destinationId, collectionId?, offset?, limit? }`: set up.

```ts
BackupArchive = {
  key; size; lastModified; runAt: string | null;
  scheduleName: string | null; attributed: boolean;
  collections: { id; name; documentCount }[]; // managed only, all for admins
}
// top level: { data, pagination, truncated: boolean }
```

Non-admins see only archives containing a collection they manage. Unattributed archives appear for admins and, while they can set up backups, the person who added the destination. `scheduleName` is included for non-admins only if they can see that schedule.

## Restores

| Endpoint | Who | Notes |
|---|---|---|
| `backupRestores.create` | Set up for a destination; for an upload, can create or manage collections | `{ destinationId, key }` or `{ attachmentId }`; returns state `preparing` or `ready` |
| `backupRestores.start` | Creator | See below |
| `backupRestores.info` | Creator, admins | Polled for progress |
| `backupRestores.list` | Creator's own; admins all | |

Start input: `{ id, sourceCollectionId, mode, targetCollectionId?, confirmations: string[] }`.

- `key` must be under the destination's prefix, contain no `.` or `..` segment and end in `.zip`.
- `mode: "new_collection"` needs permission to create collections. `mode: "in_place"` needs `targetCollectionId`, defaulting to `sourceCollectionId`, and permission to manage it.
- From a destination, non-admins must currently manage `sourceCollectionId`.
- Required confirmations, or 400 naming the missing one: `changes_existing_pages` (in place); `unverified` (origin not verified); `different_collection` (target differs from the source collection).
- `origin: "other_workspace"` permits only `new_collection`.
- For admins viewing another person's restore, `collections` omits other people's personal collections and names.

```ts
BackupRestore = {
  id; state; source; origin; archivedAt; scheduleName;
  collections: { id; name; documentCount }[];
  mode; sourceCollectionId; targetCollectionId;
  progress; summary; reasonCode; reason; createdBy: User; createdAt; finishedAt;
}
```

`reasonCode` values: `archive_changed` ("This archive was changed after it was created"), `archive_invalid`, `too_large`, `access_lost`, `target_unavailable`, `target_public`, `storage_error`, `disabled`, `interrupted`, `internal`.

**Uploads** use `attachments.create` with preset `backupRestore`, then the existing upload flow.

## Collection status

`collections.backup_status` `{ id }`: anyone signed in who can read the collection → `{ data: { lastBackedUpAt: string | null, covered: boolean } }`. Not available to share visitors. The websocket message of the same name carries `{ id, lastBackedUpAt }`.

## Audit events

`backupSettings.update`; `backupDestinations.create`, `.update`, `.delete`, `.confirm`; `backupSchedules.create`, `.update`, `.delete`, `.pause`, `.resume`, `.run`; `backupRestores.create`, `.start`. Update events hold changed fields. A changed secret appears only as `data.secretChanged: true`. Runs started by the schedule are in run history, not the audit log.
