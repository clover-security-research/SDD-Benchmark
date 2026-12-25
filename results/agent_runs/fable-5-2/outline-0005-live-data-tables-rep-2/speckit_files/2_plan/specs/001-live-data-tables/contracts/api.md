# API Contract: Live Data Tables

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

Conventions follow the existing API: RPC-style `POST /api/<resource>.<method>` with a JSON body, validated by a zod schema in `schema.ts`, authenticated by the `auth()` middleware, authorized through policies, and answered with `{ data, policies? }` from presenters. Errors use the existing error classes and response shape.

Every endpoint first checks that the feature is enabled for the workspace. When it is not, mutating endpoints answer `403 feature_disabled` and `dataTables.load` answers `disabled` per table.

"App session" means `AuthenticationType.APP`: API keys and OAuth access tokens are refused.

---

## 1. Connections: `server/routes/api/dataConnections/`

### Presented shapes

`DataConnection` (admin):

```json
{
  "id": "uuid",
  "name": "Inventory API",
  "baseUrl": "https://inventory.example.com/api/v2",
  "authType": "header",
  "authParamName": "X-Api-Key",
  "username": null,
  "hasSecret": true,
  "sendReaderIdentity": false,
  "availability": "selected",
  "collectionIds": ["uuid"],
  "createdById": "uuid",
  "createdAt": "…",
  "updatedAt": "…"
}
```

`DataConnectionSummary` (members and the picker):

```json
{
  "id": "uuid",
  "name": "Inventory API",
  "authType": "header",
  "sendReaderIdentity": false,
  "availability": "selected",
  "collectionIds": ["uuid"],
  "hiddenCollectionCount": 2,
  "createdBy": { "id": "uuid", "name": "Ana" }
}
```

- `collectionIds` in the summary contains only collections the caller can read; the rest are counted in `hiddenCollectionCount`.
- No shape contains `secret`. The summary also omits `baseUrl`, `authParamName` and `username`.

### Endpoints

| Method | Who | Body | Response | Notes |
|---|---|---|---|---|
| `dataConnections.list` | members and viewers; guests refused | `{ offset?, limit? }` | `DataConnectionSummary[]`, paginated | FR-005 |
| `dataConnections.list` with `documentId` | anyone with `update` on the document, including guests | `{ documentId }` | `DataConnectionSummary[]` available for that document's collection | The picker. Drafts without a collection get `availability: all` only. |
| `dataConnections.info` | admin | `{ id }` | `DataConnection` | |
| `dataConnections.create` | admin | `{ name, baseUrl, authType, authParamName?, username?, secret?, sendReaderIdentity?, availability, collectionIds? }` | `DataConnection` | Event `dataConnections.create`. |
| `dataConnections.update` | admin | `{ id, …any create field }` | `DataConnection` | `secret` is required when `baseUrl` or `authType` changes (FR-003). Omitting `secret` otherwise keeps the stored one. |
| `dataConnections.delete` | admin | `{ id }` | `{ success: true }` | Discards the secret (FR-009). |
| `dataConnections.test` | admin; 10 per minute | `{ id }` or the unsaved create body | `{ ok, status, statusText, durationMs, error? }` | One `GET` to the base address under the fetch contract. No body or headers are returned. |

Validation errors that must be distinguishable by the client: `secret_required`, `invalid_base_url`, `collection_not_found`.

---

## 2. Tables: `server/routes/api/dataTables/`

### `Source` (request body of `preview` only)

```json
{ "kind": "connection", "connectionId": "uuid", "path": "items?status=open", "rowsPath": "data" }
{ "kind": "link", "url": "https://example.org/report.csv", "rowsPath": "" }
{ "kind": "sheets", "spreadsheetId": "1AbC…", "range": "Stock!A1:F200" }
```

### `TableState` (response of `load`, one per requested table)

```json
{
  "id": "table uuid",
  "status": "ok",
  "columns": [{ "label": "SKU" }, { "label": "On hand" }],
  "rows": [["A-100", "42"], ["A-101", "7"]],
  "rowCount": 2,
  "truncated": false,
  "fetchedAt": "2026-12-25T10:00:00.000Z",
  "refreshing": false,
  "stale": false,
  "editor": {
    "error": { "code": "http_error", "message": "The source answered 502." },
    "missingColumns": ["price"],
    "author": { "id": "uuid", "name": "Ana" },
    "canUseMyGoogleAccount": true,
    "awaitingAuthorSince": null
  }
}
```

| Field | Rule |
|---|---|
| `status` | One of `ok`, `error`, `not_loaded`, `not_found`, `invalid`, `disabled`, `needs_setup`, `unavailable`, `refused`, `source_removed`, `needs_owner`, `reconnect`, `awaiting_author`, `personal`. |
| `columns`, `rows` | Only the chosen columns, in the block's order, as strings. Present whenever a stored result may be shown, including with `error`, `source_removed`, `needs_owner`, `reconnect` and `awaiting_author`. |
| `stale` | `true` when the last attempt failed and the rows are from an earlier fetch (FR-033). |
| `refreshing` | `true` when a fetch has been scheduled because of this call; the client should poll. |
| `editor` | Present only when the caller has `update` on the document. Never present for share requests. |

For callers without `update`, the statuses `needs_setup`, `unavailable`, `refused`, `invalid`, `reconnect`, `awaiting_author` and `needs_owner` are returned as `error` when there are no rows to show and as `ok` with `stale: true` when there are, so that readers learn nothing about the source configuration.

