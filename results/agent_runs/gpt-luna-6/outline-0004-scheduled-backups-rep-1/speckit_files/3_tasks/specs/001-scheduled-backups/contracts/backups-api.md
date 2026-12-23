# Scheduled Backups API Contract

The feature uses Outline’s existing authenticated Koa RPC convention: JSON requests and responses under `/api/`, action names separated with dots, validated by Zod schemas, and presented through server presenters. Every request is workspace-scoped and applies backup policies before sensitive archive or collection data is loaded.

## Common response rules

- Successful mutations return the created/updated presented resource or operation ID and status.
- Errors use existing Outline API error responses. Validation failures do not mutate state.
- Destination presenters never return access key material. A separate `hasCredentials` boolean may indicate that saved credentials exist. An empty secret in an update means preserve the saved value.
- Collection, archive, and restore responses include only collections the actor is authorized to access. A non-admin cannot download or inspect a complete multi-collection archive containing inaccessible collections.
- Every caller-supplied collection, schedule, destination, archive key, target collection, and upload reference is verified against the authenticated workspace and policy.

## Destinations

| Action | Request fields | Authorization and behavior |
|---|---|---|
| `backups.destinations.list` | Optional pagination. | Admins and authorized collection backup managers see workspace destinations they may use. No secrets returned. |
| `backups.destinations.create` | `name`, `provider`, `endpoint`, `region`, `bucket`, optional `prefix`, `forcePathStyle`, optional `accessKeyId`, optional `secretAccessKey`. | Admin or enabled collection manager. Validates destination settings and encrypts supplied credentials. |
| `backups.destinations.update` | `id` plus editable create fields. | Workspace admin or destination creator. Empty credentials preserve current encrypted values. |
| `backups.destinations.delete` | `id`. | Workspace admin or destination creator; rejected with dependent schedule IDs while in use. |
| `backups.destinations.check` | `id` or unsaved connection settings. | Authorized backup manager. Runs write, list, read, delete probes under a temporary destination prefix. Each step times out after 20 seconds. Returns each step’s status; a failed step includes provider status and response body unmodified. Raw provider response details are not logged or persisted. |

## Schedules and runs

| Action | Request fields | Authorization and behavior |
|---|---|---|
| `backups.schedules.list` | Optional pagination and state filter. | Admins see workspace schedules; collection managers see schedules associated with collections they manage, with inaccessible collection details filtered. |
| `backups.schedules.create` | `name`, `destinationId`, `scope`, selected `collectionIds` when scope is selected, `frequency`, `timeZone`, `localTime`, `dayOfWeek` for weekly, `retentionCount`, `includeAttachments`, optional `archivePrefix`. | Admin or enabled collection manager. Whole-workspace scope is admin-only. Weekly weekday is required. Collection IDs are checked against current management access. |
| `backups.schedules.update` | `id` and editable schedule fields. | Admin or manager of included collections. Newly added collections require management access. Updates recalculate `nextRunAt` transactionally. |
| `backups.schedules.pause` / `backups.schedules.resume` | `id`. | Authorized schedule manager. Paused due times are recorded as skipped. |
| `backups.schedules.run` | `id`. | Authorized schedule manager. Returns the existing active run with `alreadyRunning: true` if one is queued/running; otherwise creates a durable manual run and enqueues after commit. |
| `backups.schedules.delete` | `id`. | Authorized schedule manager; preserves audit/history policy and removes future dispatch. |
| `backups.runs.list` | `scheduleId`, optional pagination/time filter. | Authorized schedule manager; returns up to 90 days of history with duration, archive key/location, size, status, and safe failure details. |

Schedule responses include `id`, `name`, destination summary, accessible `collectionIds`/names, scope, recurrence, local timezone/time, retention, attachment option, paused status, next run time, and latest successful backup timestamp. They never contain destination credentials.

## Archive browsing and restoration

| Action | Request fields | Authorization and behavior |
|---|---|---|
| `backups.archives.list` | `destinationId`, optional `scheduleId`, pagination. | Authorized destination/schedule manager. Returns newest-first archive summaries with schedule, timestamp, size, and accessible collection summaries only. |
| `backups.restores.create` | Exactly one source: `destinationId` + `archiveKey`, or `uploadAttachmentId`; plus `mode`, optional `sourceCollectionIds`, optional `targetCollectionId`. | Authorized for all requested source collections and target. Verifies uploaded/source object belongs to the current workspace or authorized destination. In-place mode defaults to the archived collection if it exists and is accessible. |
| `backups.restores.get` | `id`. | Initiator, workspace admin, or authorized manager for the operation’s collection scope. Returns status, page/attachment progress, verification state, safe summary, and accessible resulting collection link. |

Restore creation is asynchronous. The worker verifies ZIP limits, manifest signature, listed checksums, and export structure before applying changes. A valid ordinary JSON export without a backup manifest returns `origin: external`; it remains eligible for supported restore modes. Invalid/tampered scheduled archives fail before content mutation.

## Collection overview field

The existing collection overview/info response adds nullable `lastBackedUpAt` for collections included in a schedule. It is visible to members, viewers, and guests who can already view that collection. It contains no schedule settings, archive key, or backup content. The server derives it from successful runs and filters by the collection already authorized by the overview request.

## Activity and notifications

Destination, schedule, run, and restore mutations create activity events with actor, IP, and non-secret changed fields. Connection probes may be represented as a destination check event with outcome only. On three consecutive failed scheduled runs, the creator (if still active) and workspace admins receive email and in-app notifications. Notification payloads contain a schedule link and safe failure summary only.
