# Data Model: Live Data Tables

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

This document describes the entities in spec.md "Key Entities" as stored data. Field names are conceptual; the Sequelize model names and column names follow the existing conventions in `server/models/` (camelCase attributes, snake_case table names, UUID primary keys, `teamId` on tenant-scoped rows). Implementation details such as model code are left to tasks.md.

## Entity overview

| Entity | Storage | Owner | Lifetime |
|--------|---------|-------|----------|
| Data connection | `data_connections` (Postgres) | Workspace | Until deleted by an admin |
| Data table block | Document content (`dataTable` node attributes) | Document | As long as the document content |
| Table result | `data_table_results` (Postgres) plus Redis index | Source identity | Latest result, 30 days after its connection is removed |
| Google account link | `user_google_accounts` (Postgres) | Member | Until disconnected, suspended or removed |

## DataConnection

Table `data_connections`. Admin-managed.

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required. Foreign key to `teams`. Index. |
| `name` | string | Required. 1 to 255 characters. Unique per team (case-insensitive). |
| `baseUrl` | string | Required. Absolute URL with scheme `http` or `https` and a hostname (FR-001). |
| `authType` | enum | One of `none`, `bearer`, `apiKeyHeader`, `apiKeyQuery`, `basic` (FR-001). |
| `authParam` | string or null | Header name for `apiKeyHeader`, query parameter name for `apiKeyQuery`, or username for `basic`. Required when `authType` needs it. Not a secret. |
| `secret` | BLOB, encrypted (`@Encrypted`) | Token, API key value or password. Required unless `authType` is `none`. Never returned after save (FR-002). |
| `sendReaderIdentity` | boolean | Default `false`. When `true`, requests carry `X-Outline-User-Email` and `X-Outline-User-Id` (FR-004). |
| `collectionIds` | UUID array or null | Null means all collections. Otherwise the connection is offered only in these collections (FR-001, FR-044). |
| `createdById` | UUID | Required. Foreign key to `users`. Shown in the list (FR-005). |
| `deletedAt` | timestamp or null | Soft delete. Set by an admin. Starts the 30-day result retention (FR-006). |
| `createdAt`, `updatedAt` | timestamps | Standard. |

**Validation rules**
- `baseUrl` is checked on save. It is not checked against the SSRF filter until a fetch.
- `secret` is replaced only through an explicit update that supplies a new value. Reads never return it (FR-002).
- `collectionIds` entries must belong to the connection's team.

**State**: `active` (not deleted) → `deleted` (`deletedAt` set). Deleted connections are not offered in the picker, and their tables show "Source removed" (FR-006).

## DataTableResult

Table `data_table_results`. Machine-maintained cache of the latest fetch for one source identity (and one reader, when reader identity is on).

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required. Index. |
| `sourceKey` | string | Required. Hash of the source identity (see below). |
| `readerKey` | string or null | Null when reader identity is off. Keyed hash of the reader's user ID when on (FR-022). |
| `sourceType` | enum | `connection`, `link` or `spreadsheet`. |
| `status` | enum | `success` or `error`. |
| `fetchedAt` | timestamp | Time of the last attempt that produced this row set. Basis for "Updated N minutes ago" (FR-052). |
| `lastSuccessAt` | timestamp or null | Time of the last successful fetch. Rows are from this time. |
| `refreshIntervalSeconds` | integer | Interval from the table configuration at fetch time. Used by background refresh. |
| `columns` | JSON array | Column keys from the source, in source order. Used for mismatch detection (spec edge case). |
| `rows` | JSON array | At most 5,000 row objects. Kept from the last successful fetch (FR-013, FR-018). |
| `rowsTruncated` | boolean | True when rows were cut at 5,000 or at 20 pages (FR-010, FR-013). |
| `errorMessage` | string or null | Reason shown to editors (FR-053). Never contains credentials. |
| `inspector` | JSON | Redacted request, response status and headers, timing, and first 64 KB of the body (FR-039, FR-040). |
| `createdAt`, `updatedAt` | timestamps | Standard. |

**Identity and keys**
- `sourceKey` for `connection` tables is a hash of: connection ID, normalized final request URL (after path join, before credential), and the HTTP method. The credential is excluded, so a secret rotation does not change the key (spec edge case: "existing tables use the new secret on their next fetch").
- `sourceKey` for `link` tables is a hash of the normalized link URL.
- `sourceKey` for `spreadsheet` tables is a hash of spreadsheet ID, range and author ID (FR-024). Two authors never share a key.
- Unique index on `(sourceKey, readerKey)` with `readerKey` treated as the empty string when null, so there is one shared row per identity.

