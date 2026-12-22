# Contract: Archive Browsing and Restore API

The RPC routes live in `plugins/backups/server/api/backupRestores.ts`.

## `backupArchives.list`

- **Rate limit**: `TwentyFivePerMinute`.
- **Body**: `{ backupDestinationId: uuid, cursor?: string }`.
- **Authorization**: `read` on the destination, and the user must be able to set up backups (FR-042, FR-043).
- **Behavior**:
  - **Admins**: list every key under `<destination.prefix>/` recursively whose basename matches the archive naming pattern `^\d{8}T\d{6}Z\.zip$` (US6.1).
  - **Non-admins**: only list the folder of each schedule on this destination for which they have `maintain` (US6.2, FR-029). Other prefixes are never listed.
  - Results are sorted newest first by timestamp. Each page holds up to 100 items. The cursor is opaque.
- **Response item**:

  ```json
  { "key": "outline/nightly-departments-a1b2c3/20261212T020000Z.zip",
    "size": 123456789, "createdAt": "2026-12-12T02:00:00.000Z",
    "backupScheduleId": "uuid | null", "scheduleName": "string | null" }
  ```

  The schedule is resolved by matching each folder to a non-deleted schedule's `folder`.
- **Errors**: storage errors return `400` with plain-text, redacted, truncated messages. SSRF refusals return `400` "This endpoint address is not allowed."

## `backupArchives.inspect`

- **Body**: one of:
  - `{ backupDestinationId, key }`. The key must be visible to the caller under the `list` rules, otherwise the response is `404`.
  - `{ attachmentId }`, for an uploaded archive.
- **Behavior**: downloads or opens the archive (limits enforced while reading, FR-038) and runs verification without writing. It then returns:

  ```json
  { "verification": "verified" | "failed" | "unsigned",
    "collections": [{ "id": "uuid", "name": "string", "documentCount": 0,
                      "existsInWorkspace": true, "canRestoreInPlace": true }],
    "createdAt": "…" }
  ```

- **Dialog use**:
  - `unsigned` is shown as "Created outside Scheduled Backups" (FR-037).
  - `failed` is shown as "This archive was changed after it was created".
  - The dialog uses `canRestoreInPlace` to choose the default target (FR-031).

## `backupRestores.create`

- **Rate limit**: `FivePerMinute` per user, plus a workspace bucket.
- **Body**:

  ```json
  { "source": { "backupDestinationId": "uuid", "key": "string" } | { "attachmentId": "uuid" },
    "mode": "newCollection" | "inPlace",
    "sourceCollectionId": "uuid (required for inPlace; archived collection id)",
    "targetCollectionId": "uuid (required for inPlace)" }
  ```

- **Synchronous checks**, before the run is created. The archive itself is verified in the task (FR-036), but these permission checks happen up front:

  | Mode | Rule |
  |---|---|
  | newCollection | admin, or `createCollection` on the team (FR-032) |
  | inPlace | admin, or `can(user, "update", target)` (FR-033) |
  | destination source | the key is visible to the user under the `backupArchives.list` rules |
  | attachment source | the attachment belongs to the user and uses the `WorkspaceImport` preset |

- **Behavior**: inserts a `BackupRun` with `type: restore`, `state: pending` and `createdById` set to the actor. It then enqueues `BackupRestoreTask` after commit.
- **Response**: `200 { data: BackupRun }`.
- **Errors**: `409` "A restore into this collection is already in progress." when the partial unique index rejects the run.
- **Audit event**: `backupRestores.create`.

### `BackupRestoreTask`

The task runs asynchronously; the API does not wait for it.

1. Set `state = running`.
2. Obtain the archive, either by downloading it to a temp file with a byte limit, or through `FileStorage.getFileHandle` for uploads.
3. **Verify** the archive ([archive-format.md](./archive-format.md)). Set `verification`.
   - If verification fails: `state = failed`, error "This archive was changed after it was created". Nothing is written.
4. **Re-check permissions** against the archive content:
   - `newCollection` with a verified archive, by a non-admin: the user must be able to `read` every collection in `manifest.collectionIds` (FR-032, US6.3). Otherwise the run fails with "You do not have access to every collection in this archive."
   - `inPlace` with an unsigned archive, by a non-admin: the run fails with "Only admins can restore archives created outside Scheduled Backups in place." (FR-033)
   - `sourceCollectionId` must be one of the archive's collections.
5. **Apply** the archive:
   - `newCollection`: create an `Import` that uses the existing JSON import pipeline (research R14) and link it through `importId`. The run completes when the import does.
   - `inPlace`: run `backupInPlaceRestorer` (research R15). Every 25 pages, persist `progress` and emit `backupRuns.update`.
6. Finish with `state = complete`, `summary` and `targetCollectionId`.

#### In-place classification

For each archived page (FR-034, US3):

| Existing record for archived id | Action | Summary bucket |
|---|---|---|
| Same team, not deleted, in the target collection or a collection the user can `update` | Update title, content and position as a new revision | `updated` |
| Same team, `deletedAt` set | Restore to the target with the original id and URL, then apply the archived content | `restored` |
| None | Create with the original id; the original urlId is kept when free | `created` (`urlIdChanged` incremented if the urlId had to change) |
| Another team, or a collection the user cannot `update` | Not read and not changed. Create a copy with a new id. | `copied` |
| Pages in the target that are absent from the archive | Untouched | — |

Attachments (FR-035):

- Reuse an attachment when it has the same team and `can(user, "read", attachment)`.
- Otherwise upload it from the archive with a new id and rewrite the content references.
- If the file is missing from the archive, count it as `skipped`.
