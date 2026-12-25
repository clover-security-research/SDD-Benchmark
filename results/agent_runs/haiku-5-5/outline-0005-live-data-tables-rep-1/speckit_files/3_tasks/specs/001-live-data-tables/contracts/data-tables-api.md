# Contract: Live Data Tables API

**Feature**: `001-live-data-tables` | **Date**: 2026-12-24 | **Plan**: [../plan.md](../plan.md)

This project exposes an RPC-style REST API under `/api/` (AGENTS.md). These are the endpoints the feature adds. Each route thins down to a command or model method, validates input with the validation middleware and schemas, returns a presenter output, and uses the rate limiter where listed. Errors use the repository's standard error responses.

Conventions for every endpoint below:

- Authentication is required, except where a share context is noted.
- Every response omits secret values, reader identity of other users, and row data the caller is not allowed to see.
- Secret values never appear in any response, error message, or log (SC-008).

## Connections (admins and members)

### `POST /api/dataConnections.list`

- **Auth**: any team member.
- **Response**: `{ data: DataConnectionSummary[] }`, where each summary has `id`, `name`, `authType`, `createdBy` (name), `allCollections`, and `collectionIds`. No `baseUrl` credentials, no `secret` (FR-005).
- **Policy**: `read` on the team.

### `POST /api/dataConnections.info`

- **Auth**: admin.
- **Request**: `{ id: uuid }`.
- **Response**: the summary plus `baseUrl`, `authKeyName`, `sendReaderIdentity`, and `hasSecret: boolean`. Never the secret (FR-002, spec scenario 2).
- **Errors**: 403 for non-admins (FR-005).

### `POST /api/dataConnections.create`

- **Auth**: admin. Rate limited (`defaultRateLimiter`).
- **Request**: `{ name, baseUrl, authType, authKeyName?, secret?, sendReaderIdentity?, allCollections, collectionIds? }`.
- **Validation**: `baseUrl` uses `http` or `https` (error names the allowed schemes). `secret` is required when `authType` is not `none`. `collectionIds` is required when `allCollections` is false.
- **Response**: the summary (no secret).
- **Audit**: `dataConnections.create` event (FR-049).

### `POST /api/dataConnections.update`

- **Auth**: admin.
- **Request**: as create, plus `id`. An omitted or empty `secret` keeps the stored value; a non-empty `secret` replaces it without returning the old one (FR-002).
- **Audit**: `dataConnections.update`.

### `POST /api/dataConnections.delete`

- **Auth**: admin.
- **Request**: `{ id }`. Soft-deletes the connection. Tables referencing it show "Source removed" (FR-006).
- **Audit**: `dataConnections.delete`.

### `POST /api/dataConnections.test`

- **Auth**: admin. Rate limited.
- **Request**: `{ baseUrl, authType, authKeyName?, secret?, id? }`. When `id` is given and `secret` is omitted, the stored secret is used for the test; the secret is never returned.
- **Behaviour**: sends one request to the base address and saves nothing (FR-003).
- **Response**: `{ status: number | null, reachable: boolean, durationMs, message? }`.

## Workspace setting

### `POST /api/team.update` (existing) with `dataTablesReachInternal`

- **Auth**: admin.
- **Behaviour**: changing `dataTablesReachInternal` is admin-only (FR-043) and records `team.dataTablesReachInternal` in the activity log (FR-049).
- **Default**: `true` for self-hosted, `false` for cloud (FR-043).

## Google Sheets connection (members)

### `GET /auth/google/sheets`

- **Auth**: member.
- **Behaviour**: starts the incremental OAuth flow with `spreadsheets.readonly` (research decision 9). Redirects to Google.

### `GET /auth/google/sheets/callback`

- **Behaviour**: stores the tokens encrypted for the signed-in member, then redirects to Settings → Integrations → Google Sheets.

### `POST /api/integrations.googleSheets.disconnect`

- **Auth**: member (own connection only).
- **Behaviour**: removes the member's Sheets token (FR-026).

## Data tables (editors)

### `POST /api/dataTables.preview`

- **Auth**: editor of the document or, when there is no document yet, a member who can insert into the collection. Rate limited: `TwentyPerMinute` per user (FR-017).
- **Request**: the block attributes (`sourceType`, `connectionId`, `path`, `url`, `spreadsheetId`, `range`, `selector`) and optional `documentId` (used to check collection availability for connections).
- **Behaviour**: fetches the source once with the same rules as refresh, parses it, and returns the first 50 rows. Does not store a result unless the request matches an existing cache key. Does not save the connection.
- **Response**: `{ columns: string[], rows: Record<string, string>[] (max 50), totalRows, truncated, status, durationMs, sizeBytes, inspect: InspectRecord }`.
- **Errors**:
  - 400 when `sourceType` is `link` and the URL is not `http` or `https` (US3 scenario 2).
  - 403 when a connection is not available in the document's collection.
  - 422 with message "not reachable from this workspace; an admin can change Reach internal services" for private addresses when the setting is off (FR-045).
  - 422 with a parse message when the response is HTML, broken JSON, or CSV without a header (edge case).
  - 429 with a retry message when the rate limit is exceeded.

### `POST /api/dataTables.result`

