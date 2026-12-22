# Contract: Backup Destinations API

These are RPC-style endpoints under `/api/`. Every endpoint is `POST` with a JSON body and returns `{ data, policies? }`, the same as the other Outline API resources. The routes live in `plugins/backups/server/api/backupDestinations.ts`, the zod schemas in `plugins/backups/server/api/schema.ts`, and the presenter in `server/presenters/backupDestination.ts`.

Common rules:

- **Authentication**: `auth({ type: [AuthenticationType.APP, AuthenticationType.API] })`.
- **Availability**: every route returns `403` when `BackupFeatureHelper.isAvailable(team)` is false.
- **Writes** use the `transaction()` middleware.
- **Policies**: responses include `policies` via `presentPolicies(user, models)`.

## Presented object: `BackupDestination`

```json
{
  "id": "uuid",
  "name": "Halden S3",
  "provider": "aws",
  "endpoint": "https://s3.eu-west-1.amazonaws.com",
  "region": "eu-west-1",
  "bucket": "halden-outline-backups",
  "prefix": "outline",
  "forcePathStyle": false,
  "accessKeyId": "AKIA…",
  "hasSecret": true,
  "secretLast4": "9f2Q",
  "secretChangedAt": "2026-12-01T10:00:00.000Z",
  "useServerCredentials": false,
  "lastCheckedAt": "2026-12-12T09:00:00.000Z",
  "lastCheckResult": { "ok": true, "steps": [ /* BackupCheckStep */ ] },
  "createdBy": { /* presentUser */ },
  "createdAt": "…",
  "updatedAt": "…"
}
```

`secretAccessKey` is **never** present in any response, error or event payload (FR-008).

`BackupCheckStep`:

```json
{ "step": "write" | "list" | "read" | "delete",
  "status": "success" | "failed" | "timedOut" | "notRun",
  "httpStatus": 403,
  "code": "SignatureDoesNotMatch",
  "message": "plain text, ≤ 4096 chars, secret redacted",
  "durationMs": 412 }
```

## Endpoints

### `backupDestinations.list`

- **Body**: pagination (`offset`, `limit`), plus `sort` (`name` | `createdAt`) and `direction`.
- **Authorization**: `authorize(user, "listBackupDestination", team)`, which requires the user to be able to set up backups.
- **Response**: every destination of the workspace (FR-007), with `pagination`.

### `backupDestinations.info`

- **Body**: `{ id: uuid }`.
- **Authorization**: `read`.

### `backupDestinations.create`

- **Rate limit**: `TwentyFivePerMinute`.
- **Body**:

  ```json
  { "name": "string 1–255", "provider": "BackupProvider", "endpoint": "url",
    "region": "string", "bucket": "string", "prefix": "string?",
    "forcePathStyle": "boolean",
    "accessKeyId": "string?", "secretAccessKey": "string?",
    "useServerCredentials": "boolean? (default false)" }
  ```

- **Authorization**: `createBackupDestination` on the team.
- **Validation**: everything in [data-model.md § BackupDestination](../data-model.md#1-backupdestination-backup_destinations).
- **Errors**:
  - `400` "Access key ID and secret access key are required." (FR-004, US1.8)
  - `400` "This bucket is used for Outline's own file storage." (FR-005)
  - `400` "This endpoint address is not allowed." (FR-006, when the host is a literal disallowed IP)
- **Audit event**: `backupDestinations.create`.

### `backupDestinations.update`

- **Body**: `{ id, ...any create field }`. An empty or omitted `secretAccessKey` keeps the saved secret (FR-009). `secretAccessKey: null` together with `useServerCredentials: true` clears it, where that is allowed.
- **Authorization**: `update`, meaning an admin or the creator (FR-010).
- **Errors**: `400` "Enter the secret access key again because the endpoint or bucket changed." (US1.4)
- **Prefix changes**: re-run the folder-isolation check for every schedule on the destination.
- **Audit event**: `backupDestinations.update`, with `changes` listing field names. The secret is shown as `secretAccessKey` changed, with no value.

### `backupDestinations.delete`

- **Body**: `{ id }`.
- **Authorization**: `delete`.
- **Errors**: `400` "This destination is used by the schedules: Nightly — departments, Weekly legal." (US1.5)
- **Behavior**: soft delete with the audit event `backupDestinations.delete`.

### `backupDestinations.check`

- **Rate limit**: `TenPerMinute` per user, plus a workspace bucket.
- **Body**: either `{ id }` for a saved destination, or `{ id?, ...unsaved create/update fields }` for an add or edit form.
- **Unsaved form fields**:
  - When `id` is given with unsaved fields, a missing secret is taken from the saved destination. This is **only** allowed if the endpoint host and bucket are unchanged, otherwise the request is `400`. It prevents probing a new host with a stored secret.
  - Server-credential rules apply exactly as on save.
- **Behavior**:
  - Runs the four steps in order: `PutObject <prefix>/outline-check.txt`, `ListObjectsV2 <prefix>/`, `GetObject`, `DeleteObject`. Each step stops after 20 s and is reported as `timedOut`.
  - After a failure, the remaining steps are reported as `notRun`.
  - Every request goes through the SSRF-filtering handler.
  - Error bodies are taken from the SDK's `$response`/`message`, converted to plain text, truncated to 4096 chars and redacted.
- **Response**: `{ data: { ok: boolean, steps: BackupCheckStep[] } }`. HTTP status is 200 even when a step fails. Only authorization, validation and rate-limit errors are non-2xx.
- **Side effects**:
  - For a saved destination with no overriding fields, stores `lastCheckedAt` and `lastCheckResult`.
  - Records the audit event `backupDestinations.check`, with no secret.
