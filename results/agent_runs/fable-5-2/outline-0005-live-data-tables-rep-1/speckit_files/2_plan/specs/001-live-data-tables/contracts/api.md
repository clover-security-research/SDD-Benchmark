# API Contract: Live Data Tables

RPC endpoints under `/api/`, `POST` with a JSON body unless stated, following the repository's conventions: `auth()` middleware, zod schemas through `validate()`, policies through `authorize()`, presenters for every response, `{ data, policies?, pagination? }` envelopes and the standard error shapes from `server/errors.ts`.

**Applies to every endpoint**

- When `DATA_TABLES_ENABLED` is false or the workspace preference is off, connection, settings and Google endpoints return `404 not_found`; `dataTables.load` returns every table with state `disabled`; nothing is fetched (FR-049).
- Permissions are evaluated on every call against the caller's current state (FR-050).
- No response, error message or event ever contains a connection secret or a Google token (FR-002).
- Ids taken from a slug-accepting `documentId` are replaced by the loaded document's `id` before any query or write.

## Connections

### `dataConnections.list`

Auth: any signed-in member (not guest). Paginated.

Response item (`presentDataConnection`, list form):

```json
{
  "id": "uuid",
  "name": "Inventory API",
  "authType": "bearer",
  "sendReaderIdentity": false,
  "allCollections": false,
  "collectionIds": ["uuid"],
  "createdById": "uuid",
  "createdAt": "ISO-8601"
}
```

`collectionIds` contains only collections the caller can read (FR-004). `baseUrl`, `authParamName`, `username` are present only for admins. `secret` is never present; admins get `hasSecret: boolean`.

### `dataConnections.available`

Auth: signed in. Body: `{ documentId }`. Requires `update` on the document. Returns the connections available in that document's collection (`id`, `name`, `authType`, `sendReaderIdentity`) for the `/data` picker, including for guests who can edit the document.

### `dataConnections.info`

Auth: admin. Body: `{ id }`. Admin form of the item above.

### `dataConnections.create` / `dataConnections.update`

Auth: admin, `AuthenticationType.APP` or `API`. Transactional. Audit event.

Body:

```json
{
  "id": "uuid (update only)",
  "name": "string 1..100",
  "baseUrl": "http(s) URL",
  "authType": "none | bearer | header | query | basic",
  "authParamName": "string (header, query)",
  "username": "string (basic)",
  "secret": "string (write-only; optional on update)",
  "sendReaderIdentity": false,
  "allCollections": true,
  "collectionIds": ["uuid"]
}
```

Errors: `400 validation_error` for an invalid address or scheme, a missing secret, collections outside the workspace, or a host change on update without a new `secret` (message: "Enter the secret again to change the host."). The response includes `warnings: ["insecure_transport"]` when `http` is combined with a sign-in method.

### `dataConnections.delete`

Auth: admin. Body: `{ id }`. Soft-deletes under a `NO_KEY_UPDATE` row lock, erases the secret, schedules result purge in 30 days, audit event. Response `{ success: true }`.

### `dataConnections.test`

Auth: admin. Rate limit 25 per minute. Body: either `{ id }` (optionally with unsaved field changes; the stored secret is used only when the host is unchanged) or the full create body. Sends one `GET` to the base address under the same network policy as a table load.

Response: `{ data: { ok: boolean, status: 200, durationMs: 123, errorCode?: "blocked_address" } }`. No response body is returned.

## Workspace data settings

### `dataSettings.info`

Auth: admin. Response: `{ data: { internalServices: boolean, internalServicesAvailable: boolean, googleSheetsAvailable: boolean } }`. `internalServicesAvailable` is false on cloud.

### `dataSettings.update`

Auth: admin, `AuthenticationType.APP`. Body: `{ internalServices: boolean }`. Returns `400` on cloud. Writes audit event `dataSettings.update` with the old and new value (FR-036, FR-051).

## Tables

### `dataTables.load`

Auth: optional. Body:

```json
{ "documentId": "uuid or slug", "shareId": "uuid (visitors)", "tableIds": ["uuid"] }
```

- Signed in without `shareId`: requires `read` on the document.
- With `shareId`: the share must be valid and include the document (`loadPublicShare`); otherwise `404` (FR-041). A signed-in caller who can also read the document is treated as a reader, as in `documents.info`.
- The configuration of each table is read from the persisted document, never from the request. `tableIds` not found in the document return state `pending`.

Response:

```json
{
  "data": [
    {
      "tableId": "uuid",
      "state": "ok | error | pending | not_loaded | unavailable | source_removed | needs_account | personalised | disabled",
      "columns": [{ "key": "sku", "label": "SKU" }],
      "rows": [["A-1", "12"]],
      "updatedAt": "ISO-8601 or null",
      "truncated": false,
      "refreshing": false,
      "editor": {
        "errorCode": "http_status",
        "errorMessage": "The source responded with status 502.",
        "availableColumns": ["sku", "qty", "cost"],
        "reason": "connection_not_available_in_collection | reconnect_google | …"
      }
    }
  ]
}
```

Rules:

- `columns` and `rows` contain only the block's selected columns, for every caller (FR-019). All values are strings.
- `editor` is present only when the caller has `update` on the document; never for share visitors (FR-040, User Story 6 scenario 3).
- `unavailable`, `needs_account`, `personalised` (visitor or export context), `disabled` and `pending` never carry rows. `source_removed` carries the last result until purge, only where the connection was available. `error` carries the last good rows when there are any.
- A request with `shareId` never causes a source request; without a stored result the state is `not_loaded` (FR-039).
- `refreshing: true` tells the client to ask again after a backoff.

