# Data Model: Live Data Tables

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Field names are the intended Sequelize attribute names. Column types are PostgreSQL types. Migrations are created with `yarn sequelize migration:create --name=...` and run with `yarn db:migrate`.

## Entities

### DataConnection (`data_connections`)

An admin-managed link to an external HTTP source (spec: Connection).

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `teamId` | UUID, FK teams, not null | Workspace scope |
| `name` | string(255), not null | |
| `baseUrl` | text, not null | Must be `http` or `https`; no query string; validated on save (FR-001) |
| `authType` | enum: `none`, `bearer`, `header`, `query`, `basic` | |
| `authHeaderName` | string(255), nullable | For `header` auth |
| `authQueryName` | string(255), nullable | For `query` auth |
| `authUsername` | string(255), nullable | For `basic` auth |
| `secret` | bytea, encrypted (`@Encrypted`), nullable | Never returned by the presenter (FR-002) |
| `sendReaderIdentity` | boolean, default false | FR-004 |
| `availability` | enum: `all`, `collections` | |
| `collectionIds` | UUID[], default `{}` | Used when availability is `collections` |
| `createdById` | UUID, FK users | Shown to members (FR-005) |
| `deletedAt` | timestamp, nullable | Soft delete; tables become "Source removed" (FR-006) |
| `createdAt`, `updatedAt` | timestamp | |

**Validation rules**
- `baseUrl` must parse as an absolute `http` or `https` URL with a hostname (FR-001).
- `availability = collections` requires at least one `collectionIds` entry from the same team.
- A secret is required when `authType` is not `none`. On update, a missing secret keeps the stored one. A new secret replaces it (FR-002).
- Paths and links must not change host or scheme (FR-012). This is checked at preview and save.

**Indexes**
- `(teamId, deletedAt)` for the connections list.
- GIN index on `collectionIds` for the picker filter by collection.

### DataTableResult (`data_table_results`)

The last known result for a normalized request (spec: Table Result). Shared across tables that make the same request, except identity-dependent results (FR-023).

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `teamId` | UUID, FK teams, not null | |
| `requestHash` | string(64), not null | SHA-256 over the normalized request (research.md R-02) |
| `identityUserId` | UUID, FK users, nullable | Set only for identity-dependent results (FR-049) |
| `connectionId` | UUID, FK data_connections, nullable | Null for link and Sheets results; kept if the connection is soft-deleted |
| `sourceType` | enum: `connection`, `link`, `sheet` | |
| `status` | enum: `success`, `error` | Last fetch outcome |
| `rows` | JSONB, nullable | Last successful rows, at most 5,000 (FR-016) |
| `columns` | JSONB, nullable | Discovered column names from the last successful parse |
| `rowsCut` | boolean, default false | True when the 5,000-row or 20-page limit was hit (FR-016) |
| `requestSnapshot` | JSONB, nullable | Masked method, URL, headers for the inspector (FR-042) |
| `responseSnapshot` | JSONB, nullable | Status, timing, headers, first 64 KB of body (masked), parse result (FR-041) |
| `errorMessage` | text, nullable | Last failure, shown to editors (FR-027) |
| `lastSuccessAt` | timestamp, nullable | Shown as "Updated N minutes ago" (FR-034) |
| `fetchedAt` | timestamp, nullable | Last attempt |
| `expiresAt` | timestamp, nullable | When a refresh becomes due (FR-021); does not delete the result (FR-028) |
| `refreshIntervalSeconds` | integer, nullable | Shortest interval among tables using it (FR-024) |
| `deletedAt` | timestamp, nullable | Set 30 days after the connection is deleted (FR-006) |
| `createdAt`, `updatedAt` | timestamp | |

**Validation rules**
- `rows` is never longer than 5,000 entries.
- `requestSnapshot` and `responseSnapshot` are stored only after masking (FR-042). A test asserts that no stored snapshot contains a secret value.
- Writes that change `rows` replace the whole value. They do not mutate the array in place (AGENTS rule for JSON attributes).

**Indexes**
- Unique `(teamId, requestHash, identityUserId)` where `identityUserId` is null, for shared results (partial unique index). A separate unique `(teamId, requestHash, identityUserId)` where it is not null, for per-reader results.
- `(expiresAt)` partial index where `deletedAt` is null, for the refresh cron query.
- `(connectionId)` for the connection-deletion cleanup.

### DataTable (`data_tables`)

An index of live table blocks in documents. It lets admin views and the cron query tables without parsing every document. The block itself remains the source of truth for configuration (FR-008).

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | Equals the block's `id` attribute |
| `teamId` | UUID, FK teams, not null | |
| `documentId` | UUID, FK documents, not null | Cascades on document delete |
| `sourceType` | enum: `connection`, `link`, `sheet` | |
| `connectionId` | UUID, FK data_connections, nullable | |
| `authorId` | UUID, FK users, nullable | Sheets tables only (FR-030) |
| `authorLost` | boolean, default false | Set when the author is suspended or removed (FR-052) |
| `resultId` | UUID, FK data_table_results, nullable | Current result |
| `refreshInterval` | enum: `5m`, `15m`, `1h`, `6h`, `daily`, `manual` | Default `1h` (FR-018) |
| `lastViewedAt` | timestamp, nullable | Used for the 7-day background window (FR-025) |
| `createdAt`, `updatedAt` | timestamp | |

**State transitions** (for `authorLost` and the connection link)
- `authorId` set, `authorLost = false`: refreshes use the author's Google link.
- `authorLost = true`: refresh is skipped; readers see the last result; listed under **Needs a new owner** (FR-053).
- Reassigned: `authorId` set to the admin-selected member, `authorLost = false`.
- Connection soft-deleted: `connectionId` kept; table shows "Source removed" with its last result for 30 days (FR-006); result `deletedAt` set at 30 days.

**Indexes**
- `(documentId)` to sync on document update.
- `(teamId, authorLost)` for **Needs a new owner**.
- `(authorId)` for offboarding updates.
- `(lastViewedAt)` for the cron window.

### GoogleAccountLink (existing: `user_authentications`)

Not a new table. The Google Sheets grant is a `UserAuthentication` row for the Google provider whose `scopes` include `spreadsheets.readonly` (research.md R-08). A Sheets table's author is the user who owns this row. The encrypted token columns are the existing `@Encrypted` fields.

## Relationships

- Team 1 — N DataConnection
- Team 1 — N DataTableResult
- DataConnection 1 — N DataTable (nullable, for link and Sheets tables it is null)
- DataTableResult 1 — N DataTable (many tables share one result by request hash)
- Document 1 — N DataTable (rebuilt from the document's `dataTable` nodes on save)
- User 1 — N DataTable (as author, for Sheets)

## Document content (not a table)

The `dataTable` node's attributes are part of `Document.content`. They are documented in [contracts/document-node.md](./contracts/document-node.md).

## Migrations

1. `create-data-connections`: table, enums, FK to teams and users, indexes above.
2. `create-data-table-results`: table, enums, FKs, partial unique indexes, `expiresAt` partial index.
3. `create-data-tables`: index table, FKs with cascade on document delete, indexes above.
4. Optional, if the team flag is set for existing teams: none. The flag is off by default, so no backfill is needed.

Each migration's `down` drops only what it created. Partial indexes are created with `CREATE INDEX CONCURRENTLY` in a separate migration if the tables already have data.
