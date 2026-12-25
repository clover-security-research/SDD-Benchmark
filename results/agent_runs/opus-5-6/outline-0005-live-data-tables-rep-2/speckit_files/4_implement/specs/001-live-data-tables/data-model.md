# Data Model: Live Data Tables

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

Five new tables. All use UUID primary keys, `createdAt` and `updatedAt`. All `teamId` keys cascade, and `teamPermanentDeleter` also deletes these tables explicitly.

```text
Team ─┬─< DataConnection ─────┐
      ├─< DataTableResult <─┐ │
      └─< Document ─┬─< DataTable >─ (resultId)
                    └─< DataTableApproval >─ DataConnection or User
DataTable ─< DataTableOwnershipRequest >─ User
User ─< Integration (LinkedAccount, GoogleSheets) ─ IntegrationAuthentication   [existing models]
```

## DataConnection (`data_connections`)

Soft-deleted (`ParanoidModel`).

| Field | Type | Rules |
|---|---|---|
| `teamId` | UUID, required | |
| `createdById` | UUID, set null | FR-009 warning when suspended, deleted or null |
| `name` | string, required | 1–100 characters |
| `baseUrl` | string, required | `http` or `https`; no username, password, query or fragment; stored normalized, with a trailing `/` |
| `authType` | enum | `none`, `bearer`, `header`, `query`, `basic` |
| `authName` | string, null | Header name, parameter name or username. Required for `header`, `query`, `basic` |
| `secret` | encrypted blob, null | `@Encrypted`, `@SkipChangeset`; required unless `none`; no control characters |
| `sendIdentity` | boolean | Default `false` |
| `collectionIds` | UUID[], null | `null` means all collections; `[]` means none |
| `version` | integer | Starts at 1 |

**Rules**

- Header names must be valid tokens and may not be `Host`, `Cookie`, `Content-Length`, `Connection`, `Transfer-Encoding`, `Proxy-*` or `X-Outline-*`.
- Changing the site (scheme, host, port) of `baseUrl` requires `secret` in the same request (FR-003).
- `version` increases in the same save as any change to `baseUrl`, `authType`, `authName`, `secret` or `sendIdentity`.
- Every collection ID given must belong to the workspace.
- On delete, `secret` is set to `null` in the same transaction. The row is removed permanently after 30 days with its results.

**Index**: `(teamId, deletedAt)`.

## DataTableApproval (`data_table_approvals`)

| Field | Type | Rules |
|---|---|---|
| `teamId` | UUID, required | |
| `documentId` | UUID, cascade | |
| `kind` | enum | `connection`, `sheet` |
| `sourceHash` | string(64) | SHA-256 of the canonical source |
| `connectionId` | UUID, null, cascade | Required for `connection` |
| `userId` | UUID, null, cascade | Required for `sheet`: the account holder |
| `source` | JSONB | Path, or spreadsheet ID and range, for display |
| `approvedById` | UUID, set null | For `sheet` always equals `userId` when created |

**Indexes**: unique `(documentId, kind, sourceHash)`; `(userId)`; `(connectionId)`.

A database check enforces that `sheet` rows have a `userId` and `connection` rows have a `connectionId`.

## DataTable (`data_tables`)

Index of table blocks. Never used as permission.

| Field | Type | Rules |
|---|---|---|
| `teamId`, `documentId` | UUID, cascade | |
| `tableId` | string | The block's `id` |
| `kind` | enum | `connection`, `link`, `sheet` |
| `settingsHash` | string(64) | Hash of source and row list |
| `refreshInterval` | integer, null | Seconds: 300, 900, 3600, 21600, 86400; `null` is manual only |
| `connectionId` | UUID, null, set null | |
| `resultId` | UUID, null, set null | Current shared result. Cleared when `settingsHash` changes. Always null for identity connections |
| `state` | enum | See below |
| `stateChangedAt` | date | Starts the 30-day period |
| `previousHolderId` | UUID, null, set null | Last Sheets account holder |
| `lastViewedAt` | date, null | Written at most once every 10 minutes |

