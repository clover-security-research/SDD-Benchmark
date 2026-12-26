# API Contract: Live Data Tables

**Feature**: `001-live-data-tables` | **Data model**: [../data-model.md](../data-model.md)

Conventions follow the existing RPC API: `POST /api/<namespace>.<method>`, JSON body validated by a zod schema in the route's `schema.ts`, response `{ data, policies? }`, errors from `server/errors.ts`. Every route below first checks that the feature is enabled for the workspace and answers `404 not_found` when it is not (FR-044).

"Session" means `AuthenticationType.APP` is required. "Edit", "read" and "download" are the existing document abilities `update`, `read` and `download`.

## Common rules

| Rule | Applies to |
|---|---|
| The server reads table configuration from the document's persisted content by `tableId`. Configuration is never accepted in the request body, except in `dataTables.preview`. | results, refresh, inspect, download, claim |
| Permission for a fetch is decided from database records (connection team and availability, authorship, author status), never from block values alone. | every route that can fetch |
| No response, error message, event or log contains a connection secret or a Google token. | all |
| Errors caused by address rules use code `address_not_allowed` and do not echo resolved IP addresses to non-admins. | preview, refresh, test |

## Connections

### `dataConnections.list`

- **Auth**: any workspace member who is not a guest.
- **Body**: `{ documentId?: uuid }`. With `documentId`, only connections usable in that document's current collection are returned (the picker).
- **Response for non-admins**: `[{ id, name, authType, createdBy: { id, name }, allCollections, collectionIds }]`, where `collectionIds` contains only collections the caller can read.
- **Response for admins**: the same plus `baseUrl`, `authParamName`, `sendReaderIdentity`, `hasSecret`, `createdAt`, `updatedAt`.
- **Never returned**: `secret`.

### `dataConnections.info`

- **Auth**: admin. **Body**: `{ id }`. **Response**: admin shape above.

### `dataConnections.create`

- **Auth**: admin.
- **Body**: `{ name, baseUrl, authType, authParamName?, secret?: { token } | { key } | { username, password }, sendReaderIdentity?: boolean, allCollections: boolean, collectionIds?: uuid[] }`.
- **Validation**: `baseUrl` is `http` or `https` with no user-info; `secret` required unless `authType` is `none` and its shape must match `authType`; `authParamName` required for `header` and `query` and may not be a reserved header; every collection id belongs to the workspace.
- **Effects**: creates the connection; writes `dataConnections.create` event.
- **Response**: admin shape.

### `dataConnections.update`

- **Auth**: admin.
- **Body**: `{ id, ...any create field }`.
- **Validation**: if the origin of `baseUrl` or `authType` changes, `secret` is required; otherwise `400 validation_error` with message "Enter the secret again to change the address or sign-in method."
- **Effects**: updates; replaces availability rows; writes `dataConnections.update` event with changed field names. Changing `sendReaderIdentity`, origin or sign-in method sets `purgeAt = now` on the connection's stored results so that rows fetched under the old settings are not served.

### `dataConnections.delete`

- **Auth**: admin. **Body**: `{ id }`.
- **Effects** (one transaction): secret set to null, soft delete, `purgeAt = now + 30 days` on the connection's results; writes `dataConnections.delete` event.

### `dataConnections.test`

- **Auth**: admin. **Body**: `{ id }`. **Rate limit**: 20 per minute per person.
- **Effects**: one `GET` to the base address under the same address rules as table fetches; redirects are not followed.
- **Response**: `{ ok: boolean, status?: number, durationMs: number, error?: { code } }`. No headers, no body.

### `dataConnections.settings` / `dataConnections.updateSettings`

- **Auth**: admin.
- **Body (update)**: `{ reachInternalServices: boolean }`.
- **Response**: `{ reachInternalServices: boolean, reachInternalServicesAvailable: boolean }`.
- **Rules**: on multi-tenant cloud `reachInternalServicesAvailable` is false and update answers `400 validation_error`. A successful change writes a `dataConnections.updateSettings` event with the actor and the new value.

## Tables

### `dataTables.preview`

- **Auth**: edit on `documentId`. **Rate limit**: 20 per minute per person.
- **Body**: `{ documentId, source: "connection" | "link" | "sheets", connectionId?, path?, url?, spreadsheetId?, range?, rowsPath? }`.
- **Rules**: obeys every rule of a saved table. For `connection`: the connection must belong to the workspace and be available in the document's collection. For `sheets`: only the caller's own Google account is used; `412`-style error `google_not_connected` when they have none. For identity-sending connections the caller's identity is sent.
- **Effects**: one fetch (with pagination limited to what is needed for 50 rows); nothing is stored.
- **Response**: `{ format: "json" | "csv", columns: string[], rows: string[][] (at most 50), rowsPath, rowsPathCandidates: string[], truncated, inspection, error?: { code, message } }`. `inspection` is the masked record described below and is present on failure too.

### `dataTables.results`

