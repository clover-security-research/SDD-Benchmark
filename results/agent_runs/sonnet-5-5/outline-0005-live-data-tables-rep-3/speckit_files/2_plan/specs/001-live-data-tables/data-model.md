# Data Model: Live Data Tables

All tables carry `createdAt`, `updatedAt`. Every tenant-owned row has `teamId` and every query filters by it.

## DataConnection (`data_connections`)

| Field | Type | Notes |
|---|---|---|
| id | UUID PK | |
| teamId | UUID FK teams | Workspace scope (FR-006) |
| createdById | UUID FK users | Creator, shown in member list |
| name | string(100) | Required, unique per team among non-deleted |
| baseUrl | string(2048) | `http`/`https` only, no credentials in the URL, no fragment |
| authType | enum | `none`, `bearer`, `header`, `query`, `basic` |
| authName | string(100), null | Header or query parameter name, for `header` and `query` |
| secret | BLOB, null | `@Encrypted`; username and password for `basic` stored as one JSON string; never serialized |
| sendReaderIdentity | boolean | Default false (FR-007) |
| allCollections | boolean | Default true |
| deletedAt | timestamp, null | Soft delete (paranoid) |

**Relations**: `DataConnectionCollection(connectionId, collectionId)` rows when `allCollections` is false (unique pair, FK cascade).

**Validation**: Name non-empty. `baseUrl` parsed and rejected if it has userinfo. `authName` required for `header` and `query`. Secret required unless `authType` is `none`. Secret is write-only: an update that omits it keeps the stored value; an update with a value replaces it.

**Indexes**: `(teamId, deletedAt)`, unique partial `(teamId, name) WHERE deletedAt IS NULL`.

**State**: active → deleted (soft). On delete, results are kept for 30 days from `deletedAt`, then purged.

## DataTableResult (`data_table_results`)

| Field | Type | Notes |
|---|---|---|
| id | UUID PK | |
| teamId | UUID FK | Never shared across teams |
| sharingKey | string(64) | sha256 hex, see contracts/fetch-and-cache.md |
| connectionId | UUID, null | For connection tables; null for links and Sheets |
| sourceType | enum | `connection`, `link`, `sheets` |
| authorId | UUID, null | Sheets author whose account produced the data |
| viewerId | UUID, null | Set only for reader-identity results |
| rows | JSONB | Array of at most 5,000 records, columns keyed by source key |
| columns | JSONB | Detected keys in order |
| truncated | boolean | Rows were cut at 5,000 |
| status | enum | `ok`, `error` (last attempt) |
| fetchedAt | timestamp, null | Last successful fetch |
| lastAttemptAt | timestamp | |
| expiresAt | timestamp | `fetchedAt + minIntervalMs` |
| minIntervalMs | integer | Shortest interval among tables using the key; null = manual only |
| lastViewedAt | timestamp, null | Drives the 7-day background window |
| errorCode | string, null | Short code, no secrets |
| inspection | JSONB, null | Redacted snapshot: method, url, request headers, status, timing, response headers, body (first 64 KB), parse result |

**Indexes**: unique `(teamId, sharingKey)`, `(expiresAt)` partial where `viewerId IS NULL`, `(connectionId)`.

**State transitions**: absent → `ok` (first successful fetch) → `ok` (refresh) | `error` while keeping old `rows` and `fetchedAt` (stale). A failed refresh updates `status`, `errorCode`, `lastAttemptAt`, `inspection` only, so the last good rows stay (FR-022). Rows purged when the connection has been deleted for 30 days (FR-005).

**Authorization**: the row is only ever returned after the caller is authorized on a document and the table is found in that document.

## DataTableSheetOwner (`data_table_sheet_owners`)

Per-user Google Sheets access.

| Field | Type | Notes |
|---|---|---|
| id | UUID PK | |
| teamId | UUID FK | |
| userId | UUID FK users | Unique `(teamId, userId)` |
| accessToken | BLOB | `@Encrypted` |
| refreshToken | BLOB | `@Encrypted` |
| scope | string | Must include `spreadsheets.readonly` and nothing broader |
| state | enum | `connected`, `disconnected` |
| disconnectedAt | timestamp, null | |

Tokens are deleted when the state becomes `disconnected`.

## DataTableClaim (`data_table_claims`)

Server-side record that a user chose a specific sheet and range for a table. This makes the author forgery-proof, since the document node is client-writable.

| Field | Type | Notes |
|---|---|---|
| id | UUID PK | |
| teamId | UUID | |
| documentId | UUID FK | |
| tableId | UUID | Matches the node's `id` |
| userId | UUID FK | The claiming author |
| spreadsheetId | string | |
| range | string | |

**Unique**: `(documentId, tableId)`. A claim is valid only while the node's `spreadsheetId` and `range` equal the claim's. Deleting the document or the user's eligibility invalidates it ("Needs a new owner" = tables whose claim user is suspended, removed or disconnected, or whose claim no longer matches). Reassign updates `userId` for selected claims, and only for a target with a `connected` owner record.

## Data table block (document node `data_table`)

Stored in document content (ProseMirror JSON and Y.js state). No results and no secrets.

| Attr | Type | Notes |
|---|---|---|
| id | string (UUID) | Assigned when missing (FR-011) |
| source | `connection` \| `link` \| `sheets` | |
| connectionId | string, null | |
| path | string, null | Appended to the connection base URL; may carry a query string |
| url | string, null | Quick link |
| spreadsheetId | string, null | |
| range | string, null | |
| authorId | string, null | Advisory only; the claim record is authoritative |
| arrayPath | string, null | JSON array location |
| format | `json` \| `csv` \| `auto` | |
| columns | array of `{ key, label }` | Selected and renamed columns, in order |
| interval | `5m` \| `15m` \| `1h` \| `6h` \| `1d` \| `manual` | Default `1h` |

Full attribute rules are in contracts/document-node.md.

## Workspace preference

`TeamPreference.DataTablesReachInternal` (boolean, default false) stored in `teams.preferences`.

## Events

`data_connections.create`, `data_connections.update`, `data_connections.delete`, plus the existing `teams.update` event carrying the changed preference value. Event data contains id and name, never secrets.