**Indexes**: unique `(documentId, tableId)`; `(resultId)`; `(lastViewedAt)` where `refreshInterval IS NOT NULL`; `(teamId, state)`.

**States**

```text
            approval found / available
unresolved ───────────────────────────► ready
    ▲                                     │
    │ settings changed                    ├─ connection deleted ───────► source_removed
    └─────────────────────────────────────┤
                                          ├─ holder disconnected ──────► reconnect_required ─ reconnects ─► ready
                                          └─ holder suspended/removed ─► owner_required ─ new holder ─────► ready
```

`unresolved` covers "not available in this collection" and "approval required".

In `source_removed` and `owner_required`, the last result is shown until `stateChangedAt` plus 30 days, and only if `settingsHash` still matches the block. In `reconnect_required` the last result is shown under normal retention.

## DataTableResult (`data_table_results`)

| Field | Type | Rules |
|---|---|---|
| `teamId` | UUID, required | |
| `key` | string(64) | Research R5 |
| `kind` | enum | For metrics |
| `connectionId` | UUID, null, cascade | |
| `userId` | UUID, null, cascade | Reader, for identity connections only |
| `columns` | JSONB, null | Ordered source column keys |
| `rows` | JSONB, null | Arrays of string, number, boolean or null; at most 5,000 |
| `rowCount`, `byteSize` | integer | |
| `isPartial` | boolean | Rows cut, or a next page not followed |
| `partialReason` | enum, null | `row_limit`, `page_limit`, `other_site`, `loop` |
| `fetchedAt` | date, null | Last good load |
| `failedAt`, `failureCode` | date, enum, null | Cleared by a good load |
| `retryAfter` | date, null | Research R9 |
| `inspection` | JSONB, null | Last request, redacted. Not in the default scope |
| `requestedAt` | date, null | When a load was queued that has not finished, so that `loading` is true before a worker starts it |
| `leaseId`, `leaseExpiresAt` | UUID, date, null | Research R6 |
| `lastUsedAt` | date | Written at most hourly; not changed by background refresh |

**Indexes**: unique `(teamId, key)`; `(lastUsedAt)`; `(connectionId)`; `(userId)`.

**Failure codes**: `address_blocked`, `timeout`, `too_large`, `network_error`, `http_error`, `invalid_format`, `rows_not_found`, `too_many_redirects`.

`inspection` holds method, URL, request headers, status, duration, response headers, first 64 KB of the body, parse result, page count and the cURL command.

## DataTableOwnershipRequest (`data_table_ownership_requests`)

| Field | Type | Rules |
|---|---|---|
| `teamId` | UUID, required | |
| `dataTableId` | UUID, cascade | |
| `requestedById`, `userId` | UUID, cascade | Admin, and the member asked |
| `sourceHash` | string(64) | Accepting fails if the table's source has changed since |
| `status` | enum | `pending` → `accepted`, `declined` or `cancelled` |

**Index**: unique `(dataTableId, userId)` where `status = 'pending'`. The request itself permits nothing; accepting creates the approval.

## Existing models

| Model | Change |
|---|---|
| `Integration` | New service `googleSheets`, type `LinkedAccount`, one per member. Settings: Google account ID, email, `needsReconnect` |
| `IntegrationAuthentication` | Reused for tokens |
| `Team` | Preferences `dataTables`, `dataTablesInternalNetwork` |
| `User` | Hooks on suspension and deletion (research R17) |
| `Event` | New names; see [contracts/api.md](./contracts/api.md#audit-events) |

## Document block

Attributes are defined in [contracts/data-table-block.md](./contracts/data-table-block.md). They are untrusted input, validated with Zod each time they are read.

## Retention

`CleanupDataTablesTask` runs daily and deletes:

1. results whose `lastUsedAt` is over 30 days old;
2. results of connections deleted, and of tables in `owner_required`, over 30 days ago, unless another `ready` table uses them;
3. connections deleted over 30 days ago;
4. table rows whose block is no longer in the document, and connection approvals unused for 30 days in such documents.

Turning **Send reader identity** on or off, or changing a base URL, needs no cleanup: `version` stops old results from matching.