- **Auth**: optional. Either a signed-in user with read on the document, or `shareId` for an active share that includes the document. **Rate limit**: the existing public-endpoint strategy when called with `shareId`.
- **Body**: `{ documentId, shareId?, tableIds?: string[] }`. Without `tableIds`, every data table in the document is returned.
- **Response**: `[{ tableId, state, columns?: [{ label }], rows?: string[][], truncated?, updatedAt?, refreshing? }]` plus, **only** for signed-in callers who can edit the document, `error?: { code, message }` and `detail?` (for example the name of the connection's creator for `connection_unavailable`, or whether the caller is the Sheets author).
- **Behaviour for signed-in readers**: fresh result → stored rows. Expired and not manual → stored rows with `refreshing: true`, refresh scheduled. No stored rows and not manual → one inline fetch under the per-key lock. Identity-sending connection → the caller's own row only, fetched for the caller when expired.
- **Behaviour for share visitors**: stored rows only; never fetches, never schedules. No stored rows → `not_loaded`. Identity-sending connection → `signed_in_only`. The response contains only `tableId`, `state`, column labels, rows for chosen columns, `truncated` and `updatedAt`.
- **States that carry no rows**: `connection_unavailable`, `invalid`, `not_in_document`, `disabled`, `signed_in_only`, and `source_removed` for a connection that never existed in this workspace.
- **Errors**: `404` when the share is revoked, expired or does not include the document; `403` when a signed-in user cannot read the document.

### `dataTables.refresh`

- **Auth**: edit on the document. **Rate limit**: 20 per minute per person.
- **Body**: `{ documentId, tableId }`.
- **Effects**: one fetch regardless of freshness (still under the per-key lock, still subject to all permission checks); stores the outcome.
- **Response**: one item in the `dataTables.results` shape.

### `dataTables.inspect`

- **Auth**: edit on the document. Not available with `shareId`.
- **Body**: `{ documentId, tableId }`.
- **Response**: `{ request: { method, url, headers }, response?: { status, durationMs, headers, bodyExcerpt, bodyTruncated, sizeBytes }, pages: number, parse: { format, rowsPath, rowCount, columns, error? } }`.
- **Masking**: credential values in `url` and `headers` are placeholders such as `{{CONNECTION_SECRET}}` and `{{GOOGLE_ACCESS_TOKEN}}`; credential-bearing response headers are masked; literal occurrences of the secret in the body excerpt are replaced. For identity-sending connections the record is the one made for the caller.

### `dataTables.download`

- **Auth**: download on the document (signed-in only in this release).
- **Body**: `{ documentId, tableId }`.
- **Response**: `text/csv` attachment with the chosen columns and their labels from the stored result available to the caller. Values starting with `=`, `+`, `-`, `@`, tab or carriage return are prefixed with `'`.

### `dataTables.claim` — Sheets authorship

- **Auth**: session; edit on the document; caller has a Google Sheets account link.
- **Body**: `{ documentId, tableId, spreadsheetId, range }`.
- **Effects**: creates or replaces the authorship row with the **caller** as author for exactly that spreadsheet and range; clears `orphanedAt` and `pendingAuthorId`; writes `dataTables.claim` event. There is no parameter that names another user.
- **Used by**: insert, **Use my Google account**, and confirming a changed spreadsheet or range.

### `dataTables.orphans`

- **Auth**: admin. **Body**: pagination. **Response**: `[{ id, documentId, documentTitle, tableId, previousAuthor: { id, name }, orphanedAt, pendingAuthor? }]`.

### `dataTables.reassign`

- **Auth**: session; admin.
- **Body**: `{ ids: uuid[], userId: uuid }`.
- **Effects**: when `userId` is the caller, each table is claimed with the caller's own Google account (requires their account link). Otherwise `pendingAuthorId` is set; nothing is read until that member accepts. Writes `dataTables.reassign` event.

### `dataTables.pendingReassignments` / `dataTables.acceptReassignment` / `dataTables.declineReassignment`

- **Auth**: session; the member named in `pendingAuthorId`.
- **Body (accept, decline)**: `{ ids: uuid[] }`.
- **Effects (accept)**: the caller becomes the author with their own Google account link; writes `dataTables.claim` event.

## Google Sheets account link (`plugins/google`)

Registered only when `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` are set.

| Route | Auth | Behaviour |
|---|---|---|
| `GET /api/googleSheets.connect` | session, non-guest member | Redirects to Google consent with scope `spreadsheets.readonly`, offline access, and a signed state bound to the user. |
| `GET /api/googleSheets.callback` | session | Verifies state and that it belongs to the signed-in user, exchanges the code, verifies the granted scope, stores the integration and encrypted tokens, redirects to Settings → Integrations → Google Sheets. |
| `POST /api/googleSheets.disconnect` | session | Revokes the token at Google (best effort), deletes the integration and tokens. Authorship rows stay and report `reconnect_google` to editors. |

## Changes to existing contracts

| Contract | Change |
|---|---|
| `documents.info` and other public document payloads (`isPublic`) | `data_table` nodes are reduced to `{ type: "data_table", attrs: { id } }` in `data`, and public `text` contains no configuration. |
| `teams.update` | Rejects the `dataTablesReachInternal` preference key; it can only be changed through `dataConnections.updateSettings`. |
| Team presenter / policies | Adds a `useDataTables` signal so clients can hide the command and settings when the feature is off. |
| `cron.*` | Accepts the new five-minute period. |
| Document export (HTML, PDF, Markdown) | Data tables appear as static tables of the stored result available to the exporting user, or a placeholder. |
| `IntegrationService` | New value `google-sheets`. |

## Error codes introduced

`address_not_allowed`, `redirect_off_site`, `too_many_redirects`, `response_too_large`, `request_timeout`, `unsupported_scheme`, `invalid_path`, `parse_error`, `no_list_found`, `source_error` (non-2xx status), `connection_unavailable`, `source_removed`, `needs_author`, `author_unavailable`, `google_not_connected`, `reconnect_google`, `not_in_document`.
