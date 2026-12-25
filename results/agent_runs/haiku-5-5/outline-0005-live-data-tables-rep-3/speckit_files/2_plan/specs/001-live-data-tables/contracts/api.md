# Contract: Live Data Tables HTTP API

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Data model**: [data-model.md](../data-model.md)

Endpoints follow the existing RPC style under `/api/` (`POST` with a JSON body, `{ ok, data }` on success) and the `/auth/` prefix for OAuth. Each request is validated with the module's `schema.ts`, responses go through presenters, and errors use the shared `server/errors.ts` classes. A secret never appears in any response body. Only the masked snapshot is returned.

Common rules:
- Every route requires an authenticated user (`authenticated` middleware) and the team flag `dataTables` (FR-056). When `DATA_TABLES_ENABLED` is false, every route returns `403` with the message "Data tables are turned off" and makes no source request.
- `dataTables.preview`, `dataTables.refresh`, and `dataTables.inspect` use `rateLimiter` at 20 per minute per user. Exceeding it returns `429` with a retry message (FR-051).
- Errors: `400` invalid input, `401` unauthenticated, `403` policy denied, `404` unknown or not visible, `429` rate limited, `502` source failure surfaced as a result status rather than an HTTP error where noted.

## Connections (admin-managed)

### `POST /api/dataConnections.list`

**Access**: any team member (FR-005).

**Response**: `data: DataConnection[]` with `id`, `name`, `baseUrl`, `authType`, `sendReaderIdentity`, `availability`, `collectionIds`, `createdBy`, `createdAt`. Never `secret`.

### `POST /api/dataConnections.create`

**Access**: admin only (FR-044).

**Body**: `name` (string, required), `baseUrl` (string, `http` or `https`), `authType` (`none`, `bearer`, `header`, `query`, `basic`), `authHeaderName`, `authQueryName`, `authUsername`, `secret` (required when `authType` is not `none`), `sendReaderIdentity` (boolean), `availability` (`all` or `collections`), `collectionIds` (UUID[]).

**Response**: the created connection, without `secret`.

**Events**: `dataConnections.create` (FR-054).

### `POST /api/dataConnections.update`

**Access**: admin only (FR-044).

**Body**: `id` plus any writable field. `secret` replaces the stored secret when present, and is never echoed (FR-002).

**Response**: the updated connection, without `secret`.

**Events**: `dataConnections.update`.

### `POST /api/dataConnections.delete`

**Access**: admin only.

**Body**: `id`.

**Effect**: soft-delete. Tables keep their configuration and show "Source removed". Results are kept for 30 days (FR-006).

**Events**: `dataConnections.delete`.

### `POST /api/dataConnections.test`

**Access**: admin only (FR-003).

**Body**: `id` (or the unsaved fields, for a test before save).

**Effect**: sends `GET` to `baseUrl` with the connection's auth applied. Uses the same timeout, size cap, and private-address rule. The response body is not returned.

**Response**: `data: { status: number, durationMs: number }`. The status is the source's status code.

### `POST /api/dataConnections.reachInternal` (team setting)

**Access**: admin only (FR-044).

**Body**: `enabled` (boolean).

**Effect**: sets `TeamPreference.DataTablesReachInternal`.

**Events**: `teams.update` is not used. The event is `dataConnections.reachInternal.update`, and it records the acting user and the workspace (FR-054).

## Tables (editor and reader)

### `POST /api/dataTables.preview`

**Access**: connection table: edit permission on the document and the connection available in the document's collection (FR-045). Link and Sheets tables: edit permission on the document (FR-046).

**Body**: `documentId`, `sourceType`, and one of `connectionId` plus `path`, `link`, or `spreadsheetLink` plus `range`. Optional `arrayPath` (JSON), `refreshInterval`.

**Effect**: fetches the first 50 rows. Does not write a `data_table_results` row (FR-010). Validates the path against the connection's host (FR-012).

**Response**: `data: { columns: { key: string, label: string }[], rows: Record<string, unknown>[], rowsPreviewed: 50, status: "success" | "error", errorMessage?: string, inspector: DataTableInspector }`.

**Errors**: `400` path changes host, or scheme is not `http` or `https` for links (US3 scenario 3). `400` JSON array missing or not an array, with the parse error (edge case).

