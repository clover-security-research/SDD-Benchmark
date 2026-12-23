# Workspace Vault API Contract

This is the proposed authenticated JSON/HTTP contract for Vault. It follows Plane's existing `/api/` workspace route conventions. All identifiers are opaque UUIDs except the workspace slug. Authentication uses the existing Plane session/token mechanisms. Response shapes shown here omit standard Plane pagination/error envelope details where those are already supplied by shared API code.

## Authorization and Common Rules

- Export creation, backup policy/destination changes, and imports require an active workspace admin (`ROLE.ADMIN`).
- Export list/status is visible to current active workspace members. Content access is also available to current active members and rechecks membership on every range request.
- Migration authorization checks admin membership of the **target** workspace. Source-workspace membership does not grant import rights.
- Clone requires an authenticated operator; the new workspace is created only after preflight succeeds and the operator becomes its admin.
- Job and error responses never include object keys, presigned download URLs, archive passphrases, wrapped key material, provider credentials, or raw exception text.
- JSON uses camelCase at the public boundary; backend serializers map to repository naming conventions.
- Archive import rejects unsupported versions, invalid digests/authentication tags, unsafe paths, and unknown transforms before database changes.

## Export Jobs

### `POST /api/workspaces/{workspaceSlug}/vault/exports`

Create a full workspace export. One manual export may be active per workspace.

Request:

```json
{
  "archivePassphrase": "user-supplied secret, not retained in plaintext"
}
```

Response `202 Accepted`:

```json
{
  "id": "uuid",
  "status": "queued",
  "createdAt": "RFC3339 timestamp",
  "statusUrl": "/api/workspaces/acme/vault/exports/uuid"
}
```

Errors: `400` invalid passphrase; `403` not a current workspace admin; `409` a manual export is already queued or processing.

### `GET /api/workspaces/{workspaceSlug}/vault/exports`

List export and scheduled backup jobs visible to an active workspace member. Cursor pagination follows Plane's existing list conventions. The response includes safe job status, mode, timestamps, size, expiry, and sanitized failure code/detail only.

### `GET /api/workspaces/{workspaceSlug}/vault/exports/{jobId}`

Return the current job state. `downloadAvailable` is true only for a completed, unexpired artifact and an active member. Do not return a download URL.

### `GET /api/workspaces/{workspaceSlug}/vault/exports/{jobId}/content`

Authenticated streamed download of the encrypted archive. Supports `Range` and returns `206 Partial Content` when a valid byte range is requested. Every request re-checks active workspace membership and the job's 10-minute access expiry, records an audit event, and returns appropriate `Content-Length`, `Content-Range`, `Accept-Ranges`, and safe attachment filename headers. Expired access returns `410`; missing/unauthorized resources use Plane's normal `404`/`403` policy without revealing object existence.

## Backup Policy and Destinations

### `GET /api/workspaces/{workspaceSlug}/vault/backup-policy`

Return the active schedule, timezone, retention, destination ID, next run, and `archiveCredentialConfigured` boolean. Never return the configured passphrase or provider secret.

### `PUT /api/workspaces/{workspaceSlug}/vault/backup-policy`

Create/update policy. Request fields:

```json
{
  "enabled": true,
  "schedule": { "frequency": "daily", "time": "02:30" },
  "timezone": "Etc/UTC",
  "retentionDays": 30,
  "destinationId": "uuid",
  "archivePassphrase": "optional replacement; omitted means keep existing"
}
```

The server validates recurrence and timezone, encrypts the archive credential before persistence, computes `nextRunAt`, and validates the selected destination. Clear a credential only through an explicit `clearArchivePassphrase: true` field. A disabled or invalid policy is not scheduled.

### Destination collection and item

- `GET /api/workspaces/{workspaceSlug}/vault/destinations`
- `POST /api/workspaces/{workspaceSlug}/vault/destinations`
- `PATCH /api/workspaces/{workspaceSlug}/vault/destinations/{destinationId}`
- `DELETE /api/workspaces/{workspaceSlug}/vault/destinations/{destinationId}`

Create/update accepts `kind`, `name`, provider-specific public location fields, and credentials. Credential values are write-only. Responses include `credentialPresent`, validation state/code/time, and safe destination metadata only. HTTPS destinations must use HTTPS and resolve to public addresses; actual delivery repeats validation and pins the connection. Deleting a destination referenced by an enabled policy returns `409` unless the policy is disabled or changed first.

## Imports

### `POST /api/vault/archive-uploads`

Create a short-lived private upload slot for a direct archive upload. Request contains the target selection:

```json
{
  "mode": "migration",
  "targetWorkspaceSlug": "acme"
}
```

or for clone:

```json
{
  "mode": "clone",
  "newWorkspace": { "name": "Acme Copy", "slug": "acme-copy" }
}
```

Migration checks target admin membership before issuing upload capability. Clone checks authentication and reserves a valid unused name/slug. Response `201 Created` includes `uploadId`, a short-lived upload URL/capability, required headers, and expiry. The capability is write-only, scoped to one private staging object, and must not be logged.

### `POST /api/vault/imports`

Start an import from one source form:

```json
{
  "mode": "migration",
  "targetWorkspaceSlug": "acme",
  "source": { "kind": "upload", "uploadId": "uuid" },
  "archivePassphrase": "secret"
}
```

or:

```json
{
  "mode": "clone",
  "newWorkspace": { "name": "Acme Copy", "slug": "acme-copy" },
  "source": { "kind": "url", "url": "https://public.example/archive.pvault" },
  "archivePassphrase": "secret"
}
```

Exactly one `source` is required: an unconsumed `uploadId` or an HTTPS URL. URLs are resolved and pinned at fetch time, each redirect is revalidated, and size/time limits apply. The passphrase is used to unwrap the archive data key, then discarded; only an instance-wrapped key envelope can be queued or persisted.

Response `202 Accepted`:

```json
{
  "id": "uuid",
  "status": "queued",
  "mode": "migration",
  "statusUrl": "/api/vault/imports/uuid"
}
```

### `GET /api/vault/imports/{jobId}`

Return status, target workspace when available, coarse progress, safe conflicts/warnings, and sanitized failure information. No source URL query credentials, passphrase, storage key, or exception trace is returned.

Errors: `400` malformed archive/request; `403` caller is not an admin of the migration target; `409` target conflict or consumed upload; `413` size limit; `422` unsupported schema/transform or integrity mismatch; `502` safe URL retrieval/delivery failure.

## Webhook Event

Emit a configured workspace webhook event after an export completes or a scheduled backup succeeds/fails. The allowlisted payload is:

```json
{
  "event": "vault.export.completed",
  "workspaceId": "uuid",
  "jobId": "uuid",
  "outcome": "succeeded",
  "createdAt": "RFC3339 timestamp",
  "completedAt": "RFC3339 timestamp"
}
```

The event contains no archive URL, download capability, archive passphrase, destination credential, or raw failure text.
