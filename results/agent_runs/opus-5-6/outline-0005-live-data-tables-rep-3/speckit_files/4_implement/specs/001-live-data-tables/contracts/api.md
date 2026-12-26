# Contract: HTTP API

All routes are `POST /api/<namespace>.<method>`, validated with Zod, and use the existing response envelope (`data`, `policies`, `pagination`). Slug ids are resolved to the model's UUID before use. Every route except `list`, `info` and `delete` returns 400 when data tables are off; `dataTables.info` returns `status: "unavailable"`.

**Session only** means `auth({ type: AuthenticationType.APP })`: API keys and OAuth tokens are refused.

## dataConnections

| Route | Who | Notes |
|---|---|---|
| `dataConnections.list` | Non-guest members | Optional `documentId`: only connections usable in that document |
| `dataConnections.create` | Admins | |
| `dataConnections.update` | Admins | `secret` omitted means unchanged |
| `dataConnections.delete` | Admins | Erases the secret in the same transaction |
| `dataConnections.test` | Admins | Preview limit applies |

**Presented fields**

| Field | Members | Admins |
|---|---|---|
| `id`, `name`, `type`, `createdBy`, `sendReaderIdentity`, `allCollections` | Yes | Yes |
| `collectionIds` | Only collections they can read, plus `hiddenCollectionCount` | Same |
| `url`, `authType`, `authName`, `username`, `hasSecret` | No | Yes |
| `secret` | Never | Never |

**`create` / `update` body**: `name`, `url`, `authType`, `authName`, `username`, `secret`, `sendReaderIdentity`, `allCollections`, `collectionIds`. Updating the scheme, host or port without `secret` returns 400 `secret_required`.

**`test` body**: the same connection fields, optional `id`, optional `path`. The stored secret is used only when `id` is given and `url` equals the saved URL. Returns `{ status, durationMs, error, inspection }`.

## dataTables

| Route | Who | Purpose |
|---|---|---|
| `dataTables.info` | Can read the document, or valid share | Stored rows |
| `dataTables.preview` | Can edit the document | First 50 rows of a source not yet saved |
| `dataTables.approve` | Can edit the document; session only | Publish the caller's sheet range for a table |
| `dataTables.withdraw` | Grant owner; session only | End one of the caller's grants |
| `dataTables.refresh` | Can edit the document | Fetch now |
| `dataTables.inspect` | Can edit the document | Last request and response |
| `dataTables.export` | Can download the document | CSV |
| `dataTables.grants` | Self | The caller's published ranges |
| `dataTables.orphaned` | Admins | "Needs a new owner" |
| `dataTables.transfer` | Admins; session only | Take over or ask a member, in bulk |

### `dataTables.info`

Request: `{ documentId, tableId, shareId? }`

```jsonc
{
  "data": {
    "status": "ready",
    "columns": ["Item", "In stock"],
    "rows": [["Bolt M8", "1204"]],
    "fetchedAt": "2026-12-26T09:00:00.000Z",
    "expiresAt": "2026-12-26T10:00:00.000Z",
    "isStale": false,
    "isRefreshing": false,
    "isTruncated": false,

    // Signed-in readers only
    "sourceKey": "…",

    // Editors only
    "details": {
      "error": null,
      "missingColumns": [],
      "notices": [],
      "author": { "id": "…", "name": "…" }
    }
  }
}
```

| `status` | Meaning | Rows |
|---|---|---|
| `ready` | Rows returned; may be stale | Yes |
| `pending` | Block not in the saved document yet | No |
| `empty` | Nothing stored yet | No |
| `error` | The first fetch failed | No |
| `personalized` | Notice for visitors | No |
| `source_removed`, `needs_owner`, `reconnect_required` | Access ended | Last result, for 30 days |
| `not_available_here`, `needs_account`, `source_unknown`, `not_configured`, `unavailable` | Not permitted, or off | No |

**Rules**
- `columns` and `rows` contain selected columns only, chosen from the *saved* block. The request cannot choose columns.
- Visitors receive only `ready`, `empty`, `personalized` or `unavailable`. Every other status is mapped to one of these, without `sourceKey`, `details` or `isRefreshing`.
- Readers without edit access receive no `details`. For them `error` is a general message.
- Only a signed-in reader can cause a fetch, and only when the result is due.

