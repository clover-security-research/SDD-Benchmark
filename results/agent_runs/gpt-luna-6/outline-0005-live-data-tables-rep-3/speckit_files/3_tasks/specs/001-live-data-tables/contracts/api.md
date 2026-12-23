# Live Data Tables API Contract

These are Outline RPC methods posted through the existing `/api` endpoint. Requests and responses use the repository's standard `{ data }` / error envelope and Zod validation. Every method is disabled when the instance or workspace data-table feature switch is off. Secret fields are write-only and are excluded from every presenter and inspector response.

## Connection administration

| Method | Request body | Authorization | Response |
|---|---|---|---|
| `dataConnections.list` | `{ collectionId?: UUID }` | Any workspace member. | Safe metadata: `id`, `name`, `sourceType`, `creator`, available collection names/IDs, `includeReaderIdentity`, `hasSecret`, `deletedAt`. Include only active connections offered to the supplied collection; admin settings may list all. |
| `dataConnections.create` | `{ name, baseUrl, authType, authConfig?, collectionIds?, includeReaderIdentity? }` | Workspace admin. | Safe connection metadata; no `authConfig`. |
| `dataConnections.test` | `{ id?: UUID, baseUrl?: URL, authType?, authConfig?, path? }` | Workspace admin for saved or unsaved connection test. | `{ status, headers, durationMs, parseSummary? }`; authentication values masked. Test performs bounded request to configured base URL. |
| `dataConnections.update` | `{ id, name?, baseUrl?, authType?, authConfig?, collectionIds?, includeReaderIdentity? }` | Workspace admin. Omitted `authConfig` preserves secret; supplied value replaces it. | Safe connection metadata and `hasSecret`. |
| `dataConnections.delete` | `{ id }` | Workspace admin. | `{ success: true, removedAt }`; soft-delete begins the 30-day result retention. |

## Preview, read and refresh

| Method | Request body | Authorization | Response |
|---|---|---|---|
| `dataTables.preview` | `{ sourceType, connectionId?, url?, path?, sheetId?, range?, jsonPath?, columns?, authorUserId? }` | Document editor for an existing document/collection context; member for public URL or personal Sheets preview. Per-user 20/minute limit. | `{ columns, rows, truncated, inspector, fetchedAt }`; does not create or publish a table block. Credentials masked. |
| `dataTables.result` | `{ documentId, nodeId, shareId? }` | Resolve document read permission or valid share permission before returning anything. | `{ columns, rows, status, fetchedAt, stale, truncated, errorCode? }`. Fresh results return immediately. Stale/missing results may enqueue background refresh only for authenticated member reads; shared visitors never initiate fetch. Personalized results require matching member identity and are never returned to anonymous share context. |
| `dataTables.refresh` | `{ documentId, nodeId }` | Document editor only. Per-user 20/minute limit. | `{ refreshId, status }`; enqueue or coalesce refresh and return current result metadata. |
| `dataTables.inspect` | `{ documentId, nodeId }` | Document editor only. | Sanitized persisted inspector snapshot; only first 64 KiB response excerpt; no credential values. |
| `dataTables.reassignOwner` | `{ authorUserId, newAuthorUserId }` | Workspace admin. | `{ reassignedTables }`; updates eligible Sheets table references and derived uses; new owner must have connected Google read access. |

## Table configuration and rendering

- The source configuration is serialized in the ProseMirror `dataTable` node and changes are saved through the existing document update/collaboration APIs. There is no standalone mutation that can bypass document edit permission or revision history.
- The result endpoint receives document and node identifiers so the server can authorize the document/share before resolving a cache key. A client must not be able to fetch arbitrary cache keys.
- Public share responses include `fetchedAt` and cached non-personalized rows, or `status: "empty"` when no result exists. Share requests never call a source.
- A reader with permission to download may export the current displayed columns through the existing document export/download permission path. CSV output uses the table's ordered labels and projected rows.
- HTML, Markdown, PDF and static document exports resolve cached rows server-side and emit ordinary static tables. Structured JSON and Outline Markdown preserve the `dataTable` configuration. Missing cached rows remain an explicit not-loaded state.

## Error behavior and limits

Use standard Outline validation, permission, not-found and rate-limit errors. Source errors return stable safe categories (`timeout`, `network`, `httpStatus`, `invalidResponse`, `parseError`, `sourceRemoved`, `ownerReconnectRequired`, `privateAddressDenied`, `responseTooLarge`) and preserve any prior successful result. Do not return upstream authentication details or raw error bodies. Enforce 5,000 rows, 20 pages, five redirect hops, bounded response bytes, supported source protocols and 20 interactive source requests per user per minute.
