# Contract: HTTP API

All actions are `POST /api/<name>` with JSON bodies, like the rest of Outline's API. They accept session, API key and OAuth authentication. Responses use `{ data, policies?, pagination? }`; errors use the existing format. Field rules are in [data-model.md](../data-model.md).

**Checks on every action except uploads**: backups are available and enabled for the workspace (else `403`), then the policy. "Can set up" means a workspace admin, or a manager of at least one collection while the managers setting is on. A resource in another workspace, or one the caller may not know about, returns `404`.

**API scopes**: `list` and `info` are already read methods. Add `runs` and `status` to `AuthenticationHelper.methodToScope` as read. Everything else needs write or create.

## Settings

`teams.update` with `preferences.scheduledBackups` and `preferences.collectionManagersCanBackup`. Admins only. Works while backups are disabled.

## Destinations

| Action | Body | Who |
| ------ | ---- | --- |
| `backupDestinations.list` | pagination | Can set up |
| `backupDestinations.info` | `id` | Can set up |
| `backupDestinations.create` | `name, provider, endpoint, region, bucket, prefix?, forcePathStyle, accessKeyId?, secretAccessKey?` | Can set up |
| `backupDestinations.update` | `id` and any create field | Admin, or who added it while they can still set up backups. Connection changes: see FR-016 |
| `backupDestinations.delete` | `id` | Same as update. Unused only |
| `backupDestinations.check` | `id`, or create fields, or `id` with changed fields | Can set up. With `id` and changes: must be allowed to make them |

**Destination**

```json
{
  "id": "…", "name": "Company bucket", "provider": "s3",
  "endpoint": "https://s3.eu-west-1.amazonaws.com", "region": "eu-west-1",
  "bucket": "acme-outline", "prefix": "outline", "forcePathStyle": false,
  "credentialType": "keys",
  "accessKeyId": "AKIA…", "accessKeyIdLast4": "7QXA",
  "hasSecret": true, "secretChangedAt": "…",
  "isEncryptedInTransit": true,
  "lastCheck": { "checkedAt": "…", "ok": true },
  "scheduleCount": 2,
  "createdBy": { "id": "…", "name": "…" }, "createdAt": "…", "updatedAt": "…"
}
```

- `accessKeyId` is present only for callers who may edit. The secret is never present, and there is no parameter that returns it.
- Omitted or empty `secretAccessKey` on update keeps the saved one. If `endpoint` or `accessKeyId` changes: `400`, "Enter the secret access key again".
- An empty string for **both** key fields selects the server's identity, if FR-010 allows it. Omitted key fields on update change nothing.
- Create and update do not require a successful check.

**`check` response** — always `200` when the check ran:

```json
{ "data": { "ok": false, "steps": [
  { "name": "write",  "ok": false, "status": 403, "code": "SignatureDoesNotMatch", "message": "The request signature we calculated does not match…" },
  { "name": "list",   "ok": null },
  { "name": "read",   "ok": null },
  { "name": "delete", "ok": null } ] } }
```

`ok: null` means that the step did not run. If write fails, list still runs and read does not. Delete is skipped only when the service answered the write with an error; after a timeout or dropped connection it is still attempted, because the file may exist. A blocked address appears as a failed first step, with an explanation and no HTTP status. The result is saved as `lastCheck` only when no unsaved change was checked.

**Delete while in use** — `400` with `data: { schedules: [{ id, name }], hiddenCount }`.

## Schedules

| Action | Body | Who |
| ------ | ---- | --- |
| `backupSchedules.list` | `destinationId?`, pagination | Can set up. Returns only viewable schedules |
| `backupSchedules.info` | `id` | May view it |
| `backupSchedules.create` | `name, scope, collectionIds?, destinationId, prefix?, frequency, timeOfDay?, dayOfWeek?, timezone?, retention, includeAttachments?` | Can set up, and manages every collection. `workspace`: admin |
| `backupSchedules.update` | `id` and any create field | May edit it. See below |
| `backupSchedules.delete` | `id` | May edit it |
| `backupSchedules.run` | `id` | May edit it |
| `backupSchedules.pause`, `.resume` | `id` | May edit it |
| `backupSchedules.runs` | `id`, pagination | May view it |
| `backupSchedules.confirm` | `id` | Admin. Clears "needs review" |

**Schedule**

```json
{
  "id": "…", "name": "Legal nightly", "scope": "collections",
  "collectionIds": ["…"], "hiddenCollectionCount": 1,
  "destinationId": "…", "folder": "legal-nightly",
  "frequency": "daily", "timeOfDay": "02:00", "dayOfWeek": null,
  "timezone": "Europe/London", "retention": 30, "includeAttachments": true,
  "nextRunAt": "…", "pausedAt": null, "blockedReason": null,
  "lastRun": { "…": "Run" }, "reviewRequiredAt": null,
  "createdBy": { "…": "User" }, "createdAt": "…", "updatedAt": "…"
}
```

- `scope: "collections"` with a missing or empty `collectionIds` is `400`. So is `scope: "workspace"` with `collectionIds`.
- `collectionIds` on update is the full wanted list **of collections the caller can see**. Hidden ones are kept. Added and removed ids must be collections the caller manages; removing the last one is refused.
- `destinationId` and `prefix` need an admin, or a manager of every collection in the schedule **before and after** the change.
- `blockedReason` is `null` or `"plan"` (hourly after a downgrade).
- `reviewReasons` is included for admins only.
- `run` while one is in progress returns `200` with `{ "data": { "started": false, "run": … } }`. The UI shows a message.
- `run` works on a paused schedule and does not resume it.

