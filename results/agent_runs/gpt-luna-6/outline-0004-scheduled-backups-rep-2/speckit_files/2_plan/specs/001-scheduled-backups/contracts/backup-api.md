# Scheduled Backups API Contract

Outline exposes authenticated Koa RPC operations under `/api/`. The operation names below define the planned contract; request bodies are validated by Zod schemas in `server/routes/api/backups/schema.ts`, and successful responses use the standard `{ success, data }` envelope. All workspace-scoped operations derive `teamId` from the authenticated principal rather than accepting a client-selected workspace ID.

## Authentication and shared rules

- Browser operations require normal app authentication and CSRF protection. Management integrations use the repository's authenticated API/integration mechanism and must be explicitly authorized for the backup operation.
- Route handlers authorize through backup-specific cancan abilities before returning models or mutating state.
- All identifiers are UUIDs. Schedule time zones are IANA identifiers. Retention is an integer from 1 through 365. Collection IDs must belong to the caller's workspace.
- Normal destination responses include endpoint, region, bucket, prefix, path-style setting, and whether explicit credentials exist. Access key IDs and secret values are omitted from ordinary UI presenters. The separate full-configuration operation can return saved values to users with backup setup access and management integrations explicitly granted credential-read access; the web interface masks saved values.
- Errors follow the existing API error envelope and never include secret material. Destination probe errors include the failed operation and sanitized provider HTTP status/details.
- Long-running runs return a durable run ID. Clients poll the run read operation for state, progress, terminal summary, and failure reason.

## Destination operations

| Operation | Request | Authorization and result |
| --- | --- | --- |
| `backups.destinations.list` | Optional pagination. | Backup setup access; lists destinations for the caller's workspace with masked credentials. |
| `backups.destinations.create` | Name, provider, endpoint, region, bucket, optional prefix, path style, optional paired access key ID/secret. | Backup setup access; creates a workspace-owned destination and returns a masked presenter. |
| `backups.destinations.update` | Destination ID and editable fields; omit both credentials to preserve the saved pair. | Admin or creator with destination-edit ability; rejects a partial pair. |
| `backups.destinations.delete` | Destination ID. | Admin or creator with destination-delete ability; rejects deletion while schedules reference it. |
| `backups.destinations.test` | Destination ID or unsaved destination configuration. | Backup setup access; performs temporary put/list/get/delete and returns a result per step. |
| `backups.destinations.configuration` | Destination ID. | Backup setup access or explicit management-integration credential-read ability; returns full stored config for drift detection, with no activity event containing secret values. |

The server supports default SDK credentials when both key fields are absent. The endpoint remains user-configurable, including private-network destinations and HTTP endpoints as allowed by the feature specification.

## Schedule operations

| Operation | Request | Authorization and result |
| --- | --- | --- |
| `backups.schedules.list` | Optional status/filter pagination. | Admins and eligible collection managers see manageable schedules; collection status paths do not expose schedule controls. |
| `backups.schedules.create` | Name, destination ID, selected collection IDs or whole-workspace scope, frequency, local time, weekly weekday if needed, retention count, attachment flag, optional folder prefix. | Admins can create either scope. Collection managers can create selected-collection scope only for collections they manage and only when managers are enabled. |
| `backups.schedules.update` | Schedule ID and editable fields. | Admin or manager of at least one currently selected collection; managers can add only collections they manage. Whole-workspace scope is admin-only. |
| `backups.schedules.pause` / `backups.schedules.resume` | Schedule ID. | Same shared-schedule maintenance rule; returns updated state. |
| `backups.schedules.run` | Schedule ID. | Same maintenance rule; atomically starts one manual run or returns a conflict/notice if a run is already active. |
| `backups.schedules.delete` | Schedule ID. | Same maintenance rule; deletes schedule configuration after policy checks and preserves run history according to retention policy. |
| `backups.schedules.history` | Schedule ID and pagination. | Schedule access; returns 90-day run history including failures and skips. |

Creating a workspace-scoped schedule with no collection IDs includes all active workspace collections, including private collections, and excludes personal collections. Schedule mutations never depend on continued membership of the creator.

## Run and archive operations

| Operation | Request | Authorization and result |
| --- | --- | --- |
| `backups.runs.show` | Run ID. | Schedule access or restore actor; returns status, progress, timestamps, archive path/size, verification state, sanitized error, completion summary, and resulting collection link when applicable. |
| `backups.archives.list` | Destination ID, optional prefix, cursor. | Backup setup or restore access; lists eligible archive objects newest first with schedule label, time, and size. Object keys are constrained to configured destination paths. |
| `backups.restores.create` | Source destination/object key or uploaded attachment ID, mode (`new_collection` or `in_place`), optional target collection ID, and new-collection options when applicable. | New collection requires admin or collection-create ability. In-place requires admin or manage permission on target collection. Returns a restore run ID for progress polling. |
| `backups.collections.status` | Collection ID. | Anyone able to read the collection, including members, viewers, and guests; returns latest successful backup time only. No destination, run-control, credential, or restore fields are returned. |

`backups.restores.create` verifies scheduled archive manifest signature and every listed file hash before any workspace mutation. A supported archive without a manifest follows the existing JSON import route and returns `unsigned_legacy` verification status. In-place restoration preserves archived identities and leaves pages not present in the archive untouched.

## Authorization matrix

| Actor | View collection backup time | Manage destination | Manage selected schedule | Manage workspace schedule | Restore as new collection | Restore in place |
| --- | --- | --- | --- | --- | --- | --- |
| Workspace admin | Yes | Yes | Yes | Yes | If collections can be created | Yes |
| Manager of any included collection | Yes | Creator or admin only | Yes, within managed collection scope | No | If collections can be created | Yes for a managed target |
| Other member | Yes | No | No | No | If collection-create permission allows | No |
| Viewer | Yes | No | No | No | No | No |
| Guest | Yes, when collection is readable | No | No | No | No | No |
| Authorized management integration | Per API policy | Full configuration read only when explicitly granted | Per granted backup scope | Per granted backup scope | Per restore grant | Per restore grant |

All role rules are enforced server-side. UI visibility and route-level validation are not authorization substitutes.
