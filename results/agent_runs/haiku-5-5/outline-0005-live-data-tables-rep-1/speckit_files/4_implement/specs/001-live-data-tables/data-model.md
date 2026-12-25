# Data Model: Live Data Tables

**Feature**: `001-live-data-tables` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Entities come from the spec's Key Entities section. Each entity below maps to a Sequelize model in `server/models/` or to a ProseMirror node in `shared/editor/nodes/`. Table names follow the repository's snake_case convention for new tables.

## 1. DataConnection (new table `data_connections`)

A workspace-owned saved source. Model: `server/models/DataConnection.ts`.

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required. Connections are scoped to one workspace. |
| `name` | string | Required, trimmed, 1 to 255 characters. |
| `baseUrl` | string | Required. Must parse as an absolute `http` or `https` URL with a hostname (FR-001, spec scenario 4). |
| `authType` | enum | `none`, `bearer`, `apiKeyHeader`, `apiKeyQuery`, `basic`. |
| `authKeyName` | string, nullable | Header name for `apiKeyHeader`, query key for `apiKeyQuery`, username for `basic`. |
| `secret` | BLOB, `@Encrypted` | Token, key value, or password. Never returned by any API (FR-002). Stored with `server/models/decorators/Encrypted.ts`. |
| `sendReaderIdentity` | boolean | Default `false`. When `true`, every request carries reader email and user id headers (FR-004). |
| `allCollections` | boolean | Default `false`. When `true`, all collections may use the connection (FR-001). |
| `createdById` | UUID | Foreign key to `users`. Shown to members as creator (FR-005). |
| `updatedById` | UUID, nullable | Last editor. |
| `deletedAt` | timestamp, nullable | Soft delete (paranoid). Starts the 30-day result retention window (FR-006). |
| `createdAt`, `updatedAt` | timestamp | Standard. |

**Relationships**

- `DataConnection` belongs to `Team`.
- `DataConnection` has many `DataConnectionCollection` rows when `allCollections` is `false`.

**Validation rules**

- `baseUrl` must use `http` or `https` (FR-001). The save is refused with a message that names the allowed schemes (spec scenario 4).
- When `authType` is not `none`, `secret` must be set on create. On update, an empty secret keeps the stored value; a non-empty one replaces it (FR-002).
- `authKeyName` is required for `apiKeyHeader`, `apiKeyQuery`, and `basic`.

**State transitions**

- `active` → `deleted` on delete (soft). Tables referencing it show "Source removed" (FR-006).
- `deleted` → purged after 30 days (`DataTableResultCleanupTask` removes linked results).

## 2. DataConnectionCollection (new table `data_connection_collections`)

Join table for `DataConnection.allCollections = false`.

| Field | Type | Notes |
|-------|------|-------|
| `dataConnectionId` | UUID | Foreign key, `ON DELETE CASCADE`. |
| `collectionId` | UUID | Foreign key to `collections`. |

**Indexes**: unique `(dataConnectionId, collectionId)`; index on `collectionId` for picker queries.

## 3. DataTableResult (new table `data_table_results`)

The stored outcome of one normalized request. Shared across tables that make the same request, except for reader-specific and author-specific results (FR-021, FR-024, FR-025). Model: `server/models/DataTableResult.ts`.

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required. |
| `cacheKey` | string | Unique. SHA-256 of the normalized request and scope (`teamId`, source type, connection id, base-relative path, selector, link or sheet and range, author id when Sheets, reader id when identity is sent). Excludes columns and labels, so the same request is shared. |
| `sourceType` | enum | `connection`, `link`, `sheets`. |
| `request` | JSON | Normalized, non-secret request spec used to refresh (URL without credentials, path, selector, spreadsheet id, range). Used by the background refresh. |
| `readerId` | UUID, nullable | Set for connections with reader identity (FR-024). |
| `authorId` | UUID, nullable | Set for Sheets (FR-025). |
| `connectionId` | UUID, nullable | Set for connection sources. |
| `status` | enum | `ok`, `error`. Reflects the last attempt. |
| `rows` | JSON | Array of row objects, at most 5,000 (FR-013). Null until the first success. |
| `columns` | JSON | Detected field names in first-seen order (used by the editor preview). |
| `totalRows` | integer | Rows returned before the cap. |
| `truncated` | boolean | True when rows were cut at 5,000 or 20 pages (edge case). |
| `fetchedAt` | timestamp, nullable | Time of the last successful fetch. Drives the "Updated N minutes ago" label. |
| `lastAttemptAt` | timestamp | Time of the last attempt, success or failure (FR-023). |
| `errorMessage` | string, nullable | Human-readable summary, shown to editors only. |
| `lastViewedAt` | timestamp | Updated on reads, throttled to once per five minutes. Drives 7-day background refresh (FR-022). |
| `inspect` | JSON | Latest request record and response record with credentials masked (FR-037, FR-038). No secret values. |
| `createdAt`, `updatedAt` | timestamp | Standard. |