**Run**

```json
{
  "id": "…", "type": "backup", "state": "complete", "trigger": "scheduled",
  "startedBy": null, "startedAt": "…", "finishedAt": "…", "duration": 94,
  "archivePath": "outline/legal-nightly/2027-01-14T02-00-07Z.zip", "size": 73400320,
  "leftOut": [{ "collectionId": "…", "name": "…", "reason": "archived" }],
  "missingAttachments": [{ "id": "…", "name": "…" }],
  "hiddenCount": 0, "warning": null, "error": null
}
```

Items in collections the caller cannot read are counted in `hiddenCount`, not listed. Error text never contains collection names.

## Archives and restores

| Action | Body | Who |
| ------ | ---- | --- |
| `backups.list` | `destinationId`, `scheduleId?`, pagination | Can set up |
| `backups.prepare` | `source, collectionId?, mode, targetCollectionId?` | See below |
| `backups.restore` | `id`, `acceptUnverified?` | Who prepared it |
| `backups.status` | `id` | Who prepared it, and admins |
| `backups.restores` | pagination | Anyone for their own restores, admins for those of everyone |

**`backups.list`** returns, newest first, `{ key, scheduleId, scheduleName, runAt, size, collections: [{ id, name }] }`, and `meta: { isIncomplete }`. Non-admins get only archives with a collection they manage, and only those collections. For admins, `collections` is `null` when Outline has no record of the archive.

**`backups.prepare`**

- `source` is `{ "destinationId", "key" }` or `{ "attachmentId" }`.
- `mode` is `"new_collection"` or `"in_place"`; the second needs `targetCollectionId`. If it is omitted, it defaults to the archive's collection when that is allowed.
- `collectionId` is the collection inside the archive. If it is omitted and the archive has several, the run becomes `ready` with the list and no preview, and the caller prepares again with a choice.
- Returns a restore run in state `preparing`.

| Case | Permission |
| ---- | ---------- |
| From a destination | Can set up; the archive is visible under FR-045; admin or manager of the archive's collection |
| From an upload | Uploaded by the caller in this workspace. Not even an admin can use someone else's |
| As a new collection | May create collections |
| In place | Admin or manager of the target; the target is active and not personal |

The managers setting does not affect restores from an upload. An upload still requires that backups are available for the workspace.

**`backups.restore`** requires state `ready`. An unverified archive also requires `acceptUnverified: true`, else `400`. A second in-place restore into the same collection is `409`.

**Restore run** (`backups.status`)

```json
{
  "id": "…", "type": "restore", "state": "running", "mode": "in_place",
  "verified": true, "archive": { "scheduleName": "…", "runAt": "…", "collections": [{ "id": "…", "name": "…" }] },
  "targetCollectionId": "…",
  "progress": { "stage": "documents", "done": 125, "total": 300 },
  "result": { "updated": 12, "unchanged": 0, "broughtBack": 280, "created": 5, "moved": 2, "skipped": 1,
              "newAddress": 0, "placedAtRoot": 1, "publiclyLinked": 3,
              "attachments": { "reused": 40, "uploaded": 2, "missing": 0 },
              "items": [{ "id": "…", "title": "…", "outcome": "skipped", "reason": "no_access" }] },
  "expiresAt": null, "error": null
}
```

- In state `ready`, `result` is the preview. `archive` comes from the signed manifest, not from the file name.
- `verified: false` is shown as "Created outside Scheduled Backups".
- Skip reasons: `no_access`, `draft`, `template`, `personal`, `invalid`.

**`backups.restores`** returns the restores that were confirmed, newest first, in the same format. Previews that were not confirmed are left out.

**Uploading**: `attachments.create` with `preset: "backup"`, then the returned upload form, as for imports. Needs permission to create collections or to manage one. Size limit: the workspace import limit.

## Changed existing behavior

- `attachments.redirect` returns `403` for an attachment with an expiry unless the caller may read it.
- `collections.*` responses gain `lastBackedUpAt`, except on public shares.
- The policy of the workspace gains `manageBackups`, `updateBackupSettings` and `restoreBackup`. The last one is true for people who may create collections while backups are enabled, as they can restore an upload without managing a collection.

## Events and websockets

| Event | Audit log | Websocket recipients |
| ----- | --------- | -------------------- |
| `backupDestinations.create`, `.update`, `.delete` | Yes | — |
| `backupSchedules.create`, `.update`, `.delete`, `.run`, `.pause`, `.resume`, `.confirm` | Yes | — |
| `backupRuns.restore`, `.complete`, `.fail`, `.verification_fail` | Yes | — |
| `backupRuns.update` | No | Who started it. Carries the id and state only; clients fetch details |
| `collections.backed_up` | No | The collection's room: `{ id, lastBackedUpAt }` |

Audit `data` holds the name and `changedFields`. Scheduled backups are not written to the audit log; run history records them. Verification failures from `prepare` and `restore` are both logged. Setting changes are recorded by the existing `teams.update`.

## Rate limits

| Action | Per user | Per workspace |
| ------ | -------- | ------------- |
| `backupDestinations.check` | 10/min | 30/min |
| `backupSchedules.run` | 10/min | 30/min |
| `backups.list` | 25/min | 100/min |
| `backups.prepare`, `backups.restore` | 10/min | 30/min |

A workspace can prepare at most 5 restores at the same time. The next one is `429`.
