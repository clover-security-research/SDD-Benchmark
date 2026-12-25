# API Contract: Live Data Tables

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Data model**: [data-model.md](../data-model.md)

Outline's API uses `POST /api/<resource>.<action>` with a JSON body, which is the convention used by existing endpoints such as `shares.info`. All endpoints require an authenticated session or API key. All responses use the standard error shape of the server (`ok: false`, `error`, `message`). Presenters remove secret fields (FR-002).

Each endpoint lists the policy check that applies. Validation is done with the existing schema middleware in `schema.ts` files.

## Connections (admin-managed)

### `dataConnections.list`

Lists connections in the caller's workspace (FR-005).

- **Auth**: any member
- **Request**: `{ "limit"?: number, "offset"?: number }`
- **Response**: `{ "data": DataConnection[], "pagination": {...} }`
- **Presenter fields**: `id`, `name`, `type`, `baseUrl`, `authType`, `sendReaderIdentity`, `collectionIds`, `createdBy` (name and ID), `createdAt`. No secret field, and no `secretSet` boolean beyond presence.
- **Filtering**: connections in collections the caller cannot access are shown only as names and types, consistent with FR-005.

### `dataConnections.info`

- **Auth**: admin for full settings. Members receive the list projection only.
- **Request**: `{ "id": uuid }`
- **Response**: `{ "data": DataConnection }` (no secret)

### `dataConnections.create`

Creates a connection (FR-001, FR-002). Audited (FR-046).

- **Auth**: admin (policy `create`)
- **Request**:
  ```json
  {
    "name": "Inventory API",
    "baseUrl": "https://inventory.example.com/api",
    "authType": "bearer",
    "authParam": null,
    "secret": "<write-only>",
    "sendReaderIdentity": false,
    "collectionIds": null
  }
  ```
- **Validation**: `baseUrl` must be an absolute `http` or `https` URL with a hostname. `secret` is required unless `authType` is `none`. `authParam` is required for `apiKeyHeader`, `apiKeyQuery` and `basic`.
- **Response**: `{ "data": DataConnection }` (no secret)
- **Errors**: `400` for validation failures with a message that names the field. `403` for non-admins.

### `dataConnections.update`

Updates non-secret fields (FR-002). Audited.

- **Auth**: admin (policy `update`)
- **Request**: `{ "id": uuid, "name"?, "baseUrl"?, "authType"?, "authParam"?, "sendReaderIdentity"?, "collectionIds"? }`
- **Response**: `{ "data": DataConnection }`
- **Note**: Changing `baseUrl` or `authType` does not change any table configuration. Existing tables use the new settings on their next fetch.

### `dataConnections.rotateSecret`

Replaces the secret without reading it (FR-002). Audited with no secret value in the event.

- **Auth**: admin (policy `update`)
- **Request**: `{ "id": uuid, "secret": "<write-only>" }`
- **Response**: `{ "data": { "id": uuid, "secretSet": true } }`

### `dataConnections.delete`

Soft-deletes a connection (FR-006). Audited. Tables keep their last results for 30 days.

- **Auth**: admin (policy `delete`)
- **Request**: `{ "id": uuid }`
- **Response**: `{ "success": true }`

### `dataConnections.test`

Sends one `GET` to the base URL with the saved or entered sign-in and returns the status and timing only (FR-003, spec Assumptions).

- **Auth**: admin (policy `update`)
- **Request**: `{ "id"?: uuid, "baseUrl", "authType", "authParam"?, "secret"? }`. If `id` is set and `secret` is omitted, the saved secret is used server-side and never returned.
- **Response**: `{ "data": { "status": number, "durationMs": number, "reachInternalBlocked": boolean } }`
- **Rate limit**: `rateLimiter` with the 20-per-minute strategy (FR-050).

## Data tables (members and readers)

### `dataTables.preview`

Fetches up to 50 preview rows for an uncommitted configuration (FR-012, US1-2, US3-1). The same call returns the inspector record for the uncommitted request (FR-042).

- **Auth**: editor of the document (policy `update` on the document). Readers receive `403`.
- **Request**:
  ```json
  {
    "documentId": "uuid",
    "sourceType": "connection | link | spreadsheet",
    "connectionId"?: "uuid",
    "path"?: "string",
    "linkUrl"?: "string",
    "spreadsheetId"?: "string",
    "range"?: "string",
    "authorId"?: "uuid",
    "arrayPath"?: "string"
  }
  ```
- **Response**:
  ```json
  {
    "data": {
      "columns": ["id", "name", "status"],
      "rows": [{ "id": 1, "name": "Widget", "status": "in stock" }],
      "totalRows": 240,
      "rowsTruncated": false,
      "candidateArrays": ["items", "archived"],
      "inspector": { "request": {}, "response": {}, "timing": {}, "bodyPreview": "string (up to 64 KB)" }
    }
  }
  ```
- **Behavior**: For JSON, `candidateArrays` lists the top-level array paths found, so the editor can choose one (FR-012). For CSV, the first row is the header (FR-012).
- **Errors**: `422` with `reason` (`redirect_limit`, `timeout`, `too_large`, `parse_error`, `private_address`, `non_web_scheme`, `auth_failed`, `not_found`, `source_error`). Each reason has a message naming what to check next (FR-053).
- **Rate limit**: 20 per minute per user (FR-050).
- **Feature gate**: refused with `403` when the instance switch is off or the team is not on the design-partner allowlist (research.md D-08).

