# API Contracts: Scheduled Backups

RESTful RPC style under `/api/`, POST with JSON bodies, matching existing Outline conventions. All responses use `{ data, policies, pagination? }`. All routes require the APP authentication type and the team feature gate; failures return 403 when backups are disabled. Secrets are never returned: destinations expose `accessKeyId`, `secretLast4`, `hasSecret`.

## Destinations
| Endpoint | Body | Notes |
|----------|------|-------|
| `backupDestinations.list` | pagination | all workspace destinations |
| `backupDestinations.info` | `id` | |
| `backupDestinations.create` | name, provider, endpoint, region, bucket, prefix?, forcePathStyle, accessKeyId?, secretAccessKey? | validates endpoint and prefix |
| `backupDestinations.update` | `id` plus fields; empty secret keeps saved | admin or creator |
| `backupDestinations.delete` | `id` | 400 naming dependent schedules |
| `backupDestinations.check` | `id` or unsaved settings | returns four steps `{step, ok, status?, body?}`; rate limited; 20 s per step |

## Schedules
| Endpoint | Body | Notes |
|----------|------|-------|
| `backupSchedules.list` / `.info` | | non-admins see schedules with a collection they manage |
| `backupSchedules.create` | name, collectionIds[], destinationId, folder?, frequency, time, dayOfWeek?, retention, includeAttachments | empty collectionIds is admin only |
| `backupSchedules.update` | `id` and any of the above | destination and folder changes follow FR-017 |
| `backupSchedules.pause` / `.resume` / `.run` | `id` | `.run` returns 200 with notice when already running |
| `backupSchedules.delete` | `id` | |

## Runs and restore
| Endpoint | Body | Notes |
|----------|------|-------|
| `backupRuns.list` | `scheduleId` | 90-day history |
| `backupRuns.info` | `id` | progress and summary |
| `backupRuns.archives` | `destinationId`, `scheduleId?` | newest first; non-admin filtered |
| `backupRuns.restore` | `destinationId` + `archivePath`, or `attachmentId` (upload); `mode`; `collectionId` (in place) or `archiveCollectionId` (new) | returns a restore run; rate limited |
| `backupRuns.cancel` | `id` | |

## Settings and presenters
- `teams.update` accepts preferences `backupsEnabled`, `backupsManagersCanSetUp` (admin only).
- Collection presenter adds `lastBackedUpAt` (read-only).

## Websocket events
`backupRuns.update` (progress, completion) sent to the initiator and to users who manage the schedule's collections; `collections.update` carries `lastBackedUpAt`.

## Error codes
401 unauthenticated; 403 not allowed or feature off; 400 validation (including path traversal, endpoint rejected); 409 restore already in progress for the collection; verification failure surfaces in the run `error` as "This archive was changed after it was created".
