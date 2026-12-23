# API Contract: Scheduled Backups

## Conventions

Expose the feature as Outline API RPC commands in grouped Koa route modules, following `server/routes/api/<resource>`. Each operation is authenticated, validates its request with Zod, applies a backup policy before protected record access, and returns the standard `data`, `success`, `pagination`, and `policies` envelopes used by existing routes. IDs are canonical UUIDs. Mutations use request transaction context and emit audit Events.

User-visible collection/destination/archive operations are workspace-scoped. The server never returns a public archive URL. Destination secret values are returned only to users authorized to manage that destination through the infrastructure settings response; ordinary lists and presenters return masked suffixes. The settings UI displays no more than the final four credential characters.

## Destination commands

| Command | Request | Response/behavior |
| --- | --- | --- |
| `backupDestinations.list` | Pagination and sort options. | Workspace destinations with safe/masked fields and schedule-use state. |
| `backupDestinations.info` | `{ id }` | Authorized destination settings; credentials are available only to an authorized manager for infrastructure configuration. |
| `backupDestinations.check` | Destination fields; optional existing `id` for saved-credential reuse. | Per-step write/list/read/delete status, provider status/body, temporary object cleanup result. Does not persist a new destination unless the caller separately saves it. |
| `backupDestinations.create` | Name, provider, endpoint, region, bucket, prefix, path-style option, optional credentials. | Persists destination after validation; encrypted credentials; safe presenter. |
| `backupDestinations.update` | `{ id, ...fields }` | Empty secret fields retain existing secrets. Destination is workspace-scoped; audit records changed field names only. |
| `backupDestinations.delete` | `{ id }` | Deletes only when no schedule references the destination. |

Connection check accepts customer-configured `http` for private storage endpoints, and checks each S3 operation independently. Failure responses identify the failed operation and preserve the provider's returned status/body for authorized users. Credential values are never included in the response error text, server logs, or Events.

## Workspace settings

Extend the existing `teams.update` contract for admins to set `scheduledBackupsEnabled`, `backupManagersCanConfigure`, and the workspace IANA `timeZone`. The manager-configuration preference and timezone default to enabled and `UTC`, respectively. Cloud entitlement/rollout or `ENABLE_SCHEDULED_BACKUPS=false` can make backup operations unavailable regardless of the workspace preference.

## Schedule commands

| Command | Request | Response/behavior |
| --- | --- | --- |
| `backupSchedules.list` | Pagination and optional collection filter. | Schedules the user may manage or view, with scope summary and next-run time. |
| `backupSchedules.info` | `{ id }` | Schedule configuration and policy data. |
| `backupSchedules.create` | Name, `destinationId`, optional prefix, scope (`collectionIds` or `workspaceWide`), frequency, local time, weekday, retention count, attachment flag. | Creates a workspace-owned schedule; managers may only supply collections they manage; workspace-wide is admin-only. |
| `backupSchedules.update` | `{ id, ...editableFields }` | Validates permissions for both the existing and resulting scope, recalculates `nextRunAt`, records changed field names. |
| `backupSchedules.pause` | `{ id }` | Sets paused state; a run already queued/running remains visible and follows run lifecycle. |
| `backupSchedules.resume` | `{ id }` | Clears pause and recalculates the next due timestamp. |
| `backupSchedules.run` | `{ id }` | Starts a manual backup if no active run exists; otherwise returns current run and `ignored: true`. |
| `backupSchedules.delete` | `{ id }` | Removes future schedule dispatch; run history remains available for its retention period. |

Frequency values are `hourly`, `daily`, and `weekly`. Daily/weekly require local `HH:mm`; weekly also requires weekday. Schedule timezone is stored from workspace preference at creation. Retention count is integer 1–365. Attachments default true. Cloud hourly creation requires Enterprise eligibility.

## Run and archive commands

| Command | Request | Response/behavior |
| --- | --- | --- |
| `backupRuns.list` | Pagination, optional `scheduleId`, `kind`, or state filters. | Authorized run history newest first; run entries older than 90 days are removed by cleanup. |
| `backupRuns.info` | `{ id }` | Current state, start/duration, archive location key, size, outcome/error and restore progress counters. |
| `backupRuns.archives` | `{ destinationId, prefix?, cursor? }` | Lists eligible archive objects newest first, constrained to configured destination/schedule prefixes; identifies signed, invalid, and unsigned legacy archives. |
| `backupRuns.restore` | Exactly one archive source (`destinationId` + object key, or uploaded JSON export `attachmentId`), mode, and for in-place mode `targetCollectionId`. | Creates queued restore run and returns progress ID. Server validates all archive integrity data before mutation. |

Restore-as-new requires collection-create permission and delegates import processing to the existing JSON import path. In-place restore requires admin or target collection manager permission. An invalid signature or file hash creates a failed restore record with an integrity error and no restored content changes. A legacy archive without a manifest is explicitly marked unsigned and remains eligible for restore.

## Public collection status

Collection overview responses may include `lastSuccessfulBackupAt` for collections covered by an active schedule. This field is informational and is available to members, viewers, and guests who can view the collection. It grants no destination, schedule, archive, run-history, or restore permission.

## Authorization summary

- Workspace admins can manage all workspace destinations and schedules.
- Destination creators and admins can edit/delete destinations; eligible collection managers can use destinations but cannot edit another creator's destination.
- A manager can maintain a schedule only while managing at least one included collection. A manager may not create or edit workspace-wide schedules.
- Run history, archive browsing, and restore details require schedule/restore access; collection status remains read-only and non-sensitive.
- Every command rejects cross-workspace IDs before data access and never trusts a request's workspace identifier in place of the authenticated user's Team.