### `dataTables.results`

Returns the cached result for each table on a document. Never blocks on a source request (FR-019).

- **Auth**: anyone who can read the document, including viewers and guests (FR-032, FR-043).
- **Request**: `{ "documentId": uuid, "tables": [{ "blockId": string, "sourceKey": string, "readerKey"?: string }] }`. The client computes `sourceKey` with the same function the server uses, or sends the table configuration and the server computes it. Implementation picks one and documents it in tasks.md.
- **Response**:
  ```json
  {
    "data": [
      {
        "blockId": "b1",
        "status": "success | error | not_loaded | source_removed | reconnect_google | disabled",
        "rows": [],
        "columns": [],
        "rowsTruncated": false,
        "fetchedAt": "ISO-8601 | null",
        "lastSuccessAt": "ISO-8601 | null",
        "errorMessage": "string | null"
      }
    ]
  }
  ```
- **Behavior**:
  - If a result exists, it is returned immediately (FR-019).
  - If the result is older than its interval, the stale rows are returned and a background refresh is enqueued (FR-020). The response never waits for the source.
  - If no result exists on a logged-in page, the response is `not_loaded` and the client shows a loading state. The client then calls `dataTables.refresh` once (US2 edge case: reader sees loading, then the first result).
  - Records a "viewed" score in Redis (research.md D-07).
- **Status mapping**: `source_removed` when the connection is soft-deleted. `reconnect_google` when the author's Google account is revoked (FR-029). `disabled` when the instance switch is off (FR-049).

### `dataTables.refresh`

Refreshes one table's source identity on demand (FR-016, US2-3).

- **Auth**: editor of the document (policy `update`). Readers receive `403` (US2-4, FR-016).
- **Request**: the same table configuration as `dataTables.preview`, plus `documentId` and `blockId`.
- **Response**: `{ "data": DataTableResult-shaped object }` including `fetchedAt` and `lastSuccessAt`.
- **Behavior**: coalesced by source identity and the 60-second burst guard (research.md D-06). Concurrent calls for the same identity wait for one request (spec edge case "two editors refresh at the same moment").
- **Rate limit**: 20 per minute per user (FR-050).

### `dataTables.inspect`

Returns the stored, redacted inspector record for a committed table (FR-039, FR-040).

- **Auth**: editor of the document (policy `update`). Readers receive `403` (US5-5).
- **Request**: `{ "documentId": uuid, "blockId": string }`
- **Response**: `{ "data": { "request": { "method", "url", "headers" }, "response": { "status", "headers" }, "timing": { "durationMs" }, "bodyPreview": "string (up to 64 KB)", "parse": { "ok": boolean, "reason"? } } }`
- **Redaction**: credential values never appear. The credential is represented as a placeholder such as `{header:Authorization}` or `{query:api_key}` (FR-040).

### `dataTables.csv`

Returns the CSV of configured columns for download (FR-038).

- **Auth**: anyone who can download the document (existing download permission). Viewers without download get `403`.
- **Response**: `text/csv` with only the configured columns, in configured order (spec Assumptions, open question 3).

## Google Sheets

### `googleSheets.connect`

Starts the Google OAuth flow for read-only spreadsheet access (FR-025). Reuses the Google client from `plugins/google`.

- **Auth**: any member
- **Request**: none (redirect), or `{ "returnPath": string }`
- **Response**: redirect URL to Google with scope `https://www.googleapis.com/auth/spreadsheets.readonly`

### `googleSheets.disconnect`

Revokes and deletes the member's stored Google token (FR-029, FR-045).

- **Auth**: the member themselves
- **Request**: `{}`
- **Response**: `{ "success": true }`

### `googleSheets.status`

- **Auth**: the member themselves
- **Response**: `{ "data": { "connected": boolean, "scopes": string[] } }`

### Author change

"Use my Google account" is an editor action on the table, performed in the client. It sets `authorId` in the node attributes to the caller and requires the caller to have a connected account (FR-028). It is not a separate endpoint.

## Background and operator endpoints

### `POST /api/cron.:period` (existing)

Runs `RefreshDataTablesTask` (period `5m`) and `CleanupDataTableResultsTask` (period `day`) through the existing cron route, protected by `UTILS_SECRET`. No new route is added.

## Shares and exports (no new endpoints)

- Public share responses include cached results for each table through the share presenter (FR-033). They never trigger a fetch (FR-034).
- HTML, Markdown and PDF exports are produced by the existing export tasks (research.md D-09, D-13).
- JSON export keeps `dataTable` configuration only (FR-036).

## Rate limits and feature gating (summary)

| Endpoint group | Limit | Gate |
|----------------|-------|------|
| `dataTables.preview`, `dataTables.refresh`, `dataConnections.test` | 20 per minute per user | Feature gate |
| `dataTables.results` | Standard API limit | Feature gate (returns `disabled` status when off) |
| `dataConnections.*` | Standard API limit | Feature gate for create and update |