**Indexes**

- Unique on `cacheKey`.
- `(teamId)` for team-scoped cleanup.
- Partial index on `lastViewedAt` for the refresh scheduler, if the query planner needs it. To be confirmed with `EXPLAIN` during implementation.

**Retention**

- Results for a soft-deleted connection are removed 30 days after `deletedAt` (FR-006).
- Results that no table references and that have not been viewed for 30 days are removed by the same daily cleanup task. This is an implementation choice that keeps the table small; it is recorded here, not in the spec.

**Invariants**

- A result never contains a secret value (SC-008).
- A reader-specific result has `readerId` set and is never returned to another reader (SC-007).
- A Sheets result has `authorId` set and is only used by tables with that author (FR-025).

## 4. DataTable (ProseMirror block `dataTable`, inside `Document.content`)

Configuration only. Stored as attributes on the block node (FR-007, FR-036). Node: `shared/editor/nodes/DataTable.tsx`.

| Attribute | Type | Notes |
|-----------|------|-------|
| `id` | string (UUID) | Assigned and repaired by `RepairPlugin` (edge case). Used to look up the table in the document. |
| `sourceType` | `"connection"`, `"link"`, `"sheets"` | Required. |
| `connectionId` | string, nullable | Required when `sourceType` is `connection`. Foreign key to `data_connections`, checked at read time (edge cases: cross-workspace, removed). |
| `path` | string, nullable | Path appended to the connection base address; may include a query string (FR-009). |
| `url` | string, nullable | Required when `sourceType` is `link`. Must be `http` or `https` (spec scenario 2 in US3). |
| `spreadsheetId` | string, nullable | Sheets only. |
| `range` | string, nullable | Sheets only, for example `KPIs!A1:H40`. |
| `authorId` | string, nullable | Sheets only. Changed only by **Use my Google account** (FR-029). |
| `selector` | string, nullable | JSON path to the row array, for example `$.data.rows` (FR-012). Null for CSV. |
| `columns` | array of `{ key: string, label: string }` | Columns chosen and renamed by the editor (FR-015). Columns not listed are never shown or downloaded (FR-019). |
| `refreshInterval` | `"5m"`, `"15m"`, `"1h"`, `"6h"`, `"1d"`, `"manual"` | Default `"1h"` (FR-016). |

**Validation rules**

- `sourceType` `connection` requires `connectionId` and `path` (path may be empty for the base address).
- `sourceType` `link` requires `url` with `http` or `https`; otherwise the preview is refused (US3 scenario 2).
- `sourceType` `sheets` requires `spreadsheetId`, `range`, and `authorId`.
- `columns` must not be empty before insert; keys must be unique.

**Non-persisted state (client only)**

- Sort and filter (FR-018). Held in component state, never written to attributes.

## 5. Result view (derived, not stored)

Built by the presenter from `DataTableResult` plus the block attributes at read time.

| Field | Source | Notes |
|-------|--------|-------|
| `state` | Derived | `loaded`, `not_loaded`, `source_removed`, `source_unavailable`, `turned_off`, `reconnect_google`, `needs_owner`, `not_available_on_shares`, `error`. |
| `ageMinutes` | `fetchedAt` | Shown as "Updated N minutes ago" (FR-020). |
| `rows` | `rows` | Only the configured columns, with labels (FR-019). |
| `notice` | `truncated`, `status`, `errorMessage` | Shown to editors for errors. Readers see the last good result. |
| `inspectAvailable` | Caller can edit the document | FR-040. |

## Relationships summary

- `Team` 1—N `DataConnection`
- `DataConnection` 1—N `DataConnectionCollection` (only when `allCollections` is false)
- `DataConnection` 1—N `DataTableResult` (through `connectionId`)
- `User` 1—N `DataTableResult` (through `readerId` or `authorId`, when set)
- `Document` 1—N `dataTable` block (inside `content`); blocks reference results only by derived `cacheKey`

## Migrations

Generated with `yarn sequelize migration:create --name=add-data-tables` (AGENTS.md). One migration creates `data_connections`, `data_connection_collections`, and `data_table_results` with the indexes above. The migration is idempotent in the sense that it only creates tables and indexes; it does not backfill document content.