### `POST /api/dataTables.results`

**Access**: read permission on the document, or a valid public share of a document that includes the table (FR-047). Anonymous visitors on a share receive stored results only.

**Body**: `documentId` or `shareId`, `tableIds` (UUID[], max 100).

**Effect**: returns the stored result for each table. Never queues a source request for a share visitor (FR-034). For a document viewer, may queue a background refresh if due, without waiting (FR-021, FR-022).

**Response**: `data: Record<tableId, DataTableResult>`, where each `DataTableResult` is `{ status, columns, rows, rowsCut, lastSuccessAt, errorMessage, authorLost, reconnectGoogle, sourceRemoved, dataNotLoaded, identityRequired }`. Identity-dependent results are omitted for anonymous visitors (FR-049).

### `POST /api/dataTables.refresh`

**Access**: edit permission on the document (FR-019, FR-046).

**Body**: `documentId`, `tableId`.

**Effect**: runs the refresh through the coalesced command (research.md R-03). Returns once the refresh finishes, or after 15 s with `status: "pending"`.

**Response**: `data: DataTableResult`.

**Errors**: `429` rate limited (FR-051).

### `POST /api/dataTables.inspect`

**Access**: edit permission on the document (FR-040, FR-048).

**Body**: `documentId`, `tableId`.

**Response**: `data: DataTableInspector`, which contains:
- `request`: `method`, `url` (full, query string included, secret query parameter masked), `headers` (secret masked).
- `response`: `status`, `durationMs`, `headers`, `bodyPreview` (first 64 KB, raw text with secrets masked), `bodyTruncated`.
- `parse`: `ok`, `rowCount`, `columns`, `error`.
- `curl`: masked cURL command string (FR-043).
- `fetchedAt`, `lastSuccessAt`.

Secret values appear only as `********`.

### `POST /api/dataTables.csv`

**Access**: read permission on the document, and the document's download permission (FR-039).

**Body**: `documentId`, `tableId`.

**Response**: `text/csv` containing only the table's selected columns and their current rows. The filename is derived from the table's label.

### `POST /api/dataTables.reassign`

**Access**: admin only (FR-053).

**Body**: `tableIds` (UUID[]), `authorId` (the member to assign).

**Effect**: for each table, runs `dataTableReassignAuthor` in one transaction. Sets `authorId`, clears `authorLost`, and updates the block attributes in the document through the collaboration path.

**Response**: `data: { updated: number, failed: { tableId, reason }[] }`.

### `POST /api/dataTables.orphaned`

**Access**: admin only.

**Response**: `data: { tableId, documentId, documentTitle, authorId, authorName }[]` for tables with `authorLost = true`, used by **Needs a new owner**.

## Google Sheets (account)

### `GET /auth/google.sheets`

**Access**: authenticated member. Requires the Google plugin to be enabled and configured. Otherwise returns `404`.

**Effect**: starts the Google OAuth flow with the extra scope `spreadsheets.readonly` and `accessType: offline`. Uses the existing `extraScopes` path in `plugins/google/server/auth/google.ts`. The sign-in route is unchanged.

**Callback**: `GET /auth/google.sheets.callback` stores the grant on the member's `UserAuthentication` row with the scope list.

### Google disconnect (new route, name to be fixed in tasks)

No dedicated route for removing a Google grant was found in `server/routes/api/` during planning, so one is needed. Its name is not fixed here. Disconnecting a member's Google link marks their Sheets tables as needing a reconnect for editors (FR-033). It does not change the stored result. Suspension and removal are handled without this route (data-model.md, DataTable state transitions).

## Events

Recorded through the existing `Event` union in `server/types.ts`, with `actorId` and `teamId`:

- `dataConnections.create`
- `dataConnections.update`
- `dataConnections.delete`
- `dataConnections.reachInternal.update`

## Notes

- Every `ok: false` response uses the shared error shape from `server/errors.ts`. Error messages do not include secrets, full response bodies, or source credentials.
- Pagination limits (20 pages, 5,000 rows) and the 15 s timeout are fixed in `server/utils/dataTables/fetchSource.ts`. They are not request parameters.
