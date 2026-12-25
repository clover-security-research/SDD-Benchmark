# Contract: API

RPC endpoints under `/api/`, `POST`, following existing conventions: zod schemas, policies, presenters, `{ data, policies, pagination }`. Ids can be document slugs; the loaded model's UUID is used afterwards.

`documentId` can also be a template id where marked †.

## Connections

Router: `server/routes/api/dataConnections/`. `create`, `update`, `delete` and `test` accept only app sessions (`AuthenticationType.APP`), since they handle credentials.

| Endpoint | Who | Notes |
| --- | --- | --- |
| `dataConnections.list` | Not guests | Optional `documentId`† returns only those available there |
| `dataConnections.info` | Admin | Adds the admin fields and usage count |
| `dataConnections.create` | Admin | |
| `dataConnections.update` | Admin | `secret` missing: keep it. New origin without `secret`: `secret_required` |
| `dataConnections.delete` | Admin | Erases the secret |
| `dataConnections.test` | Admin | Unsaved values, or `id` plus changes. The stored secret is used only for the same origin. Limited to 20 per minute |

Everyone in the list gets:

```ts
{ id, name, type: "api", createdBy, allCollections, collectionIds, hiddenCollectionCount, createdAt }
```

`collectionIds` includes only collections the reader can access. Admins also get `baseUrl`, `authType`, `authName`, `username`, `hasSecret`, `sendIdentity` and `internalConfirmed`. `hiddenCollectionCount` applies to admins too.

Saving a host that resolves to a private address without `confirmInternal: true` returns `internal_confirmation_required`. `http` with a secret or identity returns a `warnings` entry and is saved.

## Loading

### `dataTables.load`

Authentication optional; required without `shareId`. Requires `read`†, or a valid share that includes the document.

```ts
{ documentId, shareId?, revisionId?, tables: { id: string; occurrence?: number }[] } // 1–20 tables
```

The client splits longer pages into several calls. With `shareId` the caller is always treated as a visitor. With `revisionId`, `listRevisions` is also required. Neither fetches.

```ts
interface DataTableView {
  id: string;
  occurrence: number;
  status:
    | "ready"
    | "loading"              // first fetch running
    | "not_loaded"           // share, export or revision without a result
    | "not_found"            // not in the saved document; retry after a local insert
    | "needs_source"         // no grant
    | "source_removed"
    | "signed_in_only"       // identity table on a share
    | "error"
    | "disabled";
  columns: { key: string; label: string }[];
  rows: (string | number | boolean | null)[][];   // in column order
  fetchedAt: string | null;
  truncatedReason: "rows" | "pages" | "nextLink" | null;

  // Signed-in readers only
  configHash?: string;
  expiresAt?: string | null;
  refreshing?: boolean;
  copyToken?: string;

  // Editors only
  issue?: { code: string; status?: number; at: string };
  missingColumns?: string[];
}
```

`source_removed`, `error` and `disabled` can include rows from the last good result. In shares, column `key` is replaced with its index.

Cell values are plain data. The client renders them as text and makes a value a link only if the whole value is an `http`, `https` or `mailto` URL that `sanitizeUrl` accepts (FR-017).

### `dataTables.refresh`

`{ documentId†, id, occurrence? }`. Requires `update`. 20 per minute per user. Schedules a fetch and returns the view with `refreshing: true`.

## Editing

### `dataTables.preview`

`{ documentId†, source, rowPath? }`. Requires `update`. 20 per minute per user, separate from refresh. A connection must be available in the document's collection. For Sheets, `authorId` must be the caller. Fetches the first page only; not stored as a result. This route and `dataConnections.test` use the `timeout` middleware with 20 s, because the default request timeout (10 s) is shorter than the 15 s allowed to a source.

Returns `{ rowLists: {path, count}[], rowPath, columns: string[], rows, request: DataTableRequestRecord }`. A failed fetch returns 200 with `errorCode` and `request`, so the dialog can show the details.

### `dataTables.authorize`

`{ documentId†, source, acknowledgedAudience? }`. Called before inserting a table or changing its source. Requires `update`. Same source rules as preview. `acknowledgedAudience: true` is required for Sheets; app sessions only. Returns `{ grantId }`. Not needed for quick links, or for narrowing a range already approved. If another member's active approval for the document covers a Sheets source, its `grantId` is returned and nothing is created; this tells the dialog whether a changed range needs approval.

### `dataTables.claim`

`{ documentId†, copyToken }` or `{ documentId†, sourceTemplateId }`. Requires `update` on the destination and `read` on the original. Creates a grant as in [research R3](../research.md#r3-copying-without-giving-extra-access).

### `dataTables.inspect`

`{ documentId†, id, occurrence? }`. Requires `update`. Returns `{ request, availableColumns, rowLists, errorCode }` from the stored result. Identity tables return the caller's own record. Restricted grants return no body and only the permitted columns.

The settings dialog uses this to change columns, so an existing table can be edited after its connection stops being available (FR-007).

## Sheets approvals

App sessions only.

| Endpoint | Who | Notes |
| --- | --- | --- |
| `dataTables.approvals` | Self | Own grants, with document title if readable and whether in use |
| `dataTables.revoke` | The author | `{ grantId }` or `{ spreadsheetId }` |
| `dataTables.unowned` | Admin | Needs a new owner. Without document access: no title, path, sheet or range |
| `dataTables.takeOver` | Admin with `update` on each document | `{ tables[], acknowledgedAudience: true }`, up to 100; result per table |
| `dataTableRequests.create` | Editor (`approve`), admin (`takeOver`) | Up to 100 tables; recipients must be able to edit each document |
| `dataTableRequests.list` | Recipient or requester | |
| `dataTableRequests.accept`, `.decline` | Recipient | Accept needs `acknowledgedAudience: true` |

For `takeOver` requests on documents the admin cannot read, a recipient who cannot edit is reported only as "not eligible".

## Google account

| Route | Notes |
| --- | --- |
| `GET /api/googlesheets.callback` | Nonce cookie, `apexAuthRedirect`, and policy `connectGoogleSheets` on `Team` (members and admins) |
| `integrations.delete` | Existing; disconnects |

## Policies

`server/policies/dataConnection.ts`: `createDataConnection` and `listDataConnections` on `Team`; `read`, `readDetails`, `update`, `delete` on `DataConnection`. `use` depends on the document's collection, so it is a model method, `isAvailableIn(collectionId)`, checked by the command.

When `DATA_TABLES_ENABLED` is off, `load` returns `disabled` with stored rows if any, and all other endpoints except list, delete and revoke are refused.