### `dataTables.preview`

Request: `{ documentId, tableId?, source, selector? }`. For Sheets the caller's own account is always used, except when `tableId` has a grant covering the requested range.

Response: `{ columns, rows, selectors, selector, sheetTitle?, isTruncated, error, inspection }`. `selectors` lists the row lists found in a JSON response. A source failure returns 200 with `error` and `inspection`, so the dialog can show the inspector. Previews are not stored.

20 per minute per user. Request timeout is raised to 30 seconds; the preview gives up at 25 seconds.

### `dataTables.approve`

Request: `{ documentId, tableId, spreadsheetId, range, origin? }`, where `origin` is `{ documentId, tableId }`.

The owner is always the caller; no user id is accepted. The server first reads the range with the caller's account. With `origin`, used for paste, the caller must already hold an active grant there that covers the range. A previous owner's grant for the same source becomes `replaced`. Records `dataTables.update_author`.

### `dataTables.refresh`

Request: `{ documentId, tableId }`. Returns `{ isRefreshing: true }` and the client polls `info`. 20 per minute per user, counted separately from previews. Returns 400 for denied and frozen tables.

### `dataTables.inspect`

Request: `{ documentId, tableId }`

```jsonc
{
  "data": {
    "request": {
      "method": "GET",
      "url": "https://api.example.com/v1/stock?warehouse=RTM&key={{API key}}",
      "headers": [["Accept", "application/json, text/csv"]]
    },
    "response": {
      "status": 200, "durationMs": 184, "byteSize": 5120,
      "headers": [["content-type", "application/json"]],
      "body": "…", "isBodyTruncated": false
    },
    "redirects": [], "pages": 1,
    "parse": { "format": "json", "rowPath": "/items", "rowCount": 42, "error": null },
    "at": "2026-12-26T09:00:00.000Z"
  }
}
```

For personalized tables only a request made for the caller is returned. **Copy as cURL** is built in the client from this masked data with single-quoted, escaped arguments.

### `dataTables.export`

Returns `text/csv` with selected columns. A cell that starts with `=`, `+`, `-`, `@`, tab or carriage return gets a leading `'`, unless the whole cell is a plain number.

### `dataTables.orphaned` and `dataTables.transfer`

`orphaned` returns `{ documentId, tableId, documentTitle | null, previousOwnerName, reason, endedAt }[]`. The title is null when the admin cannot read the document.

`transfer` takes `{ tables: { documentId, tableId }[], userId? }`, at most 100. Without `userId` the admin takes over, and each table succeeds only if their account can read the sheet. With `userId` it creates requests and changes nothing else. Returns a result per table. Document edit access is not required, because the document does not change.

## dataTableRequests

| Route | Who |
|---|---|
| `dataTableRequests.list` | Requests sent to or made by the caller |
| `dataTableRequests.create` | Editor asking the current author to approve another sheet or range |
| `dataTableRequests.accept` | Assignee; session only |
| `dataTableRequests.decline` | Assignee |
| `dataTableRequests.cancel` | Requester |

The assignee sees the requester, spreadsheet and range in full, and the document title if they can read it.

## Google Sheets plugin

| Route | Who | Purpose |
|---|---|---|
| `GET googleSheets.connect` | Non-guest members; session only | Sets the state nonce and redirects to Google |
| `GET googleSheets.callback` | Same | Stores the account, returns to settings or the document |
| `POST googleSheets.disconnect` | Account owner; session only | Deletes credentials and revokes grants |

## Error codes

Shown to editors; readers see a general message.

`blocked_address`, `invalid_path`, `invalid_url`, `dns_error`, `connection_failed`, `timeout`, `http_status`, `too_large`, `unreadable`, `row_path_missing`, `too_many_redirects`, `unsafe_redirect`, `account_no_access`, `reconnect_required`.

## Events

`dataConnections.create`, `dataConnections.update`, `dataConnections.delete`, `dataTables.update_author`. Google accounts use the existing `integrations.create` and `integrations.delete`; the internal-access preference uses `teams.update`.
