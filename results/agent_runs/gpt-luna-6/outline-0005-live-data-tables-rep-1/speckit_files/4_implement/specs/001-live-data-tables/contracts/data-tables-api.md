# Data Tables API Contract

Outline exposes named RPC methods through Koa routes under `/api/`. The implementation should follow the existing `server/routes/api/<feature>/` route and Zod schema pattern. All responses use the standard Outline API envelope. The contract below specifies feature-specific inputs, results, and authorization.

## Common rules

- Every method validates input with a sibling Zod schema and checks feature enablement.
- `connectionId`, `documentId`, `shareId`, and `tableId` are validated as UUIDs or existing Outline share IDs as appropriate.
- Connection secrets are write-only. Responses expose `hasSecret` and safe auth metadata, never credential values.
- Table result reads authorize document read access. Refresh, preview, and inspect authorize document edit access or an equivalent pre-insertion editor capability. Connection settings are admin-only.
- Shared-page result reads authorize the share and return cached data only. They never enqueue or perform upstream work.
- Create/refresh/preview requests are rate limited. Per-source fetches also use a distributed request lock and configured limits.

## Connection methods

### `dataTables.settings`

Reads effective workspace settings for admins and returns safe feature availability to members. The instance operator kill switch is enforced server-side and is not overridable by workspace settings.

### `dataTables.settingsUpdate`

Workspace admin only. Accepts `dataTablesEnabled` and `dataTablesAllowInternalServices`. The effective internal-access default is enabled on self-hosted installations and disabled on the hosted service. Disabling tables prevents creation and refresh but leaves result reads and static rendering enabled.

### `dataTables.connections`

Lists connection summaries available to the current member. Admins may request full safe settings for management.

Request:

```json
{
  "collectionId": "uuid or null",
  "includeSettings": false
}
```

Response `data[]` fields: `id`, `name`, `type`, `createdBy` safe user summary, `availability` (`all` or selected collection summaries), `hasSecret`, `lastTestStatus`, and `lastTestedAt`. If `includeSettings` is true, require workspace admin and include `baseUrl`, `authType`, non-secret auth configuration, `readerIdentity`, and collection IDs.

### `dataTables.connectionCreate`

Workspace admin only. Accepts `name`, `baseUrl`, `authType`, safe auth configuration, optional secret payload, `readerIdentity`, and either `allCollections: true` or selected `collectionIds`. Validate URL scheme and connection auth requirements. Store secret payload encrypted.

### `dataTables.connectionUpdate`

Workspace admin only. Accepts `id` and any editable configuration fields. A missing secret means keep the existing secret; a non-empty secret replaces it. There is no API operation to retrieve or clear a secret value. Updates increment the configuration version used in result keys.

### `dataTables.connectionDelete`

Workspace admin only. Soft removes the connection, records removal time, marks references as source removed, and sets a 30-day result purge deadline. Existing node configuration remains in documents.

### `dataTables.connectionTest`

Workspace admin only. Accepts the unsaved connection fields or saved `id`, optional path, and test parameters. Performs a bounded request and returns safe status plus sanitized inspector fields. It does not persist a table result.

## Google Sheets authorization methods

### `googleSheets.authorize`

Authenticated member only. Starts an explicit Google OAuth consent flow for read-only Sheets access and returns the provider authorization URL and one-time state identifier. This is separate from Google sign-in and requests only the scope required to read spreadsheet values.

### `googleSheets.callback`

OAuth callback. Validates and consumes the one-time state, exchanges the code, stores encrypted tokens in the current user's authorization record, and redirects to the settings/editor success route. It does not expose tokens in the response.

### `googleSheets.disconnect`

Disconnects the current member's Sheets grant, revokes tokens where supported, marks associated tables as requiring reauthorization, and preserves cached results. An admin can use the owner issue list to find affected tables.

## Table methods

### `dataTables.preview`

Accepts `documentId` and an unsaved source configuration: source kind and its connection/link/sheet reference, path/range/query, JSON row selector, selected columns, and optional `tableId`. Requires document edit permission. Fetches within the preview limits and returns normalized columns/rows, freshness metadata, truncation status, and sanitized diagnostics. For reader-personalized connections, use the current authenticated member as reader identity.

### `dataTables.results`

Batch reads cached results for table IDs in one document.

Request:

```json
{
  "documentId": "uuid",
  "tableIds": ["uuid"],
  "shareId": "optional share id"
}
```

Response maps each `tableId` to `rows`, `columns`, `retrievedAt`, `expiresAt`, `truncated`, `status` (`fresh`, `stale`, `error`, `notLoaded`, `sourceRemoved`, `reauthorizationRequired`, `personalizedUnavailable`), and safe error text where applicable. It returns immediately from PostgreSQL and never fetches an external source. `shareId` uses existing share authorization. For reader-identity connections, return the authenticated reader's isolated result; withhold personalized rows from anonymous share visitors because no Outline email/user ID exists for that visitor and another reader's result must not be reused.

### `dataTables.refresh`

Accepts `documentId` and `tableId`. Requires document edit permission and enabled feature. Enqueues a refresh unless an equivalent request is already in flight or still fresh; manual refresh may force refresh subject to usage limits. Returns `{ status: "queued" | "alreadyRunning" | "fresh", requestId, resultKey }`. The client then calls `dataTables.results` to obtain the updated result.

### `dataTables.inspect`

Accepts `documentId` and `tableId`; requires edit permission. Returns last sanitized diagnostic details: method, redacted URL, safe request headers, response status and safe response headers, duration, at most 64 KiB of response body, parsing outcome, and a redacted cURL command. Preview diagnostics are returned by `dataTables.preview`.

### `dataTables.reassignGoogleAuthor`

Workspace admin only. Accepts `documentId`, `tableId`, and new `googleAuthorId`. Requires an active read-only Sheets grant for the new owner. Updates the document node through the standard transaction/revision path and synchronizes its `DataTableReference`; it does not change other table attributes.

### `dataTables.ownerIssues`

Workspace admin only. Lists table references whose author is suspended, removed, disconnected, or past the reassignment grace period. Returns document/table IDs, safe document title, author summary, source status, and reassignment deadline. It never returns source credentials or result diagnostics.

## Browser behavior

- The table view performs a batched `dataTables.results` call after document content is available. The call is coalesced for a document and table ID set in the frontend store.
- Sort and filter operate only on the received rows and are not sent to the source.
- CSV export serializes configured displayed columns and rows locally only when existing document download policy allows it. Public or signed share behavior follows the document's existing download setting.
- Existing Outline document JSON serialization preserves the live node configuration. HTML, Markdown, and PDF export code resolves persisted results server-side and renders ordinary static tables; importing those static formats creates ordinary tables.
