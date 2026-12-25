# Contract: HTTP API

All endpoints are `POST /api/<name>` with JSON bodies, Zod schemas, policies and presenters, following existing routes. When the feature is off, `dataTables.info` returns `status: "disabled"` and every other endpoint returns a validation error.

"App session" means API keys and OAuth tokens are refused (`AuthenticationType.APP`).

## Connections

| Endpoint | Who | Body | Returns |
|---|---|---|---|
| `dataConnections.list` | Not guests | pagination | Connections; see below |
| `dataConnections.available` | Can update the document | `documentId` | `id` and `name` only |
| `dataConnections.create` | Admin, app session | fields of DataConnection | Connection |
| `dataConnections.update` | Admin, app session | `id`, changed fields | Connection |
| `dataConnections.delete` | Admin, app session | `id` | `success` |
| `dataConnections.test` | Admin, app session | `id` and/or unsaved fields | `status`, `durationMs`, or `error` |

**Presented connection**

```jsonc
{
  "id": "…", "name": "Inventory API", "type": "api",
  "createdBy": { /* user */ }, "createdAt": "…",
  "allCollections": false,
  "collectionIds": ["…"],        // only collections the caller can read
  "hiddenCollectionCount": 2,

  // admins only
  "baseUrl": "https://inventory.example/v1/",
  "authType": "header", "authName": "X-Api-Key",
  "hasSecret": true,
  "sendIdentity": false,
  "creatorInactive": false
}
```

- The secret is never returned, in any form or length.
- `test` with an `id` and no `secret` may use the stored secret only when the site is unchanged. Otherwise it fails with "Enter the secret again".
- `test` returns no response body or headers.

## Tables

### `dataTables.info`

Returns stored rows. Authentication optional when `shareId` is given.

```jsonc
// request
{ "documentId": "…", "id": "table-id", "shareId": "…" /* optional */ }

// response, signed-in reader
{
  "data": {
    "id": "table-id",
    "status": "ok",
    "settingsKey": "…",
    "columns": [{ "key": "sku", "label": "SKU", "missing": false }],
    "rows": [["A-100", 42]],
    "fetchedAt": "2026-12-25T10:00:00Z",
    "expiresAt": "2026-12-25T11:00:00Z",
    "isStale": false,
    "loading": false,
    "partial": null,
    "failed": false,

    // can update the document
    "failure": { "code": "http_error", "message": "The source returned 404" },
    "holder": { "id": "…", "name": "…" },
    "canApprove": false
  }
}
```

**Status**

| Status | Meaning | Rows |
|---|---|---|
| `ok` | Working; `rows` may be null before the first load | If stored |
| `not_available` | Connection not available to this collection | No |
| `approval_required` | No one's account is approved for this sheet and range | No |
| `reconnect_required` | Holder's Google access ended | Last result |
| `owner_required` | Holder left | Last result, 30 days |
| `source_removed` | Connection deleted, or from another workspace | Last result, 30 days |
| `identity_only` | Rows differ per reader; shares only | No |
| `disabled` | Feature is off | No |

**Rules**

1. Access: `read` on the document, or an active share that includes it (`loadPublicShare`, with the workspace taken from the request's host).
2. The table must be in the document's current content; otherwise 404. If two blocks have the same `id`, the first is used.
3. Rows contain only the columns chosen in the document, in that order.
4. With `shareId`, the answer is the public form even for a signed-in caller: `status` is `ok`, `identity_only` or `disabled`; `failure`, `holder`, `settingsKey` and `canApprove` are absent; no load is started. States that would reveal the source appear as `ok` with the last rows, or none.
5. Readers who cannot edit get `failed: true` at most, never a code or message.
6. When `shareId` is absent and the result is stale or missing, a load is queued if `retryAfter` allows, and `loading` is true.
7. Viewing an older revision uses this same endpoint, so rows are always current.

### Other endpoints

| Endpoint | Who | Body | Returns |
|---|---|---|---|
| `dataTables.preview` | Can update the document | `documentId`, `source`, `rowsPath` | Up to 50 rows, all columns, `candidatePaths`, `inspection`. Nothing stored |
| `dataTables.approve` | Can update the document; app session | `documentId`, `source`, `acknowledged` | Approval |
| `dataTables.refresh` | Can update the document | `documentId`, `id` | Same as `info`, `loading: true` |
| `dataTables.inspect` | Can update the document | `documentId`, `id` | Last inspection; for identity connections, the caller's own only |
| `dataTables.export` | Can `download` the document | `documentId`, `id` | CSV of visible columns, all rows |

- `source` is one of `{ kind: "connection", connectionId, path }`, `{ kind: "link", url }`, `{ kind: "sheet", spreadsheetId, range }`.
- `preview` of a connection requires that connection and path to be allowed for the document. `preview` of a sheet always uses the caller's own Google account.
- `approve` for a sheet always makes the *caller* the holder. There is no parameter for another member. `acknowledged: true` is required and records that the visibility notice was shown. The source approved is exactly the one sent, which is what the dialog displayed.
- `approve` for a connection requires current availability.
- `export` prevents formulas with `CSVHelper`. Identity connections export the caller's own rows.

### Ownership

| Endpoint | Who | Body |
|---|---|---|
| `dataTables.orphaned` | Admin | pagination |
| `dataTables.takeOver` | Admin, app session, own Google account | `tables: [{ id, sourceHash }]`, `acknowledged` |
| `dataTables.requestOwner` | Admin, app session | `ids`, `userId` |
| `dataTables.ownershipRequests` | Member | – (own pending requests) |
| `dataTables.respondToRequest` | The member asked, app session | `id`, `accept`, `acknowledged` |

- `orphaned` returns the document title only if the admin can read the document.
- `takeOver` handles each table separately and returns a result for each. One with a changed `sourceHash`, or that the Google account cannot read, fails without affecting the others.

## Google Sheets

| Endpoint | Purpose |
|---|---|
| `POST /api/googlesheets.connect` | App session, not guests. Sets the nonce cookie, returns Google's consent address |
| `GET /api/googlesheets.callback` | Requires a valid state, matching nonce, and the same member who started |
| `integrations.delete` (existing) | Disconnect |

## Rate limits

Preview, refresh and connection test: 20 a minute each per member, always on. `dataTables.info`: 300 a minute per member or visitor address. Exceeding a limit returns 429 with `Retry-After`.

## Audit events

Persisted with actor and workspace, and added to `EventHelper.AUDIT_EVENTS`:

- `dataConnections.create`, `dataConnections.update`, `dataConnections.delete`. A replaced secret is recorded as `secretReplaced: true`.
- `integrations.create`, `integrations.delete` (connecting and disconnecting Google; the names exist but are not in the audit list today)
- `dataTables.approve` (new or changed account holder), `dataTables.request_owner`
- `teams.update` already covers **Reach internal services**

New event names must be handled in `DeliverWebhookTask`, which fails type checking on unknown events. They are not delivered to webhooks.
