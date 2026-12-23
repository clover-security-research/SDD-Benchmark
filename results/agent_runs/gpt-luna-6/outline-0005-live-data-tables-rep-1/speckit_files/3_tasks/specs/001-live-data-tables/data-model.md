# Data Model: Live Data Tables

## Document `data_table` block

A block atom in the ProseMirror document schema. Its attributes are revisioned with normal document content and remain stable through document copy, duplication, move, and template use.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Stable identifier for this table node. Generate on insertion. |
| `sourceType` | enum: `connection`, `link`, `googleSheet` | Required. Selects the source adapter. |
| `connectionId` | UUID or null | Required for `connection`; references a source connection by ID without embedding its secret or settings. Existing blocks continue to reference the source after it is no longer offered for new tables. |
| `url` | URL or null | Required for `link`; absolute HTTP/HTTPS URL. |
| `spreadsheetId` | string or null | Required for `googleSheet`; extracted from a supported Google Sheets URL. |
| `path` | string or null | Relative request path for a connection. |
| `query` | record of string values | Optional query parameters for a connection or link. Never stores the reusable connection credential. |
| `rowArrayPath` | string or null | JSON array selector; omitted for CSV, where the first row is the header. |
| `range` | string or null | Google Sheets range in A1 notation. |
| `googleAuthorId` | UUID or null | Google user responsible for Sheet access; stays unchanged on ordinary editor configuration updates. |
| `columns` | array of `{ key, label }` | Selected source column keys and editor-visible labels, in display order. |
| `refreshInterval` | enum: `5m`, `15m`, `1h`, `6h`, `daily`, `manual` | Defaults to `1h`. |
| `version` | integer | Starts at 1; permits future node configuration migrations. |

Rows are not stored in this node. Source configuration is validated server-side when previewing, inserting, changing, or refreshing the table.

## `DataTableConnection`

Workspace-admin managed source connection. It is a Sequelize model in `server/models/`.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required workspace ownership. |
| `name` | string | Required; unique per workspace. |
| `baseUrl` | URL | Absolute HTTP/HTTPS URL; host, scheme, and base path are used to resolve relative paths. |
| `authType` | enum | `none`, `bearer`, `headerKey`, `queryKey`, or `basic`. |
| `authConfig` | JSONB | Non-secret names and placement only, such as header or query parameter name. |
| `secret` | encrypted BLOB | Optional encrypted serialized credential material; never included in presenters or diagnostics. Username/password values are stored together in the encrypted payload. |
| `readerIdentity` | boolean | Adds the current reader's Outline email and user ID to requests when enabled. |
| `createdById` | UUID | Admin who created the connection. |
| `lastTestedAt` | timestamp or null | Time of the latest connection test. |
| `lastTestStatus` | enum or null | `success` or `failure`, with safe status text only. |
| `removedAt` | timestamp or null | Soft removal; referenced tables show “Source removed”. |
| `createdAt`, `updatedAt` | timestamps | Audit and configuration versioning; changes invalidate cached request keys. |

### `DataTableConnectionCollection`

Join entity for collection availability. Stores `connectionId`, `collectionId`, and timestamps. An empty set with `allCollections=true` means all collections. The join is used when offering connections for new tables; it does not invalidate existing table blocks after a document move.

## `DataTableReference`

Derived database projection synchronized from a document's current ProseMirror `data_table` nodes. The document node remains authoritative. This indexed record supports due refresh scans, result key lookup, and admin reassignments.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Workspace scope. |
| `documentId` | UUID | Document containing the node; cascade on document deletion. |
| `tableId` | UUID | Node's stable `id`; unique with `documentId`. |
| `sourceType`, `sourceId`, `googleAuthorId` | enum/UUID | Derived fields for scheduling and owner repair. |
| `requestKey` | SHA-256 hex string | Canonical cache scope key. Includes team, source config/version, request path/range/query, and author; includes reader ID only for personalized requests at request time. |
| `refreshInterval` | enum | Copied from node attributes. |
| `nextRefreshAt` | timestamp or null | Null for manual-only tables; indexed for due-work scans. |
| `removedAt` | timestamp or null | Used when a node is removed or its source/author enters a grace period. |
| `createdAt`, `updatedAt` | timestamps | Updated with document configuration changes. |