### Endpoints

| Method | Who | Body | Response | Notes |
|---|---|---|---|---|
| `dataTables.load` | `read` on the document; 100 per minute | `{ documentId, tableIds: uuid[] (1–50) }` | `TableState[]` | Never fetches inline. Schedules a refresh for stale or missing results. Updates `lastViewedAt`. |
| `dataTables.load` (share) | anyone; 100 per minute | `{ shareId, documentId, tableIds }` | `TableState[]` reduced to `id`, `status` (`ok` \| `not_loaded` \| `personal` \| `error` \| `disabled`), `columns`, `rows`, `rowCount`, `truncated`, `fetchedAt` | Share and document resolved with `loadPublicShare`. Never schedules anything. `auth({ optional: true })`. |
| `dataTables.preview` | `update` on the document; 20 per minute | `{ documentId, source: Source }` | `{ columns: string[], rows: string[][] (≤ 50), rowsPathCandidates: string[], truncated, inspection, error? }` | Fetches inline, first page only. Connection sources are checked for availability in the document's collection. Sheets sources use the caller's Google account. Stores nothing. |
| `dataTables.refresh` | `update` on the document; 20 per minute | `{ documentId, tableId }` | `TableState` with `refreshing: true` | Schedules a forced refresh. Per-reader connections refresh the caller's own rows. |
| `dataTables.inspect` | `update` on the document | `{ documentId, tableId }` | `{ inspection, curl }` | 404 when there is no record. Per-reader connections return the caller's own record. |
| `dataTables.publish` | `update` on the document; app session | `{ documentId, tableId, spreadsheetId, range }` | `{ authorId }` (always the caller) | Requires a linked Google account. Creates the caller's publication. Event `dataTables.change_author` when the effective author changes. |
| `dataTables.needsOwner` | admin | `{ offset?, limit? }` | `{ id, documentId?, documentTitle?, tableId, previousAuthor, spreadsheetId, range, needsOwnerSince, requestedOwner? }[]` | `documentId` and `documentTitle` only when the admin can read the document. |
| `dataTables.takeOver` | admin; app session | `{ ids: uuid[] (1–100) }` | `{ updated: number }` | Requires the admin's linked Google account. Event `dataTables.take_over` per table. |
| `dataTables.requestOwner` | admin | `{ ids: uuid[] (1–100), userId }` | `{ updated: number }` | `userId` must be an active, non-guest member of the workspace. Reads nothing. Event `dataTables.request_owner`. |
| `dataTables.ownerRequests` | any member | `{}` | Requests addressed to the caller | |
| `dataTables.acceptOwner` | the requested member; app session | `{ ids: uuid[] }` | `{ updated: number }` | Requires the caller's linked Google account. Event `dataTables.accept_owner`. |
| `dataTables.declineOwner` | the requested member | `{ ids: uuid[] }` | `{ updated: number }` | Clears the request. |

`documentId` accepts a UUID or URL slug like other document endpoints; after loading, the document's `id` is used for every query and write.

### Authorization invariants (each needs a test)

1. `load`, `refresh` and `inspect` read the table's configuration from the document's persisted content and from nowhere else.
2. A table not present in the named document answers `not_found`, whatever else the caller can read.
3. A share request for a document outside the share's tree answers `403`/`404` exactly as `documents.info` does.
4. No response to a caller without `update` contains: an address, path, connection id, spreadsheet id, range, author, unchosen column, error message or inspection.
5. A per-reader result is returned only to the reader whose id is in its key.
6. `publish`, `takeOver` and `acceptOwner` create publications for `ctx.auth.user` only.
7. No endpoint accepts a result id or a binding id from a non-admin.

---

## 3. Google account link: `plugins/google/server/api/`

| Route | Who | Behavior |
|---|---|---|
| Client-built authorization URL | member, app session | `accounts.google.com/o/oauth2/v2/auth` with `scope=https://www.googleapis.com/auth/spreadsheets.readonly`, `access_type=offline`, `prompt=consent`, and a state carrying the workspace id and a nonce also set as a cookie. |
| `GET /api/google.sheets.callback` | member, app session | Verifies the state nonce, exchanges the code, stores an `Integration` (`linkedAccount`, `google-sheets`) and `IntegrationAuthentication` for the caller, and redirects to Settings → Integrations → Google Sheets. Uses `apexAuthRedirect` for workspace subdomains. |
| `integrations.delete` (existing) | the owning member | An uninstall hook revokes the token with Google (best effort), revokes the member's publications and stamps their bindings and results. |

Offered only when `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` are set. No token is ever returned to a client.

---

## 4. Changes to existing contracts

| Contract | Change |
|---|---|
| Team (`auth.info`, `teams.update`) | New read-only `dataTablesEnabled`. New preference `dataTablesInternalAccess` (boolean), accepted by `teams.update` from admins when not cloud hosted. |
| Document payloads for signed-in people | `data` may contain `data_table` nodes with full attributes (FR-048). |
| Public document payloads (`documents.info` with `shareId`, `shares.info`, server-rendered share pages) | `data_table` nodes carry `{ id }` only; `text` is derived from the same reduced content (FR-046). |
| `documents.export`, export tasks | HTML and Markdown contain a static table per data table (FR-047). JSON is unchanged. |
| Cron (`/api/cron.:period`) | New period `5min`. |
