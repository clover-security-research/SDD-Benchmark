# Data Tables API Contract

The server follows Outline's action-style RPC convention: each operation is a validated `POST` to `/api/<resource>.<action>`, with Zod request schemas, authentication, policy checks, and presenter-shaped responses. The names and payloads below define the feature boundary; implementation may share internal commands across actions.

## Connections

| Action | Access | Request | Response |
|---|---|---|---|
| `POST /api/dataConnections.list` | Authenticated team member | Optional `collectionId`; pagination fields. | Safe metadata only: `id`, `name`, `authType`, availability, creator, status, timestamps. No secret fields. |
| `POST /api/dataConnections.create` | Workspace admin | `name`, `baseUrl`, `authType`, write-only auth fields, availability mode, selected `collectionIds`, optional identity flag. | Safe connection metadata. |
| `POST /api/dataConnections.info` | Authenticated team member | `id`. | Safe metadata; settings details are admin-only and secrets remain masked. |
| `POST /api/dataConnections.update` | Workspace admin | `id` and mutable fields. Omitted secret means keep existing value; explicit replacement rotates credential version. | Safe metadata plus secret-present booleans; never secret values. |
| `POST /api/dataConnections.test` | Workspace admin; rate limited | Unsaved or saved connection settings plus request path/headers needed for a bounded GET. | Status, duration, response headers allow-list, first 64 KB redacted sample, and parse/status summary. |
| `POST /api/dataConnections.delete` | Workspace admin | `id`. | Success and source-removed timestamp. Existing blocks keep their saved ID and read the retained result during its retention window. |

`list` filters connection choices for a new table by the document's current collection. An existing block continues to resolve its saved connection after a document move. A stale reference never bypasses current document authorization.

## Table setup and result actions

| Action | Access | Request | Response |
|---|---|---|---|
| `POST /api/dataTables.preview` | Authenticated editor with edit access to the target document/collection | `documentId` or `collectionId`, source configuration, selected columns/range, and refresh choice. | Up to 50 preview rows, source column metadata, truncation state, parser outcome, and redacted inspector details. Preview does not persist a document block. |
| `POST /api/dataTables.refresh` | Authenticated editor with edit access to the document | `documentId`, `tableId`. | Accepted refresh job/result status. The action queues work and does not permit a reader/share visitor to trigger a source fetch. |
| `POST /api/dataTables.inspect` | Authenticated editor with edit access to the document | `documentId`, `tableId`, optional preview request ID. | Request method and redacted full address, non-secret request headers, status, allow-listed response headers, duration, first 64 KB of response sample, and parse outcome. Available for inserted tables and previews. |
| `POST /api/dataTables.results` | Authenticated reader with document read access | `documentId`, list of `tableIds`. | Latest cached result/status for each requested table only. Identity-scoped rows are returned only to that same viewer. This action never fetches upstream. |
| `POST /api/dataTables.reassign` | Workspace admin | `authorId` and new authorized `userId`, optionally selected table IDs; omitted IDs means all affected tables. | Reassignment count and updated table references. The new author must have active Sheets authorization. |

Readers apply sort and filter in the browser against their current result. CSV download uses configured columns and the document's existing download policy. Refresh and download authorization are separate: document readers cannot refresh merely because they can download.

## Google Sheets authorization

- `GET /auth/google-sheets` begins a member-authorized, read-only OAuth flow with state/CSRF validation.
- `GET /auth/google-sheets.callback` validates state, exchanges the code, stores encrypted tokens, and returns the user to Outline.
- `POST /api/googleSheets.disconnect` disconnects the current member's authorization. Cached data remains readable; editors are told to reconnect or reassign affected blocks.
- OAuth authorization never appears in table attributes, API presenters, inspectors, exports, or copied commands.

Use configured Google OAuth client credentials (`GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` in `.env.sample`) and request the minimum read-only Sheets scope. Token refresh follows a transaction/row-lock pattern; do not expose access or refresh tokens to the browser.

## Document node contract

The `dataTable` node contains versioned, portable configuration (`id`, source kind/reference, JSON row path or sheet range, selected/renamed columns, refresh interval, and Sheets author ID). It contains no credentials, response bodies, or result rows. Direct URL sources must be public and must not contain URL userinfo or credential query parameters; authenticated sources use an administrator-managed connection. Imported unknown versions must fail safely as a non-fetching/unavailable block until migrated.

## Result contract

Each result contains a bounded row/column payload, `fetchedAt`, stale/availability status, truncation flag, and safe diagnostics. The response sample is limited to 64 KB; response headers are allow-listed. Credentials are masked in URLs, headers, errors, logs, inspect views, and copied commands. Failure updates the last-attempt status while preserving the previous successful rows and time.

## Share and export contract

Shared page resolvers and HTML/Markdown/PDF export renderers may resolve stored results but must not schedule or perform source requests. JSON export retains node configuration. Outline Markdown retains an importable live block plus a static readable representation. Anonymous visitors are not served member-identity-specific results.

## Common validation errors

- Invalid or unsupported source URL, blocked destination, redirect limit, timeout, response byte limit, invalid credentials, or non-2xx upstream status.
- Malformed CSV/JSON or JSON selector that does not identify an array of rows.
- Page/row truncation (success with `truncated: true`, not an unbounded fetch).
- Missing document access, collection-scoped connection unavailable for new selection, missing/disconnected Google authorization, or expired source retention.
- Feature disabled at installation or workspace level.
