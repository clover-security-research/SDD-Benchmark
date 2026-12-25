# Contract: API endpoints

All `POST /api/<resource>.<method>`, authenticated, Zod-validated, JSON. Errors use existing error classes. Secrets never appear in any response.

## Data connections (`/api/dataConnections.*`)
| Endpoint | Who | Body | Returns |
|---|---|---|---|
| `dataConnections.list` | any team member (not guest) | pagination | `{data: [{id,name,authType,createdBy,availability,collectionIds,sendReaderIdentity,hasSecret(admin only)}]}` |
| `dataConnections.info` | admin | `id` | connection (no secret) |
| `dataConnections.create` | admin | name, baseUrl, authType, authName?, secret?, sendReaderIdentity, availability, collectionIds? | connection |
| `dataConnections.update` | admin | id + fields; blank/absent `secret` keeps existing | connection |
| `dataConnections.delete` | admin | id | `{success}` (tables become "Source removed") |
| `dataConnections.test` | admin | id or unsaved fields | `{status, durationMs, error?}`; GET to base address, same SSRF rules |

## Data tables (`/api/dataTables.*`)
| Endpoint | Who | Body | Returns |
|---|---|---|---|
| `dataTables.info` | reader of document, or share visitor (`shareId`) | `documentId`, `tableIds[]` (≤50), `shareId?` | per table: `{tableId,state,columns,rows,truncated,fetchedAt,ttlSeconds,error?}` where state ∈ `ok`,`not_loaded`,`source_removed`,`needs_reconnect`,`error`,`disabled`. May trigger a background refresh for signed-in readers; never waits when a result exists. Share/anonymous: cache only, only tables in included documents. |
| `dataTables.preview` | document editor | `documentId`, config attrs | first 50 rows + `snapshot` (masked); rate limit 20/min/user; checks connection availability for the document's collection |
| `dataTables.refresh` | document editor | `documentId`, `tableId` | fresh result as `info`; rate limit shared with preview |
| `dataTables.inspect` | document editor | `documentId`, `tableId` or config (insert preview) | masked request, status, timing, response headers, first 64 KB body, parse result, `curl` string |
| `dataTables.download` | reader with download permission | `documentId`, `tableId` | CSV of visible columns |
| `dataTables.needsOwner` | admin | pagination | affected tables (document, title, former author) |
| `dataTables.reassign` | admin | `userId`, `items[{documentId,tableId}]` | `{success}`; requires target user's Google connection; audited |
| `dataTables.googleCheck` | document editor | `spreadsheetId`, `range` | `{accessible}` using caller's Google token (FR-026) |

Rules: 403 when the actor cannot edit the document (preview/refresh/inspect); 429 with friendly message past the rate limit; 404 when connection belongs to another team (never data).

## Settings
`teams.update` accepts `preferences.reachInternalServices` (admin only, audited).

## Events / Webhooks
Audit events only (no new public webhook events).