### `dataTables.preview`

Auth: signed in; requires `update` on the document. Shared limiter 20 per minute per user with `dataTables.refresh` (`429` beyond it). Body: `{ documentId, tableId, config }` where `config` is the node's source attributes ([editor-node.md](./editor-node.md)).

- Connection: must be available in the document's collection, else `403`.
- Sheets: read with the caller's own Google account only (FR-025); `400 google_not_connected` when there is none.
- Nothing is stored for other users.

Response: `{ data: { columns: ["…"], rows: [[…]] (max 50), lists: ["data.items", "meta.pages"] (JSON candidates for rowsPath), contentType: "json | csv", truncated, inspector } }` with `inspector` as in `dataTables.inspect`.

### `dataTables.refresh`

Auth: signed in; requires `update` on the document. Shared limiter as above. Body: `{ documentId, tableId }`. Fetches under the per-key lock regardless of freshness and returns the same item as `dataTables.load`.

### `dataTables.inspect`

Auth: signed in; requires `update` on the document. Body: `{ documentId, tableId }`.

Response:

```json
{
  "data": {
    "request": { "method": "GET", "url": "https://api.example.com/stock?key=$OUTLINE_API_KEY", "headers": { "Authorization": "Bearer $OUTLINE_TOKEN" } },
    "response": { "status": 200, "durationMs": 180, "headers": { "content-type": "application/json" }, "body": "first 64 KB", "bodyTruncated": false },
    "parse": { "contentType": "json", "rowsPath": "items", "rowCount": 120, "pages": 2, "truncated": false, "errorCode": null },
    "curl": "curl -H 'Authorization: Bearer $OUTLINE_TOKEN' 'https://…'"
  }
}
```

Credentials appear only as named placeholders; `Set-Cookie` values are removed; the record is stored already masked (FR-045). For reader-identity connections the record is the caller's own (FR-046). `404` when the caller has no stored attempt.

## Google Sheets

### `GET /api/googleSheets.connect` and `GET /api/googleSheets.callback`

Browser redirects. `connect` requires a signed-in session and starts the consent flow with scope `spreadsheets.readonly`, a state nonce cookie and offline access. `callback` verifies the nonce, stores the tokens encrypted for the signed-in user and redirects to Settings → Integrations → Google Sheets. Errors redirect with an `error` query parameter.

### `googleSheets.info`

Auth: signed in, `AuthenticationType.APP`. Response: `{ data: { connected: boolean, email?: string } }`.

### `googleSheets.disconnect`

Auth: signed in, `AuthenticationType.APP`. Revokes the token at Google, deletes the link, ends the caller's approvals (reason `disconnect`).

### `dataTables.approveSheet`

Auth: signed in, `AuthenticationType.APP` only. Requires `update` on the document. Body: `{ documentId, tableId, spreadsheetId, range }`.

Reads the sheet and range with the caller's own Google account; only on success creates the approval for the caller, ends any previous approval for that table, records `dataTables.author_change`, and stores the result. Used for first insert, changing sheet or range, **Use my Google account** and takeover (FR-021, FR-024, FR-048).

Errors: `400 google_not_connected`, `400 google_denied` (the caller's account cannot read it), `403` without edit rights.

### `dataSheetApprovals.list`

Auth: signed in, `AuthenticationType.APP`. Returns the caller's active approvals with `documentId`, document title (only when the caller can still read the document), `tableId`, `spreadsheetId`, `range`, `createdAt` (FR-022).

### `dataSheetApprovals.revoke`

Auth: signed in, `AuthenticationType.APP`. Body: `{ id }`. Only the approving user. Reason `stopped`.

### `dataSheetApprovals.orphaned`

Auth: admin. Paginated list for **Needs a new owner**: `documentId`, document title, `tableId`, previous author, `revokedAt`, `revokedReason`, `purgeAt`.

### `dataSheetApprovals.requestTakeover`

Auth: admin. Body: `{ approvalIds: ["uuid"], userId }`. Sends the member a notification linking to the affected documents. Does not change any approval; the member must take over with `dataTables.approveSheet`.

## Changes to existing endpoints

- `documents.info`, `documents.list` and every other response produced by `presentDocument` with `isPublic: true`: each `data_table` node is reduced to `{ "type": "data_table", "attrs": { "id": "uuid" } }` in `data`, and the Markdown `text` contains a neutral placeholder (FR-040).
- `documents.export` and export file operations for HTML, Markdown and PDF: data tables appear as static tables of the latest stored result; JSON export is unchanged and carries the configuration (FR-042).
- `teams.update`: unchanged; it does not accept the two new preferences.
- Signed-in document reads and writes carry `data_table` nodes like any other node (FR-043).

## Outbound request contract (to sources)

- Method `GET` only. Headers: `User-Agent` (Outline), `Accept: application/json, text/csv;q=0.9, */*;q=0.1`, the connection's sign-in header when on the connection's own host, and `X-Outline-User-Email` / `X-Outline-User-Id` when the connection sends reader identity and the hop is on the connection's own host.
- 15 second timeout per request, at most 5 redirects per page, 20 pages, 10 MB and 5,000 rows in total.
- Pagination: `Link` header with `rel="next"`, or a top-level `next` string in a JSON body.