- **Auth**: any user who can read the document.
- **Request**: `{ documentId, blockId }`.
- **Behaviour**: returns the stored result for the block's cache key, never waits for the source (FR-020). Updates `lastViewedAt` (throttled). If the result is older than the interval, enqueues one background refresh (FR-020, FR-021).
- **Response**: result view (data-model §5): `state`, `ageMinutes`, `columns`, `rows` (only configured columns, labelled), `notice`, `inspectAvailable`.
- **Errors**: 403 when the document is not readable. Returns `state: "turned_off"` when `DATA_TABLES_ENABLED` is off, not an HTTP error (FR-051).

### `POST /api/dataTables.refresh`

- **Auth**: editor of the document. Rate limited (`TwentyPerMinute`, FR-017).
- **Request**: `{ documentId, blockId }`.
- **Behaviour**: fetches now, using the single-flight lock for the cache key. If a refresh for the same key is already running, waits for it and returns its outcome (FR-021).
- **Response**: result view, or an error result that keeps the last good rows (FR-023).

### `POST /api/dataTables.inspect`

- **Auth**: editor of the document. Visitors and shared-page visitors get 403 (FR-040).
- **Request**: `{ documentId, blockId }` or `{ preview: PreviewRequest }` for the insert dialog (FR-039).
- **Response**: `InspectRecord`:
  - `method`, `url` (credentials masked, including query keys), `headers` (header names with masked values; the bearer token and API key values replaced by a mask), `status`, `durationMs`, `responseHeaders`, `bodyPreview` (first 64 KB of the raw body), `parse` (`{ ok: boolean, message?: string, rowCount?: number }`), `fetchedAt`.
- **Masking**: every credential value is replaced with a fixed mask (FR-038).

### `POST /api/dataTables.curl`

- **Auth**: editor of the document.
- **Request**: `{ documentId, blockId }`.
- **Response**: `{ curl: string }`. The command is built from the masked `InspectRecord`, and each credential is a marked placeholder such as `<DATA_CONNECTION_SECRET>` (FR-038, spec US4 scenario 2).

### `POST /api/dataTables.download`

- **Auth**: a user who can read the document and who passes the document's existing download permission check (FR-019, FR-042).
- **Request**: `{ documentId, blockId }`.
- **Response**: `text/csv`, with the configured columns only and the renamed headers. No other fields are included (FR-019).
- **Errors**: 403 when the download permission is not granted for the role.

### `POST /api/dataTables.takeOwnership`

- **Auth**: editor of the document, with a connected Google account (FR-029).
- **Request**: `{ documentId, blockId }`.
- **Behaviour**: sets the block's `authorId` to the caller. Changing the author is recorded in the activity log.
- **Errors**: 422 with a "Reconnect Google" message when the caller has no connected account.

### `POST /api/dataTables.reassignOwner` (admin)

- **Auth**: admin.
- **Request**: `{ documentIds: uuid[], newAuthorId }`. Applies to several "Needs a new owner" Sheets tables in one action (FR-047).
- **Validation**: the new author must be an active member with a connected Google account (FR-047).

## Shares (visitors, no authentication)

Shared pages do not call these endpoints. Results are added to the `shares.info` response by the share loader, using the resolver. The visitor's view then reads the inlined data.

### `POST /api/shares.info` (existing), additional field

- **Behaviour**: includes a `dataTableResults` map keyed by block id, containing the result view (no inspect data, no reader-specific rows). Reader-identity tables return `state: "not_available_on_shares"` (FR-033). Tables with no stored result return `state: "not_loaded"` (FR-032). Visiting a share never contacts a source (FR-032).
- **Rate limit**: the share endpoint already carries a rate limit from the recent change to `shares.info`.

## Exports (existing endpoints, changed output)

The HTML, Markdown, and PDF export tasks and the public share renderers call the resolver before serialization. Each data table becomes a static table of its stored rows, or a "Data not loaded yet" paragraph (FR-034). Reader-identity tables become "Not available in exports". No source is contacted (FR-034).

The JSON export keeps block attributes unchanged, so imported documents reload live results (FR-035).

## Background jobs (no HTTP)

| Task | Interval | Behaviour |
|------|----------|-----------|
| `DataTableScheduleTask` | Every 5 minutes | Selects results whose interval has passed, and results viewed in the last 7 days (FR-022). Enqueues `DataTableRefreshTask` for each, deduplicated by cache key. |
| `DataTableRefreshTask` | On demand | Acquires the cache-key lock, fetches, parses, stores the outcome, releases the lock. Non-fatal on queue failure (AGENTS.md). |
| `DataTableResultCleanupTask` | Daily | Removes results for connections deleted more than 30 days ago (FR-006) and unused results older than 30 days. |

## Error and status summary

| Status | Meaning |
|--------|---------|
| 400 | Invalid input (scheme, missing fields). |
| 403 | Not allowed (not admin, not editor, viewer, shared visitor). |
| 404 | Document, block, or connection not found in this workspace. |
| 422 | Source-level problem: unreachable, private address with setting off, parse error, scope unavailable. |
| 429 | Rate limit exceeded. |
| 503 | Feature turned off by operator (use only where an error is needed; reads return `state: "turned_off"` instead). |