Sync references after successful document content saves, imports, copies, duplication, moves, and admin reassignment. Keep sync idempotent and do not write back to document content from result refresh jobs.

## `DataTableResult`

Durable latest result and latest attempt metadata. A row is unique by `requestKey`; reader-personalized keys are disjoint.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Workspace scope. |
| `requestKey` | SHA-256 hex string | Unique key for reusable result scope. |
| `columns` | JSONB array | Source column keys and labels for the fetched result. |
| `rows` | JSONB array | Latest successful normalized rows, limited to 5,000. |
| `retrievedAt` | timestamp or null | Last successful source retrieval. |
| `expiresAt` | timestamp or null | Freshness boundary calculated from the configured interval. |
| `truncated` | boolean | Indicates row/page/byte limit truncation. |
| `lastAttemptAt` | timestamp or null | Latest refresh or preview attempt time. |
| `lastErrorCode`, `lastErrorMessage` | strings or null | Safe actionable failure information; never contains credentials. |
| `diagnostics` | JSONB or null | Sanitized method/URL/headers/status/timing/body prefix/parse outcome; body prefix limited to 64 KiB. |
| `purgeAt` | timestamp or null | Set to 30 days after source removal or author loss when the spec requires a recovery period. |
| `createdAt`, `updatedAt` | timestamps | Result lifecycle. |

On failure, preserve `rows`, `columns`, and `retrievedAt`; update only attempt/error/diagnostic fields. Enforce the 10 MiB response body cap while streaming and before parsing.

## `GoogleSheetAuthorization`

Per-user explicit read-only Google Sheets grant. Uses encrypted token fields and is distinct from sign-in provider credentials.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId`, `userId` | UUID | Workspace and author. One active authorization per user/workspace. |
| `accessToken`, `refreshToken` | encrypted BLOB | Read-only Sheets OAuth credential material. |
| `expiresAt` | timestamp or null | Access token expiry. |
| `scopes` | string array | Must include the required Sheets read scope. |
| `status` | enum | `active`, `disconnected`, `reauthorizationRequired`. |
| `createdAt`, `updatedAt` | timestamps | Authorization lifecycle. |

## Workspace and instance settings

- Instance setting `DATA_TABLES_ENABLED` gates table creation and refresh. Disabled mode keeps existing result reads and static rendering available.
- Workspace preference `dataTablesEnabled` gates creation and refresh for that workspace.
- Workspace preference `dataTablesAllowInternalServices` controls private and internal network access. It defaults to enabled when `env.isCloudHosted` is false and disabled when hosted. The request filtering helper still applies its IP filtering to every hop.

## State transitions

### Result

`missing -> loaded` on first successful fetch. `loaded -> stale` when `expiresAt` passes. A refresh enters `refreshing` at the task level without replacing stored rows. Success replaces rows/columns, advances retrieval/expiry timestamps, and clears prior error. Failure leaves successful rows intact and records stale/error metadata. A table without any successful result displays “Data not loaded yet” in a shared page. A shared visitor sees `personalizedUnavailable` for a reader-identity source because no authenticated Outline identity exists and another reader's result must not be reused.

### Connection and table reference

`active -> removed` when an admin deletes a connection. Existing blocks keep their config and display “Source removed”; their last result is retained until the 30-day purge boundary. New table creation no longer offers the connection.

### Google author

`active -> reauthorizationRequired` when the author's Sheets grant is disconnected. Refresh may continue during the 30-day suspension/removal reassignment window only while credentials remain valid. Admin reassignment changes the block author and projected reference; if not reassigned by the deadline, scheduled refresh stops and cached rows remain readable.