**Validation rules**
- `rows` length is at most 5,000 (FR-013).
- `inspector` never contains a credential value. The redaction function is applied before write, and the write is rejected if a known secret value is present in the payload (defense in depth, tested).
- A failed fetch updates `status`, `fetchedAt` and `errorMessage` but keeps the previous `rows` and `lastSuccessAt` (FR-018).

**Retention**
- Results for a soft-deleted connection are deleted 30 days after `deletedAt` (FR-006, US6-4). Done by `CleanupDataTableResultsTask`.
- Reader-specific results (`readerKey` not null) are deleted 7 days after their last view (research.md D-12).

## Data table block (document content)

Stored inside the document's ProseMirror JSON. Not a database table. The `dataTable` node is an atom block with no content.

| Attribute | Type | Rules |
|-----------|------|-------|
| `sourceType` | enum | `connection`, `link` or `spreadsheet`. |
| `connectionId` | UUID or null | Required when `sourceType` is `connection`. Must refer to a connection in the document's team (FR-044 limits picker choices; FR-008 keeps loading after moves). |
| `path` | string | Joined to the connection base URL; may include a query string (FR-009). |
| `linkUrl` | string or null | Required for `link` (public `http` or `https` only, FR-030). |
| `spreadsheetId` | string or null | Required for `spreadsheet`. |
| `range` | string or null | Required for `spreadsheet`, for example `KPIs!A1:H40`. |
| `authorId` | UUID or null | Required for `spreadsheet`. The member whose Google account reads the sheet (FR-026). Changes only through "Use my Google account" (FR-028). |
| `arrayPath` | string or null | Which JSON array to use when the response is nested (FR-012). Null for CSV or top-level arrays. |
| `columns` | array of `{ key, label, hidden? }` | `key` is the source column name. `label` is the header shown. Order is display order (US1-3). Stable `key` is required by `RepairPlugin` if missing. |
| `refreshInterval` | enum | `5m`, `15m`, `1h` (default), `6h`, `daily`, `manual` (FR-015). |

**Validation rules**
- A `connection` table with a `connectionId` that has been deleted is valid. It renders "Source removed" (FR-006).
- A `spreadsheet` table requires `authorId`. A missing author is repaired to the inserting member at insert time, not at render time.
- Changing `columns`, `label`, `path`, `linkUrl`, `range` or `refreshInterval` is allowed for any editor (FR-017, FR-027). Changing `authorId` requires the editor action (FR-027, FR-028).
- Repair (through `RepairPlugin`) assigns missing column keys and the `refreshInterval` default when they are absent.

**Derived, not stored**
- The displayed "Updated N minutes ago" label comes from `DataTableResult.lastSuccessAt`.
- Column mismatch is detected at read time: a configured `key` missing from `DataTableResult.columns` renders as an empty column and is flagged in the inspector (spec edge case).

## GoogleAccount (UserGoogleAccount)

Table `user_google_accounts`. One per member who connected Google for Sheets.

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID | Primary key. |
| `userId` | UUID | Required. Unique per user. Foreign key to `users`. |
| `teamId` | UUID | Required. The workspace the account was connected in. |
| `refreshToken` | BLOB, encrypted (`@Encrypted`) | Never returned after save. |
| `scopes` | string array | Must include `spreadsheets.readonly`. |
| `revokedAt` | timestamp or null | Set on suspend, removal, or explicit disconnect (FR-045, FR-029). |

**State**: `connected` → `revoked` (`revokedAt` set, refresh token deleted). A `revoked` account makes every Sheets table authored by this member show "Reconnect Google" to editors (FR-029) and stops fetches (FR-045).

## Relationships

- Team 1—N DataConnection
- DataConnection 1—N DataTableResult (by `sourceKey` derived from the connection; not a foreign key, since results outlive soft-deleted connections)
- Document 1—N dataTable block (content, not a relation)
- DataTableResult N—1 source identity (the same `sourceKey` is shared by every table with that identity)
- User 1—1 GoogleAccount per team (`userId`, `teamId`)
- A `dataTable` block with `authorId` references a User through its GoogleAccount at fetch time

## Audit and logs

- Create, update and delete of a DataConnection produce `Event` rows with the acting user and team (FR-046). Secret values are never in `Event.data`.
- Changes to "Reach internal services" produce an `Event` (FR-046).
- Every fetch produces one structured log line with table identifier, source type, status, duration, response size, row count and cache hit (FR-047). Credential fields are filtered by the existing sanitizer.
