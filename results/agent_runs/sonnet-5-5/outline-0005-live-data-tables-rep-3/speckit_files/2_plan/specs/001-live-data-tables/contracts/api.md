# Contract: RPC API

All endpoints are `POST /api/<resource>.<method>` with JSON bodies, validated by zod schemas, authenticated, and CSRF protected like existing routes. Errors use the standard error shape from `server/errors.ts`. All return `403` with a clear message when the instance has `DATA_TABLES_ENABLED=false`.

## dataConnections

| Endpoint | Who | Body | Response |
|---|---|---|---|
| `dataConnections.list` | Any member | pagination | `data`: array of `{ id, name, authType, sendReaderIdentity, allCollections, collectionIds, createdBy: {id,name}, createdAt }`. No `baseUrl`, no secret. |
| `dataConnections.info` | Admin | `{ id }` | List fields plus `baseUrl`, `authName`, `hasSecret: boolean`. Never the secret. |
| `dataConnections.create` | Admin | `{ name, baseUrl, authType, authName?, secret?, sendReaderIdentity?, allCollections, collectionIds? }` | connection |
| `dataConnections.update` | Admin | `{ id, ...fields }` (`secret` omitted keeps it) | connection |
| `dataConnections.delete` | Admin | `{ id }` | `{ success: true }`; tables become "Source removed" |
| `dataConnections.test` | Admin | `{ id }` or unsaved `{ baseUrl, authType, authName?, secret? }` | `{ status, ok, durationMs, message? }`. GET to the base address. Never echoes headers or secrets. Rate limited. |

Availability filtering for insert: `dataConnections.list` accepts an optional `documentId` and then returns only connections available in that document's collection.

## dataTables

| Endpoint | Who | Body | Response |
|---|---|---|---|
| `dataTables.preview` | Document editors | `{ documentId, source, connectionId?, path?, url?, spreadsheetId?, range?, arrayPath? }` | `{ columns, rows (up to 50), arrayCandidates?, truncated, inspection }`. Validates the connection (same team, exists, available in the document's collection). Rate limit 20/min/user, shared with refresh. |
| `dataTables.results` | Readers of the document, or share visitors | `{ documentId, tableId, shareId? }` | `{ columns, rows, fetchedAt, stale, truncated, state }`. `state` is one of `ok`, `notLoaded`, `sourceRemoved`, `disabled`, `identityUnavailable`, `needsAuthor`. Editors also get `error` and `canInspect`. No inspector data here. |
| `dataTables.refresh` | Document editors | `{ documentId, tableId }` | Same as results, after a forced fetch. Rate limited 20/min/user. |
| `dataTables.inspect` | Document editors | `{ documentId, tableId }` or preview payload | `{ request:{method,url,headers}, response:{status,headers,durationMs,bodyPreview}, parse, curl }` with credentials replaced by `[REDACTED]`. Read-only users get `403`. |
| `dataTables.claim` | Document editors | `{ documentId, tableId }` | Records the acting user as author for the table's current spreadsheet and range. `400` with a "Connect Google" code when the user has no connected account. |
| `dataTables.owners` | Admin | none | `data`: tables needing a new owner (`documentId`, `tableId`, `title`, former author). |
| `dataTables.reassign` | Admin | `{ claims: [{documentId, tableId}], userId }` | Reassigns in bulk to a member with a connected Google account; `400` otherwise. |

**Authorization rules common to all**: resolve the document (id or slug) with policy `read` (or `update` for editor actions), use the canonical `document.id` afterwards, then locate the table inside that document's content. A table id that is not in that document returns `404`, regardless of any other document. For `shareId`, the share must be published, include the document, and tables are read from cache only with no fetch. Reader identity tables return `identityUnavailable` for share visitors.

## Google plugin

| Endpoint | Who | Notes |
|---|---|---|
| `GET /auth/google.sheets` | Member | Starts incremental OAuth with the read-only Sheets scope. |
| `GET /auth/google.sheets.callback` | Member | Stores tokens in `data_table_sheet_owners`. |
| `googleSheets.disconnect` | Member | Deletes tokens, marks `disconnected`. |
| `googleSheets.status` | Member | `{ connected: boolean }` |

## Teams

`teams.update` accepts `preferences.dataTablesReachInternal` (boolean, admin only), recorded as an audit event.
